"""
Who may do what, decided the same way in every application, and explained.

Each application names its own roles, lowest first, and marks each of its routes or actions with the role it
needs. CoreMesh does not know what the roles mean. Anything unmarked is refused (deny by default), and every
decision says why, for the audit log.

API tokens: an application keeps only their hash; the token itself is shown once.
"""

import dataclasses
import hashlib
import secrets
from typing import Any, Callable, Optional, TypeVar

F = TypeVar("F", bound=Callable[..., Any])
MARK = "coremesh_required_role"


@dataclasses.dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str

    def __bool__(self) -> bool:
        return self.allowed


class Roles:
    """An application's roles, lowest first: each may do what those before it may."""

    def __init__(self, *names: str):
        if not names or len(set(names)) != len(names):
            raise ValueError("Name each role once, lowest first.")
        self.names = tuple(names)

    def needs(self, role: str) -> Callable[[F], F]:
        """Marks a route or action with the role it needs."""
        self._known(role)

        def mark(fn: F) -> F:
            setattr(fn, MARK, role)
            return fn
        return mark

    @staticmethod
    def required(fn: Any) -> Optional[str]:
        """The role a route was marked with, or None (refused)."""
        return getattr(fn, MARK, None)

    def decide(self, have: Optional[str], need: Optional[str]) -> Decision:
        if need is None:
            return Decision(False, "refused: no role is set for this, so nobody may")
        self._known(need)
        if have is None:
            return Decision(False, f"refused: needs {need}, and the caller has no role")
        if have not in self.names:
            return Decision(False, f"refused: needs {need}, and {have!r} is not a role here")
        if self.names.index(have) < self.names.index(need):
            return Decision(False, f"refused: needs {need}, the caller is {have}")
        return Decision(True, f"allowed: needs {need}, the caller is {have}")

    def _known(self, role: str) -> None:
        if role not in self.names:
            raise ValueError(f"{role!r} is not one of the roles {', '.join(self.names)}.")


def new_token(prefix: str) -> str:
    """A new API token: the prefix says which application it is for (e.g. cm_, am_)."""
    return f"{prefix}{secrets.token_urlsafe(32)}"


def token_hash(token: str) -> str:
    """What is kept of a token. Tokens are long and random, so a plain SHA-256 is enough."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
