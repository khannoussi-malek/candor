# Online GPU runs (Kaggle first): facts and plan

Checked 2026-09-30. Read-only: no kernel, dataset or model was created.

## Summary
- **Kaggle fits**, with **2x T4** (not P100). Free quota on our account: **30 GPU-h/week** (measured with `kaggle quota`). CLI push works, private by default.
- **P100 is a trap:** Kaggle's current PyTorch image has no kernels for P100 (sm_60). Always ask for `NvidiaTeslaT4`.
- Both Qwen3.5 models are Apache-2.0 and load with plain `transformers >= 5.2.0`. The Gated-DeltaNet layers run without special kernels (slower pure-PyTorch fallback). `flash-linear-attention` is optional.
- **Licence trap:** Kaggle Terms say "own internal, personal, non-commercial use". Fine for evaluation numbers; UNCLEAR for training something we ship. Ask the user.
- **T2 and general (letter probabilities) can move online. The T1 head cannot be trusted online until a parity test passes**: it was trained on MLX 8-bit hidden states.

## Facts

| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 1 | Weekly GPU quota on our account: 30.00 h (TPU 20 h), 0 used, refresh 2026-10-03 00:00 | VERIFIED | `kaggle quota` (CLI 2.2.4, local) | Docs call it a "floating" quota, can vary |
| 2 | GPU choices: 1x P100 or 2x T4 (16 GB each, not pooled) | VERIFIED | Kaggle notebooks docs (via r.jina.ai copy); CLI source has only `NvidiaTeslaP100`, `NvidiaTeslaT4` | |
| 3 | Session limit: 12 h for CPU and GPU, 9 h for TPU; 20 min idle limit for interactive sessions | VERIFIED (docs text) | https://www.kaggle.com/docs/notebooks | Old note said 9 vs 12 conflict: 9 h is TPU. A "Save & Run All" push is a batch run, not interactive |
| 4 | Disk: 20 GB in /kaggle/working saved as output | VERIFIED | same | Keep outputs small (JSON) |
| 5 | Internet: on by default in the UI; in `kernel-metadata.json` `enable_internet` default is **false**; set it true to `pip install` and download from HF | VERIFIED | docs + https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels_metadata.md | Phone verification needed for internet: not checked (UNCLEAR) |
| 6 | `kaggle kernels push -p DIR [--accelerator ACC] [-t SEC]` exists and runs the kernel; also `status`, `logs`, `output` | VERIFIED | `kaggle kernels push --help`, local | Metadata: `is_private` default true, `enable_gpu`, `machine_shape` (NvidiaTeslaT4), `dataset_sources`, `model_sources` |
| 7 | `kaggle datasets create -p DIR` is **private by default** (`-u` makes it public) | VERIFIED | `kaggle datasets create --help`, local | Needs `dataset-metadata.json`. Use `--dir-mode zip` for folders |
| 8 | Our account already has 2 old empty-ish notebooks (2023), no datasets | VERIFIED | `kaggle kernels list --mine`, `datasets list --mine` | |
| 9 | Privacy: private notebook/dataset is visible only to you and people you share with; Kaggle keeps a licence to store/serve it. Not end-to-end private | VERIFIED (docs + Terms) | https://www.kaggle.com/docs/notebooks ; Terms s.9 (r.jina.ai copy of kaggle.com/terms) | Hence: public/synthetic data only (as decided) |
| 10 | Kaggle Terms: "only use the Services for your own internal, personal, non-commercial use" | VERIFIED (text) / **UNCLEAR** (what it means for a product) | Terms of Use, via r.jina.ai | Use for evaluation/benchmarks only; do not ship Kaggle-trained artifacts until the user decides |
| 11 | Kaggle P100 + current PyTorch image: "no kernel image available" (cu128 has no sm_60). Issue open since 2026-03-20; fix PR #1561 open (2026-09-05), not merged | VERIFIED | https://github.com/Kaggle/docker-python/issues/1546 ; /pull/1561 (GitHub API) | Use T4. Verify at run time with `torch.cuda.get_device_capability()` |
| 12 | Repos: `Qwen/Qwen3.5-0.8B` (24 layers, hidden 1024, 1.75 GB bf16) and `Qwen/Qwen3.5-4B` (32 layers, hidden 2560, 9.32 GB bf16); both Apache-2.0, tied embeddings, vocab 248,320, every 4th layer full attention, rest Gated DeltaNet | VERIFIED | HF API + config.json, checked 2026-09-30 (sha 2fc0636... / 851bf6e...) | Class `Qwen3_5ForConditionalGeneration` (has a vision tower; text part is `model_type qwen3_5_text`). Load text only if possible |
| 13 | Our MLX repos: `mlx-community/Qwen3.5-0.8B-MLX-8bit` (T1 head, `t1_head_0.8b-8.npz`) and `...-4B-MLX-8bit` (T1 4B head; general/T2 via `JEVGATE_GENERAL`, e.g. 4B 8bit). Both Apache-2.0, derived from the Qwen repos above | VERIFIED | `engine/models/*.npz` key `model_repo`; `engine/server.py:427`; HF API | Exact general repo is set by env at run time: UNCLEAR which is used in each result; check per run log |
| 14 | transformers minimum: model file first exists at tag **v5.2.0** (2026-02-16); missing at v5.1.0; docs say contributed 2026-02-09. Latest is 5.17.0 | VERIFIED | raw.githubusercontent.com tags (HTTP 200/404); PyPI | Model card says "latest transformers". Pin `>=5.2.0`, better pin the exact version we test |
| 15 | Gated-DeltaNet kernels are **optional**: transformers uses `fla` / `causal_conv1d` if installed, else a pure-PyTorch fallback (`torch_chunk_gated_delta_rule`) | VERIFIED | transformers `modeling_qwen3_5.py` lines 248-299 (main) | Fallback is slower and uses more memory on long input. Speed on T4: UNCLEAR, measure |
| 16 | `flash-linear-attention` 0.5.2 (MIT) is Triton-based; its README does not list T4 or P100. `causal-conv1d` build targets sm_75+ (T4 ok) | UNCLEAR for T4 (Triton kernels untested by us) | fla README; causal-conv1d setup.py | Start without them. Try `pip install flash-linear-attention[cuda]` only if the fallback is too slow, and re-run parity |
| 17 | vLLM: needs compute capability 7.5+ (T4 ok on paper), Qwen3.5 needs a recent vLLM (0.30.0 is latest). No T4 statement for Qwen3.5 found | UNCLEAR | vLLM docs `gpu.cuda.inc.md`; model card; PyPI | **Not needed.** We read one-token letter logits: plain transformers is enough and simpler |
| 18 | T4 = compute capability 7.5: no native bf16. P100 = 6.0. Weights are bf16; fp16 may overflow in some layers | UNCLEAR (fp16 quality for Qwen3.5 not found) | NVIDIA arch facts; model config `dtype: bfloat16` | Parity test decides fp16 vs fp32 (0.8B fits in fp32, 3.5 GB; 4B in fp32 does not fit one T4). `torch_dtype=torch.bfloat16` on T4 may run emulated/slow: measure |
| 19 | Colab free: GPU type varies, max 12 h, idle timeout, limits "not guaranteed", no background execution on free tier | VERIFIED | https://research.google.com/colaboratory/faq.html | Bad for unattended long batches |
| 20 | Modal Starter: $30/month credit; T4 $0.000164/s (=$0.59/h), L4 $0.80/h, A10 $1.10/h, A100-40GB $2.10/h | VERIFIED | https://modal.com/pricing (2026-09-30) | Scripted, reproducible, no notebook UI. No privacy statement on the pricing page: UNCLEAR |
| 21 | RunPod: RTX 4090 $0.34/h (community) or $0.74/h (secure); L4 $0.44-0.49/h; A100 $1.19-1.59/h | VERIFIED | https://www.runpod.io/pricing | Community cloud = other people's hosts: not for private data. Ours is public-only, so acceptable |

