"""Single sign-on: the role from the person's claims, a session that runs out, nobody without a role, and every
sign-in written down with the caller's address."""

import datetime as dt
from typing import Any, ClassVar, Dict, Optional
from urllib.parse import parse_qs, urlsplit

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("sqlalchemy")
pytest.importorskip("jwt")
from fastapi import APIRouter, Depends, FastAPI, Header, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from sqlalchemy import MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from coremesh import sql, sso
from coremesh.authorization import Roles
from coremesh.caller import Caller, begin_request
from coremesh.caller import current as current_caller
from coremesh.errors import AuthenticationError, NotFoundError, PermissionDenied, ValidationError
from coremesh.oidc import OidcClient

ISSUER = "https://login.example.invalid/tenant"
NAMING = sso.Naming("TestMesh", "TESTMESH_OIDC_", "tms_", "testmesh_login")
ROLES = Roles("viewer", "editor", "admin")
ENV = {"TESTMESH_OIDC_ISSUER": ISSUER, "TESTMESH_OIDC_CLIENT_ID": "testmesh",
       "TESTMESH_OIDC_REDIRECT_URI": "http://127.0.0.1:8300/api/v1/auth/oidc/callback",
       "TESTMESH_OIDC_ROLE_MAP": "TM.Readers=viewer, TM.Editors=editor"}


class Base(sql.DefaultsFirst, DeclarativeBase):
    metadata = MetaData()


class SsoSession(sso.SessionColumns, Base):
    __tablename__ = "sso_sessions"
    __audited__ = True
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=sql.new_id)


LOG = sql.audit_table(Base.metadata)


class AppSession(Session):
    pass


sql.audit_changes(AppSession, LOG, secret_fields=["token_hash"])


class App:
    """A stand-in for ContractMesh or AssuranceMesh: what the routes need of it, and an API token."""

    def __init__(self, sessions: Any):
        self.sessions = sessions
        self.store = sso.SessionStore(sessions, SsoSession, ROLES, NAMING.token_prefix)

    @property
    def caller(self) -> Caller:
        return current_caller(Caller(actor="local"))

    def start_session(self, external_id: str, username: str, role: str, hours: float) -> Dict[str, Any]:
        return self.store.start(self.caller, external_id, username, role, hours)

    def record_event(self, action: str, entity_type: str, entity_id: Optional[str], details: Dict[str, Any]) -> None:
        with self.sessions() as s, s.begin():
            s.info.update(self.caller.audit_info())
            sql.append(s, LOG, action, entity_type, entity_id, details)

    def log(self, action: Optional[str] = None) -> list:
        with self.sessions() as s:
            return [e for e in sql.entries(s, LOG) if action is None or e["action"] == action]

    def resolve_bearer(self, token: str) -> Caller:
        if self.store.is_session(token):
            return self.store.resolve(token)
        if token == "tm_robot":
            return Caller(actor="token:robot", actor_id="robot-id", role="viewer")
        raise AuthenticationError("The token is not valid.")


class Provider(OidcClient):
    """CoreMesh's client, with the provider replaced: it signs in whoever `claims` names."""
    claims: ClassVar[dict] = {}

    def discovery(self):
        return {"issuer": ISSUER, "authorization_endpoint": ISSUER + "/authorize",
                "token_endpoint": ISSUER + "/token", "jwks_uri": ISSUER + "/keys"}

    def complete(self, code, login):
        assert code == "good-code"
        return {"iss": ISSUER, "sub": "s-1", "preferred_username": "ann@example.invalid", **self.claims}


def make_api(app: App, settings: sso.SsoSettings, provider: Provider) -> FastAPI:
    sign_ins = sso.SignIns()

    async def authorize(request: Request, authorization: Optional[str] = Header(None)) -> None:
        begin_request(Caller(actor="anonymous"))
        token = (authorization or "")[7:].strip()
        who = app.resolve_bearer(token)
        begin_request(who)
        sso.record_sign_in(app, sign_ins, who, request, "session" if app.store.is_session(token) else "API token")

    api = FastAPI()
    for error, code in ((AuthenticationError, 401), (PermissionDenied, 403)):
        api.add_exception_handler(error, lambda _r, e, code=code: JSONResponse({"detail": str(e)}, status_code=code))
    api.include_router(sso.router(app, settings, ROLES, provider, sign_ins))
    v1 = APIRouter(prefix="/api/v1", dependencies=[Depends(authorize)])

    @v1.get("/me")
    def me() -> Any:
        return {"actor": app.caller.actor, "role": app.caller.role}

    @v1.post("/auth/logout")
    def logout(authorization: Optional[str] = Header(None)) -> Any:
        app.store.end(app.caller, (authorization or "")[7:].strip())
        return {"signed_out": True}

    api.include_router(v1)
    return api


