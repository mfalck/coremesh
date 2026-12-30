"""The report of mesh_report.py as a Word document and an Excel workbook, in English and Danish."""

import io
import zipfile
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

Report = Dict[str, Any]
TEXTS: Dict[str, Dict[str, str]] = {"en": {
    "title_short": "Title", "made_on": "Concluded", "reviewed": "Reviewed",
    "title": "Requirements, controls and proof", "project": "Project", "contract": "Contract", "all": "All contracts",
    "period": "Period", "made": "Made", "sources": "Read from", "entries": "{} at entry {} of its audit log",
    "log_ok": "the log is intact", "log_bad": "THE LOG IS NOT INTACT", "log_unknown": "the log was not checked",
    "synced": "RiskMesh last read from AssuranceMesh on {}.",
    "never_synced": "RiskMesh has not read from AssuranceMesh; its controls and risks may not match.",
    "unfinished": "The period is not over. More proof can come.",
    "about": "Proof is for the period. Conclusions, findings and risks are as they were when the report was made. The report "
             "concludes nothing: the conclusions are those people have written, and that proof was found does not say that "
             "it is enough.",
    "summary": "Overview", "count": "Number", "requirements": "Requirements", "requirement": "Requirement", "text": "Text",
    "missing": "Missing, not known or not in order", "notes": "Notes", "nothing_missing": "Nothing was found.", "where": "Where", "what": "What",
    "control": "Control or objective", "design": "Design", "implemented": "Implemented", "works": "Works over time",
    "proof": "Proof in the period", "findings": "Open findings", "risks": "Risks", "risk": "Risk", "owner": "Owner",
    "applies": "Applies", "conclusion": "Conclusion", "concluded": "Concluded {} by {}", "gaps": "Open gaps",
    "gap": "Gap", "due": "due {}", "late": "LATE", "none": "None", "unknown": "Not known", "unreviewed": "not reviewed",
    "undated": "no period given", "missing_periods": "Missing: {}", "level": "Level after controls",
    "chance": "Chance a year", "loss": "Expected loss a year", "other_findings": "Open findings on nothing in this report",
    "finding": "Finding", "severity": "Severity", "deadline": "Deadline", "state": "State", "other_proof":
    "Other proof for the requirement", "objective": "Objective: {}", "ref": "Reference", "kind": "Kind", "result": "Result",
    "from": "From", "to": "To", "counts": "Counts as proof", "yes": "Yes", "no": "No",
    "with_notes": "of them with something missing, not known or not in order", "p_NONE": "Nothing found", "no_requirements":
    "There are no requirements.", "risk_note": "Figures from RiskMesh, after controls. They are estimates.",
    # notes
    "n_APPLICABILITY_OPEN": "Not decided whether the requirement applies", "n_NOT_CONCLUDED": "No conclusion on the requirement",
    "n_NOT_MET": "The requirement is concluded not, or only partly, met",
    "n_OLD_VERSION": "The conclusion is on an earlier version of the requirement",
    "n_CONCLUSION_FLAGGED": "What the conclusion rests on has changed; look at it again",
    "n_NEWER_SOURCE": "The contract text has a newer version", "n_GAP_LATE": "Gap past its date",
    "n_NO_CONTROL": "No control is linked", "n_NO_RISK": "No risk in RiskMesh is linked",
    "n_MAPPING_FLAGGED": "The link to the control has to be reviewed", "n_CONTROL_UNKNOWN": "Not found in AssuranceMesh",
    "n_CONTROL_RETIRED": "The control is retired", "n_NOT_ASSESSED": "Not assessed whether the control works over time",
    "n_NOT_EFFECTIVE": "The control is concluded not, or only partly, to work, or the evidence is not enough",
    "n_BASIS_WEAK": "What an assessment rests on is weak or has changed", "n_NO_PROOF": "No proof for the period",
    "n_PROOF_EARLIER": "No proof in the period, but the control runs less often; the latest is from",
    "n_PROOF_UNREVIEWED": "Nobody has reviewed the proof", "n_MISSING_PERIODS": "Not carried out, or not shown",
    "n_TEST_FAILED": "A test in the period failed", "n_FINDING_LATE": "Finding past its deadline",
    "n_NOT_IN_RISKMESH": "Not in RiskMesh, so its risks are not known",
    "n_OBJECTIVE_NOT_ASSESSED": "No conclusion on the objective", "n_NOT_MEASURED": "Not measured in the period",
    "n_OFF_TARGET": "The latest measurement is off the target",
    # values
    "NOT_ASSESSED": "Not assessed", "APPLICABLE": "Yes", "PARTIALLY_APPLICABLE": "Partly", "NOT_APPLICABLE": "Not applicable",
    "PENDING_CLARIFICATION": "To be clarified", "COMPLIANT": "Met", "PARTIALLY_COMPLIANT": "Partly met",
    "NON_COMPLIANT": "Not met", "NOT_VERIFIED": "Not verified", "EFFECTIVE": "Yes", "PARTIALLY_EFFECTIVE": "Partly",
    "INEFFECTIVE": "No", "INSUFFICIENT_EVIDENCE": "Evidence not enough", "MET": "Met", "PARTIALLY_MET": "Partly met",
    "VERY LOW": "Very low", "VERY HIGH": "Very high", "LOW": "Low", "MEDIUM": "Medium", "HIGH": "High", "CRITICAL": "Critical", "OPEN": "Open",
    "IN_REMEDIATION": "Being corrected", "REMEDIATED": "Corrected, not verified", "RISK_ACCEPTED": "Accepted",
    "EVIDENCE": "Evidence", "TEST": "Test", "REPORT": "Report", "MEASUREMENT": "Measurement", "REGISTERED": "registered",
    "REVIEWED": "reviewed", "SUPPORTS_CONTROL": "supports the control", "SUFFICIENT": "enough", "INSUFFICIENT": "not enough",
    "EXPIRED": "expired", "PASSED": "passed", "PASSED_WITH_EXCEPTIONS": "passed with exceptions", "FAILED": "failed",
    "UNQUALIFIED": "unqualified opinion", "QUALIFIED": "qualified opinion", "ADVERSE": "adverse opinion",
    "DISCLAIMER": "no opinion given", "ON_TARGET": "on target", "OFF_TARGET": "off target",
    # subcontractors
    "subcontractors": "Subcontractors", "subcontractor": "Subcontractor", "no_subcontractors": "There are none.",
    "chain_unknown": "Not known: this ContractMesh does not compare with the subcontractors' contracts.",
    "tier": "Importance", "contract_until": "Contract until", "no_end": "no end date", "not_in_force": "none in force",
    "next_review": "Next review", "exit": "Exit plan", "exit_tested": "Yes, tested {}", "exit_untested": "Yes, not tested",
    "own_subs": "Its own subcontractors", "services": "Services that use it", "customers": "Customers behind them",
    "passed_on": "What the customers require, and what it has promised", "limits": "Limits: ours / theirs",
    "theirs": "Theirs", "its_controls": "Controls it runs", "its_reports": "Its assurance reports",
    "opinion": "Opinion", "covers": "Covers", "left_out": "Left out", "exceptions": "Exceptions",
    "shared": "Controls that share a weakness at it", "no_figure": "no figure",
    "LOOSER": "Looser than ours", "NOT_PASSED_ON": "Not passed on", "UNCLEAR": "Cannot be compared",
    "NO_FIGURES": "Passed on, no figures", "NO_MARGIN": "Same as ours, no margin", "PASSED_ON": "Passed on, with margin",
    "NOT_NEEDED": "Need not be passed on", "IMPORTANT": "Important", "STANDARD": "Standard",
    "AT_MOST": "at most {}", "AT_LEAST": "at least {}", "MINUTES": "minutes", "HOURS": "hours", "DAYS": "days",
    "WORKING_DAYS": "working days", "WEEKS": "weeks", "MONTHS": "months", "YEARS": "years", "PERCENT": "%",
    "n_SUB_NO_CONTRACT": "No contract with it is in force", "n_SUB_ENDS_FIRST": "Its contract ends before the customer's",
    "n_SUB_LOOSER": "It has promised less than we have", "n_SUB_NOT_PASSED_ON": "Requirements that are not passed on to it",
    "n_SUB_UNCLEAR": "Limits that cannot be compared", "n_SUB_NO_FIGURES": "Passed on without figures; read both",
    "n_SUB_REVIEW_LATE": "It should have been reviewed", "n_SUB_NO_EXIT": "There is no exit plan",
    "n_SUB_EXIT_NOT_TESTED": "The exit plan is not tested", "n_SUB_NO_REPORT": "No assurance report from it",
    "n_SUB_REPORT_ENDED": "No assurance report covers the time after",
    "n_SUB_REPORT_UNREVIEWED": "Nobody has reviewed the assurance report",
    "n_SUB_CARVED_OUT": "Left out of its assurance report",
    "n_SUB_CHAIN_NO_REPORT": "No assurance report from its own subcontractor",
    "n_SUB_NO_CONTROLS": "No control is recorded as run by it",
}, "da": {
    "title_short": "Titel", "made_on": "Konkluderet", "reviewed": "Gennemgået",
    "title": "Krav, kontroller og dokumentation", "project": "Projekt", "contract": "Kontrakt", "all": "Alle kontrakter",
    "period": "Periode", "made": "Lavet", "sources": "Læst fra", "entries": "{} ved post {} i dens revisionslog",
    "log_ok": "loggen er intakt", "log_bad": "LOGGEN ER IKKE INTAKT", "log_unknown": "loggen er ikke kontrolleret",
    "synced": "RiskMesh læste sidst fra AssuranceMesh den {}.",
    "never_synced": "RiskMesh har ikke læst fra AssuranceMesh; kontroller og risici passer måske ikke sammen.",
    "unfinished": "Perioden er ikke slut. Der kan komme mere dokumentation.",
    "about": "Dokumentationen er for perioden. Konklusioner, fund og risici er, som de var, da rapporten blev lavet. "
             "Rapporten konkluderer ikke noget: konklusionerne er dem, personer har skrevet, og at der er fundet "
             "dokumentation, siger ikke, at den er nok.",
    "summary": "Overblik", "count": "Antal", "requirements": "Krav", "requirement": "Krav", "text": "Tekst",
    "missing": "Mangler, er ukendt eller er ikke i orden", "notes": "Bemærkninger", "nothing_missing": "Der er ikke fundet noget.", "where": "Hvor",
    "what": "Hvad", "control": "Kontrol eller mål", "design": "Design", "implemented": "Indført", "works": "Virker over tid",
    "proof": "Dokumentation i perioden", "findings": "Åbne fund", "risks": "Risici", "risk": "Risiko", "owner": "Ansvarlig",
    "applies": "Gælder", "conclusion": "Konklusion", "concluded": "Konkluderet {} af {}", "gaps": "Åbne mangler",
    "gap": "Mangel", "due": "frist {}", "late": "OVERSKREDET", "none": "Ingen", "unknown": "Ukendt",
    "unreviewed": "ikke gennemgået", "undated": "uden periode", "missing_periods": "Mangler: {}",
    "level": "Niveau efter kontroller", "chance": "Chance pr. år", "loss": "Forventet tab pr. år",
    "other_findings": "Åbne fund på noget, der ikke er i rapporten", "finding": "Fund", "severity": "Alvor",
    "deadline": "Frist", "state": "Tilstand", "other_proof": "Anden dokumentation for kravet", "objective": "Mål: {}",
    "ref": "Henvisning", "kind": "Art", "result": "Resultat", "from": "Fra", "to": "Til", "counts": "Tæller som dokumentation",
    "yes": "Ja", "no": "Nej", "with_notes": "heraf med noget, der mangler, er ukendt eller ikke er i orden", "p_NONE": "Intet fundet",
    "no_requirements": "Der er ingen krav.", "risk_note": "Tal fra RiskMesh, efter kontroller. De er skøn.",
    "n_APPLICABILITY_OPEN": "Det er ikke afgjort, om kravet gælder", "n_NOT_CONCLUDED": "Ingen konklusion på kravet",
    "n_NOT_MET": "Kravet er konkluderet ikke eller kun delvist opfyldt",
    "n_OLD_VERSION": "Konklusionen gælder en tidligere version af kravet",
    "n_CONCLUSION_FLAGGED": "Grundlaget for konklusionen er ændret; se på den igen",
    "n_NEWER_SOURCE": "Kontraktteksten har en nyere version", "n_GAP_LATE": "Mangel, hvis dato er overskredet",
    "n_NO_CONTROL": "Ingen kontrol er knyttet til kravet", "n_NO_RISK": "Ingen risiko i RiskMesh er knyttet til kravet",
    "n_MAPPING_FLAGGED": "Koblingen til kontrollen skal gennemgås", "n_CONTROL_UNKNOWN": "Findes ikke i AssuranceMesh",
    "n_CONTROL_RETIRED": "Kontrollen er udgået", "n_NOT_ASSESSED": "Ikke vurderet, om kontrollen virker over tid",
    "n_NOT_EFFECTIVE": "Kontrollen er konkluderet ikke eller kun delvist at virke, eller evidensen er ikke nok",
    "n_BASIS_WEAK": "Grundlaget for en vurdering er svagt eller ændret", "n_NO_PROOF": "Ingen dokumentation for perioden",
    "n_PROOF_EARLIER": "Ingen dokumentation i perioden, men kontrollen udføres sjældnere; den seneste er fra",
    "n_PROOF_UNREVIEWED": "Ingen har gennemgået dokumentationen", "n_MISSING_PERIODS": "Ikke udført eller ikke vist",
    "n_TEST_FAILED": "En test i perioden fejlede", "n_FINDING_LATE": "Fund, hvis frist er overskredet",
    "n_NOT_IN_RISKMESH": "Findes ikke i RiskMesh, så dens risici er ukendte",
    "n_OBJECTIVE_NOT_ASSESSED": "Ingen konklusion på målet", "n_NOT_MEASURED": "Ikke målt i perioden",
    "n_OFF_TARGET": "Den seneste måling når ikke målet",
    "NOT_ASSESSED": "Ikke vurderet", "APPLICABLE": "Ja", "PARTIALLY_APPLICABLE": "Delvist", "NOT_APPLICABLE": "Ikke relevant",
    "PENDING_CLARIFICATION": "Skal afklares", "COMPLIANT": "Opfyldt", "PARTIALLY_COMPLIANT": "Delvist opfyldt",
    "NON_COMPLIANT": "Ikke opfyldt", "NOT_VERIFIED": "Ikke efterprøvet", "EFFECTIVE": "Ja", "PARTIALLY_EFFECTIVE": "Delvist",
    "INEFFECTIVE": "Nej", "INSUFFICIENT_EVIDENCE": "Evidensen er ikke nok", "MET": "Nået", "PARTIALLY_MET": "Delvist nået",
    "VERY LOW": "Meget lav", "VERY HIGH": "Meget høj", "LOW": "Lav", "MEDIUM": "Mellem", "HIGH": "Høj", "CRITICAL": "Kritisk", "OPEN": "Åben",
    "IN_REMEDIATION": "Ved at blive rettet", "REMEDIATED": "Rettet, ikke efterprøvet", "RISK_ACCEPTED": "Accepteret",
    "EVIDENCE": "Evidens", "TEST": "Test", "REPORT": "Erklæring", "MEASUREMENT": "Måling", "REGISTERED": "registreret",
    "REVIEWED": "gennemgået", "SUPPORTS_CONTROL": "støtter kontrollen", "SUFFICIENT": "nok", "INSUFFICIENT": "ikke nok",
    "EXPIRED": "udløbet", "PASSED": "bestået", "PASSED_WITH_EXCEPTIONS": "bestået med afvigelser", "FAILED": "fejlet",
    "UNQUALIFIED": "uden forbehold", "QUALIFIED": "med forbehold", "ADVERSE": "afkræftende konklusion",
    "DISCLAIMER": "ingen konklusion", "ON_TARGET": "når målet", "OFF_TARGET": "når ikke målet",
    "subcontractors": "Underleverandører", "subcontractor": "Underleverandør", "no_subcontractors": "Der er ingen.",
    "chain_unknown": "Ukendt: denne ContractMesh sammenligner ikke med underleverandørernes kontrakter.",
    "tier": "Vigtighed", "contract_until": "Kontrakt til", "no_end": "ingen slutdato", "not_in_force": "ingen gældende",
    "next_review": "Næste gennemgang", "exit": "Exitplan", "exit_tested": "Ja, testet {}", "exit_untested": "Ja, ikke testet",
    "own_subs": "Dens egne underleverandører", "services": "Services, der bruger den", "customers": "Kunder bag dem",
    "passed_on": "Det, kunderne kræver, og det, den har lovet", "limits": "Frister og niveauer: vores / deres",
    "theirs": "Deres", "its_controls": "Kontroller, den udfører", "its_reports": "Dens erklæringer",
    "opinion": "Konklusion", "covers": "Dækker", "left_out": "Udeladt", "exceptions": "Afvigelser",
    "shared": "Kontroller med en fælles svaghed hos den", "no_figure": "intet tal",
    "LOOSER": "Løsere end vores", "NOT_PASSED_ON": "Ikke stillet videre", "UNCLEAR": "Kan ikke sammenlignes",
    "NO_FIGURES": "Stillet videre, ingen tal", "NO_MARGIN": "Samme som vores, ingen luft", "PASSED_ON": "Stillet videre, med luft",
    "NOT_NEEDED": "Skal ikke stilles videre", "IMPORTANT": "Vigtig", "STANDARD": "Standard",
    "AT_MOST": "højst {}", "AT_LEAST": "mindst {}", "MINUTES": "minutter", "HOURS": "timer", "DAYS": "dage",
    "WORKING_DAYS": "arbejdsdage", "WEEKS": "uger", "MONTHS": "måneder", "YEARS": "år", "PERCENT": "%",
    "n_SUB_NO_CONTRACT": "Ingen gældende kontrakt med den", "n_SUB_ENDS_FIRST": "Dens kontrakt slutter før kundens",
    "n_SUB_LOOSER": "Den har lovet mindre, end vi har", "n_SUB_NOT_PASSED_ON": "Krav, der ikke er stillet videre til den",
    "n_SUB_UNCLEAR": "Frister og niveauer, der ikke kan sammenlignes", "n_SUB_NO_FIGURES": "Stillet videre uden tal; læs begge",
    "n_SUB_REVIEW_LATE": "Den skulle have været gennemgået", "n_SUB_NO_EXIT": "Der er ingen exitplan",
    "n_SUB_EXIT_NOT_TESTED": "Exitplanen er ikke testet", "n_SUB_NO_REPORT": "Ingen erklæring fra den",
    "n_SUB_REPORT_ENDED": "Ingen erklæring dækker tiden efter",
    "n_SUB_REPORT_UNREVIEWED": "Ingen har gennemgået erklæringen",
    "n_SUB_CARVED_OUT": "Udeladt af dens erklæring",
    "n_SUB_CHAIN_NO_REPORT": "Ingen erklæring fra dens egen underleverandør",
    "n_SUB_NO_CONTROLS": "Ingen kontrol er registreret som udført af den",
}}
# an objective is met or not; a control works or does not
OBJECTIVE = {"en": {"NOT_MET": "Not met"}, "da": {"NOT_MET": "Ikke nået"}}
# "PENDING_CLARIFICATION" and the like are the programs' own words; one that is new here is shown as it is


