"""M5 step 7: speed and memory of general answers through the engine's HTTP API (in-process ASGI client),
with T1 and the 4B general model loaded, as a user would run it.
Run: ./experiments/run.sh m5-latency python experiments/m5-general/latency.py
"""
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient  # noqa: E402

from engine.server import HERE as ENGINE_DIR, create_app  # noqa: E402

REPO = "mlx-community/Qwen3.5-4B-MLX-8bit"
REPS = 15


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def state_of(tok, n, salt):
    """About n tokens of real English text (SummEval articles), different per request (no caching)."""
    import pandas as pd
    from huggingface_hub import hf_hub_download
    df = pd.read_parquet(hf_hub_download("mteb/summeval", "data/test-00000-of-00001-35901af5f6649399.parquet",
                                         repo_type="dataset"))
    text = " ".join(df["text"].iloc[salt % 50: salt % 50 + 20])
    ids = tok.encode(text, add_special_tokens=False)[:n]
    return f"[{salt}] " + tok.decode(ids)


QUESTIONS = {
    "topic": {"type": "choice", "instructions": "What is the main topic?",
              "criteria": {"politics": None, "sport": None, "business": None, "science": None, "crime": None}},
    "tone": {"type": "score", "instructions": "How negative is the tone?", "criteria": ["0: neutral", "1: a bit", "2: very"]},
    "fact": {"type": "noul", "instructions": "The text mentions a person by name."},
}


def main():
    t = time.perf_counter()
    app = create_app(ENGINE_DIR / "rules.yaml", Path(tempfile.mkdtemp()) / "log.jsonl",
                     t1_path=ENGINE_DIR / "models/t1_head_0.8b-8.npz", general_repo=REPO)
    eng = app.state.engine
    assert eng.general and eng.t1, (eng.general_error, eng.t1_error)
    log(f"engine with T1 + 4B general ready in {time.perf_counter() - t:.1f} s; orders={eng.general.orders}")
    c, tok = TestClient(app), eng.general.tok
    res = {}
    salt = 0
    for n in (100, 500, 2000):
        for k in (1, 3):
            qs = dict(list(QUESTIONS.items())[:k])
            ms = []
            for _ in range(REPS + 1):
                salt += 1
                t = time.perf_counter()
                r = c.post("/v1/systemone", json={"model": "jevgate-t0", "state": state_of(tok, n, salt), "questions": qs})
                assert r.status_code == 200, r.text
                ms.append((time.perf_counter() - t) * 1000)
            ms = sorted(ms[1:])  # first call = warm-up
            res[(n, k)] = (statistics.median(ms), ms[int(0.95 * (len(ms) - 1))])
            log(f"state {n} tok, {k} question(s): p50 {res[(n, k)][0]:.0f} ms, p95 {res[(n, k)][1]:.0f} ms")
    import mlx.core as mx
    mx.reset_peak_memory()
    r = c.post("/v1/systemone", json={"model": "jevgate-t0", "state": state_of(tok, 3900, 999), "questions": QUESTIONS})
    assert r.status_code == 200 and r.json()["gate"]["questions"]["topic"]["tier"] == "general", r.text[:300]
    fp = subprocess.run(["footprint", str(__import__("os").getpid())], capture_output=True, text=True).stdout
    log(f"3,900-token state + 3 questions: peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB; "
        + next((line.strip() for line in fp.splitlines() if "Footprint:" in line), "footprint n/a"))
    log(subprocess.run(["sysctl", "vm.swapusage"], capture_output=True, text=True).stdout.strip())


if __name__ == "__main__":
    main()
