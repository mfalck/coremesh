"""The OpenID Connect client against a fake provider: what it accepts and what it refuses."""

import base64
import json
import time

import pytest

jwt = pytest.importorskip("jwt")
pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric import rsa  # noqa: E402

from coremesh import oidc  # noqa: E402
from coremesh.errors import AuthenticationError  # noqa: E402

ISSUER = "https://idp.example.org/tenant"
CONFIG = oidc.OidcConfig(ISSUER, "client-1", "https://app.example.org/api/auth/oidc/callback", "secret",
                         cookie_name="app-login")


class Provider:
    def __init__(self, issuer=ISSUER, **changes):
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        public = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(self.key.public_key()))
        self.jwks = {"keys": [{**public, "kid": "k1", "alg": "RS256", "use": "sig"}]}
        self.meta = {"issuer": issuer, "authorization_endpoint": ISSUER + "/authorize",
                     "token_endpoint": ISSUER + "/token", "jwks_uri": ISSUER + "/keys", **changes}
        self.claims = {}
        self.posted = {}

    def token(self, nonce, **changes):
        now = int(time.time())
        claims = {"iss": ISSUER, "aud": "client-1", "sub": "u-1", "exp": now + 300, "iat": now, "nonce": nonce,
                  "preferred_username": "anna", "email": "anna@example.org", "name": "Anna", **changes}
        return jwt.encode(claims, self.key, "RS256", headers={"kid": "k1"})

    def client(self):
        c = oidc.OidcClient(CONFIG)
        c._http_get = lambda url: self.jwks if url.endswith("/keys") else self.meta
        c._http_post = lambda url, data: (self.posted.update(data) or {"id_token": self.token(**{"nonce": self.nonce, **self.claims})})
        return c


def login(provider):
    client = provider.client()
    url, cookie = client.begin("workspace")
    pending = json.loads(base64.urlsafe_b64decode(cookie))
    provider.nonce = pending["nonce"]
    return client, url, cookie, pending


def test_a_login_from_start_to_identity():
    provider = Provider()
    client, url, cookie, pending = login(provider)
    assert url.startswith(ISSUER + "/authorize?") and "code_challenge_method=S256" in url
    assert client.cookie == "__Host-app-login"
    claims = client.complete("the-code", oidc.PendingLogin.from_cookie(cookie, pending["state"]))
    assert provider.posted["code_verifier"] == pending["verifier"] and provider.posted["client_secret"] == "secret"
    who = client.to_identity(claims)
    assert (who.external_id, who.username, who.email) == (f"{ISSUER}|u-1", "anna", "anna@example.org")


@pytest.mark.parametrize("changes, why", [
    ({"aud": "someone-else"}, "not valid"), ({"iss": "https://other.example"}, "not valid"),
    ({"exp": 1}, "not valid"), ({"nonce": "replayed"}, "nonce")])
def test_tokens_that_are_not_for_this_login_are_refused(changes, why):
    provider = Provider()
    provider.claims = changes
    client, _, cookie, pending = login(provider)
    with pytest.raises(AuthenticationError, match=why):
        client.complete("code", oidc.PendingLogin.from_cookie(cookie, pending["state"]))


def test_a_login_must_be_finished_where_it_started():
    provider = Provider()
    _, _, cookie, pending = login(provider)
    for cookie_, state in ((cookie, "other-state"), (None, pending["state"]), ("garbage", pending["state"])):
        with pytest.raises(AuthenticationError, match="not started in this browser"):
            oidc.PendingLogin.from_cookie(cookie_, state)


@pytest.mark.parametrize("changes", [{"issuer": "https://idp.example.org/other"},
                                     {"token_endpoint": "http://idp.example.org/token"}, {"jwks_uri": None}])
def test_metadata_that_does_not_match_the_configuration_is_not_used(changes):
    with pytest.raises(AuthenticationError, match="could not be used"):
        Provider(**changes).client().discovery()


def test_the_issuer_must_be_https():
    with pytest.raises(ValueError, match="https"):
        oidc.OidcClient(oidc.OidcConfig("http://idp.example.org", "c", "https://app/cb"))
    assert oidc.OidcClient(oidc.OidcConfig("http://localhost:8080/realms/dev", "c", "http://localhost/cb")).cookie == "login"
