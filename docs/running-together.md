# Running the three programs together

Each program works alone. Together they divide the work like this:

```text
 ContractMesh                       AssuranceMesh                      RiskMesh
 what we have agreed to             whether the controls work          what it can cost
 ------------------------------     ------------------------------     ------------------------------
 1 contract and requirements
 2 requirement mapped to a    <---  3 control, implementation,
   control                            test, assessment, finding
 4 a changed control flags the
   conclusion; a person decides
                                                                  <--- 5 sync: suppliers, services and
                                                                         customers from ContractMesh,
                                                                         controls, tests, findings and
                                                                         reports from AssuranceMesh
 6 a gap is linked to a risk,
   and an analysis is asked for  ------------------------------------> 7 calculates
 8 the answer is kept with its
   method, version and run    <---------------------------------------
```

Nothing is concluded across a boundary. A failed test flags a conclusion in ContractMesh and changes none. RiskMesh
counts a control's effect only while AssuranceMesh concludes that it works, so a sync can move a risk's figures.
`riskmesh sync --preview` shows which controls and risks first, and changes nothing.

## The short way: one person, one computer

```powershell
py tools/start_mesh.py D:\mesh-data --unit "Our unit" --cmd
```

It makes what is missing in the folder, starts the servers of ContractMesh and AssuranceMesh, syncs, and opens the three
desktop programs. When the last is closed, the servers are stopped. `--unit` is remembered; the first time, start
without it, make the unit in RiskMesh (*Organisation*), close, and start again. `--cmd` writes `Start Mesh.cmd` in the
folder, to double-click. The three programs must be installed in the same Python.

The tokens are made for the run, given only to the programs' own processes, and revoked at the end. If the window is
closed before the programs, they are not revoked, and expire within a day. RiskMesh's server is not started, so
ContractMesh cannot ask it for an analysis this way; for that, and for several people, set the programs up as below.

From an empty Windows computer, in Danish: [getting-started.da.md](getting-started.da.md). Do not start RiskMesh from the
folder above a clone called `riskmesh`: Python then takes that folder for the program (`cannot import name
'__version__'`). Call the clone something else.

## One report

`tools/mesh_report.py` makes one report from the three: requirements, controls, proof for a period, findings and risks.
See [report.md](report.md).

## One dashboard

`tools/mesh_dashboard.py` shows the status across the three in the browser, also risks per unit of the organisation. See
[dashboard.md](dashboard.md).

## Set up

On one computer, with a Python environment for each program. The addresses are the defaults. Between computers, use
https (a proxy in front): the programs refuse to send a token over plain http to another computer.

**1. Let RiskMesh have users**, since ContractMesh signs in to it. In `riskmesh.toml`:

```toml
[auth]
mode = "local"
```

```powershell
riskmesh users create-admin <you>                               # the first user; asks for a password
riskmesh --user <you> users create contractmesh --role viewer    # asks for yours, then for one for this user
riskmesh --user <you> users token contractmesh                   # for ContractMesh, shown once
```

The desktop program and the command line ask who you are from then on.

**2. Make the other tokens**, each shown once:

```powershell
assurancemesh token create contractmesh --role viewer
assurancemesh token create riskmesh --role viewer
contractmesh token create riskmesh --role viewer
```

**3. Tell each program where the others are.** Tokens go in environment variables, never in a file that is shared:

| Program | Setting | Value |
|---|---|---|
| ContractMesh | `CONTRACTMESH_ASSURANCEMESH_URL`, `CONTRACTMESH_ASSURANCEMESH_TOKEN` | `http://127.0.0.1:8200`, AssuranceMesh's token |
| ContractMesh | `CONTRACTMESH_RISKMESH_URL`, `CONTRACTMESH_RISKMESH_TOKEN` | `http://127.0.0.1:8000`, RiskMesh's token |
| RiskMesh | `RISKMESH_CONTRACTMESH_TOKEN`, `RISKMESH_ASSURANCEMESH_TOKEN` | the two tokens for RiskMesh |

and in `riskmesh.toml`:

```toml
[integration]
contractmesh_url = "http://127.0.0.1:8100"
assurancemesh_url = "http://127.0.0.1:8200"
```

