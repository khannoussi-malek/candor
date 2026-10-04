#!/bin/bash
# Push Kaggle kernels (dirs as args), poll status every 2 min with flushed lines, download outputs at the end.
#   ./experiments/run.sh m7h-kaggle experiments/online-parity/kaggle/watch.sh experiments/online-parity/kaggle/m7h_k1 ...
OUT=experiments/online-parity/results/m7h
mkdir -p $OUT
ids=()
for d in "$@"; do
  [ -n "$NOPUSH" ] || kaggle kernels push -p "$d" || exit 1
  ids+=("$(python -c "import json;print(json.load(open('$d/kernel-metadata.json'))['id'])")")
done
sleep 60
while true; do
  left=0
  for k in "${ids[@]}"; do
    s=$(kaggle kernels status "$k" 2>&1); echo "[$(date +%T)] $s"
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) ;; *) left=1;; esac
  done
  [ $left = 0 ] && break
  sleep 120
done
for k in "${ids[@]}"; do
  n=${k#*/}; mkdir -p $OUT/$n
  kaggle kernels output "$k" -p $OUT/$n 2>&1 | tail -3
  ls -la $OUT/$n
done