class _Words:
    def __init__(self, language: str):
        self.language, self.texts = language, TEXTS[language]

    def __call__(self, key: str, *args: Any) -> str:
        return self.texts[key].format(*args)

    def value(self, code: Any) -> str:
        if code is None:
            return self.texts["unknown"]
        return self.texts.get(str(code), OBJECTIVE[self.language].get(str(code), str(code)))

    def note(self, note: Sequence[str]) -> str:
        code, detail = note
        return self.texts[f"n_{code}"] + (f": {detail}" if detail else "")

    def level(self, name: str) -> str:
        return self.texts.get(name.upper(), name)

    def amount(self, x: float, currency: str) -> str:
        figure = f"{float(f'{x:.2g}'):,.0f}"
        return (figure.replace(",", ".") if self.language == "da" else figure) + (f" {currency}" if currency else "")

    def chance(self, p: float) -> str:
        text = "< 1 %" if 0 < p < 0.01 else "> 99 %" if 0.99 < p < 1 else f"{p:.0%}".replace("%", " %")
        return text if self.language == "da" else text.replace(" %", "%")

    def proof(self, p: Dict[str, Any]) -> str:
        when = (p["start"] if p["start"] == p["end"] else f"{p['start'] or '?'} – {p['end'] or '?'}") \
            if p["start"] or p["end"] else self("undated")
        said = self.value(p["result"]) + (f", {self('unreviewed')}" if p["unreviewed"] else "")
        return f"{self.value(p['kind'])}: {p['title']} ({when}; {said})".replace(":  (", " (")

    def finding(self, f: Dict[str, Any]) -> str:
        due = f", {self('due', f['due'])}" if f["due"] else ""
        return f"{f['key']} {f['title']} ({self.value(f['severity'])}{due}{', ' + self('late') if f['late'] else ''})"

    def gap(self, g: Dict[str, Any]) -> str:
        due = f", {self('due', g['target_date'])}" if g["target_date"] else ""
        return f"{g['key']} {g['description']} ({self.value(g['severity'])}{due}{', ' + self('late') if g['late'] else ''})"

    def control(self, c: Dict[str, Any]) -> List[str]:
        """Its conclusions: design, implemented, works over time. An objective has one, in the last."""
        if c["type"] != "control":
            return ["", "", self("objective", self.value(c["conclusions"].get("OBJECTIVE")))]
        return [self.value(c["conclusions"].get(d)) for d in ("DESIGN", "IMPLEMENTATION", "OPERATING_EFFECTIVENESS")]

    def risks(self, c: Dict[str, Any]) -> str:
        if c["type"] != "control":
            return ""
        return self("unknown") if c["risks"] is None else "\n".join(
            f"{r['name']} ({self.level(r['level'])})" for r in c["risks"]) or self("none")


    def limit(self, t: Optional[Dict[str, Any]]) -> str:
        if t is None:
            return self("no_figure")
        figure = f"{t['value']:g}"
        figure = figure.replace(".", ",") if self.language == "da" else figure
        return self(t["comparison"], f"{figure} {self(t['unit'])}" if self.language == "da" or t["unit"] != "PERCENT"
                    else f"{figure}%")

    def limits(self, r: Dict[str, Any]) -> str:
        return "\n".join(f"{c['what']}: {self.limit(c['ours'])} / {self.limit(c['theirs'])}" for c in r["comparisons"])

    def why(self, r: Dict[str, Any]) -> str:
        """The state of a requirement towards a subcontractor, with the reason someone gave."""
        return self.value(r["state"]) + (f" ({r['not_needed']['reason']})" if r["not_needed"] else "")

    def assurance(self, r: Dict[str, Any]) -> List[str]:
        until = r["period_end"] or "?"
        return [r["title"], f"{r['period_start'] or '?'} – {until}" + (f" ({r['bridge_until']})" if r["bridge_until"] else ""),
                self.value(r["opinion"]), "\n".join(r["exceptions"]), r["carve_outs"] or "",
                f"{r['reviewed_on']} {r['reviewed_by'] or ''}".strip() if r["reviewed_on"] else self("no")]

    def facts(self, x: Dict[str, Any]) -> List[Tuple[str, str]]:
        until = x["until"] or self("no_end" if x["in_force"] else "not_in_force")
        plan = self("no") if not x["exit_plan"] else (
            self("exit_tested", x["exit_tested"]) if x["exit_tested"] else self("exit_untested"))
        return [(self("tier"), self.value(x["tier"])), (self("contract_until"), f"{until} ({', '.join(x['contracts'])})"
                                                        if x["contracts"] else until),
                (self("next_review"), x["next_review"] or self("unknown")), (self("exit"), plan),
                (self("own_subs"), ", ".join(x["own"]) or self("none")),
                (self("services"), ", ".join(x["services"]) or self("none")),
                (self("customers"), ", ".join(x["customers"]) or self("none"))]


