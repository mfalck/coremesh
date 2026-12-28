# Roadmap for the four Mesh programs

As of 28 December 2026. One list for RiskMesh, ContractMesh, AssuranceMesh and CoreMesh, so that something is planned
in one place and built in the program that owns it ([who owns what](docs/architecture.md#2-who-owns-what)). How the
risk calculation goes on is in [RiskMesh's own roadmap](https://github.com/mfalck/riskmesh/blob/main/ROADMAP.md).

The order is by what helps most in following up one outsourcing contract, where the customer is under DORA, the controls
follow ISO 27001, and subcontractors run the operation. It can change, and nothing here is promised to a date.

## What there is

| Program | Built |
|---|---|
| ContractMesh | Contracts and their documents, requirements with versions, interpretation and applicability, mappings to controls and control objectives, compliance conclusions on evidence, evidence with its reviews and corrections, gaps, activities that someone else verifies, milestones, analysis requests to RiskMesh, suppliers, services and customers. Each point: [status](https://github.com/mfalck/contractmesh/blob/main/docs/status.md) |
| AssuranceMesh | Policies with versions, approval and review dates, and exceptions that end; control objectives from a provision to a measurable target, with measurements and a conclusion; rules that are checked automatically, where missing or old data shows as unknown; vulnerability scans followed from one to the next; controls with versions, where they are in place, tests, conclusions on design, implementation and operation, periods without proof, findings, their tasks with approval, assurance reports, evidence with its history. Each point: [status](https://github.com/mfalck/assurancemesh/blob/main/docs/status.md) |
| RiskMesh | The risk register, the calculation, appetite, decisions, insurance, KRIs, incidents, the reports for management (Word, PowerPoint) and for a customer (Word), which the customer can fetch itself once it is released, a risk register to read in Excel, and a synced copy of what the other two own |
| CoreMesh | The audit chain, sign-in, roles and tokens, HTTP protection, and one command that starts the three on one computer |

## Next

From a review of the four programs in December 2026. What gave a wrong figure or conclusion is corrected. This is what is
left between and in ContractMesh, AssuranceMesh and CoreMesh; for RiskMesh it is in its own roadmap. First what a customer
or an auditor will ask about:

1. **What a requirement rests on, followed further** (ContractMesh)
   - A requirement is flagged when the evidence behind a control's conclusion is weak or has lapsed. AssuranceMesh shows it;
     ContractMesh does not read it yet.
   - A requirement is flagged when the subcontractor's requirement or the contract document it depends on changes.
   - One end date for a contract and its supplier, instead of two that can differ.
2. **Exports that stand alone** (all three): the date, period, place, missing periods and reservations beside each
   conclusion, and missing periods passed on to the other two programs.
3. **How a sample was chosen** (AssuranceMesh): the method, tolerable share, confidence and source of the population kept with
   the test, and a passed test needs at least one item.
4. **Assurance reports** (AssuranceMesh)
   - Reservations, exceptions, carve-outs and type 1 reports are named in the answer of a rule about reports.
   - Bridge letters and the controls the report expects of us (CUEC), with a link that survives a change of the wording.
   - Every review of a report is kept, as for evidence.
5. **What needs attention as the first page** in all three, with the same word for the same thing in each.

Smaller:

- AssuranceMesh shows when the same login recorded both sides of an approval.
- Large scans are imported without holding up others who write.
- CSV exports are checked in Excel with Danish settings.
- The practice case: one way to write a reference to DORA, and a recovery point that its backups can keep.

## Security

| What | State |
|---|---|
| Users with a password where there is no identity provider | RiskMesh has them. ContractMesh and AssuranceMesh have API tokens and single sign-on only |
| Single sign-on against a real identity provider | Tested against a simulated one |
| TLS with a real certificate | Described, with a proxy in front; not tried |
| An independent penetration test | Not made. Needed before real customer data is kept on a shared server |
| Encryption of the database and backups | Not built: use disk encryption. A design for RiskMesh is in its `docs/ENCRYPTION.md` |
| Locked packages with checksums, and provenance of releases | RiskMesh locks all its packages. The other two pin CoreMesh only. No release has provenance |
| AssuranceMesh tested on PostgreSQL | Not done: its tests run on SQLite. The other two are tested on both |
| How long the audit log is kept | Not decided: removing entries breaks the chain, so it needs signed segments |

## Later, not decided

- **Fetching from other systems**, such as a vulnerability scanner's own API. Today its export is imported as a file, or a
  script sends it over the API.
- **One import of a scan for both programs**, with one way to read its dates. RiskMesh reads scans for its
  KRIs, and AssuranceMesh for its rules, each from the file.
- **Links to task systems** (OpenProject, Jira, ServiceNow) for those who already have one.
- **Documents imported into requirements** from Word or PDF. Today it is Excel.
- **CoreMesh on PyPI.**

## Not planned

- **One score for compliance or risk.** What is met, not met, unknown or exempted is shown, with the evidence.
- **Conclusions made automatically.** A test, a report or a sync can flag a conclusion; a person makes it.
- **A shared database or a server that all the programs need.** Each works alone.
- **Documents kept in the programs.** Evidence is a reference to where the approved copy is.
