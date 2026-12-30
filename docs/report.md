# One report across the three programs

For each requirement in a contract: the controls that meet it, the proof for a period, the open findings and the risks.
It is what an auditor or a customer asks for, and otherwise has to be gathered from three programs.

```powershell
py tools/mesh_report.py D:\mesh-data --project P1 --period 2026-Q4 --out report.docx report.xlsx
```

- `--period`: `2026`, `2026-H2`, `2026-Q4`, `2026-10` or `2026-10-01..2026-12-15`.
- `--contract K-1`: only that contract's requirements. Without it, also those of the contracts with subcontractors.
- `--language da`: in Danish.
- `--without-risks`: leaves RiskMesh and its figures out.

It ends with **each subcontractor**, gathered from the three programs: what the customers require against what it has
promised, the controls it runs with their proof and findings, its assurance reports and what they leave out, its own
subcontractors, the exit plan, the services and customers that rest on it, and the risks. It is not in a report on one
contract (`--contract`), which may go to a customer. It needs a ContractMesh that compares limits; with an earlier one the
report says that it is not known.

**It only reads.** It has no database and no figures of its own. It starts the programs' servers on the data in the folder
for as long as it reads, with tokens that can only read and are revoked at the end. That tokens were made and revoked is
written in the audit logs of ContractMesh and AssuranceMesh, and is all that is written there. ContractMesh and
AssuranceMesh may be open meanwhile. **RiskMesh must be closed**, since its data file lets in one program at a time.

Programs that run on servers are read there, with a token (role viewer) for each:

```powershell
$env:MESH_REPORT_CONTRACTMESH_TOKEN = "..."; $env:MESH_REPORT_ASSURANCEMESH_TOKEN = "..."; $env:MESH_REPORT_RISKMESH_TOKEN = "..."
py tools/mesh_report.py --contractmesh https://... --assurancemesh https://... --riskmesh https://... --project P1 --period 2026-Q4 --out report.docx
```

## What it says, and what it does not

- **It concludes nothing.** Conclusions are those people have written. There is no score.
- **Proof is for the period; the rest is from the day the report is made.** Conclusions, findings and risks may have been
  different at the end of the period.
- **Proof** is evidence whose own period is in the period, tests of whether the control works over time, assurance reports
  of type 2 that name the control, and measurements of an objective. A failed test, evidence found not to be enough or
  expired, evidence without dates, and a type 1 report are shown and do not count.
- **That proof was found does not say that it is enough.** One month's report counts as proof in a quarter. What
  AssuranceMesh knows was not carried out is named, for periods that are over.
- A yearly control is not said to lack proof in a quarter if it has some from the year before it; the date of the latest is
  given. The same goes for other controls that run less often than the period is long.
- **That a subcontractor's limit is loose is only said when both are written as figures** in ContractMesh. Requirements that
  are passed on without figures are listed, so that someone reads both.
- **What is missing or not known is said**, on the requirement and in one list. Open findings on controls that are not in the
  report are listed at the end, so that none is lost. In a report on one contract they are only counted, on the screen, and
  proof that belongs to another contract is left out: both can be about another customer.
- Each program's audit log is read before and after. If something was changed meanwhile, everything is read again. The
  report names the entry each log was at, so that it can be shown later what it was made from.
- A risk is found through its control, or its link to the requirement. One that is only linked to a gap is not found:
  ContractMesh does not give that link to others.

**Read it before it is sent.** It has the findings' own words and the names of those who concluded. For a customer, use
`--contract` and `--without-risks`. A control that several customers rest on has one list of findings and proof in
AssuranceMesh, and their wording can name another customer.