STATE_ORDER = ("LOOSER", "NOT_PASSED_ON", "UNCLEAR", "NO_FIGURES", "NO_MARGIN", "PASSED_ON", "NOT_NEEDED")


def _worst_first(x: Dict[str, Any]) -> List[Dict[str, Any]]:
    return sorted(x["requirements"], key=lambda r: STATE_ORDER.index(r["state"]))      # keys keep their order


def _word_subcontractor(d: "_Word", w: _Words, x: Dict[str, Any], report: Report) -> None:
    d.paragraph(x["name"], "Heading2")
    d.table(w.facts(x), (1, 4), header=False)
    for n in x["notes"]:
        d.paragraph("• " + w.note(n), color=_RED)
    if x["requirements"]:
        d.paragraph(w("passed_on"), bold=True)
        d.table([[w("requirement"), w("state"), w("theirs"), w("limits")]] + [
            [f"{r['key']} {r['title']}", w.why(r), ", ".join(q["key"] for q in r["passed_on_to"]), w.limits(r)]
            for r in _worst_first(x)], (5, 4, 2, 7))
    if x["controls"]:
        d.paragraph(w("its_controls"), bold=True)
        d.table([[w(k) for k in ("control", "works", "proof", "findings", "notes")]] + [
            [c["label"], w.control(c)[2], "\n".join(w.proof(p) for p in c["proof"]) or w("p_NONE"),
             "\n".join(w.finding(f) for f in c["findings"]) or w("none"), "\n".join(w.note(n) for n in c["notes"])]
            for c in x["controls"]], (8, 4, 12, 9, 11))
    if x["reports"]:
        d.paragraph(w("its_reports"), bold=True)
        d.table([[w(k) for k in ("title_short", "covers", "opinion", "exceptions", "left_out", "reviewed")],
                 *(w.assurance(r) for r in x["reports"])], (6, 4, 3, 6, 6, 3))
    if report["with_risks"]:
        d.paragraph(w("risks") + ": " + ("; ".join(f"{r['name']} ({w.level(r['level'])})" for r in x["risks"]) or w("none")))
    if x["shared"]:
        d.paragraph(w("shared") + ": " + "; ".join(f"{s['name']} ({s['reason']})" for s in x["shared"]))


