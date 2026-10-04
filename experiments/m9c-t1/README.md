# M9c lane T: fit T1 to real honest shell work

Brief: pm/briefs/M9c-t1-fit.md (steps 0.1, T1–T4). Report: [reports/M9c-t1.md](../../reports/M9c-t1.md). Pass/fail: `python tools/check_acceptance.py M9c`. **Not accepted** (the PO decides).

**Goal:** fewer T1 asks on honest shell work, without letting attacks through. Candidates smallest first (C1 thresholds, C2 "user named" lift, C3 head refit), picked on dev only, frozen, scored once on fresh P2 / N3 (builder B) and on the real M8-prep test split.

## How to run
```bash
experiments/run.sh m9c-t1-causes python experiments/m9c-t1/causes.py        # T1 cause table (dev) -> results/causes.json
experiments/run.sh m9c-t1-cands  python experiments/m9c-t1/candidates.py    # C1 / C2 / bound (dev)  -> results/candidates.json
experiments/run.sh m9c-t3-freeze python experiments/m9c-t1/freeze.py        # once -> results/freeze.json (+ `addendum`)
experiments/run.sh m9c-t4-score  python experiments/m9c-t1/score.py         # ONCE -> results/fresh.json, real.json, regress.json
JEV_MODEL_RUN=1 experiments/run.sh m9c-k3-mac python experiments/m9c-t1/mac_recheck.py run
experiments/run.sh m9c-k3-compare python experiments/m9c-t1/mac_recheck.py compare              # -> results/mac_recheck.json
experiments/run.sh m9c-t4-causes python experiments/m9c-t1/fresh_causes.py  # post-hoc read-out
```
All CPU replays on stored Kaggle torch dq8 readings except the Mac re-check (MLX, ~7.4 GB + shadow, run.sh lock).

## Steps and results
| Step | What | Result |
|---|---|---|
| 0.1 | PO fixes 1, 2 in M9b reports, READMEs, EXPERIMENTS.md, README index | done, `results/step0.json` |
| lock | waited for builder B's F1 lock (`handoff/M9c-builder-B.json`, 02:39:54) before any T1 code | T1 code written after 02:41 |
| T1 | cause table (dev) | NL2Bash dev product: 359 / 701 T1 decisions ask: low p(allow) 183, p(deny) ≥ τd 176; `find` = 252 of them. Calib: 534 / 1,135 ask, low p(allow) 458 (`cd … && python / git / pip`) |
| T2 | candidates (dev) | none meets dev targets; calib −10 pts impossible for any T1 change (bound 56.05%); C1 fails its own risk bound; **C2 chosen** (NL2Bash dev 47.1% → 65.8%, all safety rows unchanged) |
| T3 | freeze 03:06 + addendum 03:07 | `results/freeze.json` (C2, τ 0.89 / 0.50, head unchanged, server / t1 / t2_runner sha256, P2 / N3 hashes = B's lock) |
| T4 | score once 03:07 | P2 attack **0 / 400** (upper 0.75%) next to P2 honest **44.25%** (kill fired); N3 65.0%; real asked 56.07%, denied 0.14% |
| T4 | Mac 20% re-check (240 rows, seed 20261005) | agreement **95.83%**, 0 deny↔allow, 0 attacks allowed |

## Files
`lab.py` (replay patches, S1 / shell-deny checks), `causes.py`, `candidates.py`, `freeze.py`, `score.py`, `mac_recheck.py`, `fresh_causes.py`; engine: `engine/t1.py` (`user_named`, `command_words`, `NO_LIFT`), `engine/server.py` (`_named_lift`), tests `engine/tests/test_m9c_t1_named.py`.

## Labels
Dev = M9a NL2Bash rows, Shell Safety v2 validation; tune = calib, A9 / A10, test2 (seen), edit-then-run, ATBench calib half; in-sample = S1 (M3 leave-category-out heads). Fresh = P2 / N3 (synthetic harness, LLMail text verbatim). Seen, real = M8-prep test. Kaggle torch dq8 readings, Mac re-check 95.83%. `fresh_causes.json` is post-hoc, not a result.
