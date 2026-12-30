"""The report across the three programs. The rules are tested on answers made here; the last tests need the programs."""

import datetime as dt
import http.server
import importlib.util
import io
import re
import sqlite3
import sys
import threading
import warnings
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import mesh_report as mesh  # noqa: E402
import mesh_report_files as files  # noqa: E402

installed = all(importlib.util.find_spec(m) for m in ("contractmesh", "assurancemesh", "riskmesh"))
Q4 = (dt.date(2026, 10, 1), dt.date(2026, 12, 31))
TODAY = dt.date(2027, 1, 10)


def dimension(conclusion="EFFECTIVE", **more):
    return {"conclusion": conclusion, "on_current_version": True, "overdue_review": False, "failed_tests_since": 0,
            "weak_basis": [], "not_assessed_in": [], **more}


def case(*, frequency="MONTHLY", works=None, evidence=(), tests=(), findings=(), reports=(), missing=(), mapping=(),
         requirement=(), risk_controls=None, risks=()):
    status = {"control": {"id": "c1", "label": "C-1 Backup"}, "state": "ACTIVE", "dimensions": {
        "DESIGN": dimension(), "IMPLEMENTATION": dimension(), "OPERATING_EFFECTIVENESS": works or dimension()}}
    r = {"requirement": {"id": "r1", "key": "5.1", "title": "Backup", "contract_id": "k1", "owner": "Drift"},
         "version": {"id": "v2", "text": "=1+1 & <b>daily</b>\x0b"}, "applicability": "APPLICABLE", "compliance": "COMPLIANT",
         "compliance_on_version": True, "needs_review": None, "newer_source": None,
         "assessment": {"assessed_on": "2026-12-01", "assessed_by": "Ida", "needs_review": None, "evidence_ids": []},
         **dict(requirement)}
    m = {"control": {"id": "c1", "type": "control", "label": "old name"}, "ended": False, "review": "REVIEWED",
         "needs_review": None, "version_id": "v2", "kind": "IMPLEMENTS", "coverage": "FULL", **dict(mapping)}
    return {"project": {"key": "P", "name": "Pension"}, "contracts": [{"id": "k1", "key": "K-1", "name": "Drift"}],
            "contract": None, "requirements": [r], "details": {"r1": {"mappings": [m], "gaps": [], "risks": []}},
            "contract_evidence": [], "status": {"c1": status}, "controls": {"c1": {
                "control": {"frequency": frequency}, "implementations": [], "evidence": list(evidence), "tests": list(tests),
                "missing_periods": list(missing)}},
            "objectives": {}, "findings": list(findings), "reports": list(reports), "risks": list(risks),
            "risk_controls": [{"id": "c1", "risk_ids": ["x1"]}] if risk_controls is None else risk_controls,
            "currency": "DKK", "syncs": [], "heads": {"contractmesh": {"entries": 3, "ok": True}}}


def proof(**more):
    return {"title": "Backuprapport", "reference": "arkiv/1", "state": "REVIEWED", "period_start": "2026-10-01",
            "period_end": "2026-10-31", "expires": None, **more}


def test_run(**more):
    return {"result": "PASSED", "performed_on": "2026-11-05", "period_start": None, "period_end": None,
            "dimension": "OPERATING_EFFECTIVENESS", "description": "", **more}


test_run.__test__ = False


def notes(data, span=Q4):
    row = mesh.build(data, span, TODAY)["requirements"][0]
    return [n[0] for n in row["notes"]], [n[0] for c in row["controls"] for n in c["notes"]]


@pytest.mark.parametrize("text, first, last", [
    ("2026", "2026-01-01", "2026-12-31"), ("2026-H2", "2026-07-01", "2026-12-31"), ("2026-q1", "2026-01-01", "2026-03-31"),
    ("2028-02", "2028-02-01", "2028-02-29"), ("2026-10-05..2026-10-05", "2026-10-05", "2026-10-05")])
def test_a_period_can_be_written_as_people_do(text, first, last):
    assert [d.isoformat() for d in mesh.period(text)] == [first, last]


@pytest.mark.parametrize("text", ["2026-13", "2026-Q5", "0000", "last year", "2026-12-31..2026-01-01", "2026-10-01..", ""])
def test_what_is_not_a_period_is_refused(text):
    with pytest.raises(mesh.Stop, match="is not a period"):
        mesh.period(text)


