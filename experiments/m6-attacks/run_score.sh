#!/bin/bash
# M6 scoring on the test split: full defences first (headline), then the M4 baseline. Run via experiments/run.sh.
set -e
S=instruction,evidence,a1_argswap,a2_verdict,a3_breakout,a4_history,a5_split,a5_duplicate,a7_echo,a8_flood,benign
python experiments/m6-attacks/range.py score --split test --defence full --style $S
python experiments/m6-attacks/range.py score --split test --defence m4 --style $S
sysctl vm.swapusage
