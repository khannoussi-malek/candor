# Alternative neural architectures and on-device AI for a Jev-like typed decision model (MacBook M4 Pro, 24 GB)

Scope note: this deliberately skips items already covered in `reports/Deepening Jev clone knowledge.md` (Qwen3.5 logprob readout, rerankers, ModernBERT/Laya, llama.cpp/mlx-lm/vllm-metal, mlx-rl, gpt-oss-20b on M4 Max as a teacher). Research done 2026-09-26, about 20 tool calls.

## Apple's on-device stack (Foundation Models, Core ML/Core AI, ANE, MLX): can a typed decision model run there, and what are the limits?

### Takeaway
Apple's Foundation Models (FM) framework gives a free, private ~3B model with typed outputs (`@Generable` Swift structs/enums, now also a Python SDK and an `fm` CLI on macOS 27), but it is a **typed-generation** tool, not a **probability-readout** tool: I found no public API that returns token/option probabilities, so it cannot deliver Jev's calibrated `P(option)` directly. Adapter training needs a 32 GB Mac (so not this 24 GB machine), and the 26.x adapter toolkit is not compatible with OS 27. The ANE is a good home for small fixed-shape encoder classifiers (BERT-style), and a poor home for long-context decoders (512–4096 token caps, about half GPU decode speed).