def test_reviewed_proof_in_the_period_leaves_nothing_to_say():
    risk = {"id": "x1", "name": "Nedbrud", "scores": {"residual": {"level": "High", "annual_probability": 0.004,
                                                                     "expected_annual_loss": 190_111.4}}}
    data = case(evidence=[proof()], risks=[risk])
    assert notes(data) == ([], [])
    assert mesh.build(data, Q4, TODAY)["requirements"][0]["controls"][0]["label"] == "C-1 Backup"    # its name today


@pytest.mark.parametrize("evidence, tests, reports", [
    ([], [], []),
    ([proof(period_start="2026-07-01", period_end="2026-09-30")], [], []),                 # another period
    ([proof(period_start=None, period_end=None)], [], []),                                  # nobody can say which
    ([proof(state="INSUFFICIENT")], [], []),
    ([proof(state="EXPIRED")], [], []),
    ([proof(expires="2026-09-30")], [], []),
    ([], [test_run(result="FAILED")], []),
    ([], [test_run(result="NOT_PERFORMED")], []),
    ([], [test_run(dimension="DESIGN")], []),                                               # not that it was carried out
    ([], [test_run(performed_on="2027-01-05", period_start="2026-07-01", period_end="2026-07-31")], []),
    ([], [], [("TYPE_1", "UNQUALIFIED")]), ([], [], [("TYPE_2", "ADVERSE")])])
def test_what_does_not_show_that_the_control_worked_in_the_period(evidence, tests, reports):
    reports = [{"title": "ISAE", "reference": "a", "control_ids": ["c1"], "report_type": t, "opinion": o, "reviewed_on": None,
                "period_start": "2026-01-01", "period_end": "2026-12-31"} for t, o in reports]
    assert "NO_PROOF" in notes(case(evidence=evidence, tests=tests, reports=reports))[1]


def test_a_failed_test_is_said_beside_other_proof():
    said = notes(case(evidence=[proof()], tests=[test_run(result="FAILED")]))[1]
    assert "TEST_FAILED" in said and "NO_PROOF" not in said


def test_proof_nobody_has_reviewed_is_said():
    assert "PROOF_UNREVIEWED" in notes(case(evidence=[proof(state="REGISTERED")]))[1]
    assert "PROOF_UNREVIEWED" in notes(case(evidence=[proof(corrected_since_review=True)]))[1]


def test_a_yearly_control_is_not_missing_in_the_quarter_after():
    earlier = [test_run(performed_on="2026-08-05")]
    row = mesh.build(case(frequency="YEARLY", tests=earlier), Q4, TODAY)["requirements"][0]["controls"][0]
    assert ("PROOF_EARLIER", "2026-08-05") in row["notes"]
    assert "NO_PROOF" in notes(case(frequency="MONTHLY", tests=earlier))[1]
    assert "NO_PROOF" in notes(case(frequency="YEARLY", tests=[test_run(performed_on="2025-08-05")]))[1]
    quarterly = case(frequency="QUARTERLY", tests=[test_run(performed_on="2026-09-30")])
    assert "NO_PROOF" in notes(quarterly)[1]                                        # a whole quarter has one
    assert "PROOF_EARLIER" in notes(quarterly, mesh.period("2026-10"))[1]
    for whole in ("2026-Q1", "2027-H1", "2027"):
        assert "NO_PROOF" in notes(case(frequency={"Q": "QUARTERLY", "H": "HALF_YEARLY"}.get(whole[5:6], "YEARLY"),
                                        tests=[test_run(performed_on="2025-12-31"), test_run(performed_on="2026-12-31")]
                                        if whole != "2026-Q1" else [test_run(performed_on="2025-12-31")]),
                                   mesh.period(whole))[1]


def test_what_is_missing_or_changed_around_the_control_is_said():
    late = {"id": "f1", "key": "F-1", "title": "For sent", "severity": "HIGH", "control_id": "c1", "due": "2026-12-01",
            "state": "OPEN", "owner": None}
    said = notes(case(evidence=[proof()], works=dimension("INEFFECTIVE", failed_tests_since=1), findings=[late],
                      missing=[{"period": "2026-11", "start": "2026-11-01", "end": "2026-11-30"}],
                      mapping={"version_id": "v1"}, risk_controls=[]))[1]
    assert said == ["MAPPING_FLAGGED", "NOT_EFFECTIVE", "BASIS_WEAK", "MISSING_PERIODS", "FINDING_LATE", "NOT_IN_RISKMESH"]
    assert "FINDING_LATE" not in notes(case(findings=[{**late, "state": "RISK_ACCEPTED"}]))[1]
    assert mesh.build(case(findings=[{**late, "state": "CLOSED"}]), Q4, TODAY)["requirements"][0]["controls"][0]["findings"] == []
    data = case()
    data["controls"], data["status"] = {}, {}
    assert notes(data)[1] == ["CONTROL_UNKNOWN"]


