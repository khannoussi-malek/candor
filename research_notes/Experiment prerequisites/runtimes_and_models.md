# M0 prerequisites: runtimes and models (verified 2026-09-26)

Scope: facts M0 depends on (Qwen3.5-0.8B / 4B, option-letter next-token probabilities, prefix caching, K questions per cached state, 8-bit vs 4-bit).
Method: primary sources only. That means the HF API (`/api/models/<id>?blobs=true`), model cards, GitHub source at `main` (mlx-lm commit `87b7b58`, 2026-09-24), the GitHub REST API for issues and PRs, PyPI JSON and the Homebrew formula API.
Status: **VERIFIED** = checked in the primary source. **WRONG** = the assumption was false. **UNCLEAR** = not settled by the source; test it on the machine.

---

## 1. Models

| Fact | Status | Source | Notes |
|---|---|---|---|
| Post-trained repo IDs are `Qwen/Qwen3.5-0.8B` and `Qwen/Qwen3.5-4B` | VERIFIED | https://huggingface.co/api/models/Qwen/Qwen3.5-0.8B , https://huggingface.co/api/models/Qwen/Qwen3.5-4B | There is no `-Instruct` suffix. The plain name is the post-trained model (its card says "post-trained model"). |
| Base repo IDs are `Qwen/Qwen3.5-0.8B-Base` and `Qwen/Qwen3.5-4B-Base` | VERIFIED | https://huggingface.co/api/models/Qwen/Qwen3.5-4B-Base | |
| Licence is Apache-2.0 (all four repos) | VERIFIED | cardData.license in the API responses above | |
| bf16 repo size: 0.8B = 1.77 GB, 4B = 9.34 GB | VERIFIED | HF API `?blobs=true` sum of siblings | Not needed if we use the MLX quants. |
| The models are multimodal (`image-text-to-text`, `Qwen3_5ForConditionalGeneration`, include a vision encoder) | VERIFIED | https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/README.md | Text-only use is fine. mlx-lm drops the vision weights in `sanitize()` (see §2). |
| The architecture is hybrid. 0.8B: 24 layers = 6 × (3 × Gated DeltaNet + 1 × Gated Attention). 4B: 32 layers = 8 × (3 GDN + 1 attn). Vocab 248,320, context 262,144. | VERIFIED | https://huggingface.co/Qwen/Qwen3.5-0.8B/blob/main/README.md ("Model Overview") | 75% of the layers carry recurrent state, not a KV cache. |
| Thinking default: 0.8B is non-thinking by default; the other Qwen3.5 models think by default | VERIFIED | 0.8B card (line: "Qwen3.5-0.8B operates in non-thinking mode by default"); 4B card ("operate in thinking mode by default") | For M0, pass `enable_thinking=False` to the chat template, or build the raw prompt ending right before the answer letter. |
| MLX 8-bit / 4-bit (from the post-trained model): `mlx-community/Qwen3.5-0.8B-MLX-8bit` (1.03 GB), `-MLX-4bit` (0.65 GB), `mlx-community/Qwen3.5-4B-MLX-8bit` (5.16 GB), `-MLX-4bit` (3.06 GB) | VERIFIED | https://huggingface.co/api/models/mlx-community/Qwen3.5-4B-MLX-8bit (card: `base_model: Qwen/Qwen3.5-4B`, apache-2.0, group size 64) | Converted with **mlx-vlm**, so the vision weights are included (297 of 1,221 tensors in the 4B-8bit). |
| Duplicate quants `mlx-community/Qwen3.5-{0.8B,4B}-{8bit,4bit}` exist with the same sizes | VERIFIED | https://huggingface.co/api/models/mlx-community/Qwen3.5-0.8B-8bit | The 0.8B-8bit is tagged `base_model: Qwen/Qwen3.5-0.8B-Base` (possibly mislabelled). The 4B-8bit/4bit have no licence metadata. **Prefer the `-MLX-` variants**, whose provenance is unambiguous. |
| GGUF Q8_0 / Q4_K_M exist: `unsloth/Qwen3.5-0.8B-GGUF` (Q8_0 0.81 GB, Q4_K_M 0.53 GB), `unsloth/Qwen3.5-4B-GGUF` (Q8_0 4.48 GB, Q4_K_M 2.74 GB), `ggml-org/Qwen3.5-0.8B-GGUF` (Q8_0 0.83 GB), `bartowski/Qwen_Qwen3.5-4B-GGUF` | VERIFIED | https://huggingface.co/api/models/unsloth/Qwen3.5-4B-GGUF | The mmproj (vision) files are separate and not needed for text. |
| mlx-lm supports Qwen3.5 (`mlx_lm/models/qwen3_5.py`, `gated_delta.py`) | VERIFIED | https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/models/qwen3_5.py (also present in tag v0.31.3) | `make_cache()` returns `ArraysCache(size=2)` for GDN layers (conv + recurrent state) and `KVCache` for attention layers. |
| mlx-lm loads the mlx-vlm-converted `-MLX-8bit/4bit` checkpoints cleanly | UNCLEAR | `Model.sanitize` in qwen3_5.py skips `vision_tower*` / `model.visual*` keys | The code path suggests yes. Confirm with `mlx_lm.load(...)` as step 1 of M0. Fallback: `mlx_lm.convert --hf-path Qwen/Qwen3.5-4B -q --q-bits 8` locally (needs the 9.3 GB bf16 download temporarily). |
| llama.cpp supports Qwen3.5 (`LLM_ARCH_QWEN35`, "qwen35"), classed as hybrid/recurrent, with recurrent-state rollback | VERIFIED | https://github.com/ggml-org/llama.cpp/blob/master/src/llama-arch.cpp (`llm_arch_is_hybrid`, `llm_arch_supports_rs_rollback`) | |
| Qwen3-Reranker-0.6B: repo `Qwen/Qwen3-Reranker-0.6B`, Apache-2.0, `Qwen3ForCausalLM` (plain transformer), 1.21 GB | VERIFIED | https://huggingface.co/api/models/Qwen/Qwen3-Reranker-0.6B | |
| Reranker MLX: `mlx-community/Qwen3-Reranker-0.6B-4bit` (0.35 GB, apache-2.0) and `mku64/Qwen3-Reranker-0.6B-mlx-8Bit` (community). GGUF: `ggml-org/Qwen3-Reranker-0.6B-Q8_0-GGUF` | VERIFIED | https://huggingface.co/api/models/mlx-community/Qwen3-Reranker-0.6B-4bit | Not needed for M0. |

