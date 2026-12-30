"""
One dashboard across the three programs, with six views: overview, requirements, controls and proof, subcontractors,
findings and deadlines, and risks and the organisation. It only reads, and has no database of its own.

    py tools/mesh_dashboard.py D:\\mesh-data --language da

It reads the data in the folder, stops the programs' servers again, and shows a page in the browser on this computer.
RiskMesh must be closed while it reads (at the start and at "Read again"), unless --without-risks is given. Programs on
servers are read at their addresses, with the same tokens as mesh_report.py:

    py tools/mesh_dashboard.py --contractmesh https://... --assurancemesh https://... --riskmesh https://... --project P1

The figures are those of mesh_report.py and of RiskMesh. There is no score. docs/dashboard.md explains it.
"""

import argparse
import datetime as dt
import hmac
import http.server
import json
import os
import secrets
import sys
import threading
import urllib.parse
import webbrowser
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mesh_report as mesh
import mesh_report_files as files

PAGE = Path(__file__).with_name("mesh_dashboard.html")
LEVELS = ("VERY HIGH", "HIGH", "MEDIUM", "LOW", "VERY LOW")
SEVERE = ("VERY HIGH", "HIGH")
UNKNOWN = ("NOT_ASSESSED", "NOT_VERIFIED")
SOON = 30                                             # days: a deadline this close is shown as near
NO_UNIT = "-"

