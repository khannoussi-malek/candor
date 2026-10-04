"""M9a 0.4 + G: `jevgate doctor --shadow` and the shadow login agent. No launchctl calls and no real ~/.jevgate:
the agent status is faked and HOME / the shadow dir are temp folders."""
import datetime as dt
import http.server
import json
import plistlib
import socket
import sys
import threading
import time
from pathlib import Path

import pytest

from test_gate import free_port

sys.path.insert(0, str(Path(__file__).parent))
import jevgate  # noqa: E402
import shadow  # noqa: E402


class _Health(http.server.BaseHTTPRequestHandler):
    body = b""

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(self.body)

    def log_message(self, *a):
        pass


def health_server(body):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), type("H", (_Health,), {"body": body}))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("JEVGATE_SHADOW_DIR", str(tmp_path / "shadow"))
    monkeypatch.setattr(shadow, "agent_status", lambda: {"plist": True, "loaded": True})
    return tmp_path


def test_down_engine_is_detected_within_2s(home):
    t = time.monotonic()
    assert jevgate.doctor_shadow(url=f"http://127.0.0.1:{free_port()}") is False
    assert time.monotonic() - t < 2.0


def test_hung_engine_is_detected_within_2s(home):
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(8)   # connects, never answers
    try:
        t = time.monotonic()
        h, err, _ = jevgate.shadow_health(f"http://127.0.0.1:{s.getsockname()[1]}")
        assert h is None and "timed out" in err.lower()
        assert time.monotonic() - t < 2.0
    finally:
        s.close()


@pytest.mark.parametrize("body,ok", [
    (b'{"ok": true, "t1": true, "rules_ok": true}', True),
    (b'{"ok": true, "t1": false, "t1_error": "x", "rules_ok": true}', False),   # T1 did not load
    (b"<html>", False),
])
def test_doctor_shadow_checks_health(home, body, ok, capsys):
    srv, url = health_server(body)
    try:
        assert jevgate.doctor_shadow(url=url) is ok
        assert ("doctor --shadow: OK" in capsys.readouterr().out) is ok
    finally:
        srv.shutdown()


def test_doctor_shadow_fails_without_agent(home, monkeypatch):
    monkeypatch.setattr(shadow, "agent_status", lambda: {"plist": False, "loaded": False})
    srv, url = health_server(b'{"ok": true, "t1": true, "rules_ok": true}')
    try:
        assert jevgate.doctor_shadow(url=url) is False
    finally:
        srv.shutdown()


def test_missed_last_24h(tmp_path):
    now = dt.datetime(2026, 10, 2, 12, 0, tzinfo=dt.timezone.utc)
    f = tmp_path / "missed.tsv"
    f.write_text("2026-10-01T10:00:00Z\told\n2026-10-01T12:30:00Z\tnew\n2026-10-02T11:59:00Z\tnew\nbroken line\n")
    assert jevgate.missed_last_24h(f, now) == 3   # 2 recent + 1 unreadable (counted, conservative)
    assert jevgate.missed_last_24h(tmp_path / "none.tsv", now) == 0


def test_agent_plist_is_valid_and_restarts_only_on_failure(home):
    spec = shadow.agent_spec()
    back = plistlib.loads(plistlib.dumps(spec))
    assert back["ProgramArguments"][-2:] == [str(shadow.HERE / "shadow.py"), "serve"]
    assert back["KeepAlive"] == {"SuccessfulExit": False} and back["RunAtLoad"] is True
    assert back["ThrottleInterval"] >= 60
    assert back["StandardOutPath"].startswith(str(home / "shadow"))
    assert all(isinstance(v, str) for v in back["EnvironmentVariables"].values())   # launchd ignores non-strings


def test_serve_refuses_a_second_engine(monkeypatch):
    monkeypatch.setattr(shadow, "engine_up", lambda url: True)
    monkeypatch.setattr(shadow, "m7_common", lambda: pytest.fail("must not load anything"))
    assert shadow.serve(free_port()) == 0   # exit 0: launchd does not restart it


def test_health_endpoint_needs_no_key_and_logs_nothing(tmp_path):
    from fastapi.testclient import TestClient
    sys.path.insert(0, str(shadow.ROOT))
    from engine.server import create_app
    log = tmp_path / "d.jsonl"
    h = TestClient(create_app(log_path=log)).get("/health").json()
    assert h["ok"] is True and h["rules_ok"] is True and h["t1"] is False
    assert not log.exists() or log.read_text() == ""
