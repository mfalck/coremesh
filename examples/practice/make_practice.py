"""
Fills ContractMesh, AssuranceMesh and RiskMesh with one invented case to practise on (the data is in Danish):
a pension company under DORA, its IT supplier (you), and the two subcontractors that run the operation.

    py examples/practice/make_practice.py D:\\practice

Needs the three programs installed in the same Python. Writes only to the folder given, which must be new or empty.
Everything in it is invented: names, companies, contracts and amounts. Dates are counted from the day it is run.
Fifteen things are wrong on purpose; exercise.da.md asks for them, and answers.da.md has them.
"""

import datetime as dt
import os
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional

TODAY = dt.date.today()
ME = "Mig"
ISO, DORA = ("ISO/IEC 27001", "2022"), ("DORA", "2022/2554")


def day(offset: int) -> dt.date:
    return TODAY + dt.timedelta(days=offset)


def month(back: int) -> "tuple[dt.date, dt.date]":
    """The first and last day of the month `back` months ago (1: last month)."""
    y, m = divmod(TODAY.year * 12 + TODAY.month - 1 - back, 12)
    first = dt.date(y, m + 1, 1)
    return first, (first + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)


def last_half_year() -> dt.date:
    """The first day of the last finished half-year."""
    half = (TODAY.year * 2 + (TODAY.month > 6)) - 1
    return dt.date(half // 2, half % 2 * 6 + 1, 1)


# since when the control has run as it is described now: from then on each period needs its proof
SINCE = {"DRI-01": month(3)[0], "DRI-02": month(4)[0], "DRI-03": month(2)[0], "DRI-04": month(4)[0],
         "DRI-05": month(3)[0], "BER-01": month(5)[0], "LEV-01": month(6)[0], "ADG-02": last_half_year()}


def refs(iso: List[str], dora: List[str]) -> List[Dict[str, str]]:
    return ([{"framework": ISO[0], "version": ISO[1], "ref": r} for r in iso]
            + [{"framework": DORA[0], "version": DORA[1], "ref": r} for r in dora])


# number, title, wording, category, priority, owner, days after commencement, the subcontractors' term (or None)
REQUIREMENTS: List[Any] = [
    ("4.1", "Drift og placering af data", "Leverandøren oplyser, hvor ydelserne drives, og hvor data opbevares, og "
     "varsler ændringer 60 dage før.", "DORA Art. 30(2)(b)", "HIGH", "Kontraktansvarlig", None, "U-2.1"),
    ("4.2", "Brug af underleverandører", "Leverandøren hæfter for sine underleverandører og sikrer, at kravene i dette "
     "bilag også gælder for dem.", "DORA Art. 30(2)(a)", "HIGH", "Kontraktansvarlig", None, "U-1.3"),
    ("5.1", "Daglig backup", "Kundens data sikkerhedskopieres hver dag. Gendannelse testes mindst hvert kvartal, og "
     "resultatet dokumenteres.", "Drift", "CRITICAL", "Driftsansvarlig", 30, "U-4.1"),
    ("5.2", "Rettelse af sårbarheder", "Kritiske sårbarheder rettes inden 14 dage og høje inden 30 dage.", "Drift",
     "CRITICAL", "Driftsansvarlig", None, "U-4.2"),
    ("5.3", "Gennemgang af logge", "Sikkerhedslogge gennemgås løbende, og gennemgangen dokumenteres hver måned.",
     "Drift", "HIGH", "Driftsansvarlig", None, "U-4.3"),
    ("5.4", "Privilegerede adgange", "Privilegerede adgange er personlige, tidsbegrænsede og beskyttet med "
     "multifaktor.", "Adgang", "CRITICAL", "Sikkerhedsansvarlig", None, "U-4.4"),
    ("5.5", "Gennemgang af adgange", "Alle adgange til kundens systemer gennemgås mindst hvert halve år.", "Adgang",
     "HIGH", "Sikkerhedsansvarlig", None, "U-4.5"),
    ("5.6", "Ændringer", "Ændringer i produktion er godkendt og testet, før de sættes i drift.", "Drift", "MEDIUM",
     "Driftsansvarlig", None, "U-4.6"),
    ("6.1", "Underretning om hændelser", "Leverandøren underretter kunden om alvorlige it-hændelser senest 4 timer "
     "efter, at de er opdaget.", "DORA Art. 30(3)(b)", "CRITICAL", "Sikkerhedsansvarlig", None, "U-5.1"),
    ("6.2", "Beredskab", "Beredskabsplaner testes mindst én gang om året sammen med de underleverandører, der har "
     "betydning for ydelsen.", "DORA Art. 30(3)(c)", "HIGH", "Driftsansvarlig", 180, "U-5.2"),
    ("6.3", "Trusselsbaseret penetrationstest", "Leverandøren deltager i kundens trusselsbaserede penetrationstest "
     "(TLPT), når kunden er omfattet af den.", "DORA Art. 30(3)(d)", "MEDIUM", None, None, None),
    ("7.1", "Ret til revision", "Kunden, dens revisor og myndighederne har ret til adgang, inspektion og revision, også "
     "hos underleverandører.", "DORA Art. 30(3)(e)", "HIGH", "Kontraktansvarlig", None, "U-6.1"),
    ("7.2", "Årlig erklæring", "Leverandøren afleverer hvert år en revisorerklæring, der dækker de ydelser, kunden "
     "bruger.", "Dokumentation", "HIGH", "Sikkerhedsansvarlig", None, "U-6.2"),
    ("7.3", "Exitplan", "Leverandøren har en testet exitplan, så kunden kan flytte ydelserne uden afbrydelse.",
     "DORA Art. 30(3)(f)", "HIGH", "Kontraktansvarlig", 365, None),
]

SUB_TERMS = {
    "U-1.3": ("Videreførte krav", "Underleverandøren overholder kravene i dette bilag og stiller dem til egne "
              "underleverandører."),
    "U-2.1": ("Driftssteder", "Drift og data ligger i Danmark. Ændringer varsles 90 dage før."),
    "U-4.1": ("Backup", "Daglig backup. Gendannelsestest hvert kvartal med rapport til leverandøren."),
    "U-4.2": ("Sårbarheder", "Kritiske rettes inden 14 dage og høje inden 30 dage. Status rapporteres hver måned."),
    "U-4.3": ("Logge", "Logge gennemgås hver dag. Rapport afleveres hver måned."),
    "U-4.4": ("Privilegerede adgange", "Personlige, tidsbegrænsede og med multifaktor."),
    "U-4.5": ("Gennemgang af adgange", "Gennemgang hvert halve år."),
    "U-4.6": ("Ændringer", "Godkendelse og test før produktion."),
    "U-5.1": ("Underretning", "Underleverandøren underretter leverandøren om alvorlige hændelser inden 24 timer."),
    "U-5.2": ("Beredskab", "Deltager i en årlig fælles test."),
    "U-6.1": ("Revision", "Leverandøren, dens kunder og myndigheder har ret til revision."),
    "U-6.2": ("Erklæring", "Årlig ISAE 3402 type 2."),
}

# what a limit is about, how it is counted: the customer's requirement and figure, the subcontractor's term and figure
LIMITS: List[Any] = [
    ("Varsel om ændringer", "AT_LEAST", "DAYS", "4.1", 60, "U-2.1", 90),
    ("Tid mellem gendannelsestest", "AT_MOST", "MONTHS", "5.1", 3, "U-4.1", 3),
    ("Kritiske sårbarheder", "AT_MOST", "DAYS", "5.2", 14, "U-4.2", 14),
    ("Høje sårbarheder", "AT_MOST", "DAYS", "5.2", 30, "U-4.2", 30),
    ("Tid mellem lograpporter", "AT_MOST", "MONTHS", "5.3", 1, "U-4.3", 1),
    ("Tid mellem gennemgange af adgange", "AT_MOST", "MONTHS", "5.5", 6, "U-4.5", 6),
    ("Besked om en alvorlig hændelse", "AT_MOST", "HOURS", "6.1", 4, "U-5.1", 24),
    ("Tid mellem beredskabstest", "AT_MOST", "YEARS", "6.2", 1, "U-5.2", 1),
]

# key, title, what is done, kind, frequency, owner, ISO 27001 references, requirements, run by the subcontractor
CONTROLS: List[Any] = [
    ("DRI-01", "Daglig backup", "Backup af alle kundesystemer hver nat. Fejlede job følges op samme dag.",
     "CORRECTIVE", "DAILY", "Driftsansvarlig", ["A.8.13"], ["5.1"], True),
    ("DRI-02", "Test af gendannelse", "Hvert kvartal gendannes et tilfældigt system, og tid og resultat noteres.",
     "DETECTIVE", "QUARTERLY", "Driftsansvarlig", ["A.8.13", "A.5.30"], ["5.1"], True),
    ("DRI-03", "Rettelse af sårbarheder", "Ugentlig scanning. Kritiske rettes inden 14 dage, høje inden 30 dage.",
     "PREVENTIVE", "WEEKLY", "Driftsansvarlig", ["A.8.8"], ["5.2"], True),
    ("DRI-04", "Månedlig lograpport", "Underleverandøren gennemgår logge hver dag og sender en rapport hver måned. Vi "
     "læser den og følger op.", "DETECTIVE", "MONTHLY", "Sikkerhedsansvarlig", ["A.8.15", "A.8.16"], ["5.3"], True),
    ("DRI-05", "Ændringsstyring", "Ændringer godkendes i det ugentlige møde og testes før produktion.", "PREVENTIVE",
     "WEEKLY", "Driftsansvarlig", ["A.8.32"], ["5.6"], True),
    ("ADG-01", "Privilegeret adgang", "Administratorer logger på med personlig konto, multifaktor og tidsbegrænsning.",
     "PREVENTIVE", "CONTINUOUS", "Sikkerhedsansvarlig", ["A.8.2", "A.8.5"], ["5.4"], True),
    ("ADG-02", "Halvårlig gennemgang af adgange", "Systemejeren bekræfter alle adgange. Overflødige fjernes inden 5 "
     "arbejdsdage.", "DETECTIVE", "HALF_YEARLY", "Sikkerhedsansvarlig", ["A.5.18"], ["5.5"], True),
    ("HAE-01", "Underretning om hændelser", "Vagten vurderer hændelsen og underretter kunden efter en fast liste.",
     "CORRECTIVE", "CONTINUOUS", "Sikkerhedsansvarlig", ["A.5.24", "A.5.26"], ["6.1"], False),
    ("BER-01", "Årlig beredskabstest", "Fælles test med underleverandørerne ud fra et realistisk scenarie.",
     "DETECTIVE", "YEARLY", "Driftsansvarlig", ["A.5.29", "A.5.30"], ["6.2"], False),
    ("LEV-01", "Kvartalsvis opfølgning på underleverandører", "Møde med hver underleverandør om driftsrapporter, "
     "afvigelser og ændringer. Referatet arkiveres.", "DETECTIVE", "QUARTERLY", "Kontraktansvarlig",
     ["A.5.19", "A.5.22"], ["4.1", "4.2", "7.1"], False),
    ("LEV-02", "Gennemgang af erklæringer", "Underleverandørernes erklæringer læses: omfang, periode, undtagelser og de "
     "kontroller, vi selv skal have. Det sker, når en ny kommer.", "DETECTIVE", "AD_HOC", "Sikkerhedsansvarlig", ["A.5.22"], ["7.2"], False),
]


NIS2 = ("NIS2", "2022/2555")
# key, title, what must be achieved, what is measured, comparison, target, unit, owner, DORA, NIS2, ISO 27001, controls,
# requirement
OBJECTIVES: List[Any] = [
    ("MAAL-01", "Kundens systemer kan gendannes til tiden", "Efter et nedbrud er Pensionsudbetaling i drift igen inden "
     "for den tid, kunden har fået lovet.", "Tiden i kvartalets gendannelsestest", "AT_MOST", 4, "timer",
     "Driftsansvarlig", ["Art. 12"], ["Art. 21(2)(c)"], ["A.8.13"], ["DRI-01", "DRI-02"], "5.1"),
    ("MAAL-02", "Høje sårbarheder rettes til tiden", "Høje sårbarheder er rettet inden 30 dage.",
     "Andelen af månedens høje sårbarheder, der er rettet inden 30 dage", "AT_LEAST", 95, "%", "Driftsansvarlig",
     ["Art. 9"], ["Art. 21(2)(e)"], ["A.8.8"], ["DRI-03"], "5.2"),
    ("MAAL-03", "Kunden får besked til tiden", "Kunden får besked om en alvorlig hændelse inden for aftalens frist.",
     "Den længste tid fra en alvorlig hændelse er opdaget, til kunden har fået besked", "AT_MOST", 4, "timer",
     "Sikkerhedsansvarlig", ["Art. 30(3)(b)"], ["Art. 21(2)(b)"], ["A.5.24"], ["HAE-01"], "6.1"),
]


SCAN_HEADER = b"Host;Plugin ID;Name;Risk;CVE;First Found\n"


def next_scan() -> bytes:
    """The scan that the reader imports: one high vulnerability is open for too long, and one is new."""
    rows = (("srv-07", 20007, "Self-signed certificate", "Low", "", 90),
            ("srv-03", 20003, "Outdated web server", "High", "CVE-2026-0001", 36),
            ("srv-12", 20012, "Missing security update", "Critical", "CVE-2026-0002", 5))
    return SCAN_HEADER + b"".join(";".join(map(str, (*row, day(-found)))).encode() + b"\n" for *row, found in rows)


def _app_ref(app: str, kind: str, obj: Any, label: str) -> Dict[str, str]:
    return {"app": app, "type": kind, "id": obj.id, "label": label}


def limits(key: str) -> List[Dict[str, Any]]:
    """The limits of one requirement or one of the subcontractor's terms, as ContractMesh has them."""
    return [{"what": what, "comparison": how, "value": value, "unit": unit}
            for what, how, unit, ours, figure, theirs, their_figure in LIMITS
            for k, value in ((ours, figure), (theirs, their_figure)) if k == key]


def fill_contracts(cm: Any) -> Dict[str, Any]:
    """The parties, the two layers of contracts, and the requirements with their flow-down."""
    from contractmesh.models import Agreement, Customer, Service, Supplier
    out: Dict[str, Any] = {}
    out["project"] = p = cm.create_project("OEV", "Øvelse: Nordlys Pension", commencement_date=day(-240))
    backup = cm.create_party(Supplier, name="Klippe Backup (opdigtet)", tier="IMPORTANT", country="Danmark",
                             data_locations=["Danmark"], contract_start=day(-700), contract_end=day(400),
                             next_review=day(60), owner="Kontraktansvarlig")
    ops = cm.create_party(Supplier, name="Fjordby Drift (opdigtet)", tier="CRITICAL", country="Danmark",
                          data_locations=["Danmark"], subcontractor_ids=[backup.id], processes_personal_data=True,
                          certifications=["ISO/IEC 27001"], contract_start=day(-700), contract_end=day(400),
                          next_review=day(-20), owner="Kontraktansvarlig", exit_plan=False)
    customer = cm.create_party(Customer, name="Nordlys Pension (opdigtet)", sector="Pension",
                               regulations=["DORA", "GDPR"], critical_function=True, account_owner="Kontraktansvarlig")
    payout = cm.create_party(Service, name="Pensionsudbetaling", criticality="CRITICAL", supplier_ids=[ops.id],
                             rto_hours=4, rpo_hours=24, description="Beregner og udbetaler pension",
                             delivered_by="Kundedrift", owner="Driftsansvarlig", data_locations=["Danmark"])
    portal = cm.create_party(Service, name="Medlemsportal", criticality="HIGH", supplier_ids=[ops.id], rto_hours=8,
                             rpo_hours=24, description="Medlemmernes adgang til deres pension",
                             delivered_by="Kundedrift", owner="Driftsansvarlig", data_locations=["Danmark"])
    main = cm.create_contract("OEV", "K-1", "Driftsaftale med Nordlys Pension", customer_id=customer.id,
                              status="ACTIVE", effective_date=day(-240), expiration_date=day(1200))
    under = cm.create_contract("OEV", "U-1", "Underleverandøraftale med Fjordby Drift", supplier_id=ops.id,
                               status="ACTIVE", effective_date=day(-700), expiration_date=day(400))
    cm.create_party(Agreement, customer_id=customer.id, contract_id=main.id, service_ids=[payout.id, portal.id],
                    contract_value=9_000_000, notification_hours=4, audit_rights=True, exit_support=True,
                    penalty_per_hour=25_000, penalty_grace_hours=4, penalty_cap=500_000, penalty_annual_cap=1_500_000)
    versions = {}
    for contract, number, title in ((main, "Bilag 7", "Informationssikkerhed"), (under, "Bilag 3", "Sikkerhed i driften")):
        doc = cm.add_document(contract.id, title, number=number)
        versions[contract.id] = cm.add_document_version(doc.id, "1.0", issued=contract.effective_date,
                                                        location="Kontraktarkivet").id
    subs = {key: cm.create_requirement("OEV", key, title, text, contract_id=under.id, source_section=key[2:],
                                       source_version_id=versions[under.id], source_reference="Bilag 3",
                                       supplier_ids=[ops.id], owner="Kontraktansvarlig", category="Videreført krav",
                                       terms=limits(key))
            for key, (title, text) in SUB_TERMS.items()}
    reqs = {}
    for key, title, text, category, priority, owner, days, sub in REQUIREMENTS:
        r = cm.create_requirement("OEV", key, title, text, contract_id=main.id, source_section=key, category=category,
                                  source_version_id=versions[main.id], source_reference="Bilag 7", priority=priority,
                                  owner=owner, deadline_days=days, service_ids=[payout.id, portal.id],
                                  terms=limits(key))
        reqs[key] = r
        if sub:
            cm.link_requirements(r.id, subs[sub].id, "DEPENDS_ON")
        if key == "6.3":
            cm.decide_applicability(r.id, "PENDING_CLARIFICATION", ME, "Er kunden udpeget til TLPT?")
            cm.add_note(r.id, "Er kunden udpeget til trusselsbaseret penetrationstest?", kind="QUESTION")
        else:
            cm.decide_applicability(r.id, "APPLICABLE", ME, "Gælder for begge services")
    for r in subs.values():
        cm.decide_applicability(r.id, "APPLICABLE", ME, "Gælder for driften hos underleverandøren")
    out.update(project=p, ops=ops, backup=backup, payout=payout, portal=portal, requirements=reqs, subs=subs)
    return out


def fill_controls(am: Any, c: Dict[str, Any]) -> Dict[str, Any]:
    """The controls, the proof that they ran, the subcontractors' reports and the findings."""
    from assurancemesh import read_scan
    supplier = _app_ref("contractmesh", "supplier", c["ops"], c["ops"].name)
    controls, places, last = {}, {}, {}
    for key, title, text, kind, frequency, owner, iso, _, outside in CONTROLS:
        dora = {"HAE-01": ["Art. 30(3)(b)"], "BER-01": ["Art. 30(3)(c)"],
                "LEV-01": ["Art. 30(2)(a)", "Art. 30(2)(b)", "Art. 30(3)(e)"]}.get(key, [])
        x = controls[key] = am.create_control(key, title, text, kind=kind, frequency=frequency, owner=owner,
                                              framework_refs=refs(iso, dora))
        places[key] = am.add_implementation(
            x.id, "Driften hos Fjordby Drift" if outside else "Hos os", state="IMPLEMENTED", implemented_on=SINCE.get(key, day(-230)),
            environment="Produktion", supplier=supplier if outside else None, owner=owner,
            operator="Fjordby Drift" if outside else owner)
        am.assess(x.id, "DESIGN", "EFFECTIVE", "Beskrivelsen dækker kravet", ME, assessed_on=day(-200))
        am.assess(x.id, "IMPLEMENTATION", "EFFECTIVE", "Set i drift ved gennemgang", ME, assessed_on=day(-190))

    def proof(key: str, title: str, back: int, **more: Any) -> Any:
        start, end = month(back)
        return am.register_evidence(f"{title} {start:%Y-%m}", f"Sagsarkivet/{key}/{start:%Y-%m}", source="Fjordby Drift",
                                    period_start=start, period_end=end, control_ids=[controls[key].id], **more)

    def tested(key: str, back: int, result: str = "PASSED", sample: int = 5, exceptions: int = 0, text: str = "",
               evidence: Any = ()) -> Any:
        start, end = month(back)
        t = am.record_test(controls[key].id, "INSPECTION", result, ME, implementation_id=places[key].id,
                           performed_on=min(end + dt.timedelta(days=5), TODAY), sample_size=sample, population=30,
                           exceptions=exceptions, period_start=start, period_end=end, description=text,
                           evidence_ids=[e.id for e in evidence])
        last[key] = t
        return t

    def works(key: str, tests: List[Any], conclusion: str = "EFFECTIVE", why: str = "Bygger på de nævnte tests",
              on: Optional[dt.date] = None) -> None:
        am.assess(controls[key].id, "OPERATING_EFFECTIVENESS", conclusion, why, ME, test_ids=[t.id for t in tests],
                  assessed_on=on or max(t.performed_on for t in tests), review_by=day(120))

    # what is documented as it should be
    for key, title in (("DRI-01", "Backuprapport"), ("DRI-05", "Ændringsreferater")):
        works(key, [tested(key, b, evidence=[proof(key, title, b)]) for b in (3, 2, 1)])
    works("BER-01", [tested("BER-01", 5, sample=1, text="Scenarie: driftscentret er nede i 12 timer")])
    works("LEV-01", [tested("LEV-01", b, sample=1) for b in (6, 3)])
    # the access review (ADG-02) has no proof for the last half-year
    # the log reports: one month is missing
    logs = [proof("DRI-04", "Lograpport", b) for b in (4, 3, 1)]
    works("DRI-04", [tested("DRI-04", 3, sample=2, text="Rapporterne for to måneder læst", evidence=logs[:2])])
    # patching: works in part, and one finding is late
    patches = [proof("DRI-03", "Sårbarhedsrapport", b) for b in (2, 1)]
    late = tested("DRI-03", 2, "PASSED_WITH_EXCEPTIONS", 20, 3, "3 af 20 høje sårbarheder rettet efter fristen",
                  patches[:1])
    works("DRI-03", [late], "PARTIALLY_EFFECTIVE", "Kritiske rettes til tiden, høje gør ikke altid")
    # the subcontractor's certificate runs out, and its report leaves the backup supplier out
    certificate = am.register_evidence("ISO/IEC 27001-certifikat, Fjordby Drift", "Leverandørarkivet/certifikat",
                                       source="Fjordby Drift", expires=day(20), control_ids=[controls["LEV-02"].id])
    report = am.register_report(
        "ISAE 3402 type 2, Fjordby Drift", "ISAE_3402", "Leverandørarkivet/isae3402", report_type="TYPE_2",
        issuer="Revisionsfirmaet Fyrtårn (opdigtet)", subject=supplier, opinion="QUALIFIED",
        period_start=day(-480), period_end=day(-115), issued=day(-70), scope="Drift, adgang og ændringer",
        carve_outs="Klippe Backup: backup og opbevaring er ikke omfattet",
        user_entity_controls=["Kunden gennemgår egne brugeres adgange"],
        exceptions=[{"text": "4 af 25 fratrådte medarbejdere havde adgang i mere end 5 dage"}],
        control_ids=[controls[k].id for k in ("DRI-05", "ADG-01", "ADG-02")])
    am.create_finding("F-01", "Høje sårbarheder rettes for sent", control_id=controls["DRI-03"].id, test_id=late.id,
                      source="CONTROL_TEST", severity="HIGH", owner="Driftsansvarlig", found_on=late.performed_on,
                      due=day(-10), description="3 af 20 høje sårbarheder var åbne i mere end 30 dage")
    f = {x.key: x.id for x in am.findings()}
    am.create_task(f["F-01"], "Aftal med Fjordby Drift, at de sender en liste over åbne sårbarheder hver uge",
                   owner="Driftsansvarlig", due=day(-12))
    am.create_finding("F-02", "Adgange for fratrådte lukkes for sent", control_id=controls["ADG-02"].id,
                      report_id=report.id, source="ASSURANCE_REPORT", severity="MEDIUM", owner=None,
                      found_on=day(-60), due=day(45), description="Fra erklæringen: 4 af 25 fratrådte medarbejdere")
    objectives = {}
    for key, title, statement, measure, comparison, target, unit, owner, dora, nis2, iso, serve, _ in OBJECTIVES:
        objectives[key] = am.create_objective(
            key, title, statement, measure, target, comparison=comparison, unit=unit, owner=owner,
            control_ids=[controls[k].id for k in serve],
            provisions=refs(iso, dora) + [{"framework": NIS2[0], "version": NIS2[1], "ref": r} for r in nis2])
    start, end = month(2)
    share = am.record_measurement("MAAL-02", 85, ME, period_start=start, period_end=end,
                                  measured_on=late.performed_on, note="17 af 20", evidence_ids=[patches[0].id])
    am.assess_objective("MAAL-02", "NOT_MET", "17 af 20 blev rettet til tiden", ME, measurement_ids=[share.id],
                        assessed_on=late.performed_on, review_by=day(60))
    # MAAL-03 has neither a measurement nor a conclusion
    am.create_policy(
        "POL-01", "Adgangsstyring", "Sikkerhedschef",
        "Privilegerede brugere logger på med to faktorer. Adgange gennemgås hvert halve år.",
        "Dokumentarkivet: Adgangsstyring", "Sikkerhedschef", provisions=refs(["A.5.15", "A.8.2"], []),
        control_ids=[controls[k].id for k in ("ADG-01", "ADG-02")])
    am.decide_policy("POL-01", 1, "APPROVED", "Direktør", decided_on=day(-200), review_by=day(165),
                     comment="Godkendt før programmet blev taget i brug")
    am.request_exception(
        "POL-01", "UND-01", "Driftskonsollen hos Fjordby Drift har ikke to faktorer", "Fjordby Drifts driftskonsol",
        "Konsollen understøtter det ikke, før den er opgraderet", day(-12), "Driftsansvarlig", requested_on=day(-103),
        risk="En stjålet adgangskode giver adgang til driften af begge services",
        measures="Konsollen kan kun nås fra driftsnettet", control_ids=[controls["ADG-01"].id])
    am.decide_exception("UND-01", "APPROVED", "Sikkerhedschef", "Kun i tre måneder", decided_on=day(-102))
    am.create_policy(
        "POL-02", "Underretning om hændelser", "Servicechef",
        "Kunden får besked inden 24 timer efter en større hændelse.", "Dokumentarkivet: Hændelser", "Servicechef",
        provisions=refs(["A.5.24", "A.5.26"], []), objective_ids=[objectives["MAAL-03"].id])
    am.decide_policy("POL-02", 1, "APPROVED", "Direktør", decided_on=day(-300), review_by=day(65),
                     comment="Godkendt før programmet blev taget i brug")
    am.revise_policy("POL-02", "Kundens krav 6.1 er 4 timer", ME,
                     requires="Kunden får besked inden 4 timer efter en større hændelse.")
    # rules: one is met, two are not, and one cannot be answered
    am.create_rule("REGEL-01", "Høje sårbarheder rettes hurtigt", "FINDINGS_OPEN", "Driftsansvarlig", 14,
                   severity="HIGH", fresh_days=45, control_ids=["DRI-03"], why="Kundens krav 5.2")
    am.create_rule("REGEL-02", "Backup er dokumenteret", "PROOF_AGE", "Driftsansvarlig", 45,
                   control_ids=["DRI-01"], why="Kundens krav 5.1")
    am.create_rule("REGEL-03", "Erklæringen er ny nok", "REPORT_AGE", "Kontraktansvarlig", 365,
                   control_ids=["DRI-05", "ADG-01"], why="Driften ligger hos Fjordby Drift")
    am.create_rule("REGEL-04", "Kunden får besked til tiden", "OBJECTIVE_TARGET", "Sikkerhedsansvarlig", 180,
                   objective_id="MAAL-03", why="Kundens krav 6.1")
    # the newest scan here is too old; the next one lies in the folder, for the reader to import
    am.store_scan(read_scan.read(SCAN_HEADER + b"srv-07;20007;Self-signed certificate;Low;;" +
                                 str(day(-90)).encode() + b"\n", "scanning-1.csv"),
                  "Fjordby Drift, servere", day(-40), complete=True, control_ids=["DRI-03"])
    am.create_rule("REGEL-05", "Sårbarheder på serverne rettes til tiden", "VULNERABILITIES_OPEN", "Driftsansvarlig", 30,
                   severity="HIGH", fresh_days=35, control_ids=["DRI-03"], why="Kundens krav 5.2")
    return {"objectives": objectives, "controls": controls, "places": places, "last": last, "tested": tested, "works": works, "proof": proof,
            "certificate": certificate, "report": report}


def conclude(cm: Any, am: Any, c: Dict[str, Any], a: Dict[str, Any], assurance: Any) -> None:
    """Maps the controls, concludes on some requirements, and then lets a restore test fail."""
    reqs, controls = c["requirements"], a["controls"]
    works, tested = a["works"], a["tested"]
    works("DRI-02", [tested("DRI-02", 4, sample=1, text="Gendannet på 2 timer")])
    for key, title, *_, wanted, _ in CONTROLS:
        for number in wanted:
            cm.map_control(reqs[number].id, _app_ref("assurancemesh", "control", controls[key], f"{key} {title}"),
                           coverage="PARTIAL" if number in ("4.1", "4.2", "7.1") else "FULL",
                           rationale="Kontrollen gør det, kravet beder om", review="REVIEWED", reviewed_by=ME)
    fast = am.record_measurement("MAAL-01", 2, ME, period_start=month(4)[0], period_end=month(4)[1],
                                 measured_on=a["last"]["DRI-02"].performed_on, note="Ét system")
    am.assess_objective("MAAL-01", "MET", "Gendannet på 2 timer", ME, measurement_ids=[fast.id],
                        assessed_on=fast.measured_on, review_by=day(150))
    for key, title, *_, number in OBJECTIVES:
        cm.map_control(reqs[number].id, _app_ref("assurancemesh", "control_objective", a["objectives"][key],
                                                 f"{key} {title}"),
                       coverage="PARTIAL", rationale="Målet er det, kravet kan måles på", review="REVIEWED",
                       reviewed_by=ME)
    for r in c["subs"].values():         # what the subcontractor owes us is followed up, not done, by us
        cm.map_control(r.id, _app_ref("assurancemesh", "control", controls["LEV-01"], "LEV-01 Opfølgning"),
                       kind="MONITORS", coverage="PARTIAL", rationale="Følges op på kvartalsmødet", review="REVIEWED",
                       reviewed_by=ME)
    cm.sync_controls(assurance)

    def rests_on(*keys: str) -> List[Dict[str, Any]]:
        out = []
        for k in keys:
            d = am.status(controls[k].id)["dimensions"]["OPERATING_EFFECTIVENESS"]
            out.append({"app": "assurancemesh", "type": "control_assessment", "id": d["assessment_id"],
                        "label": f"{k}: virker over tid", "status": d["conclusion"]})
        return out
    for number, conclusion, keys, why in (
            ("5.1", "COMPLIANT", ("DRI-01", "DRI-02"), "Backup kører, og gendannelse er testet"),
            ("5.2", "PARTIALLY_COMPLIANT", ("DRI-03",), "Høje sårbarheder rettes ikke altid til tiden"),
            ("5.6", "COMPLIANT", ("DRI-05",), "Tre måneders ændringer er gennemgået"),
            ("6.2", "COMPLIANT", ("BER-01",), "Fælles test er gennemført"),
            ("4.2", "PARTIALLY_COMPLIANT", ("LEV-01",), "Der følges op, men ikke på alle krav")):
        cm.assess_compliance(reqs[number].id, conclusion, why, ME, control_assessments=rests_on(*keys),
                             review_by=day(150))
    # after the conclusion: this quarter's restore test fails, and nobody has looked at requirement 5.1 again
    failed = tested("DRI-02", 1, "FAILED", 1, 1, "Gendannelsen tog 11 timer. Kravet er 4 timer for Pensionsudbetaling")
    am.record_measurement("MAAL-01", 11, ME, period_start=failed.period_start, period_end=failed.period_end,
                          measured_on=failed.performed_on, note="Kravet er 4 timer")
    am.create_finding("F-03", "Gendannelse tager for lang tid", control_id=controls["DRI-02"].id, test_id=failed.id,
                      source="CONTROL_TEST", severity="HIGH", owner="Driftsansvarlig", found_on=failed.performed_on,
                      due=day(30), description="11 timer mod aftalt 4 timer")
    # one task is said to be done, with nothing that shows it, and waits for someone else's approval
    f = {x.key: x.id for x in am.findings()}
    moved = am.create_task(f["F-03"], "Flyt backup af Pensionsudbetaling til hurtigere lager, så den kan gendannes på "
                           "4 timer", owner="Driftsansvarlig", due=day(5))
    am.create_task(f["F-03"], "Gentag gendannelsestesten, og mål tiden", owner="Driftsansvarlig", due=day(14))
    am.report_task(moved.id, "Driftsansvarlig", "Fjordby Drift oplyser, at backuppen er flyttet")
    c["gap"] = cm.create_gap(
        "OEV", "GAP-01", "Høje sårbarheder rettes ikke inden 30 dage", "OPERATING_EFFECTIVENESS",
        requirement_id=reqs["5.2"].id, severity="HIGH", owner="Driftsansvarlig", target_date=day(25),
        control=_app_ref("assurancemesh", "control", controls["DRI-03"], "DRI-03 Rettelse af sårbarheder"),
        current_state="85 % rettes til tiden", expected_state="Alle rettes til tiden",
        remediation="Ugentlig opfølgning med Fjordby Drift", closure_criteria="To måneder i træk uden overskridelser")
    m = cm.create_milestone("OEV", "M-1", "Kvartalsmøde med kunden", date=day(35))
    cm.create_activity("OEV", "A-1", "Aftal ugentlig sårbarhedsstatus med Fjordby Drift", gap_ids=[c["gap"].id],
                       milestone_id=m.id, priority="HIGH", owner="Driftsansvarlig", target_date=day(20))
    cm.sync_controls(assurance)


def fill_risks(rm: Any, unit: Any, a: Dict[str, Any]) -> Dict[str, Any]:
    """Three risks after the sync, tied to the services and controls that came with it."""
    from riskmesh.domain.models import Service, Supplier
    ops = [x.id for x in rm.repo.list(Supplier) if x.name.startswith("Fjordby")]
    services = {s.name: s.id for s in rm.repo.list(Service)}
    both = list(services.values())

    def pert(low: float, mode: float, high: float) -> Dict[str, Any]:
        return {"dist": "pert", "min": low, "mode": mode, "max": high}

    def often(low: float, mode: float, high: float) -> Dict[str, Any]:
        return {"type": "poisson", "rate": round((low + 4 * mode + high) / 6, 4)}
    risks = {
        "ransomware": rm.create_risk(
            unit.id, "Ransomware i driftsmiljøet", description="Angreb hos Fjordby Drift rammer begge services",
            frequency=often(0.02, 0.05, 0.15), impact=pert(500_000, 2_000_000, 9_000_000), service_ids=both,
            supplier_ids=ops, outage_hours=pert(8, 36, 160)),
        "nedbrud": rm.create_risk(
            unit.id, "Langt nedbrud hos underleverandør", description="Driftsfejl, hvor gendannelse tager for lang tid",
            frequency=often(0.2, 0.5, 1.2), impact=pert(50_000, 150_000, 800_000),
            service_ids=[services["Pensionsudbetaling"]], supplier_ids=ops, outage_hours=pert(1, 5, 24)),
        "underretning": rm.create_risk(
            unit.id, "For sen underretning af kunden", description="Kunden får besked senere end aftalt",
            frequency=often(0.1, 0.3, 0.8), impact=pert(50_000, 200_000, 1_000_000)),
    }
    for key, risk, effect in (("DRI-02", "nedbrud", {"impact_reduction": 0.4}),
                              ("DRI-03", "ransomware", {"frequency_reduction": 0.3}),
                              ("ADG-01", "ransomware", {"frequency_reduction": 0.3}),
                              ("HAE-01", "underretning", {"frequency_reduction": 0.5})):
        rm.update_control(a["controls"][key].id, risk_ids=[risks[risk].id], **effect)
    return risks


def make(folder: Path) -> Dict[str, Any]:
    """Makes the three databases and RiskMesh's configuration in `folder`, and returns what was made."""
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit(f"{folder} is not empty. Give a new folder: nothing is overwritten.")
    try:
        import assurancemesh.api
        import assurancemesh.db
        import contractmesh.adapters
        import contractmesh.api
        import contractmesh.db
        import riskmesh.services.integration as integration
        from assurancemesh.service import AssuranceMesh
        from contractmesh.service import ContractMesh
        from riskmesh.services import RiskService
        from riskmesh.storage import JsonRepository
        from starlette.testclient import TestClient
    except ImportError as e:
        raise SystemExit(f"Install the three programs in this Python first ({e}).") from None
    cm = ContractMesh(contractmesh.db.open_database(f"sqlite:///{folder / 'contractmesh.db'}"), actor=ME)
    am = AssuranceMesh(assurancemesh.db.open_database(f"sqlite:///{folder / 'assurancemesh.db'}"), actor=ME)
    # the programs' own APIs, called inside this process: nothing listens on the network
    clients = {"ContractMesh": TestClient(contractmesh.api.create_app(cm, open_without_token=True), "http://localhost"),
               "AssuranceMesh": TestClient(assurancemesh.api.create_app(am, open_without_token=True),
                                           "http://localhost")}
    assurance = contractmesh.adapters.AssuranceMeshHttp("http://localhost", None, client=clients["AssuranceMesh"])
    c = fill_contracts(cm)
    a = fill_controls(am, c)
    conclude(cm, am, c, a, assurance)

    rm = RiskService(JsonRepository(str(folder / "riskmesh.json")))
    rm.actor = ME
    unit = rm.create_business_unit("Kundedrift", description="Øvelse")
    report = integration.sync(rm, "http://localhost", "http://localhost", clients=clients, unit_id=unit.id)
    risks = fill_risks(rm, unit, a)
    cm.link_risk(_app_ref("riskmesh", "risk", risks["ransomware"], risks["ransomware"].name), gap_id=c["gap"].id,
                 rationale="Åbne sårbarheder gør et angreb lettere")
    (folder / "scanning-2.csv").write_bytes(next_scan())
    (folder / "riskmesh.toml").write_text(
        '[storage]\nbackend = "json"\njson_path = "riskmesh.json"\n\n[scoring]\ncurrency = "DKK"\n\n'
        '[ui]\nlanguage = "da"\n\n[integration]\ncontractmesh_url = "http://127.0.0.1:8100"\n'
        'assurancemesh_url = "http://127.0.0.1:8200"\n', encoding="utf-8")
    return {"cm": cm, "am": am, "rm": rm, "contracts": c, "assurance": a, "risks": risks, "sync": report}


def main(argv: Optional[List[str]] = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or args[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    folder = Path(args[0]).resolve()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")      # from the test client, for those who develop
        make(folder)
    print(f"Made in {folder}: contractmesh.db, assurancemesh.db, riskmesh.json, riskmesh.toml and"
          " scanning-2.csv, which the exercise imports.")
    start = Path(__file__).resolve().parents[2] / "tools" / "start_mesh.py"
    print("Open all three (PowerShell):")
    print(f"  & '{sys.executable}' '{start}' '{folder}' --cmd")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONUTF8", "1")
    raise SystemExit(main())
