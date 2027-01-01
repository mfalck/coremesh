# Changelog

## Unreleased

## 0.2.3 - 2027-01-01

### Added

- `tools/mesh_dashboard.py`: one dashboard across the three programs, in the browser on one's own computer. It has six views:
  overview, requirements, controls and proof, subcontractors, findings and deadlines, and risks and the organisation. The
  contract and the period are chosen in one place. It only reads, has no database, and gives no score. See
  [docs/dashboard.md](docs/dashboard.md).
- `coremesh.export.csv_text(..., danish_excel=True)`: CSV that opens in columns in a Danish Excel, separated with `;` and
  with `1234,5`. Without it the text is as before.

### Corrected

- The practice case and the Danish guide follow RiskMesh's rule that a control counts only while it is concluded to work, on
  recent proof. In the practice case none of the four controls tied to a risk does, so its answers have other amounts, and
  a new task makes one of them count. **Make the practice case again in a new folder.**

## 0.2.2 - 2026-12-30

### Security

- `coremesh.urls.without_password` also hides a password with characters that should have been escaped, and one given as a
  setting (`?password=...`, `password=...`).
- `start_mesh.py` asks the programs on this computer directly, also where a proxy is set for the network. It could not start
  there before.
- `mesh_report.py --contract` leaves out proof that belongs to other contracts, and counts open findings on other controls on
  the screen instead of listing them: both can be about another customer. It says when the report has risks and amounts.

### Corrected

- The guide in Danish and the practice case were followed from an empty folder with the newest versions. They say that
  *Analyse* and *Beslutninger* in RiskMesh are behind *Vis alle sider*, and `make_practice.py` ends with the one command
  that opens all three programs.

## 0.2.1 - 2026-12-29

### Corrected

- `coremesh.export.cell` also puts a `'` before what would become a formula inside a text. A spreadsheet that separates with
  `;`, as Danish Excel does, splits a comma-separated file at every `;` and line break, also inside quotes, so
  `a;=1+1;b` became one. Tried in Excel with Danish settings.
- The practice case: the recovery point is 24 hours, which its daily backup can keep, and references to DORA are written one
  way and name the letter, e.g. `Art. 30(2)(b)`.

### Added

- `tools/mesh_report.py`: one report across the three programs, as Word or Excel, in English or Danish. For each requirement
  the controls, the proof for a period, the open findings and the risks, and what is missing or not known. It only reads
  (`docs/report.md`).
- The report gathers each subcontractor from the three programs: what is passed on to it and whether its limits are enough,
  the controls it runs, its assurance reports, its own subcontractors, and the services, customers and risks that rest on it.
- The practice case has its limits as figures, so that ContractMesh finds that the subcontractor has 24 hours where the
  customer has 4. It needs a ContractMesh that compares limits.
- The practice case says why two approvals of policies are recorded long after they were given. AssuranceMesh now asks for
  it.
- The practice case asks whether its three estimates are from before or after the controls, and the guide explains it. It
  needs a RiskMesh that asks.
- The practice case has a vulnerability scan that is too old, a file with the next one to import, and a fifth rule that it
  answers. It needs an AssuranceMesh that has vulnerability scans.
- The practice case has four rules that AssuranceMesh checks: one is met, two are not, and one cannot be answered. It needs
  an AssuranceMesh that has rules.
- The practice case has two policies, one with a new version that nobody has approved, and an exception that has lapsed. It
  needs an AssuranceMesh that has policies.
- The practice case has tasks for two of its findings: one is late, and one is said to be done with nothing that shows it.
  It needs an AssuranceMesh that has tasks.
- The practice case has three control objectives, one of them measured off its target after it was concluded to be met,
  and one never measured. It needs an AssuranceMesh and a ContractMesh that have control objectives.

### Documentation

- `docs/getting-started.da.md`: installing the four programs on a Windows computer and using them for a first week, in
  Danish.
- `ROADMAP.md`: one roadmap for the four programs. `docs/architecture.md` is brought up to date with CoreMesh 0.2 and the
  desktop programs.

## 0.2.0 - 2026-12-25

### Added

- `coremesh.sso` (`coremesh[sso]`), taken from ContractMesh and AssuranceMesh, where it was the same code in
  both: the settings and the map from claims to roles, session tokens in a table the application supplies
  (`SessionColumns`, `SessionStore`), and the login and callback routes (`router`). What differs is named in
  `Naming`: the prefix of the settings and of the session tokens, the cookie and the application's name.
- Sign-ins are written to the application's audit log as `SIGN_IN`, with the caller's address: every sign-in
  with the identity provider, and the first use of a bearer token from an address in a day (`record_sign_in`,
  `SignIns`).
- `tools/start_mesh.py`: one command that starts ContractMesh, AssuranceMesh and RiskMesh on the data in a folder,
  syncs them and opens their desktop programs. Its tokens last for the run and are never written down.

### Documentation

- `examples/practice`: one invented case in all three programs (a customer under DORA, operation with subcontractors),
  with an exercise and answers in Danish.
- `docs/running-together.md`: how to set up RiskMesh, ContractMesh and AssuranceMesh together.
- `docs/architecture.md` describes what is built, and lists what is not. Single sign-on in ContractMesh and
  AssuranceMesh, the correlation id and `X-On-Behalf-Of` in RiskMesh, when RiskMesh last synced, and the
  control status with an analysis request are now built.

## 0.1.0 - 2026-12-22

### Added

- The first version, taken from RiskMesh 1.1, where every part has been in use: errors, private files,
  strict JSON, address checks, the audit chain and its anchoring, HTTP hardening and the OpenID Connect
  client. What changed on the way:
  - The OpenID Connect client takes an `OidcConfig` instead of RiskMesh's settings, and returns an
    `Identity` without a role. Roles are the application's.
  - The host check, the guess limiter and the anchoring take the application's own texts and name
    (`wrong_host`, `scope`, `app`) instead of RiskMesh's.
  - `verify_chain` checks a chain of any application's entries.
- Written for ContractMesh and AssuranceMesh, used by both:
  - `coremesh.sql`: the audit chain as a SQL table, written in the same flush as the change, with
    `DefaultsFirst`, `keep_history` (records that are never changed or deleted) and `open_database`.
  - `coremesh.authorization`: ordered roles, `Roles.needs` to mark each route, deny by default, API tokens.
  - `coremesh.caller`: who makes a request, for whom and why, per request.
  - `coremesh.values`, `coremesh.export` (CSV safe from formulas), `coremesh.urls.without_password`.
  - `coremesh.http.correlation`: a correlation id on every request, or the trace id of a `traceparent`.
