# The Mesh applications: architecture

Status: built, as of 25 December 2026, with CoreMesh 0.2 in all three programs. What is not decided is in
section 8, and what comes next in the [roadmap](../ROADMAP.md). How to set the programs up is in [running-together.md](running-together.md).

Three applications and one shared library:

| Part | Kind | Owns |
|---|---|---|
| **RiskMesh** | application | risks, scenarios, threats, drivers, correlations, the risk calculation, appetite, closed periods, decision support, insurance, KRIs, incidents and losses |
| **ContractMesh** | application | projects, contracts and their documents, requirements and their versions, interpretations and applicability, requirement-to-control mappings, compliance assessments, gaps, remediation activities and milestones; the parties: suppliers, customers, the services delivered and the agreements between them |
| **AssuranceMesh** | application | control definitions and their versions, control implementations, control assessments (design, implementation, operating effectiveness), control tests, findings, assurance reports (ISAE 3402/3000, SOC) and evidence references with their reviews |
| **CoreMesh** | library | technical building blocks without domain logic: HTTP hardening, OpenID Connect sign-in, the hash-chained audit log and its anchoring, private files, shared error types |

Each application has its own repository, database, users, configuration and release. They call each
other's REST APIs. None of them needs another to be running: an application that is down only means
that the others work with the last data they fetched from it.

## 1. Principles

1. **One owner per fact.** Every piece of information has exactly one authoritative application. Others
   keep a *copy* with the time they fetched it, and never change it.
2. **Each application decides in its own domain.** AssuranceMesh says whether a control works; only
   RiskMesh says what that means for a risk. ContractMesh says whether a requirement is met; it never
   assigns a risk reduction. A changed control assessment can *flag* a compliance assessment for review,
   never change it. RiskMesh has one rule of its own that works by itself: a control's effect, which is set
   in RiskMesh, counts only while AssuranceMesh concludes that the control works, and 0% otherwise. The
   figures move when a person syncs, each risk's change is shown and recorded, and an exception needs a
   reason, a name and a last day.
3. **No running shared service.** CoreMesh is an ordinary Python package each application installs. There
   is no central database, broker or identity store of our own.
4. **Works alone.** Every application can be installed and used without the others. Integration is
   switched on by configuration.
5. **Small and boring.** Python, FastAPI, SQLAlchemy, SQLite or PostgreSQL, the same tooling as RiskMesh.
   No message queues, no microservices inside an application.

## 2. Who owns what

### 2.1 What moves out of RiskMesh

| Today in RiskMesh | Moves to | What RiskMesh keeps |
|---|---|---|
| `Control` (definition, status, cost, type) | AssuranceMesh: definition, implementation, status | The control's **effect** on each risk (frequency and impact reduction, driver reduction), its cost and lifetime for decisions, keyed by the AssuranceMesh control id |
| `ControlEvent` (test results, failures) | AssuranceMesh: control tests | The failure rate it calculates from the fetched test results |
| `Finding` | AssuranceMesh | A copy, brought up to date by `riskmesh sync` |
| `AssuranceReport`, deviations, CUECs | AssuranceMesh | A copy of what AssuranceMesh records; what RiskMesh adds for its own analysis (SOC 2 criteria, the subservice suppliers it knows, the bridge letter, the tested controls read from the PDF) |
| Vulnerability scans | *Not moved.* AssuranceMesh reads scans too, and answers whether vulnerabilities are fixed in time | Its own import, for KRIs and drivers |
| `ApplicabilityDecision`, framework catalogue, SoA | *Not moved.* | All of it. AssuranceMesh keeps each control's framework references, and ContractMesh the applicability of contractual requirements |
| `Supplier` (tier, contract dates, LEI, company number, exit plan, data locations, subcontractors) | ContractMesh | The supplier's **modelling** parameters, keyed by the ContractMesh supplier id |
| `Customer` (sector, regulations, penalties, caps, DORA role) | ContractMesh | The customer's own loss per outage hour, an estimate |
| `Service` (who delivers it, criticality, suppliers, RTO and RPO, data locations, ICT service type) | ContractMesh | The service's modelling parameters: redundancy groups, failover time and failure chance, outage cost per hour, impact tolerance, keyed by the ContractMesh service id |

