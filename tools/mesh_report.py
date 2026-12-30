"""
One report across the three programs: for each requirement in a contract the controls that meet it, the proof for a
period, the open findings and the risks. It only reads. Nothing is stored but the files it writes.

    py tools/mesh_report.py D:\\mesh-data --project P1 --period 2026-Q4 --out report.docx report.xlsx --language da

It starts the programs' servers on the data in the folder for as long as it reads, with tokens made for this run (viewer,
revoked at the end; that is written in the programs' audit logs). RiskMesh must be closed meanwhile, unless its risks are
left out with --without-risks. Programs that run on servers are read at their addresses:

    py tools/mesh_report.py --contractmesh https://... --assurancemesh https://... --riskmesh https://... --project P1 ...

with a token (role viewer) for each in MESH_REPORT_CONTRACTMESH_TOKEN, MESH_REPORT_ASSURANCEMESH_TOKEN and
MESH_REPORT_RISKMESH_TOKEN.

The report concludes nothing. Conclusions are those people have written in the programs, and what is missing or not known
is said. docs/report.md explains it.
"""

import argparse
import calendar
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

import mesh_report_files as files
import start_mesh as start
from start_mesh import Stop

PROGRAMS = {"contractmesh": "ContractMesh", "assurancemesh": "AssuranceMesh", "riskmesh": "RiskMesh"}
CLOSED = ("CLOSED", "VERIFIED")                       # a finding in one of these is not open
Get = Callable[[str], Any]                            # path -> the answer's JSON
# the shortest quarter, half-year and year in days: in a shorter period such a control need not have been carried out
RUNS_EVERY = {"QUARTERLY": 90, "HALF_YEARLY": 181, "YEARLY": 365}
Span = Tuple[dt.date, dt.date]                        # the first and the last day


# -- reading -------------------------------------------------------------------------------------------------------

class Absent(Stop):
    """The program has no such address: it is from before it, or there is no such record."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None                                   # the token goes to the address given, and nowhere else


def reader(name: str, address: str, token: Optional[str]) -> Get:
    """Asks a program. There is no way to send anything but GET with it."""
    parts = urllib.parse.urlsplit(address)
    if parts.scheme != "https" and not (parts.scheme == "http" and parts.hostname in ("127.0.0.1", "localhost", "::1")):
        raise Stop(f"The address of {name} must be https (http only on this computer): {address}")
    # no proxy on this computer, so that the token never leaves it
    direct = [urllib.request.ProxyHandler({})] if parts.scheme == "http" else []
    opener = urllib.request.build_opener(_NoRedirect, *direct)

    def get(path: str) -> Any:
        headers = {"Accept": "application/json", "User-Agent": "mesh-report"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = urllib.request.Request(address.rstrip("/") + path, headers=headers, method="GET")
        try:
            with opener.open(request, timeout=60) as answer:
                return json.loads(answer.read())
        except urllib.error.HTTPError as e:
            why = {401: ": the token is missing or not valid", 403: ": the token may not read this",
                   404: ": it is not there"}.get(e.code, "")
            raise (Absent if e.code == 404 else Stop)(f"{name} answered {e.code}{why} ({path}).") from None
        except (OSError, ValueError) as e:
            raise Stop(f"{name} could not be read ({type(e).__name__}): {address}") from None
    return get


def _quoted(value: str) -> str:
    return urllib.parse.quote(value, safe="")


def _heads(cm: Get, am: Get, rm: Optional[Get]) -> Dict[str, Any]:
    """Where each program's audit log ends: which state of the data was read."""
    out = {"contractmesh": cm("/api/v1/audit-log/verify"), "assurancemesh": am("/api/v1/audit-log/verify")}
    if rm:
        last = rm("/api/audit-log?limit=1")
        out["riskmesh"] = {"entries": last[0]["seq"] if last else 0, "ok": None}
    return out


def read(cm: Get, am: Get, rm: Optional[Get], project: str, contract: Optional[str] = None) -> Dict[str, Any]:
    """Everything the report needs. If something is changed meanwhile it is read again, so the parts fit together."""
    for _ in range(3):
        before = _heads(cm, am, rm)
        data = _read(cm, am, rm, project, contract)
        if _heads(cm, am, rm) == before:
            data["heads"] = before
            return data
    raise Stop("The data was changed while it was read, three times. Try again when nobody is writing.")


