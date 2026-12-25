# CoreMesh

Shared building blocks for the Mesh applications: the technical parts that every one of them needs and
that must be right in all of them.

| Program | Answers | Owns |
|---|---|---|
| [ContractMesh](https://github.com/mfalck/contractmesh) | What have we agreed to do, and do we? | contracts, requirements, compliance, gaps, activities, suppliers, services, customers |
| [AssuranceMesh](https://github.com/mfalck/assurancemesh) | Do the controls work? | controls, their implementations, tests, assessments, findings, assurance reports |
| [RiskMesh](https://github.com/mfalck/riskmesh) | What can it cost us, and what is worth doing? | risks, estimates, a control's effect on a risk, the calculations |
| **CoreMesh** (this library) | | nothing: it knows nothing about risks, contracts or controls |

CoreMesh is a library, not a service. Each application installs it, owns its own data, users,
configuration and storage, and works without the others. How they divide the work is in
[docs/architecture.md](docs/architecture.md); how to run them together is in
[docs/running-together.md](docs/running-together.md); what comes next in all four is in [ROADMAP.md](ROADMAP.md).
New to them? [Kom i gang](docs/getting-started.da.md) (in Danish) goes from an empty Windows computer to a first week's use.

| Module | What it does | Install |
|---|---|---|
| `coremesh.errors` | The error types an application maps to HTTP status codes | `coremesh` |
| `coremesh.files` | Files only their owner may read (POSIX mode and Windows access lists), written whole or not at all; reading with a size limit | `coremesh` |
| `coremesh.jsondata` | Reading a JSON data file with one meaning: no duplicate names, no NaN, no numbers too large, limited depth | `coremesh` |
| `coremesh.urls` | Is an address safe to send secrets to; is a web origin well-formed | `coremesh` |
| `coremesh.audit` | A tamper-evident audit chain: canonical JSON, hashes, checking a chain | `coremesh` |
| `coremesh.anchoring` | Signing a chain head (Ed25519, or Ed25519 and ML-DSA-65 together) and RFC 3161 time stamps, so removing the newest entries shows | `coremesh[anchors]` |
| `coremesh.http` | Security headers, refusing other hosts and web sites (DNS rebinding), a request size limit, a limit on password guesses | `coremesh[http]` |
| `coremesh.oidc` | Single sign-on with OpenID Connect: authorization code with PKCE, a validated ID token, an identity without roles | `coremesh[oidc]` |
| `coremesh.http.correlation` | A correlation id on every request and answer, so a call can be followed from one application to the next (ContractMesh and AssuranceMesh) | `coremesh[http]` |
| `coremesh.authorization` | Roles in order; each route marked with the role it needs, and refused when none is marked; API tokens kept as hashes | `coremesh` |
| `coremesh.caller` | Who makes the request, on whose behalf and why, for the request only | `coremesh` |
| `coremesh.sql` | The audit chain as a SQL table, written in the same transaction as the change; records kept as history | `coremesh[sql]` |
| `coremesh.sso` | Single sign-on for an application without users: the role from the person's claims, session tokens in the application's own table, the login and callback routes, and sign-ins written to the audit log with the caller's address (ContractMesh and AssuranceMesh) | `coremesh[sso]` |
| `coremesh.values`, `coremesh.export` | Checked vocabularies, dates and references to another application; CSV that spreadsheets do not run as formulas | `coremesh` |

The core needs only Python's standard library. Python 3.10 or newer.

## Using it

```python
from coremesh import audit

# inside the transaction that saves the change, so the change and its entry are saved together
entry = {"seq": head.seq + 1, "action": "UPDATE", "entity_id": "4f9c…", "prev_hash": head.hash, ...}
entry["hash"] = audit.record_hash(entry, HASHED_FIELDS)   # freeze HASHED_FIELDS once entries exist

problems = audit.verify_chain(entries, lambda e: audit.record_hash(vars(e), HASHED_FIELDS))
```

```python
from coremesh.oidc import OidcClient, OidcConfig, PendingLogin

client = OidcClient(OidcConfig(issuer="https://login.microsoftonline.com/<tenant>/v2.0",
                               client_id="...", redirect_uri="https://app.example.org/api/auth/oidc/callback",
                               client_secret=secret_from_the_environment, cookie_name="myapp-login"))
url, cookie = client.begin()                    # redirect there; set the cookie client.cookie
claims = client.complete(code, PendingLogin.from_cookie(cookie, state))
who = client.to_identity(claims)                # who.external_id is issuer|subject; roles are yours to give
```

An application that signs audit anchors names itself once and never changes the name afterwards
(`anchoring.statement(..., app="myapp")`, `anchoring.pq_context("myapp")`): the name is part of every
signature it makes.

## Versions

Semantic versioning. In 0.x a breaking change is named in the changelog. CoreMesh is not on PyPI, where
anyone could take the name: the applications install the wheel from its GitHub release, by address and
SHA-256. Applications installed in the same Python environment must name the same file.

## Licence

Apache-2.0.
