"""
A correlation id for every request, so one action can be followed through RiskMesh, ContractMesh and
AssuranceMesh: taken from the caller's X-Correlation-ID (or the trace id of a W3C traceparent), otherwise made
here, and sent back in the answer. Code that calls another application passes `current()` on.

An id from outside is only kept if it looks like one (at most 64 letters, digits, '-', '_' or '.'), so it cannot
put anything into a log line.
"""

import re
import uuid
from contextvars import ContextVar
from typing import Any, Optional

HEADER = "X-Correlation-ID"
_VALID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_TRACEPARENT = re.compile(r"^[0-9a-f]{2}-([0-9a-f]{32})-[0-9a-f]{16}-[0-9a-f]{2}$")
_current: ContextVar[Optional[str]] = ContextVar("coremesh_correlation_id", default=None)


def current() -> Optional[str]:
    """The id of the request being handled, or None outside a request."""
    return _current.get()


def choose(given: Optional[str], traceparent: Optional[str] = None) -> str:
    if given and _VALID.match(given):
        return given
    match = _TRACEPARENT.match((traceparent or "").strip().lower())
    if match and match.group(1) != "0" * 32:
        return match.group(1)
    return str(uuid.uuid4())


class CorrelationIdMiddleware:
    def __init__(self, app: Any):
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        cid = choose(headers.get(HEADER.lower()), headers.get("traceparent"))
        token = _current.set(cid)
        scope.setdefault("state", {})["correlation_id"] = cid

        async def send_with_id(message: Any) -> None:
            if message["type"] == "http.response.start":
                message.setdefault("headers", [])
                message["headers"] = [*message["headers"], (HEADER.lower().encode(), cid.encode())]
            await send(message)
        try:
            await self.app(scope, receive, send_with_id)
        finally:
            _current.reset(token)
