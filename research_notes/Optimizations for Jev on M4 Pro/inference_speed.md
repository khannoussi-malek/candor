# Inference speed for a prefill-heavy, many-questions decision engine on a MacBook M4 Pro (24 GB)

Scope note: earlier reports already cover llama-server prefix caching and uncapped logprobs, mlx-lm, vllm-metal, gpt-oss-20b on M4 Max (1,277 tok/s prefill), M5 prefill being 3.3–4x faster than M4, and EmbeddingRWKV state reuse. These notes add measured M4 Pro numbers and the "read once, fork per question" mechanics. Almost all numbers below are single-stream, warm, short-context (≤2k) benchmarks; nobody has published an M4 Pro number at 8k–32k for the exact workload.

## 1. Measured prefill throughput on M4 Pro (and M4 / M4 Max) by runtime and model size

### Takeaway
On an M4 Pro (16-core GPU, 24 GB), prefill for small dense models is compute-bound and nearly identical across llama.cpp, MLX and native Metal runtimes: about 4,000–5,000 tok/s for Qwen3-0.6B, about 2,500–2,800 for a 1B, and about 850–940 for a 3B at Q4 or Q8. Quantization barely changes prefill speed. MoE models (Qwen3-30B-A3B Q4) only reach about 400–840 tok/s, and there the choice of runtime matters (up to 1.8x). The M4 Max has about twice the prefill compute of the M4 Pro. The M5 generation is a much bigger jump.

