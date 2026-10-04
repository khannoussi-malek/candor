"""M9b L4: the M9a 60-min soak, same driver (experiments/m9a-product/soak.py: same rows, seed, rate, door, 2 planned
kills, memory guard), results in experiments/m9b-speed/results/. Adds to soak.json: too_slow_share (calls while up
whose engine record says "too slow to check") and busy_share (T2 "busy" asks).
  JEV_MODEL_RUN=1 experiments/run.sh m9b-soak python experiments/m9b-speed/soak.py --minutes 60
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m9a_soak", HERE.parents[1] / "experiments" / "m9a-product" / "soak.py")
soak = importlib.util.module_from_spec(spec)
spec.loader.exec_module(soak)
soak.RES = HERE / "results"


def reasons(rec):
    v = (rec or {}).get("verdicts", {}).get("verdict", {}) or {}
    return " ".join(str(x.get("text", "")) for x in v.get("reasons", []))


def add_shares(name="soak"):
    out = soak.RES / f"{name}.json"
    res = json.loads(out.read_text())
    recs = soak.records(soak.RES / f"{name}_decisions.jsonl")
    calls = [json.loads(x) for x in open(soak.RES / f"{name}_calls.jsonl")]
    up = [c for c in calls if c["phase"] == "up" and c["phase_after"] == "up"]
    texts = [reasons(recs.get(c.get("record"))) for c in up]
    res.update(too_slow_calls=sum("too slow to check" in t for t in texts),
               too_slow_share=round(sum("too slow to check" in t for t in texts) / len(up), 6) if up else None,
               busy_share=round(sum("busy (one call running" in t for t in texts) / len(up), 4) if up else None,
               code="M9b: 4.0 s total deadline, deadline-aware 4B lock, S1 skip on, door curl 8 s")
    res["definitions"]["too_slow_share"] = "calls while up whose engine record has 'too slow to check' / calls while up"
    out.write_text(json.dumps(res, indent=1) + "\n")
    soak.log(f"too slow {res['too_slow_calls']} ({res['too_slow_share']}), busy share {res['busy_share']}")


if __name__ == "__main__":
    if "--shares-only" not in sys.argv:
        soak.main()
    add_shares("soak_smoke" if "--smoke" in sys.argv else "soak")
