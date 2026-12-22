"""
Who makes the changes in the request being handled: for the audit log and the role check.

A server handles requests side by side, so each request has its own Caller (a context variable). Outside
a request (the command line, a desktop app) the application's own caller is used.
"""

import dataclasses
from contextvars import ContextVar
from typing import Optional


@dataclasses.dataclass
class Caller:
    actor: str = ""                       # a user name, or token:<name> for an application
    actor_id: Optional[str] = None        # the user's or token's id: a name can be given to someone else
    role: Optional[str] = None            # None: no login (one person on their own computer)
    correlation_id: Optional[str] = None
    on_behalf_of: Optional[str] = None    # the user another application acts for
    reason: Optional[str] = None          # why, as the caller said

    def audit_info(self) -> dict:
        """What coremesh.sql's audit log reads from session.info."""
        return {"actor": self.actor or "anonymous", "actor_id": self.actor_id, "reason": self.reason,
                "correlation_id": self.correlation_id, "on_behalf_of": self.on_behalf_of}


_current: ContextVar[Optional[Caller]] = ContextVar("coremesh_caller", default=None)


def begin_request(caller: Caller) -> None:
    """From here on, in this request (and threads it starts with a copy of its context), `caller` acts."""
    _current.set(caller)


def current(default: Caller) -> Caller:
    return _current.get() or default
