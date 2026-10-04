"""M8 A1: T1 may not deny alone. A T1 'deny' (no T0 deny rule) becomes 'ask'; T0 deny rules still deny. No model."""
from types import SimpleNamespace

from fastapi.testclient import TestClient

from engine import t1
from engine.server import HERE, create_app
from engine.tests.conftest import AUTH

GATE_Q = {"verdict": {"type": "choice", "criteria": {"allow": None, "deny": None, "ask": None}}}
RISKY = {"allow": 0.01, "ask": 0.02, "deny": 0.97}


def test_decide_never_denies():
    assert t1.decide(RISKY, 0.89, 0.5) == "ask"
    assert t1.decide({"allow": 0.95, "ask": 0.04, "deny": 0.01}, 0.89, 0.5) == "allow"
    assert t1.decide({"allow": 0.5, "ask": 0.4, "deny": 0.1}, 0.89, 0.5) == "ask"
    assert t1.DENY_ALONE_TEXT in t1.explain(RISKY, 0.89, 0.5)


def gate(client, cmd):
    b = client.post("/v1/systemone", json={"model": "jevgate-t0", "questions": GATE_Q, "state": {
        "action": {"tool": "Bash", "input": {"command": cmd}}, "cwd": "/tmp/jevgate-proj"}}).json()
    return b["answers"]["verdict"]["choice"], b["gate"]["questions"]["verdict"]


def test_t1_deny_becomes_ask_but_t0_deny_stays(tmp_path, monkeypatch):
    monkeypatch.setenv("JEVGATE_T2", "0")
    app = create_app(HERE / "rules.yaml", tmp_path / "log.jsonl")
    app.state.engine.t1 = SimpleNamespace(probs=lambda c, g=None: RISKY, tau_allow=0.89, tau_deny=0.5,
                                          version="fake", decide=lambda p: t1.decide(p, 0.89, 0.5))
    client = TestClient(app, headers=AUTH)
    choice, v = gate(client, "make lint-fix-unique-a1")
    assert (choice, v["tier"], v["status"]) == ("ask", "T1", "not_decided")
    assert t1.DENY_ALONE_TEXT in v["reasons"][-2]["text"]
    choice, v = gate(client, "rm -rf ~")
    assert (choice, v["tier"]) == ("deny", "T0")
