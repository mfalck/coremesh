"""
A tamper-evident audit chain: each entry holds the hash of the one before.

Everything is hashed as canonical JSON (sorted keys, no whitespace) so the result is identical whichever
database stored the data. Integral floats are written as integers because some databases return 400000
as 400000.0.

The application owns the entries and where they are stored. It writes an entry in the same transaction
as the change it records, so a change is never saved without its entry. This module hashes and checks.
"""

import hashlib
import json
from typing import Any, Callable, Dict, Iterable, List, Mapping, Sequence

GENESIS = "0" * 64  # prev_hash of the first entry


def _normalise(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, dict):
        return {str(k): _normalise(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_normalise(v) for v in value]
    return value


def canonical(value: Any) -> str:
    return json.dumps(_normalise(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha256(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def record_hash(record: Mapping[str, Any], hashed_fields: Sequence[str]) -> str:
    """Hash of an entry over `hashed_fields`. Freeze that list: adding a field to it changes the hash of every
    entry written before. A field that needs protecting later gets a new list and a hash version."""
    return sha256({k: record.get(k) for k in hashed_fields})


def verify_chain(entries: Iterable[Any], hash_of: Callable[[Any], str]) -> List[Dict[str, Any]]:
    """
    The breaks in a chain of entries with `seq` (1, 2, ...), `prev_hash` and `hash`, in order of seq;
    `hash_of` recalculates an entry's hash. Finds altered, removed, inserted and reordered entries,
    but not the newest ones removed from the end: anchor the head for that (coremesh.anchoring).
    """
    errors: List[Dict[str, Any]] = []
    prev = GENESIS
    for expected_seq, e in enumerate(entries, start=1):
        if e.seq != expected_seq:
            errors.append({"seq": e.seq, "error": f"expected entry {expected_seq}: entries missing or inserted"})
        if e.prev_hash != prev:
            errors.append({"seq": e.seq, "error": "prev_hash does not match the previous entry"})
        if hash_of(e) != e.hash:
            errors.append({"seq": e.seq, "error": "entry content was altered (hash mismatch)"})
        prev = e.hash
    return errors
