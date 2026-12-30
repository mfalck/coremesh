"""Exports that are safe to open: a CSV cell is never run as a spreadsheet formula."""

import csv
import datetime as dt
import io
import re
from decimal import Decimal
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


def csv_text(rows: List[Dict[str, Any]], columns: Iterable[str], danish_excel: bool = False) -> str:
    """
    The rows as CSV. danish_excel: separated with ; and with 1234,5, since a Danish Excel puts each row of the other in
    one column and reads 1.5 as a date. It needs a BOM first to show æøå: write the file as utf-8-sig.
    """
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), extrasaction="ignore", lineterminator="\n",
                            delimiter=";" if danish_excel else ",")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: _danish(v) if danish_excel else cell(v) for k, v in row.items()})
    return buffer.getvalue()


def _danish(value: Any) -> str:
    """A number as a Danish Excel reads it, also a negative one; anything else as cell()."""
    number = isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)
    return str(value).replace(".", ",") if number else cell(value)