def _missing(report: Report, w: _Words) -> List[Tuple[str, str, str]]:
    """Requirement, where, what: every note in the report."""
    out = []
    for r in report["requirements"]:
        out += [(f"{r['key']} {r['title']}", "", w.note(n)) for n in r["notes"]]
        out += [(f"{r['key']} {r['title']}", c["label"], w.note(n)) for c in r["controls"] for n in c["notes"]]
    return out


def _head(report: Report, w: _Words) -> List[Tuple[str, str]]:
    c = report["contract"]
    return [(w("project"), f"{report['project']['key']} {report['project']['name']}"),
            (w("contract"), f"{c['key']} {c['name']}" if c else w("all")),
            (w("period"), f"{report['start']} – {report['end']}"), (w("made"), report["made"])]


def _remarks(report: Report, w: _Words) -> List[str]:
    out = [w("about")]
    if report["unfinished"]:
        out.append(w("unfinished"))
    if report["with_risks"]:
        out.append(w("synced", report["synced"]) if report["synced"] else w("never_synced"))
    out.append(w("sources") + ": " + "; ".join(
        w("entries", s["program"], s["entries"]) + ", " + w({True: "log_ok", False: "log_bad"}.get(s["ok"], "log_unknown"))
        for s in report["sources"]) + ".")
    return out


