"""Exports that are safe to open: a CSV cell is never run as a spreadsheet formula."""

import csv
import datetime as dt
import io
import re
from typing import Any, Dict, Iterable, List

FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")
# A spreadsheet that separates with ; (Danish and German Excel) splits a comma-separated line at every ; and at line
# breaks, also inside quotes, and what comes after can then start a formula. "- text" after a line break is a list, and
# is left alone unless it could call something.
SPLIT_START = re.compile(r"""([;\t\r\n][\s"']*)(?=[=+@]|-(?![ ][^;\t\r\n(|!]*(?:[;\t\r\n]|\Z)))""")


def cell(value: Any) -> str:
    """The text of a cell; what a spreadsheet would run as a formula gets a ' before it, also where it could be split."""
    text = "" if value is None else (value.isoformat() if isinstance(value, (dt.date, dt.datetime)) else str(value))
    text = SPLIT_START.sub(r"\1'", text)
    return "'" + text if text.startswith(FORMULA_STARTS) else text


def csv_text(rows: List[Dict[str, Any]], columns: Iterable[str]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: cell(v) for k, v in row.items()})
    return buffer.getvalue()
