"""
Single sign-on for people in an application without a user register (needs `coremesh[sso]`: the OpenID
Connect client, SQLAlchemy and FastAPI). ContractMesh and AssuranceMesh use it; a person is the same
`issuer|subject` in every Mesh application.

The role comes from the person's claims at each sign-in, through a map from claim values (e.g. a group or an
app role) to the application's roles. Someone the map gives no role is refused, unless a default role is
configured. A sign-in gives a session token (e.g. cms_...) that lasts a few hours, so someone closed at the
identity provider loses access when it runs out.

What differs between applications is in `Naming`: the prefix of its settings and of its session tokens, the
name of its login cookie and its name in messages. The settings are read from the environment the application
passes in (`from_environment`), with its prefix, e.g. CONTRACTMESH_OIDC_:
  <PREFIX>ISSUER          the provider, e.g. https://login.microsoftonline.com/<tenant>/v2.0
  <PREFIX>CLIENT_ID       the application's client id there
  <PREFIX>CLIENT_SECRET   its secret, if the provider gives one
  <PREFIX>REDIRECT_URI    .../api/v1/auth/oidc/callback, registered at the provider
  <PREFIX>ROLE_CLAIM      the claim with groups or roles (default: roles)
  <PREFIX>ROLE_MAP        claim value=role, comma-separated, e.g. ContractMesh.Editors=editor
  <PREFIX>DEFAULT_ROLE    the role of someone the map does not name (default: none, refused)
  <PREFIX>SESSION_HOURS   how long a session lasts (default 8, at most 24)

The application keeps the sessions in its own database: a mapped class with `SessionColumns`, audited like its
other records. `SessionStore` makes, finds and ends them; `router` gives the login and callback routes.

Sign-ins are written to the application's audit log as `SIGN_IN`, with the caller's address: every sign-in
with the identity provider, and the first use of a bearer token from an address (`record_sign_in`), so the
log shows who came in from where without an entry for every request.
"""

import dataclasses
import datetime as dt
import threading
import time
from typing import Any, Callable, Dict, Mapping, Optional, Protocol, Tuple

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import Boolean, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .authorization import Roles, new_token, token_hash
from .caller import Caller, begin_request
from .errors import AuthenticationError, NotFoundError, PermissionDenied, ValidationError
from .http.correlation import current
from .oidc import STATE_TTL, OidcClient, OidcConfig, PendingLogin
from .sql import aware, now

PREFIX = "/api/v1/auth/oidc"
PUBLIC = (PREFIX + "/login", PREFIX + "/callback")   # the only routes used before anyone has signed in


@dataclasses.dataclass(frozen=True)
class Naming:
    """What is the application's own, e.g. Naming("ContractMesh", "CONTRACTMESH_OIDC_", "cms_", "contractmesh_login")."""
    app: str                # in messages
    env_prefix: str         # of the settings
    token_prefix: str       # of its session tokens, not of its API tokens
    cookie_name: str        # of the login cookie (https gets "__Host-" in front)


@dataclasses.dataclass(frozen=True)
class SsoSettings:
    oidc: OidcConfig
    naming: Naming
    role_claim: str = "roles"
    role_map: Mapping[str, str] = dataclasses.field(default_factory=dict)
    default_role: Optional[str] = None
    session_hours: float = 8

    def role_for(self, claims: Mapping[str, Any], roles: Roles) -> Optional[str]:
        """The highest role the person's claim values map to; else the default; None: refused."""
        values = claims.get(self.role_claim)
        if isinstance(values, str):
            values = [values]
        given = [self.role_map[v] for v in values or [] if isinstance(v, str) and v in self.role_map]
        if given:
            return max(given, key=roles.names.index)
        return self.default_role


