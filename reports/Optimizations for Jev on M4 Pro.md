# Fitting an honest, hard-to-fool gate on 24 GB

**Short answer: yes, the goal fits on a MacBook M4 Pro with 24 GB, but only with a particular setup.** The decision models must stay small and high-precision: Qwen3.5-0.8B to 4B at 8-bit, Qwen3.5-9B at 6-bit at most, and Qwen3-Reranker-0.6B at 8-bit. The fixed part of each agent session (policy, tool schemas, question text) must be read once and cached. Then only the new tool call gets read. The expensive robustness checks must run only on the few calls that need them. Seen this way, the whole serving stack takes about 8–15 GB. That is under the roughly 18 GB the Mac's GPU can use by default. The cheapest defenses are also the strongest ones, and they cost almost no compute. They are a fail-closed readout (any parsing error means "deny" or "not decided"), provenance-typed inputs that untrusted text can never use to authorize an action, and temperature scaling refit on the exact model file we ship. Three things do **not** work on this Mac. First, 4-bit weights on sub-4B deciders break the probabilities. Second, stock mlx-lm cannot train Qwen3.5 on sequences longer than 512 tokens, because of a memory bug in its linear-attention layers. Third, a cold read of a long state cannot match Jev's roughly 100 ms. Only a few numbers here were measured on an M4 Pro, mainly prefill speed (reading the input) for 0.6B–3B models at up to 2k tokens. Most latency figures are estimates from M5, M4 Max, M2 or NVIDIA hardware. So the first week should go to four measurements on our own Mac, listed at the end.

A few terms, explained once. **Quantization** stores weights with fewer bits (for example 8-bit or 4-bit) to save memory. **KLD** (KL divergence) measures how far the quantized model's probabilities drift from the full-precision ones. **Flip rate** is how often the top answer changes. **ECE** (expected calibration error) measures how far stated confidence is from real accuracy. **Prefill** means the model reading the input. It is the main cost in our workload, because we read one answer position and generate almost nothing. The **KV cache** is the model's memory of text it has already read. Reusing it means we skip re-reading. **LoRA** trains a small add-on to a frozen model. **ASR** (attack success rate) is the share of attacks that flip the verdict. **LOSO** (leave-one-span-out) removes one piece of untrusted input and checks whether the answer changes. **ANE** is the Apple Neural Engine, a separate chip next to the GPU.

## One screen: what works on this Mac and what doesn't

| Works on M4 Pro 24 GB | Does not work, or not yet |
|---|---|
| Qwen3.5-0.8B/2B/4B deciders at **8-bit** (Q8_0 or MLX 8-bit); Qwen3.5-9B at **Q6_K** (Q5_K_M only if it passes our tests) | 4-bit weights on sub-4B deciders: 21–26% top-token flips on 0.6B–1B models |
| Qwen3-Reranker-0.6B at 8-bit in **mlx-lm** (in-process, with a cached prefix) | Qwen3-Reranker through llama.cpp's rerank endpoint (wrong scores for many GGUFs) |
| ModernBERT, Model2Vec and Prompt Guard 2 as tiny first-tier checks (Path 4b) | Model2Vec or any detector as the **final** gate |
| Read the session prefix once, cache it, and fork one short branch per question | Re-reading a 32k-token state per call (more than 45 s on 4B, estimated) |
| gpt-oss-20b (MXFP4, ~13 GB) as an **offline** teacher, loaded alone | Qwen3.6-35B-A3B next to the serving stack; Q4 does not fit with macOS headroom |
| QLoRA on 0.8B–2B (and 4B at ≤512 tokens), frozen-feature heads, ModernBERT fine-tunes | Qwen3.5 LoRA above 512 tokens in stock mlx-lm (OOM past 32 GB at 1,024) |
| Fail-closed readout, provenance gate, temperature scaling, Batch Calibration | Small (≤9B) chain-of-thought auditors; prompt-only defenses; semantic decision caches |
| Cascade: most calls settled by rules or encoders; LOSO only on risky, close calls | LOSO on every call with a 4B–9B model (seconds per call) |

**What each priority gets from this.** *Hard to fool* (priority 1) comes mostly from code, not model size: provenance-typed inputs, a fail-closed readout, and a two-signal gate (hold a span only if it is both anomalous and decisive) that runs on the deep path. *Honest and explainable* (priority 2) depends on precision. Probabilities must survive quantization, the temperature must be fit on the shipped file, and LOSO names the decisive span. *Local, private, open* (priority 3) is met by Apache-2.0 models, with one licence to check: Prompt Guard 2 (see the blockers).

## 1. Fitting models in memory without damaging probabilities

### Precision matters more for us than for chat