TEXTS: Dict[str, Dict[str, str]] = {"en": {
    "title": "Status", "read_at": "Read {}", "again": "Read again", "reading": "Reading…", "search": "Search in the tables",
    "all_contracts": "All contracts", "show_all": "Show all", "chosen": "Shown: {}", "rows": "Number: {}", "views": "Views", "period": "Period",
    "legend": "✓ in order · ! look at it · ✕ not in order · ? not known", "failed": "It could not be read. The figures are still those from before.",
    "overview": "Overview", "requirements": "Requirements", "controls": "Controls and proof",
    "subcontractors": "Subcontractors", "findings": "Findings and deadlines", "risks": "Risks and organisation",
    "a_overview": "How many, and what is most urgent. There is no overall score. Subcontractors and risks are across all contracts.",
    "a_requirements": "The conclusions are those people have written in ContractMesh, as they are now.",
    "a_controls": "Proof is for the period. The conclusions are as they are now.",
    "a_subcontractors": "Across all contracts, also when one is chosen above.",
    "a_findings": "Open findings on controls, and open gaps on requirements, as they are now.",
    "a_risks": "From RiskMesh, after controls, as they are now and across all contracts. They are estimates. Choose a unit "
               "to see its risks. A unit's figures include the units below it.",
    "met": "Met", "not_met": "Not or partly met", "not_known": "Not known", "not_applicable": "Not applicable",
    "no_proof": "Controls without proof in the period", "of": "of {}", "test_failed": "Failed a test in the period",
    "works": "Concluded to work", "works_not": "Concluded not, or partly, to work", "works_unknown": "Not concluded",
    "late": "Past the deadline", "soon": "Due within {} days", "open": "Open", "no_deadline": "Without a deadline",
    "subs_notes": "Subcontractors with something to look at", "looser": "Have promised less than we have",
    "no_report": "Assurance report missing or ended", "ends_first": "Contract ends before the customer's",
    "severe": "High or very high risks", "no_owner": "Risks without an owner", "no_control": "Risks without a control in place",
    "review_late": "Review is late", "expected": "Expected loss a year", "bad_year": "A bad year (P90)",
    "bad_year_hint": "this or more in 1 year of 10", "outside": "Outside risk appetite", "no_appetite": "no appetite is set",
    "urgent": "Most urgent", "nothing_urgent": "Nothing is past its deadline or concluded not in order.",
    "what": "What", "where": "Where", "since": "Date", "requirement": "Requirement", "contract": "Contract",
    "conclusion": "Conclusion", "notes": "To look at", "control": "Control", "design": "Design", "implemented": "Implemented",
    "over_time": "Works over time", "proof": "Proof in the period", "finding": "Finding or gap", "severity": "Severity",
    "owner": "Owner", "deadline": "Deadline", "about": "About", "subcontractor": "Subcontractor", "until": "Contract until",
    "services": "Services", "customers": "Customers", "organisation": "The organisation", "unit": "Unit", "unit_owner": "Risk owner",
    "number": "Risks", "without_owner": "Without owner", "risk": "Risk", "level": "Level", "before": "Before controls",
    "chance": "Chance a year", "in_place": "Controls in place", "review": "Next review", "matrix": "How likely, and how severe",
    "matrix_y": "Likelihood", "matrix_x": "Severity", "matrix_hint": "All risks after controls, in numbers; 5 is highest",
    "appetite": "Risk appetite", "appetite_name": "Appetite", "state": "State", "is_outside": "Outside", "is_kept": "Kept at the estimates",
    "no_units": "There are no units.", "no_risks": "There are no risks.", "closed_unit": "Closed unit", "none": "None", "empty": "There are none.",
    "ok": "Nothing to look at", "left_out": "RiskMesh was left out, so risks are not known here.",
    "u_NOT_MET": "Requirement not or only partly met", "u_FINDING": "Finding past its deadline", "u_GAP": "Gap past its date",
    "u_TEST": "A test in the period failed", "u_LOOSER": "Subcontractor has promised less than we have",
    "u_APPETITE": "Outside risk appetite", "undecided": "Not decided whether it applies",
}, "da": {
    "title": "Status", "read_at": "Læst {}", "again": "Læs igen", "reading": "Læser…", "search": "Søg i tabellerne",
    "all_contracts": "Alle kontrakter", "show_all": "Vis alle", "chosen": "Vist: {}", "rows": "Antal: {}", "views": "Visninger", "period": "Periode",
    "legend": "✓ i orden · ! se på det · ✕ ikke i orden · ? ukendt", "failed": "Der kunne ikke læses. Tallene er stadig dem fra før.",
    "overview": "Overblik", "requirements": "Krav", "controls": "Kontroller og dokumentation",
    "subcontractors": "Underleverandører", "findings": "Fund og frister", "risks": "Risici og organisation",
    "a_overview": "Hvor mange, og hvad der haster mest. Der er ingen samlet score. Underleverandører og risici er på tværs af alle kontrakter.",
    "a_requirements": "Konklusionerne er dem, personer har skrevet i ContractMesh, som de er nu.",
    "a_controls": "Dokumentationen er for perioden. Konklusionerne er, som de er nu.",
    "a_subcontractors": "På tværs af alle kontrakter, også når én er valgt ovenfor.",
    "a_findings": "Åbne fund på kontroller og åbne mangler på krav, som de er nu.",
    "a_risks": "Fra RiskMesh, efter kontroller, som de er nu og på tværs af alle kontrakter. De er skøn. Vælg en enhed for at "
               "se dens risici. En enheds tal omfatter enhederne under den.",
    "met": "Opfyldt", "not_met": "Ikke eller delvist opfyldt", "not_known": "Ukendt", "not_applicable": "Ikke relevant",
    "no_proof": "Kontroller uden dokumentation i perioden", "of": "af {}", "test_failed": "Fejlede en test i perioden",
    "works": "Konkluderet at virke", "works_not": "Konkluderet ikke eller delvist at virke", "works_unknown": "Ikke konkluderet",
    "late": "Over fristen", "soon": "Frist inden for {} dage", "open": "Åbne", "no_deadline": "Uden frist",
    "subs_notes": "Underleverandører med noget at se på", "looser": "Har lovet mindre, end vi har",
    "no_report": "Erklæring mangler eller er udløbet", "ends_first": "Kontrakt slutter før kundens",
    "severe": "Høje eller meget høje risici", "no_owner": "Risici uden ansvarlig", "no_control": "Risici uden indført kontrol",
    "review_late": "Gennemgang er forsinket", "expected": "Forventet tab pr. år", "bad_year": "Et dårligt år (P90)",
    "bad_year_hint": "dette eller mere i 1 af 10 år", "outside": "Uden for risikoappetit", "no_appetite": "ingen appetit er sat",
    "urgent": "Haster mest", "nothing_urgent": "Intet er over fristen eller konkluderet ikke i orden.",
    "what": "Hvad", "where": "Hvor", "since": "Dato", "requirement": "Krav", "contract": "Kontrakt",
    "conclusion": "Konklusion", "notes": "Se på", "control": "Kontrol", "design": "Design", "implemented": "Indført",
    "over_time": "Virker over tid", "proof": "Dokumentation i perioden", "finding": "Fund eller mangel", "severity": "Alvor",
    "owner": "Ansvarlig", "deadline": "Frist", "about": "Vedrører", "subcontractor": "Underleverandør", "until": "Kontrakt til",
    "services": "Services", "customers": "Kunder", "organisation": "Organisationen", "unit": "Enhed", "unit_owner": "Risikoejer",
    "number": "Risici", "without_owner": "Uden ansvarlig", "risk": "Risiko", "level": "Niveau", "before": "Før kontroller",
    "chance": "Chance pr. år", "in_place": "Indførte kontroller", "review": "Næste gennemgang", "matrix": "Hvor sandsynligt, og hvor alvorligt",
    "matrix_y": "Sandsynlighed", "matrix_x": "Alvor", "matrix_hint": "Alle risici efter kontroller, i antal; 5 er højest",
    "appetite": "Risikoappetit", "appetite_name": "Appetit", "state": "Tilstand", "is_outside": "Uden for", "is_kept": "Overholdt efter skønnene",
    "no_units": "Der er ingen enheder.", "no_risks": "Der er ingen risici.", "closed_unit": "Nedlagt enhed", "none": "Ingen", "empty": "Der er ingen.",
    "ok": "Intet at se på", "left_out": "RiskMesh er udeladt, så risici er ukendte her.",
    "u_NOT_MET": "Krav ikke eller kun delvist opfyldt", "u_FINDING": "Fund, hvis frist er overskredet",
    "u_GAP": "Mangel, hvis dato er overskredet", "u_TEST": "En test i perioden fejlede",
    "u_LOOSER": "Underleverandør har lovet mindre, end vi har", "u_APPETITE": "Uden for risikoappetit",
    "undecided": "Ikke afgjort, om det gælder",
}}

