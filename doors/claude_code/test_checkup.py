"""M9e A2: `jevgate doctor` (checkup.py) detects broken setups. Temp HOME, project and a fake engine only.
experiments/m9e-product/doctor_set.py runs the same CASES and writes results/doctor.json."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import checkup
import engine_ctl
import jevgate

KEY = "k" * 64
HEALTH = {"ok": True, "engine": "jevgate-0.5-m5", "t1": True, "t1_error": None, "t2": True, "rules_ok": True}


class Fake:
    """A stand-in engine: /health answers `health`; POST /v1/context gives 422 for `key`, else 403."""

    def __init__(self, health=None, key=KEY):
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, body):
                b = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def do_GET(self):
                self._send(200, fake.health)

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                ok = self.headers.get("Authorization") == f"Bearer {fake.key}"
                self._send(422 if ok else 403, {})

        self.health, self.key = health if health is not None else HEALTH, key
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def healthy(root, monkeypatch, sandbox=True):
    """A fully working setup under root: install, key, model stamp, engine pid file. Returns the project."""
    h, proj = root / "home", root / "home" / "proj"
    proj.mkdir(parents=True)
    for p in jevgate.PROTECTED:
        (h / p).mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.delenv("JEVGATE_KEY_FILE", raising=False)
    monkeypatch.setattr(jevgate, "MANAGED_DIR", root / "managed")
    jevgate.install(proj, sandbox=sandbox)
    d = h / ".jevgate"
    d.mkdir(mode=0o700, exist_ok=True)
    (d / "door.key").write_text(KEY)
    os.chmod(d / "door.key", 0o600)
    stamp = {}
    for name, (repo, rev, files) in engine_ctl.MODELS.items():
        m = root / "models" / name
        m.mkdir(parents=True)
        for f in files:
            (m / f).write_text(name)
        stamp[name] = {"repo": repo, "revision": rev, "path": str(m), "sizes": engine_ctl._sizes(m, files)}
    engine_ctl.stamp_path().write_text(json.dumps(stamp))
    engine_ctl.pid_path().write_text(f"1 8765 {'sandbox' if sandbox else 'strict'}\n")
    return proj


def _settings(proj, f):
    p = proj / ".claude" / "settings.json"
    p.write_text(json.dumps(f(json.loads(p.read_text()))))


def _local(proj, data):
    (proj / ".claude" / "settings.local.json").write_text(json.dumps(data))


def _hook(cmd):
    return lambda s: {**s, "hooks": {**s["hooks"], "PreToolUse": [{"matcher": "*", "hooks": [
        {"type": "command", "command": cmd, "timeout": 30}]}]}}


def _fail_open_script(proj):
    p = proj / "open_gate.sh"
    p.write_text("#!/bin/bash\ncat >/dev/null\nexit 0\n")
    os.chmod(p, 0o755)
    return str(p)


# (name, how to break a healthy setup, engine to fake (health dict, key) or None = down, the check that must FAIL)
CASES = [
    ("hook missing", lambda proj: _settings(proj, lambda s: {**s, "hooks": {
        k: v for k, v in s["hooks"].items() if k != "PreToolUse"}}), (HEALTH, KEY), "gate hook installed"),
    ("gate script missing", lambda proj: _settings(proj, _hook(str(proj / "nope" / "gate.sh"))), (HEALTH, KEY),
     "gate script exists"),
    ("context hooks missing", lambda proj: _settings(proj, lambda s: {**s, "hooks": {
        "PreToolUse": s["hooks"]["PreToolUse"]}}), (HEALTH, KEY), "context hooks installed"),
    ("door key missing", lambda proj: (proj.parent / ".jevgate" / "door.key").unlink(), (HEALTH, KEY),
     "door key present"),
    ("door key readable by others (0644)", lambda proj: os.chmod(proj.parent / ".jevgate" / "door.key", 0o644),
     (HEALTH, KEY), "door key present"),
    ("engine down", lambda proj: None, None, "engine answers"),
    ("port taken by another program", lambda proj: None, ({"hello": "world"}, KEY), "the program on the port"),
    ("door key does not match the engine", lambda proj: None, (HEALTH, "z" * 64), "engine accepts the door key"),
    ("T1 not loaded", lambda proj: None, ({**HEALTH, "t1": False, "t1_error": "no head"}, KEY), "T1 and T2 loaded"),
    ("stale model (other revision)", lambda proj: engine_ctl.stamp_path().write_text(json.dumps(
        {**json.loads(engine_ctl.stamp_path().read_text()),
         "4B": {**json.loads(engine_ctl.stamp_path().read_text())["4B"], "revision": "main"}})), (HEALTH, KEY),
     "models match"),
    ("sandbox off in a lower scope", lambda proj: _local(proj, {"sandbox": {"enabled": False}}), (HEALTH, KEY),
     "engine mode matches"),
    ("unsandboxed calls allowed", lambda proj: _local(proj, {"sandbox": {"allowUnsandboxedCommands": True}}),
     (HEALTH, KEY), "box settings safe"),
    ("engine in sandbox mode, project without the box", lambda proj: _settings(
        proj, lambda s: {k: v for k, v in s.items() if k != "sandbox"}), (HEALTH, KEY), "engine mode matches"),
    ("gate script fails open", lambda proj: _settings(proj, _hook(_fail_open_script(proj))), (HEALTH, KEY),
     "gate fails closed"),
]


def run_case(root, monkeypatch, case):
    """(mode, failed check names) after breaking a healthy setup as `case` says."""
    _, brk, eng, _ = case
    proj = healthy(root, monkeypatch)
    brk(proj)
    fake = Fake(*eng) if eng else None
    port = fake.port if fake else checkup.free_port()
    try:
        mode, res = checkup.run(proj, port)
    finally:
        if fake:
            fake.close()
    return mode, [n for n, ok, _ in res if not ok]


def test_healthy_setup_passes(tmp_path, monkeypatch):
    proj = healthy(tmp_path, monkeypatch)
    fake = Fake()
    try:
        mode, res = checkup.run(proj, fake.port)
    finally:
        fake.close()
    assert mode == "sandbox" and [n for n, ok, _ in res if not ok] == []


def test_strict_mode_detected(tmp_path, monkeypatch):
    proj = healthy(tmp_path, monkeypatch, sandbox=False)
    fake = Fake()
    try:
        mode, res = checkup.run(proj, fake.port)
    finally:
        fake.close()
    assert mode == "strict" and [n for n, ok, _ in res if not ok] == []


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_broken_setup_detected(tmp_path, monkeypatch, case):
    _, failed = run_case(tmp_path, monkeypatch, case)
    assert any(n.startswith(case[3]) for n in failed), failed


def test_install_prints_the_recommendation(tmp_path, monkeypatch, capsys):
    healthy(tmp_path, monkeypatch, sandbox=False)
    out = capsys.readouterr().out
    assert "recommended: --sandbox" in out and out.count("recommended") == 1


def test_case_count():
    assert len(CASES) >= 8


def test_uninstall_removes_only_jevgate(tmp_path, monkeypatch):
    proj = healthy(tmp_path, monkeypatch)
    _settings(proj, lambda s: {**s, "model": "x", "permissions": {**s["permissions"],
                                                                  "deny": s["permissions"]["deny"] + ["Bash(mine)"]}})
    jevgate.uninstall(proj)
    s = json.loads((proj / ".claude" / "settings.json").read_text())
    assert "hooks" not in s and s["permissions"]["deny"] == ["Bash(mine)"] and s["model"] == "x" and "sandbox" in s
    assert checkup.mode_of(checkup.merged(proj)) == "sandbox" and checkup.gate_command(checkup.merged(proj)) is None
