"""Checking values from callers the same way in every application: a vocabulary, a date, a reference."""

import datetime as dt
from typing import Any, Dict, Optional, Sequence

from .errors import ValidationError

# The applications that can be referred to. A reference is {app, type, id, label}: the id is the owning
# application's stable id, the label what it was called when the reference was made.
APPS = ("riskmesh", "contractmesh", "assurancemesh")


def one_of(value: Any, allowed: Sequence[str], what: str) -> str:
    if value not in allowed:
        raise ValidationError(f"{what} must be one of {', '.join(allowed)} (got {value!r}).")
    return str(value)


def date_of(value: Any, what: str) -> Optional[dt.date]:
    """A date from a date or ISO text; empty is None."""
    if value is None or value == "":
        return None
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError(f"{what} must be a date (YYYY-MM-DD), not {value!r}.") from None


def ref(value: Any, what: str = "The reference", app: Optional[str] = None,
        types: Optional[Sequence[str]] = None) -> Dict[str, Any]:
    """A reference to something another application owns, checked and with only its four keys."""
    if not isinstance(value, dict):
        raise ValidationError(f"{what} must be an object with app, type, id and label.")
    out = {k: value.get(k) for k in ("app", "type", "id", "label")}
    if not (isinstance(out["id"], str) and out["id"].strip() and isinstance(out["type"], str) and out["type"]):
        raise ValidationError(f"{what} needs a type and an id.")
    one_of(out["app"], APPS, f"{what}'s app")
    if app and out["app"] != app:
        raise ValidationError(f"{what} must be in {app}.")
    if types:
        one_of(out["type"], types, f"{what}'s type")
    out["label"] = str(out["label"])[:300] if out["label"] is not None else None
    return out