Json = Dict[str, Any]


# -- reading -------------------------------------------------------------------------------------------------------

def read(cm: mesh.Get, am: mesh.Get, rm: Optional[mesh.Get], project: Optional[str]) -> Json:
    """What the report reads, and from RiskMesh also the organisation. All of it from the same state of the data."""
    if project is None:
        keys = [p["key"] for p in cm("/api/v1/projects")]
        if len(keys) != 1:
            raise mesh.Stop(f"Say which project with --project. There is: {', '.join(keys) or 'none'}")
        project = keys[0]
    for _ in range(3):
        data = mesh.read(cm, am, rm, project)
        data["organisation"] = {"units": rm("/api/business-units/tree"), "people": rm("/api/persons"),
                                "management": rm("/api/dashboard/role?view=management")} if rm else None
        if mesh._heads(cm, am, rm) == data["heads"]:
            return data
    raise mesh.Stop("The data was changed while it was read, three times. Try again when nobody is writing.")


# -- the views -----------------------------------------------------------------------------------------------------
# A view is {key, title, about, cards, tables, matrix}. Every text is in the reader's language; the page only draws.

def cell(text: Any, level: str = "") -> Any:
    """level: good | warn | bad | unknown. The page shows it with a mark, never with the colour alone."""
    return {"t": str(text), "l": level} if level else str(text)


def card(label: str, value: Any, level: str = "", hint: str = "", view: str = "") -> Json:
    return {"label": label, "value": str(value), "level": level, "hint": hint, "view": view}


def count(label: str, n: int, level: str, hint: str = "", view: str = "") -> Json:
    return card(label, n, level if n else "", hint, view)


def table(title: str, columns: List[str], rows: List[Json], empty: str, numbers: Tuple[int, ...] = (),
          chosen_by: bool = False) -> Json:
    """chosen_by: a row chosen in another table (its `pick`) leaves the rows that have it in `in`."""
    return {"title": title, "columns": columns, "rows": rows, "empty": empty, "numbers": list(numbers), "chosen": chosen_by}


def row(*cells: Any, **more: Any) -> Json:
    return {"cells": list(cells), **more}


