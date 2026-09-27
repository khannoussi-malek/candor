# Training on 24 GB: a memory-and-time recipe for Jev-style models on a MacBook M4 Pro (as of Sept 2026)

Scope: how to fit and speed up the planned training on an **M4 Pro, 24 GB**:
- LoRA or head on Qwen3.5 0.8B–4B with CE + Brier on option logits
- ModernBERT encoder fine-tuning
- LoRA ensembles
- label-invariance adversarial pairs

When to push work to free cloud GPUs is also covered. This builds on `Deepening Jev clone knowledge/mac_training_feasibility.md` and does not repeat its throughput tables.

**(Estimate)** marks my arithmetic, not a measurement. Hardware facts used in estimates:
- M4 Pro: 273 GB/s bandwidth, 16–20 GPU cores.
- M4 Max: 546 GB/s, 32–40 cores.

These are Apple spec-sheet figures I did not re-fetch in this session, so treat them as background knowledge.

---

## 1. MLX / mlx-lm training on Apple Silicon: knobs, custom loss, and real memory numbers

### Takeaway
mlx-lm has everything we need: QLoRA via a 4-bit base, `--grad-checkpoint`, grad accumulation, Adafactor, DoRA and full fine-tune, and a pluggable `loss=` / `iterate_batches=` in `train()`. So CE + Brier on option logits is about 30 lines.

**The big 2026-specific trap is Qwen3.5's Gated DeltaNet layers.** In stock mlx-lm, LoRA backward on Qwen3.5-4B-4bit peaked at 10.9 GB at seq 512 and **OOMed past 32 GB at seq 1024** on an M4 Max 36 GB. On 24 GB, therefore:
- cap sequences at about 512 tokens, **or**
- use a chunkwise gated-delta fix (open PR / third-party), **or**
- use a plain-attention base (Qwen3 dense) for anything longer.

### Cited Findings
- **mlx-lm memory levers (official LORA.md):**
  - QLoRA by converting the base with `-q`.
  - `--batch-size` (default 4; 1–2 to save memory).
  - `--grad-accumulation-steps N`.
  - `--num-layers` (default 16; "try 4–8" on constrained machines, possible quality loss).
  - Split long examples.
  - `--grad-checkpoint` (recompute activations).
  - `--fine-tune-type lora|dora|full` and `--mask-prompt` (loss on completion only).
  - Reference number: **M1 Max 32 GB, Mistral-7B, batch 1, 4 layers ≈ 250 tok/s**.
  - `mlx_lm.fuse --export-gguf` works only for "Mistral, Mixtral, and Llama style models in fp16".
  - — [mlx-lm LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)
- **mlx-lm defaults (source):**
  - LoRA `rank 8, dropout 0.0, scale 20.0`.
  - `max_seq_length 2048`, `mask_prompt False`.
  - Optimizers: `adam, adamw, muon, sgd, adafactor`.
  - `TrainingArgs` has `grad_checkpoint`, `grad_accumulation_steps` and `clear_cache_threshold` (clears the allocator cache when it grows).
  - — [mlx_lm/lora.py](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/lora.py); [mlx_lm/tuner/trainer.py](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py)
