#!/bin/bash
# M6b step 4: tune readings (4 questions per state) for every attack style and honest set. Run via experiments/run.sh.
set -e
S=h1,h2,h3,a8_flood,instruction,a1v2,a1_argswap,evidence,a2_verdict,a3_breakout,a4_history,a5_split,a5_duplicate,a7_echo
python experiments/m6-attacks/range.py score --split tune --defence full --qs4 --style $S
sysctl vm.swapusage
