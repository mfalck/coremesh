"""
An audit log kept in the application's own SQL database, written in the same transaction as the change
(needs `coremesh[sql]`: SQLAlchemy 2).

Mark a mapped class with `__audited__ = True` and call `audit_changes(session_factory, table)` once.
Every insert, update and delete of such an object then writes an entry in `table` when the session
flushes, inside the same transaction: if the entry cannot be written, the change is not saved either.

Who did it, and why, are taken from `session.info`: `actor` (required: a change with no actor is
refused), `actor_id`, `on_behalf_of`, `reason` and `correlation_id`.

Each entry holds the hash of the one before (coremesh.audit), so altering, removing or reordering
entries shows. Two writers can never get the same number: `seq` is the primary key, so the second
transaction fails and nothing of it is saved.
"""

import datetime as dt
import json
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

from sqlalchemy import Column, Integer, MetaData, String, Table, Text, event, inspect, select
from sqlalchemy.orm import Session, class_mapper

from . import audit
from .errors import ValidationError

# Frozen: adding a field changes the hash of every entry written before. A new field gets HASHED_FIELDS_V2.
HASHED_FIELDS_V1: Sequence[str] = (
    "seq", "id", "timestamp", "actor", "actor_id", "on_behalf_of", "action", "entity_type", "entity_id", "changes",
    "reason", "correlation_id", "prev_hash")
SECRET = "***"


def audit_table(metadata: MetaData, name: str = "audit_log") -> Table:
    return Table(
        name, metadata,
        Column("seq", Integer, primary_key=True, autoincrement=False),
        Column("id", String(36), nullable=False, unique=True),
        Column("timestamp", String(40), nullable=False),
        Column("actor", String(200), nullable=False),
        Column("actor_id", String(300)),
        Column("on_behalf_of", String(300)),
        Column("action", String(20), nullable=False),
        Column("entity_type", String(80), nullable=False),
        Column("entity_id", String(80)),
        Column("changes", Text, nullable=False),
        Column("reason", Text),
        Column("correlation_id", String(100)),
        Column("prev_hash", String(64), nullable=False),
        Column("hash", String(64), nullable=False),
    )


