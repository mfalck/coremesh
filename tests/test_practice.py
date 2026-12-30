"""The practice case holds what its answers say. Skipped where the three programs are not installed."""

import importlib.util
import warnings
from pathlib import Path

import pytest

for name in ("contractmesh", "assurancemesh", "riskmesh"):
    pytest.importorskip(name)

SCRIPT = Path(__file__).parents[1] / "examples" / "practice" / "make_practice.py"


def load():
    spec = importlib.util.spec_from_file_location("make_practice", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def case(tmp_path_factory):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return load().make(tmp_path_factory.mktemp("practice") / "case")


def test_the_contract_side_has_its_faults(case):
    cm = case["cm"]
    rows = {r["requirement"].key: r for r in cm.requirements("OEV")}
    assert rows["5.1"]["compliance"] == "COMPLIANT" and "failed" in rows["5.1"]["needs_review"]
    assert [k for k, r in rows.items() if r["needs_review"]] == ["5.1"]
    board = cm.dashboard("OEV")
    assert sorted(r["key"] for r in board["without_control"]) == ["6.3", "7.3"]
    assert [r["key"] for r in board["without_owner"]] == ["6.3"]
    assert rows["6.3"]["applicability"] == "PENDING_CLARIFICATION"
    texts = {k: cm.requirement(r["requirement"].id)["versions"][-1].text for k, r in rows.items()}
    assert "4 timer" in texts["6.1"] and "24 timer" in texts["U-5.1"]
    chain, = cm.subcontractors("OEV")["suppliers"]
    states = {r["key"]: r["state"] for r in chain["requirements"]}
    assert [k for k, s in states.items() if s == "LOOSER"] == ["6.1"] and states["4.1"] == "PASSED_ON"
    assert [k for k, s in states.items() if s == "NOT_PASSED_ON"] == ["6.3", "7.3"]
    assert [c["key"] for c in chain["ends_before"]] == ["K-1"]


def test_the_assurance_side_has_its_faults(case):
    am, module = case["am"], load()
    o = am.overview()
    assert [x["key"] for x in o["failed_tests_since_assessment"]] == ["DRI-02"]
    assert [x["key"] for x in o["findings_overdue"]] == ["F-01"]
    assert len(o["reports_not_reviewed"]) == 1
    assert [f.key for f in am.findings() if not f.owner] == ["F-02"]
    evidence = am.evidence()
    logs = {e.period_start for e in evidence if e.title.startswith("Lograpport")}
    assert logs == {module.month(b)[0] for b in (4, 3, 1)}
    assert [e.expires for e in evidence if e.expires] == [module.day(20)]
    assert {x["key"]: [p["start"] for p in x["periods"]] for x in o["missing_periods"]} == {
        "DRI-04": [module.month(2)[0]], "ADG-02": [module.last_half_year()]}


def test_the_tasks_have_their_faults(case):
    am = case["am"]
    o = am.overview()
    assert [x["key"] for x in o["tasks_overdue"]] == ["F-01/1"] and [x["key"] for x in o["tasks_soon"]] == ["F-03/2"]
    assert [x["key"] for x in o["tasks_to_approve"]] == ["F-03/1"]
    assert am.tasks("F-03")[0]["task"].evidence_ids == []


def test_the_policies_have_their_faults(case):
    am = case["am"]
    o = am.overview()
    assert [x["key"] for x in o["exceptions_expired"]] == ["UND-01"] and o["exceptions"] == 0
    assert [x["key"] for x in o["policies_to_approve"]] == ["POL-02"] and o["policies_review_overdue"] == []
    p = am.policy_status("POL-02")
    assert p["in_force"] == 1 and "24 timer" in p["requires"]


def test_the_rules_answer_as_the_exercise_says(case):
    answers = {x["key"]: (x["outcome"], [r["code"] for r in x["reasons"]]) for x in case["am"].rules()}
    assert answers == {"REGEL-01": ("NOT_MET", ["FINDING_LATE"]), "REGEL-02": ("MET", []),
                       "REGEL-03": ("NOT_MET", ["NO_REPORT", "NO_REPORT"]), "REGEL-04": ("UNKNOWN", ["NO_MEASUREMENT"]),
                       "REGEL-05": ("UNKNOWN", ["SCAN_OLD"])}


def test_the_objectives_have_their_faults(case):
    o = case["am"].overview()
    assert [x["key"] for x in o["objectives_missed_since"]] == ["MAAL-01"] and o["by_objective"]["MET"] == 1
    assert [x["key"] for x in o["objectives_not_met"]] == ["MAAL-02"]
    assert [x["key"] for x in o["objectives_not_assessed"]] == ["MAAL-03"]
    look = {x["label"].split()[0]: x["why"] for x in case["cm"].dashboard("OEV")["controls_to_review"]}
    assert look["MAAL-01"] == ["a measurement after the conclusion is off the target"]
    assert look["MAAL-03"] == ["the conclusion on the objective: NOT_ASSESSED"]


@pytest.mark.parametrize("today, start", [
    ("2026-12-24", "2026-01-01"), ("2027-01-01", "2026-07-01"), ("2027-06-30", "2026-07-01"),
    ("2027-07-01", "2027-01-01")])
def test_the_last_half_year_is_the_one_that_ended(monkeypatch, today, start):
    module = load()
    monkeypatch.setattr(module, "TODAY", module.dt.date.fromisoformat(today))
    assert str(module.last_half_year()) == start


def test_the_risk_side_has_its_faults(case):
    rm = case["rm"]
    found = {f["finding"] for f in rm.third_party_findings() if f["name"].startswith("Fjordby")}
    assert any("overdue" in f for f in found) and any("exit plan" in f for f in found)
    risks = rm.simulation_report(engine="monte_carlo")["risks"]
    assert len(risks) == 3 and all(r["mean"] > 0 for r in risks)


def test_a_control_counts_once_it_is_concluded_to_work(tmp_path):
    """Part 5 and 6 of the exercise, and the amounts its answers give."""
    import riskmesh.services.integration as integration
    from assurancemesh.api import create_app
    from starlette.testclient import TestClient
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        module = load()
        made = module.make(tmp_path / "case")
        am, rm = made["am"], made["rm"]
        clients = {"AssuranceMesh": TestClient(create_app(am, open_without_token=True), "http://localhost")}

    def loss():
        return sum(r["mean"] for r in rm.simulation_report(engine="monte_carlo")["risks"])
    before = loss()
    asked = rm.uncounted_controls()
    assert len(asked) == 3
    for x in asked:
        rm.count_controls(x["risk_id"])
    assert loss() == pytest.approx(before) == pytest.approx(509_000, rel=0.02)
    shown = rm.unproven_effects()
    assert {c["name"].split()[0]: c["state"] for c in shown["controls"]} == {
        "ADG-01": "unassessed", "HAE-01": "unassessed", "DRI-02": "stale", "DRI-03": "partly_effective"}
    worth = {x["state"]: x["lower"] for x in shown["if_they_work"]["by_state"]}
    assert worth == pytest.approx({"unassessed": 117_000, "stale": 91_000, "partly_effective": 63_000}, rel=0.03)
    assert shown["if_they_work"]["lower"] == pytest.approx(252_000, rel=0.02)

    control, = [c for c in am.controls() if c.key == "HAE-01"]
    test = am.record_test(control.id, "INSPECTION", "PASSED", module.ME, performed_on=module.TODAY, sample_size=1)
    am.assess(control.id, "OPERATING_EFFECTIVENESS", "EFFECTIVE", "Øvelsen", module.ME, test_ids=[test.id])
    integration.sync(rm, None, "http://localhost", clients=clients)
    assert loss() == pytest.approx(455_000, rel=0.02)


def test_the_next_scan_changes_the_answer(tmp_path):
    from assurancemesh import read_scan
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        am = load().make(tmp_path / "case")["am"]
    file = read_scan.read((tmp_path / "case" / "scanning-2.csv").read_bytes(), "scanning-2.csv")
    x = am.store_scan(file, "Fjordby Drift, servere", load().TODAY, complete=True)
    assert (x["new"], x["still_open"], x["fixed"]) == (2, 1, 0)
    status = am.rule("REGEL-05")["status"]
    assert status["outcome"] == "NOT_MET" and len(status["reasons"]) == 1
    assert (status["reasons"][0]["count"], status["reasons"][0]["days"]) == (1, 36)


def test_nothing_is_overwritten_and_the_audit_trails_hold(case, tmp_path):
    (tmp_path / "mine.txt").write_text("x")
    with pytest.raises(SystemExit, match="not empty"):
        load().make(tmp_path)
    assert case["cm"].verify_audit()["ok"] and case["am"].verify_audit()["ok"]