class Views:
    def __init__(self, data: Json, span: mesh.Span, contract: Optional[str], language: str, today: dt.date):
        self.t, self.w, self.language = TEXTS[language], files._Words(language), language
        self.today, self.span = today.isoformat(), span
        self.near = (today + dt.timedelta(days=SOON)).isoformat()
        self.year_ago = (today - dt.timedelta(days=365)).isoformat()
        self.contract = contract
        if contract:
            ids = {c["id"] for c in data["contracts"] if c["key"] == contract}
            if not ids:
                raise mesh.Stop(f"There is no contract {contract}.")
            data = {**data, "requirements": [r for r in data["requirements"] if r["requirement"]["contract_id"] in ids]}
        self.data = data
        self.report = mesh.build(data, span, today)
        self.controls = self._controls()
        self.open = self._open()

    # -- shared

    def _controls(self) -> List[Json]:
        """Each control once: those of the requirements shown and, when no contract is chosen, all that were read."""
        found = {c["id"]: c for r in self.report["requirements"] for c in r["controls"] if c["type"] == "control"}
        if not self.contract:
            for i in self.data["controls"]:
                if i not in found and self.data["status"][i]["state"] == "ACTIVE":
                    found[i] = mesh._control(self.data, {"id": i}, self.span, self.today)
        # a flag on the link to one requirement is not about the control
        return sorted(({**c, "notes": [n for n in c["notes"] if n[0] != "MAPPING_FLAGGED"]} for c in found.values()),
                      key=lambda c: c["label"])

    def _open(self) -> List[Json]:
        """Open findings and gaps, those past their deadline first."""
        labels = {c["id"]: c["label"] for c in self.controls}
        out = [{"kind": "FINDING", "name": f"{f['key']} {f['title']}", "severity": f["severity"], "owner": f["owner"],
                "due": f["due"], "about": labels.get(f["control_id"], ""), "late": mesh._finding(f, self.today)["late"]}
               for f in self.data["findings"] if f["state"] not in mesh.CLOSED
               and (not self.contract or f["control_id"] in labels)]
        gaps: Dict[str, Json] = {}
        for r in self.report["requirements"]:
            for g in r["gaps"]:                       # a gap can be on several requirements
                one = gaps.setdefault(g["key"], {"kind": "GAP", "name": f"{g['key']} {g['description']}", "about": "",
                                                 "severity": g["severity"], "owner": g["owner"], "due": g["target_date"],
                                                 "late": g["late"]})
                one["about"] += (", " if one["about"] else "") + r["key"]
        return sorted([*out, *gaps.values()], key=lambda x: (not x["late"], x["due"] or "9999", x["name"]))

    def note(self, n: Tuple[str, str]) -> str:
        return str(self.w.note(n))

    def notes(self, notes: List[Tuple[str, str]], skip: Tuple[str, ...] = ()) -> Any:
        """`skip`: what another column of the row says. A row with only that is not called in order."""
        said = [self.note(n) for n in notes if n[0] not in skip]
        if said:
            return cell("\n".join(said), "warn")
        return "" if notes else cell(self.t["ok"], "good")

    def answer(self, r: Json) -> Tuple[str, str]:
        """Which of four a requirement is, and its level."""
        if r["applicability"] == "NOT_APPLICABLE":
            return "not_applicable", ""
        if r["compliance"] == "COMPLIANT":
            return "met", "good"
        if r["compliance"] in ("PARTIALLY_COMPLIANT", "NON_COMPLIANT"):
            return "not_met", "bad"
        return "not_known", "unknown"                 # also an answer that is new here

    def works(self, c: Json) -> Tuple[str, str]:
        said = c["conclusions"].get("OPERATING_EFFECTIVENESS") or "NOT_ASSESSED"
        level = {"EFFECTIVE": "good", "PARTIALLY_EFFECTIVE": "bad", "INEFFECTIVE": "bad", "NOT_APPLICABLE": ""}
        return said, level.get(said, "unknown")

    def money(self, amount: float) -> str:
        return str(self.w.amount(amount, self.data["currency"]))

    # -- one of each

    def requirement_cards(self, view: str = "") -> List[Json]:
        n = Counter(self.answer(r)[0] for r in self.report["requirements"])
        return [count(self.t["met"], n["met"], "good", self.t["of"].format(len(self.report["requirements"])), view),
                count(self.t["not_met"], n["not_met"], "bad", view=view),
                count(self.t["not_known"], n["not_known"], "unknown", view=view),
                count(self.t["not_applicable"], n["not_applicable"], "", view=view)]

    def said(self, code: str) -> List[Json]:
        return [c for c in self.controls if any(n[0] == code for n in c["notes"])]

    def overview(self) -> Json:
        t, late = self.t, [x for x in self.open if x["late"]]
        subs = self.report["subcontractors"]
        cards = [*self.requirement_cards("requirements"),
                 count(t["no_proof"], len(self.said("NO_PROOF")), "warn", t["of"].format(len(self.controls)), "controls"),
                 count(t["test_failed"], len(self.said("TEST_FAILED")), "bad", view="controls"),
                 count(t["late"], len(late), "bad", t["of"].format(len(self.open)), "findings"),
                 card(t["subs_notes"], "?", "unknown", view="subcontractors") if subs is None else
                 count(t["subs_notes"], sum(bool(x["notes"]) for x in subs), "warn", t["of"].format(len(subs)), "subcontractors")]
        rows = [row(t[f"u_{x['kind']}"], cell(x["name"], "bad"), x["due"] or "") for x in late]
        rows += [row(t["u_NOT_MET"], cell(f"{r['key']} {r['title']}", "bad"), r["concluded"] or "")
                 for r in self.report["requirements"] if self.answer(r)[0] == "not_met"]
        rows += [row(t["u_TEST"], cell(c["label"], "bad"),
                     max(p["end"] or "" for p in c["proof"] if p["result"] == "FAILED")) for c in self.said("TEST_FAILED")]
        rows += [row(t["u_LOOSER"], cell(f"{x['name']}: {d}", "bad"), "") for x in subs or [] for k, d in x["notes"]
                 if k == "SUB_LOOSER"]
        if self.data["risks"] is not None:
            severe = sum(self.level(r) in SEVERE for r in self.data["risks"])
            cards.append(count(t["severe"], severe, "warn", t["of"].format(len(self.data["risks"])), "risks"))
            rows += [row(t["u_APPETITE"], cell(a, "bad"), "") for a, outside in self.appetites() if outside]
        else:
            cards.append(card(t["severe"], "?", "unknown", view="risks"))
        return {"cards": cards, "tables": [table(t["urgent"], [t["what"], t["where"], t["since"]], rows, t["nothing_urgent"])]}

    def requirements(self) -> Json:
        t, rows = self.t, []
        for r in self.report["requirements"]:
            kind, level = self.answer(r)
            said = t["undecided"] if r["applicability"] in ("NOT_ASSESSED", "PENDING_CLARIFICATION") and kind == "not_known" \
                else self.w.value("NOT_APPLICABLE" if kind == "not_applicable" else r["compliance"])
            notes = [self.note(n) for n in r["notes"] if n[0] not in ("NO_RISK", "NOT_MET", "NOT_CONCLUDED", "APPLICABILITY_OPEN")]
            notes += [f"{c['label']}: {self.note(n)}" for c in r["controls"] for n in c["notes"]]
            look = cell("\n".join(notes), "warn") if notes else (
                cell(t["ok"], "good") if kind == "met" else "")
            rows.append(row(f"{r['key']} {r['title']}", r["contract"] or "", cell(said, level), r["owner"] or "",
                            look))
        return {"cards": self.requirement_cards(), "tables": [table(
            t["requirements"], [t[k] for k in ("requirement", "contract", "conclusion", "owner", "notes")], rows, t["empty"])]}

    def controls_view(self) -> Json:
        t, rows = self.t, []
        for c in self.controls:
            design, implemented, _ = self.w.control(c)
            said, level = self.works(c)
            proof = [self.w.proof(p) for p in c["proof"]]
            rows.append(row(c["label"], design, implemented, cell(self.w.value(said), level),
                            "\n".join(proof) or cell(t["none"], "warn"),
                            self.notes(c["notes"], ("NO_PROOF", "NOT_ASSESSED", "NOT_EFFECTIVE", "NOT_IN_RISKMESH"))))
        levels = Counter(self.works(c)[1] for c in self.controls)
        return {"cards": [
            count(t["works"], levels["good"], "good", t["of"].format(len(self.controls))),
            count(t["works_not"], levels["bad"], "bad"),
            count(t["works_unknown"], levels["unknown"], "unknown"),
            count(t["no_proof"], len(self.said("NO_PROOF")), "warn"),
            count(t["test_failed"], len(self.said("TEST_FAILED")), "bad")],
            "tables": [table(t["controls"], [t[k] for k in ("control", "design", "implemented", "over_time", "proof", "notes")],
                             rows, t["empty"])]}

    def subcontractors(self) -> Json:
        t, subs = self.t, self.report["subcontractors"]
        if subs is None:
            return {"cards": [], "tables": [table(t["subcontractors"], [], [], self.w("chain_unknown"))]}

        def having(*codes: str) -> int:
            return sum(any(n[0] in codes for n in x["notes"]) for x in subs)
        rows = [row(x["name"], self.w.value(x["tier"]), x["until"] or self.w("no_end" if x["in_force"] else "not_in_force"),
                    ", ".join(x["services"]), ", ".join(x["customers"]), self.notes(x["notes"])) for x in subs]
        return {"cards": [
            count(t["subs_notes"], sum(bool(x["notes"]) for x in subs), "warn", t["of"].format(len(subs))),
            count(t["looser"], having("SUB_LOOSER"), "bad"),
            count(t["no_report"], having("SUB_NO_REPORT", "SUB_REPORT_ENDED"), "warn"),
            count(t["ends_first"], having("SUB_ENDS_FIRST"), "warn")],
            "tables": [table(t["subcontractors"], [t["subcontractor"], self.w("tier"), t["until"], t["services"], t["customers"],
                                                   t["notes"]], rows, self.w("no_subcontractors"))]}

    def due(self, x: Json) -> str:
        return "bad" if x["late"] else "warn" if x["due"] and self.today <= x["due"] <= self.near else ""

    def findings(self) -> Json:
        t = self.t
        near = sum(self.due(x) == "warn" for x in self.open)
        rows = [row(x["name"], x["about"], self.w.value(x["severity"]), x["owner"] or cell(t["none"], "warn"),
                    cell(x["due"] or t["none"], self.due(x) if x["due"] else "warn")) for x in self.open]
        return {"cards": [count(t["late"], sum(x["late"] for x in self.open), "bad", t["of"].format(len(self.open))),
                          count(t["soon"].format(SOON), near, "warn"),
                          count(t["no_deadline"], sum(not x["due"] for x in self.open), "warn"), card(t["open"], len(self.open))],
                "tables": [table(t["findings"], [t[k] for k in ("finding", "about", "severity", "owner", "deadline")], rows,
                                 t["empty"])]}

    # -- risks and the organisation

    @staticmethod
    def level(r: Json, when: str = "residual") -> str:
        return str(r["scores"][when]["level"]).upper()

    def appetites(self) -> List[Tuple[str, bool]]:
        """RiskMesh's own verdict: its name, and whether it is outside."""
        for x in self.data["organisation"]["management"]["tables"]:
            if x["key"] == "appetite":
                return [(r[0], r[1] == "outside") for r in x["rows"]]
        return []

    def risks(self) -> Json:
        t, risks, org = self.t, self.data["risks"], self.data["organisation"]
        if risks is None:
            return {"cards": [], "tables": [table(t["risks"], [], [], t["left_out"])]}
        people = {p["id"]: p["name"] for p in org["people"]}
        above: Dict[str, List[str]] = {}              # a unit -> itself and the units it is under
        names: Dict[str, str] = {}
        order: List[Tuple[Json, int]] = []

        def walk(units: List[Json], over: List[str]) -> None:
            for u in units:
                above[u["id"]], names[u["id"]] = [*over, u["id"]], u["name"]
                order.append((u, len(over)))
                walk(u["children"], above[u["id"]])
        walk(org["units"], [])
        home = {r["id"]: r["business_unit_id"] if r["business_unit_id"] in names else NO_UNIT for r in risks}
        if NO_UNIT in home.values():                  # its unit is closed: it is not left out
            order.append(({"id": NO_UNIT, "name": t["closed_unit"], "risk_owner_id": None}, 0))
            above[NO_UNIT], names[NO_UNIT] = [NO_UNIT], t["closed_unit"]
        placed = {c["id"] for c in self.data["risk_controls"] if c["implementation_status"] == "IMPLEMENTED"}
        acts = {r["id"]: {c["id"] for c in self.data["risk_controls"] if r["id"] in c["risk_ids"]} | set(r["control_ids"])
                for r in risks}

        def late(r: Json) -> bool:
            """RiskMesh's rule: its planned date has passed or, without one, a year since it was last assessed."""
            if r.get("next_review"):
                return bool(r["next_review"] < self.today)
            last = r.get("last_reviewed") or (r.get("sheet_source") or {}).get("assessed_on") or r.get("updated_at") \
                or r.get("created_at") or ""
            return "" < str(last)[:10] < self.year_ago

        def loss(r: Json) -> float:
            return float(r["scores"]["residual"]["expected_annual_loss"] or 0)
        units = []
        for u, depth in order:
            mine = [r for r in risks if u["id"] in above[home[r["id"]]]]
            n = Counter(self.level(r) for r in mine)
            ownerless = sum(not r["owner_id"] for r in mine)
            units.append(row(u["name"], people.get(u["risk_owner_id"]) or cell(t["none"], "warn"), str(len(mine)),
                             *(cell(n[k], "warn") if n[k] and k in SEVERE else str(n[k] or "") for k in LEVELS),
                             cell(ownerless, "warn") if ownerless else "0", self.money(sum(map(loss, mine))),
                             pick=u["id"], depth=depth))
        rows = []
        for r in sorted(risks, key=lambda r: (-loss(r), r["name"])):
            left = self.level(r)
            controls = len(acts[r["id"]] & placed)
            rows.append(row(
                r["name"], names[home[r["id"]]], people.get(r["owner_id"]) or cell(t["none"], "warn"),
                cell(self.w.level(left), "warn" if left in SEVERE else ""), self.w.level(self.level(r, "inherent")),
                self.w.chance(r["scores"]["residual"]["annual_probability"]), self.money(loss(r)),
                str(controls) if controls else cell("0", "warn"),
                cell(r.get("next_review") or t["none"], "bad" if late(r) else ""),
                **{"in": above[home[r["id"]]]}))
        grid = Counter((r["scores"]["residual"]["likelihood"], r["scores"]["residual"]["impact"]) for r in risks)
        appetites = self.appetites()
        said = {c["key"]: c["value"] for c in org["management"]["cards"]}
        cards = [
            count(t["severe"], sum(self.level(r) in SEVERE for r in risks), "warn", t["of"].format(len(risks))),
            count(t["outside"], sum(o for _, o in appetites), "bad", t["of"].format(len(appetites))) if appetites
            else card(t["outside"], "?", "unknown", t["no_appetite"]),
            count(t["no_owner"], sum(not r["owner_id"] for r in risks), "warn"),
            count(t["no_control"], sum(not acts[r["id"]] & placed for r in risks), "warn"),
            count(t["review_late"], sum(late(r) for r in risks), "bad"),
            card(t["expected"], self.money(sum(map(loss, risks))))]
        if said.get("p90") is not None:
            cards.append(card(t["bad_year"], self.money(float(said["p90"])), hint=t["bad_year_hint"]))
        tables = [
            table(t["organisation"], [t["unit"], t["unit_owner"], t["number"], *(self.w.level(k) for k in LEVELS),
                                      t["without_owner"], t["expected"]], units, t["no_units"], tuple(range(2, 10))),
            table(t["number"], [t[k] for k in ("risk", "unit", "owner", "level", "before", "chance", "expected", "in_place",
                                              "review")], rows, t["no_risks"], (5, 6, 7), chosen_by=True)]
        if appetites:
            tables.append(table(t["appetite"], [t["appetite_name"], t["state"]], [
                row(a, cell(t["is_outside"], "bad") if o else cell(t["is_kept"], "good")) for a, o in appetites], ""))
        return {"cards": cards, "tables": tables, "matrix": {
            "title": t["matrix"], "x": t["matrix_x"], "y": t["matrix_y"], "hint": t["matrix_hint"],
            "cells": [[grid[y, x] for x in range(1, 6)] for y in range(5, 0, -1)]} if risks else None}

    def all(self) -> List[Json]:
        made: Dict[str, Callable[[], Json]] = {
            "overview": self.overview, "requirements": self.requirements, "controls": self.controls_view,
            "subcontractors": self.subcontractors, "findings": self.findings, "risks": self.risks}
        return [{"key": k, "title": self.t[k], "about": self.t[f"a_{k}"], "matrix": None, **make()} for k, make in made.items()]