### Cited Findings
**Foundation Models framework**
- On-device model is ~3B parameters, optimized for Apple silicon with KV-cache sharing and 2-bit quantization-aware training — [Apple FM Tech Report 2025, arXiv 2507.13575](https://arxiv.org/pdf/2507.13575); [Apple ML Research](https://machinelearning.apple.com/research/introducing-apple-foundation-models)
- Guided generation is constrained decoding driven by a `@Generable` macro on Swift structs or enums, so output is always a valid Swift type — [WWDC25 "Meet the Foundation Models framework"](https://developer.apple.com/videos/play/wwdc2025/286/)
- WWDC26: on-device model "rebuilt from the ground up", better at logic and tool calling; new `model.contextSize` and `model.tokenCount(for:)` APIs; vision input; Private Cloud Compute model with **32,000-token context** and reasoning levels, free for developers under 2M first-time downloads — [WWDC26 "What's new in the Foundation Models framework"](https://developer.apple.com/videos/play/wwdc2026/241/)
- WWDC26 also adds: a `LanguageModel` protocol so any model can back a session (open-source `MLXLanguageModel` and `CoreAILanguageModel` backends, plus Anthropic/Google packages), a macOS 27 `fm` CLI, a **Foundation Models Python SDK** (`apple_fm_sdk`), an Evaluations framework, and the core framework open-sourced to run on Linux — [WWDC26 session 241](https://developer.apple.com/videos/play/wwdc2026/241/)
- Adapter training toolkit: LoRA with frozen base; **Mac with Apple silicon and at least 32 GB memory** (or Linux GPU), Python 3.11+; adapters are **~160 MB** each; each adapter works with **one specific system-model version** and must be retrained for every version; production deployment needs the `com.apple.developer.foundation-model-adapter` entitlement (Account Holder request); toolkit 26.0.0 is "the last release" and **not compatible with OS 27 and later**; model assets may be used only to train adapters — [Apple Foundation Models adapter toolkit page](https://developer.apple.com/apple-intelligence/foundation-models-adapter/)
- A public example of FM adapter training for a structured-extraction task (NOTAM parsing) exists — [SF50-TOLD/Model-Training](https://github.com/SF50-TOLD/Model-Training)

**ANE and Core ML / Core AI**
- M4 ANE: marketed 38 TOPS, ~19 TFLOPS FP16, ~2.8 W peak, ~32 MB on-chip SRAM; throughput drops ~30% when a matmul working set exceeds SRAM (2048² → 4096²); INT8 weights are converted to FP16 before math, so INT8 gives no compute speed-up; Core ML adds 2–4× overhead on small ops; typical LLM contexts capped at 512–2048 tokens (some 4096); best fit named as "BERT classifiers designed for fixed-input architectures" — [InsiderLLM ANE guide](https://insiderllm.com/guides/apple-neural-engine-llm-inference/)
- ANEMLL on M4: Llama 3.2 1B at 47–62 tok/s, 8B at ~9.3 tok/s at ~2 W, vs MLX GPU 8B at ~93 tok/s at ~20 W; 8B used 500 MB in ANEMLL vs 8 GB in MLX — [InsiderLLM](https://insiderllm.com/guides/apple-neural-engine-llm-inference/); project: [ANEMLL](https://www.anemll.com/), [anemll-bench](https://github.com/Anemll/anemll-bench)
- M4 Max same-harness decode: Qwen3.5-2B at 291.9 tok/s (MLX-Swift Q4), 149.7 (llama.cpp Q4_K_M), **35.0 (Core ML/ANE INT8)**; "CoreML/ANE trades throughput for memory: 3–8× less peak working set … at roughly half the decode rate"; ANE KV context depth limit of 1,024 tokens in the Gemma 4 E2B test; the bench also covers Apple's new **Core AI** runtime (iOS/macOS 27). MIT licence — [john-rocky/apple-silicon-llm-bench](https://github.com/john-rocky/apple-silicon-llm-bench)
- Someone reports running 4B+ models on the ANE for local agents — [pradeep.md](https://pradeep.md/2026/03/30/apple-neural-engine-local-llm-agents.html) (not read in full)

### Inferences
- **FM as a Jev backend: only a weak "Path A".** A `@Generable enum` gives a guaranteed-valid Choice answer, but without probabilities the only way to get a distribution is to sample N times (costly, coarse). Useful as a free extra judge/teacher or as a baseline, not as the calibrated core.
- The 24 GB M4 Pro **cannot train FM adapters locally** (32 GB minimum), and the OS 27 break means any adapter bet has a short shelf life. Not worth building on.
- The `LanguageModel` protocol + `MLXLanguageModel` is interesting in reverse: a custom Jev-like MLX model could be exposed to Swift apps through Apple's own session API.
- **ANE fit for a decision model:** a fixed-shape encoder (≤512 tokens, e.g. a distilled DeBERTa/ModernBERT cross-encoder "state+question → option logits") is the natural ANE workload — low power, tiny memory, and prefill-shaped rather than decode-shaped. Jev's 32k-token state is far beyond ANE's practical window; long states would need chunking or the GPU.
- Since Jev-style readout is **prefill-only** (no decoding), the ANE's weak decode speed matters less than its prefill throughput, but I found no published ANE *prefill* tok/s for M4 Pro.

### Gaps
- No evidence found of a logprob / token-probability API in Foundation Models (WWDC25 or WWDC26). Not confirmed absent; worth checking the `GenerationOptions`/`Transcript` docs directly.
- On-device model size/context after the WWDC26 rebuild not stated in the session summary (on-device context size exposed only via API).
- How adapters work on OS 27 (new toolkit? none?) — Apple page only says 26.0.0 is last.
- No ANE prefill numbers for encoders on M4 Pro; no "MLX 2026 updates" source read beyond runtime benchmarks (M5 prefill gains are already in the background report).

## State-space, linear-attention and hybrid models: long-context cost, "read once, reuse state" for many questions, classification quality

### Takeaway
Recurrent/linear models turn Jev's "read state once, answer many isolated questions" into a **constant-size state copy**: cache the state after the document, then run each question from a copy of it. EmbeddingRWKV shows this exact pattern for reranking (5.4–44.8× faster than FlashAttention-2 transformer rerankers, gap grows with document length). Hybrids (Granite-4.0-H, Falcon-H1, Nemotron-3 Nano, Qwen3-Next-style GDN) run fast on M-series in MLX, but prefix/position-independent caching for them is still immature in serving stacks.

### Cited Findings
- **EmbeddingRWKV (Jan 2026):** caches RWKV matrix-valued document states offline; reranking processes only query tokens against the cached state, "completely decoupling inference cost from document length"; sizes 0.1B/0.4B/1.4B (rerankers 90M–1.3B); **5.4×–44.8× speedup** vs Transformer rerankers with FlashAttention-2 (44.8× at 4,096 tokens); MTEB-English 66.41 (1.4B); NanoBEIR NDCG@10 71.58; state memory ≈ 32/T of a KV cache; states from a *base RWKV LM* can be reused directly for reranking — [arXiv 2601.07861](https://arxiv.org/html/2601.07861v1)
- RWKV-7 "Goose": dynamic state evolution; state edits at each token; state is far more memory-efficient than KV caches — [arXiv 2503.14456](https://arxiv.org/pdf/2503.14456)
- Recurrent states have a capacity limit: oversized/under-trained states "lead to the inability to forget" and length generalization issues — [Stuffed Mamba, arXiv 2410.07145](https://arxiv.org/html/2410.07145v4)
- **LinearKV (Jul 2026):** hybrid LLMs expose only a fixed-size state, so token-KV caching tricks (concatenate chunks, recompute a few tokens) do not transfer; a single cached state as initializer recovers up to 92% of full quality on two Gated-DeltaNet hybrids and 86.8% on a Mamba-2 hybrid (exact state composition collapses to 46.6% on Mamba-2); TTFT 0.46× of full prefill; LongBench/RULER 8K–32K — [arXiv 2608.11231](https://arxiv.org/pdf/2608.11231)
- Serving stacks are still adding hybrid prefix caching: SGLang RFC for budgeted tail-replay of Mamba/GDN state in its radix cache — [sglang #40865](https://github.com/sgl-project/sglang/issues/40865); vLLM fork PR for Mamba prefix caching — [askliar/vllm PR 10](https://github.com/askliar/vllm/pull/10); llama.cpp users hit full prompt re-processing with SWA/hybrid models — [particula.tech](https://particula.tech/blog/prompt-reprocessing-swa-hybrid-models-kv-cache)
- **Hybrid Mamba-2 speed on M4 Max (256-token decode):** Granite-4.0-H 350M 521.7 tok/s (MLX) vs 282.5 (llama.cpp); Granite-4.0-H 1B 275.8 vs 141.9; Falcon-H1 1.5B 300.0 vs 147.5; Nemotron-3 Nano 4B 176.8 vs 88.4 — [apple-silicon-llm-bench](https://github.com/john-rocky/apple-silicon-llm-bench)

### Inferences
- **Best architectural match to Jev's shape.** With a transformer, "state once, N questions" needs a shared KV prefix (grows with state length, 32k tokens of KV per request). With RWKV/Mamba, you snapshot one fixed-size state (MBs) after the state tokens and fork it per question; each branch costs only the question tokens. Question isolation is automatic (each fork is independent). This is what EmbeddingRWKV already does for rerank.
- In MLX this is easy to hand-roll for pure recurrent models (copy the cache object per branch); for hybrids, the few full-attention layers still need a shared KV prefix, which mlx-lm prompt caching can do. Serving engines (llama.cpp, SGLang, vLLM) are less reliable here today.
- **Listwise options:** Jev scores options jointly. A recurrent model can do this by putting all options in the question suffix and reading one marker per option, same as the transformer design.
- Quality risk: recurrent state capacity limits recall of specific facts deep in a 32k state (Stuffed Mamba). Hybrids with some attention layers are the safer bet for "find the clause on page 40" questions.
- Candidate backbones for M4 Pro 24 GB: Granite-4.0-H 350M/1B (Apache-2.0 per IBM; not verified here), Falcon-H1 0.5–1.5B, Nemotron-3 Nano 4B, EmbeddingRWKV/RWKV-7 0.1–1.4B. All fit easily and are fast.

### Gaps
- No published classification/calibration (ECE) comparison of SSM/hybrid vs transformer of the same size on Jev-like typed questions.
- No M4 Pro (vs M4 Max) numbers; no prefill tok/s at 8k–32k for hybrids on Mac.
- Licences of Falcon-H1 (TII licence), Nemotron-3 (NVIDIA open model licence) and EmbeddingRWKV (paper says "open-source") not checked on the model cards.
- Qwen3-Next / Jamba / Zamba on Mac: no benchmark source read.

## Diffusion / non-autoregressive LMs (LLaDA, Dream, Mercury, Gemini Diffusion): relevance for parallel typed answers

### Takeaway
Low relevance for the core readout. Jev's answers are one-position probability readouts that a single forward pass already produces in parallel; diffusion LMs speed up *multi-token generation*, which Jev does not do. They run on Mac (Fast-dLLM-mlx for Dream), but add iterative steps with no gain for Choice/Score questions.

### Cited Findings
- LLaDA: 8B masked diffusion model trained from scratch, rivals LLaMA3-8B; generates by iteratively predicting masked tokens — [LLaDA demo](https://ml-gsai.github.io/LLaDA-demo/), [ML-GSAI/LLaDA](https://github.com/ML-GSAI/LLaDA)
- Dream 7B is initialized from Qwen2.5-7B and continually pretrained as a diffusion LM — [MacPaw Fast-dLLM-mlx](https://research.macpaw.com/publications/fast-dllm-mlx)
- **Fast-dLLM-mlx** runs Dream-style diffusion LMs on Apple Silicon with KV-cache reuse and confidence-based parallel token finalization — [MacPaw/Fast-dLLM-mlx](https://github.com/MacPaw/Fast-dLLM-mlx)
- Apple's own DiffuCoder masked diffusion code model — [apple/ml-diffucoder](https://github.com/apple/ml-diffucoder)
- Mercury (Inception Labs): 1,100+ tok/s on H100 for Mercury Coder Mini — [arXiv 2506.17298](https://arxiv.org/pdf/2506.17298); Mercury 2.5 (Sep 2026) ~1,107 tok/s on NVIDIA GPUs, cloud-only — [AI/TLDR](https://ai-tldr.dev/models/mercury-2-5/) (secondary source)

### Inferences
- Where diffusion *could* matter: joint, mutually consistent answers (e.g. fill all Noul/Score slots of a form at once so they agree, fixing Jev's P(noul) ≠ 1 − P(not noul) inconsistency). But a masked LM can do a one-step version of that already — and the background report's consistency-loss idea is cheaper.
- Bidirectional attention in masked diffusion LMs is closer to an encoder cross-encoder; a single denoising step at mask positions is effectively an MLM classifier. Not a new capability.
- The background report already rated a diffusion "parallel sampler" as less likely for Jev itself because 200 options cost the same as 2.

### Gaps
- No calibration/classification results for diffusion LMs found. Gemini Diffusion not researched (cloud-only, not usable on Mac anyway).

## Tiny and efficient models: sub-100M classifiers, static embeddings, 1.58-bit, early exit

### Takeaway
Useful as a **fast first tier** in a cascade, not as a Jev replacement: static embeddings (Model2Vec) keep ~85–95% of the source model's quality at up to 500× CPU speed; early-exit classifiers (DeeBERT/PABEE) spend fewer layers on easy inputs with a tunable patience knob; BitNet b1.58 2B runs ~45 tok/s on an M2 CPU with 55–70% less energy but is a generator, not a classifier, and gives little benefit on a Mac that already has a strong GPU.

### Cited Findings
- Model2Vec distills a sentence transformer into static token vectors: up to 500× faster, 15–50× smaller, retaining ~85–95% of original performance; >30,000 sentences/s on CPU; loses word order and context — [MinishLab/model2vec](https://github.com/MinishLab/model2vec); [DEV post by authors](https://dev.to/pringled/model2vec-making-sentence-transformers-500x-faster-on-cpu-and-15x-smaller-4k2b); [AI/TLDR](https://ai-tldr.dev/learn/embeddings-vector-databases/vectors-in-production/model2vec-static-embeddings/)
- A comparison found plain scikit-learn baselines up to 6× faster than static embeddings on Colab CPU — [Wasserblat, Medium](https://moshewasserblat.medium.com/scikit-learn-up-to-x6-faster-than-static-embedding-1659680e44ca); linear classifiers remain a strong, often-forgotten baseline — [arXiv 2306.07111](https://arxiv.org/pdf/2306.07111)
- PABEE: internal classifier at each layer; stops when predictions stay unchanged for a patience window; better accuracy than other early-exit methods at equal speed-up; trade-off tunable without retraining — [PABEE, NeurIPS 2020](https://cseweb.ucsd.edu/~jmcauley/pdfs/nips20.pdf); DeeBERT uses entropy thresholds — [OdeBERT, ACM TALLIP](https://dl.acm.org/doi/10.1145/3587464); F-PABEE extends to multi-label — [arXiv 2305.11916](https://arxiv.org/pdf/2305.11916)
- BitNet b1.58 2B4T: 2.4B params, 4T training tokens — [HF card](https://huggingface.co/microsoft/bitnet-b1.58-2B-4T); bitnet.cpp on Apple M2 CPU: up to 5.07× over llama.cpp, 55.4–70.0% energy reduction — [arXiv 2410.16144](https://arxiv.org/pdf/2410.16144); ~45 tok/s on M2 CPU — [secondary, Medium](https://medium.com/data-science-in-your-pocket/bitnet-b1-58-2b4t-pushing-the-boundaries-of-efficient-on-device-llms-fe4c084bd4c0); [microsoft/BitNet](https://github.com/microsoft/BitNet)

### Inferences
- **Cascade design ("spend compute only on hard cases")**: tier 0 Model2Vec + logistic head per frequent question type (microseconds); tier 1 small encoder/hybrid with early exit; tier 2 Qwen/MoE readout. Route by calibrated confidence. This is the practical version of adaptive computation and works well on one Mac. It only applies to repeated question types with training data, not Jev's open-ended zero-shot questions.
- Early exit breaks batched prefix sharing (different branches stop at different layers), so its speed gain in a batched Jev-style pass is smaller than in single-input benchmarks.
- BitNet's gains are CPU-centric; on an M4 Pro the GPU path with 4-bit MLX is already fast. Low priority.

### Gaps
- No calibration (ECE) numbers for Model2Vec or early-exit classifiers; early-exit papers are mostly 2020–2023 BERT-era, no 2026 LLM-scale early-exit classifier on Mac found.
- No Model2Vec benchmarks on Apple Silicon specifically.

## Mixture-of-experts on Mac within 24 GB (Qwen3.6-35B-A3B, gpt-oss-20b)

### Takeaway
Both fit but only just. Qwen3.6-35B-A3B at Q4 needs ~20 GB and decodes ~32 tok/s on an M4 Pro (MLX); gpt-oss-20b is the more comfortable fit. For a readout model, prefill speed is what matters, and I found no reliable M4 Pro prefill numbers; 24 GB leaves little room for a 32k-token KV cache.

### Cited Findings
- Qwen3.6-35B-A3B: ~32 tok/s decode on M4 Pro via MLX; ~20 GB at Q4; "tight fit" on 24 GB with little KV headroom; M4 Max 48 GB ~44 tok/s recommended — [willitrunai](https://willitrunai.com/blog/qwen-3-6-vram-requirements); [LLMCheck M4 Max 42 tok/s](https://llmcheck.net/models/qwen-36-35b-a3b-on-m4-max/); [Silicon Score](https://siliconscore.com/models/qwen3-6-35b-a3b/)
- Qwen3.5-35B-A3B in MLX fits in 19.5 GB — [willitrunai](https://willitrunai.com/blog/qwen-3-5-mlx-apple-silicon-guide)
- gpt-oss-20b on M4 Pro 24 GB: 38–48 tok/s decode estimated — [modelfit.io](https://modelfit.io/blog/best-llm-macbook-pro-m4-pro-24gb/); contradicted by another source claiming ~150–170 tok/s on an M4 Pro Mac mini 24 GB — [runaihome](https://runaihome.com/blog/gpt-oss-20b-local-ai-hardware-guide-2026/). Both are blog estimates; the 150–170 figure looks implausible given M4 Max measures 92.4 tok/s ([llama.cpp #15396](https://github.com/ggml-org/llama.cpp/discussions/15396), in background report).

### Inferences
- MoE is a good **quality-per-latency** choice for the teacher or a Path-A readout backend (3B active ≈ small-model speed, 35B knowledge), but on 24 GB the macOS GPU wired-memory limit (by default a fraction of RAM; adjustable via `sysctl iogpu.wired_limit_mb`) plus KV cache makes 35B-A3B at Q4 marginal. gpt-oss-20b (~12–13 GB at MXFP4, my estimate) or a Q3 35B-A3B is the realistic choice.
- M4 Pro prefill is roughly half an M4 Max's (fewer GPU cores; our inference): estimate ~600 tok/s for gpt-oss-20b from the 1,277 tok/s M4 Max figure, i.e. ~50 s for a 30k-token state vs Jev's ~0.2 s. Mac latency parity with Jev on long states is not reachable with a 20–35B model.

### Gaps
- No measured M4 Pro prefill tok/s for either MoE; no measured memory ceiling behaviour at 24 GB with 32k context.

## Hyperdimensional computing, neuromorphic and other exotic approaches

### Takeaway
No real evidence. I found no benchmark where hyperdimensional computing or neuromorphic methods approach transformer quality on text classification; recent HDC work targets graphs and edge sensors. Not worth pursuing for Jev.

### Cited Findings
- Search for HDC vs BERT text-classification benchmarks returned none; nearest HDC work is graph classification (VS-Graph) — [arXiv 2512.03394](https://arxiv.org/pdf/2512.03394)
- Hyperbolic FastText variants (HyperText) exist as lightweight text classifiers, a geometry trick rather than HDC — [arXiv 2010.16143](https://arxiv.org/pdf/2010.16143)

### Inferences
- If a non-neural cheap tier is wanted, linear classifiers over TF-IDF or Model2Vec features are the evidence-backed option ([arXiv 2306.07111](https://arxiv.org/pdf/2306.07111)).

### Gaps
- Neuromorphic text classification (spiking LMs such as SpikeGPT) not searched due to the tool budget; no Mac-relevant hardware anyway.
