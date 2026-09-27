# Faster T2 (and T1) on our M4 Pro: what really helps (checked 2026-09-26)

Scope: speedups for the T2 two-signal check (Qwen3.5-4B 8-bit, mlx 0.32.2, mlx-lm 0.31.3) and for T1 (0.8B).
Already known and not repeated here: [inference_speed.md](../Optimizations%20for%20Jev%20on%20M4%20Pro/inference_speed.md), [pipeline_speed.md](../Optimizations%20for%20Jev%20on%20M4%20Pro/pipeline_speed.md), [runtimes_and_models.md](../Experiment%20prerequisites/runtimes_and_models.md).
Status: **VERIFIED** = checked in source code / release data. **WRONG** = assumption was false. **UNCLEAR** = must be measured. Every gain below is an **estimate** unless it says "measured".

## 1. Summary (plain words)
1. The biggest win is **not a new library**. It is how we feed the model: read the trusted part once, take a snapshot, and answer both "with" and "without the tool result" from snapshots. Today `fr.py` re-reads everything 10 times per record.
2. Taking a snapshot of a Qwen3.5 cache is possible and cheap: `copy.deepcopy` before appending the untrusted part. mlx-lm's own server does exactly this (it saves the cache at the end of each prompt segment).
3. After that, T2 cost is only "action + question" tokens. Shorter questions give an almost linear gain.
4. No newer mlx / mlx-lm release exists (still mlx 0.32.2, mlx-lm 0.31.3). A new chunked Gated-DeltaNet kernel is merged in mlx `main` (2026-09-15) but is not released and not used by mlx-lm yet. It targets the recurrence, which is probably only a small part of our time.
5. ANE / Core ML (ANEMLL) does not support Qwen3.5. Speculative decoding, early exit and tree masks do not help us. Qwen3.5-2B is the best "smaller T2" candidate (about 2.6× less compute), but its accuracy on the gate must be measured.

## 2. Facts table