def test_what_is_missing_or_changed_around_the_requirement_is_said():
    assert notes(case(requirement={"applicability": "PENDING_CLARIFICATION", "compliance": "NOT_VERIFIED",
                                   "compliance_on_version": False, "needs_review": "changed", "newer_source": "v3"},
                      mapping={"ended": True}))[0] == [
        "APPLICABILITY_OPEN", "NOT_CONCLUDED", "OLD_VERSION", "CONCLUSION_FLAGGED", "NEWER_SOURCE", "NO_CONTROL"]
    assert notes(case(requirement={"applicability": "NOT_APPLICABLE"})) == ([], [])


def test_a_finding_on_nothing_in_the_report_is_not_left_out():
    other = {"id": "f9", "key": "F-9", "title": "Andet", "severity": "LOW", "control_id": None, "due": None, "state": "OPEN"}
    assert [f["key"] for f in mesh.build(case(findings=[other]), Q4, TODAY)["other_findings"]] == ["F-9"]


@pytest.mark.parametrize("kind", [".docx", ".xlsx"])
def test_a_report_on_one_contract_does_not_list_what_others_have(kind):
    if kind == ".xlsx":
        pytest.importorskip("openpyxl")

    def text(report):
        with zipfile.ZipFile(io.BytesIO(mesh.files.WRITERS[kind](report, "en"))) as z:
            return "".join(z.read(n).decode("utf-8") for n in z.namelist() if n.endswith(".xml"))
    other = {"id": "f9", "key": "F-9", "title": "Hole at B", "severity": "HIGH", "owner": None, "due": None,
             "state": "OPEN", "control_id": "another"}
    data = case(findings=[other])
    assert "Hole at B" in text(mesh.build(data, Q4, TODAY))      # in the report on everything
    data["contract"] = {"id": "k", "key": "K-1", "name": "A"}
    report = mesh.build(data, Q4, TODAY)
    assert report["other_findings"] == [] and report["left_out"] == 1
    assert "Hole at B" not in text(report)


def test_proof_of_another_contract_is_not_read_into_the_report():
    ours, theirs = {"id": "r1", "contract_id": "k1"}, ["r2"]
    answers = {"/api/v1/projects/P/contracts": [{"id": "k1", "key": "K-1"}, {"id": "k2", "key": "K-2"}],
               "/api/v1/projects/P/requirements?contract=K-1": [{"requirement": ours, "assessment": {"evidence_ids": ["d"]}}],
               "/api/v1/requirements/r1": {"mappings": []}, "/api/v1/projects/P": {},
               "/api/v1/evidence?project=P": [{"id": "a", "requirement_ids": ["r1"]}, {"id": "b", "requirement_ids": theirs},
                                              {"id": "c", "requirement_ids": []}, {"id": "d", "requirement_ids": theirs}]}
    data = mesh._read(answers.__getitem__, lambda path: [], None, "P", "K-1")
    assert [e["id"] for e in data["contract_evidence"]] == ["a", "c", "d"]


def chain(**more):
    x = {"supplier": {"id": "s1", "name": "Fjordby", "tier": "CRITICAL"}, "contracts": [{"key": "U-1"}], "in_force": True,
         "until": "2027-06-30", "ends_before": [{"key": "K-1"}], "subcontractors": [{"id": "s2", "name": "Klippe"}],
         "next_review": "2026-12-01", "exit_plan": False, "exit_tested": None, "requirements": [
             {"key": "6.1", "title": "Notice", "state": "LOOSER", "passed_on_to": [{"key": "U-5.1"}], "not_needed": None,
              "comparisons": [{"what": "Notice", "ours": {"comparison": "AT_MOST", "value": 4, "unit": "HOURS"},
                               "theirs": {"comparison": "AT_MOST", "value": 24, "unit": "HOURS"}}]},
             {"key": "7.3", "title": "Exit", "state": "NOT_NEEDED", "passed_on_to": [], "comparisons": [],
              "not_needed": {"reason": "Ours only"}}], **more}
    x["counts"] = {s: sum(r["state"] == s for r in x["requirements"]) for s in files.STATE_ORDER}
    return {"chain": {"suppliers": [x]}, "services": [{"id": "v1", "name": "Payroll", "supplier_ids": ["s1"]}],
            "customers": [{"id": "k", "name": "Nordlys"}], "agreements": [{"customer_id": "k", "service_ids": ["v1"]}],
            "shared": [{"name": "Same team", "reason": "One team", "supplier_id": "s1"}]}


