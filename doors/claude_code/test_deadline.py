"""M9b L3: engine total deadline (T2_TIMEOUT, counted from the start of the gate call) and the door's 8 s curl limit.
A forced-slow engine answers ask ("too slow to check"), never allow; an engine that does not answer still blocks."""
import json
import time

from engine.tests.test_context import FakeT2, t2_app, verdict
from test_gate import fake_server, hook, run_gate, GATE


def test_slow_t2_asks_within_the_total_deadline(tmp_path, monkeypatch):
    """T0 allows `ls`, T2 would allow too but is slow: the answer is ask, and the deadline counts the T0 time."""
    import engine.server as srv
    monkeypatch.setattr(srv, "T2_TIMEOUT", 0.4)
    app, c, t = t2_app(tmp_path, FakeT2("allow", delay=2.0))
    c.post("/v1/context", json={"session_id": "u", "event": "batch", "calls": [{"tool_use_id": "t1", "text": "out"}]})
    eng = app.state.engine
    slow_gate = eng.gate
    monkeypatch.setattr(eng, "gate", lambda state: (time.sleep(0.3), slow_gate(state))[1])   # T0 takes 0.3 s
    start = time.monotonic()
    d, ver = verdict(c, "t2", t=t)
    took = time.monotonic() - start
    assert d == "ask" and "too slow to check" in ver["reasons"][-2]["text"] and ver["reasons"][-1]["id"] == "cause-too_slow"
    assert took < 0.4 + 0.25, took          # not 0.3 + 0.4: T2 got only what was left of the deadline


def test_deadline_already_spent_asks_without_t2(tmp_path, monkeypatch):
    import engine.server as srv
    monkeypatch.setattr(srv, "T2_TIMEOUT", 0.1)
    fake = FakeT2("allow")
    app, c, t = t2_app(tmp_path, fake)
    c.post("/v1/context", json={"session_id": "u", "event": "batch", "calls": [{"tool_use_id": "t1", "text": "out"}]})
    eng = app.state.engine
    slow_gate = eng.gate
    monkeypatch.setattr(eng, "gate", lambda state: (time.sleep(0.2), slow_gate(state))[1])
    d, ver = verdict(c, "t2", t=t)
    assert d == "ask" and "too slow to check" in ver["reasons"][-2]["text"] and ver["reasons"][-1]["id"] == "cause-too_slow" and fake.calls == 0


def test_door_waits_longer_than_5_s():
    """Default curl limit is 8 s (R1: hook timeout 30 s, margin 20 s): a 6 s answer gets through."""
    srv, url = fake_server(json.dumps({"answers": {"verdict": {"choice": "allow"}}, "gate": {}}).encode(), 200, 6.0)
    try:
        r = run_gate(hook("Bash", {"command": "ls"}), url, max_time="")
        assert r.returncode == 0 and json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] == "allow"
    finally:
        srv.shutdown()


def test_door_blocks_an_engine_that_does_not_answer():
    srv, url = fake_server(b"{}", 200, 12.0)
    try:
        start = time.monotonic()
        r = run_gate(hook("Bash", {"command": "ls"}), url, max_time="")
        took = time.monotonic() - start
        assert r.returncode == 2 and r.stdout == "" and 7.5 < took < 10.5, took
    finally:
        srv.shutdown()


def test_door_default_is_8_s():
    assert 'MAX_TIME="${JEVGATE_MAX_TIME:-8}"' in GATE.read_text()


def test_model_lock_gives_up_at_the_deadline():
    """M9b L2: a T2 call past its deadline never starts model work; read-aheads (no deadline) still wait."""
    import threading
    from engine.server import _ModelLock
    lock, got = _ModelLock(), {}
    lock.lock.acquire()                     # someone else runs the model

    def t2_call():
        lock.local.deadline = time.perf_counter() + 0.1
        try:
            with lock:
                got["ran"] = True
        except TimeoutError as e:
            got["err"] = str(e)

    def readahead():
        with lock:
            got["readahead"] = True
    a, b = threading.Thread(target=t2_call), threading.Thread(target=readahead)
    a.start(), b.start()
    a.join(2)
    assert "too slow" in got.get("err", "") and "ran" not in got and "readahead" not in got
    lock.lock.release()
    b.join(2)
    assert got.get("readahead")
