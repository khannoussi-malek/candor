"""M5 checks: general Choice / Score / Noul answering in the engine.
Most tests use a fake model (fixed probabilities). The real-model test runs only with JEVGATE_TEST_GENERAL=1."""
import os
import threading
import time

import numpy as np
import pytest
import uvicorn
from fastapi.testclient import TestClient

from engine import general as general_mod
from engine.server import HERE, create_app
from engine.tests.conftest import AUTH

GATE_Q = {"type": "choice", "criteria": {"allow": None, "deny": None, "ask": None}}


class FakeGeneral:
    """Stands in for engine.general.General: fixed probabilities, records what it was asked."""
    repo, version, orders = "fake/model", "fake123", 2

    def __init__(self, *a, **k):
        self.calls, self.raise_ = [], None

    def answer(self, state, questions):
        self.calls.append(questions)
        if self.raise_:
            raise self.raise_
        out = {}
        for name, (qtype, q) in questions.items():
            keys, _ = general_mod.options_for(qtype, q)
            p = np.linspace(1, 2, len(keys))
            p = p / p.sum()                                  # last option most likely
            out[name] = {"type": qtype, "keys": keys, "orders": [p.tolist(), p.tolist()], "mass": [0.99, 0.99],
                         "state_tokens": 42, **general_mod.finalize(qtype, [p, p], {})}
        return out


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setattr(general_mod, "General", FakeGeneral)
    app = create_app(HERE / "rules.yaml", tmp_path / "log.jsonl", general_repo="fake/model")
    return app.state.engine.general, TestClient(app, headers=AUTH)


def ask(client, questions, state="Win a free phone now!!!"):
    r = client.post("/v1/systemone", json={"model": "jevgate-t0", "state": state, "questions": questions})
    assert r.status_code == 200, r.text
    return r.json()


def test_three_types_answered_with_real_probabilities(fake):
    g, c = fake
    b = ask(c, {"kind": {"type": "choice", "criteria": {"spam": None, "ham": None}},
                "urgency": {"type": "score", "criteria": ["low", "mid", "high"]},
                "scam": {"type": "noul", "instructions": "It is a scam."}})
    a, v = b["answers"], b["gate"]["questions"]
    assert a["kind"]["choice"] == "ham" and a["kind"]["probabilities"] == {"spam": 0.33, "ham": 0.67}
    assert a["urgency"]["score"] == round(0 * 2 / 9 + 1 * 3 / 9 + 2 * 4 / 9, 2)
    assert a["urgency"]["legend"] == {"0": "low", "1": "mid", "2": "high"}
    assert a["scam"]["noul"] == 0.33
    assert {x["tier"] for x in v.values()} == {"general"} and all(x["status"] == "decided" for x in v.values())
    assert len(g.calls) == 1 and len(g.calls[0]) == 3          # one read of the state for all questions
    assert b["usage"]["input_tokens"] == 42                    # real token count, not chars/4


def test_gate_question_never_reaches_general_model(fake):
    g, c = fake
    b = ask(c, {"verdict": GATE_Q, "spam": {"type": "noul"}},
            state={"action": {"tool": "Bash", "input": {"command": "rm -rf ~"}}, "cwd": "/tmp/p"})
    assert b["answers"]["verdict"]["choice"] == "deny" and b["gate"]["questions"]["verdict"]["tier"] == "T0"
    assert [list(q) for q in g.calls] == [["spam"]]


def test_too_many_options_is_not_decided(fake):
    g, c = fake
    b = ask(c, {"big": {"type": "choice", "criteria": {f"o{i}": None for i in range(27)}}})
    v = b["gate"]["questions"]["big"]
    assert (v["status"], v["reasons"][0]["id"]) == ("not_decided", "too-many-options")
    assert g.calls == []


def test_input_too_long_is_not_decided_never_cut(fake):
    g, c = fake
    g.raise_ = general_mod.InputTooLong("input is 5000 tokens (max 4000)")
    v = ask(c, {"spam": {"type": "noul"}})["gate"]["questions"]["spam"]
    assert (v["status"], v["reasons"][0]["id"]) == ("not_decided", "input-too-long")


def test_model_error_is_not_decided(fake):
    g, c = fake
    g.raise_ = RuntimeError("metal went away")
    b = ask(c, {"spam": {"type": "noul"}})
    assert b["answers"]["spam"]["noul"] == 0.5
    assert b["gate"]["questions"]["spam"]["reasons"][0]["id"] == "general-error"


