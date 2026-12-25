# Roadmap for the four Mesh programs

As of 25 December 2026. One list for RiskMesh, ContractMesh, AssuranceMesh and CoreMesh, so that something is planned
in one place and built in the program that owns it ([who owns what](docs/architecture.md#2-who-owns-what)). How the
risk calculation goes on is in [RiskMesh's own roadmap](https://github.com/mfalck/riskmesh/blob/main/ROADMAP.md).

The order is by what helps most in following up one outsourcing contract, where the customer is under DORA, the controls
follow ISO 27001, and subcontractors run the operation. It can change, and nothing here is promised to a date.

## What there is

| Program | Built |
|---|---|
| ContractMesh | Contracts and their documents, requirements with versions, interpretation and applicability, mappings to controls, compliance conclusions on evidence, evidence with its reviews and corrections, gaps, activities and milestones, analysis requests to RiskMesh, suppliers, services and customers. Each point: [status](https://github.com/mfalck/contractmesh/blob/main/docs/status.md) |
| AssuranceMesh | Controls with versions, where they are in place, tests, conclusions on design, implementation and operation, periods without proof, findings, assurance reports, evidence with its history. Each point: [status](https://github.com/mfalck/assurancemesh/blob/main/docs/status.md) |
| RiskMesh | The risk register, the calculation, appetite, decisions, insurance, KRIs, incidents, reports, and a synced copy of what the other two own |
| CoreMesh | The audit chain, sign-in, roles and tokens, HTTP protection, and one command that starts the three on one computer |

## Next, in order

| # | What | Where |
|---|---|---|
| 1 | **Control objectives.** From a provision (a contract's requirement, DORA, NIS2, ISO 27001) to a target that can be measured, the evidence that shows it, and who is responsible. Several controls can serve one objective, and one control several | ContractMesh has the requirement, AssuranceMesh the objective and its evidence |
| 2 | **Tasks with approval.** Steps, deadlines and reminders for findings and gaps. Nobody approves their own work, each approval names the version approved, and a change afterwards needs a new one. A closed task changes no conclusion and no risk by itself | AssuranceMesh for findings, ContractMesh for gaps |
| 3 | **Reports to read.** A risk register in Excel with the figures, and the customer report in Word | RiskMesh |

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

- **Policies** with versions, owners, approval and review dates, linked to control objectives, and exceptions that are
  approved and limited in time.
- **Rules checked automatically**, such as "no critical vulnerability open for more than 14 days". A source that is
  missing or old shows as unknown, never as met.
- **Links to task systems** (OpenProject, Jira, ServiceNow) for those who already have one.
- **Documents imported into requirements** from Word or PDF. Today it is Excel.
- **CoreMesh on PyPI.**

## Not planned

- **One score for compliance or risk.** What is met, not met, unknown or exempted is shown, with the evidence.
- **Conclusions made automatically.** A test, a report or a sync can flag a conclusion; a person makes it.
- **A shared database or a server that all the programs need.** Each works alone.
- **Documents kept in the programs.** Evidence is a reference to where the approved copy is.
