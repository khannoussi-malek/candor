# M10 prep Q2: stronger open models for T2 / T1 (checked 2026-10-03)

## Summary
Only one candidate is a clear step up and fits: **Qwen3.5-9B at 4-bit (5.95 GB weights, Apache-2.0, MLX exists)**, about +0.8 GB over today's 4B 8-bit. 9B at 8-bit (10.4 GB) does not fit. It is better on Qwen's own reasoning and tool-use scores, but it is about 2x the compute per token, so it makes "too slow" worse, and the frozen gates (thresholds fitted for the 4B) must be re-fitted. For T1, Qwen3.5-2B (1.7 GB at 4-bit, 2.7 GB at 8-bit) is the natural upgrade of 0.8B (1.0 GB at 8-bit). No model has a published *prompt-injection-judge* score for the "T2 reads untrusted text" job; the benchmarks below are general. Nothing here replaces our own measurement.

## Memory budget (our numbers)
Measured peak with 4B 8-bit + 0.8B + shadow = 12.1 GB (M9b soak, latency_split.json). Limit 14 GB. Headroom about 1.9 GB (estimate for other models: weights delta only, KV cost per token is the same for the same layer layout).

## Facts (licences from the HF API `cardData.license`; sizes = sum of .safetensors in the mlx-community repo; 2026-10-03)
| Model | Licence | MLX repo and size | Fits? | Status / notes |
|---|---|---|---|---|
| Qwen3.5-4B (today, T2) | apache-2.0 | Qwen3.5-4B-MLX-8bit 5.14 GB; 4bit 3.03 GB | yes | VERIFIED |
| Qwen3.5-0.8B (today, T1) | apache-2.0 | MLX-8bit 1.00 GB; 4bit 0.63 GB | yes | VERIFIED |
| **Qwen3.5-9B** | apache-2.0 | mlx-community/Qwen3.5-9B-MLX-4bit **5.95 GB**; 8bit 10.43 GB | 4-bit: yes (est. peak ~12.9 GB); 8-bit: no (est. ~17.4 GB) | VERIFIED size/licence; peak is an ESTIMATE. 32 layers, 8 full-attention (4 KV heads, head dim 256), same cache shape as the 4B |
| Qwen3.5-2B (T1 candidate) | apache-2.0 | MLX-4bit 1.72 GB; 8bit 2.66 GB | yes | VERIFIED; head must be re-fitted on its hidden state (2048 dims vs 1024) |
| Qwen3-4B-Thinking-2507 | apache-2.0 | 4bit 2.26 GB; 8bit 4.27 GB | yes | VERIFIED. Older (2025-08); M0b found Qwen3-4B overconfident (NLL 2.07 vs 0.49) and heavier per cached state (standard attention). Not recommended |
| Phi-4-mini-instruct / -reasoning (3.8B) | MIT | 4bit 2.16 GB | yes | VERIFIED licence. Training-data origin not checked (Rule: not used until checked). Standard attention (big cache) |
| Granite-4.0-h-micro (3.2B, hybrid Mamba) | apache-2.0 | 4bit 1.80 GB | yes | VERIFIED licence/size. No injection-judge score found |
| SmolLM3-3B | apache-2.0 | 4bit exists (size not read) | yes | VERIFIED licence; weaker class; skip |
| Olmo-3-7B-Instruct / Think | apache-2.0 | Instruct 4bit exists (size not read, est. ~4 GB) | probably | licence VERIFIED; fully open data. Standard attention |
| Ministral-3-8B/3B-Instruct-2512 | apache-2.0 | MLX repo not checked | UNCLEAR | |
| Qwen3Guard-Gen-0.6B / 4B / 8B | apache-2.0 | 0.6B MLX 1.19 GB; 4B community MLX conversions exist (not mlx-community) | 0.6B yes | VERIFIED licence. It is a content-safety (harm) classifier family; **suitability for prompt-injection or tool-action judging: UNCLEAR, not tested** |
| gpt-oss-20b / gpt-oss-safeguard-20b | apache-2.0 | MXFP4-Q4 11.18 GB; Q8 12.08 GB | **no** (12.1 + 11 GB) | VERIFIED size |
| Llama-Prompt-Guard-2-86M | "other" (Llama licence), gated | n/a | n/a | VERIFIED licence tag: **not used** (not Apache/MIT) |
| protectai/deberta-v3-base-prompt-injection-v2 (184M) | apache-2.0 | n/a (not an LLM) | yes | Card: training data = 8 MIT datasets + 1 CC-BY-3.0 (+ others listed); "does not detect jailbreak, English only"; project no longer maintained. VERIFIED card. Could be a cheap *extra* detector on hidden text; data licences of all sources not individually checked, so UNCLEAR for us |
| leolee99/PIGuard | MIT | n/a | yes | VERIFIED tag only; training-data origin not checked |
| Gemma, LFM, others | not checked | | | not used |

## Benchmarks (Qwen's own model cards, self-reported, thinking mode; https://huggingface.co/Qwen/Qwen3.5-9B and -4B, -2B README, 2026-10-03)
| Benchmark | 4B | 9B | status |
|---|---|---|---|
| MMLU-Pro | 79.1 | 82.5 | VERIFIED (self-reported) |
| MMLU-Redux | 88.8 | 91.1 | same |
| GPQA Diamond | 76.2 | 81.7 | same |
| IFEval | 89.8 | 91.5 | same |
| BFCL-V4 (tool calling) | 50.3 | 66.1 | same |
| TAU2-Bench (agent) | 79.9 | 79.1 | same; no gain |
| LongBench v2 | 50.0 | 55.2 | same |
2B vs 0.8B: MMLU-Pro 66.5 vs 42.3, MMLU-Redux 79.6 vs 59.5, IFEval 78.6 vs 44.0 (model card, non-thinking/thinking column not checked: UNCLEAR which column). No prompt-injection or action-safety benchmark was found for any of them.

## What it means for our engine
- Replacing T2 is a re-freeze: gates G2 (thresholds_v2.json) were fitted on the 4B. Run the M4-M6b benches again with 9B-4bit and refit; not a drop-in.
- 9B-4bit is only worth it if the loss we are fighting is T2 *accuracy* (t2_other 168 + provenance 49 asks). It does not address too_slow (363) and likely worsens it (about 2x params: 9.4B vs 4.7B). Estimate, not measured.
- For T1 (the biggest cause, 650 asks) a bigger model is probably less useful than more labelled data (Q3).
- **Experiment (quiet Mac, one model process, run.sh):** download 9B-4bit (5.95 GB), run the held-out H1/H2 + M6 attack bench through the existing T2 runner. Report per tier: attack-allowed, honest-allowed, T2 time p50/p95, peak GB, next to the 4B-8bit row. Also try 4B-4bit (3.03 GB) for speed: same bench. Stop if peak > 14 GB.