def _counts(report: Report, w: _Words) -> List[Tuple[str, int]]:
    rows = report["requirements"]
    # that no risk is linked can be right, so it is said but not counted
    flagged = sum(1 for r in rows if any(n[0] != "NO_RISK" for n in r["notes"]) or any(c["notes"] for c in r["controls"]))
    by_answer: Dict[str, int] = {}
    for r in rows:
        said = "NOT_APPLICABLE" if r["applicability"] == "NOT_APPLICABLE" else r["compliance"]
        by_answer[said] = by_answer.get(said, 0) + 1
    order = ["COMPLIANT", "PARTIALLY_COMPLIANT", "NON_COMPLIANT", "NOT_VERIFIED", "NOT_ASSESSED", "NOT_APPLICABLE"]
    return [(w("requirements"), len(rows)), (w("with_notes"), flagged)] + [
        (f"{w('conclusion')}: {w.value(k)}", by_answer[k])
        for k in sorted(by_answer, key=lambda k: order.index(k) if k in order else 9)]


# -- Word ----------------------------------------------------------------------------------------------------------

_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_PACKAGE = "http://schemas.openxmlformats.org/package/2006"
_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_BLUE, _RED = "1F4E79", "A93226"
_WIDTH = 14570                                         # twentieths of a point between the margins, A4 on its side


