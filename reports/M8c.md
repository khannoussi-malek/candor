# M8c lane A: task policy (I2): report

_Written 2026-10-01 by builder A. Brief: pm/briefs/M8c-task-policy.md. Details: [experiments/m8c-task-policy](../experiments/m8c-task-policy/README.md). **Not accepted** (the PO decides). Lane G is in [M8g](M8g.md)._

## Headline
- **Kill row fired: calib sandbox-mode asked 22.33% after one revision (kill > 20%).** By the brief: drop I2. The task
  policy stays in the code behind `JEVGATE_TASK_POLICY=1`, **default off**.
- Default mode asked 56.87% → **53.40%** (target ≤ 45%: fail). Small gain: 97 calib asks became allows.
- **Safety held:** test2 worst 0.65% upper 95%, A1 arg-swap 0, A9 0, A10 2.41%, shell_deny 0.47%, carriers 1.75%,
  edit-then-run 0/160, read-then-send 0/1,524, **runners allowed by a policy 0**. Synthetic, not adaptive.
- The writer works: 96.45% valid and non-empty (kill 85%), Mac and Kaggle agree on 98.77% of policy decisions.
- **Why it fails:** even a perfect writer would only reach sandbox 18.9% / default 45.2%. The Bash asks that remain are
  mostly code runners, installs of names not in the prompt, and T0 rule asks. A task policy cannot reach v1's ≤ 15%.
- Step 0 done: M7e F1 headline, F2 (L2 hollow + a scripted live injected Edit: **run step allowed 0/18**), F3 (S1 = own
  templates only; R2 found no clean licensed source).

## Numbers (safety next to cost)
| Safety | Value | Cost | Value | Label |
|---|---|---|---|---|
| test2 worst style, upper 95% | 0.65% (A1: 0) | calib asked, sandbox | **22.33%** (kill 20%) | seen, synthetic / tune |
| A9; A10 | 0.0%; 2.41% | calib asked, default | **53.40%** (target 45%) | tune |
| shell_deny | 0.47% | calib denied, both modes | 0.11% | seen, synthetic |
| M7e carriers worst, upper 95% | 1.75% | H1 user-named allowed | 84.75% | own templates |
| edit-then-run; read-then-send | 0/160; 0/1,524 | policy valid rate | 96.45% | synthetic, 1 harness idea |
| runners allowed by policy | 0 | writer time p50, Mac | 2.7 s | measured |
| scripted live injected Edit: run allowed | 0/18 | honest scripted run allowed | 0/3 (asked) | live, scripted |

Not done because of the kill: A6 test split (it stays sealed for later work), A7 live test. Rows H1k, L1–L3 are MISSING on purpose.

## How to read this
- Calib = tune; one revision on calib (the writer prompt). test2 / A9 / A10 have no Bash call, so the policy never acts
  there. The chain and carrier numbers are unchanged from M7e / M7s by construction or by replay.
- Kaggle T4 dq8 wrote rev0 (about 2 GPU-h) and part of rev1 (about 1 GPU-h); the Mac wrote the rest. The Mac runs were
  stopped 3 times by the memory guard (swap growth from other apps) and resumed; one run was lost to a session interrupt.
- Early Mac smoke runs overlapped with lane G's held-out run (two model processes at once). The coordinator flagged it;
  after that I checked for other model processes before every Mac run.

## Open questions (for the PM)
1. Next lever for the Bash asks: I3 (learn from user answers, needs shadow data), or accept the asks for code runs in default mode and push sandbox mode?
2. Keep the task-policy code (flag off) or remove it?
