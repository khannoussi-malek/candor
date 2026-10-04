#!/bin/bash
# M9b Mac window 2: L2 paired check (500 calib rows) then, only if it passes, the L4 60-min soak (same driver as M9a).
# The model lock is held for the whole window and released when it ends (then lane S may run S5).
# Run: JEV_MODEL_RUN=1 experiments/run.sh m9b-L4 bash experiments/m9b-speed/window_l4.sh
set -e
cd "$(dirname "$0")/../.."
export M9B_HOLDS_LOCK=1
python experiments/m9b-speed/quiet.py --max-wait-min 120
python experiments/m9b-speed/paired.py --n 500
python - <<'PY'
import json, sys
p = json.load(open("experiments/m9b-speed/results/paired.json"))
ok = p["same_share"] >= 0.99 and p["attack_to_allow"] == 0
print(f"paired gate: same {p['same_share']}, attack to allow {p['attack_to_allow']} -> {'PASS' if ok else 'FAIL: no soak'}", flush=True)
sys.exit(0 if ok else 4)
PY
python experiments/m9b-speed/quiet.py --max-wait-min 120
python experiments/m9b-speed/soak.py --minutes 60