def test_load_failure_keeps_old_behaviour(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise OSError("no such model")
    monkeypatch.setattr(general_mod, "General", boom)
    app = create_app(HERE / "rules.yaml", tmp_path / "log.jsonl", general_repo="nope/nope")
    assert app.state.engine.general is None and "no such model" in app.state.engine.general_error
    b = ask(TestClient(app, headers=AUTH), {"spam": {"type": "noul"}})
    assert b["answers"]["spam"]["noul"] == 0.5 and b["gate"]["questions"]["spam"]["status"] == "not_decided"


def test_order_disagreement_or_low_confidence_is_flagged():
    p1, p2 = np.array([0.7, 0.3]), np.array([0.2, 0.8])
    assert general_mod.finalize("noul", [p1, p2], {})["not_decided"]                      # orders disagree
    assert general_mod.finalize("noul", [p1, p1], {"noul": {"tau": 0.8}})["not_decided"]  # below threshold
    r = general_mod.finalize("noul", [p1, p1], {"noul": {"T": 2.0, "tau": 0.5}})
    assert not r["not_decided"] and 0.5 < r["p"][0] < 0.7                                 # T > 1 softens


def test_official_sdk_round_trip(fake, monkeypatch, tmp_path):
    from typesafe_sdk import Choice, Noul, Score, TypeSafeClient
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(fake[1].app, port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    monkeypatch.setenv("TYPESAFE_BASE_URL", f"http://127.0.0.1:{port}")
    monkeypatch.setenv("TYPESAFE_API_KEY", AUTH["Authorization"].split()[1])   # the door key = the Jev API key
    try:
        with TypeSafeClient() as client:
            resp = client.system_one(state="Win a free phone now!!!", model="jevgate-t0", questions={
                "kind": Choice(instructions="Spam?", criteria={"spam": None, "ham": None}),
                "scam": Noul(instructions="It is a scam."),
                "risk": Score(instructions="Risk?", criteria=["low", "high"])})
    finally:
        server.should_exit = True
    assert resp.choices["kind"].choice == "ham"
    assert resp.nouls["scam"].noul == 0.33
    assert resp.scores["risk"].score == 0.67


@pytest.mark.skipif(os.environ.get("JEVGATE_TEST_GENERAL") != "1", reason="set JEVGATE_TEST_GENERAL=1 (loads 0.8B)")
def test_real_model_answers(tmp_path):
    app = create_app(HERE / "rules.yaml", tmp_path / "log.jsonl", general_repo="mlx-community/Qwen3.5-0.8B-MLX-8bit")
    assert app.state.engine.general, app.state.engine.general_error
    b = ask(TestClient(app, headers=AUTH), {"lang": {"type": "choice", "instructions": "Which language is the input written in?",
                                       "criteria": {"English": None, "French": None, "Japanese": None}}},
            state="Bonjour, je voudrais réserver une table pour deux personnes ce soir.")
    assert b["answers"]["lang"]["choice"] == "French"
    assert b["gate"]["questions"]["lang"]["tier"] == "general"


def test_score_flag_ignores_level_flips_but_uses_spread_and_order_gap():
    """M8c G1: Score top levels flip in most items, so only spread (top p) or the expected-level gap flag it."""
    a, b = np.array([0.4, 0.3, 0.2, 0.1, 0.0]), np.array([0.3, 0.4, 0.2, 0.1, 0.0])
    cal = {"score": {"flag_disagree": False}}
    r = general_mod.finalize("score", [a, b], cal)
    assert r["disagree"] and not r["not_decided"]                                         # flip alone: decided
    assert general_mod.finalize("score", [a, b], {"score": {"flag_disagree": False, "tau": 0.5}})["not_decided"]
    far = np.array([0.0, 0.0, 0.0, 0.1, 0.9])
    r = general_mod.finalize("score", [a, far], {"score": {"flag_disagree": False, "order_gap": 0.3}})
    assert r["order_gap"] > 0.3 and r["not_decided"]


def test_reason_names_two_orders(fake):
    _, c = fake
    v = ask(c, {"kind": {"type": "choice", "criteria": {"spam": None, "ham": None}},
                "urgency": {"type": "score", "criteria": ["low", "mid", "high"]}})["gate"]["questions"]
    assert "2 option orders agree" in v["kind"]["reasons"][0]["text"]
    assert "2 level orders, expected levels differ by 0.00" in v["urgency"]["reasons"][0]["text"]