### Cited Findings
- **BaseRT paper, primary M4 Pro benchmark (Apple M4 Pro, 16 GPU cores, 24 GB, 273 GB/s; llama.cpp commit b9630 June 2026 Metal defaults; MLX 0.31.2 / mlx-lm defaults).** Prefill tok/s at pp128 / pp512 / pp2048 — [BaseRT, arXiv 2607.00501](https://arxiv.org/pdf/2607.00501):
  - Qwen3-0.6B Q4: llama.cpp 4,796 / 4,993 / 4,075; MLX 3,843 / 4,658 / 4,439; BaseRT 4,331 / 4,690 / 3,680. Q8 is within about 1–5% of Q4.
  - Llama-3.2-1B Q4: llama.cpp 2,612 / 2,728 / 2,489; MLX 2,451 / 2,817 / 2,714.
  - Llama-3.2-3B Q4: llama.cpp 919 / 871 / 864; MLX 879 / 919 / 934. Q8: llama.cpp 907 / 932 / 840.
  - Gemma-4-E2B Q4: llama.cpp 1,238 / 1,292 / 1,209 (not supported in MLX). At Q8, llama.cpp drops to about 916–983 while BaseRT keeps about 1,125–1,187.
  - **MoE** Qwen3-30B-A3B Q4: llama.cpp 407 / 668 / 601; MLX 415 / 664 / 720; BaseRT 738 / 838 / 721. Gemma-4-26B-A4B Q4: llama.cpp 414 / 609 / 558; MLX 464 / 639 / 644; BaseRT 659 / 721 / 626. Q8 20B+ models do not fit in 24 GB.
  - Authors: dense prefill "is compute-bound, so each runtime saturates the GPU's matmul units and the throughputs converge". MLX pulls ahead of BaseRT from pp512 onward on dense models. The MoE gap is largest at short prompts and closes by pp2048. Prefill standard deviation is below 10%.
  - Decode tg128 on the same M4 Pro, for scale: Qwen3-0.6B Q4 at 297 (llama.cpp), 344 (MLX) and 465 (BaseRT) tok/s; Qwen3-30B-A3B Q4 at 81, 83 and 84 tok/s.
  - uzu (Mirai), which routes some work through MPSGraph and possibly the ANE, beat BaseRT on prefill by 4–13% on Qwen3-0.6B and by 1–3% on Llama — [BaseRT §4.5](https://arxiv.org/pdf/2607.00501).
- **llama.cpp Apple Silicon table (Llama-2-7B, llama-bench PP512, older build 8e672ef):** M4 base 10-core GPU (120 GB/s): F16 230, Q8_0 224, Q4_0 221 tok/s. M4 Pro 16-core (273 GB/s): F16 381 tok/s. M4 Pro 20-core: F16 464 tok/s. Q4_0 TG128 is about 50 tok/s on both. M4 Max 40-core (546 GB/s): F16 PP512 923 tok/s, Q4_0 TG128 83 tok/s. M3 Max 40-core: about 567–589 tok/s. M5 Max 40-core (614 GB/s, build c1d0e7a, Aug 2026): F16 PP512 3,158 tok/s — [llama.cpp #4167](https://github.com/ggml-org/llama.cpp/discussions/4167). (Only some cells were extracted. The build is old for the M4 rows, so absolute numbers undercount current llama.cpp, but the chip ratios hold.)
- **Qwen3.5-35B-A3B 8-bit on an M4 Pro Mac mini with 64 GB** (not our 24 GB; this model does not fit in 24 GB at 8-bit). Wall time for prefill at a 512 / 4,096 / 16,384-token context: llama.cpp 0.88 / 5.63 / 25.0 s; mlx_lm 1.32 / 4.96 / 22.8 s; EXO 1.24 / 4.47 / 18.8 s. That is roughly 580–870 tok/s at 4k and about 650–870 tok/s at 16k — [SiliconBench, arXiv 2609.19169, Table 4](https://arxiv.org/pdf/2609.19169).
- Earlier-report figure for context: gpt-oss-20b on an M4 Max with 36 GB in llama.cpp gives 1,277 tok/s prefill. MLX prefill was about 1.5x slower than llama.cpp in that test — [llama.cpp #15396](https://github.com/ggml-org/llama.cpp/discussions/15396); [mlx-lm #858](https://github.com/ml-explore/mlx-lm/issues/858). On current builds, BaseRT's M4 Pro data shows MLX roughly equal to llama.cpp on dense models and on the 30B-A3B MoE at pp2048.
- **Flash attention:** llama.cpp's Metal FA helps prefill at long context, cuts attention memory, and is a prerequisite for quantized KV cache (`-fa 1 --cache-type-k/v q8_0`). One cited on/off pair is "prefill 118 vs 71, decode 11.5 vs 5.5" with no hardware stated — [search summary of Medium "Tune llama.cpp on Apple Silicon: 7 Flags"](https://medium.com/@michael.hannecke/tuning-llama-cpp-on-apple-silicon-843f37a6c3dc) (the page returned 403, so the hardware and model are unverified). On an M5 Max, PP512 with `-fa on` fell from about 799 tok/s at depth 0 to 27 tok/s at 256K depth — [search summary citing apple-silicon-arena / Contra Collective](https://github.com/hoodini/apple-silicon-arena) (unverified which source holds the number).

### Inferences
- Rough M4 Pro (16c) prefill for our candidate sizes, interpolated from the BaseRT tables by parameter count: Qwen3-0.6B about 4,500 tok/s; about 1.7B at 1,600–2,000; 3–4B at 650–900; 8–9B dense at 300–450 (the #4167 Llama-7B F16 figure of 381 tok/s is consistent). This is an estimate, not a measurement.
- Time to read a 2k-token state once: 0.6B about 0.45 s, 3–4B about 2.3–3 s, 9B about 5–7 s, 30B-A3B Q4 about 2.8–3.3 s. For a 32k state, multiply by at least 16 and add attention slowdown at depth. That means about 8–10 s at 0.6B and more than 45 s at 4B. **Jev's roughly 100 ms is only reachable on this Mac for a 0.6B-class model on short states, or with a state that is already cached.**
- Quantization is a memory decision, not a speed decision, for our workload: Q4 and Q8 prefill are within a few percent. Pick Q8 or bf16 when it fits, for logprob fidelity.
- The MoE (30B-A3B Q4) prefills about as fast as a 3B dense model, but at about 17–18 GB it leaves little headroom in 24 GB (see the earlier "tight fit" note).
- The 20-core M4 Pro gives about 20% more prefill than the 16-core (464 vs 381 in #4167). The M4 Max 40c gives about 2x the 20c M4 Pro. Prefill scales with GPU cores, not bandwidth.

### Gaps
- No published M4 Pro prefill numbers at 8k–32k depth for Qwen3/Qwen3.5 0.6B–9B (`llama-bench -d` or `pp512 @ d16000`). This is the most important missing number, and we must measure it ourselves.
- No verified M4 Pro FA on/off, `-b`/`-ub` or threads sweep. Threads should not matter much with full GPU offload (llama.cpp docs convention), but I found no measurement.
- vllm-metal prefill tok/s on M4 Pro is not published. SiliconBench's main track ran on an M5 Pro.
- Qwen3.5 hybrid (Gated DeltaNet) prefill speeds on M4 Pro in llama.cpp vs MLX are not published.

## 2. Prefix/prompt caching and KV reuse: read the state once, fork per question

### Takeaway
Every major Mac runtime can cache the state prefix. The biggest measured wins come from caching the state and then running all question branches as one batch against a copied prefix. Kev on MLX measured a cached-state decision (5 questions) at 28 ms for 0.8B and 136 ms for 4B on an M5 (32 GB), against 149 and 721 ms for a new state. Saving and restoring the KV cache to disk turns a cold re-read into a file load (for example 1.4 s vs 9.9 s).

### Cited Findings
- **Kev PR #43 (MLX backend), Apple M5 with 32 GB, bf16, 5 questions with 3 options each, ~270-token state, median of 10.** Kev-0.8B: MLX new state 149 ms, cached state 28 ms; torch MPS 1,062 / 276 ms. Kev-4B: MLX 721 / 136 ms; torch MPS 3,302 / 847 ms. A 3-question README example took about 25 ms on a cached state for 0.8B. Mechanism: "the state prefix is an mlx-lm prompt cache (KV + conv/recurrent state); branches run as one right-padded batch on a replicated copy". MPS has no Gated DeltaNet kernels, so torch runs reference code for Qwen3.5. A fix that stopped recomputing the state for each question on the hybrid torch path cut 0.8B, 5 questions, from 1,011 to 413 ms. MLX bf16 vs fp32 torch parity: max |Δp| 0.024 on 4B with 0 argmax flips. MLX's fp32 GPU matmul is a reduced-precision fast path (about 1e-3 relative) — [jaredpalmer/kev PR #43](https://github.com/jaredpalmer/kev/pull/43).
- **SemIf-OpenJev on an M5 with 24 GB, Qwen3.5-4B BF16:** a warm direct decision with a ~140-token prompt takes about 0.26 s on MLX vs 0.6 s on PyTorch MPS. One prefill plus 21 suffixes takes 9.1 s on MLX vs 16.4 s on MPS. The first forward (shader compile) takes about 7 s on MLX and 8 s on MPS. Peak memory on MLX is about 8.6 GB — [SemIf-OpenJev APPLE_SILICON.md](https://github.com/TheoLeeCJ/SemIf/blob/master/docs/APPLE_SILICON.md).
- **llama-server:** `cache_prompt` (default true) reuses a slot's KV cache so that "the common prefix does not have to be re-processed, only the suffix that differs". `-np N` splits `-c` across N slots (for example, `-c 1024 -np 2` gives two slots of 512 each). `id_slot` pins a request to a slot. `-sps` (default 0.5) sets the similarity threshold for picking a slot and was reported to switch slots unpredictably. With more distinct prompts than slots, cached contexts are overwritten. `--slot-save-path` with `/slots` save/restore persists KV to disk, but `/slots` is flagged unsafe for production. SWA models such as Gemma need `--swa-full` — [llama.cpp discussion #13606](https://github.com/ggml-org/llama.cpp/discussions/13606).
- Other flags: `--cache-reuse` (KV shifting across shared chunks) and `--cache-ram` + `--cache-idle-slots` (keep more prompt cache resident) — [7minai](https://7minai.com/how-to-fix-llama-server-kv-cache-reuse/); [Jesse Quinn on --cache-ram on Apple Silicon](https://jessequinn.info/blog/llama-cpp-cache-ram-prompt-caching).
- **Disk restore measurement** (RTX 2080 Ti 22 GB, not a Mac; Qwen3.6-27B hybrid): cold re-prefill of a 5k chat took 9.9 s vs 1.4 s restored (7x). Saving took 211 ms for about 219 MB (4k tokens) and loading took 87 ms. Size is about 2.7 GB for 50k tokens. Saving is manual (`POST /slots/<id>?action=save|restore`). You cannot save when an mmproj is loaded — [ai-muninn](https://ai-muninn.com/en/blog/kv-cache-disk-restore-7x).
- **mlx-lm:** `mlx_lm.cache_prompt --prompt-cache-file x.safetensors`, then `generate --prompt-cache-file` treats the cached prompt as a prefix. The Python API has `save_prompt_cache` / `load_prompt_cache` — [mlx-lm README](https://github.com/ml-explore/mlx-lm/blob/main/README.md). An open PR persists the server's LRU prompt cache to disk (one safetensors per prompt plus manifest.json) — [mlx-lm PR #1405](https://github.com/ml-explore/mlx-lm/pull/1405). omlx ships an SSD-backed prefix cache by default — [SiliconBench](https://arxiv.org/pdf/2609.19169).
- Earlier-report caveat still applies: toggling `cache_prompt` changes logprobs in llama.cpp, so calibrate in the cache mode used in production — [llama.cpp #28368](https://github.com/ggml-org/llama.cpp/issues/28368).
- Prefix caching gives "up to 93% TTFT reduction for cached prefixes" (source aggregate, no hardware stated) — [7minai](https://7minai.com/how-to-fix-llama-server-kv-cache-reuse/).

### Inferences
- The latency budget has two separate parts: **(a) the one-time state read**, set by prefill tok/s (section 1), and **(b) the per-decision cost on a cached state**, which is small. On an M4 Pro, expect Kev's M5 cached numbers to be 1.5–3x slower. That puts a 0.8B at about 40–90 ms and a 4B at about 200–400 ms per 5-question group. This is an inference: Apple says M5 prefill is 3.3–4x M4 (earlier report), but short batched branches are not purely compute-bound.
- For agent gating, the same session state (system prompt, tool schemas, policy) repeats across tool calls. Cache that stable prefix permanently (disk plus RAM), and prefill only the new tool-call delta. Most calls then never pay the multi-second full read.
- KV size limits how many states stay resident. A rough, Qwen3-class estimate for 4B at bf16 KV is on the order of 100+ KB per token, so a 32k state is several GB. Use a q8_0 KV cache (needs FA) or a hybrid or linear model (Qwen3.5 Gated DeltaNet keeps a fixed recurrent state plus a few attention layers) to keep states small. This is not measured.

### Gaps
- No measured M4 Pro numbers for slot save/restore time, or for MLX prompt-cache load time at 4k–32k.
- No vllm-metal prefix-caching speedup numbers on Mac. Automatic prefix caching exists in vLLM generally, but I found no Mac measurement.
- Hybrid-model prefix caching in llama-server is reported as fragile (needs `--swa-full` or checkpoints). Quantified reliability is unknown.

## 3. Batching many questions at once: parallel slots, continuous batching, tree masks

### Takeaway
The right shape is one prefill of the state into sequence 0, a KV copy (fork) of that prefix into N branch sequences, and one batched decode of all question suffixes, reading one logit row per branch. Kev does this in MLX, and a llama.cpp fork implements it as `prompt_suffixes` via `llama_memory_seq_cp` under `--kv-unified`. For concurrent requests, vllm-metal is the only Mac server shown to scale throughput while keeping first-token latency low.

### Cited Findings
- **llama.cpp fork (latentarts), `prompt_suffixes`:** "the prefilled sequence 0 is copied into up to N-1 branches with llama_memory_seq_cp and all suffixes are decoded in one batched llama_decode, reading one logit row per branch". Children copy the prefix KV "a cell-reference copy under --kv-unified" — [latentarts/llama.cpp PR #1](https://github.com/latentarts/llama.cpp/pull/1) (seen only via a search snippet; the page failed to load, so no timings were verified).
- Mainline llama.cpp batches coupled sequences that share tokens (`seq_cpl`) — [DeepWiki, llama.cpp batch pipeline](https://deepwiki.com/ggml-org/llama.cpp/3.5-batch-processing-pipeline); see also [llama.cpp #4130](https://github.com/ggml-org/llama.cpp/discussions/4130).
- Kev's MLX path runs branches "as one right-padded batch on a replicated copy" of the prompt cache, which is the cheapest way even for a fresh request — [Kev PR #43](https://github.com/jaredpalmer/kev/pull/43).
- The earlier-report measurement from openjev still stands: 21 questions ran in 1.02 s as direct logits vs 5.33 s as JSON generation (RTX 3090) — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev).
- **Concurrent serving (SiliconBench, Apple M5 Pro 64 GB, Qwen3.5-0.8B chat, 100 prompts per level):** at c=1, TTFT p50 is 68 ms for llama.cpp, 64 ms for vllm-metal and 182 ms for mlx_lm. At c=16, vllm-metal gives 456 tok/s out with TTFT p50 131 ms, vllm-mlx 318 / 430 ms, llama.cpp 296 / 3,064 ms, omlx 213 / 3,332 ms and mlx_lm 144 / 1,238 ms. vllm-metal uses packed prefill and paged KV with prefill and decode in the same pass. It is "the only stack above 2x on both splits" on Qwen3-0.6B. Padded batching in mlx_lm wastes memory and triggered macOS page compression on a 32 GB M1 Pro — [SiliconBench](https://arxiv.org/pdf/2609.19169).
- Hydragen (shared-prefix attention decomposition) and BatchLLM (global prefix sharing) are the GPU-side research for this pattern — [Hydragen, arXiv 2402.05099](https://arxiv.org/pdf/2402.05099); [BatchLLM, arXiv 2412.03594](https://arxiv.org/pdf/2412.03594). I found no Metal implementation of a tree-mask kernel.

### Inferences
- Question branches are short (about 15–60 tokens each, per the earlier Hume token count). So 20 branches are about 300–1,200 tokens of batched "prefill with a long KV prefix". On a 4B model on an M4 Pro, that is roughly 0.5–1.5 s by throughput alone, less if attention to a shared prefix is not recomputed. Keep question templates short and put the option markers at the end.
- A single-process engine (MLX, or llama.cpp via libllama/llama-cpp-python with `seq_cp`) is simpler and faster than N llama-server slots. With slots, each slot holds its own copy of the state KV unless `--kv-unified` is used.
- A tree or 2-D attention mask (all branches in one sequence, each masked to see only the prefix and itself) avoids copying KV at all. It is possible in MLX with a custom mask, but I found no Mac benchmark for it.

### Gaps
- No M4 Pro measurement of per-branch cost vs branch count (1 / 5 / 20 / 50 branches) at 2k and 16k state depth.
- No public timings for the latentarts `prompt_suffixes` fork.

## 4. Speculative decoding (brief)

### Takeaway
It is irrelevant for the main path. We read option-token probabilities from one forward pass and generate almost nothing. It only matters if we add generated explanations.

### Cited Findings
- Decode speeds on M4 Pro (tg128, Q4): Qwen3-0.6B at about 300–465 tok/s and Qwen3-30B-A3B at about 81–84 tok/s — [BaseRT](https://arxiv.org/pdf/2607.00501). Short reason-code text of about 30 tokens therefore costs about 0.1–0.4 s without speculation.

### Inferences
- Skip speculative decoding. Reason codes should be typed readouts (more branches), not generated text.

### Gaps
- I found no M4 Pro speculative-decoding measurement and did not search for one, since it is out of scope for this workload.

## 5. Encoders and rerankers on Mac (ANE / Core ML / MLX / MPS)

### Takeaway
The ANE is fast and power-efficient for fixed-shape encoders up to about 1k tokens. ModernBERT-ANE runs at 3.0 TFLOP/s and 2.1 W at 1024 tokens, and eeANE is 2–3x faster than MPS. The ANE does not suit 8k contexts or models over about 1B parameters. For Qwen3-Reranker-0.6B (a decoder), MLX on the GPU is the path. Its prefill is the Qwen3-0.6B figure, about 4,000–5,000 tok/s on an M4 Pro, which is about 0.1 s per 512-token pair unbatched. PyTorch MPS is 3–7x slower.

### Cited Findings
- ModernBERT-base on the ANE: 3.0 TFLOP/s and 2.1 W at 1,024 tokens. Capped at 1,024 tokens. The ANE requires fp16 weights and activations, and conversion needs QuaRot/SpinQuant-style rotations to tame 20–30k outlier activations. Outputs do not exactly match bf16/fp32. Only the MLM head is supported, and shapes are not enumerated — [smpanaro/ModernBERT-AppleNeuralEngine](https://github.com/smpanaro/ModernBERT-AppleNeuralEngine).
- eeANE (ModernBERT, BERT and XLM-R embedders and cross-encoders, OpenAI-compatible server) on an M2 Mac mini with 16 GB: up to about 13,600 effective tok/s for embeddings (2–3x MPS), and a 36-document rerank in about 2.0–5.6 s (2–8x faster than MPS). The GPU sits idle, and energy per token is 2.6–3.8x better than MPS. Buckets are 128/512/1024 for embeddings and 512/1024 for rerankers. Models over about 2 GB (about 1.07B params) fall back to CPU. There is no sliding window beyond the largest bucket. The first compile takes tens of seconds, and later loads take 0.2–0.8 s — [eeANE](https://github.com/xhighhongo41/eeANE).
- ModernBERT's unpadding and FlashAttention-varlen gains depend on GPU kernels, and ModernBERT-style kernels are poorly optimized in PyTorch CPU on the Mac — [search summary, Bekko Embedding arXiv 2607.25180](https://arxiv.org/pdf/2607.25180) (not verified in full text).
- MLX vs MPS for Qwen3-0.6B: MLX BF16 decode is 134.8 tok/s vs 41.8 tok/s on PyTorch MPS BF16 (hardware per source) — [arXiv 2511.05502, via search summary](https://arxiv.org/pdf/2511.05502). An MLX build of Qwen3-Reranker-0.6B exists — [mlx-community/Qwen3-Reranker-0.6B-mxfp8](https://huggingface.co/mlx-community/Qwen3-Reranker-0.6B-mxfp8).
- Earlier report: Core ML/ANE decoders used 3–8x less memory but ran at about half the GPU decode rate — [apple-silicon-llm-bench](https://github.com/john-rocky/apple-silicon-llm-bench).

### Inferences
- A cheap first tier could be an ANE ModernBERT or XLM-R cross-encoder at ≤1k tokens. It runs alongside the GPU decoder, so the two tiers do not compete for GPU time. Long states would need chunking, which also fits the isolate-then-aggregate robustness idea.
- The Qwen3-Reranker-0.6B on MLX, as a Noul tier, estimated on an M4 Pro: about 0.1 s for a 512-token pair and about 0.5 s for 2k, unbatched. Cached-prefix reuse applies as in section 2.

### Gaps
- No M4 Pro latency for Qwen3-Reranker-0.6B or for ModernBERT at 2k–8k tokens on any backend.
- No ONNX Runtime CoreML EP measurements found for ModernBERT on M4. This was not searched separately, given the tool budget.

## 6. Thermal throttling, power modes, and how to benchmark

### Takeaway
There is no good measured data on M4 Pro MacBook Pro throttling under LLM prefill. The sources available are marketing or "characterisation" pages that contradict each other. Measure it ourselves: run cold vs 10-minute sustained tests with `powermetrics`, in High Power mode, on AC power, and report warm medians.

### Cited Findings
- Contradictory, low-quality claims. One says the MacBook Pro "sustains peak performance indefinitely" and an M4 Pro mini stays under 80 °C with no throttling overnight. Another says M3 Pro / M4 Pro throttle harder than Max chips after 5–15 minutes — [search summaries of willitrunai / heyuan110 / ayodesk pages](https://willitrunai.com/blog/macbook-air-m4-vs-pro-m4-for-local-llms). LLM Configurator's example (42.6 → 19.8 tok/s after 10 minutes) is labeled by the page itself as "our characterisation from the physics and from community reports, not measurements". It recommends running the same prompt cold and at 10 minutes and monitoring GPU power and die temperature with `powermetrics` — [LLM Configurator](https://llmconfigurator.com/en/guides/troubleshooting/macbook-thermal-throttling-llm).
- Benchmark hygiene from primary sources: BaseRT reports prefill standard deviation below 10% and decode below 3%, at pp128–pp2048 and tg128 — [BaseRT](https://arxiv.org/pdf/2607.00501). The first forward pass includes Metal shader compilation (about 7–8 s for Qwen3.5-4B on an M5), so discard it — [SemIf-OpenJev](https://github.com/TheoLeeCJ/SemIf/blob/master/docs/APPLE_SILICON.md). Use `llama-bench -d` ("pp512 @ d20000") to measure prefill at a given KV depth — [search summary, llama-bench guides](https://ewams.net/?date=2026%2F04%2F26&view=How_to_Benchmark_AI_Performance_with_llama-bench_%28llama.cpp%29). SiliconBench samples memory each second with `metalstat` and sets Metal's `recommendedMaxWorkingSetSize` hint. MLX 0.31.2 broke three frameworks, so pin versions — [SiliconBench](https://arxiv.org/pdf/2609.19169). Memory pressure (padding waste) triggered macOS page compression and slowdowns on a 32 GB machine — [SiliconBench](https://arxiv.org/pdf/2609.19169).

### Inferences
- Prefill is compute-bound, unlike decode, so it heats the GPU harder than the decode-focused "no throttling" anecdotes suggest. Burst-style gating (short prefill bursts between agent steps) probably avoids sustained throttling. Long 32k reads repeated back to back may not.
- On 24 GB, the default Metal working-set limit (about 65–75% of RAM) and macOS memory compression are a bigger practical risk than heat. Keep model plus KV well under about 16 GB.
- Suggested benchmark protocol: plugged in, High Power mode, fresh reboot, pinned versions, 3 warm-up runs, then 10 measured runs with the median and p95. Report cold (first-call) and warm times separately, plus a 10-minute sustained run with `sudo powermetrics --samplers gpu_power,thermal`. Sweep state length (1k/4k/16k/32k) × branch count (1/5/20) × model (0.6B/1.7B/4B/9B/30B-A3B).

### Gaps
- No measured M4 Pro MacBook Pro 14"/16" sustained prefill numbers, and no High Power vs Automatic comparison, were found.
