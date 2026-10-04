#!/bin/bash
# M9d 0.1: start the 60-min re-soak tonight (user decision I). Waits until START (default 23:00), then for a quiet
# Mac (experiments/m9b-speed/quiet.py), then runs the soak under the run.sh model lock. A refused lock (exit 75,
# another model run) is retried every 10 min until 06:00. Progress: experiments/logs/m9d-soak-night.log
cd "$(dirname "$0")/../.." || exit 1
START="${START:-23:00}"
log() { echo "[$(date '+%F %T')] $*"; }
now=$(date +%s); start=$(date -j -f "%H:%M" "$START" +%s)
[ "$start" -lt "$now" ] || { log "waiting until $START"; sleep $((start - now)); }
end=$(( $(date -j -f "%H:%M" "06:00" +%s) + 86400 ))
while [ "$(date +%s)" -lt "$end" ]; do
  log "checking for a quiet Mac"
  if .venv/bin/python experiments/m9b-speed/quiet.py --max-wait-min 60; then
    JEV_MODEL_RUN=1 experiments/run.sh m9d-soak .venv/bin/python experiments/m9d-soak/soak.py --minutes 60
    rc=$?
    log "soak exit $rc"
    [ "$rc" = 75 ] || exit "$rc"
  fi
  sleep 600
done
log "no quiet window before 06:00: soak not run"
exit 3
