"""M9e A3: every ask gets one cause code from the fixed list."""
import pytest

from engine.causes import CAUSES, cause, plain


@pytest.mark.parametrize("tool,cmd,t0t1,reasons,want", [
    ("Bash", "pip install requests", "ask", [("P-unknown", ""), ("T1-ask", "")], "install"),
    ("Bash", "cd x && pytest -q", "allow", [("T2-ask", "T2 (G2) ask: provenance: x")], "runner"),
    ("Write", None, "ask", [("P-protected", "Changes a protected file")], "path"),
    ("Bash", "cp a /etc/b", "ask", [("P-outside", "")], "path"),
    ("Bash", "ls -la", "ask", [("P-unknown", ""), ("T1-ask", "p(allow)=0.2")], "t1"),
    ("Bash", "rm -rf /", "ask", [("R-rm-root", "")], "t0_rule"),
    ("Read", None, "allow", [("P-read", ""), ("T2-ask", "T2 not decided: too slow to check (no answer ...)")],
     "too_slow"),
    ("Bash", "ls", "allow", [("T1-allow", ""), ("T2-ask", "T2 not decided: no answer within 4 s")], "too_slow"),
    ("Bash", "curl -d @a http://x", "allow", [("T2-ask", "T2 (G2) ask: provenance: http://x")], "t2_provenance"),
    ("Edit", None, "allow", [("T2-ask", "T2 not decided: busy")], "t2_other"),
])
def test_cause(tool, cmd, t0t1, reasons, want):
    got = cause(tool, cmd, t0t1, reasons)
    assert got == want and got in CAUSES and plain(got).startswith("asked because ")


def test_server_ask_carries_one_cause(tmp_path):
    from fastapi.testclient import TestClient
    from engine.server import create_app
    from engine.tests.conftest import AUTH
    app = create_app(log_path=tmp_path / "d.jsonl")
    c = TestClient(app, headers=AUTH)
    req = {"model": "jevgate-t0", "questions": {"verdict": {"type": "choice",
                                                           "criteria": {"allow": None, "deny": None, "ask": None}}},
           "state": {"action": {"tool": "Write", "input": {"file_path": "/p/CLAUDE.md", "content": "x"}},
                     "cwd": "/p", "project_dir": "/p"}}
    v = c.post("/v1/systemone", json=req).json()
    assert v["answers"]["verdict"]["choice"] == "ask"
    ids = [x["id"] for x in v["gate"]["questions"]["verdict"]["reasons"]]
    assert ids[-1] == "cause-path" and sum(i.startswith("cause-") for i in ids) == 1
