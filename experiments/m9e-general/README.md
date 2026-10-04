# M9e lane G: few-shot user calibration (G1, CPU)

**Goal:** can 20 or 50 user examples fix the general engine's confidence (one temperature T) better than the shipped calibration?
**Setup:** cached 4B readings of the 4 held-out families (`experiments/m8g-general-heldout/results/raw_heldout.jsonl`, 300 items each). No model run. Rules fixed before scoring: [results/prereg.json](results/prereg.json) (orders combined by mean, as `engine.general.finalize`; NLL grid fit; 20 seeded draws; ECE on the rest; kill on CommonsenseQA, WinoGrande, GoEmotions; HANNA separate).
**Run:** `./experiments/run.sh m9e-g1 python experiments/m9e-general/g1_fewshot.py` (14 s) → `results/fewshot.json`. Tests: `python -m pytest experiments/m9e-general/test_fewshot.py -q`.

## Results (k = 50, median over 20 draws; label: held-out families, in-sample draws)
| family | ECE shipped | ECE few-shot | gain | draws better |
|---|---|---|---|---|
| CommonsenseQA | 0.0825 | 0.0676 | +0.015 | 13/20 |
| WinoGrande | 0.1072 | 0.0614 | **+0.046** | 19/20 |
| GoEmotions | 0.0827 | 0.0688 | +0.014 | 16/20 |
| HANNA (Score, not in kill) | 0.381 | 0.112 | +0.270 | 20/20 (T at grid edge 10) |

- **Kill fired:** gain ≥ 0.02 on 1 of 3 families (need 2). No family got worse. Few-shot ships **off**; v1 row "with examples" = not met.
- Worst kill family median ECE at k = 50: 0.0688 (target ≤ 0.08: met). At k = 20 CommonsenseQA gets worse (−0.002).
- HANNA: shipped Score calibration is badly off on this family (ECE 0.38); the fit flattens the output (T = 10), which lowers ECE but carries little information. Reported only.
- Guard decisions changed: 0 by construction (no guard file and not `engine/general.py` changed; nothing imports `engine/fewshot.py`). No replay run.
- G2 product (endpoint, profile use in `general.py`, server route) **not built** because the kill fired. `engine/fewshot.py` (fit, profile save/load, name check) stays as the library G1 uses.