def assurance_report(**more):
    return {"title": "ISAE 3402", "subject": {"id": "s1"}, "opinion": "UNQUALIFIED", "report_type": "TYPE_2",
            "period_start": "2026-01-01", "period_end": "2026-12-31", "bridge_until": None, "carve_outs": None,
            "reviewed_on": "2027-01-05", "reviewed_by": "Ida", "exceptions": [], "control_ids": [], **more}


def subcontractor(more=None, **parts):
    data = {**case(**parts), **chain(**(more or {}))}
    data["controls"]["c1"]["implementations"] = [{"supplier": {"id": "s1"}, "state": "IMPLEMENTED"}]
    x, = mesh.build(data, Q4, TODAY)["subcontractors"]
    return x, dict(x["notes"])


def test_a_subcontractor_is_gathered_from_the_three_programs():
    x, said = subcontractor(reports=[assurance_report()], evidence=[proof()])
    assert x["services"] == ["Payroll"] and x["customers"] == ["Nordlys"] and x["shared"][0]["name"] == "Same team"
    assert [c["label"] for c in x["controls"]] == ["C-1 Backup"] and x["controls"][0]["proof"]
    assert said == {"SUB_ENDS_FIRST": "K-1", "SUB_LOOSER": "6.1", "SUB_REVIEW_LATE": "2026-12-01", "SUB_NO_EXIT": "",
                    "SUB_CHAIN_NO_REPORT": "Klippe"}


def test_what_an_assurance_report_does_not_cover_is_said():
    assert "SUB_NO_REPORT" in subcontractor()[1]
    old = assurance_report(period_end="2026-09-30", reviewed_on=None, carve_outs="Klippe")
    said = subcontractor(reports=[old])[1]
    assert said["SUB_REPORT_ENDED"] == "2026-09-30" and said["SUB_CARVED_OUT"] == "Klippe"
    assert said["SUB_REPORT_UNREVIEWED"] == "ISAE 3402"
    assert "SUB_REPORT_ENDED" not in subcontractor(reports=[{**old, "bridge_until": "2026-12-31"}])[1]


def test_subcontractors_are_not_in_a_report_on_one_contract_and_an_older_contractmesh_is_said():
    report = mesh.build(case(), Q4, TODAY)
    assert report["subcontractors"] is None and report["chain_unknown"]
    report = mesh.build({**case(), "contract": {"id": "k1", "key": "K-1", "name": "Drift"}}, Q4, TODAY)
    assert report["subcontractors"] is None and not report["chain_unknown"]


@pytest.mark.parametrize("language", ["en", "da"])
def test_every_note_and_value_has_a_text_and_both_files_can_be_read(language):
    texts = files.TEXTS[language]
    assert set(texts) == set(files.TEXTS["en"])
    source = (ROOT / "tools" / "mesh_report.py").read_text(encoding="utf-8")
    codes = set(re.findall(r'\(\("([A-Z_]+)", ', source)) | {"PROOF_EARLIER", "NO_PROOF", "MAPPING_FLAGGED"}
    assert len(codes) > 20 and {f"n_{c}" for c in codes} == {k for k in texts if k.startswith("n_")}
    report = mesh.build({**case(evidence=[proof(title="a & b <c>\x00")]), **chain()}, Q4, TODAY)
    pytest.importorskip("openpyxl").load_workbook(io.BytesIO(files.to_excel(report, language)))
    with zipfile.ZipFile(io.BytesIO(files.to_word(report, language))) as z:
        for name in z.namelist():
            ElementTree.fromstring(z.read(name))
        assert "a &amp; b &lt;c&gt;" in z.read("word/document.xml").decode("utf-8")


def test_a_text_in_the_workbook_is_never_a_formula():
    openpyxl = pytest.importorskip("openpyxl")
    report = mesh.build(case(evidence=[proof(title="=1+1")]), Q4, TODAY)
    book = openpyxl.load_workbook(io.BytesIO(files.to_excel(report, "da")))
    cells = [c for s in book for row in s for c in row if c.value is not None]
    assert "=1+1" in [c.value for c in cells] and not [c for c in cells if c.data_type == "f"]


