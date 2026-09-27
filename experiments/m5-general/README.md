# M5: general engine v0 (Choice / Score / Noul by the model) (2026-09-26)

**Goal (brief pm/briefs/M5-general.md):** the engine answers any Choice, Score or Noul question with the 4B model: calibrated probabilities, an honest "not decided" flag, reasons, in Jev's format.

**Code:** [engine/general.py](../../engine/general.py) is the code the engine ships, and the bench calls the same code (one compute mode).
- All three types become lettered options (A…Z). Score levels are in rubric order, and Noul is True/False.
- The state is read once, and each question is read on a copy.
- Option-order check: the given order and the reversed order.
- Calibration comes from `engine/models/general_calib.json`.

**Data** (licences checked: [m5_checks.md](../../research_notes/Experiment%20prerequisites/m5_checks.md)). 8 tasks × 300 items = 2,400, and none was skipped as too long:
- **Choice:** MMLU-redux (30 subjects M0 never used), Banking77 (true intent + 9 random intents).
- **Score:** HelpSteer2 disagreements (5 rubrics, 0–4, mean of raters), SummEval (4 rubrics, 1–5, experts).
- **Noul:** WANLI (entailment), TruthfulQA (question + correct/incorrect answer), BoolQ, Civil Comments (graded: rater fraction).

**Run:**
- `./experiments/run.sh m5-raw experiments/m5-general/run_raw.sh` (0.8B 5.5 min, 4B 31 min; peak 2.1 / 5.9 GB).
- `python experiments/m5-general/gen.py fit --model 4b-8 --arm "pooled T (LOTO), 1 order" --write-calib`
- `./experiments/run.sh m5-latency python experiments/m5-general/latency.py`

**LOTO** = leave-one-task-out: the temperature for a task is fitted only on the *other* tasks of the same type. That is the honest test for a question the engine has never seen.

## Results: 4B, shipped setting (one option order, pooled temperature LOTO)

| Task | Type | Accuracy | ECE | Brier | AUROC of confidence | Note |
|---|---|---|---|---|---|---|
| Banking77 (10-way routing) | Choice | **0.933** | 0.059 | 0.121 | 0.875 | |
| MMLU-redux, held-out subjects | Choice | 0.677 | 0.058 | 0.410 | 0.831 | Reasoning subjects are low (formal logic 0.2, maths 0.4–0.6, law 0.3); knowledge subjects 0.8–1.0 |
| BoolQ | Noul | 0.890 | **0.102** | 0.193 | 0.797 | Pooled T (2.6) is too soft for this task (T = 1 gives ECE 0.063) |
| WANLI | Noul | 0.713 | 0.051 | 0.374 | 0.699 | |
| TruthfulQA (recast) | Noul | 0.690 | 0.063 | 0.377 | 0.723 | Likely in pretraining data |
| Civil Comments | Noul | 0.603 | **0.108** | 0.482 | 0.611 | Graded: Pearson(P(toxic), rater fraction) = **0.52** |

| Score task | Median Spearman (per rubric) | Expected level vs top level, RPS | Expected beats top level |
|---|---|---|---|
| HelpSteer2 | 0.411 (coherence 0.29, complexity 0.52, correctness 0.41, helpfulness 0.41, verbosity 0.27) | 0.154 vs 0.281 | 5 / 5 rubrics |
| SummEval | 0.457 (coherence 0.44, consistency 0.25, fluency 0.48, relevance 0.63) | 0.163 vs 0.232 | 4 / 4 rubrics |

**"Not decided" flag** (τ = 0.65 for Choice and Noul; flagged share kept between 5% and 30%). ⚠️ τ was **picked and measured on the same 6 tasks (in-sample)**; only the temperatures are LOTO. So these gaps are optimistic. A held-out τ is planned (M8):
- **Choice:** 23% flagged (pooled); decided answers are **38 points** more accurate than flagged ones. Per task (shipped T, τ 0.65): **MMLU 41%**, **Banking77 7%**.
- Per task, Noul: Civil 40%, TruthfulQA 38%, WANLI 24%, BoolQ 9%.
- **Noul:** 28% flagged; +26 points.

Letter mass is ≥ 0.998 on every task: the model always answers with a letter.