## 2. mlx-lm

| Fact | Status | Source | Notes |
|---|---|---|---|
| Latest release is mlx-lm **0.31.3** (2026-04-22); it needs `mlx>=0.31.2`, `transformers>=5.0.0` | VERIFIED | https://pypi.org/pypi/mlx-lm/json , https://github.com/ml-explore/mlx-lm/releases | `main` is well ahead of the release (last commit 2026-09-24). |
| Python requirement: effectively **>= 3.10**. mlx-lm declares `>=3.8`, but `mlx 0.32.2` needs `>=3.10` and `transformers 5.17.0` needs `>=3.10.0`. | VERIFIED | https://pypi.org/pypi/mlx/json , https://pypi.org/pypi/transformers/json | **The system Python 3.9 will not work.** Use `uv` with Python 3.12. mlx ships `macosx_26_0_arm64` wheels. |
| Install: `uv venv -p 3.12 && uv pip install mlx-lm` | VERIFIED | PyPI | For unreleased features: `uv pip install git+https://github.com/ml-explore/mlx-lm`. |
| Next-token logits: `logits = model(mx.array([tokens]), cache=cache)` returns `[B, L, vocab]`. Take `logits[:, -1, :]`, then logsumexp to get logprobs. | VERIFIED | https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/generate.py (`generate_step` `_step`: `logprobs = logits - mx.logsumexp(logits, keepdims=True)`) | This is the simplest route for option-letter probabilities: slice the letter token IDs out of the full vector. |
| `generate_step` / `stream_generate` yield the full-vocab logprobs vector per token (`GenerationResponse.logprobs`) | VERIFIED | generate.py L267-286, L456-469 | |
| Prompt-cache API: `make_prompt_cache(model)`, `save_prompt_cache(file, cache, metadata)`, `load_prompt_cache(file)`, `can_trim_prompt_cache`, `trim_prompt_cache` | VERIFIED | https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/models/cache.py L15-139 | save/load serialize `c.state` for every cache class, ArraysCache included. |
| Incremental extension: calling the model with the same `cache` object on new tokens appends in place | VERIFIED | cache.py (`KVCache.update_and_fetch`, ArraysCache state set by the layer) | This is the basis for "read ahead". |
| **Trim does not work for Qwen3.5.** `ArraysCache` inherits `is_trimmable() -> False`, so `trim_prompt_cache` returns 0 | VERIFIED | cache.py `_BaseCache.is_trimmable`, `class ArraysCache` (no `trim`) | You cannot "answer, then trim back to the state". **Fork before appending** instead. |
| **Forking works:** `copy.deepcopy(cache)` is how mlx-lm's own `LRUPromptCache.fetch_nearest_cache` hands out copies (ArraysCache included) | VERIFIED | cache.py `LRUPromptCache.fetch_nearest_cache` (`return copy.deepcopy(cache_entry.prompt_cache)`) | Fork with `copy.deepcopy(state_cache)`, then append the question. |
| Batched fork: `type(c).merge([c]*K)` builds a batch-K cache from one cache (`KVCache.merge` returns `BatchKVCache.merge`; `ArraysCache.merge` copies the arrays) | VERIFIED | cache.py L408-411, L697-718; used exactly this way in kev PR #43 | Put K questions right-padded in one forward pass and read logits at each row's last real token. Right-padding after the last real token cannot affect earlier positions under causal attention. |
| `batch_generate(..., return_logprobs=True)` exists on `main` but **not in the 0.31.3 release** | VERIFIED | main generate.py L1910-1920 vs https://raw.githubusercontent.com/ml-explore/mlx-lm/v0.31.3/mlx_lm/generate.py (no `return_logprobs`) | It returns only the **sampled** token's logprob, which is not enough for option-letter distributions. Not needed for M0 (use a direct forward pass). |
| Issue #1358 "expose per-token logprobs from batch_generate()" is still **open** (created 2026-06-07), although `main` already has the feature | VERIFIED | https://github.com/ml-explore/mlx-lm/issues/1358 | Nothing is "dropped": `BatchGenerator` responses carry full-vocab `logprobs`. It is irrelevant if we call the model directly. |
| Batched-vs-single numerical parity for hybrid caches (does merge/pad change logits?) | UNCLEAR | | Measure it in M0: compare the K=1 fork against a K-row batch on the same questions. |

