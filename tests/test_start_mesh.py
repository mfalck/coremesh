"""The one start command. What needs the three programs is skipped where they are not installed (as in CI)."""

import importlib.util
import os
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "tools" / "start_mesh.py"
spec = importlib.util.spec_from_file_location("start_mesh", SCRIPT)
start = importlib.util.module_from_spec(spec)
spec.loader.exec_module(start)

installed = all(importlib.util.find_spec(m) for m in ("contractmesh", "assurancemesh", "riskmesh"))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_a_configuration_is_made_only_where_there_is_no_data(tmp_path):
    assert start.ports(start.risk_config(tmp_path)) == start.PORTS
    (tmp_path / "riskmesh-other.toml").write_text("")
    with pytest.raises(start.Stop, match="more than one"):
        start.risk_config(tmp_path)
    data = tmp_path / "data"
    data.mkdir()
    (data / "riskmesh_data.json").write_text("{}")
    with pytest.raises(start.Stop, match=r"no riskmesh\.toml"):
        start.risk_config(data)
    assert not list(data.glob("*.toml"))


@pytest.mark.parametrize("address", ["https://mesh.example.test", "http://192.0.2.1:8100", ""])
def test_programs_elsewhere_are_not_started_here(tmp_path, address):
    config = tmp_path / "riskmesh.toml"
    config.write_text(f'[integration]\ncontractmesh_url = "{address}"\nassurancemesh_url = "http://localhost:8200"\n')
    with pytest.raises(start.Stop, match="contractmesh is on this computer"):
        start.ports(config)


def test_the_unit_is_remembered(tmp_path):
    assert start.remembered_unit(tmp_path, None) is None
    assert start.remembered_unit(tmp_path, "Drift Ø") == "Drift Ø" == start.remembered_unit(tmp_path, None)
    (tmp_path / "start_mesh.json").write_text("[]")
    assert start.remembered_unit(tmp_path, None) is None


def test_no_token_is_made_when_the_port_is_taken(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(start, "make_tokens", lambda *a: pytest.fail("a token was made"))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        config = tmp_path / "riskmesh.toml"
        config.write_text(f'[integration]\ncontractmesh_url = "http://127.0.0.1:{s.getsockname()[1]}"\n'
                          f'assurancemesh_url = "http://127.0.0.1:{free_port()}"\n')
        assert start.main([str(tmp_path)]) == 1
    assert "is in use" in capsys.readouterr().err


def test_a_server_that_stops_at_once_is_said(tmp_path, monkeypatch):
    monkeypatch.setattr(start, "command", lambda *a: [sys.executable, "-c", "raise SystemExit('broken')"])
    server = start.serve("contractmesh", free_port(), {}, tmp_path)
    with pytest.raises(start.Stop, match="did not start"):
        start.wait_for("contractmesh", 1, server, tmp_path)
    assert b"broken" in (tmp_path / "contractmesh.log").read_bytes()


def test_a_proxy_for_the_network_is_not_asked_about_this_computer(tmp_path):
    """The proxy is one that answers nothing, so the program is only found when it is asked directly."""
    code = f"""if True:
        import http.server, sys, threading; from pathlib import Path
        sys.path.insert(0, {str(SCRIPT.parent)!r}); import start_mesh
        class Ok(http.server.BaseHTTPRequestHandler):
            def do_GET(self): self.send_response(200); self.end_headers()
            def log_message(self, *a): pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Ok)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        class Running:
            def poll(self): return None
        start_mesh.wait_for("contractmesh", server.server_port, Running(), Path("."), 3); print("found")"""
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("no_proxy", "http_proxy")}
    out = subprocess.run([sys.executable, "-c", code], env={**env, "HTTP_PROXY": "http://127.0.0.1:9"},
                         capture_output=True, text=True)
    assert out.stdout.strip() == "found", out.stderr


def test_the_double_click_file_works_from_its_own_folder(tmp_path):
    text = start.write_cmd(tmp_path).read_bytes().decode("utf-8")
    assert '"%~dp0."' in text and str(SCRIPT) in text and "\r\n" in text


@pytest.mark.skipif(not installed, reason="needs the three programs")
def test_an_empty_folder_is_started_synced_and_left_with_no_valid_token(tmp_path, monkeypatch):
    ports = {"contractmesh": free_port(), "assurancemesh": free_port()}
    text = start.CONFIG
    for name, number in start.PORTS.items():
        text = text.replace(str(number), str(ports[name]))
    (tmp_path / "riskmesh.toml").write_text(text)
    real, opened = start.command, []

    def command(program, *args):       # a window that is closed at once, in place of the desktop programs
        if args[-1] == "gui":
            opened.append(program)
            return [sys.executable, "-c", "pass"]
        return real(program, *args)
    monkeypatch.setattr(start, "command", command)
    assert start.main([str(tmp_path)]) == 0
    assert opened == ["contractmesh", "assurancemesh", "riskmesh"]
    start.check_free(ports)            # the servers are stopped
    tokens = []
    for name in ports:
        with sqlite3.connect(tmp_path / f"{name}.db") as c:
            tokens += c.execute("select name, role, revoked from api_tokens").fetchall()
        c.close()
    assert len(tokens) == 3 and all(role == "viewer" and revoked for _, role, revoked in tokens)
