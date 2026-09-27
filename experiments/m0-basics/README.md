# M0: Measure the basics

**Goal:** replace the most important estimates in [DESIGN.md](../../DESIGN.md) with real numbers from our Mac. See [EXPERIMENTS.md](../../EXPERIMENTS.md) for why.

**Machine:** MacBook Pro M4 Pro (12-core CPU, 16-core GPU), 24 GB, macOS 26.2.
**Software:** Python 3.12.13 (uv venv `.venv`), mlx 0.32.2, mlx-lm 0.31.3.
**Models (Apache-2.0):** `mlx-community/Qwen3.5-{0.8B,4B}-MLX-{8bit,4bit}`. Weights verified by SHA-256 against the Hugging Face file names.
**Data:** `edinburgh-dawg/mmlu-redux-2.0` (CC-BY-4.0), human-verified rows only (`error_type == ok`).

## How to run
```
source .venv/bin/activate
python experiments/m0-basics/m0.py e1                    # readout sanity, all models
python experiments/m0-basics/m0.py e2 --model 0.8b-8     # speed
python experiments/m0-basics/m0.py e3 --model 0.8b-8     # batch / cache equality
python experiments/m0-basics/m0.py e4                    # 8-bit vs 4-bit
python experiments/m0-basics/m0.py e5 --model 0.8b-8     # heat (10 min)
```
Raw results are JSON files in `results/`.

