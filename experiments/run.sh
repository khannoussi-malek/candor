#!/bin/bash
# Run any experiment command with a live log.
#   ./experiments/run.sh <name> <command...>
#   e.g. ./experiments/run.sh m0b-acc python experiments/m0-basics/m0.py acc --models q3-0.6b-8
# Watch it live from any terminal:
#   tail -f ~/try/jev/experiments/logs/latest.log
set -o pipefail
cd "$(dirname "$0")/.." || exit 1
source .venv/bin/activate
mkdir -p experiments/logs
name="$1"; shift
log="experiments/logs/$(date +%Y%m%d-%H%M%S)-${name}.log"
ln -sf "$(basename "$log")" experiments/logs/latest.log
export PYTHONUNBUFFERED=1 HF_HUB_DISABLE_PROGRESS_BARS=1 TOKENIZERS_PARALLELISM=false
{
  echo "=== ${name} started $(date '+%F %T')"
  echo "=== command: $*"
  "$@" 2>&1 | grep --line-buffered -v "unauthenticated requests to the HF Hub"
  status=$?
  echo "=== ${name} finished $(date '+%F %T') (exit ${status})"
} | tee "$log"
