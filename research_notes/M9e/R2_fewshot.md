# M9e R2: few-shot calibration (checked 2026-10-02)

## Summary
The file exists and holds per-item option probabilities for 4 families (300 items each, 1,200 lines). Temperature scaling has a proper source (Guo et al. 2017). Caution: every item has 2 option orders, and the two orders can disagree; the "final" probability must be defined by the builder (e.g. mean of the two orders). Labels (`gold`) exist for all items.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| raw_heldout.jsonl exists, 1,200 lines, 926,861 bytes | VERIFIED | experiments/m8g-general-heldout/results/raw_heldout.jsonl (local, 2026-10-02) | |
| Families: csqa 300, winogrande 300, goemotions 300, hanna 300 | VERIFIED | local count | brief says "3 families": there are 4; builder must say which 3 count (hanna is different, see below) |
| Per-item probabilities per option, 2 orders + mass | VERIFIED | same file, key `q.q.orders` (csqa 5 options, winogrande 2, goemotions type "noul" 2 values) | |
| hanna has 6 sub-scores (Coherence, Complexity, Empathy, Engagement, Relevance, Surprise), each type "score" with 5 probs | VERIFIED | same file | key layout differs (no `q.q`); `gold` field exists but is single: check what it maps to before use |
| Every line has `gold` | VERIFIED | local scan: fields family, id, gold, state_tokens, q, ms | |
| Temperature scaling: single parameter, fitted on held-out data, does not change argmax | VERIFIED | https://arxiv.org/abs/1706.04599 (Guo, Pleiss, Sun, Weinberger, ICML 2017) | also scikit-learn docs, see research_notes/Open source Jev alternatives/calibration_and_training.md |
| Fit from k = 20-50 examples | UNCLEAR | none | the papers use thousands; 1 parameter with 20-50 points is noisy: this is our experiment (G1), not a cited result |
| Isotonic needs about > 1,000 samples | VERIFIED (prior note) | scikit-learn, in reports/Open source Jev alternatives.md:28 | so do temperature only |

## What it means
- G1 can run on CPU from the cache, no model needed.
- Fix before fitting: (a) how the 2 orders combine; (b) how hanna's 6 scores map to `gold`; (c) the "3 families" = which. Ask PM only if hanna is unclear.
- Expect noise at k = 20; use 20 seeded draws (as planned) and report the median and spread.
- Confirming experiment: G1 `fewshot.json`; kill rule is already in the brief.