The rule behind the split: **facts agreed with someone else** (a contract, a penalty, a supplier's
certificate, an exit plan) belong to ContractMesh; **facts about whether a control works** belong to
AssuranceMesh; **estimates and parameters of the risk model** stay in RiskMesh.

Nothing moves by itself. Without `[integration]` in its configuration RiskMesh owns all of it, as before. The
move is one import per application, run on a copy first (section 6).

How RiskMesh holds what it no longer owns: it keeps a **copy**, with the same ids, which `riskmesh sync` brings
up to date. Its models, reports and desktop work on that copy as before, so RiskMesh keeps working when the
others are down, with figures as of the last sync. What the other application owns can then only be changed by
the sync: an edit, a new record or a deletion of it in RiskMesh is refused with where to make it. What RiskMesh
models stays its own and is edited as before. A restore or an import of a RiskMesh export brings back the copy
as it was; a sandbox may try changes to anything, and is never synced.

### 2.2 Who depends on whom

```text
        ContractMesh ─────────────► AssuranceMesh
          │   ▲                         ▲
 analysis │   │ parties, services       │ control status, tests, findings
 requests ▼   │                         │
          RiskMesh ─────────────────────┘
```

- **AssuranceMesh depends on nobody.** It can be used without contracts or risks. A finding or report
  may name a supplier or a service as an *external reference* (application + id + display name), which it
  stores without checking.
- **ContractMesh** reads controls and their latest assessments from AssuranceMesh for its mappings and
  compliance assessments, and asks RiskMesh for risk analyses.
- **RiskMesh** reads parties and services from ContractMesh and control status from AssuranceMesh, and
  answers ContractMesh's analysis requests.

The arrow from ContractMesh to RiskMesh and back is not a cycle in code: each application only knows the
other's published API, through an adapter.

## 3. The integration contract

### 3.1 Identifiers

- Every entity that another application may refer to has a **stable id**: a UUID string, never reused,
  never a database row number. RiskMesh already uses UUIDs for its entities.
- A reference across applications is an object, not a bare id:

  ```json
  {"app": "assurancemesh", "type": "control", "id": "4f9c…", "label": "Multi-factor authentication"}
  ```

  `label` is the display name when the reference was made, so a list can be read when the other
  application is down. It is never used to look anything up.
- An application may also give an entity a human **key** (e.g. `CTL-017`, `REQ-4.2.1`). Keys can be
  changed; ids cannot.

### 3.2 Versioned, read-mostly APIs

- New applications serve `/api/v1/...`. Breaking changes get `/api/v2/...`; the old version is kept for
  at least one minor release.
- RiskMesh keeps `/api/...`. ContractMesh uses three of its existing routes (section 3.3).
- Integration is **pull**: the consumer fetches when it is told to (`riskmesh sync`, `contractmesh sync`). No
  application has a schedule of its own: use the operating system's. There are no callbacks in 0.1.
- The parties in ContractMesh and the control status in AssuranceMesh support `?changed_since=<timestamp>`. The
  applications themselves read everything each time, so that nothing is missed.
- Records carry `updated_at`.

### 3.3 The calls

| Consumer | Call | Owner | Purpose |
|---|---|---|---|
| RiskMesh | `GET /api/v1/suppliers`, `/services`, `/customers`, `/agreements` | ContractMesh | the parties and services the risk model uses |
| RiskMesh | `GET /api/v1/controls`, `/controls/{id}` | AssuranceMesh | controls with their versions, implementations and tests, from which RiskMesh calculates a failure rate itself |
| RiskMesh | `GET /api/v1/controls/status` | AssuranceMesh | the latest conclusion per dimension and whether it still holds: whether a control's effect counts in the risk figures |
| RiskMesh | `GET /api/v1/findings`, `/reports` | AssuranceMesh | findings, and assurance reports on suppliers |
| ContractMesh | `GET /api/v1/controls/{id}/status`, `/controls/status?changed_since=` | AssuranceMesh | the latest conclusion per dimension, failed tests since, open findings |
| ContractMesh | `POST /api/simulations` | RiskMesh | an analysis of named risks, with the request it answers and the control status it was based on (recorded with the run); the answer names the run, the engine, the version and when it was calculated |
| ContractMesh | `GET /api/runs/{id}`, `/api/risks/{id}` | RiskMesh | a run again, and a risk's current state, for a reference on a gap |