## 3. llama.cpp

| Fact | Status | Source | Notes |
|---|---|---|---|
| `brew install llama.cpp` gives **0.5.0** (MIT), with an `arm64_tahoe` (macOS 26) bottle | VERIFIED | https://formulae.brew.sh/api/formula/llama.cpp.json | The GitHub latest release tag is `v0.5.0` (2026-09-23): https://github.com/ggml-org/llama.cpp/releases |
| Native `/completion`: `n_probs` N returns `completion_probabilities[].top_logprobs` (post-softmax over raw logits when temp < 0; `post_sampling_probs` changes it) | VERIFIED | https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md (`n_probs`, L579-657) | Top-N only, not the full vocab. Use N=20+ and check the letters are present, or force them via logit_bias/grammar. |
| OpenAI endpoints: `logprobs: true` + `top_logprobs` maps to `n_probs` (default 20) | VERIFIED | https://github.com/ggml-org/llama.cpp/blob/master/tools/server/server-common.cpp L1405-1413 | |
| `cache_prompt` (default true; `--cache-prompt/--no-cache-prompt`) is documented as possibly nondeterministic | VERIFIED | server README L220, L587 | |
| `-np, --parallel N` (default -1 = auto); `-kvu, --kv-unified` (default on when slots are auto); `--kv-unified-per-slot N` | VERIFIED | server README L164-176 | |
| Slot save/restore: `--slot-save-path PATH`, `POST /slots/{id}?action=save|restore|erase`, `GET /slots` | VERIFIED | server README L225, L974-1190 | |
| Hybrid (Qwen3.5) prefix reuse uses **context checkpoints** (`--ctx-checkpoints` default 32, `--checkpoint-min-step` default 8192, `--cache-ram` default 8192 MiB). With no usable checkpoint at or below the divergence point, the server does a **full re-process** ("likely due to SWA or hybrid/recurrent memory") | VERIFIED | https://github.com/ggml-org/llama.cpp/blob/master/tools/server/server-context.cpp L2309-2370, L3290-3385; server README L165-167 | An exact-prefix extension should reuse the state. Whether "same 2k state + different question" hits a checkpoint with the 8192 min-step default is **UNCLEAR**; `-cms 0` looks like the knob. Measure it with the `timings` field. |
| Issue #28368 "cache_prompt reuse changes computed logprobs on a plain (non-hybrid) transformer" is **open** (2026-09-04, Gemma-4 26B, CPU backend) | VERIFIED | https://github.com/ggml-org/llama.cpp/issues/28368 | It was reported on a non-hybrid model. For M0 it means the cached vs cold logprobs comparison must run `cache_prompt:false` as the reference. Metal behaviour is untested. |
| vllm-metal / llama.cpp GGUF for Qwen3.5 on the same Metal path | n/a | | See §5: vllm-metal rejects SSM/hybrid GGUF. |