## Parity: how our code reads the model (local code)
- **T2 / general:** last-position logits, softmax over the letters A..n (`general.py:108-117`), two option orders averaged, then calibration. Depends only on the letter probabilities. Small numeric noise is expected to be tolerated except near thresholds.
- **T1:** last hidden state (after the final norm, `t1.py:_hidden`) times a linear head with `mu/sd/scale`, plus 16,384 hashed n-gram features (`W` is 17,408x3). The head was trained on **MLX 8-bit** hidden states. An 8-bit-quantised network and a bf16/fp16 network give slightly different hidden vectors; a linear head on 1,024 dims (or 2,560 for 4B) with temperature `T` and thresholds `tau_allow=0.89`, `tau_deny=0.5` may shift. Whether this matters is **unknown until measured**.
- The npz files already hold 40 reference answers (`check_probs`, `check_commands`) = a free parity fixture.

| Result type | Online? | Why |
|---|---|---|
| T2 / general decisions from letter probabilities (bench, attack scoring, long batches) | **Yes**, after the parity test | Only letter probabilities are used |
| T1 accuracy / threshold results using the existing head | **Only if T1 parity passes**, else no | Head trained on MLX hidden states |
| T1 head **re-training** on public/synthetic data | Yes (new head, torch features), but a new head is a **new artifact**: it must be re-validated and would not equal the current engine | Also check the Kaggle non-commercial term |
| Anything with private data, real Jev API calls, latency/memory numbers for the Mac | **No** | Privacy; numbers must come from the M4 Pro (Rule 1) |
| Final numbers we report | **Re-check locally** on MLX (user decision) | Online = bulk screening only |

