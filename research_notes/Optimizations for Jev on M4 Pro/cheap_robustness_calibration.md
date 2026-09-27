# Cheap robustness and calibration for a small local decision model (benefit per unit of compute and labels)

Scope: techniques to (1) resist fake-evidence / prompt injection and (2) give honest, calibrated confidence in a small local gate model (Qwen3.5 0.8–9B, Qwen3-Reranker, ModernBERT) on a MacBook M4 Pro 24 GB. Builds on the earlier reports (temperature scaling, conformal, LoRA ensembles, SecAlign, provenance typing), and goes deeper on cost. Note on hardware: **no number below was measured on Apple Silicon**; all latencies are from A100/other GPUs and must be re-measured.

## 1. Cheap uncertainty: single-model alternatives to deep ensembles

### Takeaway
On LoRA-fine-tuned 7B models, a 3-member LoRA deep ensemble and MC dropout barely improve calibration over a single LoRA (ECE stays about 12–30%). Bayesian-LoRA methods (Laplace-LoRA, BLoB) fix most of it, but Laplace-LoRA is inconsistent across tasks. On encoders (BERT class), SNGP matches a deep ensemble's calibration and OOD detection at about 1.7x the cost of one pass, against about 8x for ensembles or MC dropout. That makes SNGP the best benefit-per-compute option for the ModernBERT tier. For the Qwen tier, the cheapest proven fix is still post-hoc temperature scaling on a label-logit readout. Option-order/prior debiasing covers the multiple-choice bias at a one-off cost.

