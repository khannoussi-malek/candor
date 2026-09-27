# Mac training feasibility for a Jev-like typed decision model (as of Sept 2026)

Scope: can we *train* (not just wrap) a Choice / Score / Noul model with calibrated probabilities on one Apple Silicon Mac? Numbers below carry chip and RAM wherever the source gives them. Anything marked **(Estimate)** is my arithmetic from the cited numbers, not a measurement.

## 1. Training throughput on Apple Silicon (MLX / PyTorch-MPS)

### Takeaway
LoRA/QLoRA on 0.8B–4B Qwen3.5 in MLX runs at roughly 100–500 training tokens/s even on an M1 (64 GB), with peak memory of 4–11 GB. So a 10k-example classification set is a few hours to an overnight run per epoch. That is feasible, but about 3–4x slower than a similarly priced NVIDIA GPU. I found no clean, published MPS benchmark for full fine-tunes of ModernBERT-class encoders.

### Cited Findings
- **M1, 64 GB, mlx-lm LoRA on 4-bit Qwen3.5, 600 iterations, 5,000 train examples (text-to-SQL):** 0.8B about 475 tok/s, 3.9 GB peak, about 15 min; 2B about 180 tok/s, 5.9 GB, about 8 min; 4B about 115 tok/s, 11.1 GB, about 12 min; Mistral-Nemo-12B about 210 tok/s, 8.2 GB, about 8 min. Trainable params were 0.15–0.48%. — [sciences44/mlx-lora-finetune](https://github.com/sciences44/mlx-lora-finetune)
  - Caveat: these numbers do not agree with each other. Wall time does not scale with tok/s (0.8B is the fastest yet takes the longest), and 12B shows lower peak RAM than 4B. Treat them as rough. It is one repo with one config per model.
- Same repo: fine-tuning took the 0.8B model from 0% to 86.5% valid SQL (47.0% semantic accuracy). The 2B did best at 95.0% / 50.0%, and the 4B and 12B did *worse* after fine-tuning with one hyperparameter setting. Prompt engineering alone reached only 1.5%. — [sciences44/mlx-lora-finetune](https://github.com/sciences44/mlx-lora-finetune)
- **M4 Max, 64 GB:** a LoRA fine-tune of Qwen3.5 9B took about 2 hours for 600 iterations on a small domain dataset (secondary blog; exact batch and sequence length not given). — [buildmvpfast](https://www.buildmvpfast.com/blog/mlx-apple-silicon-ai-development-mac-fine-tune-llm-2026)
  - The same blog claims Apple Silicon training runs at "1–3 tokens/s vs 30–50 on H100". The M1 measurements above contradict this by two orders of magnitude, so it is probably a units or metric error. Disregard it.
- QLoRA of a 7B model in mlx-lm needs about 16–20 GB with 4-bit weights and LoRA adapters, so it fits a 36 GB M5 Max (search-result summary of a secondary source; not verified in primary docs). — [runaihome M5 Max](https://runaihome.com/blog/apple-m5-max-macbook-local-ai-2026/)
- **Multi-Mac:** a four-node Mac Studio cluster fine-tuning Qwen3-9B over RDMA/Thunderbolt reached 936 tokens/s at sequence length 17,408, with up to 1.6x weak-scaling gain from their optimizations. The paper also compares against an H100 (numbers not in the abstract). — [arXiv 2609.18066](https://arxiv.org/abs/2609.18066)
- **Profiling study (M2 Pro/Max/Ultra, MLX, GPT-2 Large training):** "all Apple silicon SoCs underperform NVIDIA GPUs" when VRAM is enough, roughly 3–4x slower than comparably priced NVIDIA GPUs. The M2 Ultra slightly beat an RTX A6000 in one setup. Once a model no longer fits in VRAM and ZeRO-Offload is needed, even an RTX 4090 is slower than the M2 Ultra. — [arXiv 2501.14925](https://arxiv.org/html/2501.14925v2)
- **M5 Neural Accelerators:** Apple reports 3.3–4x faster time-to-first-token (compute-bound prefill) than M4 in MLX, and 19–27% faster token generation (bandwidth-bound). Compute-bound work such as training matmuls should gain more than decode, but Apple published no training numbers. — [Apple ML Research](https://machinelearning.apple.com/research/exploring-llms-mlx-m5); [9to5Mac](https://9to5mac.com/2025/11/20/apple-shows-how-much-faster-the-m5-runs-local-llms-compared-to-the-m4/)
- **Tooling status:**
  - mlx-tune (formerly unsloth-mlx; not official Unsloth) supports SFT, DPO, ORPO, GRPO, KTO, SimPO and embedding fine-tuning (BERT, ModernBERT, Qwen3-Embedding) with an Unsloth-compatible API. It needs "8GB+ unified RAM (16GB+ recommended)" on M1–M5 and publishes **no benchmark numbers**. — [mlx-tune README](https://github.com/ARahim3/mlx-tune/blob/main/README.md)
  - A search snippet from Unsloth docs says Unsloth Studio training now works on MLX (Mac) as well as NVIDIA, AMD and Intel. I did not verify this on the page itself. — [Unsloth requirements](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements)
- **Encoders:** ModernBERT-base on about 15k synthetic prompts for 5 epochs took 321 s vs 1,048 s for BERT-base. This was on an **NVIDIA GPU**, not a Mac. — [philschmid ModernBERT](https://www.philschmid.de/fine-tune-modern-bert-in-2025)
  - The HF Accelerate MPS guide advises `dataloader_num_workers=0` and `pin_memory=False` on MPS. — [HF Accelerate MPS](https://huggingface.co/docs/accelerate/usage_guides/mps)
  - An older PyTorch issue reports bad metrics when training BERT on M1 MPS. — [pytorch #82707](https://github.com/pytorch/pytorch/issues/82707)

### Inferences
- **(Estimate)** Jev-style training example: about 512 tokens (state + question + options), label-only loss. A 10k-example epoch is about 5.1M tokens.
  - M1 64 GB: 0.8B at about 475 tok/s → about 3 h/epoch; 4B at about 115 tok/s → about 12 h/epoch.
  - M4 Max / M5 Max: probably 2–4x faster, given more GPU cores, and the M5's matmul units help compute-bound training. That gives about 1–1.5 h/epoch for 0.8B and about 3–6 h for 4B.
  - 100k examples is therefore 1–5 days per epoch for 4B, which is marginal. 0.8B–2B is the realistic sweet spot for iteration.
- **(Estimate)** Classification-head or label-logit training only needs the forward pass over the prompt plus one position of loss, so no generation is involved. Tokens/s from SFT benchmarks should transfer roughly. Truncating `state` to 512–1k tokens is the main lever.
- **(Estimate)** Full fine-tunes of 150M–400M encoders fit easily in memory (fp32 Adam for 400M params is about 6.4 GB plus activations). Scaling ModernBERT's NVIDIA timing by the 3–4x Apple gap suggests about 20 min for 15k examples × 5 epochs on a Max-class chip. This is unmeasured, and MPS kernel gaps could make it worse.
- A LoRA ensemble of K adapters costs K times the training time. On 0.8B that is still overnight for K=5 at 10k examples.

### Gaps
- No primary, like-for-like tokens/s table exists for mlx-lm LoRA across M2/M3/M4/M5 Pro/Max/Ultra. The mlx-examples LoRA README has older Mistral-7B numbers; I did not fetch it.
- No measured sentence-transformers, SetFit or ModernBERT training benchmark on MPS or MLX was found.
- No measured M5-generation training throughput was found; Apple published only inference numbers.

## 2. Local synthetic-data (teacher labelling) throughput

### Takeaway
gpt-oss-20b in llama.cpp on an M4 Max (36 GB) processes prompts at about 1,000–1,300 tok/s and generates at about 92 tok/s single-stream. A Mac can therefore label roughly 3,000–5,000 examples/hour with logprob-only labels, or about 1,000/hour with short reasoning, before batching.

### Cited Findings
- **llama.cpp, gpt-oss-20b, `-fa 1 -b 2048 -ub 2048`:**

  | Chip | RAM | pp2048 (tok/s) | pp8192 | pp32768 | tg128 (tok/s) |
  |---|---|---|---|---|---|
  | M3 Ultra | 512 GB | 2,816 | 2,308 | 1,352 | 115.5 |
  | M2 Ultra | 192 GB | 2,191 | 1,890 | 1,219 | 116.1 |
  | M4 Max | 36 GB | 1,277 | 1,030 | 568 | 92.4 |
  | M1 Max | 64 GB | 995 | 843 | 498 | 75.2 |
  | M1 Pro | 32 GB | 516 | 437 | – | 45.7 |

  gpt-oss-120b on M2 Ultra 192 GB: pp2048 1,245 tok/s, tg128 79.7 tok/s. — [llama.cpp discussion #15396](https://github.com/ggml-org/llama.cpp/discussions/15396)
- **MLX vs llama.cpp, gpt-oss-20b on M1 Pro 32 GB:** MLX-LM gave about 245 tok/s prefill (14.9k-token prompt) and 33.9 tok/s generation; llama.cpp gave about 404.5 and 37.1 tok/s. MLX prefill was about 1.5x slower. The issue was closed without a fix. — [mlx-lm #858](https://github.com/ml-explore/mlx-lm/issues/858)
- **Qwen3.5 9B, MLX 4-bit:** about 25–35 tok/s generation on a MacBook Air M4 16 GB (blog). — [willitrunai](https://willitrunai.com/blog/qwen-3-5-mlx-apple-silicon-guide)
- **Batching:** in mlx-rl, a batched generation engine (4 prompts × 8 group) reached 249 tok/s vs 44 tok/s sequential (5.6x), with 24.6 GB peak. The repo does not say which model this was for. — [mlx-rl](https://github.com/Cargo-Cult-Research/mlx-rl)
- On M5, prefill (which dominates label-only teacher calls) is 3.3–4x faster than M4 per Apple. — [Apple ML Research](https://machinelearning.apple.com/research/exploring-llms-mlx-m5)

### Inferences
- **(Estimate, M4 Max 36 GB, gpt-oss-20b, llama.cpp)**
  - *Label-only* (about 800-token prompt, read label logprobs, about 5 output tokens): about 0.65 s per example → **about 5,000 labels/h**, about 120k/day.
  - *Short reasoning* (200 output tokens): about 2.8 s → **about 1,300/h**, about 30k/day single-stream. Batching at 3–5x aggregate decode → about 4–6k/h.
  - *Generating synthetic inputs* (300-token passages): about 3.3 s each → about 1,100/h single-stream.
  - A 10k-example labelled set is an afternoon. 100k is a long weekend.
- **(Estimate)** Note that gpt-oss is a reasoning model: forcing low reasoning effort matters a lot for throughput. On an M5 Max, label-only throughput could plausibly roughly double or triple because it is prefill-bound.
- Electricity is the only marginal cost. Assuming about 100 W for 24 h, that is about 2.4 kWh/day, or under $1/day at typical rates **(Estimate; power draw not sourced)**.

### Gaps
- There is no published llama.cpp `-np` (parallel slots) or MLX batch-generation throughput for gpt-oss-20b on M-series.
- No M5 Max gpt-oss numbers were found in the primary llama.cpp thread.

## 3. How much data is needed (size vs accuracy/calibration; multi-task generalization)

### Takeaway
For a *single fixed* classification task, a few hundred to about 5k labels gets a fine-tuned small model past zero-shot LLMs. For Jev's *open-ended* question types, generalization comes from multi-task breadth (hundreds of tasks, hundreds of thousands to millions of examples), not per-task depth.

### Cited Findings
- **RoBERTa-large at N = 50–1,000 on 4 social-science tasks:** it beats zero-shot BART-NLI on every dataset once N > 200. The "sweet spot" is 200–500 labels, with saturation above 500. Example: German anger detection at N=200 gave 0.88 accuracy vs GPT-3.5 0.15 and Claude 0.15 zero-shot. — [arXiv 2406.08660](https://arxiv.org/html/2406.08660v1)
- Fine-tuning underperforms prompting below about 320 examples. The gap between fine-tuning and prompting shrinks as training data grows toward 20k. Below about 320 examples, an 11M-param BERT matches BERT-large (335M). — [arXiv 2210.12022](https://arxiv.org/pdf/2210.12022)
- A fine-tuned 7B matched a 70B model with about 5,000 labelled examples (both about 84% accuracy) in a large-scale social-science replication (search summary). — [arXiv 2411.00890](https://arxiv.org/pdf/2411.00890)
- **Multi-task zero-shot:** DeBERTa-v3-large-tasksource-nli was trained on **600 tasks, 200k steps, batch 384** (about 77M example-passes) and has strong zero-shot performance on unseen tasks. The tasksource-instruct recasting exists for instruction-style training. — [HF model card](https://huggingface.co/sileod/deberta-v3-large-tasksource-nli); [tasksource GitHub](https://github.com/sileod/tasksource)

### Inferences
- **(Estimate)** Plan for **about 20k–100k teacher-labelled examples spread across 50–200 question templates** (Choice, Score and Noul, many domains), plus public NLI and classification data (tasksource) for breadth. Around 1k per question type is enough to learn a format. Calibration on *unseen* question types is the hard part and needs a held-out-template evaluation.
- The tasksource scale (about 77M example-passes) is far beyond one Mac. For a 0.8B LoRA at about 475 tok/s × 512 tokens, it would be about 2.6 years **(Estimate)**. Starting from an already multi-task model (tasksource DeBERTa, instruct Qwen) and adding tens of thousands of examples is the realistic path.

### Gaps
- I found no paper that directly measures *calibration* (ECE or Brier) against training-set size (1k vs 10k vs 100k) for small classifiers.
- There is no published data-scaling curve for generalization to *unseen question types* in a Jev-like format.

## 4. Distillation: small students vs large teachers; soft vs hard labels

### Takeaway
Distilling LLM soft labels (probabilities or verbalized confidence) into small encoders measurably improves calibration over hard labels. This supports training on teacher label *distributions* (logprobs), not argmax labels.

### Cited Findings
- Converting an LLM score plus its verbalized confidence into a soft target distribution and training a BERT-encoder classifier on it cut **ECE by 43.2% and Brier by 34.0%**. Teachers included GPT-5-mini, DeepSeek-V3.2 and open models. — [arXiv 2605.11954](https://arxiv.org/abs/2605.11954)
- Evidential knowledge distillation for text classification: distilled students reached accuracy and uncertainty estimates comparable to the teacher at much lower inference cost. — [arXiv 2507.18366](https://arxiv.org/pdf/2507.18366)
- Distilling a fine-tuned LLM teacher's soft labels into a small student for automatic scoring gave accuracy comparable to the LLM. — [arXiv 2312.15842](https://arxiv.org/html/2312.15842v1)
- Methodology note: ECE of a soft-label-trained student against hard test labels answers a different question than calibration to the teacher's probabilities. SMECE is proposed for probabilistic labels. — [arXiv 2603.14092](https://arxiv.org/pdf/2603.14092)

### Inferences
- Use the teacher's renormalized option logprobs as KL or CE targets, plus a Brier term. Then the student inherits the teacher's calibration, including its miscalibration. So a small gold-labelled set is still needed for temperature scaling and for evaluation.
- The student cannot exceed the teacher on judgment quality without gold data. Expect it to be about teacher-level at best: gpt-oss-20b-level decisions at 0.8B–2B cost.

### Gaps
- There were no exact accuracy numbers for students vs teachers at matched sizes (for example 0.8B vs 20B) on classification in the sources fetched.

## 5. RL (GRPO / RLCR-style) on a Mac

### Takeaway
GRPO runs on Apple Silicon today (mlx-tune, MLX-GRPO, mlx-rl), and there is a measured run with a 0.5B default model and 35B-A3B LoRA runs on 96 GB. Published wall-clock times are almost absent, so RL is feasible for ≤1.5B models but is the least-proven path.

### Cited Findings
- **mlx-rl on 96 GB Apple Silicon:**
  - Default model Qwen2.5-0.5B-Instruct.
  - Qwen3.6-35B-A3B LoRA on all layers peaked at 85.5 GB; last 12 layers only, 49.4 GB. The 96-token budget peaked at 63.2 GB and the 384-token budget at 85.5 GB.
  - Batched rollout reached 249 vs 44 tok/s.
  - Arithmetic task, held-out accuracy: 0.56 at step 0, 0.88 at step 10, 0.91 at step 20, then down to 0.78 by step 50, which shows instability. A 180-step mixture run went from 0.56 to 0.66.
  - — [mlx-rl](https://github.com/Cargo-Cult-Research/mlx-rl)
- **MLX-GRPO (GSM8K):** configs range from 4 generations × 64 tokens (smoke test) to 64 × 512 (production). The README reports **no** hardware, time or results. — [MLX-GRPO](https://github.com/Doriandarko/MLX-GRPO)
- **mlx-tune:** lists GRPO as "Stable", with no timings. — [mlx-tune](https://github.com/ARahim3/mlx-tune/blob/main/README.md)

### Inferences
- **(Estimate)** Label-only RL for Jev (reward = Brier on a single-token answer) needs almost no generation. Rollouts are just forward passes, so GRPO-style RLCR on 0.8B–1.5B is cheap per step, a few seconds. Reasoning-trace RL (RLCR with explanations) is dominated by decode at about 50–250 tok/s. With 8 samples × 256 tokens per prompt, 1k prompts is about 2–10 hours on a Max-class chip.

### Gaps
- There are no published step times or total wall-clock times for GRPO on specific M-series chips.

## 6. From scratch vs starting from an open base

### Takeaway
Pretraining even a 0.6B model to modern quality is five to six orders of magnitude beyond one Mac. Starting from an open Apache-2.0 base (Qwen3.5, ModernBERT) and fine-tuning or distilling is the only realistic path.

### Cited Findings
- Qwen3 was pretrained on **36 trillion tokens** in three stages: over 30T tokens at 4K context, then 5T knowledge-heavy tokens, then long-context extension to 32K. — [Qwen3 Technical Report, arXiv 2505.09388](https://arxiv.org/pdf/2505.09388); [Qwen blog](https://qwenlm.github.io/blog/qwen3/)
- Apple Silicon trains about 3–4x slower than comparably priced NVIDIA GPUs. — [arXiv 2501.14925](https://arxiv.org/html/2501.14925v2)

### Inferences
- **(Estimate; uses the standard 6·N·D FLOPs rule and an assumed about 10 TFLOP/s sustained on a Max-class GPU, both unsourced here)**
  - 0.6B × 36T tokens ≈ 1.3e23 FLOPs → about 400 years on one Mac.
  - Even a "Chinchilla-minimal" 1B × 20B tokens ≈ 1.2e20 FLOPs is about 140 days, and the result would be far weaker than the free Qwen3.5 0.8B.
  - Fine-tuning with 10k examples × 512 tokens on 0.8B ≈ 2.5e16 FLOPs, about 1e7 times less compute.
- "Train our own Jev" therefore means: open base + LoRA or head + teacher soft labels + Brier/CE + temperature scaling.

### Gaps
- There is no sourced sustained-TFLOP/s figure for M4/M5 Max training in MLX, so the from-scratch timings are order-of-magnitude only.

---

## Bottom-line numbers for the report writer (all Estimates unless cited)

| Item | Realistic Mac figure |
|---|---|
| Teacher labels (gpt-oss-20b, M4 Max 36 GB) | about 5k/h label-only; about 1.3k/h with 200-token reasoning (from [llama.cpp #15396](https://github.com/ggml-org/llama.cpp/discussions/15396) pp/tg) |
| Dataset target | 20k–100k soft-labelled examples across 50–200 templates, plus a 1–2k gold set for calibration and evaluation |
| LoRA 0.8B, 10k × 512 tok, 1 epoch | about 3 h on M1 64 GB (from 475 tok/s, [sciences44](https://github.com/sciences44/mlx-lora-finetune)); about 1 h on M4/M5 Max |
| LoRA 4B, same | about 12 h on M1 64 GB; about 3–6 h on M4/M5 Max; 11 GB peak |
| Encoder full FT (ModernBERT-base, 15k × 5 epochs) | minutes to under 1 h (NVIDIA 321 s × 3–4x Apple gap; unmeasured on MPS) |
| GRPO | works on ≤0.5B (default) up to 35B-A3B LoRA on 96 GB ([mlx-rl](https://github.com/Cargo-Cult-Research/mlx-rl)); no timings published |
| Pretraining from scratch | infeasible: about 1e7x the fine-tune compute |
| Cash cost | $0 software; electricity under $1/day (Estimate) |
| Expected quality | about teacher-level on seen templates; calibration improves with soft labels (−43% ECE, [arXiv 2605.11954](https://arxiv.org/abs/2605.11954)); unseen-template calibration unknown |