## Recommended plan
1. **Which runs go online:** long T2/general batches (4B letter probabilities) on **2x T4**: 4B on GPU 0, 0.8B on GPU 1 if both are needed. Skip P100. Skip T1-head runs until step 2 passes.
2. **Parity test (before any long batch):** pick N = 200 cases (public/synthetic; include the 40 `check_commands`, plus 60 near-threshold cases from earlier MLX logs, plus 100 random). Run on MLX 8-bit (Mac, already known) and on Kaggle torch (fp16, then fp32 for 0.8B). Save per case: letter probabilities (T2) or {allow, ask, deny} (T1), and the final decision after calibration. Report: decision-agreement rate, mean and max |delta p|, and every deny->allow flip.
   - **Kill criteria (assumption, tune after first look):**
     - decision agreement **< 97%** on T2/general decisions -> do not move that run online;
     - T1: agreement **< 98%**, or **any** deny->allow flip that MLX does not have -> T1 stays local (or retrain the head online and re-validate);
     - mean |delta p| **> 0.03** on letter probabilities -> treat as different model, do not mix numbers;
     - fp16 gives NaN/inf or letter mass < 0.5 -> use fp32 (0.8B only) or another host.
   - Also compare torch fp32 vs torch fp16 on Kaggle. It splits the error into "8-bit MLX vs full precision" and "fp16 vs fp32".
3. **Setup:** private dataset with code + public/synthetic data (`datasets create`, default private); one script kernel, `enable_gpu`, `enable_internet` true, `machine_shape` NvidiaTeslaT4; write results as small JSON in /kaggle/working; print a flushed `log()` line each case (`kaggle kernels logs`); chunk the batch into runs of at most ~2 h, each resumable (12 h cap, quota 30 h/week). `pip install "transformers>=5.2.0"` pinned to one tested version; log `torch`, `transformers`, GPU name and capability in the output.
4. **Peak GPU memory (estimates, not measured):** weights fp16 = file sizes above, 4B about **9.3 GB**, 0.8B about **1.75 GB**. Add: full-attention KV cache in only 8 of 32 layers (small), activations for a 4,000-token state (`MAX_STATE_TOKENS`), and the pure-PyTorch DeltaNet fallback. Compute **only last-position logits** (`logits_to_keep=1`): full logits for 4,000 tokens x 248,320 vocab in fp16 would cost about **2 GB** by themselves. Estimate 4B: **11-13 GB** of a T4's 16 GB; keep states <= 4,000 tokens and batch size 1. 0.8B: **3-5 GB**. Measure with `torch.cuda.max_memory_allocated()` in the parity run; stop if > 14 GB.

## What would confirm / change this
- Parity run above (T2 first, T1 second). Pass -> move long T2 batches online. T1 fail -> keep T1 local.
- Time the pure-PyTorch fallback on 4,000 tokens; if > ~5 s/case, test with `flash-linear-attention` and repeat parity.
- Ask the user: is evaluation/benchmark use on Kaggle acceptable under "internal, personal, non-commercial"? If not, use Modal ($30/month, ~50 h of T4) or RunPod community (public data only).

## Gaps (not verified)
Kaggle's phone-verification need for internet; the actual torch/transformers versions on the current Kaggle image; pure-fallback speed on T4; fp16 quality of Qwen3.5; Modal/RunPod privacy terms.

---
## M7h additions (checked 2026-09-30, lane R / K0)

### R1 / K0: how many Kaggle GPU sessions at the same time (free account)
**Answer: UNCLEAR. No official number found in the docs.** Do not plan on more than 1 at a time (safe default); test it (below).

| Fact | Status | Source | Notes |
|---|---|---|---|
| Docs give a weekly GPU quota ("30 hours or sometimes higher"), no number for concurrent GPU sessions | VERIFIED (absence) | https://www.kaggle.com/docs/efficient-gpu-usage ; https://www.kaggle.com/docs/notebooks (both via r.jina.ai copy) | Notebooks page: 12 h per CPU/GPU session, 9 h TPU |
| Docs: the *same* notebook can have several concurrent **batch** (commit) sessions if you commit again before the first ends | VERIFIED | efficient-gpu-usage, bullet 3 | So concurrency of batch runs exists; the cap is not stated |
| A Kaggle forum post "New concurrent GPU session limits" exists (general/105509); its text did not load (JS/CAPTCHA page) | UNCLEAR | https://www.kaggle.com/general/105509 | Do not quote a number from memory |
| User reports of errors "Maximum interactive GPU session count of 1 reached" (thread title) | UNCLEAR (title only; old, interactive sessions, not batch) | https://www.kaggle.com/product-feedback/160728 | Suggests the cap is about *interactive* sessions; batch push may differ |
| Our quota: 30 GPU-h/week, 0 used, refresh 2026-10-03 | VERIFIED earlier (fact 1 above) | `kaggle quota` | K budget 2 GPU-h fits |