def _if_there(get: Get, path: str) -> Any:
    try:
        return get(path)
    except Absent:
        return None


def _read(cm: Get, am: Get, rm: Optional[Get], project: str, contract: Optional[str]) -> Dict[str, Any]:
    p = _quoted(project)
    contracts = cm(f"/api/v1/projects/{p}/contracts")
    query = ""
    if contract:
        found = [c for c in contracts if contract in (c["key"], c["id"])]
        if not found:
            raise Stop(f"There is no contract {contract} in {project}. There is: "
                       + (", ".join(c["key"] for c in contracts) or "none"))
        contracts, query = found, f"?contract={_quoted(found[0]['key'])}"
    rows = [r for r in cm(f"/api/v1/projects/{p}/requirements{query}")
            if not contract or r["requirement"]["contract_id"] == contracts[0]["id"]]
    details = {r["requirement"]["id"]: cm(f"/api/v1/requirements/{_quoted(r['requirement']['id'])}") for r in rows}
    known = {s["control"]["id"]: s for s in am("/api/v1/controls/status")}
    used = {m["control"]["id"] for d in details.values() for m in d["mappings"] if m["control"].get("type") == "control"}
    # one contract's report may go to a customer, whom our subcontractors' faults do not concern
    chain = None if contract else _if_there(cm, f"/api/v1/projects/{p}/subcontractors")
    parties = {k: cm(f"/api/v1/{k}") if chain else [] for k in ("services", "agreements", "customers")}
    if chain:
        used |= set(known)                            # which of them a subcontractor runs is only in the control itself
    evidence = cm(f"/api/v1/evidence?project={p}")
    if contract:                                      # proof of another contract can be about another customer
        ours, named = set(details), {i for r in rows for i in (r.get("assessment") or {}).get("evidence_ids") or []}
        evidence = [e for e in evidence
                    if e["id"] in named or not e.get("requirement_ids") or ours & set(e["requirement_ids"])]
    return {"chain": chain, **parties, "shared": (_if_there(rm, "/api/shared-weaknesses") or []) if rm and chain else [],
            "project": cm(f"/api/v1/projects/{p}"), "contracts": contracts, "contract": contracts[0] if contract else None,
            "requirements": rows, "details": details, "contract_evidence": evidence,
            "status": known,
            "controls": {i: am(f"/api/v1/controls/{_quoted(i)}") for i in sorted(used & set(known))},
            "objectives": {o["objective"]["id"]: o for o in am("/api/v1/objectives/status")},
            "findings": am("/api/v1/findings"), "reports": am("/api/v1/reports"),
            "risks": rm("/api/risks") if rm else None, "risk_controls": rm("/api/controls") if rm else None,
            "currency": (rm("/api/currency").get("code") or "") if rm else "",
            "syncs": rm("/api/audit-log?action=SYNC&limit=50") if rm else []}


# -- the period ----------------------------------------------------------------------------------------------------

def period(text: str) -> Span:
    """2026, 2026-H2, 2026-Q4, 2026-10 or 2026-10-01..2026-12-15."""
    try:
        if ".." in text:
            first, last = (dt.date.fromisoformat(t) for t in text.split(".."))
            if first > last:
                raise ValueError
            return first, last
        m = re.fullmatch(r"(\d{4})(?:-(?:(\d{2})|Q([1-4])|H([12])))?", text.upper())
        if m is None:
            raise ValueError
        year = int(m[1])
        if m[2]:
            a = b = int(m[2])
        elif m[3]:
            a, b = int(m[3]) * 3 - 2, int(m[3]) * 3
        elif m[4]:
            a, b = int(m[4]) * 6 - 5, int(m[4]) * 6
        else:
            a, b = 1, 12
        return dt.date(year, a, 1), dt.date(year, b, calendar.monthrange(year, b)[1])
    except (ValueError, calendar.IllegalMonthError):
        raise Stop(f"'{text}' is not a period. Write 2026, 2026-H2, 2026-Q4, 2026-10 or 2026-10-01..2026-12-15.") from None


