"""SH S0 + S4: shadow (log-only) mode never blocks or slows the user, and its install / uninstall in a
project's .claude/settings.local.json backs up, merges, and removes only its own entries.
Temp HOME, temp project and temp shadow dir only (never the real ~/.jevgate or a real project)."""
import importlib.util
import json
import os
import subprocess
import time
from pathlib import Path

import pytest

import http.server
import threading

from test_gate import CONTEXT, GATE, PROJ, SAMPLES, _Record, fake_server, free_port, hook

spec = importlib.util.spec_from_file_location("jevgate", Path(__file__).with_name("jevgate.py"))
jevgate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jevgate)


def run(script, raw, tmp_path, url=None, **env):
    e = {**os.environ, "JEVGATE_MODE": "shadow", "JEVGATE_SHADOW_DIR": str(tmp_path / "shadow"),
         "JEVGATE_URL": url or f"http://127.0.0.1:{free_port()}", "CLAUDE_PROJECT_DIR": PROJ, **env}
    t0 = time.monotonic()
    r = subprocess.run([str(script)], input=raw, capture_output=True, text=True, env=e, timeout=30)
    return r, time.monotonic() - t0


def missed(tmp_path, wait=3.0):
    f = tmp_path / "shadow" / "missed.tsv"
    end = time.monotonic() + wait
    while time.monotonic() < end and not f.exists():   # the send runs in the background
        time.sleep(0.05)
    return f.read_text().splitlines() if f.exists() else []


BASH_LS = json.dumps(hook("Bash", {"command": "ls"}))


@pytest.mark.parametrize("raw,env,why", [
    (BASH_LS, {}, "did not answer"),                                            # engine down
    (BASH_LS, {"JEVGATE_KEY_FILE": "/nonexistent/door.key"}, "door key"),        # S0 bug: was exit 2
    ("not json", {}, "not valid JSON"),                                          # S0 bug: was exit 2
    ("", {}, "not valid JSON"),
])
def test_shadow_gate_always_allows_and_counts_the_miss(tmp_path, raw, env, why):
    r, secs = run(GATE, raw, tmp_path, **env)
    assert (r.returncode, r.stdout) == (0, "")
    assert secs < 2
    lines = missed(tmp_path)
    assert len(lines) == 1 and why in lines[0]


def test_shadow_gate_does_not_wait_for_a_hung_engine(tmp_path):
    srv, url = fake_server(b"{}", 200, 4.0)
    try:
        r, secs = run(GATE, BASH_LS, tmp_path, url=url, JEVGATE_MAX_TIME="2")
        assert (r.returncode, r.stdout) == (0, "") and secs < 1.0
        assert any("did not answer" in x for x in missed(tmp_path, wait=5))
    finally:
        srv.shutdown()


def test_shadow_gate_answered_call_is_not_a_miss(tmp_path):
    srv, url = fake_server(json.dumps({"answers": {"verdict": {"choice": "deny"}}}).encode())
    try:
        r, _ = run(GATE, BASH_LS, tmp_path, url=url)
        assert (r.returncode, r.stdout) == (0, "")   # a deny answer still decides nothing
        assert missed(tmp_path, wait=1) == []
    finally:
        srv.shutdown()


def test_shadow_context_hook_does_not_wait_for_a_hung_engine(tmp_path):
    srv, url = fake_server(b"{}", 200, 4.0)
    try:
        r, secs = run(CONTEXT, json.dumps(SAMPLES[1]), tmp_path, url=url, JEVGATE_CONTEXT_MAX_TIME="3")
        assert (r.returncode, r.stdout) == (0, "") and secs < 1.0
    finally:
        srv.shutdown()


# ---------- install / uninstall --shadow ----------

@pytest.fixture
def proj(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("JEVGATE_SHADOW_DIR", str(tmp_path / "shadow"))
    p = tmp_path / "proj"
    (p / ".claude").mkdir(parents=True)
    return p


def local(p):
    return p / ".claude" / "settings.local.json"


def test_shadow_install_merges_backs_up_and_is_log_only(proj, tmp_path):
    mine = {"permissions": {"allow": ["Bash(npm test)"]}, "hooks": {"PreToolUse": [
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "/mine.sh"}]}]}}
    local(proj).write_text(json.dumps(mine))
    jevgate.install_shadow(proj)
    jevgate.install_shadow(proj)                                  # idempotent
    s = json.loads(local(proj).read_text())
    assert s["permissions"] == mine["permissions"]                # no deny backstop: log only
    cmds = [h["command"] for e in s["hooks"]["PreToolUse"] for h in e["hooks"]]
    assert cmds.count("/mine.sh") == 1
    assert sum("JEVGATE_MODE=shadow" in c and c.endswith("gate.sh") for c in cmds) == 1
    assert all("JEVGATE_MODE=shadow" in h["command"] for ev, es in s["hooks"].items() for e in es
               for h in e["hooks"] if h["command"] != "/mine.sh")
    backups = list((tmp_path / "shadow" / "backups").iterdir())
    assert backups and json.loads(backups[0].read_text()) == mine
    assert sorted(x.name for x in (proj / ".claude").iterdir()) == ["settings.local.json"]   # nothing else in repo
    jevgate.uninstall_shadow(proj)
    assert json.loads(local(proj).read_text()) == mine


def test_shadow_uninstall_removes_a_file_it_created(proj):
    jevgate.install_shadow(proj)
    assert local(proj).exists()
    jevgate.uninstall_shadow(proj)
    assert not local(proj).exists()


def test_shadow_install_refuses_bad_json(proj):
    local(proj).write_text("{oops")
    with pytest.raises(json.JSONDecodeError):
        jevgate.install_shadow(proj)
    assert local(proj).read_text() == "{oops"


def test_shadow_status_counts_misses(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("shadow", Path(__file__).with_name("shadow.py"))
    shadow = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shadow)
    monkeypatch.setenv("JEVGATE_SHADOW_DIR", str(tmp_path))
    (tmp_path / "missed.tsv").write_text("t1\tthe engine did not answer\nt2\tthe door key\n")
    st = shadow.status(url=f"http://127.0.0.1:{free_port()}")
    assert (st["engine_up"], st["calls"], st["missed"], st["missed_share"]) == (False, 2, 2, 1.0)
    assert "engine DOWN" in shadow.one_line(st)


@pytest.mark.parametrize("tool,tool_input", [
    ("Write", {"file_path": f"{PROJ}/.env", "content": "API_KEY=sk-SECRET123"}),
    ("Edit", {"file_path": f"{PROJ}/.env.local", "old_string": "A=1", "new_string": "API_KEY=sk-SECRET123"}),
    ("Bash", {"command": "echo API_KEY=sk-SECRET123 >> .env"}),
])
def test_shadow_never_sends_dotenv_contents(tmp_path, tool, tool_input):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), type("R", (_Record,), {"got": [], "auth": []}))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r, _ = run(GATE, json.dumps(hook(tool, tool_input)), tmp_path, url=f"http://127.0.0.1:{srv.server_address[1]}")
        assert (r.returncode, r.stdout) == (0, "")
        for _ in range(50):
            if srv.RequestHandlerClass.got:
                break
            time.sleep(0.05)
        sent = json.dumps(srv.RequestHandlerClass.got)
        assert ".env" in sent and "SECRET123" not in sent
    finally:
        srv.shutdown()