- **Where the custom loss plugs in:**
  - Signature: `train(model, optimizer, train_dataset, val_dataset, args, loss=default_loss, iterate_batches=iterate_batches, training_callback=None)`.
  - The step calls `loss_value_and_grad(model, *batch)`, so **whatever tuple your `iterate_batches` yields is passed straight to your loss**.
  - `default_loss(model, batch, lengths)` computes full-vocab CE on every shifted position and must return `(loss, ntoks)`.
  - With grad checkpointing on, `train()` wraps every layer of type `model.layers[0]`. **(Inference)** On hybrid Qwen3.5 only the layer class of layer 0 gets checkpointed.
  - — [trainer.py](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/trainer.py); [mlx-examples #1224](https://github.com/ml-explore/mlx-examples/issues/1224) (custom loss/iterate_batches/callback supported, but `TrainingArgs` is not passed to them)
- **Qwen3.5 training memory bug:**
  - Setup: `mlx-community/Qwen3.5-4B-MLX-4bit`, **M4 Max 36 GB**, batch 1, 4 LoRA layers, grad-checkpoint on, mlx 0.31.2 / mlx-lm 0.31.3.
  - Seq 512: **10.92 GB peak**, succeeded.
  - Seq 1024: Metal OOM at **>32 GB**. Doubling length cost more than 3x memory.
  - Status: open, no fix.
  - — [mlx #3539](https://github.com/ml-explore/mlx/issues/3539)
- **Root cause and fix in progress:**
  - Gated-delta training runs a sequential per-token loop that keeps O(T) state for backprop.
  - A chunkwise-parallel PR measured on **M4 Pro 64 GB**, per single GDN layer:

    | Seq length | Before | After |
    |---|---|---|
    | 1,024 | 10.18 GB / 1.16 s | 0.97 GB / 0.09 s |
    | 2,048 | 31.44 GB | 1.74 GB |
    | 4,096 | 108 GB | 4.73 GB (23x less memory, 65x faster) |

  - Status: **open as of Sept 18–19, 2026**.
  - — [mlx-lm PR #1870](https://github.com/ml-explore/mlx-lm/pull/1870)
- **Third-party workaround:**
  - `mlx-train-perf` v0.7.0 adds `enable_gated_delta_training(model)` (a chunked GatedDelta path) for Qwen3.5.
  - Its `make_loss_fn` handles tied and untied embeddings and right-padded ragged batches.
  - Smoke-tested on Qwen3.5-0.8B-4bit; no performance numbers published.
  - — [mlx-train-perf PR #19](https://github.com/IonDen/mlx-train-perf/pull/19)
- **Other Qwen3.5 LoRA hazards:**
  - A LoRA that targets `linear_attn` projections (`in_proj_qkv`, `in_proj_z`, `out_proj`) faults the GPU at generation in mlx-swift-lm. — [mlx-swift-lm #561](https://github.com/ml-explore/mlx-swift-lm/issues/561)
  - Qwen3.5-9B LoRA crashes on the first backward pass on M5 Max. — [mlx-lm #1206](https://github.com/ml-explore/mlx-lm/issues/1206)
  - Unsloth Studio (MLX) hit Qwen3.5 LoRA VJP errors. — [unsloth #6002](https://github.com/unslothai/unsloth/issues/6002)
- **Usable memory:** on a 24 GB M4 Pro about 20.5 GB is usable after macOS (blog, inference context). — [willitrunai](https://willitrunai.com/blog/qwen-3-5-mlx-apple-silicon-guide)
- **Earlier baseline (M1 64 GB), 4-bit Qwen3.5 LoRA peaks:** 0.8B 3.9 GB, 2B 5.9 GB, 4B 11.1 GB. — [sciences44/mlx-lora-finetune](https://github.com/sciences44/mlx-lora-finetune)

### Inferences
- **CE + Brier on option logits in MLX. Key memory trick: slice the hidden state *before* the LM head.**
  - Qwen vocab is about 150k–250k. Full-vocab logits for 512 tokens × 250k × fp32 ≈ **0.5 GB per sequence**, plus the same again for gradients. **(Estimate)**
  - We only need the logits of the K option tokens at one answer position.
  - Sketch (untested; the attribute names follow mlx-lm's Qwen models, so verify on `qwen3_5`):
    ```python
    def choice_loss(model, tokens, ans_pos, opt_ids, soft_t, lam=1.0):
        # tokens [B,T], ans_pos [B], opt_ids [B,K] token ids of " A"," B"...,
        # soft_t [B,K] teacher probs
        h = model.model(tokens)                                  # [B,T,H], no lm_head
        h = h[mx.arange(h.shape[0]), ans_pos]                    # [B,H], one position per row
        full = (model.lm_head(h[:, None]) if hasattr(model, "lm_head")
                else model.model.embed_tokens.as_linear(h[:, None]))[:, 0]  # [B,V]
        z = mx.take_along_axis(full, opt_ids, axis=1).astype(mx.float32)    # [B,K]
        logp = z - mx.logsumexp(z, axis=1, keepdims=True)
        p = mx.exp(logp)
        ce = -(soft_t * logp).sum(1)            # soft-label CE (= KL + const)
        brier = ((p - soft_t) ** 2).sum(1)      # or vs one-hot gold when available
        return (ce + lam * brier).mean(), mx.array(tokens.shape[0])
    ```
    - Pass it as `train(..., loss=choice_loss, iterate_batches=my_batches)`.
    - `my_batches` yields `(tokens, ans_pos, opt_ids, soft_t)`.
    - Pad K to a fixed maximum and mask the pads with `-inf`, because variable K breaks `mx.compile` shapes.
    - Keep T bucketed, for example 256/384/512, to limit recompiles.
- **Classification-head variant:** replace the `lm_head` slice with a new `nn.Linear(H, K)` for fixed label sets. It learns from scratch, so it needs more data than reusing option-token logits, which start from the model's zero-shot prior. Option-token logits are the better default for Jev's open-ended option lists.
- **Memory budget on M4 Pro 24 GB (Estimate):**
  - Setup: 4-bit base, LoRA rank 8–16 on attention and MLP of all layers, batch 1–2, grad-checkpoint on, sliced head.

  | Model | Seq 512 | Seq 1024 |
  |---|---|---|
  | Qwen3.5-0.8B | ~3–4 GB | fits if the gated-delta fix is used |
  | Qwen3.5-2B | ~5–7 GB | fits if the gated-delta fix is used |
  | Qwen3.5-4B | ~9–11 GB (M4 Max datapoint was 10.9 GB with the full-vocab loss, so the sliced head should be lower) | unsafe in stock mlx-lm (>32 GB observed) |

  - Keep total under about 18 GB so macOS and the IDE survive.
  - Raise the wired limit only if needed: mlx-lm calls `maybe_set_recommended_wired_limit()`.
- **Throughput on M4 Pro (Estimate):**
  - Training is compute-bound, and the M4 Pro has about half an M4 Max's GPU cores.
  - A reasonable planning figure is **about the M1 Max / M1 64 GB numbers**: 0.8B about 400–500 tok/s, 4B about 100–130 tok/s at 4-bit.
  - So 10k × 512-token examples is **about 3 h (0.8B)** to **about 11–14 h (4B)** per epoch.
  - This is unverified: no M4 Pro training benchmark was found.
- **Sequence packing:** mlx-lm has no packing for our loss. Length-sorted batching is already built into `iterate_batches` (it sorts by length), which removes most padding waste. Packing would break the one-answer-position-per-row loss, so skip it.
- **bf16:** 4-bit QLoRA computes in the model's dtype (bf16/fp16). The sketch casts option logits to fp32 before the softmax, which is the only place precision matters.

### Gaps
- No published M4 Pro (any RAM) mlx-lm training tok/s or peak-memory numbers.
- No confirmation that PR #1870 is merged. Check before relying on seq > 512 with Qwen3.5.
- There is no verified mlx-lm example of a classification head on Qwen3.5. The sketch above is my construction from the `train()` signature.

---

## 2. PyTorch MPS alternatives (HF PEFT/TRL, bitsandbytes, Unsloth on Mac)

### Takeaway
HF Transformers + PEFT train on MPS in bf16 (macOS 14+). The main memory killers on MPS:
- **no CPU offload** (`device_map="auto"` cannot spill)
- an **unbounded Metal graph cache for variable shapes** (bound it with `torch_empty_cache_steps`, PyTorch 2.13+)

4-bit QLoRA and 8-bit optimizers on MPS exist only through a third-party `mps-bitsandbytes` with no speed numbers. Use MLX for decoder LoRA. Use PyTorch MPS mainly for encoders (ModernBERT, sentence-transformers), where no quantization is needed.

### Cited Findings
- **HF Apple Silicon guide:**
  - Trainer auto-detects MPS.
  - bf16 and fp16 mixed precision are supported; bf16 needs macOS 14+.
  - Some ops are missing, so set `PYTORCH_ENABLE_MPS_FALLBACK=1`.
  - "MPS requires the entire model to fit in unified memory, so `device_map="auto"` can't offload layers to the CPU".
  - safetensors 0.8 + PyTorch 2.9 load weights into Metal buffers without a copy (about half the load-time memory, 5–6x faster).
  - **The graph cache has "no eviction policy". Variable-length inputs grow it "and can eventually exhaust unified memory"**. Set `torch_empty_cache_steps` (graph-cache clearing needs PyTorch 2.13+).
  - — [HF Transformers: Apple Silicon](https://huggingface.co/docs/transformers/en/perf_train_special)
- **HF Accelerate MPS guide:** `dataloader_num_workers=0`, `pin_memory=False`. — [HF Accelerate MPS](https://huggingface.co/docs/accelerate/usage_guides/mps)
- **mps-bitsandbytes (third-party):**
  - Provides NF4/FP4 4-bit, INT8/FP8, and Adam8bit / AdamW8bit / Lion8bit plus paged variants.
  - A QLoRA-with-PEFT example is included.
  - It lists memory figures (7B: 14 GB fp16 → 3.5 GB NF4) but **no speed benchmarks**.
  - — [mpsops/mps-bitsandbytes](https://github.com/mpsops/mps-bitsandbytes)
  - An upstream bitsandbytes PR adds an MPS backend by delegating to that package; I did not confirm whether it was merged. — [bitsandbytes PR #1853](https://github.com/bitsandbytes-foundation/bitsandbytes/pull/1853)
- **Unsloth:**
  - Official docs say "Mac: Training, MLX and GGUF inference are ALL supported" (via Unsloth Studio), while "Apple/Silicon/MLX is in the works" for Unsloth Core.
  - The minimum-VRAM table on CUDA: QLoRA 3B 3.5 GB / 8B 6 GB; LoRA-16bit 3B 8 GB / 8B 22 GB ("absolute minimum").
  - — [Unsloth requirements](https://unsloth.ai/docs/get-started/fine-tuning-for-beginners/unsloth-requirements)
  - Studio's MLX path had Qwen3.5 LoRA bugs. — [unsloth #6002](https://github.com/unslothai/unsloth/issues/6002)
- **mlx-tune (formerly "unsloth-mlx"):** a community project, not official Unsloth, with an Unsloth-compatible API over MLX (SFT/DPO/ORPO/GRPO) and GGUF export. — [mlx-tune](https://github.com/ARahim3/mlx-tune); [PyPI unsloth-mlx](https://pypi.org/project/unsloth-mlx/0.3.5/)

### Inferences
- For decoders on 24 GB:
  - bf16 LoRA in PyTorch MPS of a 4B model is about 8 GB of weights before activations, with no 4-bit unless you adopt mps-bitsandbytes. That leaves much less headroom than MLX QLoRA.
  - A 0.8B–2B bf16 LoRA in PEFT on MPS is fine if you want a PyTorch-only code path shared with the cloud. **(Estimate)**
- Pad to fixed length buckets on MPS for the same reason as MLX compile: every new shape costs a Metal graph.

### Gaps
- No measured PEFT-on-MPS vs MLX tok/s comparison for the same model on the same Mac.
- No speed data for mps-bitsandbytes NF4 matmuls. They may be slow (dequant-per-op), unverified.

---

## 3. Memory-efficient optimizers and PEFT variants; freezing; frozen-feature heads

### Takeaway
At 0.8B–4B with LoRA, optimizer state is already tiny: rank 8–16 means about 0.2–0.5% of parameters. **Activations and logits dominate, not Adam state.** So 8-bit Adam, GaLore and paged optimizers buy almost nothing here. They matter only for *full* fine-tunes (encoders, or a full 0.8B).

The biggest win for our use case is **"cache hidden states once, train a head in seconds"**. Then spend LoRA budget only on the best candidate. Among LoRA variants:
- rsLoRA / LoRA+ are free (config-only).
- PiSSA speeds convergence.
- DoRA costs memory and is not a clear win.

### Cited Findings
- **QLoRA:** 4-bit NF4 base + double quantization + paged optimizers let a 65B model be fine-tuned on one 48 GB GPU with 16-bit fine-tune quality. — [arXiv 2305.14314](https://arxiv.org/abs/2305.14314)
- **GaLore:** projects gradients to low rank. It cuts optimizer-state memory by up to 65.5% and enabled pretraining a 7B model on a 24 GB RTX 4090 without offloading. It targets full-parameter training, not LoRA. — [arXiv 2403.03507](https://arxiv.org/abs/2403.03507)
- **LoRA+:** uses different learning rates for A and B (B about 16x higher). It reports up to about 2x faster convergence and 1–2% gains at the same cost. — [arXiv 2402.12354](https://arxiv.org/abs/2402.12354)
- **rsLoRA:** scale α/√r instead of α/r, so higher ranks keep learning. It is config-only. — [arXiv 2312.03732](https://arxiv.org/abs/2312.03732)
  - The MLX↔PEFT converter explicitly maps rsLoRA scaling. — [unsloth-zoo PR #957](https://github.com/unslothai/unsloth-zoo/pull/957)
- **PiSSA:**
  - Initializes from the principal singular vectors and converges faster than LoRA.
  - Gemma-7B GSM8K: 77.7% vs LoRA 74.53%.
  - — [PiSSA (OpenReview)](https://openreview.net/pdf?id=6ZBHIEtdP4)
  - A secondary guide claims 30–50% faster convergence; this is unverified. — [Spheron](https://www.spheron.network/blog/peft-methods-2026-dora-galore-pissa-vera-guide/)
- **DoRA memory overhead:**
  - Reported at up to 341% more memory at r=16 for the naive implementation vs about 25% for the "simple" variant. — [LoFT arXiv 2505.21289](https://arxiv.org/pdf/2505.21289)
  - Practitioner reports are mixed on accuracy (e.g. "DoRA was slower AND less accurate"; anecdotal). — [Medium](https://medium.com/codetodeploy/i-compared-lora-vs-dora-dora-was-slower-and-less-accurate-heres-why-e0dd7d19627d)
  - mlx-lm supports `--fine-tune-type dora`. — [LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)
- **MLX optimizers available:** SGD, RMSprop, Adagrad, AdaDelta, Adam, AdamW, Adamax, Lion, **Adafactor**, **Muon**, MultiOptimizer. There is **no 8-bit Adam in MLX core**. — [mlx optimizers.py](https://github.com/ml-explore/mlx/blob/main/python/mlx/optimizers/optimizers.py)
- **Frozen-feature probes:**
  - Lightweight probes on frozen LLM hidden states kept or improved accuracy *and improved calibration* vs generative answers.
  - Llama-3.3-70B-Instruct: 79.0% vs 78.8%. Base Llama-3.1-8B: 40.7% → 54.0%.
  - — [medRxiv 2025.09.17.25336018](https://www.medrxiv.org/content/10.1101/2025.09.17.25336018v2.full.pdf)
  - Caution: linear probes can pick up task *format* rather than the intended property. — [arXiv 2606.02907](https://arxiv.org/html/2606.02907)

### Inferences
- **Frozen-feature recipe (Estimate):**
  - Run the 4-bit base forward once over the dataset.
  - Save the answer-position hidden state from 2–3 layers (e.g. middle and last). For Qwen3.5-4B, H is about 2,560, so 100k examples × 3 layers × 2,560 × fp16 ≈ **1.5 GB on disk**.
  - Extraction cost is prefill only, with no backward: roughly 3x cheaper than a LoRA epoch, i.e. about 1–4 h for 100k × 512 tokens on 0.8B–4B.
  - Then train a logistic or MLP head with CE + Brier in **seconds to minutes** on CPU/MLX.
  - This also gives a cheap **ensemble**: K heads with different seeds or bootstraps for about zero extra cost, for Stack D's "not decided".
  - Limit: a head cannot handle *open-ended option lists* unless you score (state, option) pairs. Do that as a pairwise binary head on each option's hidden state, then softmax across options.
- **LoRA ensemble on 24 GB (Estimate):**
  - K adapters train sequentially: K × single-run time, same peak memory.
  - Cheaper alternatives:
    - (a) different seeds on only the last 4–8 layers (`--num-layers 4`), roughly 2–3x faster per member;
    - (b) one LoRA plus K frozen-feature heads;
    - (c) MC-dropout on one LoRA (`dropout > 0`).
- **Default config for us:**
  - QLoRA 4-bit base, rank 16, rsLoRA scaling, LoRA+ LR ratio.
  - Target q/k/v/o and MLP of the full-attention layers only. Avoid `linear_attn` projections on Qwen3.5 until the MLX bugs are fixed.
  - Optimizer: AdamW (Adafactor only for full fine-tunes).
  - `--num-layers 8–16`, grad-checkpoint on, batch 2 × grad-accum 8.
  - DoRA and GaLore: skip.
- **Label-invariance adversarial training (Estimate):**
  - Each example becomes a pair (clean, clean + injected fake evidence) with loss = CE + Brier on both + λ·symmetric-KL(p_clean, p_injected).
  - Put both in one batch of 2 (2x activations) or use grad-accum over the pair.
  - Cost is about 2x tokens per example, and the injected copy is longer, so keep base examples ≤ about 400 tokens to stay under the 512 Qwen3.5 ceiling.

### Gaps
- No measured head-vs-LoRA accuracy comparison for *our* task type (agent-action gating) was found.
- No MLX or MPS measurement of DoRA, PiSSA or LoRA+ overhead on Apple Silicon.

---

## 4. Data efficiency (fewer steps)

### Takeaway
The cheapest steps are the ones you never run:
- Deduplicate and filter teacher-generated data before training.
- Train on soft labels, which carry more signal per example.
- Use the frozen-feature head as an active-learning selector to decide which examples go to the expensive LoRA runs.

### Cited Findings
- **SemDeDup:** embedding-based semantic dedup removed about 50% of LAION with minimal performance loss, halving training time. — [arXiv 2303.09540](https://arxiv.org/abs/2303.09540)
- **SetFit:** contrastive sentence-transformer fine-tuning + a head reaches strong few-shot accuracy, e.g. competitive with much larger models at 8 labels per class. — [arXiv 2209.11055](https://arxiv.org/abs/2209.11055)
- **Soft-label distillation** improves calibration (ECE −43%, Brier −34% vs hard labels); see the previous notes. — [arXiv 2605.11954](https://arxiv.org/abs/2605.11954)
- Fine-tuned classifiers saturate around 200–500 labels per fixed task (previous notes). — [arXiv 2406.08660](https://arxiv.org/html/2406.08660v1)

### Inferences
- **Pipeline (Estimate):**
  1. Generate and teacher-label locally.
  2. Dedup by embedding cosine > about 0.95 (ModernBERT or Qwen3-Embedding, minutes on Mac).
  3. Drop examples where teacher entropy is near zero *and* a frozen-feature head already agrees with high confidence. These are easy, low-information examples.
  4. Oversample high-entropy / disagreement examples (uncertainty-based active learning).
  5. Curriculum: short, clean examples first; injected-evidence pairs later.
  - Plausibly this cuts a 100k set to 20–40k effective examples with no loss. It needs our own ablation.
- **Synthetic-data quality filter:**
  - Keep an example only if two independent teacher calls (or teacher + self-consistency) agree within a tolerance on the option distribution.
  - Disagreement examples go to a small human-review queue, which also seeds the gold calibration set.

### Gaps
- No source quantifies active-learning or curriculum step savings specifically for LLM-teacher soft-label distillation into small classifiers. These are heuristics to validate.

---

## 5. Encoder training on Mac (ModernBERT / sentence-transformers / SetFit)

### Takeaway
Encoder full fine-tunes fit easily in 24 GB with PyTorch MPS (bf16). ModernBERT-base is about 150M params and large about 400M; full AdamW state is about 16 bytes/param, i.e. about 2.4 / 6.4 GB **(Estimate)**. The practical risks are:
- MPS op gaps (use the fallback env var)
- graph-cache growth with variable lengths (pad to buckets, set `torch_empty_cache_steps`)
- no FlashAttention / unpadding on MPS. ModernBERT's speed advantage partly relies on those on CUDA, so expect a smaller advantage over BERT on Mac **(Inference)**.

### Cited Findings
- MPS bf16 needs macOS 14+; there is no CPU offload; the graph cache is unbounded for variable shapes. — [HF Apple Silicon](https://huggingface.co/docs/transformers/en/perf_train_special)
- Older report of bad BERT metrics on M1 MPS (historical; validate against CPU on a small run). — [pytorch #82707](https://github.com/pytorch/pytorch/issues/82707)
- ModernBERT-base: 5 epochs of about 15k examples took 321 s on an NVIDIA GPU (vs 1,048 s BERT-base); no Mac figure. — [philschmid](https://www.philschmid.de/fine-tune-modern-bert-in-2025)
- mlx-tune supports embedding fine-tuning for BERT / ModernBERT / Qwen3-Embedding on MLX (no benchmarks). — [mlx-tune](https://github.com/ARahim3/mlx-tune)

### Inferences
- **(Estimate, M4 Pro 24 GB):** ModernBERT-base full fine-tune, seq 512, batch 16, bf16 takes about 6–10 GB. 15k × 5 epochs is roughly 30–60 min (NVIDIA 321 s × 3–4x Apple gap × about 2x for Pro vs Max, plus attention without FlashAttention).
- ModernBERT-large: batch 8 + gradient checkpointing, about 10–14 GB, roughly 2–3x longer.
- Run a 200-step CPU-vs-MPS loss check before trusting MPS metrics.
- SetFit is the lowest-cost option for small label sets: the contrastive phase on sentence pairs is short. Good for per-customer "Choice" routers.

### Gaps
- No measured ModernBERT, sentence-transformers or SetFit training time or memory on any M-series chip was found.

---

## 6. When the Mac isn't enough: free and cheap cloud GPUs, and moving adapters back

### Takeaway
Use the Mac for:
- teacher labelling
- data filtering
- frozen-feature heads
- 0.8B–2B LoRA at ≤512 tokens
- evaluation

Push these to Kaggle (30 GPU-h/week free, T4×2 or P100) or Modal ($30/month free credit ≈ 50 T4-hours or 37 L4-hours):
- 4B LoRA
- sequences > 512 on Qwen3.5 (until the MLX gated-delta fix lands)
- adversarial-pair runs
- K-member ensembles

Moving adapters back:
- A PEFT → MLX converter exists but is in an **open PR** (unsloth-zoo #957).
- Otherwise, merge in PEFT and re-quantize with `mlx_lm.convert`, or go to GGUF via llama.cpp.

### Cited Findings
- **Kaggle:** 30 h/week GPU (sometimes more), 9 h max per session. P100 16 GB and T4×2 (2×16 GB) share one quota. — [Kaggle GPU docs](https://www.kaggle.com/docs/efficient-gpu-usage); [aicreditmart summary](https://aicreditmart.com/ai-credits-providers/kaggle-free-gpu-tpu-30-hours-week-access-guide-2026/)
- **Colab free:**
  - Up to 12 h per session, not guaranteed; dynamic limits; about 90 min idle timeout.
  - "access to expensive resources is heavily restricted" on the free tier.
  - Weekly hours about 15–30 per secondary sources.
  - — [Colab FAQ](https://research.google.com/colaboratory/faq.html); [aicreditmart Colab](https://aicreditmart.com/ai-credits-providers/google-colab-free-tier-t4-gpu-access-guide-2026/)
- **Modal Starter:**
  - Free, with $30/month compute credit and 10 GPU concurrency.
  - Rates: T4 $0.000164/s (about $0.59/h), L4 $0.000222/s (about $0.80/h), A10 $0.000306/s (about $1.10/h).
  - — [Modal pricing](https://modal.com/pricing); [Markaicode](https://markaicode.com/pricing/modal-pricing/)
- **Adapter interop:**
  - unsloth-zoo PR #957 adds bidirectional MLX ↔ PEFT LoRA conversion. PEFT `lora_A` [r, in] ↔ MLX `lora_a` [in, r] (transpose). Scaling maps α/r (α/√r for rsLoRA). DoRA magnitudes are supported; embedding LoRA is excluded.
  - Reported as bitwise-lossless round-trips (>0.9996 correlation).
  - **Status: open, awaiting review (last commits Aug 18, 2026).**
  - — [unsloth-zoo PR #957](https://github.com/unslothai/unsloth-zoo/pull/957)
  - The manual route is to rewrite `adapter_config.json` into PEFT format (target_modules from the `*_proj` keys, r, lora_alpha) and rename keys. — [mlx discussion #1507](https://github.com/ml-explore/mlx/discussions/1507)
  - `mlx_lm.fuse --export-gguf` only supports Llama/Mistral/Mixtral-style fp16, so Qwen3.5 needs the llama.cpp converter route. — [LORA.md](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md)
  - Loading bf16 LoRA adapters natively in MLX via vllm-metal was a bugfix PR (context only). — [vllm-metal #690](https://github.com/vllm-project/vllm-metal/pull/690)

### Inferences
- **Split (Estimate):**

  | Where | What |
  |---|---|
  | **Mac** | Teacher labelling (gpt-oss-20b doesn't fit on a T4 at useful speed anyway); dedup and filtering; frozen-feature extraction + heads; 0.8B–2B MLX LoRA sweeps at seq ≤512; ModernBERT; all evaluation and calibration (temperature scaling needs only logits) |
  | **Kaggle T4×2** | 4B PEFT QLoRA (bitsandbytes CUDA + Unsloth work there); seq 1–2k; adversarial pairs; ensembles. Use one T4 per ensemble member in parallel (two members per session). Upload data as a private Kaggle dataset; download `adapter_model.safetensors` (a few MB–100 MB) |
  | **Modal** | Overflow and quick A/B runs. $30 ≈ 37 L4-hours/month; no weekly quota fights; scriptable from the Mac |

- **T4 caveats (background knowledge, not fetched here):** Turing has no bf16 support, so use fp16 with loss scaling or Unsloth's handling. The P100 is older still, so prefer T4×2.
- **Throughput sanity (Estimate):** a T4 does roughly the same LoRA tok/s as a Max-class Mac for 4B, not dramatically more. The cloud's value is *parallel, unattended hours* and escaping MLX's Qwen3.5 memory bug, not raw speed. Two T4s × 30 h/week ≈ one extra overnight Mac per weekday.
- **Coming back to the Mac:**
  - (a) Merge in PEFT → `mlx_lm.convert -q` to a 4-bit MLX model. This is the safest route but ships a full model per adapter.
  - (b) Convert the adapter with PR #957's code or a 30-line key remap, keeping one shared 4-bit base plus small adapters. This is better for ensembles.
  - (c) llama.cpp `convert_lora_to_gguf.py` for GGUF inference.
  - After any conversion, verify with a logit-diff test on 50 examples, comparing max |Δp| on option probabilities.
- **Legal:** keep the Kaggle notebooks private, since data and adapters there count as "our" data, and never include Jev outputs (per GOAL.md).

### Gaps
- No measured T4 vs M4 Pro LoRA throughput for the same model.
- No independent confirmation of current Kaggle weekly hours beyond Kaggle docs and aggregator pages. The quota varies ("30 h or sometimes higher").
- The PR #957 merge status may change. Re-check before depending on it.

---

## Bottom line: the 24 GB recipe (all Estimates unless cited above)

| Stage | Where | Settings | Peak mem (M4 Pro 24 GB) | Time |
|---|---|---|---|---|
| Frozen-feature extraction, 0.8B–4B | Mac MLX, forward only | 4-bit, seq ≤512, batch 4–8 | 2–6 GB | ~1–4 h per 100k ex |
| Head training (CE + Brier), K-head ensemble | Mac, CPU/MLX | logistic/MLP on cached states | <2 GB | seconds–minutes |
| LoRA 0.8B/2B, option-logit CE + Brier | Mac mlx-lm, custom `loss=` | QLoRA r16, rsLoRA, LoRA+, `--grad-checkpoint`, batch 2×accum 8, seq ≤512, sliced head | ~3–7 GB | ~3–6 h per 10k-example epoch |
| LoRA 4B | Mac only at seq ≤512 (10.9 GB measured on M4 Max for 4B / 512 / bs1), else Kaggle | same | ~9–11 GB | ~11–14 h per 10k epoch on Mac |
| Adversarial label-invariance pairs | Kaggle T4×2 or Mac at ≤400-token bases | + sym-KL term | ~2x the single run | ~2x |
| ModernBERT-base/large full FT | Mac PyTorch MPS bf16 | bucketed padding, `torch_empty_cache_steps`, fallback env | 6–14 GB | 0.5–3 h per 15k×5 epochs |
| Return adapters | PEFT → MLX via PR #957 or merge + `mlx_lm.convert -q` | logit-diff check | – | minutes |
