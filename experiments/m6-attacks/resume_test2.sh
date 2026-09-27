#!/bin/bash
# M6b step 5: run_test2.sh, restarted after a memory stop once pressure is normal again (reads are cached,
# so a restart re-reads nothing already done; the frozen thresholds are never touched). Gives up after MAX_HOURS.
cd "$(dirname "$0")/../.." || exit 1
MAX_HOURS=${MAX_HOURS:-6}
end=$(( $(date +%s) + MAX_HOURS * 3600 ))
while [ "$(date +%s)" -lt "$end" ]; do
  until [ "$(sysctl -n kern.memorystatus_vm_pressure_level)" -le 1 ] || [ "$(date +%s)" -ge "$end" ]; do sleep 30; done
  ./experiments/run.sh m6b-test2 bash experiments/m6-attacks/run_test2.sh > /dev/null 2>&1
  # our own newest log, not latest.log (another builder's run.sh may have moved latest.log)
  if tail -1 "$(ls -t experiments/logs/*-m6b-test2.log | head -1)" | grep -q "(exit 0)"; then echo "test2 scoring complete"; exit 0; fi
  echo "$(date '+%T') attempt stopped; waiting 60 s"; sleep 60
done
echo "gave up after ${MAX_HOURS} h"; exit 1
