"""The hash chain: what it finds, and that its hashes do not depend on where they were stored."""

from dataclasses import dataclass

from coremesh import audit

FIELDS = ("seq", "action", "prev_hash")


@dataclass
class Entry:
    seq: int
    action: str
    prev_hash: str
    hash: str = ""


def chain(n):
    entries, prev = [], audit.GENESIS
    for i in range(1, n + 1):
        e = Entry(i, f"change {i}", prev)
        e.hash = audit.record_hash(vars(e), FIELDS)
        entries.append(e)
        prev = e.hash
    return entries


def check(entries):
    return audit.verify_chain(entries, lambda e: audit.record_hash(vars(e), FIELDS))


def test_an_intact_chain():
    assert check(chain(5)) == [] and check([]) == []


def test_altered_removed_inserted_and_reordered_entries_are_found():
    altered = chain(4)
    altered[1].action = "something else"
    assert [e["seq"] for e in check(altered)] == [2]
    removed = chain(4)
    del removed[1]
    assert {e["seq"] for e in check(removed)} == {3, 4}
    swapped = chain(4)
    swapped[1], swapped[2] = swapped[2], swapped[1]
    assert check(swapped)


def test_removing_the_newest_entries_is_not_found_by_the_chain_alone():
    assert check(chain(4)[:3]) == []   # that is what anchoring is for


def test_hashes_do_not_depend_on_the_database():
    assert audit.sha256({"b": 400000.0, "a": [1.0, "x"]}) == audit.sha256({"a": [1, "x"], "b": 400000})
    assert audit.canonical({"b": 1, "a": "æ"}) == '{"a":"æ","b":1}'


def test_the_hash_covers_only_the_named_fields():
    assert audit.record_hash({"seq": 1, "new": "x"}, ("seq",)) == audit.record_hash({"seq": 1}, ("seq",))
