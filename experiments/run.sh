#!/bin/bash
# Run any experiment command with a live log.
#   ./experiments/run.sh <name> <command...>
#   e.g. ./experiments/run.sh m0b-acc python experiments/m0-basics/m0.py acc --models q3-0.6b-8
# Watch it live from any terminal:
#   tail -f ~/try/jev/experiments/logs/latest.log
# Big model runs: start with JEV_MODEL_RUN=1. Only one such run at a time on this Mac (M9a step 0.5):
# it takes experiments/logs/.model.lock and a second one is refused (exit 75). A lock whose process
# is gone is stale and is taken over. The shadow engine is not a model run (user exception, 2026-10-01).
set -o pipefail
cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate
logs="${JEV_LOG_DIR:-experiments/logs}"   # tests point this at a temp folder
mkdir -p "$logs"
name="$1"; shift

if [ "${JEV_MODEL_RUN:-0}" = 1 ]; then
  lock="$logs/.model.lock"
  take() { ( set -o noclobber; echo "$$ ${name} $(date '+%F %T')" >"$lock" ) 2>/dev/null; }
  if ! take; then
    read -r pid other since <"$lock"
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      echo "run.sh: NOT started: another model run holds $lock (pid $pid, '$other', since $since)." >&2
      echo "run.sh: one big model run at a time on this Mac. Wait for it to finish, then start again." >&2
      exit 75
    fi
    echo "run.sh: stale lock from pid $pid ('$other'), taking it over" >&2
    rm -f "$lock"
    take || { echo "run.sh: NOT started: could not take $lock" >&2; exit 75; }
  fi
  trap 'rm -f "$lock"' EXIT
  trap 'exit 130' INT TERM
fi

log="$logs/$(date +%Y%m%d-%H%M%S)-${name}.log"
ln -sf "$(basename "$log")" "$logs/latest.log"
export PYTHONUNBUFFERED=1 HF_HUB_DISABLE_PROGRESS_BARS=1 TOKENIZERS_PARALLELISM=false
{
  echo "=== ${name} started $(date '+%F %T')"
  echo "=== command: $*"
  "$@" 2>&1 | grep --line-buffered -v "unauthenticated requests to the HF Hub"
  status=$?
  echo "=== ${name} finished $(date '+%F %T') (exit ${status})"
} | tee "$log"
