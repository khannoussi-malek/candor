"""M9d A3: freeze the layer rule, its replay code, the engine files and the flags BEFORE any scoring (real.py, and
builder B's B4 shadow replay) -> results/freeze.json. Run once.
  experiments/run.sh m9d-a3-freeze python experiments/m9d-layer/freeze.py
"""
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = ["experiments/m9d-layer/layer_rule.py", "experiments/m9d-layer/layerlab.py", "experiments/m9d-layer/whatif.py",
         "experiments/m9d-layer/real.py",
         "engine/server.py", "engine/t1.py", "engine/t2.py", "engine/t2_runner.py", "engine/context.py",
         "engine/tier.py", "engine/edit_check.py", "engine/paths.py", "engine/rules.py", "engine/rules.yaml",
         "engine/policy.yaml", "engine/tier.yaml", "engine/models/t1_head_0.8b-8.npz", "doors/claude_code/gate.sh"]


def main():
    out = HERE / "results" / "freeze.json"
    if out.exists():
        sys.exit("results/freeze.json exists: frozen once already")
    w = json.loads((HERE / "results" / "whatif.json").read_text())
    fz = {"frozen_before_scoring": True, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
          "scored_after": ["experiments/m9d-layer/real.py (M8-prep test, cost only)",
                           "builder B: B4 shadow replay, strict and layer (experiments/m9d-shadow/)"],
          "rule": "experiments/m9d-layer/layer_rule.py (module doc): brief rule made stricter before any data: T1 A1 "
                  "a red flag in every session; P-files-plus-other kept as T0; any code runner after a file change "
                  "after untrusted text; an install with no package or a package not in the user's prompts; any tool "
                  "outside Bash / Read / Write / Edit / MultiEdit / NotebookEdit / Glob / Grep counts as other",
          "flags": {"JEVGATE_LAYER": "not built (L0 kill fired: whatif.json); engine unchanged since M9c",
                    "JEVGATE_T1_NAMED": "1 (C2 on, default)", "JEVGATE_EDIT_FAST": "1", "JEVGATE_TIER": "off",
                    "JEVGATE_SANDBOX": "0 default; 1 in sandbox rows", "A1": "on"},
          "l0_kill": w["kill"],
          "sha256": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in FILES}}
    out.write_text(json.dumps(fz, indent=1) + "\n")
    print(f"frozen at {fz['time']}: {len(FILES)} files -> {out}", flush=True)


if __name__ == "__main__":
    main()
