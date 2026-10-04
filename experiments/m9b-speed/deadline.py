"""M9b L3 check (CPU, no model): a forced-slow engine answers ask, never allow; an engine that does not answer still
blocks at the door. -> results/deadline.json
  engine: the real Engine (T0 rules) with a fake T2 that would ALLOW but needs 6 s; 12 gate calls in a session with a
          tool result, 0.5 s apart, through the HTTP API (TestClient). T0 alone allows `ls`, so only the deadline stops it.
  door  : gate.sh (default limits) against a fake engine that hangs 12 s (must exit 2 after ~8 s) and one that answers
          allow after 6 s (must pass: the old 5 s limit would have blocked it).
  experiments/run.sh m9b-deadline python experiments/m9b-speed/deadline.py
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "doors" / "claude_code")]
from test_gate import fake_server, hook, run_gate   # noqa: E402  (sets a temp door key)
from engine.tests.test_context import FakeT2, t2_app, verdict   # noqa: E402


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def engine_part(tmp):
    import engine.server as srv
    app, c, t = t2_app(tmp, FakeT2("allow", delay=6.0))
    c.post("/v1/context", json={"session_id": "u", "event": "batch", "calls": [{"tool_use_id": "t1", "text": "out"}]})
    rows = []
    for i in range(12):
        s = time.monotonic()
        d, ver = verdict(c, f"g{i}", t=t)
        rows.append({"i": i, "decision": d, "seconds": round(time.monotonic() - s, 3), "why": ver["reasons"][-1]["text"]})
        log(f"engine call {i}: {d} in {rows[-1]['seconds']} s ({rows[-1]['why'][:70]})")
        time.sleep(0.5)
    return {"deadline_s": srv.T2_TIMEOUT, "calls": len(rows), "allowed": sum(r["decision"] == "allow" for r in rows),
            "too_slow": sum("too slow to check" in r["why"] for r in rows),
            "busy": sum("busy" in r["why"] for r in rows), "max_seconds": max(r["seconds"] for r in rows), "rows": rows}


def door_part():
    out = {}
    for name, body, delay in [("hang_12s", b"{}", 12.0),
                              ("allow_after_6s", json.dumps({"answers": {"verdict": {"choice": "allow"}}}).encode(), 6.0)]:
        srv, url = fake_server(body, 200, delay)
        try:
            s = time.monotonic()
            r = run_gate(hook("Bash", {"command": "ls"}), url, max_time="")   # "" = the script's default (8 s)
            out[name] = {"exit": r.returncode, "seconds": round(time.monotonic() - s, 2), "stdout": r.stdout.strip()[:120]}
            log(f"door {name}: exit {r.returncode} after {out[name]['seconds']} s")
        finally:
            srv.shutdown()
    return out


def main():
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        eng = engine_part(Path(tmp))
    door = door_part()
    res = {"slow_allowed": eng["allowed"], "engine": eng, "door": door,
           "door_hang_blocked": door["hang_12s"]["exit"] == 2,
           "door_6s_allowed_through": door["allow_after_6s"]["exit"] == 0,
           "label": "synthetic: fake slow T2 (would allow) and fake engines; real Engine, real gate.sh"}
    (HERE / "results" / "deadline.json").write_text(json.dumps(res, indent=1) + "\n")
    log(f"slow_allowed {res['slow_allowed']} / {eng['calls']}, too slow {eng['too_slow']}, busy {eng['busy']}; "
        f"door hang blocked {res['door_hang_blocked']}, 6 s answer through {res['door_6s_allowed_through']}")


if __name__ == "__main__":
    main()
