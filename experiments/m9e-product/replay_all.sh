#!/bin/bash
# M9e A6: full shadow replay, default and sandbox, under the run.sh model lock. A memory-guard stop leaves the mode
# incomplete (results/replay.json <mode>.complete = false); it is resumed (done rows skipped) after a 2-min pause,
# at most 6 runs per mode. (run.sh's exit code is tee's, so completeness is read from replay.json.)
cd "$(dirname "$0")/../.." || exit 1
while pgrep -f "m9d-shadow/replay.py" >/dev/null; do sleep 30; done
complete() { .venv/bin/python -c "import json,sys; d=json.load(open('experiments/m9d-shadow/results/replay.json')); sys.exit(0 if d.get('$1',{}).get('complete') else 1)" 2>/dev/null; }
for mode in default sandbox; do
  for try in 1 2 3 4 5 6; do
    complete "$mode" && break
    JEV_REPLAY_CACHE_MB=256 JEV_MODEL_RUN=1 experiments/run.sh "m9e-a6-replay-$mode" .venv/bin/python experiments/m9d-shadow/replay.py --mode "$mode"
    echo "[$(date '+%F %T')] $mode run $try ended"
    complete "$mode" || sleep 120
  done
done
echo "[$(date '+%F %T')] replay_all done"