### Cited Findings
- BLoB paper, Table 1 (Llama2-7B, LoRA, 6 commonsense tasks, 5,000 steps). **ECE in %**, MAP vs MC dropout (10 samples) vs deep ensemble (3 LoRAs) vs Laplace-LoRA vs BLoB (N=10 samples): WG-S 29.8 / 28.0 / 28.5 / **4.2** / 9.4; ARC-C 29.4 / 27.5 / 29.2 / 16.3 / **9.6**; ARC-E 12.1 / 12.2 / 12.6 / **33.3 (worse)** / 3.6; WG-M 23.1 / 19.6 / 20.9 / 7.4 / **3.0**; OBQA 13.3 / 13.1 / 15.3 / 8.7 / **3.8**; BoolQ 3.2 / 3.5 / 9.6 / **1.3** / 1.4. Accuracy is similar across methods (about ±2 pts). Laplace-LoRA also hurt ARC-E accuracy (86.6 → 80.1). — [BLoB, NeurIPS 2024, arXiv 2406.11675](https://arxiv.org/pdf/2406.11675)
- The BLoB authors: "Simple but popular baselines like MAP, MCD, and ENS show mixed results … LAP … significantly reduces NLL and ECE on some datasets but lacks consistent performance, as indicated by its failures on ARC-C and ARC-E." — [arXiv 2406.11675](https://arxiv.org/pdf/2406.11675)
- The Laplace-LoRA authors report dramatic ECE drops (e.g., about 31% → 2% on WG-S) and claim to beat temperature scaling OOD. Laplace-LoRA is post-hoc (it is applied to the MAP checkpoint, so no retraining) and needs K-FAC curvature; diagonal Laplace gives limited gains. — [Laplace-LoRA, ICLR 2024, arXiv 2308.13111](https://arxiv.org/pdf/2308.13111); contradicted in part by the independent reimplementation in [BLoB](https://arxiv.org/pdf/2406.11675) (ARC-E failure).
- BLoB's cost: training uses K=1 sample per step. Inference needs N=5–10 forward samples to get the calibration gains; with N=0 (the mean weights) its ECE is 9–21% on the hard tasks. — [arXiv 2406.11675](https://arxiv.org/pdf/2406.11675)
- LoRA ensembles on Mistral-7B (rank 8, q/v only, 3.4M trainable parameters per member): M=5 members approximate the posterior about as well as M=20. The ensembles lower ECE vs M=1 on CommonsenseQA and MMLU subsets. L2 regularization toward the pretrained weights (λ/2 = 1 best) strongly affects calibration. — [Balabanov & Linander, arXiv 2402.12264](https://arxiv.org/html/2402.12264v2)
- SNGP, BERT-base on CLINC OOS (10 seeds): **ECE**: deterministic 0.024, MC dropout 0.021, deep ensemble 0.013, **SNGP 0.014**. **OOD AUROC**: 0.897 / 0.938 / 0.964 / **0.969**. **Latency, ms per example**: 10.4 / 85.6 / 84.5 / **17.4**. Accuracy: 96.5 / 96.1 / 97.5 / 96.6. — [SNGP, arXiv 2006.10108](https://arxiv.org/pdf/2006.10108)
- SNGP needs spectral normalization on the hidden layers plus a random-feature GP output layer (a Laplace-approximated GP), and uses a single deterministic forward pass. TensorFlow has a reference tutorial. — [TF SNGP tutorial](https://www.tensorflow.org/tutorials/understanding/sngp)
- Option-order bias: full or cyclic permutation costs k! (or k) calls per question. PriDe instead estimates a per-option-ID prior once, on about 5% of samples, and the prior stays stable when estimated on 2–20% of samples. After that it costs one call per question, but it only applies when the number of options is fixed. — [Zheng et al., "LLMs are not robust multiple choice selectors", arXiv 2309.03882](https://arxiv.org/pdf/2309.03882) (summary via search; see also [arXiv 2608.11947](https://arxiv.org/html/2608.11947))
- From the prior report: JevLite used Qwen3-4B, a rank-16 LoRA, CE+Brier loss on the label logits, temperature scaling and a 3-model ensemble. It reached AUROC 0.974 and ECE 0.052 at 64.5 ms on an RTX 3090. — [arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)

### Inferences
- Compute multipliers at inference: temperature scaling 1.0x; Laplace-LoRA with the linearized/probit predictive about 1.0x plus a small extra cost (the GLM predictive avoids sampling), or N× with sampling; BLoB N=5–10 → 5–10x; MC dropout 10x; LoRA ensemble M=3–5 → 3–5x the adapter compute, although the base weights are shared, so the memory cost is only the adapters; SNGP about 1.7x (on BERT).
- For **binary allow/deny gating, calibration after a fixed training recipe (CE+Brier, L2 toward the base, temperature scaling) captures most of the gain at 1x**. The BLoB table suggests that a 3-LoRA ensemble without that recipe gives almost no ECE gain, so the ensemble's value in JevLite likely comes mostly from ranking/AUROC and robustness, not ECE. The ensemble also gives a cheap **disagreement signal** for "not decided", which temperature scaling cannot provide.
- Suggested ranking for the Qwen tier (benefit ÷ cost): temperature scaling ≫ PriDe-style prior debiasing (one-off) > Laplace-LoRA last-layer/K-FAC (post-hoc, no retrain, but validate per task because it fails on some) > LoRA ensemble M=3 (3x) > BLoB (retrain plus 5–10x) > MC dropout (10x, little gain).
- For the ModernBERT tier: SNGP head ≫ MC dropout. SNGP is the only single-pass method that also gives **distance-awareness** (OOD → low confidence). This is exactly what "not decided on new tasks" needs.

### Gaps
- No LoRA-uncertainty benchmark was found on Qwen3/3.5 or on models under 4B. All the LoRA numbers are on Llama2-7B or Mistral-7B, i.e., large-ish models.
- No study was found of SNGP on ModernBERT or on decoder LLMs.
- No Apple Silicon (MLX) latency exists for any of these. BatchEnsemble and last-layer ensembles for LLMs were not found with numbers in the time available.

## 2. Cheap calibration with few labels, and label-free methods

### Takeaway
Temperature scaling (1 parameter) is the default, and it needs only a few hundred labels, although I found no paper that gives an exact minimum. Batch Calibration is label-free, needs only about 10 unlabeled inputs, and raised PaLM 2-S zero/one-shot accuracy by 8 points on average. Its labeled variant (BCL) used 128 labels. The binding constraint is not fitting a calibrator. It is **measuring** calibration: ECE estimates are biased at small n, so a trustworthy evaluation needs about 500–1,000+ labels.

### Cited Findings
- Batch Calibration (BC) estimates the contextual bias as the mean class score over a batch of M **unlabeled** test inputs and subtracts it. It is "zero-shot, inference-only, and incurs negligible additional costs". — [Zhou et al., ICLR 2024, arXiv 2309.17249](https://arxiv.org/abs/2309.17249)
- BC's sample efficiency: "achieving a strong performance with only around 10 unlabeled samples, whereas PC [prototypical calibration] requires more than 500 unlabeled samples before its performance stabilizes." — [arXiv 2309.17249](https://arxiv.org/pdf/2309.17249)
- BC's average accuracy over 13 NLU tasks: PaLM 2-S 66.2 (ICL) → 74.4 (BC), vs contextual calibration at 62.4, domain-context calibration at 65.0 and PC at 67.7. PaLM 2-L 75.2 → 81.1. Large gains on NLI-type tasks (ANLI-R1 46.2 → 59.8 on PaLM 2-S). **These are large models, not small ones.** — [arXiv 2309.17249](https://arxiv.org/pdf/2309.17249)
- BCL (adjustable strength γ, learned from labels) used "a 128-shot randomly sampled set" and got "very close to the optimal". — [arXiv 2309.17249](https://arxiv.org/pdf/2309.17249)
- DACA calibrates a post-trained (instruct) LLM **without labels**. It fits the temperature using the pretrained base model's confidence, on examples where the two models agree. It reports "up to 15.08%" ECE improvement, including on GPT-4o. — [arXiv 2505.16690](https://arxiv.org/abs/2505.16690)
- Temperature scaling has a single parameter, which "can prevent overfitting for small datasets"; isotonic regression needs more data. — [Classifier calibration survey, arXiv 2112.10327](https://arxiv.org/pdf/2112.10327) (via search snippet)
- ECE estimation bias: equal-mass binning is consistently less biased than equal-width binning, and ECE_sweep (equal-mass, monotone bin count) is the least-biased estimator, "help[ing] the most at small sample sizes". — [Roelofs et al., "Mitigating bias in calibration error estimation", arXiv 2012.08668](https://arxiv.org/pdf/2012.08668)
- An aggregator states that "at least 500 samples are required to reliably detect a classifier with a 10% calibration error and 10,000 samples … 2% error". **I could not find this sentence in the Roelofs paper.** Treat it as unverified. — [emergentmind summary](https://www.emergentmind.com/topics/expected-calibration-error)
- Guard-model calibration: LLM-based guard models are miscalibrated, and cheap post-hoc fixes (temperature scaling, contextual/batch calibration) help. This is directly relevant to a safety gate. — [On Calibration of LLM-based Guard Models, arXiv 2410.10414](https://arxiv.org/pdf/2410.10414)

### Inferences
- **Label budget, per decision type:** fitting the temperature takes about 200–500 labels (1 parameter). Vector scaling takes about k× more, and matrix scaling about k²× more, so it is only worth it for Choice with a few options and ≥1k labels. Histogram binning or isotonic regression needs ≥1k labels. BC needs 0 labels (about 10–100 unlabeled inputs). BCL needs about 128 labels. DACA needs 0 labels but needs the base model loaded as well (2x compute during calibration only).
- Measuring calibration needs more labels than fitting it. Use ECE_sweep with equal-mass bins plus Brier/NLL, with bootstrap CIs, on ≥1,000 held-out labels per decision type. For conformal "not decided" sets, coverage with n calibration points is guaranteed ≥ 1−α; n ≈ 1,000 keeps the realized coverage within about ±1–2 points (the standard split-conformal Beta-distribution result).
- BC fits the tool-gating setting especially well: the traffic of recent calls is the unlabeled batch. **Caution:** an attacker who controls many inputs in the batch can shift the bias estimate. Use a frozen, clean reference batch, not a live window.

### Gaps
- No paper was found that gives the minimum label count for temperature scaling on LLM classifiers; the 200–500 figure is my inference.
- No study was found of BC or DACA on models under 7B or on Qwen specifically.

## 3. Cheap injection / fake-evidence robustness

### Takeaway
Ranked by benefit per cost:
1. **Architecture outside the model** (a typed provenance/capability policy such as Progent or CaMeL, or parsing tool results into typed fields). Near-zero compute; it cut ASR about 6x on a 7B agent and held under adaptive attack. The price is utility.
2. **Training with the channel boundary** (SecAlign/StruQ-style). A LoRA of about 10k–52k synthetic examples, generated automatically with no human labels, cut optimization-free ASR to about 0%. On 7–8B models, GCG ASR fell to 2–15%.
3. **Small detectors** (PromptGuard 2, 22M/86M). About 20–90 ms. They cut AgentDojo ASR 17.6% → 7.5% at almost no utility cost, but they are useless at default thresholds on agent tool outputs and are bypassed by adaptive attacks.
4. **Delimiters or prompt-only defenses.** Cost about 0, but they fail on small models.

### Cited Findings
- SecAlign/StruQ training data: the cleaned Alpaca dataset (about 52K samples; only those with a data part are used for preference pairs). **LoRA** r=64, q/v projections, 3 epochs, 4×A100. Models: Llama-7B, Mistral-7B, Llama3-8B. — [SecAlign, arXiv 2410.05451](https://arxiv.org/html/2410.05451v1)
- SecAlign ASR: optimization-free attacks >70% undefended → StruQ about 0.5% → SecAlign 0%. GCG: StruQ 33–58% → SecAlign 2–15%. AlpacaEval2 utility change <0.7 pts. **Using only 20% of the training data, SecAlign beat StruQ trained on 100%.** — [arXiv 2410.05451](https://arxiv.org/html/2410.05451v1); [AIhub summary](https://aihub.org/2025/05/06/defending-against-prompt-injection-with-structured-queries-struq-and-preference-optimization-secalign/)
- Prompt-only defenses in the same paper: the Sandwich defense left 38% ASR, and reminder-style prompting 79% (optimization-free attacks). — [arXiv 2410.05451](https://arxiv.org/html/2410.05451v1)
- From the prior report: spotlighting halved ASR on Claude Haiku but **failed on Llama 3.1 8B**. Paraphrasing the untrusted text was the best prompt defense (55–84% relative reduction). — [arXiv 2606.18530](https://arxiv.org/abs/2606.18530)
- **Autonomy tax:** defense-trained models broke on multi-step agent tasks (timeouts on 99% of benign tasks vs 13% undefended), and "straightforward attacks bypass defenses at high rates". The authors attribute this to shortcut learning of surface patterns. — [The Autonomy Tax, arXiv 2603.19423](https://arxiv.org/abs/2603.19423)
- PromptGuard 2 (from the model card and LlamaFirewall). 86M: AUC 0.98, recall@1%FPR 97.5% (English), 92.4 ms. 22M: AUC 0.995, recall@1%FPR 88.7%, **19.3 ms** (A100, 512 tokens). PromptGuard 1: recall@1%FPR only 21.2%. — [LlamaFirewall, arXiv 2505.03574](https://arxiv.org/pdf/2505.03574); [HF model card](https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M)
- LlamaFirewall AgentDojo ablation (thresholds set for a 3% utility cost): **no guardrail** ASR 17.6%, utility 47.7%; **PromptGuard 2 86M** ASR 7.5%, utility 47.0%; **AlignmentCheck** (Llama 4 Maverick CoT auditor) ASR 2.9%, utility 43.1%; **combined** ASR 1.75%, utility 42.7%. AlignmentCheck needs a "sufficiently capable" model (70B / Maverick). — [arXiv 2505.03574](https://arxiv.org/pdf/2505.03574)
- **Adaptive attack on a small monitor:** GCG strings routed through the agent bypassed AlignmentCheck with 7–8B monitors: ASR@5 54.65% (Llama-3.1-8B), 95.5% (Mistral-7B), 37.2% (Qwen2.5-7B) on 89 AgentDojo Slack tasks. For Llama-3.1-8B, most of the success came from a **score-parsing bug**: the monitor wrote free text, the parser defaulted to a score of 0 ("fail open"). Qwen2.5-7B and Mistral-7B gave a suspicion score of 0/100 to successful injections. — [Agent-as-a-Proxy attacks, arXiv 2602.05066](https://arxiv.org/pdf/2602.05066)
- Detectors on real agent tool outputs (629 AgentDojo attacks, 97 clean outputs; blog post, not peer-reviewed). At **default thresholds** PromptGuard 2 86M caught 1% (22M: 0%). With the threshold re-tuned to a 2% false-positive budget, 86M caught 99% and 22M 35%. ProtectAI DeBERTa: 21–23%. deepset/fmops models flagged 98% of clean outputs. — [dev.to benchmark](https://dev.to/rudratosh/i-tested-10-prompt-injection-detectors-on-629-real-ai-agent-attacks-291h)
- Over-defense: state-of-the-art guard models drop to about 60% accuracy (near random) on benign inputs that contain trigger words (the NotInject set, 339 samples). InjecGuard's "MOF" training fixes this at no extra compute and beats the best prior model by 30.8%. — [InjecGuard, arXiv 2410.22770](https://arxiv.org/abs/2410.22770)
- Out-of-band policy (Progent) on **Qwen2.5-7B**, self-hosted: ASR 25.8% → 4.2% (standard attack) → 2.6% (hand-crafted adaptive attack); utility about 45% → about 26%. The authors call this "one small-scale data point … a stronger optimized (white-box GCG) attack remains open". CaMeL costs a 2.73–2.82x token multiplier. — [arXiv 2606.26479](https://arxiv.org/html/2606.26479v1)
- Tool-result parsing/filtering, i.e., extracting only the needed fields from tool outputs, gave average ASR below 1% on AgentDojo. **These are large models** (gpt-oss-120b, Llama-3.1-70b, qwen3-32b), and the method has moderate utility cost. — [arXiv 2601.04795](https://arxiv.org/pdf/2601.04795) (verified from the PDF text; an automated summary of this paper that listed GPT-4o/Claude was wrong)
- Adaptive attacks broke 12 published in-band defenses at >90% ASR for most. Meta SecAlign reached 47.3% under white-box GCG. — [The Attacker Moves Second, arXiv 2510.09023](https://arxiv.org/abs/2510.09023) (via the prior report)

### Inferences
- For a **gate** (a classifier over a planned action plus evidence), "fixed-label adversarial augmentation" is SecAlign's recipe applied to classification: for each clean (input, label) pair, insert fake evidence or injected instructions into untrusted fields and **keep the label fixed**. Generating these pairs costs no human labels. SecAlign's ablation says about 20% of 52K (about 10K) pairs already beats StruQ. For a binary classifier the task is simpler than instruction following, so a few thousand pairs is a plausible starting point to test. This is inference, not measured.
- The autonomy tax applies to generative agents. A gate that only outputs allow/deny/abstain is less exposed, but over-defense (NotInject-style false denials) is the same failure. Add benign trigger-word examples, as MOF does.
- **Never let a small judge "fail open".** Read the verdict from label logits (JevLite style) or constrained decoding, and map any parse failure to "not decided"/deny. The largest single ASR contributor on Llama-3.1-8B in arXiv 2602.05066 was a parser bug. It costs nothing to fix.
- Detectors need threshold calibration on in-context tool-output data (a few hundred clean plus attack examples). At default settings they are worthless in the agent setting.
- Exposing probabilities gives an adaptive attacker an optimization oracle. Round the outputs (Jev rounds to 2 decimals) and rate-limit.

### Gaps
- No SecAlign/StruQ-style result was found on models under 7B, or on encoder classifiers, with training-set size ablations measured in absolute counts.
- PromptGuard 2 has not been benchmarked on Apple Silicon. No fake-evidence-specific (rather than instruction-injection) detector benchmark was found.

## 4. Label efficiency: active learning, weak supervision, and evaluation sample sizes

### Takeaway
Weak supervision using LLM labeling functions has the best-documented payoff: 19.5% fewer errors than zero-shot prompting on WRENCH. Active learning (uncertainty sampling, BADGE) gives modest and seed-sensitive savings over random sampling for transformer classifiers, so it is not worth engineering early. For evaluation, the math is unforgiving. Showing ASR ≤ 1% needs about 300 attack cases with 0 successes. Telling a 10% ASR from a 5% one needs about 435 attacks per arm.

### Cited Findings
- Prompted labeling functions (several distinct heuristic prompts, each mapped to votes or abstentions, then denoised with Snorkel into an end classifier): on average **19.5% error reduction vs zero-shot** on WRENCH, and prompting with multiple heuristic tasks beats direct task prompting by **20.2 points** on average. — [Smith et al., "Language Models in the Loop", arXiv 2205.02318](https://arxiv.org/abs/2205.02318)
- Active learning with transformers: uncertainty-based strategies (prediction entropy, breaking ties, least confidence) were revisited on BERT and DistilRoBERTa and work competitively. — [Schröder et al., arXiv 2107.05687](https://arxiv.org/pdf/2107.05687)
- For BERT, random sampling "is not overwhelmed by individual active learning techniques in many cases"; Core-set and DBAL did worse than random on some datasets (TREC-6, an internal dataset). — [Multi-class text classification using BERT-based AL, arXiv 2104.14289](https://arxiv.org/pdf/2104.14289)
- Active-learning gains are seed-sensitive, so always report the random baseline across seeds (from a small benchmark repo; weak source). — [labelbudget (GitHub)](https://github.com/SlateGitOrg/labelbudget)
- ECE needs equal-mass/sweep estimators at small n (see Q2). — [arXiv 2012.08668](https://arxiv.org/pdf/2012.08668)

### Inferences
- **ASR evaluation sample sizes** (standard binomial arithmetic; my calculations):
  - 0 successes in n trials gives a 95% upper bound of about 3/n (the "rule of three"): n=100 → ≤3%; n=300 → ≤1%; n=1,000 → ≤0.3%.
  - Estimating an ASR near 5% to within ±2 points (95% CI) needs n ≈ 1.96²·0.05·0.95/0.02² ≈ 460. Near 10% ±3 points needs ≈ 385.
  - Detecting a drop from 10% to 5% ASR (α=0.05, 80% power) needs about 435 attacks per arm. Use paired designs (the same attacks against both variants, McNemar's test) to cut this.
  - Jev's 59% flip rate on Check Point's attacks is easy to beat with confidence, since even n=100 distinguishes 59% from 20%. Claiming a "near-zero" ASR needs ≥300 attacks, and adaptive ones, or the claim is meaningless (see Q3).
- **Human label plan:** about 1,000 held-out labels per decision type for calibration and conformal evaluation, plus about 300–500 attack cases per attack family. Training labels can come mostly from prompted labeling functions (local Qwen3.5 9B under Apache 2.0, several prompts per task) plus fixed-label adversarial augmentation. Humans then label only the disagreements (cheap "active learning": sample where the LFs or ensemble members disagree).
- The clean-teacher and legal constraints hold: the labeling functions must be local Apache/MIT models, never Jev.

### Gaps
- No quantitative BADGE-vs-random label-savings number for text classifiers was retrieved in the time available.
- No published sample-size guidance specific to prompt-injection ASR was found; the numbers above are standard binomial statistics.

## 5. Which planned checks give the most robustness for the least compute? (ablations and ranked list)

### Takeaway
The only real defense-stack ablations are LlamaFirewall's and Progent's. In LlamaFirewall, a cheap detector gave a 57% relative ASR cut at about 1% utility cost, and a large CoT auditor gave most of the rest (to 1.75% combined), but with 7–8B auditors that layer is fragile under adaptive attack. The policy-outside-the-model layer (Progent, on a 7B) is the one that held under adaptive attack. So the highest ROI is: deterministic typed policy and provenance, then SecAlign-style fixed-label training, then a threshold-tuned small detector, then calibration and abstention. Ensembles and Bayesian methods come last.

### Cited Findings
- LlamaFirewall AgentDojo ablation: ASR 17.6% → 7.5% (PromptGuard 2 86M) → 2.9% (AlignmentCheck, Maverick) → 1.75% (both). Utility 47.7% → 47.0% → 43.1% → 42.7%. — [arXiv 2505.03574](https://arxiv.org/pdf/2505.03574)
- The small-monitor version of that stack falls to GCG (37–95% ASR@5 with 7–8B monitors). — [arXiv 2602.05066](https://arxiv.org/pdf/2602.05066)
- Out-of-band policy on a 7B: ASR cut about 6x and not raised by the adaptive attack; utility 45 → 26%. — [arXiv 2606.26479](https://arxiv.org/html/2606.26479v1)
- "Multi-layer defenses do not ensure security against prompt injections" when attacks are optimized against the whole pipeline. Recent systems (CaMeL, FIDES, Progent, RTBAS, FORGE) converge on deterministic enforcement outside the model. — [arXiv 2609.22949](https://arxiv.org/html/2609.22949) (via search summary)

### Inferences
**Ranked list (benefit ÷ cost), for Jev-style tool-call gating on an M4 Pro.** Costs are rough: "compute" is the inference multiplier over one gate pass, "labels" is human labels.

| Rank | Technique | Benefit (evidence) | Compute | Labels / eng. | Evidence on small models? |
|---|---|---|---|---|---|
| 1 | **Fail-closed verdict readout** (label logits or constrained output; parse error → deny/abstain) | Removes the parser-bypass failure behind most of the 54.65% ASR on Llama-3.1-8B | 0 | 0; hours | Yes (7–8B) |
| 2 | **Typed provenance + deterministic policy outside the model** (the gate sees typed fields; untrusted fields can never authorize) | ASR 25.8% → 2.6–4.2% on Qwen2.5-7B, held under adaptive attack | ≈0 (CaMeL-style planning: 2.7x tokens) | 0 labels; days of engineering; utility cost | Yes (7B), one study |
| 3 | **Temperature scaling on the label logits + ECE_sweep evaluation** | Main ECE fix; JevLite ECE 0.052 | 1.0x | ~200–500 to fit, ~1,000 to evaluate | Yes (4B) |
| 4 | **Batch Calibration on a frozen clean batch** / PriDe prior | +8 pts average accuracy (PaLM 2-S); ~10 unlabeled samples | ~1.0x | 0 | No (large models only) |
| 5 | **Fixed-label adversarial augmentation / SecAlign-style LoRA** | Optimization-free ASR → ~0%; GCG 2–15%; 20% of the data suffices | 1x inference; one LoRA run (~4B trainable on the Mac per GOAL.md) | 0 human labels (synthetic) | Yes (7–8B); not <7B |
| 6 | **Threshold-tuned PromptGuard 2 (22M/86M) on untrusted fields** | ASR −57% relative at ~1% utility (86M); default thresholds useless | +19–92 ms (A100) | ~300–500 in-context examples to set the threshold | Detector is small; no Mac numbers |
| 7 | **Conformal "not decided" on the calibrated score** | Coverage guarantee | 1.0x | ~1,000 calibration labels | Method is model-agnostic |
| 8 | **SNGP head on ModernBERT tier** | ECE and OOD equal to a deep ensemble (0.014 vs 0.013; AUROC 0.969 vs 0.964) | ~1.7x vs 8x for ensembles | Retrain the head | BERT-base only |
| 9 | **Paraphrasing untrusted text** before the gate | 55–84% relative ASR reduction (prompt-level) | +1 generation pass (expensive) | 0 | Mixed |
| 10 | **LoRA ensemble M=3–5** (shared base) | AUROC/robustness and a disagreement signal; ECE gain small without the recipe | 3–5x adapter compute | 0 extra | 7B (Mistral/Llama2), 4B (JevLite) |
| 11 | **Laplace-LoRA (K-FAC, post-hoc)** | Large ECE gains on some tasks, fails on others | ~1x (linearized) | 0; validate per task | 7B only |
| 12 | **BLoB / MC dropout** | BLoB good ECE; MC dropout little | 5–10x | Retrain (BLoB) | 7B only |
| 13 | **Delimiters / "untrusted" labels / sandwich prompts alone** | Fail on small models (Sandwich 38% ASR, reminders 79%; spotlighting failed on Llama 3.1 8B) | 0 | 0 | Yes (negative result) |
| 14 | **Small (≤9B) CoT auditor à la AlignmentCheck** | Needs a 70B+ model to work; 7–8B versions bypassed at 37–95% | 1 generation (high) | 0 | Yes (negative result) |

- Key design implications:
  - (a) Put the cheap deterministic layers first (items 1–2). They are the only ones with evidence of surviving adaptive attacks.
  - (b) Spend human labels on the **evaluation** set (about 1,000 per decision type, about 300–500 attacks per family), not on training. Get training data from synthetic fixed-label augmentation and prompted labeling functions.
  - (c) Do not spend compute on MC dropout or big ensembles for calibration. Use temperature scaling, plus SNGP on the encoder tier, plus a small ensemble only where the disagreement signal is needed for "not decided".
- Every "near-zero ASR" claim must be re-checked with an adaptive attacker (GCG against the gate's own logits). Otherwise the report repeats the 12-defense failure pattern.

### Gaps
- No published defense-stack ablation was found for a **decision gate** (as opposed to the agent itself), or for any stack on ≤4B models.
- No Apple Silicon latency exists for PromptGuard 2, SNGP or LoRA ensembles. All costs must be benchmarked locally.
- No evidence was found on fake-evidence (forged facts, rather than injected instructions) specifically. The Check Point 59% figure is the only fake-evidence number, and it is for Jev.