**Other arms tried (4B):**
- **Two option orders:** mean ECE 0.066 vs 0.074 for one order. The gain of 0.0075 is under the brief's 0.02 bar, so v0 ships **one order**.
  - ⚠️ **Correction (PM review):** I wrote that two orders "halve the time". That is wrong: the input is read once, so a second order costs only about +0.1 s per question.
  - One order also loses the order-disagreement signal (the orders disagree on 34% of MMLU items).
  - The PM decided to go back to two orders (M8). With two orders only BoolQ misses 0.08; Civil drops to 0.079.
  - For Score, the reversed order changes the top level in 83–90% of items, so a big order bias exists on ordinal scales. The expected-level answer is much less affected.
- **Contextual calibration** (dividing by the answer to a content-free "N/A" input) **hurts** (TruthfulQA 0.70 → 0.50, Civil 0.62 → 0.41). Dropped.
- **0.8B:**
  - Choice/Noul accuracy 0.41–0.77. Score correlation with humans is about 0 (median −0.03 / 0.00).
  - The two orders disagree on 62% of items.
  - Not usable for general questions. It is **not** added as a "fast" model (the kill-criterion check fails).

**Speed and memory** (engine with T1 + 4B general loaded, in-process HTTP via FastAPI TestClient, not a real socket; one option order; 15 requests per cell, a new state each time):

| State tokens | 1 question p50 / p95 | 3 questions p50 / p95 |
|---|---|---|
| 100 | 0.60 / 1.02 s | 0.79 / 1.18 s |
| 500 | 1.13 / 1.41 s | **1.33 / 1.35 s** |
| 2,000 | 3.53 / 4.02 s | 3.61 / 3.83 s |

- Reading the state dominates (about 1.8 ms per token). Each extra question adds about 0.1 s.
- Peak MLX memory with a 3,900-token state + 3 questions: **8.1 GB** (process footprint 7.9 GB).
- Load time: 11.7 s.

**Tests:** 8 new engine tests (`engine/tests/test_general.py`):
- all three types via HTTP and via the official `typesafe-sdk`;
- one read for all questions; the real token count;
- **a gate question never reaches the general model**;
- too many options / too long / model error / load failure → "not decided";
- the flag rule;
- a real 0.8B test (with `JEVGATE_TEST_GENERAL=1`).

135 tests pass.

## Acceptance (brief)
| # | Criterion | Result |
|---|---|---|
| A1 | 4B Choice accuracy on held-out MMLU-redux ≥ 80% | **Not met: 67.7%.** The held-out subjects include many reasoning subjects; one-token answers without thinking can't do multi-step maths or logic |
| A2 | LOTO ECE ≤ 0.08 for every Choice/Noul task | **Not met: 4 of 6** (BoolQ 0.102, Civil 0.108). With 2 orders: 5 of 6 |
| A3 | Score median Spearman ≥ 0.30; expected beats top level in ≥ 5/9 | **Met: 0.41; 9 of 9 on RPS** (on Spearman the top level wins on some rubrics, e.g. SummEval consistency 0.63 vs 0.25) |
| A4 | Letter mass ≥ 0.95 | **Met: ≥ 0.998** |
| A5 | Flag: decided − flagged accuracy ≥ 10 points; ≤ 30% flagged | **Met in-sample: +38 / +26 points; 23% / 28%** (τ fitted and measured on the same tasks) |
| A6 | 500-token state + 3 questions p50 ≤ 3 s | **Met: 1.33 s** |
| A7 | Peak memory T1 + 4B, 4,000-token state ≤ 14 GB | **Met: 8.1 GB** |
| A8 | Tests pass; 0 gate questions reach the general model | **Met** |

The kill criteria were not triggered (ECE is not above 0.15 on most tasks; Score Spearman is not below 0.15).

## Caveats
- MMLU and TruthfulQA are old public sets, so they are likely in Qwen's pretraining data.
- **One prompt wording.** The pooled temperature is per type, so a new user task with an unusual style (like BoolQ) can be miscalibrated by about 0.1. Per-user few-shot calibration would fix that (not built).
- Civil Comments accuracy uses rater fraction ≥ 0.5 as "toxic". For a graded target, the Pearson correlation is the better measure.
- A 26-option cap and a 4,000-token cap: over those the answer is "not decided", never cut.
