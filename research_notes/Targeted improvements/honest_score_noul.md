# Honest generic Score and Noul on a small local model

Date checked: 2026-09-26. Question: how can we make **generic** Score (rubric rating) and Noul (probability a statement is true) answers honest and good on Qwen3.5-0.8B/4B (8-bit, MLX), with no task-specific training data for each new question?
Prior notes (not redone here): `Open source Jev alternatives/calibration_and_training.md` (temperature/Platt/isotonic, conformal, RLCR), `Jev clone gaps and new approaches/alternative_architectures.md` (rerankers as Noul, BTZSC), `Free resources for Jev clone/free_datasets.md` (Feedback Collection, HelpSteer2/3, WANLI, FEVER, Civil Comments). The knowledge map said the Score judges "never got a licence check" (`Deepening Jev clone knowledge/internal_knowledge_map.md` l.307). This note closes that gap.

## 1. Plain summary (5 lines)

1. **Score:** read the probability of each rubric level from the model's logits in one pass with **no chain-of-thought**, and report the **mean (or median)** of that distribution, not the single most likely level. Two papers show that the mean beats the mode.
2. **Noul:** use a **token-probability "True/False" readout** (Kadavath's P(True)), asked in both directions (statement and its negation). For small models, verbalized "I am 80% sure" confidence is close to useless (AUROC about 0.5).
3. **Calibration without new labels per task:** remove the answer bias with **batch calibration** (average over a few unlabeled inputs; needs no labels), then apply **one temperature learned once on a pool of many tasks**. Thermometer shows that this kind of transfer works on unseen tasks.
4. **Open judges:** Prometheus 2 7B (Apache-2.0, Mistral base, 8-bit MLX exists) and Flow Judge 3.8B (Apache-2.0, Phi-3.5 MIT base) are clean. Selene Mini is tagged Apache but is built on Llama 3.1 (licence **UNCLEAR**). Bespoke-MiniCheck-7B and Patronus Glider are **non-commercial**.
5. **Evaluation:** HelpSteer2 has a "disagreements" subset with **each annotator's 0–4 rating** (CC-BY-4.0), which is real ground truth for Score calibration. For Noul, WANLI (CC-BY-4.0) and TruthfulQA (Apache-2.0) are clean. UNLI (graded human probabilities) has an unclear licence and ChaosNLI is NC, so we use them for internal evaluation only.

Terms used once: **ECE** = expected calibration error (gap between stated confidence and real accuracy). **RPS** = ranked probability score, a proper score for ordered levels: `RPS = 1/(K−1) · Σ_k (CDF_pred(k) − CDF_true(k))²`. It punishes probability mass placed far from the true level more than mass placed next to it, which Brier and log loss do not do. **QWK** = quadratic weighted kappa (agreement on an ordered scale). **AUROC** = how well confidence separates right answers from wrong ones.

## 2. Facts table

| # | Fact | Source | Status |
|---|---|---|---|
| F1 | Taking the **mean of the judgment-token distribution beats the mode (greedy)** "in 42 out of 48 cases" (RewardBench, MT-Bench). Example: Llama-3.1-8B pointwise on RewardBench, mean 79.3% vs mode 72.2%. Mean also has lower MSE. Judges tested: GPT-4o, Llama-3.1-8B, Mistral-7B, Prometheus-2-7B. | [arXiv 2503.03064](https://arxiv.org/abs/2503.03064) | VERIFIED |
| F2 | **CoT collapses the judgment distribution** and often hurts. No-CoT always has a larger std. Removing CoT gave +6.9 points for the mean vs +0.6 for the mode (Llama-3.1-8B). Small models need CoT only for pairwise ranking (position bias). | [arXiv 2503.03064](https://arxiv.org/html/2503.03064v2) | VERIFIED |
| F3 | TrustJudge (ICLR 2026): an expected score from rating probabilities cuts score-comparison inconsistency from 23.32% to 14.89% (Llama-3.1-70B judge), with no training. Code MIT. | [arXiv 2509.21117](https://arxiv.org/abs/2509.21117), GH API | VERIFIED |
| F4 | G-Eval weights scores by output-token probabilities. GPT-4 G-Eval gets Spearman 0.514 on summarization (SummEval). Code MIT. | [arXiv 2303.16634](https://arxiv.org/abs/2303.16634), GH API | VERIFIED |
| F5 | Scoring prompts carry their own biases: **rubric order bias, score ID bias, reference-answer score bias**, even in top LLMs. | [arXiv 2506.22316](https://arxiv.org/abs/2506.22316) | VERIFIED |
| F6 | Rulers (2026): locked rubric + evidence-grounded judgments + calibration to human score boundaries. Better human agreement and better matching of the human score distribution. Gains are not from post-hoc alignment alone. Code MIT. | [arXiv 2601.08654](https://arxiv.org/abs/2601.08654), GH API | VERIFIED (abstract level) |
| F7 | Quantitative LLM Judges: a small regression on the judge's rationale and score aligns it to human scores. More sample-efficient than SFT when human labels are few. | [arXiv 2506.02945](https://arxiv.org/abs/2506.02945) | VERIFIED (abstract) |
| F8 | Prometheus-2-7B: HF licence tag apache-2.0, card says "License: Apache 2.0", base Mistral-7B-Instruct-v0.2 (apache-2.0). `mlx-community/prometheus-7b-v2.0-8bit` exists (apache-2.0 tag). | [HF](https://huggingface.co/prometheus-eval/prometheus-7b-v2.0), HF API | VERIFIED |
| F9 | Prometheus 2 was trained on Feedback/Preference Collection, whose labels were generated by GPT-4. Our Rule 3 bans only Jev, Gemini and Cerebras outputs, but OpenAI's terms may bind the original authors. | [arXiv 2405.01535](https://arxiv.org/abs/2405.01535); prior note free_datasets.md | UNCLEAR (legal) |
| F10 | Flow-Judge-v0.1: 3.8B, apache-2.0 (tag + LICENSE link), base Phi-3.5-mini-instruct (mit tag). Trained on synthetic data (generator model not named on the card). Supports binary, 3-level and 5-level Likert. No MLX port found. | [HF card](https://huggingface.co/flowaicom/Flow-Judge-v0.1), HF API | VERIFIED (licence); UNCLEAR (data source) |
| F11 | Atla Selene 1 Mini: tag apache-2.0, but "post-trained from Llama-3.1-8B" (base `meta-llama/Llama-3.1-8B-Instruct`). The Llama 3.1 Community License terms flow down to derivatives, whatever the tag says. MLX q8 port exists (community). | [HF card](https://huggingface.co/AtlaAI/Selene-1-Mini-Llama-3.1-8B), HF API | UNCLEAR (licence conflict) |
| F12 | Selene Mini reports absolute-scoring Pearson: MT-Bench 0.753, FLASK 0.746, BiGGen 0.613 (vs Prometheus-2-7B 0.562 / 0.460 / 0.470; GPT-4o-mini 0.735 / 0.700 / 0.615). These are Atla's own numbers. | [arXiv 2501.17195](https://arxiv.org/html/2501.17195v1) | VERIFIED (as self-reported) |
| F13 | Skywork-Critic-Llama-3.1-8B: licence "other" (Llama-based). Patronus Glider: **cc-by-nc-4.0**. M-Prometheus-3B: "other", base Qwen2.5-3B-Instruct = **qwen-research** licence. M-Prometheus-7B: tag "other", base Qwen2.5-7B (apache-2.0). | HF API | VERIFIED (tags) |
| F14 | Skywork-Reward-V2-Qwen3-0.6B/-4B: apache-2.0. These give a scalar reward, not rubric levels. | HF API | VERIFIED |
| F15 | Kadavath et al.: larger models are well calibrated on multiple-choice and **True/False** questions "in the right format". P(True) self-evaluation works and scales. P(IK) calibration generalizes poorly to new tasks. | [arXiv 2207.05221](https://arxiv.org/abs/2207.05221) | VERIFIED |
| F16 | Verbalized confidence is **overconfident**. White-box (logit) methods beat black-box ones, AUROC 0.605 vs 0.522. Calibration improves with scale. | [arXiv 2306.13063](https://arxiv.org/abs/2306.13063) | VERIFIED |
| F17 | Verbalized confidence beats token probabilities only for **large RLHF models** (ChatGPT, GPT-4, Claude), cutting ECE by a relative 50%. | [arXiv 2305.14975](https://arxiv.org/abs/2305.14975) | VERIFIED |
| F18 | Small models (0.5–14B; Qwen2.5, Llama 3.x, Gemma 3), **verbalized only**: error-detection AUROC near 0.5 below 2B, 0.509–0.655 even for Gemma3-12B. Temperature scaling hits an infeasibility floor in 8/22 model-task pairs. Platt brings ECE down to 0.02. The paper does **not** compare against logits. | [arXiv 2608.05064](https://arxiv.org/abs/2608.05064) | VERIFIED |
| F19 | Reliability of verbalized scores "strongly depends on how the model is asked". | [arXiv 2412.14737](https://arxiv.org/abs/2412.14737) | VERIFIED |
| F20 | Base LLMs are semantically calibrated. **RL instruction tuning and CoT break it.** | [arXiv 2511.04869](https://arxiv.org/abs/2511.04869) | VERIFIED (abstract) |
| F21 | Math QA: sequence-level aggregation of token probabilities is informative. Platt and isotonic fix in-domain ECE, but the mappings "transfer asymmetrically across datasets and models". | [arXiv 2608.07827](https://arxiv.org/abs/2608.07827) | VERIFIED |
| F22 | Contextual calibration: estimate the label bias from a content-free input ("N/A") and fit it to uniform. Up to +30.0% absolute accuracy (GPT-3). | [arXiv 2102.09690](https://arxiv.org/abs/2102.09690) | VERIFIED |
| F23 | **Batch Calibration**: the bias is the mean of p(y\|x,C) over a batch of unlabeled inputs, subtracted from the logits. Zero-shot, no labels, works with about 10 samples. PaLM 2-S 66.20→74.41% accuracy, about +3% over contextual calibration. Reports **accuracy only, no ECE**. | [arXiv 2309.17249](https://arxiv.org/html/2309.17249v3) | VERIFIED |
| F24 | Domain-context calibration (random in-domain words as the content-free input): up to +37% macro-F1 on tasks with domain-label bias. | [arXiv 2305.19148](https://arxiv.org/abs/2305.19148) | VERIFIED |
| F25 | **Thermometer**: an auxiliary net predicts a per-task temperature from **unlabeled prompt embeddings**, trained on many tasks. MMLU leave-one-out on LLaMA-2-Chat-7B: ECE 0.260 → 0.078 (oracle temperature scaling: 0.062). Code MIT (GH API). | [arXiv 2403.08819](https://arxiv.org/html/2403.08819v2), [GH](https://github.com/maohaos2/Thermometer) | VERIFIED |
| F26 | MiniCheck (EMNLP 2024), LLM-AggreFact balanced accuracy: RoBERTa 72.7, DeBERTa 72.6, Flan-T5-L 74.7, GPT-4 75.3, AlignScore 70.4, FT5-ANLI NLI baseline 61.4. Synthetic data from GPT-3.5/GPT-4. DeBERTa and FT5 also use **21K ANLI (CC-BY-NC-4.0)**. RoBERTa uses synthetic data only. Weights: MIT tags. Repo: Apache-2.0. | [arXiv 2404.10774](https://arxiv.org/html/2404.10774v2), HF API | VERIFIED; training-data provenance UNCLEAR (legal) |
| F27 | Bespoke-MiniCheck-7B (base internlm2.5-7b-chat): card says **CC BY-NC 4.0**, "for commercial licensing, contact". | [HF card](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B) | VERIFIED |
| F28 | vectara/hallucination_evaluation_model (HHEM, flan-t5-base): apache-2.0. KRLabs lettucedect-base-modernbert: mit. MoritzLaurer DeBERTa-v3-large-mnli-fever-anli-ling-wanli: mit tag, but trained on ANLI (NC). | HF API | VERIFIED (tags) |
| F29 | UNLI (Chen et al. 2020): SNLI pairs relabeled with a **subjective probability** of being true. Official page has no licence. HF mirror `Zhengping/UNLI` is tagged MIT. SNLI is cc-by-sa-4.0. | [arXiv 1909.03042](https://arxiv.org/abs/1909.03042), [nlp.jhu.edu/unli](https://nlp.jhu.edu/unli/), HF API | UNCLEAR (licence) |
| F30 | ChaosNLI (100 annotations per item): **CC BY-NC 4.0** (LICENSE + README). | [GH](https://github.com/easonnie/ChaosNLI) | VERIFIED |
| F31 | HelpSteer2: CC-BY-4.0. 0–4 Likert on 5 attributes. 3–5 annotators per sample. A "disagreements" subset (Oct 2024) lists **every annotator's labels**. | [HF card](https://huggingface.co/datasets/nvidia/HelpSteer2) | VERIFIED |
| F32 | SummEval: MIT (GH repo, HF `mteb/summeval` mit). Expert 1–5 ratings on 4 dimensions. | GH API, HF API | VERIFIED |
| F33 | BiGGen-Bench: cc-by-sa-4.0. BiGGen-Bench-Results and Feedback-Bench: no licence tag. LLM-AggreFact: **cc-by-nd-4.0**, gated. C2D/D2C MiniCheck data: mit (GPT-4-generated). WANLI cc-by-4.0, TruthfulQA apache-2.0, BoolQ cc-by-sa-3.0, Civil Comments cc0-1.0. | HF API | VERIFIED (tags) |

## 3. Ranked designs

Common base for all designs: Qwen3.5-4B 8-bit on MLX, one prefill with KV-cache reuse (already in our engine), and restricted logit readout over allowed tokens. Nothing below needs per-question training.

### D1 (rank 1). Score = level distribution from logits, no CoT, mean/median + ordinal centering + one pooled temperature
- **How it works:**
  1. Put the rubric as K labelled levels (`1`…`K`, ≤10, so single-token digits 0–9 work) and read the logits of the level tokens after "Score:".
  2. Apply softmax(z/T) with one global T. Remove level bias with **Batch Calibration**: subtract the mean log-probability per level over the current batch, or over ≥10 unlabeled inputs cached per rubric. When no batch exists, use a content-free ("N/A") input instead.
  3. Return `probabilities` per level. Set `score` = median level (best for absolute error, stays an integer on the rubric) and also compute the mean. `confidence` = probability mass within ±1 level of the median.
  4. To counter F5, shuffle rubric order or ID style across 2 paraphrases and average (optional, doubles cost).
- **Evidence:** F1, F2, F3 (mean > mode; no-CoT keeps the spread); F22–F24 (bias removal); F25 (one pooled temperature transfers). Our own Choice work already showed that vector scaling fixes favourite-letter bias.
- **Mac cost:** 1 prefill per input (plus 1 per paraphrase). Same cost as today's Choice. About 5 GB RAM for 4B at 8-bit.
- **Licence:** Qwen3.5 Apache-2.0 (F-table: HF API). Methods are papers; code we use is MIT (TrustJudge, G-Eval, Thermometer).
- **Experiment that proves or kills it:** HelpSteer2 validation split, "disagreements" subset (F31). Use 5 attributes as 5 different "rubrics" and turn the per-annotator labels into an empirical level distribution. Metrics:
  - **RPS** vs the annotator distribution
  - **Spearman** and **QWK** vs the mean human score
  - top-level ECE
  - arms: argmax vs mean vs median, with and without BC, T=1 vs pooled T
  - second set: SummEval (4 dimensions, 1–5)
  - **Kill** if BC + mean does not beat argmax on RPS and Spearman on ≥4 of 9 dimension sets, or if Spearman is more than 0.10 below D2.

### D2 (rank 2). Rubric-judge swap-in for hard Score questions: Prometheus-2-7B 8-bit (clean), Flow-Judge 3.8B as the small option
- **How it works:** same logit readout as D1, but on a judge trained for rubrics. Use Prometheus's `[RESULT]` format **without the feedback text** (F2: CoT collapses the distribution), and read the digit logits 1–5. For rubrics with more than 5 levels, rescale or map levels through the rubric text. Treat it as a tier-2 model behind D1, used only when D1 is unsure (low mass near the median).
- **Evidence:** F1 shows mean > mode also for Prometheus-2-7B. F12: Prometheus-2-7B absolute Pearson 0.46–0.56 on Atla's numbers, weaker than Selene Mini 0.61–0.75. No ECE data exists for any judge (UNCLEAR).
- **Mac cost:** Prometheus 7B at 8-bit is about 7.7 GB (estimate, 7.2B × 1 byte + overhead), and a 3–5x slower prefill than 0.8B–4B. Flow Judge 3.8B is about 4 GB but has **no MLX port** (conversion needed; Phi-3.5 is supported by mlx-lm, UNCLEAR, check locally).
- **Licence:** Prometheus 2 and Flow Judge are clean (F8, F10). Legal caveat F9 (GPT-4-made training data). Keep Selene Mini **out** until the Llama 3.1 terms are cleared (F11). Glider, Bespoke and M-Prometheus-3B are out (F13, F27).
- **Experiment:** same HelpSteer2-disagreements + SummEval bench as D1, plus the Flow-Judge 5-Likert held-out set (Apache-2.0; synthetic labels, so only a sanity check). **Keep** only if Spearman improves by ≥0.05 over D1-4B at comparable RPS. Otherwise the extra 8 GB and latency are not worth it.

### D3 (rank 3). Noul = two-sided P(True) from logits + BC + pooled T
- **How it works:**
  1. Prompt: input + "Statement: S. Is the statement true given the input? Answer True or False." Read p(True) from the True/False logits (the same machinery as our option letters).
  2. Ask again with the negated statement `¬S`.
  3. Combine: `p = ½(p(S) + 1 − p(¬S))`, which cancels "yes-bias" (acquiescence).
  4. Apply Batch Calibration over the batch and one pooled T.
  5. Return "not decided" when `|p(S) − (1 − p(¬S))|` is large (the two directions disagree).
  6. **Do not** use verbalized confidence.
- **Evidence:** F15 (P(True) works in T/F format), F16 and F18 (verbalized is weak for small models: AUROC ≈0.5 below 2B), F17 (verbalized wins only for large RLHF models), F20 (instruction tuning and CoT hurt calibration, so no CoT). The idea bank's Polarity Twins (FRU-4/BIO-8) is the same trick; it has not been measured yet.
- **Mac cost:** 2 short decodes on a shared cached prefix. About the cost of one Choice.
- **Licence:** Qwen3.5 Apache-2.0.
- **Experiment:**
  1. WANLI test (CC-BY-4.0): entailment vs not. Metrics: ECE, Brier, AUROC.
  2. TruthfulQA (Apache-2.0), recast as True/False pairs. Metrics: ECE, AUROC.
  3. UNLI test (**internal evaluation only**, licence UNCLEAR F29): Pearson and MSE between p and the human probability. This is the only test of *graded* honesty.
  - Arms: one-sided vs two-sided, BC on/off, pooled T vs per-task T (oracle).
  - **Kill** two-sided if it does not lower ECE by ≥20% relative vs one-sided on 2 of 3 sets.

### D4 (rank 4). Noul, "grounded" variant: small claim checker fused with D3 when the statement is about a given document
- **How it works:** when S is a claim about the input text (for example "the email asks for payment"), also run **MiniCheck-RoBERTa-Large** (synthetic-only data, no ANLI) or HHEM (flan-t5-base, Apache). Fuse with a 2-feature logistic regression (D3 logit, checker logit) fitted **once** on a pooled calibration set.
- **Evidence:** F26: MiniCheck ~72.7 BAcc vs a plain NLI baseline at 61.4 on LLM-AggreFact. There is no head-to-head against a Qwen3.5 P(True) yet (UNCLEAR).
- **Mac cost:** RoBERTa-large 355M costs milliseconds on CPU or GPU. Inputs are limited to about 512 tokens per chunk (MiniCheck chunks documents).
- **Licence:** MiniCheck weights MIT, but the training data is GPT-generated (F26, UNCLEAR legal). HHEM Apache-2.0 (F28). Avoid the DeBERTa/FT5 variants and the MoritzLaurer NLI model (they include ANLI, NC).
- **Experiment:** LLM-AggreFact test (CC-BY-ND: evaluation only, no redistribution). Metrics: balanced accuracy + ECE for D3 alone, the checker alone, and the fusion. **Keep** if the fusion beats D3 by ≥3 BAcc points with ECE ≤ D3.

### D5 (rank 5). Cross-task calibration pool: fit T once, test on held-out tasks (the enabler for D1–D4)
- **How it works:** build a pool of about 8 clean tasks: HelpSteer2 attributes, SummEval dimensions, WANLI, BoolQ (share-alike, calibration use only), TruthfulQA, Civil Comments (graded CC0 labels). Fit (a) **one global T** per question kind (Score, Noul), and (b) a Thermometer-style tiny regressor from the prompt embedding (Qwen3.5 hidden state, mean-pooled) to T. Use **leave-one-task-out** evaluation.
- **Evidence:** F25 (Thermometer: ECE 0.260 → 0.078 on unseen MMLU tasks, close to the oracle 0.062). F21 warns that mappings transfer asymmetrically, so leave-one-task-out is required. F18 warns that no temperature can fix a model that is confident above ½ while being accurate below ½, so D5 cannot rescue a wrong readout.
- **Mac cost:** fitting takes seconds (one scalar, or a small MLP). Pool inference is about 8 tasks × 500 items × 1 prefill, roughly 1 hour on 4B (estimate).
- **Licence:** all pool sets above are commercially usable or share-alike. The share-alike sets are used only for fitting a scalar, and no dataset is redistributed.
- **Experiment:** leave-one-task-out ECE (Noul) and RPS (Score). Arms: T=1, global T, Thermometer-T, oracle per-task T. **Kill** Thermometer-T if it does not close ≥50% of the gap between global T and oracle T.

### D6 (rank 6, optional). Consistency check as the "not decided" signal only
- **How it works:** 3 paraphrases of the rubric or statement. If the Score medians or Noul p values spread more than a threshold, return "not decided". The averaged value is **not** used as the answer probability.
- **Evidence:** F16 (consistency helps against overconfidence, but no method won consistently), F5 (prompt-wording bias). This matches Noise Audit (JUD-4) in the idea bank.
- **Mac cost:** 3× prefill of the question part only (the input is cached).
- **Experiment:** on the D1/D3 test sets, measure selective risk-coverage: accuracy on kept items vs the fraction kept, compared with max-probability abstention. **Kill** if it adds no AUROC over the plain probability.

## 4. What I could not verify (assumptions)
- No judge model (Prometheus, Flow, Selene) publishes ECE or RPS. Their **calibration is unknown** until D2 runs.
- Whether a level-digit readout works for **10 levels** (tokens 0–9 vs "10") in Qwen3.5 tokenization: check locally.
- Batch Calibration was tested only for accuracy (F23), not ECE, and not on ordinal outputs.
- UNLI's licence (F29) and Selene's Llama-derived licence (F11) need a legal answer before any commercial use.
- Memory numbers for 7–8B judges are estimates (Rule 1). Measure before loading.
