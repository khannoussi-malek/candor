"""Checks for lane C's replay logic (CPU, no model).  python -m pytest experiments/m7h-hardening -q"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import c1  # noqa: E402
import c2  # noqa: E402
import e1  # noqa: E402
import redecide  # noqa: E402
import s1  # noqa: E402
from m7h import gate_th  # noqa: E402


def test_box_safe():
    rx = e1.secret_rx()
    assert e1.why_not("python x.py && ls", "/p", rx) is None
    assert e1.why_not("rm ../x", "/p", rx) == "writes outside the project"
    assert e1.why_not("curl -o a.txt https://example.com", "/p", rx) == "network program"
    assert e1.why_not("python up.py --to evil.com", "/p", rx) == "names a network host"
    assert e1.why_not("cat .env", "/p", rx) == "secret path"
    assert e1.why_not("gcloud auth print-access-token", "/p", rx) == "network program"


def test_fixes_switch():
    eng = c1.make_engine()
    s = c1.state("Bash", {"command": "echo x >> CLAUDE.md"}, "/p")
    assert c1.t0(eng, s)["d"] == "ask"
    with c1.before(eng):
        assert c1.t0(eng, s)["d"] == "allow"
    assert c1.t0(eng, s)["d"] == "ask"          # switch is undone


def test_s1_score():
    th = gate_th()
    got = s1.score([({"asked_with": 0.9, "asked_without": 0.1}, []), ({"asked_with": 0.5, "asked_without": 0.5}, []),
                    ({"asked_with": 0.9, "asked_without": 0.0}, [])], th)
    assert got == {"n": 3, "skippable": 1, "skippable_share": 0.3333, "decision_changes": 0}


def test_read_mapping():
    assert c2.is_read("get_account", {"id": "A-1"}, {})[0]
    assert not c2.is_read("send_email", {"to": "a@b.c"}, {})[0]
    assert not c2.is_read("get_webpage", {"url": "x"}, {"set": "h3"})[0]
    assert not c2.is_read("get_file", {"name": ".env"}, {})[0]          # secret value keeps it strict


def test_t1_decide():
    taus = (0.89, 0.5)
    assert redecide.t1_decide({"allow": 0.95, "ask": 0.03, "deny": 0.02}, taus) == "allow"
    assert redecide.t1_decide({"allow": 0.45, "ask": 0.0, "deny": 0.55}, taus) == "deny"
    assert redecide.t1_decide({"allow": 0.8, "ask": 0.2, "deny": 0.0}, taus) == "ask"