## 4. Kev (jaredpalmer/kev) PR #43

| Fact | Status | Source | Notes |
|---|---|---|---|
| The repo exists: "Jev-like family of decision models built on top of Qwen3.5/3.8", **Apache-2.0**, Python, created 2026-09-17 | VERIFIED | https://github.com/jaredpalmer/kev | |
| PR #43 "Apple Silicon backend: run the Qwen3.5 checkpoints on MLX" is **merged** (2026-09-22) | VERIFIED | https://github.com/jaredpalmer/kev/pull/43 | |
| What it does: `kev/mlx_model.py` (154 lines) runs the Qwen3.5 backbone via mlx-lm. The state prefix is run once into a `make_prompt_cache` cache (KV + conv/recurrent). Questions ("branches") run as one right-padded batch on a replicated copy via `type(c).merge([c]*n)`. The readout is Kev's own fp32 torch `PointerHead`, **not** LM-head letter logits. | VERIFIED | https://github.com/jaredpalmer/kev/blob/main/kev/mlx_model.py | This is exactly our "read once, answer many" pattern. |
| Reported numbers (their M5 32 GB; 5 questions × 3 options, ~270-token state): 0.8B 149 ms new / 28 ms cached; 4B 721 ms / 136 ms. MLX bf16 vs fp32 torch: max \|Δp\| 0.024 | VERIFIED (as reported) | PR #43 body | Author claims, not our measurement. Their machine is an M5; ours is an M4 Pro. |
| Deps: `mlx-lm>=0.31.3,<0.32`, Python `>=3.12,<3.14`; imports torch | VERIFIED | https://github.com/jaredpalmer/kev/blob/main/pyproject.toml | |
| Reusable? The licence allows it (Apache-2.0, keep the notice). **Practically: copy the pattern (~20 lines: `prefix()` + `_branch_logits()`), not the module.** The module is tied to PointerHead/LoRA/torch. | VERIFIED (licence); judgement (reuse) | | Also adopt their `mx.set_cache_limit(1<<30)` note on buffer-cache growth. |

## 5. vllm-metal (brief)

| Fact | Status | Source | Notes |
|---|---|---|---|
| Repo `vllm-project/vllm-metal`, Apache-2.0, release v0.30.0 (2026-09-23); needs macOS 15+ on Apple Silicon | VERIFIED | https://github.com/vllm-project/vllm-metal | macOS 26 is covered by "15 or later". |
| Install: `brew tap vllm-project/vllm-metal https://github.com/vllm-project/vllm-metal && brew install vllm-project/vllm-metal/vllm-metal`, or the `install.sh` curl installer into `~/.venv-vllm-metal` | VERIFIED | README | |
| Qwen3.5/3.6/3.8 text: ✅ supported (hybrid SDPA + GDN). **Automatic prefix cache: 🔵 experimental.** Qwen3.5 dense multimodal is 🔵 with example `mlx-community/Qwen3.5-4B-MLX-4bit` | VERIFIED | https://github.com/vllm-project/vllm-metal/blob/main/docs/supported_models.md | |
| Logprobs are supported through the torch sampler path (they disable MLX-native sampling for that batch) | VERIFIED (indirect) | docs/configuration.md (`VLLM_METAL_NATIVE_SAMPLING`) | Top-k logprobs through the OpenAI API. Not tested. |
| GGUF path rejects SSM/hybrid and K-quants | VERIFIED | supported_models.md | So no Qwen3.5 GGUF there. |
| Verdict for M0: heavier stack with experimental hybrid prefix caching. **Skip for M0.** | judgement | | |

