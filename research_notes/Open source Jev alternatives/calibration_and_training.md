# Calibration and Training Methods for a Jev-like Typed Decision Model

Scope note: Jev (TypeSafe AI) was announced in September 2026. TypeSafe's launch post describes RLCD only as optimizing for "Calibrated decisions: answers with epistemically honest probabilities on System One tasks". It gives no reward formula, no data details and no model size ([TypeSafe blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev)). The launch post does not name the "Choice/Score/Noul" output types; it says only "Type-safe structured values. Possible outputs and structure are defined in advance" (same source). Those type names must come from other docs (e.g. [MarkTechPost coding guide](https://www.marktechpost.com/2026/09/23/a-coding-guide-to-typesafe-ai-jev/)), which I did not verify.

## Post-hoc calibration: temperature/Platt/isotonic, conformal prediction, data needs, evaluation

### Takeaway
For a small multi-class decision model, the cheap default is temperature scaling on a held-out set. It has one parameter, handles multi-class natively and does not change the argmax. Isotonic calibration only pays off above about 1000 calibration samples. Conformal prediction (MAPIE, crepes, TorchCP) sits on top as a separate tool: it gives coverage-guaranteed prediction sets that can drive "escalate to a human" decisions. It does not make the confidence number itself calibrated.

### Cited Findings
- scikit-learn's `CalibratedClassifierCV` supports `method='sigmoid'` (Platt), `'isotonic'` and `'temperature'`. Temperature scaling is `softmax(z/T)` with one parameter and native multi-class support. Sigmoid and isotonic use one-vs-rest and renormalize afterwards. — [scikit-learn calibration docs](https://scikit-learn.org/stable/modules/calibration.html)
- Data size: "'isotonic' will perform as well as or better than 'sigmoid' when there is enough data (greater than ~1000 samples) to avoid overfitting". Below that, use sigmoid. — [scikit-learn](https://scikit-learn.org/stable/modules/calibration.html)
- Isotonic can change ROC-AUC because it introduces ties. Use sigmoid or temperature if ranking must be preserved. — [scikit-learn](https://scikit-learn.org/stable/modules/calibration.html)
- Brier score is a strictly proper scoring rule that mixes calibration (reliability), resolution and uncertainty. A lower Brier score does not by itself mean better calibration, so check reliability diagrams (`CalibrationDisplay`, `calibration_curve`) directly. — [scikit-learn](https://scikit-learn.org/stable/modules/calibration.html)
- Limits of temperature scaling: it degrades on overlapping class distributions ([arXiv 2306.00740](https://arxiv.org/html/2306.00740)). A 2026 paper argues it is "not enough" when labels come from human label distributions rather than one-hot targets ([arXiv 2607.13423](https://arxiv.org/html/2607.13423v1)). Adaptive temperature scaling for LMs is an EMNLP 2024 extension ([ACL Anthology](https://aclanthology.org/2024.emnlp-main.1007.pdf)).
- MAPIE implements LAC, APS, Top-K and RAPS for classification, with split- and cross-conformal strategies for LAC/APS. RAPS reserves an extra ~20% of the calibration data by default. The docs give no rule of thumb for calibration-set size. — [MAPIE docs](https://mapie.readthedocs.io/en/stable/theoretical_description_classification.html), [choosing algorithm](https://mapie.readthedocs.io/en/stable/content/getting-started/choosing-algorithm/)
- In LAC the conformity score is 1 minus the true-label score, and sets can be empty. APS sums ranked scores up to the true label, so sets are never empty. — [MAPIE LAC vs APS](https://mapie.readthedocs.io/en/stable/generated/classification/2-advanced-analysis/plot_comp_methods_on_2d_dataset/)
- TorchCP is PyTorch-native and published in JMLR vol 26. It covers post-hoc and CP-aware training methods for classifiers, GNNs and LLMs, is LGPL-3.0, and reports the fastest calibration/inference among compared libraries, crepes included. — [TorchCP JMLR](http://www.jmlr.org/papers/volume26/24-2141/24-2141.pdf), [arXiv 2402.12683](https://arxiv.org/abs/2402.12683v1)
- crepes wraps any standard classifier or regressor and outputs calibrated p-values, prediction sets/intervals and conformal predictive systems. — [crepes GitHub](https://github.com/henrikbostrom/crepes)

### Inferences
- For Jev-style output (a typed answer, a probability per option and one "confidence"), a simple pipeline is: logits → temperature scaling fitted on about 1-5k held-out examples → report max-prob as confidence. Optionally add a split-conformal APS set so that set size > 1 means abstain or escalate.
- Evaluate with ECE (plus adaptive/equal-mass ECE), Brier, NLL, AUROC of confidence against correctness, and reliability diagrams. The RLCR and Rewarding Doubt papers (below) report exactly ECE plus AUROC, so those make comparable baselines.

### Gaps
- I found no authoritative number for the minimum calibration-set size for conformal classification. The standard split-conformal finite-sample result (coverage ≥ 1-α with n calibration points, quantile at ⌈(n+1)(1-α)⌉/n) is textbook knowledge but not sourced here.
- I did not fetch Guo et al. 2017 ("On Calibration of Modern Neural Networks"), the original temperature-scaling paper. Known ECE binning-bias critiques were not sourced either.

## RL / fine-tuning for calibration: what plausibly sits behind "RLCD"

### Takeaway
The closest published match to RLCD is RLCR ("Beyond Binary Rewards", MIT, ICLR 2026). It uses GRPO with reward = correctness − Brier(confidence, correctness). Brier is chosen over log-loss because a bounded proper scoring rule keeps the incentive to be correct. Related work: Rewarding Doubt (log scoring rule) and PPO-M/PPO-C (calibrated RLHF reward models). TypeSafe has published nothing, so any mapping to RLCD is inference.

### Cited Findings
- RLCR reward: `R = 1[y≡y*] − (q − 1[y≡y*])²`, where q is the verbalized confidence emitted after reasoning. — [arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)
- The paper proves bounded proper scoring rules such as Brier keep correctness incentives. Log-loss is unbounded and can reward outputting a wrong answer with zero confidence. — [arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)
- RLCR setup: Qwen2.5-7B, GRPO, HotpotQA-Modified (20k) and a Big-Math subset (15k). — [arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)
- RLCR results on HotpotQA: accuracy 62.1% vs RLVR 63.0%; ECE 0.37 → 0.03; AUROC 0.69 vs 0.50. Out-of-domain average over 6 datasets: ECE 0.21 vs RLVR 0.46. Math in-domain: ECE 0.26 → 0.10 at accuracy about 72.7%. It beat post-hoc confidence classifiers. — [arXiv 2507.16806](https://arxiv.org/html/2507.16806v2), [abstract](https://arxiv.org/abs/2507.16806)
- RLCR limitations: out-of-domain calibration is still imperfect, and the model can give high confidence to contradictory answers. Confidence-weighted majority voting beats vanilla voting at test time. — [arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)
- Plain binary-reward RL (RLVR) "often degrade[s] calibration and increase[s] the rate at which LMs generate incorrect responses". — [arXiv 2507.16806 abstract](https://arxiv.org/abs/2507.16806)
- Venue: ICLR 2026. — [ML Anthology](https://mlanthology.org/iclr/2026/damani2026iclr-beyond/)
- Rewarding Doubt uses a log scoring rule reward, log(p̂) if correct and log(1−p̂) if wrong. Base model: Llama-3-8B-Instruct with LoRA, ablations on Qwen-2.5 3B/7B and Gemma-2 9B. TriviaQA: ECE 0.0226 vs 0.3459 baseline, AUROC 0.859 vs 0.586, accuracy unchanged (0.631). Transfer to MedQA: ECE 0.1145. Compute: "seven days" per run on one A40. — [arXiv 2503.02623](https://arxiv.org/html/2503.02623v6)
- Calibrated RLHF: RLHF reward models are biased toward high verbalized confidence. PPO-M trains the reward model with explicit confidence scores. PPO-C adjusts rewards relative to a moving average. Both reduce calibration error without losing performance on Llama3-8B and Mistral-7B across 6 datasets (ICLR 2025). — [arXiv 2410.09724](https://arxiv.org/abs/2410.09724), [ICLR 2025 PDF](https://proceedings.iclr.cc/paper_files/paper/2025/file/29fb6e1456b3d8b57ede5c45aa2c6537-Paper-Conference.pdf)
- Secondary coverage of RLCD confirms only the concept: it "trains on outcome accuracy instead" of human approval, and a 90%-confidence decision should be right about 90% of the time. MindStudio notes there is "no independent verification" and no cited papers. — [MindStudio](https://www.mindstudio.ai/blog/typesafe-jev-rlcd-vs-rlhf), [Turing Post](https://www.turingpost.com/p/what-is-jev-rlcd)
- TypeSafe says Jev uses a new architecture with a "parallel sampler" that "generates all outputs in a single query" rather than autoregressively. — [TypeSafe blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev)

### Inferences
- The name "RL for Calibrated Decisions" closely mirrors "RL with Calibration Rewards". The most plausible RLCD is a proper-scoring-rule reward (Brier or log) on typed outputs, using synthetic tasks with verifiable ground truth. That is speculation.
- If Jev emits a full distribution over a fixed set of options in one forward pass (the "parallel sampler" / non-autoregressive claim), then minimizing a proper scoring rule over that distribution is mathematically just supervised training with cross-entropy or Brier loss against the true label. RL only becomes needed when the label is a delayed or verifiable outcome rather than a known class, or when the output is sampled.
- Small-scale reproduction recipe:
  - (a) a classifier head with cross-entropy, plus temperature scaling; or
  - (b) a small LM (0.5-3B) with LoRA that emits `{answer, confidence}`, trained first with SFT and then with GRPO using the RLCR reward.
  - Option (a) is far cheaper and should be the baseline that (b) must beat.

### Gaps
- None of RLCD's reward, algorithm, data or model size is public.
- I did not survey "verbalized confidence SFT" papers beyond those above (e.g. calibration-tuning via SFT on self-consistency targets).

## Synthetic data generation, label noise, teacher calibration, distillation

### Takeaway
distilabel has a text-classification generation tutorial, but its original authors have left and community maintainers now run it. LLM-generated labels carry context-dependent noise, so distilling a teacher's soft probabilities, not hard labels, gives better-calibrated students. For decision tasks, the most reliable approach is to generate inputs from programmatic or known ground truth, so that labels are correct by construction.

### Cited Findings
- distilabel covers "traditional predictive NLP (classification, extraction, etc.)" and has a synthetic text-classification tutorial. Status: "The original authors have moved on to other projects. A group of community members have recently joined... to maintain the project". — [distilabel GitHub](https://github.com/argilla-io/distilabel), [textcat tutorial](https://argilla-io.github.io/distilabel/pr-949/sections/pipeline_samples/tutorials/generate_textcat_dataset/)
- A 2026 guide compares distilabel, Augmentoolkit and Nemotron-4 pipelines, with GPU-cloud framing. — [Spheron blog](https://www.spheron.network/blog/synthetic-data-generation-pipelines-gpu-cloud-distilabel-augmentoolkit-nemotron/)
- LLM-generated label noise "is more intricate and context-dependent than synthetic or general real-world noise". SiDyP (KDD 2025) calibrates PLM classifiers trained on LLM labels by fine-tuning first, then denoising labels with a simplex diffusion model. — [arXiv 2505.19675](https://arxiv.org/abs/2505.19675)
- Distilling LLM soft labels (explicit probabilities) into BERT smooths the student's probability estimates and passes uncertainty from teacher to student. — search summary of [arXiv 2605.11954](https://arxiv.org/pdf/2605.11954) (not fetched in full)
- Synthetic datasets with known ground-truth label distributions are a tool for label-noise and soft-label research. — [arXiv 2309.04318](https://arxiv.org/pdf/2309.04318)

### Inferences
- Teacher calibration issue: the calibration of an RLHF'd teacher LLM is itself poor (see the PPO-M finding above). A student distilled from teacher confidences inherits that miscalibration. A student trained on hard labels inherits the teacher's error rate as label noise. Either way, keep a small human-verified or programmatically-labeled calibration and test set that is never generated by the teacher.
- To get "correct by construction" labels, generate the decision rule first, sample inputs, and have the LLM only paraphrase or render them. Templated or programmatic generators give verifiable rewards for RLCR-style training.
- I did not check DataDreamer, self-instruct pipelines or Argilla's current status (Argilla is now under Hugging Face).

### Gaps
- DataDreamer's maintenance status in 2026 is not verified.
- I found no study that quantifies how teacher-LLM miscalibration propagates into students' ECE.

## Training on a Mac: MLX-LM, SetFit/sentence-transformers on MPS, Unsloth status

### Takeaway
MLX-LM supports LoRA, DoRA, QLoRA and full fine-tuning, but its LORA.md does not document RL or custom classification heads. The community project mlx-tune (formerly "unsloth-mlx") adds SFT, DPO and GRPO on MLX. Unsloth's own docs now claim Mac training support. For a classifier-style Jev clone, a ModernBERT/SetFit or sentence-transformers model on MPS is the cheapest route.

### Cited Findings
- MLX-LM methods: LoRA (default), DoRA and full fine-tuning; QLoRA is used automatically on quantized models. Memory tips: batch 1-2 (default 4), fewer LoRA layers (default 16, try 8/4), shorter sequences, `--grad-checkpoint`. Data formats: chat, tools, completions, text (JSONL). — [mlx-lm LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)
- Throughput: "on an M1 Max with 32 GB runs at about 250 tokens-per-second" (batch 1, 4 layers, WikiSQL). That is an old reference number (from the M1 era). — [mlx-lm LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md), [mlx-examples](https://github.com/ml-explore/mlx-examples/blob/main/lora/README.md)
- LORA.md does not mention custom losses, classification heads or GRPO/DPO. — [mlx-lm LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)
- A 2026 practitioner blog says full fine-tuning, RLHF and DPO are "not yet mature" on Apple Silicon (secondary source). — [buildmvpfast](https://www.buildmvpfast.com/blog/mlx-apple-silicon-ai-development-mac-fine-tune-llm-2026)
- mlx-tune (renamed from unsloth-mlx because it is not an official Unsloth project) offers an Unsloth-compatible API on MLX. It supports SFT, DPO, ORPO, GRPO, vision and embedding fine-tuning, plus GGUF export. v0.3.5 shipped Feb 2026, 0.4.1 is newer, and the repo was updated June 2026. — [mlx-tune GitHub](https://github.com/ARahim3/mlx-tune), [PyPI](https://pypi.org/project/unsloth-mlx/0.3.5/), [SourceForge](https://sourceforge.net/projects/unsloth-mlx.mirror/)
- Official Unsloth docs: "Mac: Training, MLX and GGUF inference are ALL supported", via Unsloth Studio. No date is given. — [Unsloth requirements](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements)
- Apple's WWDC 2025 benchmarks: the M5 processes prompts 3.5-4x faster than the M4 (secondary report). — [buildmvpfast](https://www.buildmvpfast.com/blog/mlx-apple-silicon-ai-development-mac-fine-tune-llm-2026)
- Example: Mistral-7B LoRA on an M3 Max with MLX. — [DEV](https://dev.to/wellallytech/local-ai-therapy-fine-tuning-mistral-7b-on-apple-silicon-with-mlx-lora-m3-max-performance-2kj3)
- SetFit trains a Sentence Transformer contrastively, then fits a classifier head. It beats GPT-3 in few-shot settings while being about 1600x smaller. A ModernBERT variant exists. — [arXiv 2209.11055](https://arxiv.org/abs/2209.11055), [huggingface/setfit](https://github.com/huggingface/setfit), [Wasserblat on SetFit+ModernBERT](https://moshewasserblat.medium.com/new-results-on-setfit-modernbert-for-text-classification-with-few-shot-training-53c154df7c0e)

### Inferences
- Realistic tiers on one Mac:
  - Encoder classifiers (ModernBERT-base or MiniLM, about 20-150M params) or SetFit on MPS: minutes to about an hour on tens of thousands of examples.
  - 0.5-3B LMs with LoRA via MLX-LM: hours.
  - 7-8B QLoRA: feasible on 32GB+ machines but slow.
  - GRPO/RLCR-style RL: the rollouts dominate cost. Rewarding Doubt needed 7 days on an A40 for 8B, so expect RL on a Mac to be practical only for ≤1.5B models and small datasets.
  - These are estimates, not measured.
- MLX-LM's CLI can't easily attach a classification head. For a typed-output model, either restrict decoding to the option tokens and read their logits (which works with plain LoRA SFT), or write a small custom MLX or PyTorch-MPS training loop.

### Gaps
- I found no measured SetFit or sentence-transformers training times on MPS.
- I found no independent benchmark of Unsloth Studio's Mac training, or of mlx-tune GRPO throughput.
- There are no current M4/M5 LoRA tokens/sec numbers from a primary source.

## Robustness of calibrated classifiers to distribution shift and prompt injection

### Takeaway
Post-hoc calibration does not survive dataset shift. Ovadia et al. found calibration degrades under shift, and ensembles hold up better than temperature scaling. RLCR also shows much worse out-of-domain ECE (0.21) than in-domain (0.03). Fine-tuned text classifiers are also evadable by character-level and synonym perturbations, up to 100% evasion in one study. So a small calibrated model's confidence should not be trusted on adversarial or out-of-distribution input without separate OOD detection.

### Cited Findings
- Ovadia et al.: calibration degrades under dataset shift even when accuracy is partly kept. Post-hoc calibration "falls short" while ensembles keep calibration across shifts. — summarized in [arXiv 2507.07780](https://arxiv.org/pdf/2507.07780) (Ovadia 2019 is older, pre-LLM, image-focused)
- Updated image-domain study on calibration under shift (2025). — [arXiv 2507.07780](https://arxiv.org/pdf/2507.07780); Minderer et al. 2021 revisited modern-network calibration — [NeurIPS 2021](https://proceedings.neurips.cc/paper_files/paper/2021/file/8420d359404024567b5aefda1231af24-Paper.pdf)
- Condition-stratified robustness analysis of post-hoc calibrators (2026). — [arXiv 2607.11542](https://arxiv.org/pdf/2607.11542)
- RLCR: out-of-domain ECE 0.21 vs 0.03 in-domain on HotpotQA. The authors state OOD calibration "remains imperfect". — [arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)
- Character injection and adversarial-ML evasion reach up to 100% evasion against prompt-injection and jailbreak detectors. — [arXiv 2504.11168](https://arxiv.org/html/2504.11168v1)
- Confidence-oriented synonym and syntactic edits evade Prompt Guard 2 with moderate text changes (Sep 2026). — [arXiv 2609.24801](https://arxiv.org/html/2609.24801)
- PIDS-Bench (Sep 2026) suggests fine-tuned detectors key on lexical and structural features that also appear in legitimate security text. This causes over-defense and fragility under obfuscation and shift. — [arXiv 2609.15017](https://arxiv.org/html/2609.15017)
- DataSentinel is a game-theoretic detection method for prompt injection. — [arXiv 2504.11358](https://arxiv.org/pdf/2504.11358)
- Fine-tuned models reach the highest prompt-injection detection rates on balanced benchmarks. Classic ML classifiers get reasonably close at lower compute. — [Springer IJIS 2026](https://link.springer.com/article/10.1007/s10207-026-01264-8)

### Inferences
- Mitigations for a Jev clone:
  - Use small ensembles or multiple LoRA seeds, since ensembles are the method most robust to shift.
  - Re-fit temperature per deployment domain with a few hundred labeled examples.
  - Add conformal sets with online or recalibrated thresholds.
  - Add adversarial and obfuscated examples to the synthetic training set.
  - Treat the input as data. Keep the decision schema fixed so injected text can't change the output type. This is one real advantage of a typed-output model, though it does not stop injected text from flipping which option gets chosen.
- A model trained only on synthetic data is by construction at risk of synthetic-to-real shift. A small real labeled test set is essential for honest ECE numbers.

### Gaps
- I did not fetch Ovadia et al. 2019 directly; the claims come from citing papers.
- I found no study on prompt-injection robustness of calibrated confidence specifically, i.e. whether injections produce high-confidence wrong answers.
- There is no public robustness evaluation of Jev.