def from_environment(env: Mapping[str, str], roles: Roles, naming: Naming) -> Optional[SsoSettings]:
    """The settings, or None when no issuer is set. A setting that cannot be used is refused, with why."""
    p = naming.env_prefix
    issuer = (env.get(p + "ISSUER") or "").strip()
    if not issuer:
        return None
    client_id = (env.get(p + "CLIENT_ID") or "").strip()
    redirect_uri = (env.get(p + "REDIRECT_URI") or "").strip()
    if not client_id or not redirect_uri:
        raise ValueError(f"{p}ISSUER is set: set {p}CLIENT_ID and {p}REDIRECT_URI as well.")
    role_map: Dict[str, str] = {}
    for part in (env.get(p + "ROLE_MAP") or "").split(","):
        if not part.strip():
            continue
        value, sep, role = part.rpartition("=")
        if not sep or not value.strip() or role.strip() not in roles.names:
            raise ValueError(f"{p}ROLE_MAP: {part.strip()!r} is not <claim value>=<{'|'.join(roles.names)}>.")
        role_map[value.strip()] = role.strip()
    default_role = (env.get(p + "DEFAULT_ROLE") or "").strip() or None
    if default_role is not None and default_role not in roles.names:
        raise ValueError(f"{p}DEFAULT_ROLE must be one of {', '.join(roles.names)} (got {default_role!r}).")
    try:
        hours = float(env.get(p + "SESSION_HOURS") or 8)
    except ValueError:
        raise ValueError(f"{p}SESSION_HOURS must be a number of hours.") from None
    if not 0 < hours <= 24:
        raise ValueError(f"{p}SESSION_HOURS must be more than 0 and at most 24 (got {hours:g}).")
    secret = env.get(p + "CLIENT_SECRET") or None
    oidc = OidcConfig(issuer=issuer, client_id=client_id, redirect_uri=redirect_uri, client_secret=secret,
                      cookie_name=naming.cookie_name)
    return SsoSettings(oidc, naming, (env.get(p + "ROLE_CLAIM") or "roles").strip(), role_map, default_role, hours)


# -- sessions -----------------------------------------------------------------------------------------------

class SessionColumns:
    """The columns of a session, for the application's own mapped class, which adds its id and its audit:
    `class SsoSession(Audited, SessionColumns, Base)`. Only the token's hash is kept."""
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    external_id: Mapped[str] = mapped_column(String(400))                 # issuer|subject: the same in every Mesh app
    username: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20))                          # a role of the application
    expires: Mapped[dt.datetime] = mapped_column()
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class SessionStore:
    """Sessions in the application's table. Each change is its own transaction from `sessions` (its
    sessionmaker), in the name of the caller given, so the audit log says who signed in and out."""

    def __init__(self, sessions: Callable[[], Session], model: Any, roles: Roles, token_prefix: str):
        self.sessions, self.model, self.roles, self.prefix = sessions, model, roles, token_prefix

    def is_session(self, token: Optional[str]) -> bool:
        return (token or "").startswith(self.prefix)

    def start(self, caller: Caller, external_id: str, username: str, role: str, hours: float) -> Dict[str, Any]:
        """A session for someone the identity provider signed in; the token is shown once. Needs no role:
        the sign-in itself decided it."""
        if role not in self.roles.names:
            raise ValidationError(f"The role must be one of {', '.join(self.roles.names)}.")
        token = new_token(self.prefix)
        expires = now() + dt.timedelta(hours=hours)
        with self.sessions() as s, s.begin():
            s.info.update(caller.audit_info(), actor=username, actor_id=external_id, reason="Signed in")
            s.add(self.model(token_hash=token_hash(token), external_id=external_id[:400], username=username[:200],
                             role=role, expires=expires))
            s.flush()
        return {"token": token, "expires": expires.isoformat(), "role": role, "user": username}

    def end(self, caller: Caller, token: str) -> None:
        with self.sessions() as s, s.begin():
            s.info.update(caller.audit_info(), reason="Signed out")
            row = s.scalar(select(self.model).where(self.model.token_hash == token_hash(token or "-")))
            if row is None:
                raise NotFoundError("That is not a session token.")
            row.revoked = True

    def resolve(self, token: str) -> Caller:
        """The person a session token belongs to, while it is valid."""
        with self.sessions() as s:
            row = s.scalar(select(self.model).where(self.model.token_hash == token_hash(token or "-")))
            expires = aware(row.expires) if row is not None else None
            if row is None or row.revoked or expires is None or expires < now():
                raise AuthenticationError("The session is not valid; sign in again.")
            return Caller(actor=row.username, actor_id=row.external_id, role=row.role)

    def end_all(self, s: Session) -> int:
        """Ends every session, in the caller's own transaction (after a restore: a session ended after the
        backup was made would otherwise be valid again)."""
        rows = list(s.scalars(select(self.model).where(self.model.revoked.is_(False))))
        for row in rows:
            row.revoked = True
        return len(rows)