**Test for K (cheap, 2 min):** push 2 tiny GPU kernels (`enable_gpu`, `time.sleep(120)`, T4) one after the other, then `kaggle kernels status` on both. If the second is `QUEUED` or the push errors with a "count" message, the cap is 1. Record the message. Until then: **run K2 alone.** Lane K needs only one kernel for K2, so this does not block it.

### R2: format of `mlx-community/Qwen3.5-4B-MLX-8bit` (read from local snapshot header and MLX 0.32.2)
Checked on the local cached snapshot (`model.safetensors` header, `config.json`); dequantise checked by running MLX on one small tensor (CPU-size, 32x2560).

| Fact | Status | Source | Notes |
|---|---|---|---|
| `config.json` quantization = `{group_size: 64, bits: 8, mode: "affine"}` (also in `quantization_config`) | VERIFIED | HF cache `models--mlx-community--Qwen3.5-4B-MLX-8bit/.../config.json` | |
| Per quantised linear/embedding: three tensors `<name>.weight` (U32, packed), `<name>.scales` (BF16), `<name>.biases` (BF16). Shapes: weight [out, in/4], scales/biases [out, in/64] | VERIFIED | safetensors header, e.g. `in_proj_a.weight [32,640]`, `.scales [32,40]` (in = 2560) | 8 bits: 4 values per U32; 64 values per group along the **input** (last) dimension |
| Packing: element j of a U32 is `(w >> 8*j) & 0xFF` (low bits first) | VERIFIED | MLX docs (mx.quantize) + my numpy unpack matched `mx.dequantize` | https://ml-explore.github.io/mlx/build/html/python/_autosummary/mlx.core.quantize.html |
| Dequantise: `w_hat = scale * q + bias` per group (scale = (max-min)/255, bias = min of the group at quantise time) | VERIFIED | MLX docs; numpy `q*scales[...,None]+biases[...,None]` vs `mx.dequantize`: **max abs diff 0.0** on `layers.0.linear_attn.in_proj_a` | Compute in fp32; scales/biases are BF16 |
| Quantised: **249** tensors sets = all attention/linear-attn projections, all MLP `gate/up/down`, **and the tied embedding** `embed_tokens` [248320, 2560] (scales [248320,40]). Tied head: no `lm_head` tensor, so the output layer is the 8-bit embedding | VERIFIED | header: 249 `.weight` U32; no `lm_head` key; `tie_word_embeddings: true` | Output logits use the *quantised* embedding: matters for the parity gap |
| NOT quantised (stay BF16/F32): all norms, `conv1d.weight`, `A_log` (F32), `dt_bias`, `in_proj_a/b` ARE quantised (yes), the whole vision tower (297 tensors, BF16) | VERIFIED | header | Text-only load can skip `vision_tower.*` |
| **Trap 1: key names differ** MLX `language_model.model.layers.N...`, `vision_tower...` vs HF `model.language_model.layers.N...`, `model.visual...` | VERIFIED | MLX header vs Qwen/Qwen3.5-4B index (cache) | Loader needs a rename map |
| **Trap 2: `conv1d.weight` shape** MLX [8192, 4, 1] vs HF [8192, 1, 4] | VERIFIED | MLX header vs HF shard header (HTTP range, Qwen/Qwen3.5-4B) | Transpose the last two dims |
| **Trap 3: `linear_attn.norm.weight` dtype** MLX BF16 vs HF F32 [128] | VERIFIED (dtype); value equality UNCLEAR | same | Upcast to fp32 in the loader; check values equal within bf16 rounding in the K1 test |
| HF has extra `mtp.*` tensors (multi-token-prediction); MLX repo has none seen | UNCLEAR (I did not list MLX for `mtp`; HF has `mtp.pre_fc_norm_embedding.weight`) | HF index | Ignore `mtp.*` when loading |
| Base of the MLX repo = `Qwen/Qwen3.5-4B` (`transformers_version 4.57.0.dev0` in config), Apache-2.0 | VERIFIED (earlier fact 13) | | |

Meaning for K1: de-quantise to fp32 (or bf16 -> fp16 only after checking range), 8-bit weights are then exactly the Mac's values; residual difference will be activation math (attention/norm/dtype), not weights. Confirm with the planned unit test on one small tensor (I already did this one by hand: diff 0.0). One extra check worth adding: compare the **embedding** rows too, since the head is tied.
Note the **upper bound on what dequantising can fix**: the Mac one-pass vs product path already disagree at 0.955, so agreement >= 0.97 vs one-pass may be unreachable if noise is on the Mac side. K2 also reports the product-path agreement (as the brief says).