def _plain(value: Any) -> Any:
    if isinstance(value, (dt.date, dt.datetime)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _changes(obj: Any, action: str, secret: Iterable[str]) -> Dict[str, List[Any]]:
    state = inspect(obj)
    hidden = set(secret)
    out: Dict[str, List[Any]] = {}
    for attr in state.mapper.column_attrs:
        key = attr.key
        history = state.attrs[key].history
        if action == "CREATE":
            before, after = None, getattr(obj, key)
        elif action == "DELETE":
            before, after = getattr(obj, key), None
        else:
            if not history.has_changes():
                continue
            before = history.deleted[0] if history.deleted else None
            after = history.added[0] if history.added else None
        if action != "UPDATE" and after is None and before is None:
            continue
        if key in hidden:
            before, after = (SECRET if before else None), (SECRET if after else None)
        out[key] = [_plain(before), _plain(after)]
    return out


def append(session: Session, table: Table, action: str, entity_type: str, entity_id: Optional[str],
           changes: Dict[str, Any], now: Optional[Callable[[], dt.datetime]] = None) -> Dict[str, Any]:
    """Writes one entry after the newest, in the session's transaction. Also for events that change no row
    (a sign-in, a refused action, an export)."""
    import uuid
    info = session.info
    actor = info.get("actor")
    if not actor:
        raise ValidationError("A change must say who made it (session.info['actor']).")
    head = session.connection().execute(
        select(table.c.seq, table.c.hash).order_by(table.c.seq.desc()).limit(1)).first()
    stamp = (now or (lambda: dt.datetime.now(dt.timezone.utc)))()
    entry: Dict[str, Any] = {
        "seq": (head.seq + 1) if head else 1, "id": str(uuid.uuid4()), "timestamp": stamp.isoformat(),
        "actor": str(actor), "actor_id": info.get("actor_id"), "on_behalf_of": info.get("on_behalf_of"),
        "action": action, "entity_type": entity_type, "entity_id": entity_id,
        "changes": audit.canonical(changes), "reason": info.get("reason"),
        "correlation_id": info.get("correlation_id"), "prev_hash": head.hash if head else audit.GENESIS}
    entry["hash"] = audit.record_hash(entry, HASHED_FIELDS_V1)
    session.connection().execute(table.insert().values(**entry))
    return entry


def audit_changes(session_class: Any, table: Table, secret_fields: Iterable[str] = ()) -> None:
    """Writes an entry for every change of an object whose class has `__audited__ = True`, when the session
    flushes. `secret_fields` (e.g. a password hash) are recorded only as changed, never with their value."""
    secret = tuple(secret_fields)

    @event.listens_for(session_class, "after_flush")
    def _record(session: Session, _context: Any) -> None:
        work = [("CREATE", o) for o in session.new] + [("UPDATE", o) for o in session.dirty] + \
               [("DELETE", o) for o in session.deleted]
        for action, obj in work:
            if not getattr(type(obj), "__audited__", False):
                continue
            if action == "UPDATE" and not session.is_modified(obj, include_collections=False):
                continue
            changes = _changes(obj, action, secret)
            if action == "UPDATE" and not changes:
                continue
            ident = inspect(obj).identity
            entity_id = str(ident[0]) if ident and len(ident) == 1 else getattr(obj, "id", None)
            append(session, table, action, getattr(type(obj), "__audit_name__", type(obj).__name__), entity_id,
                   changes)


def entries(session: Session, table: Table, entity_type: Optional[str] = None, entity_id: Optional[str] = None,
            actor: Optional[str] = None, since: Optional[str] = None, until: Optional[str] = None,
            limit: Optional[int] = None) -> List[Dict[str, Any]]:
    """The entries, oldest first, filtered on what is given."""
    query = select(table).order_by(table.c.seq)
    for column, value in (("entity_type", entity_type), ("entity_id", entity_id), ("actor", actor)):
        if value is not None:
            query = query.where(table.c[column] == value)
    if since:
        query = query.where(table.c.timestamp >= since)
    if until:
        query = query.where(table.c.timestamp < until)
    if limit:
        query = query.limit(limit)
    rows = [dict(r._mapping) for r in session.execute(query)]
    for r in rows:
        r["changes"] = json.loads(r["changes"])
    return rows


class _Row:
    def __init__(self, data: Dict[str, Any]):
        self.__dict__.update(data)
        self.data = data


def verify(session: Session, table: Table) -> Dict[str, Any]:
    """Whether the chain is intact: {"ok", "entries", "head_hash", "errors"}."""
    rows = [_Row(dict(r._mapping)) for r in session.execute(select(table).order_by(table.c.seq))]
    errors = audit.verify_chain(rows, lambda r: audit.record_hash(r.data, HASHED_FIELDS_V1))
    return {"ok": not errors, "entries": len(rows), "head_hash": rows[-1].data["hash"] if rows else audit.GENESIS,
            "errors": errors}


# -- the parts every application's model has ----------------------------------------------------------------

def new_id() -> str:
    """A stable id another application can refer to: a UUID as text."""
    import uuid
    return str(uuid.uuid4())


def now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def aware(value: Optional[dt.datetime]) -> Optional[dt.datetime]:
    """A time as UTC with its zone: SQLite gives times back without it."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=dt.timezone.utc)
    return value


class DefaultsFirst:
    """
    A mixin for the declarative base: column defaults are set when the object is made, not when it is
    written, so the application's rules see them. Unknown fields are refused.
    """

    def __init__(self, **values: Any) -> None:
        for column in class_mapper(type(self)).columns:
            default: Any = column.default
            if column.key in values or default is None:
                continue
            if getattr(default, "is_scalar", False):
                values[column.key] = default.arg
            elif getattr(default, "is_callable", False):
                values[column.key] = default.arg(None)
        cls = type(self)
        for key, value in values.items():
            if not hasattr(cls, key):
                raise TypeError(f"{key!r} is not a field of {cls.__name__}")
            setattr(self, key, value)


def keep_history(session_class: Any, frozen: Dict[Any, Iterable[str]], never_deleted: Sequence[Any]) -> None:
    """
    Records of what was assessed are never changed or deleted: a new one is recorded instead. `frozen`
    maps a class to the fields that may still change (that it was replaced, or needs review).
    """
    from .errors import ConflictError
    allowed_by_class = {cls: set(fields) | {"updated_at"} for cls, fields in frozen.items()}
    kept = tuple(never_deleted)

    @event.listens_for(session_class, "before_flush")
    def _keep(session: Session, _context: Any, _instances: Any) -> None:
        for obj in session.dirty:
            allowed = allowed_by_class.get(type(obj))
            if allowed is None or not session.is_modified(obj, include_collections=False):
                continue
            state = inspect(obj)
            changed = {a.key for a in state.mapper.column_attrs if state.attrs[a.key].history.has_changes()}
            if changed - allowed:
                raise ConflictError(f"A {type(obj).__name__} is never changed once recorded; record a new one "
                                    f"instead (tried to change {', '.join(sorted(changed - allowed))}).")
        for obj in session.deleted:
            if kept and isinstance(obj, kept):
                raise ConflictError(f"A {type(obj).__name__} is kept as history and cannot be deleted.")


def open_database(url: str, metadata: MetaData, session_class: Any) -> Any:
    """
    Opens (and creates) the application's database. SQLite gets foreign keys on, and a new file is made
    readable by its owner only.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    engine = create_engine(url, future=True)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def _foreign_keys(dbapi_connection: Any, _record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    metadata.create_all(engine)
    if engine.dialect.name == "sqlite" and url.startswith("sqlite:///") and url != "sqlite:///:memory:":
        from .files import make_private_if_exists
        make_private_if_exists(url[len("sqlite:///"):])
    return sessionmaker(engine, class_=session_class, expire_on_commit=False)