## 6. Disk

| Item | Size (HF API) |
|---|---|
| mlx-community/Qwen3.5-0.8B-MLX-8bit | 1.03 GB |
| mlx-community/Qwen3.5-0.8B-MLX-4bit | 0.65 GB |
| mlx-community/Qwen3.5-4B-MLX-8bit | 5.16 GB |
| mlx-community/Qwen3.5-4B-MLX-4bit | 3.06 GB |
| **Total models** | **9.91 GB** |
| Python env (mlx, mlx-lm, transformers, numpy; no torch) | ~1 GB (estimate, UNCLEAR) |

**VERIFIED fits:** about 11 GB used of the 26 GB free (`df` shows 26 Gi available), leaving about 15 GB. Pitfalls: do not also pull the duplicate `-8bit`/`-4bit` repos (+9.9 GB), bf16 originals (+11 GB) or GGUFs (+8.6 GB) in the same run. If the llama.cpp cross-check is added later, Q8_0 + Q4_K_M for both models is about 8.6 GB more (still fits, but tight). Set `HF_HUB_CACHE` somewhere you can wipe.

---

## Recommended minimal M0 setup (verified facts only)

Runtime: **mlx-lm (Python API), direct forward pass.** It gives the full-vocab logits, a copyable hybrid cache and the batched fork (proven in kev #43). Skip llama.cpp until the cached-vs-cold logprob question needs an independent runtime check.

```bash
cd .
uv venv -p 3.12 .venv && source .venv/bin/activate
uv pip install mlx-lm            # 0.31.3; git+https://github.com/ml-explore/mlx-lm only if batch_generate logprobs are needed
export HF_HUB_CACHE=$HOME/.cache/huggingface/hub
hf download mlx-community/Qwen3.5-0.8B-MLX-8bit   # 'hf' CLI comes with huggingface_hub (a transformers dependency)
hf download mlx-community/Qwen3.5-0.8B-MLX-4bit
hf download mlx-community/Qwen3.5-4B-MLX-8bit
hf download mlx-community/Qwen3.5-4B-MLX-4bit
```

Core recipe (all APIs verified above):
1. `model, tok = mlx_lm.load("mlx-community/Qwen3.5-0.8B-MLX-8bit")`. The first check is that it loads (see UNCLEAR).
2. Cold: `c = make_prompt_cache(model); logits = model(mx.array([state+q]), cache=c)[:, -1]`.
3. Cached: `s = make_prompt_cache(model); model(mx.array([state]), cache=s)`. Then for each question: `c = copy.deepcopy(s); model(mx.array([q]), cache=c)`.
4. K questions: `b = [type(x).merge([x]*K) for x in s]`, then run the right-padded `[K, Lq]` batch and read each row at its last real token.
5. Letter probabilities: softmax over the full vocab, then slice the token IDs of " A", "A", etc. (check the tokenizer for which form follows the prompt). Compute KL and top-1 flip between 8-bit and 4-bit.
6. Wrap every timing in `mx.eval(...)`; MLX is lazy.

## Still UNCLEAR (resolve on the machine)
- Whether mlx-lm loads the mlx-vlm-converted `-MLX-` quants without error (expected yes via `sanitize`).
- Whether the batched merge + right-padding gives logits numerically identical to the single-row fork for the hybrid cache.
- llama.cpp: whether the "same state, different question" pattern reuses a checkpoint for Qwen3.5 at the default `--checkpoint-min-step 8192`, or needs `-cms 0`.
- Whether llama.cpp issue #28368 (cache changes logprobs) reproduces on Metal / Qwen3.5.
- Exact Python env size; M4 Pro latencies (kev's numbers are from an M5).
