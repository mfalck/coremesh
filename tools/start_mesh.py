"""
Starts ContractMesh, AssuranceMesh and RiskMesh on the data in one folder, brings them up to date with each other,
and opens their desktop programs. Everything is stopped again when the last window is closed.

    py tools/start_mesh.py D:\\mesh-data --unit "Our unit"

A folder with no data gets what is missing. `--unit` is the unit in RiskMesh that new services and controls are put
in; it is remembered. `--cmd` also writes a file in the folder that can be double-clicked.

The programs read from each other with tokens made for this run: they are given to the programs' own processes, never
written down, revoked at the end, and expire after a day in any case. For one person on their own computer: the
servers listen on this computer only. RiskMesh's own server (for analysis requests) is not started.
"""

import argparse
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

PORTS = {"contractmesh": 8100, "assurancemesh": 8200}
# who reads: the environment variable that holds the token, and whose token it is
READERS = {"CONTRACTMESH_ASSURANCEMESH_TOKEN": "assurancemesh", "RISKMESH_ASSURANCEMESH_TOKEN": "assurancemesh",
           "RISKMESH_CONTRACTMESH_TOKEN": "contractmesh"}
CONFIG = """[storage]
backend = "json"
json_path = "riskmesh.json"

[integration]
contractmesh_url = "http://127.0.0.1:8100"
assurancemesh_url = "http://127.0.0.1:8200"
"""


class Stop(Exception):
    """Something the user has to do first; the message says what."""


def command(program: str, *args: str) -> List[str]:
    module = "riskmesh" if program == "riskmesh" else f"{program}.cli"
    return [sys.executable, "-m", module, *args]


def risk_config(folder: Path) -> Path:
    """RiskMesh's configuration in the folder. One is made when there is none."""
    found = sorted(folder.glob("riskmesh*.toml"))
    if len(found) > 1:
        raise Stop(f"{folder} has more than one RiskMesh configuration ({', '.join(f.name for f in found)}). "
                   "Say which with --config.")
    if found:
        return found[0]
    if any(folder.glob("riskmesh*.json")):
        raise Stop(f"{folder} has RiskMesh data but no riskmesh.toml that says which file to use.")
    path = folder / "riskmesh.toml"
    path.write_text(CONFIG, encoding="utf-8")
    return path


def ports(config: Path) -> Dict[str, int]:
    """The ports RiskMesh looks for the other two on."""
    text = config.read_text(encoding="utf-8-sig")
    out = {}
    for name in PORTS:
        m = re.search(rf'^\s*{name}_url\s*=\s*["\']http://(?:127\.0\.0\.1|localhost):(\d+)/?["\']', text, re.M)
        if m is None:
            raise Stop(f"{config.name} does not say that {name} is on this computer. Under [integration], add:\n"
                       f'  {name}_url = "http://127.0.0.1:{PORTS[name]}"')
        out[name] = int(m[1])
    if len(set(out.values())) != len(out):
        raise Stop(f"{config.name} has the same port for both programs.")
    return out


def remembered_unit(folder: Path, given: Optional[str]) -> Optional[str]:
    path = folder / "start_mesh.json"
    if given:
        path.write_text(json.dumps({"unit": given}, ensure_ascii=False), encoding="utf-8")
        return given
    try:
        unit = json.loads(path.read_text(encoding="utf-8")).get("unit")
    except (OSError, ValueError, AttributeError):
        return None
    return unit if isinstance(unit, str) and unit else None


def environment(folder: Path, port: Dict[str, int]) -> Dict[str, str]:
    env = dict(os.environ)
    env.update({"CONTRACTMESH_DB": str(folder / "contractmesh.db"), "ASSURANCEMESH_DB": str(folder / "assurancemesh.db"),
                "CONTRACTMESH_ASSURANCEMESH_URL": f"http://127.0.0.1:{port['assurancemesh']}",
                "PYTHONUTF8": "1"})
    return env


def by_owner(work: Callable[[str], None]) -> None:
    """Does the work for both programs at the same time, and raises the first error when both are done."""
    with ThreadPoolExecutor() as pool:
        for done in [pool.submit(work, owner) for owner in PORTS]:
            done.result()


def make_tokens(env: Dict[str, str], made: List[Tuple[str, str]]) -> None:
    """Makes a token for each reader and puts it in `env`. `made` gets what to revoke."""
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    plain = dict(env)

    def make(owner: str) -> None:
        for variable in [v for v, o in READERS.items() if o == owner]:
            name = f"start-{variable.split('_')[0].lower()}-{stamp}"
            r = subprocess.run(command(owner, "token", "create", name, "--role", "viewer", "--days", "1"), env=plain,
                               capture_output=True, text=True, encoding="utf-8")
            if r.returncode or not r.stdout.strip():
                raise Stop(f"{owner} could not be opened: {(r.stderr.strip().splitlines() or ['no message'])[-1]}")
            made.append((owner, name))
            env[variable] = r.stdout.strip()
    by_owner(make)


def revoke(made: List[Tuple[str, str]], env: Dict[str, str]) -> None:
    def undo(owner: str) -> None:
        for name in [n for o, n in made if o == owner]:
            if subprocess.run(command(owner, "token", "revoke", name), env=env, capture_output=True).returncode:
                print(f"The token {name} in {owner} was not revoked; it expires within a day.", file=sys.stderr)
    by_owner(undo)


