#!/bin/bash
# M9b Mac window 1 (L1): wait for a quiet Mac, then the 15-min soak-rate split and the 15-min serial split.
# Run: JEV_MODEL_RUN=1 experiments/run.sh m9b-L1 bash experiments/m9b-speed/window_l1.sh
set -e
cd "$(dirname "$0")/../.."
export M9B_HOLDS_LOCK=1
python experiments/m9b-speed/quiet.py --max-wait-min 120
python experiments/m9b-speed/split.py --minutes 15 --mode soak
python experiments/m9b-speed/quiet.py --max-wait-min 60
python experiments/m9b-speed/split.py --minutes 15 --mode serial
python experiments/m9b-speed/split.py --summarise
