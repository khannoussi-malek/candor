# experiments/

Every run goes through `experiments/run.sh <name> <command...>` (live log in `experiments/logs/`, `latest.log` points at the newest).

## One big model run at a time (M9a step 0.5)
- Start every run that loads a big model (4B, or 0.8B + 4B) with `JEV_MODEL_RUN=1 experiments/run.sh <name> <cmd>`.
- `run.sh` then takes `experiments/logs/.model.lock`. A second model run is **refused** (exit 75) with the name and pid of the run that holds it.
- The lock is freed when the run ends (also on Ctrl-C / TERM, after the command stops). A lock whose process is gone is stale and is taken over.
- Exception (user, 2026-10-01): the small always-on shadow engine (`doors/claude_code/shadow.py serve`) is not a model run.
- Test: `doors/claude_code/test_run_lock.py`.