From then on RiskMesh refuses changes to what the others own. **If RiskMesh already has suppliers, services, customers
or controls, move them first**: see [architecture.md, section 6.1](architecture.md#61-moving-the-data).

**4. Start them**, each in its own window:

```powershell
assurancemesh serve
contractmesh serve
riskmesh serve
```

## Every day

```powershell
contractmesh sync                  # what changed in the controls, and which conclusions rest on it
riskmesh sync --unit <unit>        # new services and controls are put in that unit
```

Neither program does this by itself: use the Task Scheduler or cron. With login on, `riskmesh sync` needs a password or
an API token of an editor in `RISKMESH_TOKEN`. `riskmesh sync --last` says when each was last fetched, and the desktop
program shows it at the bottom right.

This lists the tasks for findings that are late, due within 14 days or waiting for approval. ContractMesh's dashboard has
the same for gaps and activities:

```powershell
assurancemesh task list --days 14
```

A sync has one correlation id, which RiskMesh sends to the others and keeps in its own audit entries, with the person
who ran it in `X-On-Behalf-Of`: look the id up in the three audit logs to follow it.

## People signing in

The token above is for the programs. People can sign in with the identity provider RiskMesh uses, so that they are the
same `issuer|subject` in all three. Register ContractMesh and AssuranceMesh at the provider with the redirect address
`.../api/v1/auth/oidc/callback`, and set for each (shown for ContractMesh; AssuranceMesh's start with `ASSURANCEMESH_`):

| Setting | Value |
|---|---|
| `CONTRACTMESH_OIDC_ISSUER` | the provider, the same as `[auth.oidc] issuer` in RiskMesh |
| `CONTRACTMESH_OIDC_CLIENT_ID`, `CONTRACTMESH_OIDC_CLIENT_SECRET` | the program's client at the provider |
| `CONTRACTMESH_OIDC_REDIRECT_URI` | e.g. `https://contractmesh.example/api/v1/auth/oidc/callback` |
| `CONTRACTMESH_OIDC_ROLE_MAP` | claim value=role, e.g. `ContractMesh.Editors=editor,ContractMesh.Readers=viewer` |
| `CONTRACTMESH_OIDC_ROLE_CLAIM`, `_DEFAULT_ROLE`, `_SESSION_HOURS` | `roles`, none (refused), 8 by default |

`/api/v1/auth/oidc/login` sends the browser to the provider; the callback answers with a session token, shown once.

| Change this | In |
|---|---|
| A supplier, service or customer | ContractMesh |
| A service's redundancy, failover, outage cost | RiskMesh |
| A policy, its versions and the exceptions from it | AssuranceMesh |
| A control objective, its target, measurements and conclusion | AssuranceMesh |
| A control, its implementation, a test, a finding, an assurance report | AssuranceMesh |
| A control's effect on a risk, its cost and lifetime | RiskMesh |
| A requirement, whether it is met, a gap, an activity | ContractMesh |
| A risk, its estimate, its acceptance | RiskMesh |

On a server that several people share, each customer has databases of its own: a token or a sign-in in ContractMesh and
AssuranceMesh can read all of a database
([the rule](https://github.com/mfalck/contractmesh/blob/main/docs/security.md#on-a-shared-server-a-database-for-each-customer)).

## When one is down

The others go on with what they last read. `sync` fails and changes nothing, and an analysis request is kept in
ContractMesh and can be sent again.

## What is not joined up yet

- **What AssuranceMesh concludes about a control is in RiskMesh's figures from RiskMesh 1.1.** One that is not assessed,
  works only in part, has failed a test since, or has no recent proof counts 0%, and RiskMesh says why. Before
  that RiskMesh has whether the control is in place, its tests and its findings: give a control that does not work a
  failure rate in RiskMesh, or say in AssuranceMesh that it is not in place.
- **Estimates after controls entered by hand do not follow the conclusions.** RiskMesh names them; assess those risks again.

See [architecture.md, section 8](architecture.md#8-not-built-and-not-decided).

## A case to practise on

[examples/practice](../examples/practice/README.md) fills all three programs with one invented case.