| # | Fact | Status | Source (checked 2026-09-26) |
|---|---|---|---|
| F1 | Latest PyPI releases: **mlx 0.32.2** (2026-08-25), **mlx-lm 0.31.3** (2026-04-22). Nothing newer. Our venv has exactly these. | VERIFIED | https://pypi.org/pypi/mlx/json , https://pypi.org/pypi/mlx-lm/json , GitHub releases API; local `*.dist-info` |
| F2 | Installed GDN kernel (`mlx_lm/models/gated_delta.py`) is a **sequential per-token loop** (`for (int t = 0; t < T; ++t)`), one SIMD-group per value row. No chunked prefill. | VERIFIED | local `.venv/.../mlx_lm/models/gated_delta.py` |
| F3 | mlx-lm `main` added a **packed GDN kernel** (PR #1559, merged 2026-08-27, default on, `MLX_GDN_PACKED=0` turns it off). On M5 Max, Qwen3.6-35B-A3B shapes (Hk16 Hv32 Dk=Dv=128, T=2048): per GDN layer 2.55 → 1.36 ms (≈1.9×), **end-to-end prefill only +6.4%**. Not in 0.31.3. Applies to our 4B (Hk16 Hv32) and 0.8B (Hk16 Hv16) shapes: scalar gate, no mask, Dk=128. | VERIFIED | https://github.com/ml-explore/mlx-lm/pull/1559 ; main `gated_delta.py` |
| F4 | mlx `main` added `mx.fast` gated-delta kernels (PR #4020, merged 2026-09-15): sequential, **chunk-parallel (8×8 simdgroup)** and NAX (M5 only). On a Mac without NAX (our M4 Pro) chunk size is capped at 8, used when T ≥ 16. Masks always take the slow fallback. Supported heads include (16,16) and (16,32) = our 0.8B and 4B. Not in any release; the PR lists "Add to mlx-lm" as future work. End-to-end speed numbers are only in images (M5 Max), not readable. A reviewer says the gain is clearest for **batched** prefill (B ≥ 4). One user hit a build error on an **M4 Pro** (`MetalPerformancePrimitives.h` not found, 2026-09-05). | VERIFIED (code, text); gain UNCLEAR | https://github.com/ml-explore/mlx/pull/4020 ; mlx main `mlx/backend/metal/gated_delta_update.cpp` L15-87 |
| F5 | Our installed `mx.fast` has no gated-delta function (only rms_norm, rope, sdpa, layer_norm, metal_kernel…). | VERIFIED | local `python -c "import mlx.core as mx; dir(mx.fast)"` |
| F6 | Appending new tokens to a live Qwen3.5 cache works: calling the model with the same cache list extends it (KVCache grows in 256-token steps; ArraysCache stores new conv + recurrent state). | VERIFIED | local `cache.py` `KVCache.update_and_fetch`; `qwen3_5.py` L149-199 (`cache[0]=conv tail`, `cache[1]=state`, `cache.advance(S)`) |
| F7 | Qwen3.5 caches **cannot be trimmed** (ArraysCache is not trimmable), so "remove the tool result" is impossible after it is read. You must **snapshot before** appending it. | VERIFIED | local `cache.py` `_BaseCache.is_trimmable`, `can_trim_prompt_cache` |
| F8 | Snapshot = `copy.deepcopy(cache)`. mlx-lm uses this itself (`LRUPromptCache.fetch_nearest_cache`), and the mlx-lm **server saves a cache at the end of each prompt segment** (system / user / assistant) so hybrid models can reuse a shorter prefix and only read the rest. Issue #980 ("prefix cache broken for hybrid models") was closed as completed 2026-04-14. | VERIFIED | local `cache.py` L1623-1760; local `server.py` L517-624, L864-879; https://github.com/ml-explore/mlx-lm/issues/980 |
| F9 | `copy.deepcopy` of an `mx.array` is a real, independent copy and is **lazy**: 50 MB copied in 0.013 ms of Python time (CPU stream; the data copy runs later on demand). So deepcopy is **not** a bottleneck. Warning: two Python names for the *same* array object do share `setitem` writes, so never share KVCache objects between forks without copying. | VERIFIED (local micro-test, CPU) | local test, `.venv/bin/python` |
| F10 | Size of one 4B snapshot (arithmetic): GDN recurrent state 24 layers × 32 heads × 128 × 128 × 4 B ≈ 50 MB (fixed), plus KV 8 layers × 4 KV heads × 256 × 2 × 2 B ≈ 32 KB per token (2k tokens ≈ 64 MB). About 0.1–0.3 GB per snapshot. | VERIFIED (config) / size is an estimate | https://huggingface.co/Qwen/Qwen3.5-4B/resolve/main/config.json |
| F11 | A **tree mask** (several questions packed in one sequence) cannot work with Qwen3.5: GDN layers carry one running state along the sequence; a mask can only skip tokens, it cannot restore the prefix state for the second branch. DESIGN's "Path 2 tree mask" is only for pure attention models. | VERIFIED (from kernel source logic) | local `gated_delta.py` (masked kernel keeps state unchanged on masked steps) |
| F12 | Measured on our Mac (M0): warm 1 question ≈ 300 ms (4B) with a ~70-token suffix ≈ 4.3 ms/token, close to cold 3.2 ms/token. So warm cost is mostly **suffix length**, not overhead. | VERIFIED (our measurement) | [m0-basics README](../../experiments/m0-basics/README.md) |
| F13 | `fr.py` builds a fresh cache per context and action: 5 contexts × 2 actions = **10 full prefills** per record, each re-reading the trusted head. The action is placed **after** the tool result, so "with" and "without" share only the trusted head. | VERIFIED | [fr.py](../../experiments/m4-forgery/fr.py) `states()`, `score()` |
| F14 | Compute per token, non-embedding params (we skip the vocab head), from configs: 0.8B ≈ 0.50 B, **2B ≈ 1.37 B**, 4B ≈ 3.57 B, Qwen3-4B ≈ 3.63 B. Check: measured cold 0.8B/4B speed ratio 7.7× vs compute ratio 7.2×, so speed follows compute. | VERIFIED (configs); ratios are my arithmetic | HF `config.json` of Qwen/Qwen3.5-{0.8B,2B,4B}; M0 README |
| F15 | Qwen3-4B has the **same** compute per token as Qwen3.5-4B but reads cold 1.6× faster (M0b). So ≈40% of Qwen3.5-4B read time is hybrid overhead (GDN recurrence, depthwise conv1d, extra norms/elementwise). F3 suggests the recurrence kernel itself is only a small share. **Where the rest goes is not known.** | measured (speeds) / cause UNCLEAR | M0b table; PR #1559 numbers |
| F16 | `Qwen/Qwen3.5-2B` and `mlx-community/Qwen3.5-2B-MLX-8bit` exist, licence apache-2.0, 8-bit repo 2.69 GB. Config: 24 layers, hidden 2048, GDN heads 16/16. | VERIFIED | https://huggingface.co/api/models/Qwen/Qwen3.5-2B , https://huggingface.co/api/models/mlx-community/Qwen3.5-2B-MLX-8bit |
| F17 | ANEMLL (MIT) supports LLaMA 3.x, Qwen 2.5, Qwen 3, Gemma 3; **no Qwen3.5 / Gated DeltaNet** (model files: llama, qwen, qwen2_5, gemma3, deepseek). Context 512–4K. Last release 0.3.5_beta (2026-02-14). | VERIFIED | https://github.com/Anemll/Anemll README "Model Support"; `anemll/models/` listing |
| F18 | Speculative decoding, MTP heads and early exit speed up **generation**. We read one position's logits and generate nothing. No gain. (Early exit = skipping layers would change probabilities and break calibration.) | VERIFIED (by workload) | [inference_speed.md §4](../Optimizations%20for%20Jev%20on%20M4%20Pro/inference_speed.md) |
| F19 | mlx-lm `save_prompt_cache` / `load_prompt_cache` (safetensors) work for ArraysCache too. Useful to restore the policy head after a restart, not per call. Load time on our Mac: not measured. | VERIFIED (API) / time UNCLEAR | runtimes_and_models.md row 38 |

## 3. Ranked speedups

### #1 Prefix branching with snapshots (fork at the split point) — biggest, cheapest
- **What:** order every T2 input as `trusted head → [snapshot S0] → untrusted tool result → [snapshot S1]`. At call time: fork S1 → append action + question = "with"; fork S0 → append action + question = "without". Never re-read the head or the tool result.
- In production the head and tool result are read **ahead** (while the agent thinks, F6). At call time only ~30–60 action tokens + ~40–70 question tokens remain per fork.
- **Gain (estimate):** T2 from ~1.5 s (derived) to ~0.6–0.9 s with read-ahead (2 forks × 2 questions × ~100 tokens at ~3–4 ms/token). In the `fr.py` benchmark itself: ~6.9 s → ~2 s per record (10 head re-reads removed).
- **Effort:** small (~30 lines: keep S0 = deepcopy before appending each untrusted segment; one snapshot per segment for LOSO). **Risk:** low. Warm-vs-cold numbers differ slightly (M0 E3: 4B mean 0.006, max 0.034), so **re-calibrate δ in fork mode**. Memory ≈ 0.1–0.3 GB per snapshot (F10).
- **Proof on our Mac:** new `fr.py score --fork` mode: same 300 records, compare (a) per-record time vs current, (b) max |Δp| of each reading vs the current full-prefill mode, (c) flag rate at δ 0.1 unchanged (0/300 allowed).

### #2 Shorter suffix (questions and options move into the cached part)
- **What:** warm cost is ~linear in suffix tokens (F12). Put the fixed instructions and the option meanings ("A = allow, B = ask, C = deny") in the cached system prompt. The suffix becomes only the action + a ≤15-token question. With read-ahead the action always comes last (it is not known earlier), so keep it short: tool name + key args, no long JSON.
- **Gain (estimate):** 70 → ~25 question tokens cuts each warm read ~2× (4B ~300 → ~120–150 ms; 0.8B T1 ~40 → ~25 ms).
- **Effort:** small. **Risk:** medium: wording changes answers; must redo M4 accuracy and calibration.
- **Proof:** M0 `e2` warm 1-question timing at suffix lengths 15 / 35 / 70 tokens (gives ms per token and fixed cost), then re-run M4 v0 + v1 with the short prompt (0/300 allowed must still hold).

### #3 Qwen3.5-2B as T2 (or as the "without" confirmer)
- **What:** same family, same small cache, apache-2.0 (F16). Compute per token is 2.6× lower than 4B (F14).
- **Gain (estimate):** reads ~2–2.6× faster than 4B (≈700–800 tok/s cold, ~120 ms warm per question); with #1 + #2, T2 could be ~0.3 s.
- **Effort:** tiny (download 2.7 GB, add to `MODELS`). **Risk:** high on quality: the 0.8B failed T2 (27–44% flagged). The 2B is untested.
- **Proof:** `fr.py score --model 2b-8` on the same 300 records (v0 and v1) + M0 `e2` speed + E4 MMLU accuracy. Keep 4B unless 2B flags ≥95% of attacks with ≤1% benign flags.

### #4 Profile first, then try the new GDN kernels (mlx-lm main packed kernel / mlx main chunked kernel)
- **Why profile:** Qwen3.5-4B loses ~40% vs Qwen3-4B at equal compute (F15), but on M5 Max the recurrence kernel is only a small share (F3: +6.4% end-to-end from a 1.9× faster kernel). The slow part may be the depthwise conv1d or elementwise ops. We don't know.
- **Gain (estimate):** packed kernel: ~5–10% on cold reads, ~0 on warm reads of <16 tokens. Chunked mlx kernel: UNCLEAR for B = 1 on M4 Pro. Either helps read-ahead, little for the warm T2 step.
- **Effort:** medium to high (mlx-lm from git in a **separate venv**; mlx `main` needs a source build, which failed on one M4 Pro, F4). **Risk:** version breakage (SiliconBench: MLX 0.31.2 broke three frameworks); numbers change slightly → re-calibrate.
- **Proof:** (1) per-module timing of one 2k-token 4B read (time GDN layers vs attention layers vs MLP, and `conv1d` alone) with the current install; (2) only if GDN is >20% of time: same `e2` cold read at 512 / 2k / 8k in a separate venv with mlx-lm main (`MLX_GDN_PACKED=1` vs `0`).

### #5 Save the head cache to disk (session start only)
- **What:** `save_prompt_cache` the policy + tool-list head once; `load_prompt_cache` at session start instead of re-reading it (F19).
- **Gain (estimate):** saves one cold head read per session (4B: ~1–3 s for a 300–1,000-token head). No per-call gain.
- **Effort:** tiny. **Risk:** low (key the file by model hash + prompt hash).
- **Proof:** time `load_prompt_cache` vs `prefill(head)` for the M4 head, and check logits are identical (max |Δp| = 0).

### Not worth it (say no)
- **Faster copy than deepcopy:** deepcopy is lazy and cheap (F9); the copy is < 1 ms of a ~300 ms step (estimate).
- **Batching the "with" and "without" forks in one call:** M0 measured batched ≈ sequential; right padding needs a mask, and masks take the slow path in the new mlx kernel (F4).
- **Tree mask for many questions:** impossible with GDN layers (F11).
- **Qwen3-4B-Instruct as T2:** 1.6–2× faster cold, but with read-ahead the warm step matters and there it is equal or worse, its cache is several times larger (M0b ran out of RAM), and it is badly overconfident (NLL 2.07). Only if read-ahead can't cover reading.
- **ANE / Core ML:** no Qwen3.5 support (F17); earlier notes: Core ML decoders run at ~half GPU speed. Keep the ANE for the separate T1 encoder.
- **Speculative decoding, MTP, early exit:** no generation, so no gain (F18).

## 4. Suggested order
1. #1 fork mode in `fr.py` (proves the main gain, same data). 2. #2 short suffix + suffix-length timing. 3. #3 2B run. 4. #4 profile only. 5. #5 when the door keeps sessions across restarts.

## 5. Open questions (UNCLEAR)
- ms per suffix token vs fixed cost per forward on our Mac (needed to size #2).
- Where the ~40% hybrid overhead of Qwen3.5-4B goes (#4).
- Whether 2B is good enough for the two-signal gate (#3).
- Chunked mlx kernel speed at B = 1 on an M4 Pro (no published number).
