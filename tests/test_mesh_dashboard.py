"""The dashboard across the three programs. The views are tested on answers made here; the last test needs the programs."""

import datetime as dt
import importlib.util
import json
import re
import sys
import threading
import urllib.error
import urllib.request
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import mesh_dashboard as board  # noqa: E402
import mesh_report as mesh  # noqa: E402
from test_mesh_report import TODAY, assurance_report, case, chain, dimension, installed, proof, test_run  # noqa: E402


def risk(key, unit, loss, *, level="Medium", **more):
    score = {"level": level, "annual_probability": 0.2, "expected_annual_loss": loss, "likelihood": 3, "impact": 4}
    return {"id": key, "name": f"Risk {key}", "business_unit_id": unit, "owner_id": None, "control_ids": [],
            "next_review": None, "updated_at": "2026-12-01T10:00:00", "scores": {"inherent": score, "residual": score}, **more}


def unit(key, *children, owner=None):
    return {"id": key, "name": f"Unit {key}", "risk_owner_id": owner, "children": list(children)}


def organisation(*units, appetite=()):
    return {"units": list(units), "people": [{"id": "p1", "name": "Ida"}], "management": {
        "cards": [{"key": "p90", "value": 4_567_000.0}], "tables": [{"key": "appetite", "rows": list(appetite)}]}}


def data(risks=(), units=(), appetite=(), **parts):
    made = {**case(risks=risks, **parts), **chain(), "organisation": organisation(*units, appetite=appetite)}
    for c in made["risk_controls"]:
        c.setdefault("implementation_status", "IMPLEMENTED")
    return made


def views(content, language="en", contract=None, period="2026-Q4"):
    return {v["key"]: v for v in board.status(content, period, contract, language, TODAY)["views"]}


def cards(view):
    return {c["label"]: c["value"] for c in view["cards"]}


def words(c):
    return c if isinstance(c, str) else c["t"]


def test_both_languages_have_every_text_and_every_view_can_be_shown():
    assert set(board.TEXTS["en"]) == set(board.TEXTS["da"])
    page = board.PAGE.read_text(encoding="utf-8")
    assert set(re.findall(r"(?:\bt|texts)\.(\w+)", page)) - {"title", "columns", "rows", "empty", "numbers", "chosen"} \
        <= set(board.TEXTS["en"])
    for language in board.TEXTS:
        for content in (data([risk("x1", "a", 10)], [unit("a")]), {**data(), "risks": None, "organisation": None, "chain": None}):
            for v in views(content, language).values():
                assert all(len(r["cells"]) == len(t["columns"]) for t in v["tables"] for r in t["rows"]), v["key"]


@pytest.mark.parametrize("compliance, applies, label", [
    ("COMPLIANT", "APPLICABLE", "Met"), ("PARTIALLY_COMPLIANT", "APPLICABLE", "Not or partly met"),
    ("NON_COMPLIANT", "APPLICABLE", "Not or partly met"), ("NOT_ASSESSED", "APPLICABLE", "Not known"),
    ("NOT_VERIFIED", "APPLICABLE", "Not known"), ("SOMETHING_NEW", "APPLICABLE", "Not known"),
    ("NOT_ASSESSED", "NOT_APPLICABLE", "Not applicable")])
def test_a_requirement_is_counted_once_and_what_is_not_known_is_said(compliance, applies, label):
    view = views(data(requirement={"compliance": compliance, "applicability": applies}))["requirements"]
    assert cards(view) == {"Met": "0", "Not or partly met": "0", "Not known": "0", "Not applicable": "0", label: "1"}


def test_a_control_without_proof_is_never_shown_as_in_order():
    row, = views(data(works=dimension("NOT_ASSESSED")))["controls"]["tables"][0]["rows"]
    assert not [c for c in row["cells"] if not isinstance(c, str) and c["l"] == "good"]
    row, = views(data(evidence=[proof()]))["controls"]["tables"][0]["rows"]
    assert row["cells"][3]["l"] == row["cells"][5]["l"] == "good"