ContractMesh uses RiskMesh's existing API, which already gives what the specification asks for (figures with the
method, version and run). A separate `/api/integration/v1` for analysis requests listed for the analyst is left
until it is needed: ContractMesh keeps each request, prepared or sent, with its result or why it failed.

The answer to an analysis request is a normal RiskMesh run, reproducible and in its run register. RiskMesh
never changes an estimate, a control effect or a risk acceptance because of a request. ContractMesh stores the result as
a snapshot with the method, version and run id (RM-005 to RM-007), and can prepare a request without
sending it (RM-009).

### 3.4 Signing in between applications

- People sign in with the same identity provider in all three (OpenID Connect, e.g. Entra ID or Keycloak, through
  CoreMesh's client), so that a person is the same `issuer|subject` everywhere. Roles are given in each application.
  RiskMesh has users, who can also sign in with a password. ContractMesh and AssuranceMesh have no users: the role
  comes from the person's claims at each sign-in, through a map (`*_OIDC_ROLE_MAP`), and someone the map gives no
  role is refused. Their sign-in gives a session token (`cms_`, `ams_`) of 8 hours; programs use API tokens. Both use
  `coremesh.sso`, and write every sign-in to their audit log with the caller's address.
- An application calling another uses an **API token of a service user** in the called application,
  with the least role that is enough: viewer, for reading and for analysis requests alike. The token is given in an environment variable (`CONTRACTMESH_RISKMESH_TOKEN`, etc.),
  never in a configuration file or on the command line.
- The called application records the service user in its audit log. ContractMesh and AssuranceMesh also record
  the person behind the call when the caller sends `X-On-Behalf-Of`. That header is a statement, recorded as such;
  it never grants anything. RiskMesh records it too, and sends it when it syncs, naming the person who runs the sync.
- Calls between applications use https, except to the same computer.

### 3.5 Tracing a call

Each request gets a correlation id (W3C `traceparent` if the caller sends one, else a new one), which
is stored in the audit entries the request writes, and passed on to the next application. All three do this. A
RiskMesh sync has one id for all its calls and the entries it writes; RiskMesh keeps the id, and `X-On-Behalf-Of`,
under hash version 3 of its audit entries.

### 3.6 When another application is down

- The consumer keeps the last copy it fetched. ContractMesh shows when the controls were last read, and RiskMesh
  when it last synced from each (`riskmesh sync --last`, `GET /api/integration/syncs`, and in the desktop program,
  in amber after a week); its audit log has the changes a sync made. A closed period in RiskMesh freezes the copy it
  used, as it freezes everything else.
- A failed call is never treated as "no data": no supplier, no test or no finding is not concluded from
  a timeout.
- An analysis request that could not be sent is kept in ContractMesh with the reason, and can be sent again.
- No application blocks its own writes because another is down.

## 4. CoreMesh

| Module | Contents | Comes from | Needs |
|---|---|---|---|
| `coremesh.errors` | the error types every application maps to HTTP codes | `riskmesh/domain/errors.py` | standard library |
| `coremesh.files` | private files (owner-only on Linux and Windows), atomic writes, reading with a size limit | `riskmesh/private_files.py`, `domain/files.py` | standard library |
| `coremesh.jsondata` | strict JSON | `domain/jsonfile.py` | standard library |
| `coremesh.urls` | origin and URL checks | parts of `config.py` | standard library |
| `coremesh.http` | security headers, host check against DNS rebinding, body size limit, failed-attempt limiter | `riskmesh/presentation/headers.py`, `host_check.py`, `body_limit.py`, `attempts.py` | `coremesh[http]`: starlette |
| `coremesh.oidc` | the OpenID Connect client (code flow with PKCE, token validation, issuer checks), returning an `Identity` without roles | `riskmesh/presentation/oidc.py` | `coremesh[oidc]`: httpx, PyJWT |
| `coremesh.audit` | canonical JSON, the hash chain, verifying a chain | general half of `riskmesh/domain/audit.py` | standard library |
| `coremesh.anchoring` | signing the chain head (Ed25519 and ML-DSA) and RFC 3161 time stamps | `riskmesh/domain/anchoring.py` | `coremesh[anchors]`: cryptography, asn1crypto, httpx |
| `coremesh.sql` | the audit chain as a SQL table, written by the session's flush; records kept as history; opening a database | written for ContractMesh and AssuranceMesh | `coremesh[sql]`: SQLAlchemy |
| `coremesh.authorization` | named roles in order, marking each route with the role it needs (deny by default), API tokens and their hashes | written for ContractMesh and AssuranceMesh | standard library |
| `coremesh.caller` | who makes the request, for whom and why, held for the request only | same | standard library |
| `coremesh.values` | checked vocabularies, dates and references to another application's records | same | standard library |
| `coremesh.export` | CSV that a spreadsheet does not run as formulas | same | standard library |
| `coremesh.http.correlation` | a correlation id on every request and answer, taken from the caller when valid | same | `coremesh[http]` |
| `coremesh.sso` | single sign-on for an application without users: settings and the role map, session tokens in the application's own table, the login and callback routes, sign-ins written to its audit log with the caller's address | the same code in ContractMesh and AssuranceMesh 0.1 | `coremesh[sso]`: the OpenID Connect client, SQLAlchemy, FastAPI |

Not in CoreMesh:
- **Users and what each role may do**: each application owns its users and decides which role each of its
  actions needs. CoreMesh only orders the roles and refuses an action whose role was not stated.
- **Configuration**: each application has its own keys. CoreMesh reads no files and no environment
  variables; the application passes values in.
- **Storage**: each application owns its database and transactions. The audit entry is written inside the
  application's own transaction, so a change and its entry are saved together or not at all.

Rules:
- CoreMesh never imports an application, and its modules import little of each other: `errors`, `files`, `urls`
  and `audit`.
- Its core needs only the standard library; the rest are extras.
- It keeps the hash formats RiskMesh's existing audit chains use, so every chain written before still
  verifies.

### 4.1 Distribution

RiskMesh installs its dependencies with `pip --require-hashes`, which cannot check a git address. CoreMesh
is therefore released as a wheel on its GitHub release, and each application names its address and SHA-256
in `pyproject.toml` (RiskMesh also in its locked requirements).

Semantic versioning. In 0.x a breaking change is named in the changelog. Applications in the same Python
environment must name the same file, so change it in all three together, or give each its own environment.

## 5. Each application

| | RiskMesh | ContractMesh | AssuranceMesh |
|---|---|---|---|
| Language | Python 3.10+ | Python 3.10+ | Python 3.10+ |
| API | FastAPI | FastAPI | FastAPI |
| Storage | memory, JSON, SQLite, PostgreSQL, Neo4j | SQLite, PostgreSQL (SQLAlchemy) | SQLite, PostgreSQL (SQLAlchemy) |
| Clients | desktop (PySide6), CLI, API | desktop (PySide6), CLI, API | desktop (PySide6), CLI, API |
| Default address | `127.0.0.1:8000` | `127.0.0.1:8100` | `127.0.0.1:8200` |
| History | audit log with before and after | every assessed record is versioned: a new assessment is a new row, never an update; plus the audit log | same |

ContractMesh and AssuranceMesh use SQL only, because their history and references are relational and
the extra backends cost more than they give.

## 6. Order of work

All six are done. Section 6.1 is how to move your own data.

1. This document.
2. Extract CoreMesh from RiskMesh, and switch RiskMesh to it. RiskMesh's own tests show nothing broke.
3. Harden sign-in, auditing and configuration checks, in CoreMesh where all three applications share them.
4. ContractMesh 0.1 on CoreMesh: projects, contracts, requirements with versions and interpretations,
   applicability, parties and services, mappings to AssuranceMesh controls, compliance assessments,
   gaps, activities and milestones, the RiskMesh adapter (with a mock), a dashboard and CSV export.
5. AssuranceMesh 0.1 on CoreMesh: control definitions with versions, implementations, assessments of
   design, implementation and operating effectiveness, tests, findings, assurance reports and evidence.
6. Move the data: RiskMesh gets read adapters for ContractMesh and AssuranceMesh; an export from
   RiskMesh is imported into each; RiskMesh then reads those kinds from them, and its own copies of
   them become read-only. Tried on a copy of the data first.

### 6.1 Moving the data

Every step is tried on copies first: a copy of RiskMesh's data, and new, empty ContractMesh and AssuranceMesh
databases. Nothing is deleted in RiskMesh; it keeps every record with the same id.

```powershell
riskmesh export riskmesh-export.json
contractmesh import-riskmesh riskmesh-export.json              # says what it would do; writes nothing
contractmesh import-riskmesh riskmesh-export.json --apply
assurancemesh import-riskmesh riskmesh-export.json --apply
```

The imports keep RiskMesh's ids, write their own audit log ("Moved from RiskMesh"), and can be run again
without duplicates. AssuranceMesh concludes nothing on the imported controls: RiskMesh recorded whether a
control was implemented, not whether its design or operation was effective, so every dimension starts not
assessed. A finding accepted in RiskMesh without who decided and until when is named, to be completed.

Then RiskMesh is told where they are (`[integration]` in its configuration, with a token of role viewer for
each in `RISKMESH_CONTRACTMESH_TOKEN` and `RISKMESH_ASSURANCEMESH_TOKEN`), and `riskmesh sync` reads them back.
On data just moved it changes nothing: a test runs the whole way with RiskMesh's demo data and checks exactly
that. From then on suppliers, services, customers, controls, tests, findings and reports are changed in
ContractMesh or AssuranceMesh, and RiskMesh refuses changes to them.

## 7. Decisions

| # | Decision | Alternatives considered |
|---|---|---|
| 1 | Three applications calling each other's APIs, plus a library | One application with modules (cheaper, but the parts cannot be used or released alone); CoreMesh as a running service (one outage stops all three) |
| 2 | Suppliers, customers and services belong to ContractMesh; their model parameters stay in RiskMesh | All in RiskMesh (they drive the outage model), all in ContractMesh including the parameters (ContractMesh would hold risk-model estimates) |
| 3 | Controls, tests, findings and assurance reports belong to AssuranceMesh; the effect of a control on a risk stays in RiskMesh | Effects in AssuranceMesh (it would then assign risk reductions, which the ContractMesh specification forbids for good reason) |
| 4 | Pull with `changed_since`, no callbacks | Webhooks (every application must then be reachable from the others) |
| 5 | Service-user API tokens between applications | OAuth client credentials at the identity provider (better later, but needs an identity provider to be useful at all) |
| 6 | CoreMesh as a pinned wheel from its GitHub release | PyPI (publishing there is a separate decision); a git dependency (cannot be hash-checked) |
| 7 | API and CLI first for ContractMesh and AssuranceMesh; both got a desktop program afterwards | Desktop from the start (much more work before anything can be used) |
| 8 | RiskMesh keeps a synced copy of what it no longer owns, read-only for those fields | Reading the others on every calculation (RiskMesh stops when one of them is down, and a closed period could no longer be reproduced) |
| 9 | Roles in CoreMesh as ordered names with a mark on each route; users and the role each action needs in each application | A permission model shared by all three (they have different actions) |

## 8. Not built, and not decided

Built since 0.1:

- Sign-in with an identity provider in ContractMesh and AssuranceMesh (3.4), first as the same code in both, and
  since CoreMesh 0.2 as `coremesh.sso`, which also writes each sign-in to the audit log with the caller's address.
- The correlation id and `X-On-Behalf-Of` in RiskMesh (3.4, 3.5), and showing when RiskMesh last synced (3.6).
- Control status with an analysis request: `request` in RiskMesh's `POST /api/simulations`, recorded with the run
  (3.3).
- Tasks with approval: AssuranceMesh owns the tasks of findings, and ContractMesh its activities for gaps. The rule is the
  same in both: someone else approves, one version at a time, and nothing else changes by it.

Not decided:

- Audit retention: deleting from a hash chain breaks it, so it needs anchored segments.
- Whether CoreMesh is published on PyPI.
