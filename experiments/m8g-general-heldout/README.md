# M8g: general engine on task families it has never seen (M8c lane G, 2026-10-01)

**Goal (brief pm/briefs/M8c-task-policy.md, lane G):** the general engine says
"not decided" honestly on new task families, and Score answers can be "not decided" too.

## Steps and files
- **G1 (CPU)** [engine/general.py](../../engine/general.py) `finalize`: 2 option orders ship (calib `orders: 2`).
  Score no longer flags on "top levels differ" (`flag_disagree: false`); it flags on spread (top p < tau) or,
  if set, on the gap between the two orders' expected levels (`order_gap`). Reason text in
  [engine/server.py](../../engine/server.py) `_general`: "2 option orders agree/disagree"; Score: "2 level orders,
  expected levels differ by x of the scale". 2 new tests in `engine/tests/test_general.py`.
- **G2 (CPU, no model run)** [fit.py](fit.py): M5's raw file already holds both option orders for all 2,400
  items, so no re-reads were needed (no Kaggle run). Picks T, tau and the Score rule on M5's 8 tasks only,
  with leave-one-task-out (LOTO) numbers. Output `results/g2_fit.json`, `results/g2_score_grid.json`.
- **Freeze** `results/freeze.json` (sha256 of `general_calib.json`, `general.py`, `fit.py`, `heldout.py`), written
  before the model read any held-out item.
- **G3 (Mac, 4B)** [heldout.py](heldout.py) `raw` then `score` → `results/raw_heldout.jsonl`, `results/heldout.json`.
- **G4 (Mac)** [latency.py](latency.py) → `results/latency.json`.

## Pre-registered (fixed before G3; in `results/freeze.json`)
- Choice/Noul flag = the 2 orders disagree, or top p < tau. tau rule = M5's (biggest mean decided − flagged
  accuracy with mean flagged share 5–30%).
- Score candidates: "top" (top levels differ), "spread" (top p < tau), "order_gap". Pick = biggest
  median-per-rubric Spearman gap with flagged share 5–30%.
- Held-out metrics: ECE (15 bins, all items); acc_gap and flagged_share = mean over CSQA, WinoGrande, GoEmotions
  (worst also reported); Score = HANNA per-rubric Spearman(expected level, mean of 3 raters) on decided vs
  flagged items (≥ 5 items per side), gap = median − median.

## How to run
```
python experiments/m8g-general-heldout/fit.py --write-calib                                   # G2, CPU, 20 s
./experiments/run.sh m8g-heldout python experiments/m8g-general-heldout/heldout.py raw        # G3, 4B, ~20 min, peak 5.8 GB
python experiments/m8g-general-heldout/heldout.py score                                        # CPU
./experiments/run.sh m8g-latency python experiments/m8g-general-heldout/latency.py             # G4
```
Data: `data/m8g/` (WinoGrande AI2 zip, HANNA CSV; sha256 in `results/families.json`) and the HF cache. Results keep ids only.

## Results
**G2 (M5 tasks, tune):** frozen calib = Choice T 1.22, tau 0.50; Noul T 2.12, tau 0.60; Score T 1.29, rule
"spread" (top p < 0.28), `flag_disagree: false`. On M5 Score the top levels of the 2 orders differ in **86.7%**
of items, so "top levels differ" can't be the flag (share limit 30%). LOTO (honest M5 estimate):
- Noul: flagged 9–25% per task, decided − flagged accuracy +11 to +45 pts.
- Choice: only 2 tasks, so LOTO is weak (MMLU alone flags 34% by order disagreement, no tau fits; tau = 0 fallback).
- Score: LOTO flagged 7% (HelpSteer2) / 4% (SummEval), Spearman gap 0.39 / 0.82 (few flagged items).

**G3 (held-out tasks, possibly seen in pretraining: contamination high for CSQA and WinoGrande, medium GoEmotions;
one scoring, frozen calib sha256 3433febe…):**

| Family | Type | Contamination | Accuracy | ECE | Not decided | Acc decided / flagged |
|---|---|---|---|---|---|---|
| CommonsenseQA (5 options) | Choice | high | 0.787 | 0.076 | 22.3% | 0.884 / 0.448 |
| WinoGrande (2 options, chance 0.5) | Choice | high | 0.640 | 0.106 | **33.7%** | 0.688 / 0.545 |
| GoEmotions recast | Noul | medium | 0.810 | 0.083 | 21.7% | 0.860 / 0.631 |

Mean: not decided 25.9%, gap +27 pts. **Worst family (WinoGrande): not decided 33.7% (over 30%), gap +14.4 pts,
decided ECE 0.151.** Worst all-items ECE 0.106; no family over 0.15.

HANNA Score (300 stories × 6 rubrics, contamination low-medium), **built but weak**: Spearman median **0.265** (M5 was 0.41);
not decided **5.8%** (per rubric 1.7–11.3%); Spearman decided 0.273 vs flagged −0.085, gap **0.358**.

**G4:** 500 tokens + 3 questions, 2 orders, real socket: p50 **1.56 s**, p95 1.68 s; peak MLX 6.2 GB, footprint 7.9 GB.
**Tests:** 1,009 passed, 0 failed (`results/tests_summary.json`).

## Caveats
- WinoGrande alone is over the 30% "not decided" share (33.7%); its decided ECE is 0.151.
- Score flag sits just above the 5% floor (5.8%); flagged sides hold 5–34 items per rubric, so the Spearman gap is noisy.
  Part of the gap is range restriction (flagged = flat answers, expected levels near the middle).
- Contamination: CSQA/WinoGrande (likely seen) are not better calibrated than GoEmotions, so no sign that
  contamination flatters the ECE. GoEmotions negatives are random other emotions (easy); labels are noisy.
- The 4B score rule (top p < 0.28) is tied to 5-level scales; other scale sizes are untested.
- G3 run stopped twice by the memory guard (CRITICAL pressure, then swap +5.2 GB) while the shadow engine
  started and another lane ran a model; resumed with the same frozen code (resumable file, 1,200 unique rows).
