"""M9c W4: the M9b 60-min soak (experiments/m9b-speed/soak.py -> M9a driver: same rows, seed 9, rate, door, 2 planned
kills, memory guard), with the frozen M9c engine (big-action bound + C2). Results in experiments/m9c-speed/results/.
  JEV_MODEL_RUN=1 M9B_HOLDS_LOCK=1 experiments/run.sh m9c-soak bash -c "python experiments/m9b-speed/quiet.py --max-wait-min 120 &&
      python experiments/m9c-speed/soak.py --minutes 60"
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m9b_soak", HERE.parents[1] / "experiments" / "m9b-speed" / "soak.py")
m9b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m9b)
m9b.soak.RES = HERE / "results"

if __name__ == "__main__":
    if "--shares-only" not in sys.argv:
        m9b.soak.main()
    name = "soak_smoke" if "--smoke" in sys.argv else "soak"
    m9b.add_shares(name)
    out = HERE / "results" / f"{name}.json"
    res = json.loads(out.read_text())
    res["code"] = ("M9c: M9b timing + big Edit / Write / MultiEdit read by T2 as head + tail (2,300 chars), allow "
                   "only with the M7e check clean; T1 'user named' lift (C2) on")
    out.write_text(json.dumps(res, indent=1) + "\n")
