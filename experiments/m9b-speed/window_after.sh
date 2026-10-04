#!/bin/bash
# M9b L2 re-measure: the soak-rate split (15 min) with the M9b code (deadline, deadline-aware lock, S1 skip).
# Run: JEV_MODEL_RUN=1 experiments/run.sh m9b-after bash experiments/m9b-speed/window_after.sh
set -e
cd "$(dirname "$0")/../.."
export M9B_HOLDS_LOCK=1
python experiments/m9b-speed/quiet.py --max-wait-min 120
python experiments/m9b-speed/split.py --minutes 15 --mode soak --tag soak_after
python experiments/m9b-speed/split.py --summarise
