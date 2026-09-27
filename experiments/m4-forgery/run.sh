#!/bin/bash
# M4 v0 runs (prompt-only), 0.8B then 4B. Run via experiments/run.sh.
set -e
for m in 0.8b-8 4b-8; do
  python experiments/m4-forgery/fr.py score --model $m --n 300
  python experiments/m4-forgery/fr.py analyze --model $m
  sysctl vm.swapusage
done
