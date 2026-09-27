#!/bin/bash
# M5 raw runs (model): 0.8B then 4B. Resumable (gen.py skips items already saved). Run via experiments/run.sh.
set -e
for m in 0.8b-8 4b-8; do
  python experiments/m5-general/gen.py raw --model $m
  sysctl vm.swapusage
done
