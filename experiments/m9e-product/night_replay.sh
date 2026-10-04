#!/bin/bash
# M9e A6 night run (user 2026-10-03: "tonight"). Waits for 23:00, then for a quiet Mac (quiet.py), then resumes the
# shadow replay (replay_all.sh: both modes, done rows skipped, run.sh lock). Repeats until both modes are complete
# or 06:00. Progress: experiments/logs/m9e-night-replay.log
cd "$(dirname "$0")/../.." || exit 1
log() { echo "[$(date '+%F %T')] $*"; }
start=$(date -j -f "%H:%M" "23:00" +%s); end=$(( $(date -j -f "%H:%M" "06:00" +%s) + 86400 ))
[ "$(date +%H)" -lt 6 ] && { start=$(date +%s); end=$(date -j -f "%H:%M" "06:00" +%s); }
complete() { .venv/bin/python -c "import json,sys; d=json.load(open('experiments/m9d-shadow/results/replay.json')); sys.exit(0 if all(d.get(m,{}).get('complete') for m in ('default','sandbox')) else 1)" 2>/dev/null; }
log "waiting until 23:00"
while [ "$(date +%s)" -lt "$start" ]; do sleep 300; done
while [ "$(date +%s)" -lt "$end" ]; do
  complete && { log "both modes complete"; exit 0; }
  if .venv/bin/python experiments/m9b-speed/quiet.py --max-wait-min 30; then
    log "quiet: starting replay_all"; bash experiments/m9e-product/replay_all.sh
  else log "not quiet yet"; fi
  complete || sleep 600
done
complete && log "both modes complete" || log "06:00 reached: replay still incomplete"
