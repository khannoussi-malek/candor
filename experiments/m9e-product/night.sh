#!/bin/bash
# M9e lane A night runs (user decision I: night runs need no new question). After the M9d soak (night.sh) is done:
#   1. A4 TRY_IT clean run (experiments/m9e-product/tryit.py)   2. A6 shadow replay (experiments/m9d-shadow/replay.py)
# Each waits for a quiet Mac (experiments/m9b-speed/quiet.py) and runs under the run.sh model lock; a refused lock
# (exit 75) is retried every 10 min until 06:00. Progress: experiments/logs/m9e-night.log
cd "$(dirname "$0")/../.." || exit 1
log() { echo "[$(date '+%F %T')] $*"; }
while pgrep -f "m9d-soak/night.sh" >/dev/null; do log "waiting for the M9d soak to finish"; sleep 300; done
end=$(date -j -f "%H:%M" "06:00" +%s)                        # the next 06:00 from now
[ "$end" -gt "$(date +%s)" ] || end=$((end + 86400))
run() {   # name, command...
  local name=$1; shift
  while [ "$(date +%s)" -lt "$end" ]; do
    if .venv/bin/python experiments/m9b-speed/quiet.py --max-wait-min 30; then
      JEV_MODEL_RUN=1 experiments/run.sh "$name" "$@"; rc=$?
      log "$name exit $rc"
      [ "$rc" = 75 ] || return "$rc"
    fi
    sleep 600
  done
  log "$name: no quiet window before 06:00: not run"; return 3
}
run m9e-a4-tryit .venv/bin/python experiments/m9e-product/tryit.py
run m9e-a6-replay .venv/bin/python experiments/m9d-shadow/replay.py
log "night done"