def periods(today: dt.date) -> List[str]:
    """This quarter and the five before it, and this year and the last."""
    n = today.year * 4 + (today.month - 1) // 3
    return [f"{q // 4}-Q{q % 4 + 1}" for q in range(n, n - 6, -1)] + [str(today.year), str(today.year - 1)]


def status(data: Json, period: str, contract: Optional[str], language: str, today: Optional[dt.date] = None) -> Json:
    """Everything the page shows."""
    views = Views(data, mesh.period(period), contract, language, today or dt.date.today())
    return {"project": f"{data['project']['key']} {data['project']['name']}", "period": period, "contract": contract or "",
            "contracts": [{"key": c["key"], "name": f"{c['key']} {c['name']}"} for c in data["contracts"]],
            "views": views.all(), "remarks": files._remarks(views.report, views.w)[1:]}


# -- the page ------------------------------------------------------------------------------------------------------

class Board:
    """What was read last, and how to read it again."""

    def __init__(self, fetch: Callable[[], Json], period: str, contract: Optional[str], language: str):
        self.fetch, self.language = fetch, language
        self.first = {"period": period, "contract": contract or ""}
        self.busy = threading.Lock()                  # one reading at a time: RiskMesh lets in one program
        self.read()

    def read(self) -> None:
        with self.busy:
            self.data, self.at = self.fetch(), dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    def status(self, period: str, contract: str) -> Json:
        texts = TEXTS[self.language]
        choice = periods(dt.date.today())
        if self.first["period"] not in choice:
            choice.insert(0, self.first["period"])
        return {**status(self.data, period, contract or None, self.language), "periods": choice, "language": self.language,
                "read_at": texts["read_at"].format(self.at), "texts": texts}


