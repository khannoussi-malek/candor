# Open-source tooling for a Jev-like typed decision model on Apple Silicon (as of Sep 2026)

## Which Mac runtimes expose token logprobs / top-k logprobs, and how?

### Takeaway
llama.cpp `llama-server` is the most complete Mac option today: OpenAI-style `logprobs`/`top_logprobs`, native `n_probs`, prompt caching on by default, parallel slots with continuous batching, and GBNF/JSON-schema constraints, all in one binary. Ollama (0.12.11 and later) and LM Studio (0.3.39 and later, GGUF engine) also return logprobs, but both cap `top_logprobs` at 20. mlx-lm's server returns 1 to 10 top logprobs. vllm-metal (v0.28.0, released 22 Sep 2026) is the newest option, with vLLM's scheduler, paged KV, prefix caching and structured outputs on Macs.

### Cited Findings
**llama.cpp (llama-server)**
- `n_probs`: if > 0, the response includes the probabilities of the top N tokens for each generated token (default 0). `post_sampling_probs` returns probabilities after the full sampling chain (`prob` from 0 to 1 instead of `logprob`). OAI-compatible endpoints return `logprobs`/`top_logprobs`. — [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- `/completion` accepts arrays of prompts, and prompts given as token-ID arrays or mixed token/string arrays. `/tokenize` has `with_pieces`. — [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- There is a PR to return prompt-token logprobs when `echo=true` (for lm-eval-style scoring of prompt tokens). Its merge status was not verified. — [llama.cpp PR #27537](https://github.com/ggml-org/llama.cpp/pull/27537)
- Ollama's closed PR notes that llama.cpp's `n_probs` accepts large values (it proposed widening to 200). — [Ollama PR #18580](https://github.com/ollama/ollama/pull/18580); [Ollama issue #18590](https://github.com/ollama/ollama/issues/18590)

**Ollama**
- Since v0.12.11, both `/api/generate` and the OpenAI-compatible API return token log probabilities. Parameters are `logprobs: true` and `top_logprobs: N`. — [Ollama generate docs](https://docs.ollama.com/api/generate); [Ollama issue #16117](https://github.com/ollama/ollama/issues/16117)
- `top_logprobs` is capped at 20 by server validation in `server/routes.go`, even though neither the llama.cpp backend nor the native MLX/CUDA runner needs that cap. Issue opened 22 Sep 2026 asking for 100; now closed, resolution unclear. — [Ollama issue #18590](https://github.com/ollama/ollama/issues/18590)
- PR #18580 proposed `logprob_tokens` (logprobs for caller-named tokens regardless of rank), explicitly for "single-forward-pass classification/routing over a fixed answer set". It was closed unmerged in favour of raising the cap. — [Ollama PR #18580](https://github.com/ollama/ollama/pull/18580)

**LM Studio**
- The Open Responses API returns logprobs plus candidate tokens. `top_logprobs` ranges from 0 to 20. Requires LM Studio 0.3.39 and up-to-date engines. — [LM Studio blog: Open Responses](https://lmstudio.ai/blog/openresponses)
- Per the nowledge-mem issue, the Jev-style protocol works in LM Studio with GGUF models, but LM Studio's MLX runtime "currently lacks `top_logprobs` support". — [nowledge-mem issue #128](https://github.com/nowledge-co/nowledge-mem/issues/128)

**mlx-lm (`mlx_lm.server`)**
- `logprobs` is an integer from 1 to 10. The response includes `token_logprobs`, `tokens` and `top_logprobs` (a list of lists). Endpoints are `/v1/chat/completions` and `/v1/models`. With a quantized KV cache (`--kv-bits`) the server handles one request at a time and does not batch. — [mlx-lm SERVER.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/SERVER.md)
- `batch_generate()` has logprob data internally but throws it away. Issue #1358 (June 2026, open, no maintainer reply) asks for `return_logprobs=True`. — [mlx-lm issue #1358](https://github.com/ml-explore/mlx-lm/issues/1358)
- omlx (an OpenAI-compatible MLX frontend) accepts `logprobs`/`top_logprobs` but returns empty `logprobs.content`. Open bug. — [omlx issue #1549](https://github.com/jundot/omlx/issues/1549)
- mlc-llm also has a reported bug with incorrect server logprobs. — [mlc-llm issue #3130](https://github.com/mlc-ai/mlc-llm/issues/3130)

**vllm-metal**
- A vLLM hardware plugin for Apple Silicon that uses MLX as its main compute backend. First official release, v0.28.0, came out 22 Sep 2026. It brings the V1 scheduler, paged KV cache, chunked prefill, prefix caching (including GDN recurrent state for hybrid models), structured outputs, LoRA, GGUF, MTP speculative decoding, embeddings and reranking. Requires macOS 15 or later. Install with `brew tap vllm-project/vllm-metal …; brew install vllm-project/vllm-metal/vllm-metal; vllm serve …`. — [vLLM blog, 2026-09-22](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0); [vllm-metal docs](https://docs.vllm.ai/projects/vllm-metal/en/latest/)
- Benchmarks on Qwen3.6-35B-A3B 4-bit, packed vs. padded batching: similar prompts 3.87 s vs 4.52 s; mixed prompts 3.64 s vs 10.99 s (−67%). SiliconBench on an M5 Pro 64 GB with 4.6K-token input: lowest TTFT and end-to-end latency at concurrency 2 and 4. Hardware tested: M1 Pro, M1 Max, M2 Max, M5 Pro. — [vLLM blog](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0)
- Docker Model Runner has added vLLM (vllm-metal) support on macOS. — [Docker blog](https://www.docker.com/blog/docker-model-runner-vllm-metal-macos/)

### Inferences
- The shared cap of 20 (Ollama, LM Studio, and the OpenAI spec) is harmless for option-letter scoring with 20 or fewer options, since letters A to T all fit. For larger option sets, or tokens that fall outside the top-k, use llama.cpp's native `n_probs`, or run in-process with MLX / Transformers and read the full logit vector.
- For in-process Python on a Mac, the most flexible route is to call the model directly with mlx-lm (`load`, then one forward pass, then index logits at option-token IDs). That avoids every server's top-k cap. This is how the Jev-style MLX build reports 77 ms (see the SDK question below).
- vllm-metal's logprobs behaviour was not explicitly confirmed in the release post. Upstream vLLM supports `logprobs`, and it probably works because the frontend is upstream vLLM, but this needs a test.

### Gaps
- Exact current mlx-lm version and whether `mlx_lm.server` now accepts OpenAI `top_logprobs` above 10 on chat completions: not confirmed.
- LM Studio MLX-engine logprobs: reported missing in one issue; no official LM Studio statement found.
- Whether vllm-metal returns `prompt_logprobs` or `top_logprobs`: not verified in the sources.

## Constrained / structured decoding on Mac (Outlines, XGrammar, GBNF, Instructor, guidance, lm-format-enforcer)

### Takeaway
On a Mac, the practical choices are llama.cpp's built-in GBNF/`json_schema`/`response_format` and Outlines with its MLXLM backend (logits processors). XGrammar is the fastest engine (about 36 µs per token mask) and is what vLLM-family servers use. For Jev-style decisions, constrained decoding is mostly unnecessary: you read one next-token distribution over option letters and renormalize, so nothing outside the declared options can win.

### Cited Findings
- llama-server supports `grammar` (BNF-like GBNF), `json_schema` on `/completion` and `/v1/chat/completions`, and `response_format` (`json_object` and schema-constrained). — [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- Outlines: LlamaCpp, MLXLM and Transformers support logits processors, and MLXLM supports every form of structured generation in Outlines. The output type becomes a logits processor that masks invalid tokens to −inf before softmax. — [Outlines mlx-lm docs](https://dottxt-ai.github.io/outlines/latest/features/models/mlxlm/); [Outlines logits processors](https://dottxt-ai.github.io/outlines/latest/features/advanced/logits_processors/)
- XGrammar uses a pushdown automaton plus an adaptive token-mask cache. It is up to 3.5x faster on JSON schema and more than 10x faster on CFG than alternatives, at about 36 µs per token vs 4,000 to 9,000 µs for others (2024 measurements). — [MLC blog, Nov 2024](https://blog.mlc.ai/2024/11/22/achieving-efficient-flexible-portable-structured-generation-with-xgrammar); [XGrammar paper](https://arxiv.org/pdf/2411.15100). XGrammar-2 (2026) targets dynamic, agentic grammars. — [XGrammar-2 paper](https://arxiv.org/pdf/2601.04426)
- vllm-metal v0.28.0 lists structured outputs as supported. — [vLLM blog](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0)
- mlx-omni-server uses an OutlinesLogitsProcessor for structured output over MLX. mlx-swift-structured brings grammar-constrained decoding to MLX Swift. — [DeepWiki mlx-omni-server](https://deepwiki.com/madroidmaq/mlx-omni-server/4.7-tool-calling-and-function-parsing); [DeepWiki mlx-swift-structured](https://deepwiki.com/petrukha-ivan/mlx-swift-structured)
- The `mlx_lm.server` docs do not document JSON-schema or structured output. — [mlx-lm SERVER.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/SERVER.md)
- OpenJevPro uses "constrained decoding" for enum matching of Choice. — [OpenJevPro](https://github.com/zhangcy122/OpenJevPro)

### Inferences
- For Choice, Score (ordered levels) and Noul (true/false), a one-token answer read directly from logprobs means no grammar engine is needed, and there is zero decoding overhead beyond one forward step. Grammars matter only if you emit multi-token labels or JSON envelopes.
- Instructor is a client-side validate-and-retry layer on top of an OpenAI-compatible server. It adds retries, not probabilities, so it is a poor fit for calibrated decisions.

### Gaps
- No current (2026) Mac benchmarks were found for guidance, lm-format-enforcer or Instructor overhead. XGrammar's standalone Mac/MLX integration status was not confirmed.

## Scoring N options efficiently and sharing a prefix across many questions

### Takeaway
The standard pattern is: one prompt containing the state, the question and lettered options; `max_tokens: 1`, `temperature: 0`, `logprobs: true`, `top_logprobs: 20`; then renormalize the probabilities of the option letters. Put the shared state first so the KV/prefix cache is reused across questions. Alternatively, pack several questions into one sequence. On Mac, llama.cpp (`cache_prompt`, slots, `/slots` save/restore) and vllm-metal (prefix caching, paged KV) provide the caching.

### Cited Findings
- The Jev-style wire protocol is OpenAI chat completions with `max_tokens: 1, temperature: 0, logprobs: true, top_logprobs: 20`. The client renormalizes the top logprobs for option letters at the first generated position. Verified working on LM Studio (GGUF); llama.cpp and vLLM also discussed. — [nowledge-mem issue #128](https://github.com/nowledge-co/nowledge-mem/issues/128)
- llama-server: `cache_prompt` is on by default and re-evaluates only the unseen suffix. `--cache-reuse N` allows KV-shift chunk reuse. `--parallel N` slots use continuous batching (`-cb` on by default). `--kv-unified` is a shared KV buffer across sequences. `/slots` save/restore persists KV to files. — [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md); [Discussion: host-memory prompt caching](https://github.com/ggml-org/llama.cpp/discussions/20574); [Discussion #8947: caching a system prompt](https://github.com/ggml-org/llama.cpp/discussions/8947)
- Caveat: an open issue reports that toggling `cache_prompt` alone changes computed logprobs on a plain transformer, with measurably different margins for a warm vs. cold cache. The README also warns that caching can cause nondeterminism due to batch-size differences. — [llama.cpp issue #28368](https://github.com/ggml-org/llama.cpp/issues/28368); [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
- mlx-lm server: batching is disabled with a quantized KV cache (`--kv-bits`). — [mlx-lm SERVER.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/SERVER.md)
- vllm-metal: prefix caching with conversation-history reuse, packed variable-length batching (`cu_seqlens`), and a paged KV pool with admission control. — [vLLM blog](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0)
- open-alternative-jev concatenates the questions about one context into a single token sequence, with a fixed placeholder answer between them. It relies on the vLLM prefix cache, or packing on Transformers, which gives 2.5x throughput. On RACE-H (250 passages × 4 questions) it reaches 92.9% accuracy at 4.55 questions/s, 2.3x faster than batching. Option labels must be single tokens. `permutations=2` averages two orderings to cancel position bias. — [open-alternative-jev](https://github.com/ikermoel/open-alternative-jev)
- Ollama's rejected `logprob_tokens` PR describes the limit of top-k: tokens outside the top 20 (for example "Maybe") cannot be read. — [Ollama PR #18580](https://github.com/ollama/ollama/pull/18580)
- ChoiceBench implements the Zheng et al. baseline: read next-token logprobs of the option-letter tokens in a single `score_options` call. It also has answer-order bias mitigation. lm-evaluation-harness `multiple_choice` tasks score options by the loglikelihood of the full continuation, which needs prompt logprobs or logits. — [ChoiceBench](https://github.com/cotenthusiast/choicebench); [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness)

### Inferences
- Option-letter scoring costs one prefill plus one step, whatever N is (up to 20 through the server APIs, or 26 letters in-process). Full-continuation likelihood scoring costs N extra short sequences, but they can share the cached prefix. Use it only when options can't be labelled.
- Answering many questions "in parallel" against one state on a Mac:
  - (a) llama-server with `--parallel K`: send K requests that share an identical state prefix. The first request warms the cache and the rest reuse it through the unified KV.
  - (b) vllm-metal: automatic prefix caching plus concurrent batching.
  - (c) In-process MLX: prefill the state once (`make_prompt_cache`), copy the cache per question, and run a short suffix per question.

  Given the cache-drift issue, calibrate temperature using the same caching mode you run in production.

### Gaps
- No measured Mac numbers were found for "one shared state + K questions" on llama-server vs vllm-metal. This is worth benchmarking locally.
- mlx-lm's prompt-cache APIs (`mlx_lm.cache_prompt`, `make_prompt_cache`) were not documented in the fetched sources, so their names come from general knowledge and need verifying against the installed version.

## Encoder-model serving on Mac (ONNX Runtime / CoreML, sentence-transformers on MPS)

### Takeaway
ONNX Runtime's CoreML execution provider can target the ANE/GPU, but transformers with dynamic shapes gain little. Fixed shapes, warmup, and avoiding unsupported INT8 ops are required to see speedups. No ModernBERT- or DeBERTa-specific Mac latency numbers were found.

### Cited Findings
- The CoreML EP needs macOS 10.15 or later. Devices with an ANE are recommended. — [ONNX Runtime CoreML EP docs](https://onnxruntime.ai/docs/execution-providers/CoreML-ExecutionProvider.html)
- The official ORT arm64 macOS wheels were described as CPU-only, and community wheels add CoreML. This source may be outdated; check current official wheels. — [xaviviro/onnxruntime-coreml](https://github.com/xaviviro/onnxruntime-coreml)
- M2 MacBook Pro measurements, CPU vs CoreML (ANE):
  - MobileNet v2: 12.4 ms vs 1.8 ms (6.8x faster)
  - MNIST: 0.15 ms vs 0.8 ms (slower on CoreML)
  - Kokoro 82M transformer with dynamic shapes: 280 ms vs 290 ms (no gain)

  "Model shape matters more than model size." Static shapes avoid recompilation. Cold start is 1 to 5 s, so warm up at load. — [Xybrid blog](https://www.xybrid.ai/blog/onnx-runtime-6x-faster-apple-silicon-coreml)
- INT8 ops such as ConvInteger and DynamicQuantizeLinear are unsupported in the CoreML EP and fall back to CPU silently. — [search summary of ORT/CoreML sources](https://theneuralbase.com/onnx/learn/intermediate/coremlexecutionprovider-mac/)
- vllm-metal also serves text embeddings and reranking (experimental), which can back a classifier-head approach. — [vLLM blog](https://vllm.ai/blog/2026-09-22-vllm-metal-v0-28-0)

### Inferences
- For a classifier-based Jev (encoder + head per question type), pad to fixed sequence buckets (for example 128/256/512) so CoreML compiles once. Alternatively, stay on CPU or MPS for small models. An encoder can run many (state, question) pairs as one batch.

### Gaps
- No sourced numbers were found for sentence-transformers or PyTorch MPS latency on 2026 Macs, or for ModernBERT on CoreML.

## Existing open-source Jev-like repos / SDKs

### Takeaway
Several Jev clones appeared within weeks of the launch. The most directly useful on a Mac is chaoliangUNSW's Jev-Style-Qwen3.5-2B-Decision: Apache-2.0, with GGUF and MLX builds, a reported 77 ms per decision on an M1 Max, and a client script. open-alternative-jev (Apache-2.0) has the best-documented multi-question packing and calibration, but targets HF and vLLM, not MLX.

### Cited Findings
- **chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision** (GGUF: BF16, Q8_0, Q4_K_M; plus MLX-bf16; also v2 and a 0.8B variant).
  - How it works: a LoRA on Qwen3.5-2B-Base, trained on 22k examples from SST-2, MNLI, AG News, BoolQ and SST-5 converted to typed decisions. It supports Choice, Bool and Score (expected value over ordered levels) by reading the next token as the option letter and renormalizing.
  - Accuracy and calibration: 82.3% overall accuracy, ECE 0.017 on 1,500 held-out examples. Per-task gains include MNLI 52.3→86.7% and SST-5 32.0→61.7%. The calibration temperature is folded into the final RMSNorm weight, so there is no runtime step.
  - Speed and limits: 77 ms per decision on an M1 Max via MLX bf16. Up to 26 options, or 20 through server `top_logprobs`.
  - Running it: `llama-server -hf chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-GGUF:Q8_0 --port 8080`, then `python jev_style_client.py --url http://localhost:8080`.

  — [HF model card (GGUF)](https://huggingface.co/chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-GGUF); [HF MLX-bf16](https://huggingface.co/chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-MLX-bf16); [HF v2](https://huggingface.co/chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-v2); [GitHub mirror](https://github.com/lawrence3699/Jev-Style-Qwen3.5-2B-Decision-GGUF)
- **ikermoel/open-alternative-jev** (Apache-2.0; HF Transformers and vLLM; no Mac/MPS mentioned).
  - Reads option-letter logits and renormalizes, packs multiple questions per context, and fits a temperature (MMLU ECE 5.4% → 2.1%).
  - On 2,000 typed decisions, a stock Qwen3.6-27B scores 73.7% accuracy with KL 0.27, vs Jev's reported 72.7% and KL 1.44.
  - Has CI and pinned benchmarks.

  — [open-alternative-jev](https://github.com/ikermoel/open-alternative-jev)
- **zhangcy122/OpenJevPro** (Choice / Noul / Score over vLLM or SGLang). Claims 40 to 120 ms on local vLLM and a "prompt-caching friendly" layout. Early stage: 0 stars, 19 commits. Licensed PolyForm Noncommercial, so commercial use needs a separate license. — [OpenJevPro](https://github.com/zhangcy122/OpenJevPro)
- **JonathanHHenson/open-llm-classifier**: a Jev-inspired, bring-your-own-causal-LM classifier that returns the chosen option plus a distribution. — [open-llm-classifier](https://github.com/JonathanHHenson/open-llm-classifier)
- **irthomasthomas/llm-classify**: a universal classifier using LLM logprobs (a plugin for the `llm` CLI). — [llm-classify](https://github.com/irthomasthomas/llm-classify)
- **transferwise/wise-topic**: binary and multiple-choice classifiers with probability scores from LLM logprobs, including an optional "Other". — [wise-topic notebook](https://github.com/transferwise/wise-topic/blob/main/examples/Getting%20probability%20scores%20out%20of%20LLM%20classification.ipynb)
- **nowledge-mem issue #128**: a proposal to make the TypeSafe provider in the Mem app accept local Jev-style endpoints. Currently rejected with "body does not match the decision wire". — [nowledge-mem #128](https://github.com/nowledge-co/nowledge-mem/issues/128)

### Inferences
- Lowest-effort Mac stack: `llama-server` with the Jev-Style GGUF, `--parallel N`, and prompt caching left on, plus a thin client that sends one request per question sharing the state prefix. Upgrade path: in-process mlx-lm for full-vocabulary logits and about 77 ms per decision, or vllm-metal for concurrency with prefix caching.
- open-alternative-jev's packing and permutation tricks are backend-agnostic and could be ported to mlx-lm.

### Gaps
- None of the repos report Mac latency for "K questions against one state", and no independent verification of the Jev-Style model's claimed accuracy was found. The model card figures are self-reported.
- Official TypeSafe Jev SDK internals and wire format were not examined (out of scope).
