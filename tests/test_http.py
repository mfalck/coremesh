"""The HTTP hardening, on a small Starlette application."""

import threading

import pytest

pytest.importorskip("starlette")
from starlette.applications import Starlette
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from coremesh.http import attempts, body_limit, headers, host_check


async def echo(request: Request):
    return JSONResponse({"size": len(await request.body())})


def app(*middleware):
    inner = Starlette(routes=[Route("/api/x", echo, methods=["GET", "POST"]),
                              Route("/api/import", echo, methods=["POST"]), Route("/docs", echo)])
    for wrap in middleware:
        inner = wrap(inner)
    return inner


def test_security_headers_and_no_policy_on_the_documentation():
    client = TestClient(app(lambda a: headers.SecurityHeadersMiddleware(a, docs=True)))
    r = client.get("/api/x")
    assert r.headers["x-content-type-options"] == "nosniff" and r.headers["cache-control"] == "no-store"
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert "content-security-policy" not in client.get("/docs").headers


@pytest.mark.parametrize("host, answered", [
    ("localhost", True), ("127.0.0.1:8000", True), ("[::1]:8000", True), ("app.localhost", True),
    ("api.example.org", True), ("attacker.example", False), ("", False)])
def test_only_local_and_allowed_hosts_are_answered(host, answered):
    client = TestClient(app(lambda a: host_check.HostCheckMiddleware(a, ["api.example.org"], wrong_host="no")))
    r = client.get("/api/x", headers={"host": host})
    assert (r.status_code == 200) is answered
    if not answered:
        assert r.status_code == 421 and r.json() == {"detail": "no"}


def test_a_change_from_another_web_site_is_refused():
    client = TestClient(app(lambda a: host_check.HostCheckMiddleware(a, cors_origins=["https://app.example.org"])),
                        base_url="http://localhost")
    assert client.post("/api/x", headers={"origin": "https://evil.example"}).status_code == 403
    assert client.post("/api/x", headers={"origin": "null"}).status_code == 403
    assert client.post("/api/x", headers={"origin": "https://app.example.org"}).status_code == 200
    assert client.post("/api/x", headers={"origin": "http://localhost:5173"}).status_code == 200
    assert client.post("/api/x").status_code == 200            # programs send no Origin
    assert client.get("/api/x", headers={"origin": "https://evil.example"}).status_code == 200


def test_a_large_request_is_refused_also_without_a_length():
    client = TestClient(app(lambda a: body_limit.BodyLimitMiddleware(a, {"/api/import": 20})))
    assert client.post("/api/x", content=b"x" * 10).json() == {"size": 10}
    assert client.post("/api/import", content=b"x" * 20).status_code == 200
    assert client.post("/api/import", content=b"x" * 21).status_code == 413
    assert client.post("/api/x/../import", content=b"x").status_code in (200, 404)

    def chunks():
        yield b"x" * 1_500_000
        yield b"x" * 1_500_000
    assert client.post("/api/x", content=chunks()).status_code == 413
    assert body_limit.BodyLimitMiddleware(None, {"/api/import": 5}).limit_for("/prefix/api/x") == body_limit.DEFAULT_BYTES


def test_guesses_are_limited_per_user_and_address_and_per_scope():
    limiter = attempts.AttemptLimiter()
    for _ in range(attempts.PER_USER_AND_ADDRESS[0]):
        limiter.begin("ws", "Anna", "10.0.0.1")
    with pytest.raises(HTTPException) as e:
        limiter.begin("ws", "anna", "10.0.0.1")
    assert e.value.status_code == 429 and e.value.headers["Retry-After"]
    limiter.begin("other", "anna", "10.0.0.1")       # another scope counts apart
    limiter.begin("ws", "anna", "10.0.0.2")          # and another address
    ok = attempts.AttemptLimiter()
    for _ in range(attempts.PER_USER_AND_ADDRESS[0] - 1):
        ok.begin("", "bo", "10.0.0.1")
    ok.succeeded(ok.begin("", "bo", "10.0.0.1"))
    ok.begin("", "bo", "10.0.0.1")                    # a right password forgot the mistakes
    limiter.close()
    ok.close()


def test_guesses_at_the_same_time_cannot_pass_the_limit_together(tmp_path):
    path = str(tmp_path / "attempts.db")
    limiters = [attempts.AttemptLimiter(path) for _ in range(4)]
    passed, lock = [], threading.Lock()

    def guess(limiter):
        for _ in range(5):
            try:
                limiter.begin("", "anna", "10.0.0.9")
                with lock:
                    passed.append(1)
            except HTTPException:
                pass
    threads = [threading.Thread(target=guess, args=(lim,)) for lim in limiters]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(passed) == attempts.PER_USER_AND_ADDRESS[0]
    for lim in limiters:
        lim.close()


def test_ipv6_users_are_counted_by_their_network():
    assert attempts.network("2001:db8::1") == attempts.network("2001:db8::ffff") == "2001:db8::/64"
    assert attempts.network("::ffff:10.0.0.1") == "10.0.0.1" and attempts.network("not an ip") == "not an ip"


def test_a_correlation_id_is_kept_made_or_taken_from_traceparent():
    from starlette.applications import Starlette
    from starlette.responses import PlainTextResponse
    from starlette.routing import Route
    from starlette.testclient import TestClient

    from coremesh.http import correlation

    seen = []

    async def page(request):
        seen.append(correlation.current())
        return PlainTextResponse("ok")
    app = correlation.CorrelationIdMiddleware(Starlette(routes=[Route("/", page)]))
    client = TestClient(app)
    assert client.get("/", headers={"X-Correlation-ID": "req-789"}).headers["x-correlation-id"] == "req-789"
    trace = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    assert client.get("/", headers={"traceparent": trace}).headers["x-correlation-id"] == \
        "4bf92f3577b34da6a3ce929d0e0e4736"
    made = client.get("/", headers={"X-Correlation-ID": "bad\nid with spaces"}).headers["x-correlation-id"]
    assert "\n" not in made and len(made) == 36
    assert seen == ["req-789", "4bf92f3577b34da6a3ce929d0e0e4736", made]
    assert correlation.current() is None
