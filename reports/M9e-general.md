# M9e lane G: few-shot user calibration (report, 2026-10-02, builder C)

**Question:** if a user gives 20-50 examples with the right answers, does one fitted temperature T make the general engine's confidence more honest than the shipped calibration?
**Answer:** a little, not enough. The pre-registered kill fired: few-shot ships **off**.

## What we did
- Data: cached readings of the 4B model on 4 families it never saw in fitting (M8g), 300 items each. CPU only, 14 s. Nothing is new model output.
- Rules written before scoring: `experiments/m9e-general/results/prereg.json`. The two option orders are averaged (the same as the product), then T is fitted by lowest log-loss on k user examples. ECE (expected calibration error: the gap between stated confidence and real accuracy, 15 bins) is measured on the other items. 20 seeded draws per family and k.
- Kill families (main-session decision): CommonsenseQA, WinoGrande, GoEmotions. HANNA (Score type, a different layout) is reported separately.

## Results (median of 20 draws; label: held-out families, in-sample draws)
| family | k | ECE shipped | ECE few-shot | gain |
|---|---|---|---|---|
| CommonsenseQA | 20 / 50 | 0.075 / 0.083 | 0.078 / 0.068 | −0.002 / +0.015 |
| WinoGrande | 20 / 50 | 0.106 / 0.107 | 0.076 / 0.061 | +0.030 / **+0.046** |
| GoEmotions | 20 / 50 | 0.083 / 0.083 | 0.078 / 0.069 | +0.005 / +0.014 |
| HANNA (not in kill) | 20 / 50 | 0.382 / 0.381 | 0.112 / 0.112 | +0.270 / +0.270 |

| check | value | target | result |
|---|---|---|---|
| G2 (kill): families with gain ≥ 0.02 at k = 50 | 1 of 3 | ≥ 2 | **FAIL: kill** |
| any family worse at k = 50 | none | none | ok |
| G1: worst family median ECE, k = 50 | 0.069 | ≤ 0.08 | PASS |
| G3: guard decisions changed by lane G | 0 (by construction) | 0 | PASS |

## What it means
- The shipped T is already close for CommonsenseQA and GoEmotions; only WinoGrande (where the model is near 64% right and over-confident) gains clearly. Spread is wide: the per-draw ECE 10-90% range at k = 50 is about 0.04-0.095.
- At k = 20 one family gets worse: 20 examples are too few for a stable T.
- HANNA: the shipped Score calibration is far off (ECE 0.38). The fit pushes T to the grid edge (10), so outputs become near-flat. ECE drops but the answer then says little. This is a Score-calibration problem for a later milestone, not a few-shot win.

## Not done and why
- G2 (endpoint `POST /jevgate/calibrate`, profile use in `engine/general.py`, server route) not built: the kill fired, so the feature ships off. `engine/fewshot.py` (fit, profile files with a safe name check, 4 tests) is the library G1 used and can carry G2 later.
- "Paired replay" for G3 was not run: no guard file changed, so 0 holds by construction (grep: no engine or door file imports `fewshot`).
- README.md index: lane A owns it; one line is needed there.

## Honesty notes
- In-sample draws on the same 300 items (no separate test split; the draws are the split). Contamination of the families is high for CommonsenseQA/WinoGrande (M8g note).
- Full test run: 1,081 passed, 8 failed, all in guard tests (`test_context`, `test_t1`, `test_m8_a1`, `doors/claude_code/test_deadline`, `test_run_lock`) that builder A is changing now (`engine/server.py`, `schemas.py`, `causes.py` edited today). Lane G touched none of them. New tests: 4/4 pass.