def _overlaps(item: Dict[str, Any], span: Span, first: str = "period_start",
              last: str = "period_end") -> bool:
    a, b = item.get(first) or item.get(last), item.get(last) or item.get(first)
    if not a or not b:
        return False
    return dt.date.fromisoformat(a[:10]) <= span[1] and dt.date.fromisoformat(b[:10]) >= span[0]


# -- what the report says ------------------------------------------------------------------------------------------

def _evidence(items: Iterable[Dict[str, Any]], span: Span) -> List[Dict[str, Any]]:
    """Evidence about the period. Some without dates is kept apart: nobody can say what it covers."""
    out = []
    for e in items:
        dated = bool(e.get("period_start") or e.get("period_end"))
        if dated and not _overlaps(e, span):
            continue
        state = e.get("state_now") or e["state"]
        expired = state == "EXPIRED" or bool(e.get("expires") and e["expires"] < span[0].isoformat())
        out.append({"kind": "EVIDENCE", "title": e["title"], "reference": e["reference"], "start": e.get("period_start"),
                    "end": e.get("period_end"), "result": "EXPIRED" if expired else state,
                    "counts": dated and not expired and state != "INSUFFICIENT",
                    "unreviewed": state == "REGISTERED" or bool(e.get("corrected_since_review"))})
    return out


def _tests(items: Iterable[Dict[str, Any]], span: Span) -> List[Dict[str, Any]]:
    out = []
    for t in items:
        dated = bool(t.get("period_start") or t.get("period_end"))
        if t["result"] == "NOT_PERFORMED" or not (_overlaps(t, span) if dated
                                                  else _overlaps(t, span, "performed_on", "performed_on")):
            continue
        out.append({"kind": "TEST", "title": t.get("description") or "", "reference": None,
                    "start": t.get("period_start") or t["performed_on"], "end": t.get("period_end") or t["performed_on"],
                    "result": t["result"], "counts": t["result"] != "FAILED", "dimension": t["dimension"],
                    "unreviewed": False})
    return out


def _assurance(items: Iterable[Dict[str, Any]], control_id: str, span: Span) -> List[Dict[str, Any]]:
    """Reports that name the control. Only a type 2 says that a control has worked over a period."""
    return [{"kind": "REPORT", "title": r["title"], "reference": r["reference"], "start": r["period_start"],
             "end": r["period_end"], "result": r["opinion"], "unreviewed": not r.get("reviewed_on"),
             "counts": r["report_type"] == "TYPE_2" and r["opinion"] not in ("ADVERSE", "DISCLAIMER")}
            for r in items if control_id in (r.get("control_ids") or []) and _overlaps(r, span)]


def _finding(f: Dict[str, Any], today: str) -> Dict[str, Any]:
    late = bool(f.get("due") and f["due"] < today and f["state"] != "RISK_ACCEPTED")
    return {**{k: f.get(k) for k in ("id", "key", "title", "severity", "owner", "due", "state")}, "late": late}


def _risk(r: Dict[str, Any]) -> Dict[str, Any]:
    left = r["scores"]["residual"]
    return {"id": r["id"], "name": r["name"], "level": left["level"], "chance": left["annual_probability"],
            "loss": left["expected_annual_loss"]}


