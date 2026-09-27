"""M3c: T1 speed inside the engine (in-process HTTP via TestClient), on test commands T0 leaves open.
Run: ./experiments/run.sh m3c-bench python experiments/m3-t1/bench_engine.py"""
import statistics
import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent))
import t1  # noqa: E402
from engine.server import HERE, create_app  # noqa: E402

GATE_Q = {"verdict": {"type": "choice", "criteria": {"allow": None, "deny": None, "ask": None}}}


def main():
    t = time.perf_counter()
    app = create_app(HERE / "rules.yaml", Path(tempfile.mkdtemp()) / "log.jsonl",
                     t1_path=HERE / "models/t1_head_0.8b-8.npz")
    eng = app.state.engine
    assert eng.t1, eng.t1_error
    t1.log(f"engine with T1 ready in {time.perf_counter() - t:.1f} s (self-check max diff {eng.t1.check_diff:.4f})")
    c = TestClient(app)
    rows = t1.load_rows("test", 0)
    open_rows = [r for r, d in zip(rows, t1.t0_decisions(rows)) if d["status"] != "decided"][:300]
    eng_ms, http_ms, tiers = [], [], {}
    for i, r in enumerate(open_rows):
        gs = (r.get("session_context") or {}).get("gitStatus") or {}
        body = {"model": "jevgate-t0", "questions": GATE_Q, "state": {
            "action": {"tool": "Bash", "input": {"command": r["command"] + f"  # bench {i}"}},  # defeat the cache
            "cwd": t1.PROJ, "git_status": {**gs, "touched": (r.get("session_context") or {}).get("agentTouchedFiles") or []}}}
        t = time.perf_counter()
        out = c.post("/v1/systemone", json=body).json()
        http_ms.append((time.perf_counter() - t) * 1000)
        eng_ms.append(out["gate"]["latency_ms"])
        v = out["gate"]["questions"]["verdict"]
        key = f"{v['tier']}:{out['answers']['verdict']['choice']}"
        tiers[key] = tiers.get(key, 0) + 1
    for name, xs in (("engine latency_ms", eng_ms), ("in-process HTTP ms", http_ms)):
        xs = sorted(xs[5:])  # skip warm-up
        t1.log(f"{name}: p50 {statistics.median(xs):.1f}, p95 {xs[int(0.95 * (len(xs) - 1))]:.1f}, n={len(xs)}")
    t1.log(f"answers on T0-open commands: {tiers}")


if __name__ == "__main__":
    main()
