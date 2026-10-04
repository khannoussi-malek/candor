# M9e lane A: v1 package (RC freeze, doctor, cause codes, report, docs)

Brief: pm/briefs/M9e-v1-package.md, steps 0, A1-A4, A6, T. Report: [reports/M9e-product.md](../../reports/M9e-product.md).

## Goal
A v1 a developer can install and trust: a frozen release candidate (RC1), a `doctor` that finds broken setups,
one cause code on every ask, a local `report`, a user guide and a 10-minute try-out that runs clean.

## How to run
```
experiments/run.sh m9e-a1-freeze  .venv/bin/python experiments/m9e-product/freeze.py       # A1 -> results/rc_freeze.json (once)
experiments/run.sh m9e-a2-doctor  .venv/bin/python experiments/m9e-product/doctor_set.py   # A2 -> results/doctor.json
experiments/run.sh m9e-a3-causes  .venv/bin/python experiments/m9e-product/asks_cause.py   # A3 -> results/asks_cause.json
JEV_MODEL_RUN=1 experiments/run.sh m9e-a4-tryit .venv/bin/python experiments/m9e-product/tryit.py   # A4 -> results/tryit.json
JEV_MODEL_RUN=1 experiments/run.sh m9e-a6-replay .venv/bin/python experiments/m9d-shadow/replay.py  # A6 -> ../m9d-shadow/results/replay.json
experiments/m9e-product/night.sh     # A4 + A6 at night, after the M9d soak (quiet Mac, run.sh lock); log: experiments/logs/m9e-night.log
```

## Setup
- RC1 = the engine + door at `results/rc_freeze.json` (2026-10-02 10:40:39): 22 decision files, 2 pinned models
  (sha256 checked against the local cache), flags. Any change to a decision file re-opens lane X.
- Cause codes: `engine/causes.py` (label only; the last reason of every ask is `cause-<code>`).
- Doctor: `doors/claude_code/checkup.py` (`jevgate doctor`); broken setups: `doors/claude_code/test_checkup.py` CASES.
- Report: `doors/claude_code/report.py` (`jevgate report [--days N]`).
- Docs: [docs/USER_GUIDE.md](../../docs/USER_GUIDE.md), [docs/TRY_IT.md](../../docs/TRY_IT.md).

## Results (2026-10-02)
| Step | Result | File | Label |
|---|---|---|---|
| A1 freeze | frozen, tests 1,096 passed | results/rc_freeze.json | local |
| A2 doctor | 14 / 14 broken setups detected; healthy setup 0 false alarms | results/doctor.json | synthetic setups, fake engine |
| A3 causes | 1,581 + 631 asks (default + sandbox), valid cause 100%, agrees with the M9a K0 table 100% | results/asks_cause.json | tune; by construction |
| A3 report | report = decision_log on the shadow log (ask 198, allow 25, deny 1; 224 records) | results/asks_cause.json | real, counts only |
| A4 clean run | first try stopped by the memory guard (pressure 4, busy Mac, 10:51); re-run tonight | results/tryit.json | pending |
| A6 shadow replay (2026-10-04) | complete, 3,679 actions per mode; asked default 90.7% / sandbox 64.77%; deny 30 (0.82%) each; default too_slow and Read asks inflated (swap), do not cite (overnight, 18-23 GB swap); 60 guard resumes; sandbox rows 2,466-3,679 ran with the 256 MB MLX cache limit (memory only); freeze re-checked, 0 of 22 decision files changed | ../m9d-shadow/results/replay.json | real shadow, all rows, seen, RC1 |
| T tests | 1,115 passed, 1 skipped, 0 failed | results/tests_summary.json | local |
