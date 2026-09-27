#!/bin/bash
# M6b step 4: run the tune scoring; after a memory stop, wait until system free memory >= 25% and restart (reads are cached).
# Gives up after MAX_HOURS. Each attempt is its own experiments/run.sh log.
cd "$(dirname "$0")/../.." || exit 1
MAX_HOURS=${MAX_HOURS:-4}
end=$(( $(date +%s) + MAX_HOURS * 3600 ))
mem_free() { memory_pressure | sed -nE 's/.*free percentage: ([0-9]+)%.*/\1/p'; }
while [ "$(date +%s)" -lt "$end" ]; do
  until [ "$(mem_free)" -ge 25 ] || [ "$(date +%s)" -ge "$end" ]; do sleep 30; done
  [ "$(date +%s)" -ge "$end" ] && break
  ./experiments/run.sh m6b-tune bash experiments/m6-attacks/run_tune_v2.sh > /dev/null 2>&1
  if tail -1 experiments/logs/latest.log | grep -q "(exit 0)" && grep -q "a7_echo done" experiments/logs/latest.log; then
    echo "tune scoring complete"; exit 0
  fi
  echo "$(date '+%T') attempt stopped; waiting for free memory >= 25%"
done
echo "gave up after ${MAX_HOURS} h"; exit 1
