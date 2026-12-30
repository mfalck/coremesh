"""Errors, private files, strict JSON and address checks."""

import json
import os
import subprocess
import sys

import pytest

from coremesh import errors, files, jsondata, urls


def test_errors_are_domain_errors_and_builtin_kinds():
    assert issubclass(errors.ValidationError, ValueError) and issubclass(errors.NotFoundError, LookupError)
    for cls in (errors.ValidationError, errors.NotFoundError, errors.ConflictError, errors.AuthenticationError,
                errors.PermissionDenied):
        assert issubclass(cls, errors.DomainError)


def test_a_private_file_is_written_whole_and_never_overwritten_unasked(tmp_path):
    path = tmp_path / "sub" / "key.pem"
    files.write_private(path, b"one")
    assert path.read_bytes() == b"one"
    with pytest.raises(FileExistsError):
        files.write_private(path, b"two")
    files.write_private(path, b"two", overwrite=True)
    assert path.read_bytes() == b"two"
    assert not [p for p in path.parent.iterdir() if p.name.endswith(".tmp")]
    if sys.platform != "win32":
        assert os.stat(path).st_mode & 0o777 == 0o600


def test_a_symbolic_link_is_never_written_through(tmp_path):
    target, link = tmp_path / "target", tmp_path / "link"
    target.write_bytes(b"keep")
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("symbolic links need a privilege here")
    with pytest.raises(FileExistsError, match="symbolic link"):
        files.write_private(link, b"x", overwrite=True)
    assert target.read_bytes() == b"keep"


def test_reading_stops_at_the_limit(tmp_path):
    path = tmp_path / "big"
    path.write_bytes(b"x" * 11)
    assert files.read_at_most(str(path), 11) == b"x" * 11
    with pytest.raises(errors.ValidationError, match="larger than"):
        files.read_at_most(str(path), 10)


@pytest.mark.parametrize("content, why", [
    (b'{"a": 1, "a": 2}', "used twice"), (b'{"a": NaN}', "not a number"), (b'{"a": 1e400}', "too large"),
    (b"[1]", "must be a JSON object"), (b"\xff", "not UTF-8"), (b"{", "not valid JSON")])
def test_json_has_one_meaning_or_is_refused(content, why):
    with pytest.raises(errors.ValidationError, match=why):
        jsondata.loads_object(content)


def test_json_depth_and_byte_order_mark():
    assert jsondata.loads_object(b"\xef\xbb\xbf" + json.dumps({"a": [1]}).encode()) == {"a": [1]}
    deep = jsondata.MAX_DEPTH
    with pytest.raises(errors.ValidationError, match="too many levels"):
        jsondata.loads_object(b'{"a": ' + b"[" * deep + b"]" * deep + b"}")


@pytest.mark.parametrize("url, secure", [
    ("https://idp.example.org", True), ("http://localhost:8080", True), ("http://127.0.0.1", True),
    ("http://[::1]:8000", True), ("http://app.localhost", True), ("http://idp.example.org", False),
    ("ftp://localhost", False), ("", False), (None, False), ("https://", False)])
def test_secure_urls(url, secure):
    assert urls.is_secure_url(url) is secure


def test_origins():
    assert urls.check_origin("HTTPS://App.Example.com:443/") == "https://app.example.com"
    for bad in ("*", "https://app.example.com/path", "app.example.com"):
        with pytest.raises(ValueError):
            urls.check_origin(bad)


def test_the_core_needs_nothing_but_the_standard_library():
    """The modules without extras import no third-party package and no application."""
    code = ("import sys; import coremesh.errors, coremesh.files, coremesh.jsondata, coremesh.urls, coremesh.audit, "
            "coremesh.anchoring; "
            "bad = [m for m in ('starlette', 'fastapi', 'httpx', 'jwt', 'cryptography', 'asn1crypto', 'riskmesh', "
            "'contractmesh', 'assurancemesh') if m in sys.modules]; print(bad)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()
    assert out == "[]"


@pytest.mark.parametrize("url, shown", [
    ("postgresql+psycopg://risk:s3cr%40t@db:5432/risk", "postgresql+psycopg://risk:***@db:5432/risk"),
    ("postgresql://risk@db/risk", "postgresql://risk@db/risk"), ("sqlite:///a.db", "sqlite:///a.db"),
    ("postgresql://risk:a/b#c?d@e@db:5432/risk", "postgresql://risk:***@db:5432/risk"),
    ("postgresql://db/risk?user=r&password=s3cret&sslmode=require", "postgresql://db/risk?user=r&password=***&sslmode=require"),
    ("postgresql://db/risk?sslpassword=s3cret", "postgresql://db/risk?sslpassword=***"),
    ("host=db PASSWORD='s3 cret' dbname=risk", "host=db PASSWORD=*** dbname=risk"),
    ("postgresql://db:5432/risk?sslmode=require", "postgresql://db:5432/risk?sslmode=require"),
    ("", ""), (None, None)])
def test_a_password_in_an_address_is_never_shown(url, shown):
    assert urls.without_password(url) == shown


def test_a_csv_cell_is_never_a_formula():
    import datetime as dt

    from coremesh.export import cell, csv_text
    assert [cell(v) for v in ("=1+1", "+1", "-2", "@SUM(A1)", "ok", None, dt.date(2026, 1, 2))] == \
        ["'=1+1", "'+1", "'-2", "'@SUM(A1)", "ok", "", "2026-01-02"]
    assert csv_text([{"a": "=x", "b": 1, "c": "dropped"}], ["a", "b"]) == "a,b\n'=x,1\n"
    # Danish Excel splits at ; and at line breaks, also inside quotes
    assert cell("a;=1+1;b") == "a;'=1+1;b" and cell('a; "=1+1;b') == "a; \"'=1+1;b"
    assert cell("a\n=1+1") == "a\n'=1+1" and cell("a;-1+1") == "a;'-1+1" and cell("a\n- cmd|x!A0") == "a\n'- cmd|x!A0"
    for harmless in ("a;b", "one\n- two\n- three", "x = 1; y = 2", "a-b", "b@example.test; c@example.test"):
        assert cell(harmless) == harmless


def test_csv_for_a_danish_excel():
    import csv
    import datetime as dt
    import io
    from decimal import Decimal

    from coremesh.export import csv_text
    rows = [{"name": "Løn; drift", "share": 0.5, "left": -2, "cost": Decimal("-1.25"), "on": dt.date(2026, 12, 30),
             "ok": True, "none": None, "bad": "=1+1", "text": "x;=1+1"}]
    text = csv_text(rows, rows[0], danish_excel=True)
    read = next(csv.DictReader(io.StringIO(text), delimiter=";"))
    assert read == {"name": "Løn; drift", "share": "0,5", "left": "-2", "cost": "-1,25", "on": "2026-12-30", "ok": "True",
                    "none": "", "bad": "'=1+1", "text": "x;'=1+1"}
    assert csv_text(rows, ["share", "left"]) == "share,left\n0.5,'-2\n"          # as before