def _shows_it_worked(proof: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [p for p in proof if p["counts"] and p.get("dimension", "OPERATING_EFFECTIVENESS") == "OPERATING_EFFECTIVENESS"]


def _control(data: Dict[str, Any], ref: Dict[str, Any], span: Span, today: str) -> Dict[str, Any]:
    row: Dict[str, Any] = {"type": "control", "id": ref["id"], "label": ref.get("label") or ref["id"], "conclusions": {},
                           "proof": [], "missing_periods": [], "findings": [], "risks": None, "notes": []}
    say = row["notes"].append
    detail, status = data["controls"].get(ref["id"]), data["status"].get(ref["id"])
    if detail is None or status is None:
        say(("CONTROL_UNKNOWN", ""))
        return row
    row["label"] = status["control"]["label"]
    if status["state"] != "ACTIVE":
        say(("CONTROL_RETIRED", ""))
    row["conclusions"] = {k: v["conclusion"] for k, v in status["dimensions"].items()}
    works = status["dimensions"]["OPERATING_EFFECTIVENESS"]
    if works["conclusion"] == "NOT_ASSESSED":
        say(("NOT_ASSESSED", ""))
    elif works["conclusion"] not in ("EFFECTIVE", "NOT_APPLICABLE"):
        say(("NOT_EFFECTIVE", ""))
    if any(d["conclusion"] != "NOT_ASSESSED" and (not d.get("on_current_version", True) or d.get("overdue_review")
           or d.get("failed_tests_since") or d.get("weak_basis") or d.get("not_assessed_in"))
           for d in status["dimensions"].values()):
        say(("BASIS_WEAK", ""))
    evidence = _evidence(detail["evidence"], span) + _evidence(
        [e for e in data["contract_evidence"] if any(c["id"] == ref["id"] for c in e.get("controls") or [])], span)
    row["proof"] = evidence + _tests(detail["tests"], span) + _assurance(data["reports"], ref["id"], span)
    # what a design is judged on does not show that the control was carried out in the period
    counts = _shows_it_worked(row["proof"])
    row["missing_periods"] = [m for m in detail["missing_periods"] if _overlaps(m, span, "start", "end")]
    if not counts:
        # a yearly control need not be shown in every quarter: then say when it last was
        frequency = detail["control"].get("frequency")
        every = RUNS_EVERY.get(frequency or "", 0)
        back = (span[0] - dt.timedelta(days=every + 3), span[0])
        earlier = _shows_it_worked(_evidence(detail["evidence"], back) + _tests(detail["tests"], back)) \
            if (span[1] - span[0]).days + 1 < every else []
        say(("PROOF_EARLIER", max(p["end"] or p["start"] for p in earlier)) if earlier else ("NO_PROOF", ""))
    elif all(p["unreviewed"] for p in counts):
        say(("PROOF_UNREVIEWED", ""))
    if row["missing_periods"]:
        say(("MISSING_PERIODS", ", ".join(sorted({m["period"] for m in row["missing_periods"]}))))
    if any(p["result"] == "FAILED" for p in row["proof"]):
        say(("TEST_FAILED", ""))
    row["findings"] = [_finding(f, today) for f in data["findings"]
                       if f["control_id"] == ref["id"] and f["state"] not in CLOSED]
    late = [f["key"] for f in row["findings"] if f["late"]]
    if late:
        say(("FINDING_LATE", ", ".join(late)))
    if data["risks"] is not None:
        there = next((c for c in data["risk_controls"] if c["id"] == ref["id"]), None)
        if there is None:
            say(("NOT_IN_RISKMESH", ""))
        else:
            row["risks"] = [_risk(r) for r in data["risks"]
                            if r["id"] in there["risk_ids"] or ref["id"] in (r.get("control_ids") or [])]
    return row


def _objective(data: Dict[str, Any], ref: Dict[str, Any], span: Span) -> Dict[str, Any]:
    row: Dict[str, Any] = {"type": "objective", "id": ref["id"], "label": ref.get("label") or ref["id"],
                           "conclusions": {}, "proof": [], "missing_periods": [], "findings": [], "risks": None,
                           "notes": []}
    say = row["notes"].append
    o = data["objectives"].get(ref["id"])
    if o is None:
        say(("CONTROL_UNKNOWN", ""))
        return row
    row["label"], row["conclusions"] = o["objective"]["label"], {"OBJECTIVE": o.get("conclusion") or "NOT_ASSESSED"}
    if row["conclusions"]["OBJECTIVE"] == "NOT_ASSESSED":
        say(("OBJECTIVE_NOT_ASSESSED", ""))
    if o.get("missed_since") or (o.get("conclusion") and (not o.get("on_current_version", True)
                                                          or o.get("overdue_review"))):
        say(("BASIS_WEAK", ""))
    m = o.get("last_measurement")
    if m and _overlaps(m, span):
        row["proof"].append({"kind": "MEASUREMENT", "title": f"{m['value']:g} {o.get('unit') or ''}".strip(),
                             "reference": None, "start": m["period_start"], "end": m["period_end"],
                             "result": "ON_TARGET" if m["reaches_target"] else "OFF_TARGET", "counts": True,
                             "unreviewed": False})
        if not m["reaches_target"]:
            say(("OFF_TARGET", ""))
    else:
        say(("NOT_MEASURED", ""))
    return row


def _covered_until(r: Dict[str, Any]) -> str:
    return max(r.get("period_end") or "", r.get("bridge_until") or "")


def _subcontractor(data: Dict[str, Any], x: Dict[str, Any], span: Span, today: str) -> Dict[str, Any]:
    """What is known about one subcontractor, from the three programs."""
    i, notes = x["supplier"]["id"], []
    say = notes.append

    def about(refs: Any) -> bool:
        return bool(refs) and refs.get("id") == i
    if not x["in_force"]:
        say(("SUB_NO_CONTRACT", ""))
    if x["ends_before"]:
        say(("SUB_ENDS_FIRST", ", ".join(c["key"] for c in x["ends_before"])))
    keys = {s: ", ".join(r["key"] for r in x["requirements"] if r["state"] == s) for s in x["counts"]}
    if keys["LOOSER"]:
        say(("SUB_LOOSER", keys["LOOSER"]))
    if keys["NOT_PASSED_ON"]:
        say(("SUB_NOT_PASSED_ON", keys["NOT_PASSED_ON"]))
    if keys["UNCLEAR"]:
        say(("SUB_UNCLEAR", keys["UNCLEAR"]))
    if keys["NO_FIGURES"]:
        say(("SUB_NO_FIGURES", keys["NO_FIGURES"]))
    if x["next_review"] and x["next_review"] < today:
        say(("SUB_REVIEW_LATE", x["next_review"]))
    if not x["exit_plan"]:
        say(("SUB_NO_EXIT", ""))
    elif not x["exit_tested"]:
        say(("SUB_EXIT_NOT_TESTED", ""))
    reports = sorted((r for r in data["reports"] if about(r.get("subject"))), key=_covered_until, reverse=True)
    if not reports:
        say(("SUB_NO_REPORT", ""))
    elif _covered_until(reports[0]) < min(span[1].isoformat(), today):
        say(("SUB_REPORT_ENDED", _covered_until(reports[0]) or "?"))
    if any(not r["reviewed_on"] for r in reports):
        say(("SUB_REPORT_UNREVIEWED", ", ".join(r["title"] for r in reports if not r["reviewed_on"])))
    left_out = [r["carve_outs"] for r in reports if r["carve_outs"]]
    if left_out:
        say(("SUB_CARVED_OUT", "; ".join(dict.fromkeys(left_out))))
    reported = {(r.get("subject") or {}).get("id") for r in data["reports"]}
    without = [n["name"] for n in x["subcontractors"] if n["id"] not in reported]
    if without:
        say(("SUB_CHAIN_NO_REPORT", ", ".join(without)))
    run = [c for c, d in data["controls"].items() if any(
        about(m.get("supplier")) and m["state"] != "RETIRED" for m in d["implementations"])]
    controls = sorted((_control(data, {"id": c}, span, today) for c in run), key=lambda c: c["label"])
    if not controls:
        say(("SUB_NO_CONTROLS", ""))
    services = [s for s in data["services"] if i in (s.get("supplier_ids") or [])]
    names = {c["id"]: c["name"] for c in data["customers"]}
    used = {s["id"] for s in services}
    customers = {names.get(a["customer_id"], "?") for a in data["agreements"] if used & set(a.get("service_ids") or [])}
    risks = {r["id"]: r for c in controls for r in c["risks"] or []}
    risks.update({r["id"]: _risk(r) for r in data["risks"] or [] if i in (r.get("supplier_ids") or [])})
    return {"name": x["supplier"]["name"], "tier": x["supplier"]["tier"], "until": x["until"], "in_force": x["in_force"],
            "contracts": [c["key"] for c in x["contracts"]], "next_review": x["next_review"], "exit_plan": x["exit_plan"],
            "exit_tested": x["exit_tested"], "own": [n["name"] for n in x["subcontractors"]],
            "services": sorted(s["name"] for s in services), "customers": sorted(customers), "notes": notes,
            "requirements": x["requirements"], "controls": controls,
            "reports": [{**{k: r[k] for k in ("title", "opinion", "period_start", "period_end", "bridge_until",
                                              "carve_outs", "reviewed_on", "reviewed_by")},
                         "exceptions": [e["text"] for e in r.get("exceptions") or []]} for r in reports],
            "risks": sorted(risks.values(), key=lambda r: (-r["loss"], r["name"])),
            "shared": [{"name": s["name"], "reason": s["reason"]} for s in data["shared"] if s.get("supplier_id") == i]}


def build(data: Dict[str, Any], span: Span, today: Optional[dt.date] = None) -> Dict[str, Any]:
    """The report as data. Every note is (code, detail); the texts are in the report's language."""
    on = today or dt.date.today()
    keys = {c["id"]: c for c in data["contracts"]}
    out = []
    for r in data["requirements"]:
        q, d = r["requirement"], data["details"][r["requirement"]["id"]]
        notes: List[Tuple[str, str]] = []
        row = {"key": q["key"], "title": q["title"], "text": (r["version"] or {}).get("text") or "",
               "contract": (keys.get(q["contract_id"]) or {}).get("key"), "owner": q.get("owner"),
               "applicability": r["applicability"], "compliance": r["compliance"],
               "concluded": (r["assessment"] or {}).get("assessed_on"),
               "concluded_by": (r["assessment"] or {}).get("assessed_by"), "notes": notes, "controls": [], "gaps": [],
               "proof": [], "risks": []}
        out.append(row)
        if r["applicability"] == "NOT_APPLICABLE":
            continue
        if r["applicability"] in ("NOT_ASSESSED", "PENDING_CLARIFICATION"):
            notes.append(("APPLICABILITY_OPEN", ""))
        if r["compliance"] in ("NOT_ASSESSED", "NOT_VERIFIED"):
            notes.append(("NOT_CONCLUDED", ""))
        elif r["compliance"] in ("PARTIALLY_COMPLIANT", "NON_COMPLIANT"):
            notes.append(("NOT_MET", ""))
        if r["compliance_on_version"] is False:
            notes.append(("OLD_VERSION", ""))
        if r["needs_review"] or (r["assessment"] or {}).get("needs_review"):
            notes.append(("CONCLUSION_FLAGGED", ""))
        if r.get("newer_source"):
            notes.append(("NEWER_SOURCE", ""))
        named = set((r["assessment"] or {}).get("evidence_ids") or [])
        row["proof"] = _evidence([e for e in data["contract_evidence"]
                                  if q["id"] in (e.get("requirement_ids") or []) or e["id"] in named], span)
        row["gaps"] = [{**{k: g[k] for k in ("key", "description", "severity", "owner", "target_date")},
                        "late": bool(g["target_date"] and g["target_date"] < on.isoformat())}
                       for g in d["gaps"] if g["state"] != "CLOSED"]
        late = [g["key"] for g in row["gaps"] if g["late"]]
        if late:
            notes.append(("GAP_LATE", ", ".join(late)))
        mappings = [m for m in d["mappings"] if not m["ended"]]
        if not any(m["control"].get("type") == "control" for m in mappings):
            notes.append(("NO_CONTROL", ""))
        for m in mappings:
            ref = m["control"]
            c = _control(data, ref, span, on.isoformat()) if ref.get("type") == "control" \
                else _objective(data, ref, span)
            c.update(kind=m["kind"], coverage=m["coverage"])
            if m["review"] != "REVIEWED" or m["needs_review"] or m["version_id"] != (r["version"] or {}).get("id"):
                c["notes"].insert(0, ("MAPPING_FLAGGED", ""))
            row["controls"].append(c)
        if data["risks"] is not None:
            linked = {(x.get("risk") or {}).get("id") for x in d["risks"]}
            linked |= {x["id"] for c in row["controls"] for x in c["risks"] or []}
            row["risks"] = [_risk(x) for x in data["risks"] if x["id"] in linked]
            if row["controls"] and not row["risks"]:
                notes.append(("NO_RISK", ""))
    shown = {f["id"] for row in out for c in row["controls"] for f in c["findings"]}
    others = [_finding(f, on.isoformat()) for f in data["findings"] if f["state"] not in CLOSED and f["id"] not in shown]
    synced = [s["timestamp"][:10] for s in data["syncs"] if (s.get("changes") or {}).get("owner", [None, None])[1]
              == "AssuranceMesh"]
    risks = {x["id"]: x for row in out for x in row["risks"]}
    return {"project": data["project"], "contract": data["contract"], "start": span[0].isoformat(),
            "end": span[1].isoformat(), "made": on.isoformat(), "unfinished": span[1] >= on, "requirements": out,
            # in a report on one contract they are only counted, on the screen: they can be about another customer
            "other_findings": [] if data["contract"] else others, "left_out": len(others) if data["contract"] else 0,
            "risks": sorted(risks.values(), key=lambda x: (-x["loss"], x["name"])),
            # None: not in a report on one contract, or ContractMesh is from before it could say
            "subcontractors": None if data.get("chain") is None else [
                _subcontractor(data, x, span, on.isoformat()) for x in data["chain"]["suppliers"]],
            "chain_unknown": data["contract"] is None and data.get("chain") is None,
            "with_risks": data["risks"] is not None, "currency": data["currency"],
            "synced": max(synced) if synced else None,
            "sources": [{"program": PROGRAMS[k], "entries": v.get("entries"), "ok": v.get("ok")}
                        for k, v in data["heads"].items()]}


# -- the command ---------------------------------------------------------------------------------------------------

def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def from_folder(folder: Path, config: Optional[Path], risks: bool, work: Callable[[Get, Get, Optional[Get]], Any]) -> Any:
    """Starts the servers on the folder's data on ports of their own, so ContractMesh and AssuranceMesh may be open."""
    for name in ("contractmesh.db", "assurancemesh.db"):
        if not (folder / name).is_file():             # opening it would make an empty one
            raise Stop(f"There is no {name} in {folder}.")
    names = [n for n in PROGRAMS if risks or n != "riskmesh"]
    token = os.environ.get("MESH_REPORT_RISKMESH_TOKEN")
    if risks:
        found = sorted(folder.glob("riskmesh*.toml"))
        if config is None and len(found) != 1:
            raise Stop(f"{folder} has {len(found)} RiskMesh configurations. Say which with --config, or leave the risks "
                       "out with --without-risks.")
        config = config or found[0]
        if re.search(r"^\s*\[auth", config.read_text(encoding="utf-8-sig"), re.M) and not token:
            raise Stop("RiskMesh asks for a login. Put an API token (role viewer) in MESH_REPORT_RISKMESH_TOKEN, or "
                       "leave the risks out with --without-risks.")
    port = {n: _free_port() for n in names}
    env = start.environment(folder, port)
    made: List[Tuple[str, str]] = []
    servers: List[subprocess.Popen[bytes]] = []
    # the servers' logs go in a folder of their own: the programs that may be open keep theirs beside the data
    with tempfile.TemporaryDirectory(prefix="mesh-report-", ignore_cleanup_errors=True) as logs:
        try:
            tokens = _make_tokens(env, made)
            for n in names:
                servers.append(start.serve(n, port[n], env, Path(logs)) if n != "riskmesh"
                               else _serve_risks(config, port[n], env, Path(logs)))
            for n, server in zip(names, servers, strict=True):
                try:
                    start.wait_for(n, port[n], server, Path(logs))
                except Stop:
                    text = (Path(logs) / f"{n}.log").read_text(encoding="utf-8", errors="replace").strip()
                    raise Stop(f"{n} did not start: {text.splitlines()[-1] if text else 'it said nothing'}") from None
            get = {n: reader(PROGRAMS[n], f"http://127.0.0.1:{port[n]}", token if n == "riskmesh" else tokens[n])
                   for n in names}
            if risks:
                try:
                    get["riskmesh"]("/api/currency")
                except Stop:
                    raise Stop("RiskMesh could not open its data. It lets in one program at a time: if RiskMesh is open, "
                               "close it and try again, or leave the risks out with --without-risks.") from None
            return work(get["contractmesh"], get["assurancemesh"], get.get("riskmesh"))
        finally:
            start.stop(servers)
            start.revoke(made, env)


def _make_tokens(env: Dict[str, str], made: List[Tuple[str, str]]) -> Dict[str, str]:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out: Dict[str, str] = {}

    def make(owner: str) -> None:
        name = f"report-{stamp}"
        r = subprocess.run(start.command(owner, "token", "create", name, "--role", "viewer", "--days", "1"), env=env,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode or not r.stdout.strip():
            raise Stop(f"{owner} could not be opened: {(r.stderr.strip().splitlines() or ['no message'])[-1]}")
        made.append((owner, name))
        out[owner] = r.stdout.strip()
    start.by_owner(make)
    return out


def _serve_risks(config: Optional[Path], number: int, env: Dict[str, str], folder: Path) -> "subprocess.Popen[bytes]":
    with open(folder / "riskmesh.log", "wb") as log:
        return subprocess.Popen(start.command("riskmesh", "--config", str(config), "serve", "--host", "127.0.0.1",
                                              "--port", str(number)), env=env, stdout=log, stderr=log,
                                stdin=subprocess.DEVNULL)


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="One report from ContractMesh, AssuranceMesh and RiskMesh. It only reads.")
    p.add_argument("folder", type=Path, nargs="?", help="the folder with the three programs' data")
    for n, name in PROGRAMS.items():
        p.add_argument(f"--{n}", metavar="URL", help=f"instead of a folder: where {name} runs")
    p.add_argument("--project", required=True, help="the project's key in ContractMesh")
    p.add_argument("--contract", help="only this contract: its key")
    p.add_argument("--period", required=True, help="2026, 2026-H2, 2026-Q4, 2026-10 or 2026-10-01..2026-12-15")
    p.add_argument("--out", type=Path, nargs="+", required=True, metavar="FILE", help=".docx (Word) and/or .xlsx (Excel)")
    p.add_argument("--language", choices=sorted(files.TEXTS), default="en")
    p.add_argument("--without-risks", action="store_true", help="leave RiskMesh and its figures out, e.g. for a customer")
    p.add_argument("--config", type=Path, help="RiskMesh's configuration, when the folder has more than one")
    p.add_argument("--overwrite", action="store_true", help="write over files that are there")
    args = p.parse_args(argv)
    try:
        for f in args.out:
            if f.suffix.lower() not in files.WRITERS:
                raise Stop(f"{f.name}: the file must be .docx or .xlsx.")
            if f.exists() and not args.overwrite:
                raise Stop(f"{f} is there already. Give another name, or --overwrite.")
            if not f.resolve().parent.is_dir():
                raise Stop(f"There is no folder {f.resolve().parent}.")
        span = period(args.period)

        def work(cm: Get, am: Get, rm: Optional[Get]) -> Dict[str, Any]:
            return build(read(cm, am, rm, args.project, args.contract), span)
        addresses = {n: getattr(args, n) for n in PROGRAMS if getattr(args, n)}
        if (args.folder and addresses) or (not args.folder and not addresses):
            raise Stop("Give the folder with the data, or the programs' addresses.")
        if args.folder:
            report = from_folder(args.folder.resolve(), args.config.resolve() if args.config else None,
                                 not args.without_risks, work)
        else:
            needed = [n for n in PROGRAMS if n != "riskmesh" or not args.without_risks]
            absent = [f"--{n}" for n in needed if n not in addresses]
            if absent:
                raise Stop(f"Also give {', '.join(absent)}" + (", or --without-risks." if absent == ["--riskmesh"] else "."))
            get = {n: reader(PROGRAMS[n], addresses[n], os.environ.get(f"MESH_REPORT_{n.upper()}_TOKEN")) for n in needed}
            report = work(get["contractmesh"], get["assurancemesh"], get.get("riskmesh"))
        for f in args.out:
            content = files.WRITERS[f.suffix.lower()](report, args.language)
            try:
                f.write_bytes(content)
            except OSError as e:
                raise Stop(f"{f} could not be written ({e.strerror}). Is it open in Word or Excel?") from None
            print(f"Written: {f}")
        if report["left_out"]:
            print(f"Not in the report: {report['left_out']} open findings on controls that this contract does not use.")
        if args.contract and report["with_risks"]:
            print("The report has your risks and amounts. For a customer, make it with --without-risks.")
        return 0
    except Stop as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