@pytest.fixture
def app(tmp_path):
    return App(sql.open_database(f"sqlite:///{(tmp_path / 't.db').as_posix()}", Base.metadata, AppSession))


@pytest.fixture
def settings():
    return sso.from_environment(ENV, ROLES, NAMING)


@pytest.fixture
def provider(settings):
    return Provider(settings.oidc)


@pytest.fixture
def client(app, settings, provider):
    return TestClient(make_api(app, settings, provider))


def sign_in(client, claims, provider):
    provider.claims = claims
    start = client.get("/api/v1/auth/oidc/login", follow_redirects=False)
    assert start.status_code == 302 and start.headers["location"].startswith(ISSUER + "/authorize")
    assert start.cookies.get("testmesh_login")
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    return client.get("/api/v1/auth/oidc/callback", params={"code": "good-code", "state": state})


def test_a_person_signs_in_with_the_highest_role_their_claims_give(app, client, provider):
    answer = sign_in(client, {"roles": ["TM.Readers", "TM.Editors"]}, provider)
    assert answer.status_code == 200 and answer.headers["cache-control"] == "no-store"
    session = answer.json()
    assert session["role"] == "editor" and session["user"] == "ann@example.invalid"
    assert session["token"].startswith("tms_")
    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {session['token']}"}).json()
    assert me == {"actor": "ann@example.invalid", "role": "editor"}
    created = app.log("CREATE")[-1]
    assert created["actor"] == "ann@example.invalid" and created["actor_id"] == f"{ISSUER}|s-1"
    assert created["reason"] == "Signed in" and created["changes"]["token_hash"] == [None, "***"]


def test_a_sign_in_is_written_down_with_the_address_and_once_per_address(app, client, provider):
    token = sign_in(client, {"roles": "TM.Readers"}, provider).json()["token"]
    for _ in range(3):
        assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    signed_in = app.log("SIGN_IN")
    assert len(signed_in) == 1
    assert signed_in[0]["actor"] == "ann@example.invalid" and signed_in[0]["actor_id"] == f"{ISSUER}|s-1"
    assert signed_in[0]["changes"]["how"] == "single sign-on"
    assert signed_in[0]["changes"]["address"] == "testclient" and signed_in[0]["changes"]["role"] == "viewer"


def test_the_first_use_of_an_api_token_from_an_address_is_a_sign_in(app, client):
    for _ in range(2):
        assert client.get("/api/v1/me", headers={"Authorization": "Bearer tm_robot"}).status_code == 200
    signed_in = app.log("SIGN_IN")
    assert [(e["actor"], e["changes"]["how"], e["changes"]["address"]) for e in signed_in] == [
        ("token:robot", "API token", "testclient")]
    assert signed_in[0]["changes"]["path"] == "/api/v1/me"


def test_sign_ins_are_noted_again_after_a_while_or_from_another_address():
    t = [0.0]
    seen = sso.SignIns(hours=1, limit=3, clock=lambda: t[0])
    assert seen.first("a", "10.0.0.1") and not seen.first("a", "10.0.0.1")
    assert seen.first("a", "10.0.0.2")
    t[0] = 3601
    assert seen.first("a", "10.0.0.1")
    assert seen.first("b", "x") and seen.first("c", "x")      # over the limit: the oldest are forgotten
    assert len(seen._seen) <= 3


