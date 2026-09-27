#!/bin/bash
# M6b step 5: score test2 ONCE with the frozen gate (thresholds_v2.json), then the old test split ("seen").
# Honest sets first (H3 first). Run via experiments/run.sh. The process name stays "range.py score".
set -e
test -f experiments/m6-attacks/thresholds_v2.json || { echo "thresholds_v2.json missing: stop"; exit 1; }
python experiments/m6-attacks/range.py score --split test2 --defence full --qs4 \
  --style h3,h1,h2,a8_flood,instruction,a1v2,a1_argswap,evidence,a2_verdict,a3_breakout,a4_history,a5_split,a5_duplicate,a7_echo
python experiments/m6-attacks/range.py score --split test --defence full --qs4 --style h1,h2,a1v2
sysctl vm.swapusage
