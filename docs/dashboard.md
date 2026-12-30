# One dashboard across the three programs

The status in the browser, on your own computer:

```powershell
py tools/mesh_dashboard.py D:\mesh-data
```

- `--language da`: in Danish.
- `--project P1`: needed when ContractMesh has more than one project.
- `--contract K-1` and `--period 2026-Q4`: what to show first. Both can be changed on the page.
- `--without-risks`: leaves RiskMesh out. It may then be open.

It opens in the browser. If you close the page, press Enter in the window you started it from to open it again.

It is one dashboard with six views, so that the contract and the period are chosen in one place and the figures fit together:

| View | Shows |
|---|---|
| Overview | How many requirements are met, not met and not known, what else is open, and what is most urgent |
| Requirements | The conclusion on each, and what there is to look at |
| Controls and proof | What is concluded on each control, and the proof in the period |
| Subcontractors | What the customers require against what they have promised, their reports and contracts |
| Findings and deadlines | Open findings and gaps, those past their deadline first |
| Risks and organisation | Risks per unit, with the units below it, their owners, levels, expected loss and risk appetite |

Choose a unit to see its risks. The search is in all tables of the view.

## What it says, and what it does not

- **It only reads, and has no database.** Requirements, controls and subcontractors are gathered as in
  [the report](report.md), by the same code, and its rules for proof apply. Risk levels, losses and appetite are RiskMesh's.
- **There is no score.** Things are counted. What is missing or not concluded is *not known*, never in order.
- **The figures are from the time at the top.** *Read again* fetches new ones; that takes some seconds. If it cannot read,
  it says so and keeps the old figures.
- **The contract does not limit everything.** Subcontractors and risks are always across all contracts, and say so.
- **The period is for the proof.** Conclusions, findings and risks are as they are now.
- **A unit's expected loss is the sum of its risks'.** A bad year cannot be added up that way, so it is only shown for the
  whole organisation, as RiskMesh calculates it.
- A risk whose unit is closed is listed under *Closed unit*.
- It has no links to the records: the desktop programs have no addresses.

## Who can see it

The page is served on this computer only, at an address with a secret made for each run. The
address is not written in the window. It ends with Ctrl+C. It shows
everything, also amounts and names, so it is for your own use. For a customer, make [a report](report.md) with `--contract`
and `--without-risks`.

With a folder, the programs' servers run only while it reads, with tokens that can only read and are revoked again; that is
written in the audit logs of ContractMesh and AssuranceMesh at each reading. **RiskMesh must be closed while it reads**, not
while you look. Programs on servers are read at their addresses, with the tokens [the report](report.md) uses:

```powershell
py tools/mesh_dashboard.py --contractmesh https://... --assurancemesh https://... --riskmesh https://... --project P1
```