def serve(board: Board, port: int = 0) -> Tuple[http.server.ThreadingHTTPServer, str]:
    """
    The page, on this computer only. The address has a secret made for this run, so that no other page or user of the
    computer can read the figures, and the name in the request must be ours, so that no other name can point here.
    """
    secret, page = secrets.token_urlsafe(24), PAGE.read_text(encoding="utf-8")

    class Handler(http.server.BaseHTTPRequestHandler):
        def answer(self, code: int, kind: str, body: str, policy: str = "default-src 'none'") -> None:
            content = body.encode("utf-8")
            self.send_response(code)
            for name, value in (("Content-Type", f"{kind}; charset=utf-8"), ("Content-Length", str(len(content))),
                                ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                                ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"),
                                ("Content-Security-Policy", policy + "; frame-ancestors 'none'; base-uri 'none'")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(content)

        def asked(self) -> Optional[Tuple[str, Dict[str, str]]]:
            """What is asked for, when the one who asks has the address."""
            parts = urllib.parse.urlsplit(self.path)
            given, _, rest = parts.path.lstrip("/").partition("/")
            ours = self.headers.get("Host") == f"127.0.0.1:{server.server_port}"
            if ours and hmac.compare_digest(given.encode("utf-8"), secret.encode("ascii")):
                return rest, dict(urllib.parse.parse_qsl(parts.query))
            self.answer(404, "text/plain", "Not found")
            return None

        def figures(self, query: Dict[str, str]) -> None:
            try:
                content = board.status(query.get("period") or board.first["period"],
                                       query.get("contract", board.first["contract"]))
            except mesh.Stop as e:
                self.answer(400, "application/json", json.dumps({"error": str(e)}))
                return
            self.answer(200, "application/json", json.dumps(content))

        def do_GET(self) -> None:
            asked = self.asked()
            if asked is None:
                return
            if asked[0] == "":
                nonce = secrets.token_urlsafe(16)
                self.answer(200, "text/html", page.replace("{{nonce}}", nonce).replace("{{lang}}", board.language),
                            f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; connect-src 'self'; "
                            "img-src data:")
            elif asked[0] == "status":
                self.figures(asked[1])
            else:
                self.answer(404, "text/plain", "Not found")

        def do_POST(self) -> None:
            asked = self.asked()
            if asked is None:
                return
            if asked[0] != "read":
                self.answer(404, "text/plain", "Not found")
                return
            try:
                board.read()
            except mesh.Stop as e:                    # what was read before is still there
                self.answer(409, "application/json", json.dumps({"error": str(e)}))
                return
            self.figures(asked[1])

        def log_message(self, *args: Any) -> None:
            return None                               # the address has the secret

    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    return server, f"http://127.0.0.1:{server.server_port}/{secret}/"


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="One dashboard for ContractMesh, AssuranceMesh and RiskMesh. It only reads.")
    p.add_argument("folder", type=Path, nargs="?", help="the folder with the three programs' data")
    for n, name in mesh.PROGRAMS.items():
        p.add_argument(f"--{n}", metavar="URL", help=f"instead of a folder: where {name} runs")
    p.add_argument("--project", help="the project's key in ContractMesh; not needed when there is one")
    p.add_argument("--contract", help="show this contract first: its key")
    p.add_argument("--period", help="show this period first: 2026, 2026-H2, 2026-Q4 or 2026-10; else this quarter")
    p.add_argument("--language", choices=sorted(TEXTS), default="en")
    p.add_argument("--without-risks", action="store_true", help="leave RiskMesh out; it may then be open")
    p.add_argument("--config", type=Path, help="RiskMesh's configuration, when the folder has more than one")
    args = p.parse_args(argv)
    try:
        period = args.period or periods(dt.date.today())[0]
        mesh.period(period)
        addresses = {n: getattr(args, n) for n in mesh.PROGRAMS if getattr(args, n)}
        if bool(args.folder) == bool(addresses):
            raise mesh.Stop("Give the folder with the data, or the programs' addresses.")
        if args.folder:
            folder, config = args.folder.resolve(), args.config.resolve() if args.config else None

            def fetch() -> Json:
                return dict(mesh.from_folder(folder, config, not args.without_risks,
                                             lambda cm, am, rm: read(cm, am, rm, args.project)))
        else:
            needed = [n for n in mesh.PROGRAMS if n != "riskmesh" or not args.without_risks]
            absent = [f"--{n}" for n in needed if n not in addresses]
            if absent:
                raise mesh.Stop(f"Also give {', '.join(absent)}"
                                + (", or --without-risks." if absent == ["--riskmesh"] else "."))
            get = {n: mesh.reader(mesh.PROGRAMS[n], addresses[n], os.environ.get(f"MESH_REPORT_{n.upper()}_TOKEN"))
                   for n in needed}

            def fetch() -> Json:
                return read(get["contractmesh"], get["assurancemesh"], get.get("riskmesh"), args.project)
        print("Reading the three programs ...", flush=True)
        board = Board(fetch, period, args.contract, args.language)
        board.status(period, args.contract or "")     # a contract that is not there is said now
        server, address = serve(board)

        def open_again() -> None:
            for _ in sys.stdin:
                webbrowser.open(address)
        try:
            # the address has the secret, so it is given to the browser and never written in the window
            if not webbrowser.open(address):
                raise mesh.Stop("The browser could not be opened.")
            print("The dashboard is open in the browser. Press Enter to open it again, Ctrl+C to close it.", flush=True)
            threading.Thread(target=open_again, daemon=True).start()
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0
    except mesh.Stop as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
