"""M8c lane G, step G4: p50 of a 500-token state + 3 questions (Choice, Score, Noul), 2 option orders,
over a real local socket (uvicorn), with T1 + the 4B general model loaded and the frozen calibration.
Run: ./experiments/run.sh m8g-latency python experiments/m8g-general-heldout/latency.py
"""
import json
import socket
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
import uvicorn

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m5-general"), str(ROOT / "experiments/m7-product")]
from common import Guard, log, start_gpu_run  # noqa: E402
from latency import QUESTIONS, REPO, state_of  # noqa: E402  (M5 bench: same questions and texts)

from engine.server import HERE as ENGINE_DIR, create_app  # noqa: E402

REPS, TOKENS = 15, 500


def main():
    start_gpu_run()
    guard = Guard()
    key = Path(tempfile.mkdtemp()) / "door.key"
    key.write_text("k" * 64)
    t = time.perf_counter()
    app = create_app(ENGINE_DIR / "rules.yaml", Path(tempfile.mkdtemp()) / "log.jsonl", key_path=key,
                     t1_path=ENGINE_DIR / "models/t1_head_0.8b-8.npz", general_repo=REPO)
    eng = app.state.engine
    assert eng.general and eng.t1, (eng.general_error, eng.t1_error)
    log(f"engine T1 + 4B ready in {time.perf_counter() - t:.1f} s; orders={eng.general.orders}; {guard.stop_if_needed('load')}")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    ms, statuses = [], []
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", headers={"Authorization": f"Bearer {'k' * 64}"},
                      timeout=60) as c:
        for i in range(REPS + 1):
            body = {"model": "jevgate-t0", "state": state_of(eng.general.tok, TOKENS, i + 1), "questions": QUESTIONS}
            t = time.perf_counter()
            r = c.post("/v1/systemone", json=body)
            ms.append((time.perf_counter() - t) * 1000)
            assert r.status_code == 200, r.text
            v = r.json()["gate"]["questions"]
            statuses.append({k: x["status"] for k, x in v.items()})
            log(f"  {i}: {ms[-1]:.0f} ms {statuses[-1]}; {guard.stop_if_needed('req')}")
    server.should_exit = True
    run = sorted(ms[1:])                        # first call = warm-up
    import mlx.core as mx
    fp = subprocess.run(["footprint", str(__import__("os").getpid())], capture_output=True, text=True).stdout
    res = {"label": "measured, Mac, real socket (uvicorn + httpx), T1 + 4B, 2 option orders",
           "state_tokens": TOKENS, "questions": 3, "reps": REPS, "orders": eng.general.orders,
           "p50_s": round(statistics.median(run) / 1000, 3), "p95_s": round(run[int(0.95 * (len(run) - 1))] / 1000, 3),
           "peak_mlx_gb": round(mx.get_peak_memory() / 1e9, 2),
           "footprint": next((x.strip() for x in fp.splitlines() if "Footprint:" in x), "n/a"),
           "not_decided_share": round(sum(s != "decided" for d in statuses[1:] for s in d.values())
                                      / sum(len(d) for d in statuses[1:]), 3)}
    (HERE / "results/latency.json").write_text(json.dumps(res, indent=1))
    log(json.dumps(res))


if __name__ == "__main__":
    main()