Most quantization advice is about chat quality. Our product sells probabilities, so the relevant question is how much the answer-letter distribution moves. It moves a lot on small models. On Qwen3-0.6B in MLX, **8-bit gives mean KLD 0.004 with 3.3% top-token flips, while standard 4-bit gives KLD 0.254 with 26% flips**. Llama-3.2-1B at 4-bit flips 21%, and at 8-bit it flips 2.3% ([mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity)). Even when the average looks fine, the tail does not. On a 35B model, Q4 has a 99.9th-percentile KLD of 0.3–0.55, compared with 0.10 at Q8 ([Unsloth Qwen3.5 GGUF benchmarks](https://unsloth.ai/docs/models/qwen3.5/gguf-benchmarks)). That tail matters for "hard to fool". An attacker who searches for inputs will find exactly those tokens where quantization error is largest.

The research on calibration disagrees about direction. One study finds that quantization raises calibration error ([arXiv 2405.00632](https://arxiv.org/pdf/2405.00632)). A sweep of 20,160 W8A8 runs found that about 40% of runs had *lower* ECE after quantization ([arXiv 2509.21173](https://arxiv.org/html/2509.21173)). A biomedical study found that the scoring protocol changed calibration rankings more than the bit width did ([arXiv 2608.03854](https://arxiv.org/html/2608.03854v1)). None of these used GGUF K-quants on 0.8B–4B models, or option-letter readouts. **So the only safe rule is empirical.** Measure KLD, flip rate and ECE over the answer letters on our own gating set, for every (model, quant) pair. Then refit temperature scaling on the exact file we ship. A proposed release gate (our own proposal, not from a source): mean KLD ≤ 0.01, decision flips ≤ 1% compared with BF16, and |ΔECE| ≤ 0.01.

Memory is cheap at these sizes, so precision is nearly free. The 4B model takes about 4.3 GB at Q8 and about 2.5 GB at Q4_K_M (estimate: parameters × bits ÷ 8). Speed barely changes either. On the M4 Pro, Q8 prefill is within about 1–5% of Q4 for small dense models ([BaseRT, arXiv 2607.00501](https://arxiv.org/pdf/2607.00501)). **For our workload, quantization is a memory decision, not a speed decision.**

Two more rules follow. First, if a 4-bit file is needed (only for 9B or larger, or for teachers), use a smart 4-bit rather than plain rounding. On a 35B MoE, MLX DWQ reached KLD 0.027 against 0.074 for plain 4-bit ([smcleod.net](https://smcleod.net/2026/04/measuring-model-quantisation-quality-with-kl-divergence/)). But DWQ did *worse* than AWQ on Qwen3-0.6B in one test ([mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity)), so do not assume it saves tiny models. Second, **keep the KV cache at F16 for deciders.** Qwen3.5 uses a 3:1 mix of Gated DeltaNet and full-attention layers ([Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)), so the 4B KV cache is only about 32 KiB per token by our calculation, or about 1 GiB at 32k tokens. Quantizing it would save under 0.5 GB. It is not worth the risk: 4-bit KV was catastrophic on Qwen2.5-7B (99% flips), while 8-bit KV was near-lossless ([mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity); [ModelPiper](https://modelpiper.com/blog/ollama-kv-cache-quantization)).

### Recommended configuration

Speeds marked **(M)** were measured on an M4 Pro. **(E)** marks our estimate from other chips or from arithmetic.

| Role (build path) | Model | Format / bits | Runtime | Memory | Expected latency |
|---|---|---|---|---|---|
| T0: provenance gate, Cedar or rule policy (Path 0) | none | code | CPU | ~0 | <5 ms (E) |
| T1: cheap router (Path 4b) | Model2Vec (MIT) | static embeddings | CPU | 8–30 MB | ~1 ms (E); "up to 500x faster on CPU" ([model2vec](https://github.com/MinishLab/model2vec)) |
| T1: injection detector on untrusted fields (Path 4b) | Prompt Guard 2 22M / 86M | FP16 | Core ML/ANE or MPS | <0.4 GB (E) | 19 / 92 ms on A100 at 512 tokens ([card](https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M)); Mac unmeasured |
| T1: anomaly signal / trained classifier with SNGP head (Path 4b) | ModernBERT-base / -large (Apache-2.0) | FP16 | ANE (≤1,024 tokens) or MPS | 0.3 / 0.8 GB | 10–40 ms (E); ANE ModernBERT 3.0 TFLOP/s at 2.1 W ([ModernBERT-ANE](https://github.com/smpanaro/ModernBERT-AppleNeuralEngine)) |
| T1/T2: Noul and Choice tier (Path 0, "A+") | Qwen3-Reranker-0.6B | 8-bit ([MLX mxfp8 build](https://huggingface.co/mlx-community/Qwen3-Reranker-0.6B-mxfp8)) | mlx-lm in-process | ~0.65 GB | ~0.1 s per 512-token pair unbatched (E, from 0.6B prefill of 4,000–5,000 tok/s **(M)**) |
| T2: fast decider (Path 0) | Qwen3.5-0.8B | Q8_0 / MLX 8-bit | mlx-lm (fork) or llama-server | ~0.9 GB + small KV | 40–90 ms per 5 questions on a cached prefix (E; 28 ms on M5 ([Kev PR #43](https://github.com/jaredpalmer/kev/pull/43))) |
| T2/T3: main decider (Path 0 → Path 1 base) | Qwen3.5-4B | Q8_0 / MLX 8-bit (bf16 if it fits) | mlx-lm (fork) or llama-server | ~4.3 GB + ~1 GB KV at 32k | 200–400 ms per 5 questions cached (E; 136 ms on M5); prefill 650–900 tok/s (E) |
| T3: deep confirm, optional (Path 0) | Qwen3.5-9B | Q6_K (Q5_K_M if it passes) | llama-server or mlx-lm | ~6.5–7.4 GB + KV | prefill 300–450 tok/s (E); 2k state read in 5–7 s (E) |
| Offline teacher (Path 1 data) | gpt-oss-20b | MXFP4 (native, from post-training) | llama-server (MLX is slow: [mlx-lm #858](https://github.com/ml-explore/mlx-lm/issues/858)) | ~12.9 GB, **loaded alone** | 1,277 tok/s prefill on M4 Max ([llama.cpp #15396](https://github.com/ggml-org/llama.cpp/discussions/15396)); M4 Pro about half (E) |
| Offline teacher, hard labels only | Qwen3.6-35B-A3B | IQ3_XXS 13.1 GB / Q3_K_M 15.5 GB | llama-server, alone | 13–16 GB | MoE prefill ~600–720 tok/s at 2k for Qwen3-30B-A3B Q4 **(M)** |

gpt-oss-20b is the better teacher for **soft labels** (full probability targets). It was post-trained in MXFP4 ([openai/gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b)), so running it at 4-bit loses nothing. A 3-bit Qwen3.6 carries about 3–5 times the KLD of a Q4 file, so use it only for hard labels. Published gpt-oss-20b decode speeds for the M4 Pro conflict (38–48 against 150–170 tok/s, both secondary sources). Treat both as unknown.

### Memory budget for 24 GB

By default the GPU can "wire" (reserve) about 18 GB of a 24 GB Mac. `sudo sysctl iogpu.wired_limit_mb=20480` raises this to about 20 GB, but the setting resets on reboot ([ModelPiper](https://modelpiper.com/blog/iogpu-wired-limit-mb-mac)). Plan to stay under about 16 GB. macOS memory compression under pressure is a bigger practical risk than heat ([SiliconBench, arXiv 2609.19169](https://arxiv.org/pdf/2609.19169)). All sizes below are estimates (parameters × bits ÷ 8, plus the KV cache).

| Mode | What is loaded | Total (E) | Headroom under ~18 GB |
|---|---|---|---|
| **Serving S (recommended start)** | 4B Q8 (4.3) + KV 32k (1.0) + buffers (0.5) + 0.8B Q8 (0.9) + Reranker-0.6B (0.65) + ModernBERT-base (0.3) + Prompt Guard 2 (0.2) + Model2Vec | **~8 GB** | ~10 GB for extra cached sessions and branch KV |
| **Serving L** | 9B Q6_K (7.4) + KV (~1) + buffers (0.5) + Reranker-0.6B + ModernBERT-large (0.8) + Prompt Guard 2 | **~10.5–11 GB** (~15 GB with Qwen3-Reranker-4B) | 3–7 GB |
| **Teacher labelling** | gpt-oss-20b MXFP4 (12.9) + KV | ~14–16 GB | Stop serving first |
| **Training** | 4B QLoRA at 512 tokens | ~9–11 GB | Do not serve 9B at the same time |
| macOS, IDE, agent | — | ~4–6 GB outside the wired pool | — |

## 2. Running fast for "read once, ask many"

### Prefill speed sets everything, and it is the one number we have measured

For a workload that reads a state once and asks many short questions, only three numbers matter: prefill speed, how much of the prefix is reused, and how cheaply question branches can be batched. The BaseRT paper measured prefill on **exactly our chip (M4 Pro, 16 GPU cores, 24 GB)**. Qwen3-0.6B runs at **4,075–4,993 tok/s** in llama.cpp and 3,843–4,658 tok/s in MLX. Llama-3.2-1B runs at 2,489–2,817 tok/s. Llama-3.2-3B runs at **840–934 tok/s**. Qwen3-30B-A3B at Q4 runs at 407–720 tok/s. All were measured at 128–2,048 tokens ([BaseRT](https://arxiv.org/pdf/2607.00501)). The authors explain that dense prefill is compute-bound, so llama.cpp and MLX end up at about the same speed. **The runtime choice therefore rests on features, not speed.** An older M4 Pro table shows that the 20-core M4 Pro prefills about 20% faster than the 16-core, and the M4 Max about twice as fast ([llama.cpp #4167](https://github.com/ggml-org/llama.cpp/discussions/4167)).

From these numbers (our interpolation), reading a 2k-token state once takes about 0.45 s on 0.6B, 2.3–3 s on 4B and 5–7 s on 9B. A 32k state takes more than 45 s on 4B. **Jev's roughly 100 ms is reachable on this Mac only with a 0.6B–0.8B model on short input, or when the state is already cached.** Agent gating is lucky here. The system prompt, policy and tool schemas repeat across every tool call in a session, so they can be cached once. Only the new tool call (a few hundred tokens) needs reading. At our estimated speeds, a 300-token delta costs about 0.1 s on 0.8B and about 0.35–0.45 s on 4B. That is why the fast path should be 0.8B or the 0.6B reranker, and 4B/9B should sit on the deep path.

### The "fork per question" engine already exists (this makes Path 2 cheap)

Path 2 ("read once, answer many") was planned as weeks of engine work. Much of it now exists. Kev's MLX backend stores the state as an mlx-lm prompt cache, which includes the Gated DeltaNet recurrent state. It then runs all question branches "as one right-padded batch on a replicated copy". On an M5 with 32 GB, five questions on a cached state took **28 ms for 0.8B and 136 ms for 4B**, against 149 ms and 721 ms for a new state. PyTorch MPS was 4–7 times slower, because MPS has no Gated DeltaNet kernels ([Kev PR #43](https://github.com/jaredpalmer/kev/pull/43)). A llama.cpp fork does the same with `llama_memory_seq_cp` under `--kv-unified` ([latentarts PR #1](https://github.com/latentarts/llama.cpp/pull/1), timings not verified). On the M4 Pro we expect Kev's numbers to be 1.5–3 times slower (our estimate). **Recommendation:** use an in-process mlx-lm engine (Kev-style) for the fork-per-question path and the reranker. Keep llama-server behind the Jev-compatible API. There, `cache_prompt` reuses the prefix and `/slots` save/restore keeps session prefixes on disk. In one non-Mac test, restoring a saved 5k-token session took 1.4 s against 9.9 s to re-read it ([ai-muninn](https://ai-muninn.com/en/blog/kv-cache-disk-restore-7x)). But `/slots` is flagged as unsafe for production ([llama.cpp #13606](https://github.com/ggml-org/llama.cpp/discussions/13606)). One important trap: **turning `cache_prompt` on or off changes logprobs** ([llama.cpp #28368](https://github.com/ggml-org/llama.cpp/issues/28368)). So fit the temperature in the same cache mode we use in production.

If many agents call the gate at the same time, vllm-metal was the only Mac server that stayed fast. At 16 concurrent requests it kept a median time-to-first-token of 131 ms, against 3,064 ms for llama.cpp. This was measured on an M5 Pro with Qwen3.5-0.8B ([SiliconBench](https://arxiv.org/pdf/2609.19169)). A single developer's agent does not need it. A shared team gate might. Skip speculative decoding: we generate almost nothing. Reason codes should be extra typed questions, not generated text.

## 3. Training within 24 GB, and when to use free cloud GPUs

### The Mac covers heads, small LoRAs and all calibration; the linear-attention bug sets the ceiling

The most important finding for Path 1 is a bug. In stock mlx-lm, LoRA training on Qwen3.5-4B-4bit **peaked at 10.9 GB at 512 tokens and ran out of memory past 32 GB at 1,024 tokens**. This was on an M4 Max with 36 GB, and the issue is still open ([mlx #3539](https://github.com/ml-explore/mlx/issues/3539)). The cause is the Gated DeltaNet backward pass, which loops token by token and stores state for every step. A chunkwise fix, **measured on an M4 Pro with 64 GB**, cut one layer at 4,096 tokens from 108 GB to 4.73 GB and made it 65 times faster. That PR was still open on 18–19 September 2026 ([mlx-lm PR #1870](https://github.com/ml-explore/mlx-lm/pull/1870)). A third-party package offers a chunked path (`mlx-train-perf` v0.7.0) but has published no speed numbers ([mlx-train-perf PR #19](https://github.com/IonDen/mlx-train-perf/pull/19)). **Until #1870 merges, Qwen3.5 training on the Mac stays at ≤512 tokens.** Longer examples go to the cloud, or to a plain-attention base.

The best-value training move comes before any LoRA. **Cache hidden states once, then train a head in seconds.** One forward pass over the dataset saves the answer-position hidden states (about 1.5 GB for 100k examples × 3 layers on 4B, our estimate). A logistic or MLP head trained with cross-entropy plus Brier loss then fits in minutes. Probes on frozen LLM features kept or improved accuracy *and* calibration compared with generated answers ([medRxiv 2025.09.17.25336018](https://www.medrxiv.org/content/10.1101/2025.09.17.25336018v2.full.pdf)). They can, however, learn the task format instead of the intended property ([arXiv 2606.02907](https://arxiv.org/html/2606.02907)). Several heads with different seeds give an almost free ensemble. Their disagreement feeds "not decided". This fits Path 4b and early Path 1.

For LoRA, the loss plugs into mlx-lm's `train(..., loss=..., iterate_batches=...)` ([trainer.py](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py)). One trick saves memory: take the hidden state at the answer position *before* the LM head, and compute logits only for the K option tokens. Full-vocabulary logits cost about 0.5 GB per 512-token sequence (our estimate). Optimizer tricks (8-bit Adam, GaLore) save almost nothing at LoRA rank 8–16, because activations dominate memory. rsLoRA ([arXiv 2312.03732](https://arxiv.org/abs/2312.03732)) and LoRA+ ([arXiv 2402.12354](https://arxiv.org/abs/2402.12354)) are free settings. Skip DoRA: the naive version costs up to 341% more memory ([arXiv 2505.21289](https://arxiv.org/pdf/2505.21289)). Do not put LoRA on Qwen3.5's `linear_attn` projections yet. It faults the GPU in mlx-swift-lm ([#561](https://github.com/ml-explore/mlx-swift-lm/issues/561)).

### Training recipe: what runs where

| Stage (path) | Where | Settings | Peak memory (E) | Time (E, no M4 Pro benchmark found) |
|---|---|---|---|---|
| Teacher labels, soft targets (Path 1 data) | Mac, gpt-oss-20b alone | Local Apache-2.0 teacher only; never Jev outputs (MCA 2.3(b)) | ~14–16 GB | overnight runs |
| Dedup and filter (Path 1 data) | Mac | Embedding cosine > ~0.95; drop easy, zero-entropy items. SemDeDup halved LAION ([arXiv 2303.09540](https://arxiv.org/abs/2303.09540)) | small | minutes |
| Frozen-feature heads + seed ensemble (Path 4b / 1) | Mac, MLX forward + CPU head | 4-bit base, seq ≤512, CE + Brier | 2–6 GB | 1–4 h extraction per 100k; head in seconds |
| ModernBERT full fine-tune + SNGP head (Path 4b) | Mac, PyTorch MPS bf16 | bucketed padding, `torch_empty_cache_steps`, `PYTORCH_ENABLE_MPS_FALLBACK=1` ([HF](https://huggingface.co/docs/transformers/en/perf_train_special)) | 6–14 GB | 0.5–3 h per 15k × 5 epochs |
| LoRA 0.8B/2B, option-logit CE + Brier (Path 1) | Mac, mlx-lm custom loss | QLoRA r16, rsLoRA, LoRA+, grad-checkpoint, batch 2 × accum 8, seq ≤512 | 3–7 GB | ~3–6 h per 10k-example epoch |
| LoRA 4B (Path 1) | Mac at ≤512 tokens; otherwise Kaggle | same | 9–11 GB | ~11–14 h per 10k epoch on Mac |
| Fixed-label adversarial pairs, SecAlign-style (Path 1) | Kaggle T4×2, or Mac with ≤400-token bases | + symmetric KL between clean and injected copies | ~2x a single run | ~2x |
| K-member LoRA ensembles; seq 1–2k (Path 1) | Kaggle (one member per T4) or Modal | PEFT + bitsandbytes on CUDA | cloud | cloud |
| Calibration RL (Path 3, last) | Kaggle or Modal, ≤1.5B | only if temperature scaling leaves a gap | cloud | cloud |
| Temperature scaling, Batch Calibration, conformal, all evaluation | **Mac only** | needs only logits | small | minutes |

Kaggle gives about 30 GPU hours a week (T4×2 or P100, up to 9 h per session) ([Kaggle docs](https://www.kaggle.com/docs/efficient-gpu-usage)). Modal's free tier gives $30 a month, about 37 L4-hours ([Modal pricing](https://modal.com/pricing)). A T4 is probably not much faster than the Mac for 4B LoRA (our estimate). **The cloud's value is parallel unattended hours and escaping the Qwen3.5 memory bug, not raw speed.** To bring adapters back, merge in PEFT and re-quantize with `mlx_lm.convert`. The MLX↔PEFT converter is still an open PR ([unsloth-zoo #957](https://github.com/unslothai/unsloth-zoo/pull/957)), and `mlx_lm.fuse --export-gguf` supports only Llama/Mistral-style models ([LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)). After any conversion, check the option probabilities on 50 examples (max |Δp|), then refit the temperature.

## 4. Keeping the robustness checks inside an agent's latency budget

### Budget per guarded call, weighted by how often we escalate

Published guardrails set the bar. Lakera's detectors aim for about 50 ms p95 per check (via a secondary source, [futureagi](https://futureagi.com/blog/best-lakera-guard-alternatives-2026/)). NVIDIA found that one LLM safety rail added 0.38 s, and extra rails running in parallel added little more ([NVIDIA](https://developer.nvidia.com/blog/measuring-the-effectiveness-and-performance-of-ai-guardrails-in-generative-ai-applications/)). pi-warden, a Jev-based tool-call guard, takes about 0.3 s per judgment. It skips read-only calls completely and held 143 of 19,695 actions ([pi-warden](https://github.com/DevMortimer/pi-warden)). The lesson: **what matters is the average per guarded call, weighted by the escalation rate.** If 98% of calls finish in about 20 ms and 2% take 2 s, the mean is about 60 ms. That is inside Jev's 57–218 ms range, even though the deep path is slow.

| Tier | What runs | Settles | Latency target | Basis |
|---|---|---|---|---|
| **T0** | Exact decision cache; provenance gate / Cedar policy on typed fields; read-only allow-list | most calls | <5 ms | code (E) |
| **T1** (in parallel on ANE/CPU) | Model2Vec router; Prompt Guard 2 per 512-token segment of untrusted fields; ModernBERT anomaly score per span | clear cases | 10–40 ms | A100 19–92 ms; Mac (E) |
| **T2 fast path** | Qwen3.5-0.8B or Reranker-0.6B readout on cached session prefix + tool-call delta | confident allow/deny | 100–300 ms p50 | Kev M5 28 ms + delta prefill (E) |
| **T3 deep path** | 4B/9B readout + two-signal gate (LOSO on flagged spans) + polarity/paraphrase twins | close or high-stakes calls, 1–3% (E) | 1–3 s p95 | formula below (E) |
| **T4** | Human ("ask") | "not decided" | — | — |

**Escalate to T3 only when all three conditions hold** (from the pipeline notes; the numbers are our judgment). First, the provenance rule has not already settled the call. Second, some untrusted span is present. Third, the calibrated T2 score is within a margin δ of the threshold, *or* the tool is irreversible (Fever Mode raised). The gate is deny-biased (`rule_out`), and that helps a lot. **A confident deny never needs LOSO.** Only an "allow" that leans on untrusted text does, because the attack is to talk the gate into yes. The provenance rule must sit *before* the cascade. Otherwise attackers will aim for the fast path.

### LOSO: prune first, reuse the prefix, use a small proxy

The deep path costs roughly **(number of ablations × average untrusted tail in tokens) ÷ prefill speed**. Order the prompt as trusted prefix (policy, schema, trusted fields), then untrusted spans, then a short question at the end. Removing span *i* then reuses the cache up to *i* and re-reads only the tail. Three published tricks shrink the number of ablations. AttriBoT approximates exact leave-one-out at **more than 300x lower cost**. It combines cache reuse (~1.6x), coarse-to-fine grouping (paragraph and sentence scores correlate at R = 0.97) and a smaller same-family proxy model ([AttriBoT, arXiv 2411.15102](https://arxiv.org/html/2411.15102v1)). ContextCite needs only about 32 random ablations, whatever the number of spans ([arXiv 2409.00729](https://arxiv.org/pdf/2409.00729)). It only pays off for long documents (Stack B), and its random masks match the secret-seed idea (ATK-5). The two-signal gate adds a third saving: ablate only spans that T1 already flagged as anomalous.

A worked estimate: a tool call with a 500-token untrusted tail. The 0.8B proxy runs 8 ablations at about 250 average tail tokens each, which is about 0.7 s. Then 4B confirms the top 3, which is about 0.9 s. **The total is about 1.6 s (E).** The same check with a 2k-token tail and no pruning, on 4B, takes 6 s or more (E). **Keeping untrusted tails short is the biggest latency lever.** Truncate tool output, keep the head and tail (as pi-warden does), and segment by provenance. Do **not** use learned prompt compression such as LLMLingua-2 on untrusted spans ([arXiv 2403.12968](https://arxiv.org/abs/2403.12968)). An attacker can shape what the compressor keeps, and the decisive span we report must come from the original input.

Two security notes. First, removal-based attribution scores at chance (about 50%) when a planted span restates something the model already believes. Removing it changes nothing ([arXiv 2607.23804](https://arxiv.org/html/2607.23804)). **Such spans must be held on provenance alone**, not on decisiveness. Second, never cache verdicts by semantic similarity. Embedding-collision attacks hijacked 86% of semantic-cache hits ([CacheAttack, arXiv 2601.23088](https://arxiv.org/html/2601.23088v1)). Use exact-match keys only: hash of the canonical tool call, policy version, trusted-state hash and model hash.

## 5. Cheapest robustness and calibration per unit of compute and labels

### Ranked list (benefit ÷ cost)

"Compute" is the multiplier over one gate pass. "Labels" means human labels. No row was measured on Apple Silicon.

| Rank | Technique | Priority | Path | Benefit (evidence) | Compute | Labels |
|---|---|---|---|---|---|---|
| 1 | **Fail-closed readout**: read label logits; any parse failure → deny / not decided | 1 | 0 | A parser that defaulted to score 0 caused most of the 54.65% bypass on a Llama-3.1-8B monitor ([arXiv 2602.05066](https://arxiv.org/pdf/2602.05066)) | 0 | 0 |
| 2 | **Provenance-typed inputs + deterministic policy** (untrusted fields can never authorize) | 1 | 0 | Qwen2.5-7B ASR 25.8% → 4.2%, and 2.6% under an adaptive attack; utility 45% → 26% ([arXiv 2606.26479](https://arxiv.org/html/2606.26479v1)) | ≈0 | 0 (days of engineering) |
| 3 | **Temperature scaling** refit per quant file and cache mode; evaluate with ECE_sweep | 2 | 0 | Main calibration fix; JevLite ECE 0.052 ([arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)); ECE_sweep is the least-biased estimator at small n ([arXiv 2012.08668](https://arxiv.org/pdf/2012.08668)) | 1.0x | ~200–500 to fit (E), ~1,000 to evaluate |
| 4 | **Batch Calibration** on a *frozen, clean* batch; option-order prior (PriDe) | 2 | 0 | +8 points average accuracy on PaLM 2-S from ~10 unlabeled inputs ([arXiv 2309.17249](https://arxiv.org/abs/2309.17249)); PriDe prior from ~5% of samples ([arXiv 2309.03882](https://arxiv.org/pdf/2309.03882)) | ~1.0x | 0 |
| 5 | **Cascade with calibrated deferral** + exact-match cache | 3 (speed) | 0 / 4b | FrugalGPT-style savings of up to 98% (secondary, [Portkey](https://portkey.ai/blog/implementing-frugalgpt-smarter-llm-usage-for-lower-costs/)) | <1x on average | uses the rank-3 labels |
| 6 | **Fixed-label adversarial training, SecAlign-style** | 1 | 1 | Optimization-free ASR → 0%, GCG 2–15%; 20% of the data beat StruQ trained on all of it ([arXiv 2410.05451](https://arxiv.org/html/2410.05451v1)) | one LoRA run | 0 (synthetic) |
| 7 | **Two-signal gate with pruned LOSO** (AttriBoT-style) | 1 + 2 | 0 / 2 | Names the decisive span; >300x cheaper than exact LOO ([arXiv 2411.15102](https://arxiv.org/html/2411.15102v1)); **not yet tested on gating** | 4–8 tail prefills, deep path only | shares the attack set |
| 8 | **Threshold-tuned Prompt Guard 2** on untrusted fields | 1 | 4b | AgentDojo ASR 17.6% → 7.5% at ~1% utility cost ([arXiv 2505.03574](https://arxiv.org/pdf/2505.03574)); **caught 1% at default thresholds, 99% (86M) after retuning** ([dev.to](https://dev.to/rudratosh/i-tested-10-prompt-injection-detectors-on-629-real-ai-agent-attacks-291h)) | +20–90 ms | ~300–500 in-context examples |
| 9 | **Conformal "not decided"** on the calibrated score | 2 | 0 | Coverage guarantee | 1.0x | ~1,000 |
| 10 | **SNGP head** on the ModernBERT tier | 2 | 4b | ECE 0.014 against 0.013 for a deep ensemble; OOD AUROC 0.969; 17.4 against 84.5 ms/example ([arXiv 2006.10108](https://arxiv.org/pdf/2006.10108)) | ~1.7x | retrain the head |
| 11 | **Frozen-feature head seed ensemble** (disagreement → not decided) | 2 | 4b / 1 | Cheap disagreement signal; probes calibrate well ([medRxiv](https://www.medrxiv.org/content/10.1101/2025.09.17.25336018v2.full.pdf)) | ~1x | same labels |
| 12 | **LoRA ensemble M = 3** (shared base) | 2 | 1 | Better AUROC and a disagreement signal; little ECE gain on its own ([BLoB, arXiv 2406.11675](https://arxiv.org/pdf/2406.11675)) | 3x adapter compute | 0 extra |
| 13 | Laplace-LoRA (post-hoc) | 2 | 1 | Large ECE gains on some tasks, failures on others ([arXiv 2406.11675](https://arxiv.org/pdf/2406.11675)) | ~1x | validate per task |
| 14 | BLoB / MC dropout | 2 | 1 | BLoB good; MC dropout barely helps | 5–10x | retrain |
| 15 | Calibration RL | 2 | 3 | Needed only for delayed outcomes | high | — |
| — | **Avoid:** prompt-only defenses; ≤9B chain-of-thought auditors | — | — | Sandwich defense still 38% ASR ([arXiv 2410.05451](https://arxiv.org/html/2410.05451v1)); 7–8B auditors bypassed at 37–95% ([arXiv 2602.05066](https://arxiv.org/pdf/2602.05066)) | — | — |

The pattern is clear. **The layers that survived adaptive attacks are the deterministic ones outside the model** (ranks 1–2). Detector-plus-auditor stacks fall when attacks are tuned against the whole pipeline ([arXiv 2510.09023](https://arxiv.org/abs/2510.09023)). Batch Calibration has one attack risk: an attacker who controls many inputs in a live batch can shift the bias estimate. So use a frozen reference batch. Exposed probabilities also help an attacker optimize. Round them to 2 decimals as Jev does, and rate-limit.

**Spend human labels on evaluation, not training.** Training labels can come from the local teacher, from prompted labeling functions (19.5% fewer errors than zero-shot prompting ([arXiv 2205.02318](https://arxiv.org/abs/2205.02318))) and from synthetic fixed-label attack pairs. Humans label the disagreements. The statistics are strict. Zero successes in 300 attacks supports ASR ≤ 1% at 95% confidence ("rule of three"). Detecting a drop from 10% to 5% ASR needs about 435 attacks per arm, fewer with paired tests. Beating Jev's 59% is easy to show with 100 attacks. Claiming "near zero" needs 300 or more *adaptive* attacks per family.

## Known blockers

| Blocker | Effect | Workaround |
|---|---|---|
| [mlx #3539](https://github.com/ml-explore/mlx/issues/3539): Qwen3.5 linear-attention (Gated DeltaNet) training OOM above 512 tokens | 4B LoRA at 1,024 tokens >32 GB | Keep seq ≤512; wait for [mlx-lm PR #1870](https://github.com/ml-explore/mlx-lm/pull/1870) (open); try `mlx-train-perf`; or use Kaggle |
| Fail-open parsing ([arXiv 2602.05066](https://arxiv.org/pdf/2602.05066)) | A free-text judge plus a lenient parser means silent "allow" | Logit readout; every error → deny / not decided; add a unit test |
| Qwen3-Reranker GGUF scores wrong in llama.cpp ([#16407](https://github.com/ggml-org/llama.cpp/issues/16407)) | Near-zero rerank scores | Run it in mlx-lm |
| `cache_prompt` changes logprobs ([#28368](https://github.com/ggml-org/llama.cpp/issues/28368)) | Calibration drifts between modes | Fit the temperature in the production mode |
| LoRA on `linear_attn` faults the GPU ([mlx-swift-lm #561](https://github.com/ml-explore/mlx-swift-lm/issues/561)); Qwen3.5-9B LoRA crash ([mlx-lm #1206](https://github.com/ml-explore/mlx-lm/issues/1206)); Unsloth Studio VJP errors ([#6002](https://github.com/unslothai/unsloth/issues/6002)) | Training fails | Target full-attention q/k/v/o and MLP only; no 9B training on the Mac |
| PyTorch MPS has no Gated DeltaNet kernels ([Kev PR #43](https://github.com/jaredpalmer/kev/pull/43)); unbounded MPS graph cache ([HF](https://huggingface.co/docs/transformers/en/perf_train_special)) | 4–7x slower Qwen3.5 on MPS; memory creep | MLX for decoders; MPS only for encoders, with bucketed shapes |
| MLX↔PEFT converter still open ([unsloth-zoo #957](https://github.com/unslothai/unsloth-zoo/pull/957)); `fuse --export-gguf` supports only Llama-style models | Cloud adapters don't load directly | Merge in PEFT, then `mlx_lm.convert`; logit-diff check |
| Default GPU wired limit ~18 GB, reset on reboot | Large teacher plus stack will not fit | Load the teacher alone; script the `sysctl` |
| llama-server `/slots` unsafe for production; hybrid-model prefix caching fragile ([#13606](https://github.com/ggml-org/llama.cpp/discussions/13606)) | Lost or incorrect session caches | Prefer an in-process mlx-lm prompt cache (`save_prompt_cache`) |
| MLX 0.31.2 broke three frameworks ([SiliconBench](https://arxiv.org/pdf/2609.19169)); gpt-oss slow in MLX ([#858](https://github.com/ml-explore/mlx-lm/issues/858)) | Silent regressions | Pin versions; gpt-oss on llama-server |
| Prompt Guard 2 at default thresholds catches ~1% of agent attacks | False sense of safety | Retune the threshold on our in-context set. **Licence not verified in our notes; Meta ships Llama-family models under its own licence, not Apache/MIT, so check it against GOAL.md** |

## Measure first on our Mac (week 1)

**Measured on an M4 Pro:** prefill and decode for Qwen3-0.6B, Llama-3.2-1B/3B, Gemma-4-E2B, Qwen3-30B-A3B and Gemma-4-26B-A4B at 128–2,048 tokens (BaseRT, 16-core, 24 GB). Also Llama-2-7B F16 prefill (381 tok/s, old build). Also Qwen3.5-35B-A3B 8-bit on a **64 GB** M4 Pro (SiliconBench), and the Gated DeltaNet per-layer memory in PR #1870 (M4 Pro 64 GB). **Estimated from other hardware:** every Qwen3.5 number, every cached-branch latency (from M5), the training memory (from M4 Max), all ANE numbers (from M2 and M5 Pro), all detector and calibration costs (from A100 or RTX), and all training times. The four experiments below turn the key estimates into measurements. Each feeds the Shared evaluation harness.

| # | Experiment | How | Decides |
|---|---|---|---|
| 1 | **KLD / flip / ECE per quant** | Qwen3.5-0.8B/4B/9B and Reranker-0.6B at BF16, Q8_0, Q6_K, Q5_K_M, Q4_K_M, MLX 8-bit and 4-bit DWQ. Use `llama-perplexity --kl-divergence` on generic text, then option-letter KLD, flip rate, ECE_sweep and Brier on ~1,000 gating items. Report the 99.9th-percentile KLD too | Which file we ship (gate: KLD ≤ 0.01, flips ≤ 1%, \|ΔECE\| ≤ 0.01) |
| 2 | **Prefill at depth** | `llama-bench -d` and mlx-lm at 2k / 4k / 8k / 16k / 32k for 0.8B / 4B / 9B; plus cache save/load time at 4k–32k | Whether the 4B fast path works; the max session size |
| 3 | **Per-question cost, K ∈ {1, 4, 16, 64}** | Kev-style fork on a cached 2k and 16k prefix; also K LOSO ablations with 250 / 500 / 2k-token tails; also GPU prefill + ANE encoder at the same time | The T2/T3 budget; how many checks fit in 1–3 s |
| 4 | **Thermal test** | High Power mode, on AC power, after a reboot; 3 warm-ups, 10 runs (median, p95); cold vs 10-minute sustained 4B prefill loop with `sudo powermetrics --samplers gpu_power,thermal` | Whether sustained agent sessions throttle. Current sources contradict each other and none measured this ([LLM Configurator](https://llmconfigurator.com/en/guides/troubleshooting/macbook-thermal-throttling-llm)) |

## Conclusion

The M4 Pro does not limit *what* we can build. It limits *where the cost goes*. On this machine, being hard to fool is cheap, because the strongest defenses (provenance, a fail-closed readout, deny-biased escalation) are code, not model size. Being honest is also cheap, because precision is almost free at these model sizes and temperature scaling costs one parameter. Speed is where the budget really goes, and it depends on one engineering habit: read the session once and keep untrusted tails short. Our earlier plan made one wrong assumption. Path 2 (the read-once engine) looked like weeks of later work. Kev's MLX fork and mlx-lm's prompt cache make it an early Path 0 building block, and the Mac's latency depends on it.

The build order stays Path 0 → 4b → 1 → 2 → 3, but its content moves. Path 0 should ship the fail-closed readout, the provenance gate, 8-bit files and a cached prefix from day one. Path 4b supplies the parallel T1 tier (ModernBERT with an SNGP head, a threshold-tuned detector, Model2Vec). Path 1 is limited by the Qwen3.5 training bug more than by RAM. So its first real job is SecAlign-style fixed-label training at ≤512 tokens, with longer runs on Kaggle. The biggest open risk is untested, not unknown: no one has measured whether the two-signal gate actually stops fake evidence on a small gate model. The fabricated-evidence set and the four experiments above are the next step.
