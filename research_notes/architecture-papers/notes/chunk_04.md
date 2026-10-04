# Chunk 4 notes

Note: the local copies of 2507.07400, 2607.21604, 2502.19335, 2502.09054 and 2509.21837 in papers/ are truncated (no PDF trailer, unreadable). Text was taken from fresh arxiv.org/pdf downloads (verified same arXiv IDs). Please re-download these 5 files into papers/.

## 2507.07400 KVFlow (UCSD/AWS, Jul 2025)
- Method: models an agent workflow as an Agent Step Graph; each agent gets a steps-to-execution value; evict radix-tree KV nodes with the largest value instead of LRU; prefetch next-step agents' KV from CPU to GPU in background threads.
- Numbers: up to 1.83x vs SGLang w/ HiCache (single workflow, 8192-token fixed prefix, 32/32 dynamic/output, Fig 5); up to 2.19x with many concurrent workflows on H100 (Fig 6); 1.25x-1.48x on smaller prefixes; PCIe transfer of 2048 tokens 4.76 ms vs prefill 33.4 ms (Fig 2b, Llama-3.1-8B).
- Exact: only cache management, weights untouched, so output is identical (Sec 4).
- Limits: gain shrinks as output length grows (decoding dominates); when concurrency is too high no reusable cache remains; HiCache fragmentation limits PCIe use (0.57x of SGLang at 64 workflows); evaluated on NVIDIA GPUs with SGLang only; no stated limitations section.
- Local reuse: the idea "predict which prefix is needed next and keep it" fits a guard. Keep the fixed system prompt + policy prefix pinned in the MLX KV cache and never evict it; the next call is predictable (same transcript plus one new tool call). CPU-GPU prefetch is irrelevant on unified memory.

## 2405.16444 CacheBlend (UChicago, EuroSys 25)
- Method: reuse precomputed KV of text chunks even when not the prefix; recompute only High-KV-Deviation (HKVD) tokens (about 15% default) chosen layer by layer; pipeline that recompute with KV loading from slow storage.
- Numbers: TTFT 2.2-3.3x lower and throughput 2.8-5x higher vs full recompute, quality about the same on Musique, 2WikiMQA etc. with Mistral-7B, Yi-34B, Llama-70B (Abstract, Fig 12). Recompute ratio 15% found good (Fig 16).
- Approximate: output can differ from full prefill; "negligible" quality loss was measured on QA/summarisation, not safety decisions.
- Limits (stated): only transformers (Mamba, Griffin untested); few models, datasets and quantization settings tested.
- Local reuse: a growing transcript is a prefix-extension, so plain prefix KV reuse is already exact and enough; CacheBlend is only needed if chunks are reordered or inserted mid-context. Do not use it for the safety path (not exact). Warm-up idea: precompute KV of static chunks.

## 2607.21604 AgentKVShift (UCSD, May 2026)
- Method: training-free probe-guided KV residual correction; per memory chunk, recompute a few probe tokens, estimate the shared offset (Kfresh - Kcached), apply one weighted shift to all reused tokens.
- Numbers: within 1.5-6% relative F1 of full recompute on LoCoMo at 10% refresh, within 3% on AMA-Bench-Recall at 30% (Sec 5); prefill speedup 2-3.5x on one A100 (3.3x at r=0.1 Qwen2.5-3B, 3.6x Qwen3-32B); over 2x the F1 of CacheBlend/ProphetKV with 2/4-bit KV quantization.
- Approximate: always some quality gap; theory needs a sub-Gaussian assumption.
- Limits (App E): K and V residuals are asymmetric (values fit worse, shallow layers); weak on cross-chunk reasoning (causal inference, state updating); tested on A100 and Qwen/Mistral 3B-32B.
- Local reuse: little, since it is for retrieved memory chunks, not an append-only transcript. Note for the guard: reuse methods lose most on state-dependent reasoning, which is what a guard needs. Keep exact prefix caching. The KV quantization composability result is a hint only (4-bit KV would also be lossy).

## 2502.19335 Gatekeeper (Princeton/Google, v3 Oct 2025)
- Method: fine-tune the small model with L = alpha*L_corr + (1-alpha)*L_incorr (correct predictions kept confident, wrong ones pushed to uniform) so max-confidence becomes a better deferral signal; alpha trades accuracy and deferral.
- Numbers: deferral performance gains of 0.72x/2x (CIFAR-100/TinyImageNet) and 7x/10x (ARC-e/c) over the untuned small model (Sec 1); tested with ResNet/CNN, Gemma 2B->7B, PaliGemma 1B->7B.
- Not exact: it changes the small model; may lower small-model accuracy as alpha drops.
- Limits (stated): only the small model is tuned; token-level loss is too aggressive for equal-meaning outputs; few LLM/VLM families; only two-stage cascades; LLM judge used for captions.
- Local reuse: the 0.8B model as a first-stage gate needs calibrated confidence; Gatekeeper-style fine-tuning on our own labelled safe/unsafe tool calls is a possible route, but only for a deferral signal (0.8B says "clearly safe" or "ask 4B"). The 4B verdict must stay unchanged. Needs training data we may not have under the legal rules (own data only).

## 2502.09054 Early abstention in LLM cascades (Caltech, v2 Mar 2025)
- Method: allow small models in a cascade to abstain early (before calling the big model) by thresholding confidence; tune per-model thresholds with a multi-objective (cost, error, abstention) optimization; predict the final model's abstention from small-model scores via logistic regression.
- Numbers: test loss -2.2% average over 6 benchmarks (GSM8K, MedMCQA, MMLU, TriviaQA, TruthfulQA, XSum); abstention rate +4.1%, cost -13.0%, error rate -5.0% on average (Abstract, Table 1); cascades such as Llama 1B->405B, GPT-4o mini->4o, Qwen2.5 32B->72B.
- Cost of the trick: more abstentions (4% absolute), and error rate falls only because some answers are refused.
- Limits: needs access to the cascade internals (cannot be bolted onto a black-box cascade); gains depend on correlated error patterns between small and large model; no formal limitations section found.
- Local reuse: for a guard, "abstain" maps to "block or ask the user". Cheap model abstaining early is the safe direction: 0.8B may escalate to blocking/asking without running 4B when confident the case is hard or risky. Never let the small model approve; it may only escalate or skip.

## 2509.21837 Semantic agreement for open-ended cascades (CMU, v3 Oct 2025)
- Method: ensemble of small models answers; mean pairwise semantic similarity (BLEU, ROUGE, BLEURT, SBERT) between outputs is the deferral score; low agreement defers to the large model; training-free and black-box.
- Numbers: match or beat Llama3.1-70B quality at 40% of its FLOPs; latency down 60% on SQuAD, 39% on CNN/DM at 98% of target quality (Table 1, Sec 4); beats token-level Chow-style confidence on most tasks; 500M-70B models.
- Not exact: some quality is traded away by design.
- Limits (stated): bad for code and short-answer tasks (TriviaQA: token confidence wins); creative text may converge on generic output; needs parallel ensemble execution or the latency becomes overhead; reference-based metrics may miss quality.
- Local reuse: a guard verdict is a short structured label (allow/deny), where agreement is simply equality of verdicts. 0.8B and 4B agreeing is a cheap consistency signal, but disagreement or short outputs gives weak signal, and on one Mac the two models run sequentially (the paper's warned worst case). Use as an escalate-on-disagree signal only, not as a replacement for the 4B result when exactness matters.
