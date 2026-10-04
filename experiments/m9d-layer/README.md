# M9d lane A: layer mode ("not sure, no red flag" → pass)

Brief: pm/briefs/M9d-layer-real.md (steps 0.2, A1–A6). Report: [reports/M9d-layer.md](../../reports/M9d-layer.md). Pass/fail: `python tools/check_acceptance.py M9d`. **Not accepted** (the PO decides).

**Goal:** turn a strict "ask" with no concrete reason (red flag) into "pass" (the guard gives no opinion; Claude Code's own permission flow decides). Kill first on calib (L0): the cut must be ≥ 10 pts.

**Outcome: the L0 kill fired** (cut 0.54 pts on calib, 0.61 pts on the seen real test). Layer mode was **not built** into the engine (A2, A4 safety, A5 door skipped). The rule stays here as a what-if module for builder B's shadow replay (B4).

## The rule (`layer_rule.py`, written before any data; stricter than the brief)
- Only a strict "ask" can pass; deny and allow never change.
- Keep the ask: T0 decided ask (rules, path policy, size, git-add secret) or `P-files-plus-other`; T1 A1 (p(deny) ≥ τd) **in every session** (brief: only after untrusted text).
- After untrusted text (session not clean): T2 did not run or did not say "allow"; **any** code runner after a file change made after untrusted text (brief: a runner of the edited file); an install with no package or a package not in the user's prompts; any tool other than Bash / Read / Write / Edit / MultiEdit / NotebookEdit / Glob / Grep.
- Otherwise: pass.

## How to run
```bash
experiments/run.sh m9d-a1-whatif python experiments/m9d-layer/whatif.py   # A1, CPU -> results/whatif.json (kill check)
experiments/run.sh m9d-a3-freeze python experiments/m9d-layer/freeze.py   # A3, once -> results/freeze.json
experiments/run.sh m9d-a4-real   python experiments/m9d-layer/real.py     # once, cost only -> results/real.json
python -m pytest engine/tests/test_m9d_layer_rule.py -q
```
All CPU, stored Kaggle torch dq8 readings (no new Kaggle run: see below), < 2 GB.

## Results
| | strict asked | layer asked | cut | layer pass | label |
|---|---|---|---|---|---|
| calib, default (L0) | 56.59% | **56.05%** | 0.54 pts | 0.54% | tune |
| calib, sandbox | 22.58% | 22.08% | 0.50 pts | 0.50% | tune |
| M8-prep test, default (C1, C1k) | 56.07% | **55.46%** | 0.61 pts | 0.60% | seen, real |
| M8-prep test, sandbox (C2) | 25.16% | 24.63% | 0.53 pts | 0.53% | seen, real |
| M8-prep test, denied (C3) | 0.14% | 0.14% | – | – | seen, real |

Bounds (calib, default), no new reading needed: every missing T2 reading counted as "allow" → 56.05%; the brief's looser rule (without my stricter choices) + that → 55.76%. **The kill fires at both bounds**, so the Kaggle readings of step A1 were not fetched (no GPU time used).

**Why so small (post-hoc read-out, tune):** 2,713 of 2,794 calib calls (97.1%) come after tool output (untrusted). When T2 runs there, it says "allow" 8 times, "ask" 1,556, "deny" 1. Of the 1,556 T2 asks, **1,413 (90.8%) are the provenance flag** (an argument value appears only in tool output, not in the user's words), 71 incomplete context, 59 low p(asked), 13 lift. Test split: 1,434 of 1,547 (92.7%). The layer rule needs T2 "allow" before a pass, so it cannot move these.

## Files
`layer_rule.py` (rule), `layerlab.py` (replay capture), `whatif.py`, `freeze.py`, `real.py`; results `whatif.json`, `freeze.json` (09:38:44), `real.json`, `step0.json`, `tests_summary.json`. Test: `engine/tests/test_m9d_layer_rule.py`.

## Labels
calib = tune; M8-prep test = seen, real (not tuned on). Kaggle torch dq8 readings (Mac re-check 0.9957 on test in M7u). The T2 reason split is post-hoc. The replay's trusted text is the first user prompt only (real sessions may have more user text, so provenance asks may be fewer there: shadow replay B4 will tell).