# -- the record of sign-ins ---------------------------------------------------------------------------------

def address(request: Request) -> str:
    """The caller's address. Behind a proxy on this computer, uvicorn takes it from X-Forwarded-For."""
    return request.client.host if request.client else "-"


class SignIns:
    """Which credential was used from which address lately, in this process: the first use is a sign-in to
    write down, the next ones are not. After `hours`, or a restart, the next use is written again."""

    def __init__(self, hours: float = 24, limit: int = 10_000, clock: Callable[[], float] = time.monotonic):
        self.ttl, self.limit, self.clock = hours * 3600, limit, clock
        self._seen: Dict[Tuple[str, str], float] = {}
        self._lock = threading.Lock()

    def first(self, credential: str, where: str) -> bool:
        """True when `credential` (a token's or a person's id) was not used from `where` lately; notes it."""
        key, t = (credential, where), self.clock()
        with self._lock:
            seen = self._seen.get(key)
            if seen is not None and t - seen < self.ttl:
                return False
            if len(self._seen) >= self.limit:   # the oldest go: their next use is written again
                for old in sorted(self._seen, key=self._seen.__getitem__)[: max(1, self.limit // 10)]:
                    del self._seen[old]
            self._seen[key] = t
            return True


class SignInService(Protocol):
    """What the routes need of the application."""

    def start_session(self, external_id: str, username: str, role: str, hours: float) -> Dict[str, Any]: ...

    def record_event(self, action: str, entity_type: str, entity_id: Optional[str],
                     details: Dict[str, Any]) -> None: ...


def record_sign_in(service: SignInService, sign_ins: SignIns, who: Caller, request: Request, how: str) -> None:
    """A `SIGN_IN` for a bearer token used for the first time lately from this address. `who` is the caller
    the token gave, acting in the request already."""
    where = address(request)
    if sign_ins.first(who.actor_id or who.actor, where):
        service.record_event("SIGN_IN", "request", None, {
            "how": how, "role": who.role, "method": request.method, "path": request.url.path, "address": where})


def router(service: SignInService, settings: SsoSettings, roles: Roles, client: Optional[Any] = None,
           sign_ins: Optional[SignIns] = None) -> APIRouter:
    """The login and callback routes (`PUBLIC`). The answer to the callback is the session token, shown once.
    `client` replaces CoreMesh's OpenID Connect client in tests. With the application's `sign_ins`, the first
    request with the new session from the same address is not written down a second time."""
    oidc = client or OidcClient(settings.oidc)
    seen = sign_ins or SignIns()
    api = APIRouter(prefix=PREFIX)

    @api.get("/login")
    def login() -> Any:
        url, cookie = oidc.begin()
        response = RedirectResponse(url, status_code=302)
        response.set_cookie(oidc.cookie, cookie, max_age=STATE_TTL, path=PREFIX, httponly=True,
                            secure=oidc.secure, samesite="lax")
        return response

    @api.get("/callback")
    def callback(request: Request, code: str = "", state: str = "", error: str = "") -> Any:
        begin_request(Caller(actor="anonymous", correlation_id=current()))
        if error or not code:
            raise AuthenticationError("The identity provider did not sign you in.")
        pending = PendingLogin.from_cookie(request.cookies.get(oidc.cookie), state)
        identity = oidc.to_identity(oidc.complete(code, pending))
        role = settings.role_for(identity.claims, roles)
        where = address(request)
        if role is None:
            service.record_event("REFUSED", "request", None, {
                "why": "single sign-on gave no role", "user": identity.username,
                "external_id": identity.external_id, "address": where})
            raise PermissionDenied(f"{identity.username} has no role in {settings.naming.app}; ask an administrator.")
        session = service.start_session(identity.external_id, identity.username, role, settings.session_hours)
        begin_request(Caller(actor=identity.username, actor_id=identity.external_id, role=role,
                             correlation_id=current()))
        service.record_event("SIGN_IN", "request", None, {
            "how": "single sign-on", "role": role, "expires": session["expires"], "address": where})
        seen.first(identity.external_id, where)
        response = JSONResponse(session, headers={"Cache-Control": "no-store"})
        response.delete_cookie(oidc.cookie, path=PREFIX, secure=oidc.secure, httponly=True)
        return response

    return api