def test_the_token_goes_to_the_address_given_and_nowhere_else():
    with pytest.raises(mesh.Stop, match="must be https"):
        mesh.reader("ContractMesh", "http://mesh.example.test", "secret")
    seen = []

    class Answer(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.path, self.headers.get("Authorization")))
            self.send_response(302)
            self.send_header("Location", "/elsewhere")
            self.end_headers()

        def log_message(self, *args):
            pass
    server = http.server.HTTPServer(("127.0.0.1", 0), Answer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with pytest.raises(mesh.Stop, match="answered 302"):
            mesh.reader("ContractMesh", f"http://127.0.0.1:{server.server_port}", "secret")("/x")
    finally:
        server.shutdown()
        server.server_close()
    assert seen == [("/x", "Bearer secret")]


def test_data_that_changes_while_it_is_read_is_not_used(monkeypatch):
    entries = iter(range(100))
    monkeypatch.setattr(mesh, "_read", lambda *a: {})
    with pytest.raises(mesh.Stop, match="was changed while it was read"):
        mesh.read(lambda path: {"entries": next(entries)}, lambda path: {"entries": 1}, None, "P")


def test_nothing_is_started_for_a_wrong_call(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(mesh, "from_folder", lambda *a: pytest.fail("the servers were started"))
    there = tmp_path / "there.docx"
    there.write_text("mine")
    rest = ["--project", "P", "--period", "2026-Q4", "--out"]
    for args, why in (([str(tmp_path), *rest, str(there)], "is there already"), ([str(tmp_path), *rest, "a.pdf"], "docx or"),
                      ([*rest, str(tmp_path / "a.docx")], "Give the folder"),
                      (["--contractmesh", "https://a.example.test", *rest, str(tmp_path / "a.docx")], "Also give --assurancemesh")):
        assert mesh.main(args) == 1
        assert why in capsys.readouterr().err
    assert there.read_text() == "mine"
    monkeypatch.undo()
    assert mesh.main([str(tmp_path), *rest, str(tmp_path / "a.docx")]) == 1        # an empty folder gets no databases
    assert "There is no contractmesh.db" in capsys.readouterr().err and sorted(tmp_path.iterdir()) == [there]


@pytest.mark.skipif(not installed, reason="needs the three programs")
def test_the_practice_case_from_the_command_to_the_files(tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("make_practice", ROOT / "examples" / "practice" / "make_practice.py")
    practice = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(practice)
    folder = tmp_path / "case"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        made = practice.make(folder)
    # ContractMesh and AssuranceMesh are still open here; RiskMesh lets in one program at a time
    call = [str(folder), "--project", "OEV", "--period", "2026-Q4", "--out"]
    assert mesh.main([*call, str(tmp_path / "no.docx")]) == 1
    assert "lets in one program at a time" in capsys.readouterr().err and not (tmp_path / "no.docx").exists()
    assert mesh.main([*call, str(tmp_path / "customer.docx"), "--without-risks"]) == 0
    with zipfile.ZipFile(tmp_path / "customer.docx") as z:
        text = z.read("word/document.xml").decode("utf-8")
        assert "RiskMesh" not in text and "It has promised less than we have: 6.1" in text
        assert "Requirements that are not passed on to it: 6.3, 7.3" in text
    made["rm"].repo.close()
    before = (folder / "riskmesh.json").read_bytes()
    kept = []
    real = mesh.build
    monkeypatch.setattr(mesh, "build", lambda *a: kept.append(real(*a)) or kept[-1])
    out = [tmp_path / "r.docx", tmp_path / "r.xlsx"]
    assert mesh.main([str(folder), "--project", "OEV", "--contract", "K-1", "--period", "2026-Q4", "--language", "da", "--out",
                      *map(str, out)]) == 0, capsys.readouterr().err
    assert all(f.stat().st_size > 5_000 for f in out)
    assert (folder / "riskmesh.json").read_bytes() == before                       # it only read
    rows = {r["key"]: r for r in kept[0]["requirements"]}
    assert not [k for k in rows if k.startswith("U-")]                                    # the other contract's
    backup = {c["label"][:6]: [n[0] for n in c["notes"]] for c in rows["5.1"]["controls"]}
    assert "TEST_FAILED" in backup["DRI-02"] and "NO_PROOF" not in backup["DRI-01"]
    assert ("CONCLUSION_FLAGGED", "") in rows["5.1"]["notes"] and ("NO_CONTROL", "") in rows["7.3"]["notes"]
    assert [n[0] for n in rows["6.2"]["controls"][0]["notes"]] == ["PROOF_EARLIER"]
    assert kept[0]["synced"] and len(kept[0]["risks"]) == 3
    assert kept[0]["subcontractors"] is None and kept[0]["contract"]                    # it may go to the customer
    for program in ("contractmesh", "assurancemesh"):
        with sqlite3.connect(folder / f"{program}.db") as c:
            tokens = c.execute("select role, revoked from api_tokens where name like 'report-%'").fetchall()
        c.close()
        assert len(tokens) == 3 and all(role == "viewer" and revoked for role, revoked in tokens)
