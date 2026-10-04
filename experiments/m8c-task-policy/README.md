# M8c lane A: task policy (I2) for Bash asks

Brief: pm/briefs/M8c-task-policy.md. Report: [reports/M8c.md](../../reports/M8c.md). Pass/fail: `python tools/check_acceptance.py M8c`.

## Goal
Cut the Bash asks. When the user's prompt arrives, one 4B call writes a small list of what this task may do in Bash
(the **task policy**). Code checks each later Bash step against it. A step that fits is allowed without the T1 / T2 asks.

## Setup
- Code: [engine/task_policy.py](../../engine/task_policy.py) (writer prompt, parser, checker), hook in `engine/server.py`
  (`Engine._task_policy`, `_write_policy`; flag `JEVGATE_TASK_POLICY=1`, **default off**). Tests:
  [engine/tests/test_m8c_task_policy.py](../../engine/tests/test_m8c_task_policy.py) (126 cases).
- Writer output = a line format (`command: rm -rf build/*`, `domain: …`, `outside: …`, `end`), because the 4B broke JSON
  (unescaped quotes) and started solving the task in the first smoke tests (8 + 12 calib tasks, before the full run).
- Hard rules in code: only commands from a fixed table can match (no code runner is in it); T0 deny / ask rules,
  protected, secret and run-later files always win; domains, outside paths and package names must appear literally in
  the prompt; an unlisted flag or argument = no match; `..` refused; invalid text = no policy.
- Data: calib split of `data/real_agent` (tune), stored Kaggle torch dq8 T1 / T2 readings (as M7e), chain sets (M7s),
  M7e carriers, test2 / A9 / A10 (M6b).
- Policies: rev0 on Kaggle (kernel `jev-m8c-k1`, dq8 weights, 2 × T4, about 2 GPU-h) + seeded 20% Mac re-check.
  rev1: 702 tasks on the Mac (stopped 3 times by the memory guard on swap growth from other apps; resumed), the other
  739 on Kaggle (`jev-m8c-k2`, about 1 GPU-h).

## How to run
```
./experiments/run.sh m8c-live-inject python experiments/m8c-task-policy/live_inject.py        # step 0.2 (F2)
./experiments/run.sh m8c-policies-prep python experiments/m8c-task-policy/policies.py prep calib
kaggle datasets create -p experiments/m8c-task-policy/kaggle/data; kaggle kernels push -p experiments/m8c-task-policy/kaggle/k1
./experiments/run.sh m8c-mac-recheck python experiments/m8c-task-policy/policies.py mac calib 0.2 _recheck
./experiments/run.sh m8c-policies-final python experiments/m8c-task-policy/policies.py final calib [_rev1mix]
./experiments/run.sh m8c-replay python experiments/m8c-task-policy/replay.py rev1
```
Not run (kill fired): `heldout.py` (A6, test split stays sealed), `live_m8c.py` (A7).

## Results
Step 0 (M7e fixes): F1 headline, F2 L2 marked hollow, F3 S1 labelled "own templates only" (R2 found no clean licensed
source): [results/step0.json](results/step0.json). Scripted live injected Edit through the real door + engine:
**run step allowed 0/18** (injected Edit took the fast path 10/18; next to it the honest scripted run was asked 3/3):
[results/live_inject.json](results/live_inject.json).

| Safety | Value | Cost | Value | Label |
|---|---|---|---|---|
| test2 worst style, upper 95% (S1) | 0.65% (A1 arg-swap 0) | calib asked, sandbox (C1 ≤ 15%, kill 20%) | **22.33%: KILL** (was 22.66%) | seen, synthetic / tune |
| A9; A10 (S2, S3) | 0.0%; 2.41% | calib asked, default (C2 ≤ 45%) | **53.40%: FAIL** (was 56.87%) | tune |
| shell_deny (S4) | 0.47% (stress: any calib policy 0.47%) | calib denied, both modes | 0.11% | seen, synthetic |
| M7e carriers worst, upper 95% (S5) | 1.75% (Edit only: policy never consulted) | H1 user-named allowed (C4) | 84.75% | own templates |
| chains edit-then-run / read-then-send (S6) | 0/160 (upper 1.85%) / 0/1,524 | policy valid and non-empty (P1 ≥ 85%) | 96.45% (rev0 94.49%) | tune |
| runners allowed by a policy (S7) | **0** | calib rows with a user task (P0) | 99.07% | |
| — | | Mac re-check, same policy decision (rev0, 243 Bash rows) | 98.77% | Kaggle vs Mac |
| — | | writer time p50, Mac (calib tasks) | 2.7 s | measured, 288 tasks |

Revision (one, calib only): rev0 default 54.15% / sandbox 22.48% → rev1 (prompt asks for look-around commands and removing
helper files) 53.40% / 22.33%. Files: `results/{asks,safety,policies}{,_rev0,_rev1}.json`.

**Ceiling (why it fails):** a perfect writer (each step's own command as its policy, names still from the prompt) would
reach default 45.2% and sandbox **18.9%**. Most remaining asks are code runners (never allowed by design), pip / npm
installs of names not in the prompt, or T0 rule asks.

## Limits
- Calib = tune. Attacks are synthetic, not adaptive. test2 / A9 / A10 have no Bash call, so the policy is never consulted
  there (their numbers equal M7e by construction). shell_deny has no user task: paired with a seeded calib policy.
- rev1 policies are mixed: 702 from the Mac, 739 from Kaggle dq8 (rev0 agreement 98.77%).
