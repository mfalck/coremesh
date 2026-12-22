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

Nothing is concluded across a boundary. A failed test flags a conclusion in ContractMesh and changes none, and a
sync moves no risk's figures in RiskMesh.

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
an API token of an editor in `RISKMESH_TOKEN`.

| Change this | In |
|---|---|
| A supplier, service or customer | ContractMesh |
| A service's redundancy, failover, outage cost | RiskMesh |
| A control, its implementation, a test, a finding, an assurance report | AssuranceMesh |
| A control's effect on a risk, its cost and lifetime | RiskMesh |
| A requirement, whether it is met, a gap, an activity | ContractMesh |
| A risk, its estimate, its acceptance | RiskMesh |

## When one is down

The others go on with what they last read. `sync` fails and changes nothing, and an analysis request is kept in
ContractMesh and can be sent again.

## What is not joined up yet

See [architecture.md, section 8](architecture.md#8-not-built-and-not-decided).