def test_the_most_urgent_is_gathered_from_the_three_programs():
    finding = {"id": "f", "key": "F-1", "title": "Late", "severity": "HIGH", "owner": None, "due": "2026-12-01", "state": "OPEN",
               "control_id": "c1"}
    content = data([risk("x1", "a", 10)], [unit("a")], [["Cyber", "outside", 1.4]], tests=[test_run(result="FAILED")],
                   findings=[finding, {**finding, "id": "g", "state": "CLOSED"}], requirement={"compliance": "NON_COMPLIANT"})
    urgent = [words(r["cells"][1]) for r in views(content)["overview"]["tables"][0]["rows"]]
    assert urgent == ["F-1 Late", "5.1 Backup", "C-1 Backup", "Fjordby: 6.1", "Cyber"]


def test_one_contract_leaves_what_is_about_other_controls_out():
    other = {"id": "f", "key": "F-9", "title": "Other", "severity": "LOW", "owner": "Per", "due": None, "state": "OPEN",
             "control_id": "elsewhere"}
    content = data(findings=[other])
    assert len(views(content)["findings"]["tables"][0]["rows"]) == 1
    assert views(content, contract="K-1")["findings"]["tables"][0]["rows"] == []
    with pytest.raises(mesh.Stop, match="no contract K-7"):
        views(content, contract="K-7")


def test_a_unit_includes_those_below_and_no_risk_is_lost():
    risks = [risk("x1", "a", 1000, level="Very High", owner_id="p1"), risk("x2", "b", 200, level="High"), risk("x3", "closed", 30)]
    view = views(data(risks, [unit("a", unit("b", unit("c")), owner="p1"), unit("d")]))["risks"]
    units, listed = view["tables"][0]["rows"], view["tables"][1]["rows"]
    shown = {r["pick"]: [words(c) for c in r["cells"]] for r in units}
    assert shown["a"] == ["Unit a", "Ida", "2", "1", "1", "", "", "", "1", "1,200 DKK"]
    assert shown["b"][1:5] == ["None", "1", "", "1"] and shown["c"][2] == shown["d"][2] == "0"
    assert shown[board.NO_UNIT][0] == "Closed unit" and shown[board.NO_UNIT][2] == "1"
    assert [(r["pick"], r["depth"]) for r in units] == [("a", 0), ("b", 1), ("c", 2), ("d", 0), (board.NO_UNIT, 0)]
    # a chosen unit shows as many risks as it says it has
    for key, cells in shown.items():
        assert sum(key in r["in"] for r in listed) == int(cells[2])
    assert sum(map(sum, view["matrix"]["cells"])) == 3 and view["matrix"]["cells"][2][3] == 3
    assert cards(view)["Expected loss a year"] == "1,200 DKK" and cards(view)["A bad year (P90)"] == "4,600,000 DKK"


def test_only_a_control_in_place_counts_and_a_missing_appetite_is_not_zero():
    planned = [{"id": "c1", "risk_ids": ["x1"], "implementation_status": "PLANNED"}]
    said = cards(views(data([risk("x1", "a", 10)], [unit("a")], risk_controls=planned))["risks"])
    assert said["Risks without a control in place"] == "1" and said["Outside risk appetite"] == "?"
    said = cards(views(data([risk("x1", "a", 10)], [unit("a")]))["risks"])
    assert said["Risks without a control in place"] == "0"


@pytest.mark.parametrize("more, late", [
    ({"next_review": "2027-01-09"}, "1"), ({"next_review": "2027-01-10"}, "0"), ({"updated_at": "2025-11-01T08:00:00"}, "1"),
    ({"updated_at": "2025-11-01T08:00:00", "last_reviewed": "2026-06-01"}, "0"), ({}, "0")])
def test_a_review_is_late_by_riskmeshs_rule(more, late):
    assert cards(views(data([risk("x1", "a", 10, **more)], [unit("a")]))["risks"])["Review is late"] == late


def test_what_is_left_out_is_not_known_and_not_none():
    content = {**data(), "risks": None, "organisation": None, "chain": None}
    shown = views(content)
    assert cards(shown["overview"])["High or very high risks"] == cards(shown["overview"])[
        "Subcontractors with something to look at"] == "?"
    assert "left out" in shown["risks"]["tables"][0]["empty"] and "Not known" in shown["subcontractors"]["tables"][0]["empty"]


def test_the_periods_offered_begin_with_this_quarter():
    assert board.periods(dt.date(2027, 1, 10)) == ["2027-Q1", "2026-Q4", "2026-Q3", "2026-Q2", "2026-Q1", "2025-Q4", "2027", "2026"]
    assert all(mesh.period(p) for p in board.periods(TODAY))


