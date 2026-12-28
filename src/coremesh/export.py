"""Exports that are safe to open: a CSV cell is never run as a spreadsheet formula, and never split in two."""

import csv
import datetime as dt
import io
from typing import Any, Dict, Iterable, List

FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def cell(value: Any) -> str:
    """The text of a cell; one that a spreadsheet would run as a formula gets a ' before it."""
    text = "" if value is None else (value.isoformat() if isinstance(value, (dt.date, dt.datetime)) else str(value))
    return "'" + text if text.startswith(FORMULA_STARTS) else text


def csv_text(rows: List[Dict[str, Any]], columns: Iterable[str]) -> str:
    """Every cell in quotes: a spreadsheet that separates with ; (Danish and German Excel) would otherwise split a text
    with a ; in it, and what comes after it could be a formula."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), extrasaction="ignore", lineterminator="\n",
                            quoting=csv.QUOTE_ALL)
    writer.writeheader()
    for row in rows:
        writer.writerow({k: cell(v) for k, v in row.items()})
    return buffer.getvalue()
