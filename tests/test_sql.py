"""The audit log in the application's own database: written with the change, or neither is saved."""

import pytest

pytest.importorskip("sqlalchemy")
from sqlalchemy import MetaData, String, create_engine, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from coremesh import sql
from coremesh.errors import ValidationError


class Base(DeclarativeBase):
    metadata = MetaData()


class Thing(Base):
    __tablename__ = "things"
    __audited__ = True
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    secret: Mapped[str] = mapped_column(String(100), default="")


class Scratch(Base):
    __tablename__ = "scratch"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)


LOG = sql.audit_table(Base.metadata)


class AppSession(Session):
    pass


sql.audit_changes(AppSession, LOG, secret_fields=["secret"])


@pytest.fixture
def make(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'a.db').as_posix()}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, class_=AppSession)

    def session(actor="anna", **info):
        s = factory()
        s.info.update(actor=actor, **info)
        return s
    return session


def test_every_change_is_logged_with_who_and_why(make):
    with make(reason="first", correlation_id="c-1") as s, s.begin():
        s.add(Thing(id="t1", name="A", secret="pw"))
    with make("bo", actor_id="https://idp|bo") as s, s.begin():
        s.get(Thing, "t1").name = "B"
    with make() as s, s.begin():
        s.delete(s.get(Thing, "t1"))
        s.add(Scratch(id="x"))                  # not audited
    with make() as s:
        log = sql.entries(s, LOG)
        assert [(e["action"], e["actor"]) for e in log] == [("CREATE", "anna"), ("UPDATE", "bo"), ("DELETE", "anna")]
        assert log[0]["changes"]["secret"] == [None, "***"] and log[0]["reason"] == "first"
        assert log[0]["correlation_id"] == "c-1" and log[1]["actor_id"] == "https://idp|bo"
        assert log[1]["changes"] == {"name": ["A", "B"]}
        assert sql.verify(s, LOG)["ok"] and sql.entries(s, LOG, entity_id="t1", actor="bo")[0]["seq"] == 2


def test_no_change_without_an_actor(make):
    with make(actor=None) as s:
        s.add(Thing(id="t1", name="A"))
        with pytest.raises(ValidationError, match="who made it"):
            s.commit()
    with make() as s:
        assert s.get(Thing, "t1") is None and sql.entries(s, LOG) == []


def test_if_the_entry_cannot_be_written_the_change_is_not_saved(make, monkeypatch):
    with make() as s, s.begin():
        s.add(Thing(id="t1", name="A"))

    def broken(*args):
        raise OSError("disk full")
    monkeypatch.setattr(sql.audit, "record_hash", broken)
    with make() as s:
        s.get(Thing, "t1").name = "B"
        with pytest.raises(OSError):
            s.commit()
    monkeypatch.undo()
    with make() as s:
        assert s.get(Thing, "t1").name == "A" and len(sql.entries(s, LOG)) == 1


def test_two_writers_never_get_the_same_number(make):
    with make() as s, s.begin():
        s.add(Thing(id="t1", name="A"))
    with make() as s:
        s.connection().execute(LOG.insert().values(
            seq=2, id="x", timestamp="t", actor="x", action="X", entity_type="x", changes="{}", prev_hash="0", hash="0"))
        with pytest.raises(IntegrityError):
            s.connection().execute(LOG.insert().values(
                seq=2, id="y", timestamp="t", actor="y", action="Y", entity_type="y", changes="{}", prev_hash="0",
                hash="0"))


def test_an_altered_entry_shows(make):
    with make() as s, s.begin():
        s.add(Thing(id="t1", name="A"))
        s.add(Thing(id="t2", name="B"))
    with make() as s, s.begin():
        s.execute(update(LOG).where(LOG.c.seq == 1).values(actor="mallory"))
    with make() as s:
        report = sql.verify(s, LOG)
        assert not report["ok"] and report["errors"][0]["seq"] == 1


def test_events_that_change_no_row(make):
    with make() as s, s.begin():
        sql.append(s, LOG, "SIGN_IN_FAILED", "user", "anna", {"address": "10.0.0.1"})
    with make() as s:
        assert sql.entries(s, LOG)[0]["action"] == "SIGN_IN_FAILED"


def test_defaults_first_history_kept_and_a_private_file(tmp_path):
    import os

    from sqlalchemy import String
    from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

    from coremesh.errors import ConflictError

    class Base(sql.DefaultsFirst, DeclarativeBase):
        pass

    class Decision(Base):
        __tablename__ = "decisions"
        id: Mapped[str] = mapped_column(String(36), primary_key=True, default=sql.new_id)
        state: Mapped[str] = mapped_column(String(20), default="OPEN")
        note: Mapped[str] = mapped_column(String(20), default="")

    class History(Session):
        pass
    sql.keep_history(History, {Decision: {"note"}}, never_deleted=(Decision,))
    sessions = sql.open_database(f"sqlite:///{tmp_path / 'x.db'}", Base.metadata, History)
    d = Decision()
    assert d.state == "OPEN" and len(d.id) == 36          # before anything is written
    with pytest.raises(TypeError):
        Decision(colour="red")
    with sessions() as s, s.begin():
        s.add(d)
    with sessions() as s, s.begin():
        s.get(Decision, d.id).note = "looked at"           # allowed
    with pytest.raises(ConflictError, match="never changed"), sessions() as s, s.begin():
        s.get(Decision, d.id).state = "CLOSED"
    with pytest.raises(ConflictError, match="cannot be deleted"), sessions() as s, s.begin():
        s.delete(s.get(Decision, d.id))
    if os.name != "nt":
        assert oct(os.stat(tmp_path / "x.db").st_mode & 0o777) == "0o600"
    assert sql.aware(sql.now().replace(tzinfo=None)).tzinfo is not None
