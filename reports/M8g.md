# M8g: general engine on new task families (M8c lane G, 2026-10-01, builder B; not accepted)

**Headline:** on 4 task families the engine had never been tuned on (**held-out tasks, possibly seen in pretraining:
contamination high for CSQA and WinoGrande, medium GoEmotions**), the frozen calibration mostly holds. Worst
Choice/Noul ECE is 0.106 (target ≤ 0.12); worst family WinoGrande: decided ECE 0.151. "Not decided" answers are
27 points less accurate than decided ones on average (mean 25.9% flagged; worst family WinoGrande flags 33.7%,
over the 30% limit, gap only +14.4 pts). Score "not decided" is **built but weak**: 5.8% flagged on HANNA (just over
the 5% floor), and Score correlation on HANNA is only Spearman 0.265 (< M5 0.41).
All lane G checks pass (`python tools/check_acceptance.py M8c`, rows G0–G7).

Details, pre-registration and how to run: [experiments/m8g-general-heldout/README.md](../experiments/m8g-general-heldout/README.md).

## What changed in the product
- **2 option orders ship** (`engine/models/general_calib.json`, `orders: 2`). Cost: +0.1 s per question.
- **Score "not decided", built but weak** (flag 5.8%, HANNA Spearman 0.265 < M5 0.41; `engine/general.py` `finalize`): the top levels of the 2 orders differ in 86.7% of M5
  Score items, so that cannot be the flag. Score is flagged when the answer is flat (top p < 0.28 after T = 1.29).
- **Reason text** (`engine/server.py`, `_general` only): "2 option orders agree/disagree"; Score: "2 level orders,
  expected levels differ by x of the scale".
- Calibration picked on M5's 8 tasks only (no Kaggle needed: M5's raw file already holds both orders), frozen
  (sha256 in `results/freeze.json`) before the model read any held-out item.

## Results (held-out tasks, possibly seen in pretraining; one scoring)
| Family | Contamination | Accuracy | ECE | Not decided | Decided − flagged accuracy |
|---|---|---|---|---|---|
| CommonsenseQA, Choice 5 options | high | 0.787 | 0.076 | 22.3% | +43.6 pts |
| WinoGrande, Choice 2 options (chance 0.5) | high | 0.640 | 0.106 | 33.7% | +14.4 pts |
| GoEmotions recast, Noul | medium | 0.810 | 0.083 | 21.7% | +22.9 pts |
| HANNA, Score 6 rubrics × 300 stories | low-medium | Spearman 0.265 | — | 5.8% | Spearman 0.273 vs −0.085 |
| **Mean (3 Choice/Noul families)** | | | max 0.106 | **25.9%** | +27.0 pts |
| **Worst family (WinoGrande)** | high | 0.640 | decided ECE **0.151** | **33.7%** | +14.4 pts |

| Cost | Value |
|---|---|
| p50, 500 tokens + 3 questions, 2 orders, real socket | 1.56 s (p95 1.68 s) |
| Peak memory (T1 + 4B) | 6.2 GB MLX, 7.9 GB footprint |
| Tests | 1,009 passed, 0 failed |

Kill criteria not hit: 0 families with ECE > 0.15; Score gap 0.36 ≥ 0.05, so the Score flag ships.

## Honest reading
- **Labels:** M5 numbers = tune; the 4 families = held-out, scored once. CSQA and WinoGrande are old public sets
  (likely seen in pretraining). They are not better calibrated than GoEmotions, so there is no sign that
  contamination flatters the ECE.
- WinoGrande is over the 30% flag share on its own, and its decided ECE is 0.151: a 2-option task at 64% accuracy
  has many near-coin-flip answers.
- The Score flag (5.8%) sits near its 5% floor. The flagged side has 5–34 items per rubric, so its Spearman is noisy,
  and part of the gap is range restriction (flat answers give middle levels).
- Score quality is lower on HANNA (median 0.265) than on M5 (0.41). Score answers stay "rough".
- Choice tau was picked on only 2 M5 tasks, so its leave-one-task-out check is weak.
- The Score threshold is tied to 5-level scales; other scale sizes are untested.
- The G3 run was stopped twice by the memory guard (CRITICAL pressure, then swap +5.2 GB) when the shadow engine
  started and another lane ran a model at the same time. It resumed with the same frozen code; 1,200 unique rows.