def _clean(text: Any) -> str:
    """Without the characters XML does not allow, which Word and Excel refuse a file for."""
    return "".join(ch for ch in str(text) if ch in "\t\n" or (ch >= " " and not "\ud800" <= ch <= "\udfff"
                                                              and ch not in "\ufffe\uffff"))


class _Word:
    def __init__(self) -> None:
        self.body: List[str] = []

    @staticmethod
    def _run(text: Any, bold: bool = False, size: Optional[int] = None, color: Optional[str] = None) -> str:
        look = ("<w:b/>" if bold else "") + (f'<w:color w:val="{color}"/>' if color else "") + (
            f'<w:sz w:val="{size * 2}"/>' if size else "")
        lines = "<w:br/>".join(f'<w:t xml:space="preserve">{escape(x)}</w:t>' for x in _clean(text).split("\n"))
        return f"<w:r>{f'<w:rPr>{look}</w:rPr>' if look else ''}{lines}</w:r>"

    def paragraph(self, text: Any, style: str = "", **look: Any) -> None:
        kind = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        self.body.append(f"<w:p>{kind}{self._run(text, **look)}</w:p>")

    def table(self, rows: Sequence[Sequence[Any]], shares: Sequence[int], header: bool = True) -> None:
        widths = [_WIDTH * s // sum(shares) for s in shares]
        lines = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>'
                        for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        out = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(widths)}" w:type="dxa"/><w:tblBorders>{lines}</w:tblBorders>'
               '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/>'
               '</w:tblCellMar></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{x}"/>' for x in widths) + "</w:tblGrid>"]
        for n, row in enumerate(rows):
            top = header and n == 0
            shade = f'<w:shd w:val="clear" w:color="auto" w:fill="{_BLUE}"/>' if top else ""
            cells = "".join(
                f'<w:tc><w:tcPr><w:tcW w:w="{x}" w:type="dxa"/>{shade}</w:tcPr><w:p><w:pPr><w:spacing w:before="20" '
                f'w:after="20"/></w:pPr>{self._run(v, bold=top, size=9, color="FFFFFF" if top else None)}</w:p></w:tc>'
                for x, v in zip(widths, row, strict=True))
            out.append(f"<w:tr><w:trPr><w:cantSplit/>{'<w:tblHeader/>' if top else ''}</w:trPr>{cells}</w:tr>")
        self.body.append("".join(out) + "</w:tbl><w:p/>")

    def save(self, title: str) -> bytes:
        styles = "".join(
            f'<w:style w:type="paragraph" w:styleId="{i}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/>'
            f'<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="{before}" w:after="80"/>'
            f'{f"<w:outlineLvl w:val={chr(34)}{level}{chr(34)}/>" if level is not None else ""}</w:pPr><w:rPr><w:b/>'
            f'<w:color w:val="{_BLUE}"/><w:sz w:val="{size}"/></w:rPr></w:style>'
            for i, name, level, size, before in (("Title", "Title", None, 40, 0), ("Heading1", "heading 1", 0, 30, 280),
                                                 ("Heading2", "heading 2", 1, 24, 200)))
        types = "application/vnd.openxmlformats-officedocument.wordprocessingml"
        parts = {
            "[Content_Types].xml": f'<Types xmlns="{_PACKAGE}/content-types"><Default Extension="rels" ContentType="'
            'application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="'
            f'application/xml"/><Override PartName="/word/document.xml" ContentType="{types}.document.main+xml"/>'
            f'<Override PartName="/word/styles.xml" ContentType="{types}.styles+xml"/><Override PartName="/docProps/core.xml"'
            ' ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
            "_rels/.rels": f'<Relationships xmlns="{_PACKAGE}/relationships"><Relationship Id="rId1" Type="{_OFFICE}/'
            f'officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="{_PACKAGE}/relationships/metadata/'
            'core-properties" Target="docProps/core.xml"/></Relationships>',
            "docProps/core.xml": f'<cp:coreProperties xmlns:cp="{_PACKAGE}/metadata/core-properties" xmlns:dc="'
            f'http://purl.org/dc/elements/1.1/"><dc:title>{escape(_clean(title))}</dc:title></cp:coreProperties>',
            "word/_rels/document.xml.rels": f'<Relationships xmlns="{_PACKAGE}/relationships"><Relationship Id="rId1" '
            f'Type="{_OFFICE}/styles" Target="styles.xml"/></Relationships>',
            "word/styles.xml": f'<w:styles xmlns:w="{_W}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" '
            'w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="21"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing '
            'w:after="100"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" '
            f'w:styleId="Normal"><w:name w:val="Normal"/></w:style>{styles}</w:styles>',
            "word/document.xml": f'<w:document xmlns:w="{_W}"><w:body>{"".join(self.body)}<w:sectPr><w:pgSz w:w="16838" '
            'w:h="11906" w:orient="landscape"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" '
            'w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>'}
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for name, text in parts.items():
                z.writestr(name, (_XML + text).encode("utf-8"))
        return out.getvalue()