@pytest.fixture
def served():
    answers = [data([risk("x1", "a", 10)], [unit("a")], reports=[assurance_report()])]

    def fetch():
        if not answers:
            raise mesh.Stop("RiskMesh is open.")
        return answers.pop()
    server, address = board.serve(board.Board(fetch, "2026-Q4", None, "da"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield address
    server.shutdown()
    server.server_close()


def ask(address, method="GET", **headers):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(urllib.request.Request(address, method=method, headers=headers), timeout=20) as a:
            return a.status, a.headers, a.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read().decode("utf-8")


def test_only_who_has_the_address_can_read(served):
    root = served.split("/", 3)
    for address in ("/".join([*root[:3], ""]), "/".join([*root[:3], "status"]), "/".join([*root[:3], "x" * 32, "status"])):
        assert ask(address)[0] == 404
    assert ask(served + "status", Host="mesh.example.test")[0] == 404          # another name that points at this computer
    code, headers, body = ask(served)
    assert code == 200 and headers["Cache-Control"] == "no-store" and headers["Referrer-Policy"] == "no-referrer"
    nonce, = set(re.findall(r'nonce="([^"]+)"', body))
    assert f"script-src 'nonce-{nonce}'" in headers["Content-Security-Policy"] and "{{" not in body
    assert "innerHTML" not in body and "Access-Control-Allow-Origin" not in headers


def test_what_was_read_stays_when_it_cannot_be_read_again(served):
    code, _, body = ask(served + "status")
    first = json.loads(body)
    assert code == 200 and first["contract"] == "" and first["period"] == "2026-Q4" and len(first["views"]) == 6
    code, _, body = ask(served + "read", "POST")
    assert code == 409 and json.loads(body)["error"] == "RiskMesh is open."
    assert json.loads(ask(served + "status")[2]) == first
    assert ask(served + "status?period=nonsense")[0] == ask(served + "status?contract=K-7")[0] == 400
    assert ask(served + "read")[0] == 404                                      # a link cannot make it read


def test_nothing_is_started_for_a_wrong_call(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mesh, "from_folder", lambda *a: pytest.fail("started"))
    for call, said in (([], "Give the folder"), ([str(tmp_path), "--contractmesh", "https://x"], "Give the folder"),
                       ([str(tmp_path), "--period", "soon"], "is not a period"),
                       (["--contractmesh", "https://x", "--assurancemesh", "https://y"], "--riskmesh, or --without-risks")):
        assert board.main(call) == 1 and said in capsys.readouterr().err


def test_the_address_goes_to_the_browser_and_not_to_the_window(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mesh, "from_folder", lambda *a: data([risk("x1", "a", 10)], [unit("a")]))
    monkeypatch.setattr(board.http.server.ThreadingHTTPServer, "serve_forever", lambda self: None)
    opened = []
    monkeypatch.setattr(board.webbrowser, "open", lambda address: opened.append(address) or True)
    monkeypatch.setattr(sys, "stdin", [])
    assert board.main([str(tmp_path)]) == 0 and len(opened) == 1
    said = capsys.readouterr()
    assert "open in the browser" in said.out and opened[0].split("/")[3] not in said.out + said.err
    monkeypatch.setattr(board.webbrowser, "open", lambda address: False)
    assert board.main([str(tmp_path)]) == 1 and "could not be opened" in capsys.readouterr().err


@pytest.mark.skipif(not installed, reason="needs the three programs")
def test_the_practice_case_from_the_folder_to_the_views(tmp_path):
    spec = importlib.util.spec_from_file_location("make_practice", ROOT / "examples" / "practice" / "make_practice.py")
    practice = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(practice)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        practice.make(tmp_path / "case")["rm"].repo.close()
    before = (tmp_path / "case" / "riskmesh.json").read_bytes()
    content = mesh.from_folder(tmp_path / "case", None, True, lambda cm, am, rm: board.read(cm, am, rm, None))
    assert (tmp_path / "case" / "riskmesh.json").read_bytes() == before                        # it only read
    shown = {v["key"]: v for v in board.status(content, "2026-Q4", "K-1", "en")["views"]}
    assert int(cards(shown["requirements"])["Met"]) == 3 and shown["overview"]["tables"][0]["rows"]
    assert len(shown["risks"]["tables"][1]["rows"]) == 3 and words(shown["risks"]["tables"][0]["rows"][0]["cells"][0]) == "Kundedrift"
    assert "P90" in " ".join(cards(shown["risks"]))
