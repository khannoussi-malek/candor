"""M9a A1: jevgate setup (pinned download, sha256, idempotent) and serve / stop (pid file, refuse twice).
Temp HOME, fake download, fake engine (a tiny /health server): no models, no network, no real ~/.jevgate."""
import hashlib
import json
import sys
import textwrap
from pathlib import Path

import pytest

from test_gate import free_port

sys.path.insert(0, str(Path(__file__).parent))
import engine_ctl  # noqa: E402


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    blob = b"weights"
    monkeypatch.setattr(engine_ctl, "MODELS", {"m": ("org/m", "abc123", {"w.bin": hashlib.sha256(blob).hexdigest()})})
    return tmp_path


def fake_download(tmp_path, blob=b"weights", calls=None):
    def dl(repo, revision, allow_patterns):
        snap = tmp_path / "hub" / f"models--{repo.replace('/', '--')}" / "snapshots" / revision
        snap.mkdir(parents=True, exist_ok=True)
        (snap / "w.bin").write_bytes(blob)
        if calls is not None:
            calls.append((repo, revision))
        return str(snap)
    return dl


def test_setup_downloads_checks_pins_and_is_idempotent(home):
    calls = []
    out = engine_ctl.setup(fake_download(home, calls=calls), log=lambda m: None)
    assert out == {"done": ["m"], "skipped": []} and calls == [("org/m", "abc123")]
    assert (home / "hub" / "models--org--m" / "refs" / "main").read_text() == "abc123"
    out = engine_ctl.setup(fake_download(home, calls=calls), log=lambda m: None)
    assert out == {"done": [], "skipped": ["m"]} and len(calls) == 1   # second run: no download


def test_setup_refuses_a_bad_hash(home):
    with pytest.raises(RuntimeError, match="sha256 mismatch"):
        engine_ctl.setup(fake_download(home, blob=b"evil"), log=lambda m: None)
    assert not engine_ctl.stamp_path().exists()


def test_setup_redownloads_when_a_file_changed(home):
    calls = []
    engine_ctl.setup(fake_download(home, calls=calls), log=lambda m: None)
    (home / "hub" / "models--org--m" / "snapshots" / "abc123" / "w.bin").write_bytes(b"cut")
    engine_ctl.setup(fake_download(home, calls=calls), log=lambda m: None)
    assert len(calls) == 2


FAKE_ENGINE = textwrap.dedent("""
    import http.server, sys
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok": true, "t1": true, "t2": true}')
        def log_message(self, *a): pass
    http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
""")


def test_serve_writes_pid_refuses_twice_and_stops(home):
    script = home / "fake_engine.py"
    script.write_text(FAKE_ENGINE)
    port = free_port()
    cmd = [sys.executable, str(script), str(port)]
    pid = engine_ctl.serve(port, cmd=cmd, log=lambda m: None, timeout=20)
    try:
        assert engine_ctl.pid_path().read_text().split()[0] == str(pid)
        with pytest.raises(RuntimeError, match="already runs"):
            engine_ctl.serve(port, cmd=cmd, log=lambda m: None)
        engine_ctl.pid_path().unlink()   # pid file lost: the port check still refuses
        with pytest.raises(RuntimeError, match="already answers"):
            engine_ctl.serve(port, cmd=cmd, log=lambda m: None)
        engine_ctl.pid_path().write_text(f"{pid} {port}\n")
    finally:
        assert engine_ctl.stop(log=lambda m: None) is True
    assert not engine_ctl.alive(pid) and not engine_ctl.pid_path().exists()


def test_serve_cleans_a_stale_pid_file_and_reports_a_dead_start(home):
    engine_ctl.jev_dir().mkdir(parents=True)
    engine_ctl.pid_path().write_text("999999 8765\n")   # no such process
    with pytest.raises(RuntimeError, match="stopped while starting"):
        engine_ctl.serve(free_port(), cmd=[sys.executable, "-c", "raise SystemExit(3)"], log=lambda m: None)
    assert not engine_ctl.pid_path().exists()


def test_serve_needs_setup(home):
    with pytest.raises(RuntimeError, match="jevgate setup"):
        engine_ctl.serve(free_port(), log=lambda m: None)


def test_engine_env_is_the_product(home, monkeypatch):
    monkeypatch.setenv("JEVGATE_TASK_POLICY", "1")
    env = engine_ctl.engine_env(sandbox=True)
    assert env["HF_HUB_OFFLINE"] == "1" and env["JEVGATE_SANDBOX"] == "1"
    assert "JEVGATE_TASK_POLICY" not in env and Path(env["JEVGATE_T1"]).exists()
    assert json.dumps(env)   # all strings