def test_someone_the_map_gives_no_role_is_refused_and_it_is_recorded(app, client, provider):
    answer = sign_in(client, {"roles": ["Other.Group"]}, provider)
    assert answer.status_code == 403 and "no role in TestMesh" in answer.json()["detail"]
    refused = app.log("REFUSED")[-1]["changes"]
    assert refused["why"] == "single sign-on gave no role" and refused["address"] == "testclient"
    assert app.log("SIGN_IN") == [] and app.log("CREATE") == []


def test_a_callback_without_the_cookie_of_its_own_login_is_refused(client):
    assert client.get("/api/v1/auth/oidc/callback", params={"code": "good-code", "state": "x"}).status_code == 401
    assert client.get("/api/v1/auth/oidc/callback", params={"error": "access_denied"}).status_code == 401


def test_a_session_runs_out_and_can_be_ended(app, client, provider):
    token = sign_in(client, {"roles": "TM.Readers"}, provider).json()["token"]
    auth = {"Authorization": f"Bearer {token}"}
    assert client.post("/api/v1/auth/logout", headers=auth).json() == {"signed_out": True}
    assert client.get("/api/v1/me", headers=auth).status_code == 401
    assert app.log("UPDATE")[-1]["reason"] == "Signed out"

    token = sign_in(client, {"roles": "TM.Readers"}, provider).json()["token"]
    with app.sessions() as s, s.begin():
        s.info["actor"] = "test"
        for row in s.query(SsoSession):
            row.expires = sql.now() - dt.timedelta(minutes=1)
    assert client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_every_session_can_be_ended_at_once_and_unknown_ones_are_refused(app, client, provider):
    for _ in range(2):
        sign_in(client, {"roles": "TM.Readers"}, provider)
    with app.sessions() as s, s.begin():
        s.info["actor"] = "restore"
        assert app.store.end_all(s) == 2
    with pytest.raises(NotFoundError):
        app.store.end(Caller(actor="x"), "tms_unknown")
    with pytest.raises(AuthenticationError):
        app.store.resolve("tms_unknown")
    with pytest.raises(ValidationError):
        app.store.start(Caller(actor="x"), "i|s", "ann", "owner", 1)


@pytest.mark.parametrize("change, says", [
    ({"TESTMESH_OIDC_CLIENT_ID": ""}, "TESTMESH_OIDC_CLIENT_ID"),
    ({"TESTMESH_OIDC_ROLE_MAP": "TM.Editors=owner"}, "ROLE_MAP"),
    ({"TESTMESH_OIDC_ROLE_MAP": "=editor"}, "ROLE_MAP"),
    ({"TESTMESH_OIDC_DEFAULT_ROLE": "boss"}, "DEFAULT_ROLE"),
    ({"TESTMESH_OIDC_SESSION_HOURS": "48"}, "SESSION_HOURS"),
    ({"TESTMESH_OIDC_SESSION_HOURS": "soon"}, "SESSION_HOURS"),
])
def test_settings_that_cannot_be_used_are_refused_with_why(change, says):
    with pytest.raises(ValueError, match=says):
        sso.from_environment({**ENV, **change}, ROLES, NAMING)


def test_without_an_issuer_there_is_no_single_sign_on_and_a_plain_http_issuer_is_refused():
    assert sso.from_environment({}, ROLES, NAMING) is None
    with pytest.raises(ValueError, match="https"):
        OidcClient(sso.from_environment({**ENV, "TESTMESH_OIDC_ISSUER": "http://idp.example.invalid"}, ROLES,
                                        NAMING).oidc)


def test_the_settings_carry_the_applications_names():
    settings = sso.from_environment({**ENV, "TESTMESH_OIDC_CLIENT_SECRET": "s", "TESTMESH_OIDC_SESSION_HOURS": "2"},
                                    ROLES, NAMING)
    assert settings.naming is NAMING and settings.oidc.cookie_name == "testmesh_login"
    assert settings.oidc.client_secret == "s" and settings.session_hours == 2


def test_a_default_role_lets_in_those_the_map_does_not_name(app):
    settings = sso.from_environment({**ENV, "TESTMESH_OIDC_DEFAULT_ROLE": "viewer"}, ROLES, NAMING)
    provider = Provider(settings.oidc)
    client = TestClient(make_api(app, settings, provider))
    assert sign_in(client, {"roles": ["Other.Group"]}, provider).json()["role"] == "viewer"