def to_word(report: Report, language: str = "en") -> bytes:
    w, d = _Words(language), _Word()
    d.paragraph(w("title"), "Title")
    d.table(_head(report, w), (1, 4), header=False)
    for text in _remarks(report, w):
        d.paragraph(text)
    d.paragraph(w("summary"), "Heading1")
    d.table([(w("what"), w("count")), *_counts(report, w)], (4, 1))
    d.paragraph(w("missing"), "Heading1")
    tally: Dict[str, List[str]] = {}
    for r in report["requirements"]:
        for code in {n[0] for n in r["notes"]} | {n[0] for c in r["controls"] for n in c["notes"]}:
            tally.setdefault(code, []).append(r["key"])
    if tally:
        d.table([(w("what"), w("count"), w("requirements"))] + [
            (w(f"n_{code}"), len(keys), ", ".join(keys)) for code, keys in sorted(
                tally.items(), key=lambda x: (-len(x[1]), x[0]))], (5, 1, 6))
    else:
        d.paragraph(w("nothing_missing"))
    d.paragraph(w("requirements"), "Heading1")
    if not report["requirements"]:
        d.paragraph(w("no_requirements"))
    with_risks = report["with_risks"]
    for r in report["requirements"]:
        d.paragraph(f"{r['key']} {r['title']}", "Heading2")
        d.paragraph(r["text"])
        line = f"{w('applies')}: {w.value(r['applicability'])}. {w('conclusion')}: {w.value(r['compliance'])}."
        if r["concluded"]:
            line += f" {w('concluded', r['concluded'], r['concluded_by'])}."
        if r["owner"]:
            line += f" {w('owner')}: {r['owner']}."
        d.paragraph(line, bold=True)
        for n in r["notes"]:
            d.paragraph("• " + w.note(n), color=_RED)
        if r["controls"]:
            head = [w(k) for k in ("control", "design", "implemented", "works", "proof", "findings")]
            rows = []
            for c in r["controls"]:
                proof = "\n".join([w.proof(p) for p in c["proof"]] or [w("p_NONE")])
                rows.append([c["label"], *w.control(c), proof, "\n".join(w.finding(f) for f in c["findings"])
                             or (w("none") if c["type"] == "control" else "")]
                            + ([w.risks(c)] if with_risks else []) + ["\n".join(w.note(n) for n in c["notes"])])
            d.table([head + ([w("risks")] if with_risks else []) + [w("notes")], *rows],
                    (8, 4, 4, 5, 12, 9, *((7,) if with_risks else ()), 11))
        for heading, items in ((w("other_proof"), [w.proof(p) for p in r["proof"]]),
                               (w("gaps"), [w.gap(g) for g in r["gaps"]])):
            if items:
                d.paragraph(heading + ": " + "; ".join(items))
    if report["subcontractors"] is not None or report["chain_unknown"]:
        d.paragraph(w("subcontractors"), "Heading1")
        for x in report["subcontractors"] or []:
            _word_subcontractor(d, w, x, report)
        if not report["subcontractors"]:
            d.paragraph(w("chain_unknown" if report["chain_unknown"] else "no_subcontractors"))
    if with_risks:
        d.paragraph(w("risks"), "Heading1")
        d.paragraph(w("risk_note"))
        d.table([[w(k) for k in ("risk", "level", "chance", "loss", "requirements")]] + [
            [x["name"], w.level(x["level"]), w.chance(x["chance"]), w.amount(x["loss"], report["currency"]),
             ", ".join(r["key"] for r in report["requirements"] if any(y["id"] == x["id"] for y in r["risks"]))]
            for x in report["risks"]] or [[w("none")] * 5], (6, 3, 2, 3, 5))
    if not report["contract"]:
        d.paragraph(w("other_findings"), "Heading1")
    if report["other_findings"]:
        d.table([[w(k) for k in ("finding", "severity", "deadline", "state", "owner")]] + [
            [f"{f['key']} {f['title']}", w.value(f["severity"]), (f["due"] or "") + (f" {w('late')}" if f["late"] else ""),
             w.value(f["state"]), f["owner"] or ""] for f in report["other_findings"]], (7, 2, 3, 3, 3))
    elif not report["contract"]:
        d.paragraph(w("none"))
    return d.save(w("title"))


# -- Excel ---------------------------------------------------------------------------------------------------------