## How the readout works
- The chat prompt (with `enable_thinking=False`) ends right before the assistant's first token.
- The **backbone** reads all tokens (`model.language_model.model`). Only the **last position** is projected to vocabulary logits, in **float32**. Softmax over the tokens `A`–`D` gives the option probabilities. "Letter mass" is the total probability on A–D (it checks format compliance).
- "Warm" = the shared state is read once into a cache (`prefill`); each question runs on a `deepcopy` of that cache. "Batched" = K copies merged into one batch, with questions right-padded (padding comes after the read position, so it can't affect it).

## Results so far (p50 = median)

### E1: readout sanity (20 questions)
| Model | Accuracy | Letter mass (mean / min) |
|---|---|---|
| 0.8B 8-bit | 55% | 0.999 / 0.996 |

Bug found and fixed: a bf16 logsumexp gave letter mass 1.012 (impossible); switching to float32 fixed it.

### E2: speed, 0.8B 8-bit
| State | Cold read (all) | Warm, 1 question | 4 q sequential | 4 q batched | 16 q sequential | 16 q batched | Peak memory |
|---|---|---|---|---|---|---|---|
| 512 tok | 218 ms | 56 ms | 168 ms | 150 ms | 635 ms | 771 ms | 2.5 GB |
| 2,048 tok | 850 ms | 43 ms | 129 ms | 125 ms | 748 ms | 892 ms | 2.7 GB |
| 8,192 tok | 4,470 ms | 39 ms | 161 ms | 213 ms | 841 ms | 1,314 ms | 4.6 GB |

The question suffix is ~70 tokens (question + 4 options + template).

### E2: speed, 4B 8-bit (10 runs each)
| State | Cold read (all) | Warm, 1 question | 4 q sequential | 4 q batched | 16 q sequential | 16 q batched | Peak memory |
|---|---|---|---|---|---|---|---|
| 512 tok | 1,849 ms | 304 ms | 1,050 ms | 956 ms | 5,124 ms | 6,563 ms | 7.2 GB |
| 2,048 tok | 6,606 ms | 293 ms | 831 ms | 834 ms | 4,585 ms | 6,303 ms | 8.0 GB |
| 8,192 tok | 34,237 ms | 301 ms | 1,038 ms | 1,057 ms | 4,946 ms | 6,809 ms | 11.9 GB |

### Check: is our code slow, or the model? (2,048-token prompt, `mlx_lm.generate` reported prompt speed)
| Model | mlx-lm's own prefill | Our backbone-only prefill (E2 cold) |
|---|---|---|
| 0.8B 8-bit | 1,516 tok/s | ~2,400 tok/s |
| 4B 8-bit | 236 tok/s | ~310 tok/s |
| 4B 4-bit | 348 tok/s | — |

→ **Our code is faster than mlx-lm's own path** (we skip the vocabulary projection except at the last position). The slowness is the **model + runtime**: Qwen3.5's hybrid Gated DeltaNet layers read about 3× slower than the standard-attention models in the BaseRT M4 Pro reference (Llama-3.2-3B ~850–940 tok/s). **Open question for the design:** compare a standard-attention model (e.g. Qwen3, Apache-2.0) at the same size.

### E3: are modes equal? 0.8B 8-bit, 16 questions on a 2k-token state
| Comparison | Max diff | Mean diff (per question) | Same top answer |
|---|---|---|---|
| Same mode repeated | **0.0** | 0.0 | 16/16 |
| Batched vs one-by-one | 0.071 | 0.032 | 16/16 |
| Warm (cached) vs cold | 0.083 | 0.030 | **15/16** |

Same test on **4B 8-bit:** batched vs single: max 0.030, mean 0.006, 16/16 same top. Warm vs cold: max 0.034, mean 0.006, 16/16 same top. Same mode repeated: 0.0. The bigger model is about 5× more stable across modes.

### E4: 8-bit vs 4-bit (200 human-verified MMLU questions, 20 subjects, none from E1)
| | 0.8B 8-bit | 0.8B 4-bit | 4B 8-bit | 4B 4-bit |
|---|---|---|---|---|
| Accuracy | 50.5% | 49.0% | **82.5%** | 80.0% |
| Brier (lower = better) | 0.619 | 0.627 | **0.244** | 0.304 |
| NLL | 1.276 | 1.235 | **0.489** | 0.601 |
| KL(8→4) mean / p99 | — | 0.179 / 1.605 | — | 0.118 / 0.939 |
| **Top answer changes 8→4** | — | **29%** | — | **13%** |

→ **Confirmed: use 8-bit.** 4-bit changes 29% (0.8B) and 13% (4B) of answers, and makes the 4B's confidence about 25% less honest (Brier +0.06). The research predicted 21–26% for small models, so the measured effect is even larger. The 0.8B is weak on knowledge questions (50%, chance = 25%), so treat it as a cheap screener only.

### E5: heat (0.8B 8-bit, 4 batched questions on a 2k-token cached state, non-stop for 10 minutes)
p50 per minute (ms): 271, 235, 206, 176, 174, 170, 174, 186, 182, 186.
→ **No thermal slowdown.** Minutes 1–3 were slower (warm-up / system settling right after E4), then stable at ~170–186 ms. The absolute value differs from E2's 4-question row because these are 4 different (longer) questions.

## M0b: standard-attention Qwen3 vs hybrid Qwen3.5 (2026-09-26)
Models (Apache-2.0, verified on HF): `mlx-community/Qwen3-0.6B-8bit`, `mlx-community/Qwen3-4B-Instruct-2507-8bit`. Same code, questions and settings as M0. Live logs are in `experiments/logs/`.

**Accuracy (same 200 questions as E4)**
| Model | Accuracy | Brier | NLL | Letter mass (min) |
|---|---|---|---|---|
| Qwen3.5-0.8B 8-bit | 50.5% | 0.619 | 1.276 | 0.996 (E1) |
| Qwen3-0.6B 8-bit | 43.0% | 0.913 | 2.377 | **0.018** (sometimes doesn't answer with a letter) |
| Qwen3.5-4B 8-bit | 82.5% | **0.244** | **0.489** | — |
| Qwen3-4B-Instruct-2507 8-bit | **84.5%** | 0.300 | **2.066** (very overconfident when wrong) | 1.000 |

**Speed (p50)**
| | Qwen3.5-0.8B | Qwen3-0.6B | Qwen3.5-4B | Qwen3-4B-Instr. |
|---|---|---|---|---|
| Cold read, 512 tok | 218 ms | 181 ms | 1,849 ms | **914 ms** |
| Cold read, 2k tok | 850 ms | 797 ms | 6,606 ms | **4,020 ms** |
| Cold read, 8k tok | 4,470 ms | 5,264 ms | 34,237 ms | not run (memory) |
| Warm 1 question, 512 | 56 ms | 36 ms | 304 ms | 173 ms |
| Warm 1 question, 2k | 43 ms | 50 ms | 293 ms | 257 ms |
| Warm 1 question, 8k | **39 ms** | 156 ms | **301 ms** | not run |
| Peak memory, 2k state | 2.7 GB | 5.4 GB | 8.0 GB | — |

**⚠️ Incident:** E2 for Qwen3-0.6B at an 8k state with 16 cache copies used up the RAM (swap 27.7 / 28.7 GB). The process hung for 30 min and was killed. **Cause:** standard attention keeps a KV cache in every layer (28–36 layers), while Qwen3.5 keeps one only in every 4th layer. 16 copies × an 8k state is too much for 24 GB.

**Verdict**
- **T1 (screener): keep Qwen3.5-0.8B.** Qwen3-0.6B is no faster at reading, is less accurate, has worse calibration, and sometimes ignores the answer format.
- **T2 (decider): keep Qwen3.5-4B for now.**
  - Qwen3-4B reads cold **1.6–2× faster** and is 2 points more accurate.
  - But: (a) with read-ahead, cold reading happens while the agent is thinking, so the warm cost matters more, and there the two are close, with Qwen3-4B's cost **growing** with state length; (b) its memory per cached state is several times larger, which limits sessions and copies on 24 GB; (c) it is **badly overconfident** (NLL 2.07 vs 0.49), which conflicts with the "honest" priority.
  - **To test later:** temperature scaling might fix most of Qwen3-4B's overconfidence. If so, and read-ahead turns out not to cover all reading, Qwen3-4B becomes a real option.
- **Corrects the M0 guess:** "standard attention is ~3× faster" holds only partly: 1.6–2× for 4B, and **no gain** for the small model.

## Conclusions: what M0 changes in the design
1. **The warm cache is the key.** One question costs ~40 ms (0.8B) or ~300 ms (4B) **whatever the state size**, while cold reads are slow: 0.8B reads ~2,400 tok/s (2k = 0.85 s); 4B reads ~310 tok/s (2k = 6.6 s, 8k = 34 s). → **Read-ahead is mandatory**, not optional: the state must already be cached when the tool call arrives.
2. **Use 8-bit** (E4: 4-bit flips 29% / 13% of answers and hurts calibration).
3. **Tier roles, measured:**
   - **T1 = 0.8B**: ~40 ms per question, but weak (50% on MMLU). Screening only; rules (T0) must carry most calls.
   - **T2 = 4B**: ~300 ms per question warm, 82.5% on MMLU, better calibrated. 3 questions ≈ 1 s, which fits the 1–3 s T2 budget. But the "remove each part and re-ask" check at 300 ms per re-score is expensive, so it must stay pruned (screen with 0.8B, confirm the top few with 4B).
4. **Few, short questions:** cost grows with the question suffix (~70 tokens here), so keep options and wording short.
5. **Naive batching doesn't help.** Sequential copies are as fast or faster; real multi-question speed needs a shared-prefix tree mask (Path 2).
6. **One compute mode everywhere.** Repeatable within a mode (diff 0.0), but across modes probabilities move by ~3 points on average (0.8B; up to 8) or ~0.6 points (4B; up to 3), and once flipped a 0.8B answer. → Calibrate in exactly the production mode: warm cache, one question per copy.
7. **New open question: Qwen3.5 reads slowly on MLX.** Our code is already faster than mlx-lm's own path; the hybrid Gated DeltaNet layers seem to be the cause (~3× slower than standard-attention references on the same chip). **Next experiment (M0b):** measure a standard-attention model of similar size (Qwen3 family, Apache-2.0) and Qwen3-Reranker-0.6B, for cold read speed, warm cost and accuracy. If one is much faster at similar quality, switch.
8. **Disk:** after M0, 13 GB free, so no room for the 13 GB teacher (gpt-oss-20b) without clearing space.