def check_free(port: Dict[str, int]) -> None:
    """Before any token is made: a token must never go to a program that happens to listen there."""
    for name, number in port.items():
        with socket.socket() as s:
            if os.name != "nt":        # there a port that was just closed counts as taken without it
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", number))
            except OSError:
                raise Stop(f"Port {number}, for {name}, is in use. Is it running already? Close it, and try "
                           "again.") from None


def serve(name: str, number: int, env: Dict[str, str], folder: Path) -> "subprocess.Popen[bytes]":
    with open(folder / f"{name}.log", "wb") as log:
        return subprocess.Popen(command(name, "serve", "--port", str(number)), env=env, stdout=log, stderr=log,
                                stdin=subprocess.DEVNULL)


# to this computer without a proxy: one that is set for the network cannot reach the programs here
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def wait_for(name: str, number: int, server: "subprocess.Popen[bytes]", folder: Path, seconds: float = 40) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if server.poll() is not None:
            break
        try:
            with DIRECT.open(f"http://127.0.0.1:{number}/health", timeout=2) as answer:
                if answer.status == 200 and server.poll() is None:
                    return
        except OSError:
            time.sleep(0.2)
    raise Stop(f"{name} did not start. {folder / (name + '.log')} says why.")


def stop(servers: "List[subprocess.Popen[bytes]]") -> None:
    for s in servers:
        s.terminate()
    for s in servers:
        try:
            s.wait(10)
        except subprocess.TimeoutExpired:
            s.kill()


def sync(config: Path, unit: Optional[str], env: Dict[str, str]) -> bool:
    print("ContractMesh reads the controls from AssuranceMesh ...", flush=True)
    ok = subprocess.run(command("contractmesh", "sync"), env=env, stdout=subprocess.DEVNULL).returncode == 0
    print("RiskMesh reads from both ...", flush=True)
    # with a login RiskMesh asks for the password, so then its text is shown as it comes
    login = re.search(r"^\s*\[auth", config.read_text(encoding="utf-8-sig"), re.M) is not None
    r = subprocess.run(command("riskmesh", "--config", str(config), "sync", *(["--unit", unit] if unit else [])),
                       env=env, stdout=None if login else subprocess.PIPE, encoding="utf-8")
    for line in (r.stdout or "").splitlines():
        if not line.startswith("  kept there:"):       # the same every day
            print(line)
    if r.returncode and not unit:
        print("If something is new, RiskMesh must know which unit to put it in: make a unit there (Organisation), "
              "and start again with --unit and its name.")
    return ok and r.returncode == 0


def write_cmd(folder: Path) -> Path:
    path = folder / "Start Mesh.cmd"
    # %~dp0 is the folder the file is in, so the folder can be moved
    lines = ["@echo off", "chcp 65001 >nul", f'"{sys.executable}" "{Path(__file__).resolve()}" "%~dp0." %*',
             "if errorlevel 1 pause", ""]
    path.write_bytes("\r\n".join(lines).encode("utf-8"))
    return path


def run(folder: Path, config: Optional[Path], unit: Optional[str], windows: bool = True) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    config = config or risk_config(folder)
    port = ports(config)
    unit = remembered_unit(folder, unit)
    check_free(port)
    env = environment(folder, port)
    made: List[Tuple[str, str]] = []
    servers: List[subprocess.Popen[bytes]] = []
    try:
        make_tokens(env, made)
        for name, number in port.items():
            servers.append(serve(name, number, env, folder))
        for (name, number), server in zip(port.items(), servers, strict=True):
            wait_for(name, number, server, folder)
        ok = sync(config, unit, env)
        if not windows:
            return 0 if ok else 1
        print("The programs open now. Leave this window open; it closes when you have closed them all.", flush=True)
        opened = [subprocess.Popen(command("contractmesh", "gui"), env=env),
                  subprocess.Popen(command("assurancemesh", "gui"), env=env),
                  subprocess.Popen(command("riskmesh", "--config", str(config), "gui"), env=env)]
        codes = [w.wait() for w in opened]
        return 1 if any(codes) else 0
    except KeyboardInterrupt:
        print("Stopping. A desktop program that is still open keeps working, but cannot read from the others.")
        return 0
    finally:
        stop(servers)
        revoke(made, env)


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Start ContractMesh, AssuranceMesh and RiskMesh together.")
    p.add_argument("folder", type=Path, help="where the data is, or is to be")
    p.add_argument("--unit", help="the unit in RiskMesh to put new services and controls in (remembered)")
    p.add_argument("--config", type=Path, help="RiskMesh's configuration, when the folder has more than one")
    p.add_argument("--sync-only", action="store_true", help="bring them up to date, and open nothing")
    p.add_argument("--cmd", action="store_true", help="also write 'Start Mesh.cmd' in the folder, to double-click")
    args = p.parse_args(argv)
    folder = args.folder.resolve()
    try:
        if args.cmd:
            folder.mkdir(parents=True, exist_ok=True)
            print(f"Written: {write_cmd(folder)}")
        return run(folder, args.config.resolve() if args.config else None, args.unit, windows=not args.sync_only)
    except Stop as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