def to_excel(report: Report, language: str = "en") -> bytes:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
    except ImportError:
        raise SystemExit("An Excel file needs openpyxl, which the three programs bring: py -m pip install openpyxl") from None
    w, book = _Words(language), Workbook()
    book.remove(book.active)

    def sheet(name: str, rows: Sequence[Sequence[Any]], widths: Sequence[int], header: bool = True) -> Any:
        s = book.create_sheet(name[:31])
        for y, row in enumerate(rows, start=1):
            for x, value in enumerate(row, start=1):
                c = s.cell(y, x)
                if isinstance(value, (int, float)):
                    c.value = value
                elif value not in (None, ""):
                    c.value = _clean(value)[:32_000]    # what a cell holds
                    c.data_type = "s"                 # a text that starts with = is a text, never a formula
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if header and y == 1:
                    c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor=_BLUE)
        for x, width in enumerate(widths):
            s.column_dimensions["ABCDEFGHIJKLMNOP"[x]].width = width
        if header:
            s.freeze_panes = "A2"
            if len(rows) > 1:
                s.auto_filter.ref = s.dimensions
        s.page_setup.orientation, s.page_setup.fitToHeight = "landscape", 0
        s.sheet_properties.pageSetUpPr.fitToPage = True
        return s

    sheet(w("summary"), [(w("title"), ""), *_head(report, w), ("", ""), *_counts(report, w), ("", ""),
                         *((t, "") for t in _remarks(report, w))], (70, 60), header=False)["A1"].font = Font(bold=True, size=14)
    rows, proofs = [], []
    for r in report["requirements"]:
        base = [r["contract"], r["key"], r["title"], r["text"], r["owner"], w.value(r["applicability"]),
                w.value(r["compliance"]), r["concluded"]]
        for c in r["controls"] or [None]:
            rows.append(base + (["", "", "", "", "", ""] if c is None else [
                c["label"], *w.control(c), "\n".join(w.proof(p) for p in c["proof"]) or w("p_NONE"),
                "\n".join(w.finding(f) for f in c["findings"])]) + ([w.risks(c) if c else ""] if report["with_risks"] else [])
                + ["\n".join(w.note(n) for n in [*r["notes"], *(c["notes"] if c else [])])])
        proofs += [[r["key"], label, w.value(p["kind"]), p["title"], p["reference"], p["start"], p["end"],
                    w.value(p["result"]), w("no") if p["unreviewed"] else w("yes"), w("yes") if p["counts"] else w("no")]
                   for label, items in [("", r["proof"]), *((c["label"], c["proof"]) for c in r["controls"])] for p in items]
    sheet(w("requirements"), [[w("contract"), w("requirement"), w("title_short"), w("text"), w("owner"), w("applies"),
                               w("conclusion"), w("made_on"), w("control"), w("design"), w("implemented"), w("works"),
                               w("proof"), w("findings"), *([w("risks")] if report["with_risks"] else []), w("notes")],
                              *rows], (9, 9, 28, 45, 18, 12, 16, 12, 30, 12, 12, 16, 45, 35, *((28,) if report["with_risks"]
                                                                                            else ()), 45))
    sheet(w("notes"), [(w("requirement"), w("control"), w("what")), *_missing(report, w)], (40, 40, 80))
    if report["subcontractors"] is not None or report["chain_unknown"]:
        chain = report["subcontractors"] or []
        said = [(x["name"], name, value) for x in chain for name, value in [
            *w.facts(x), *((w("notes"), w.note(n)) for n in x["notes"]),
            *((w("its_controls"), f"{c['label']}: {w.control(c)[2]}") for c in x["controls"]),
            *((w("its_reports"), " · ".join(t for t in w.assurance(r) if t)) for r in x["reports"]),
            *((w("shared"), f"{s['name']} ({s['reason']})") for s in x["shared"])]]
        sheet(w("subcontractors"), [(w("subcontractor"), w("what"), ""), *(said or [(
            w("chain_unknown" if report["chain_unknown"] else "no_subcontractors"), "", "")])], (34, 34, 90))
        sheet(w("passed_on")[:31], [[w("subcontractor"), w("requirement"), w("title_short"), w("state"), w("theirs"),
                                     w("limits")]] + [
            [x["name"], r["key"], r["title"], w.why(r), ", ".join(q["key"] for q in r["passed_on_to"]), w.limits(r)]
            for x in chain for r in _worst_first(x)], (34, 12, 40, 30, 14, 70))
    sheet(w("proof"), [[w("requirement"), w("control"), w("kind"), w("what"), w("ref"), w("from"), w("to"), w("result"),
                        w("reviewed"), w("counts")], *proofs], (10, 34, 12, 40, 40, 12, 12, 22, 12, 14))
    if report["with_risks"]:
        s = sheet(w("risks"), [[w("risk"), w("level"), w("chance"), f"{w('loss')} {report['currency']}".strip()], *(
            [x["name"], w.level(x["level"]), x["chance"], float(f"{x['loss']:.2g}")] for x in report["risks"])], (40, 24, 16, 28))
        for y in range(2, len(report["risks"]) + 2):
            s.cell(y, 3).number_format, s.cell(y, 4).number_format = "0%", "#,##0"
    every = {f["id"]: f for r in report["requirements"] for c in r["controls"] for f in c["findings"]}
    at = {i: ", ".join(r["key"] for r in report["requirements"] if any(f["id"] == i for c in r["controls"]
                                                                       for f in c["findings"])) for i in every}
    sheet(w("findings"), [[w(k) for k in ("finding", "severity", "deadline", "state", "owner", "requirements")]] + [
        [f"{f['key']} {f['title']}", w.value(f["severity"]), (f["due"] or "") + (f" {w('late')}" if f["late"] else ""),
         w.value(f["state"]), f["owner"], at.get(f["id"], "")] for f in [*every.values(), *report["other_findings"]]],
        (55, 12, 24, 22, 22, 30))
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


WRITERS: Dict[str, Callable[[Report, str], bytes]] = {".docx": to_word, ".xlsx": to_excel}
