# Model compression and memory budget for a logprob-based decision engine on MacBook M4 Pro 24 GB

Scope: which compression to use per model (Qwen3.5 0.8B–9B deciders, Qwen3-Reranker, gpt-oss-20b / Qwen3.6-35B-A3B teacher, encoders), the 24 GB memory budget, and how compression changes probabilities and calibration. Researched 2026-09-26. The search budget was about 15 tool calls, so several items are marked as gaps or estimates.

## 1. Quantization formats on Apple Silicon: size, speed, quality

### Takeaway
For our models, the practical formats are llama.cpp GGUF K-quants with imatrix (Q8_0 / Q6_K / Q5_K_M / Q4_K_M), the "dynamic" variants from Unsloth and others, and MLX 4/6/8-bit with DWQ. At the same size, a good imatrix or dynamic 4-bit quant roughly halves KLD compared with plain RTN 4-bit. MXFP4 is worse than Q4_K except for gpt-oss, which was post-trained in MXFP4. Google ships QAT Q4_0 checkpoints for Gemma 4. I found no official QAT release for Qwen3.5.

### Cited Findings
- llama.cpp reference table (Llama-3.1-8B): Q4_K_M = 4.89 bits/weight, 4.58 GiB, 822 t/s prompt processing and 72 t/s generation on the maintainer's hardware. F16 = 14.96 GiB. IQ1_S = 2.0 bpw, 1.87 GiB. The README gives no KLD/PPL in that table. — [llama.cpp quantize README](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md)
- imatrix computes per-tensor importance from a calibration dataset. It is passed to `llama-quantize --imatrix` and is used to minimize KLD. — [llama.cpp quantize README](https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md); [Qwen docs, llama.cpp](https://qwen.readthedocs.io/en/latest/quantization/llama.cpp.html)
- Qwen3.5-35B-A3B GGUF, mean KLD / 99.9th-percentile KLD / size. Q8_K_XL 0.0026 / 0.10 / 36.0 GB. Q6_K_XL 0.0041 / 0.14 / 28.2 GB. Q5_K_M (AesSedai) 0.0058 / 0.21 / 24.5 GB. Q4_K_M (AesSedai) 0.0096 / 0.32 / 20.6 GB. UD-Q4_K_XL 0.0137 / 0.41 / 19.2 GB. Q4_K_M (Unsloth) 0.0192 / 0.55 / 18.5 GB. MXFP4_MOE 0.0272 / 0.78 / 18.2 GB. IQ4_XS 0.0235 / 0.81 / 16.4 GB. Q3_K_M 0.0324 / 0.97 / 15.5 GB. IQ3_XXS 0.0501 / 1.53 / 13.1 GB. Q2_K_XL 0.097 / 2.91 / 12.0 GB. IQ2_XXS 0.185 / 4.22 / 9.1 GB. — [Unsloth Qwen3.5 GGUF benchmarks](https://unsloth.ai/docs/models/qwen3.5/gguf-benchmarks)
- Unsloth: "it is better to use Q4_K than MXFP4". MXFP4 is 4.25 bpw and "much worse on many tensors". — [Unsloth Qwen3.5 GGUF benchmarks](https://unsloth.ai/docs/models/qwen3.5/gguf-benchmarks)
- Unsloth Dynamic 2.0 GGUFs use new imatrix data aimed at chat, coding, long-context and tool-calling. There is also a "Dynamic 3.0" page. — [Unsloth Dynamic 2.0](https://unsloth.ai/docs/basics/unsloth-dynamic-2.0-ggufs); [Unsloth Dynamic 3.0](https://unsloth.ai/docs/basics/dynamic-3.0-ggufs)
- MLX DWQ starts from an already-quantized model and runs gradient descent on the scales and biases. The loss is KL divergence to a full-precision teacher plus MAE on hidden states. DWQ with imatrix mixed precision is called "the strongest 4-bit path". A typical DWQ config is an 8-bit base with 4-bit downcasts, about 4.84 effective bpw. — [smcleod.net, KLD measurement (Apr 2026)](https://smcleod.net/2026/04/measuring-model-quantisation-quality-with-kl-divergence/); [Medium: MLX dynamic_quant vs AWQ vs GPTQ vs DWQ](https://medium.com/@michael.hannecke/mlx-quantization-on-apple-silicon-dynamic-quant-vs-awq-vs-gptq-vs-dwq-8b2a5af2b53f)
- MLX KLD on Qwen3.6-35B-A3B (mean / p99 / bpw): 6-bit RTN 0.0119 / 0.114 / 6.81. oQ6 0.0104 / 0.110. 4-bit DWQ 0.0266 / 0.283 / 4.84. oQ4 0.0402 / 0.422. 4-bit RTN 0.0742 / 0.627 / 4.78. So plain MLX 4-bit is about 3x worse than DWQ. — [smcleod.net](https://smcleod.net/2026/04/measuring-model-quantisation-quality-with-kl-divergence/)
- MLX KLD on Qwen3.6-27B dense (mean / p99): 8-bit 0.0139 / 0.030. 6-bit RTN 0.0287 / 0.108. Unsloth UD 4-bit 0.059 / 0.53. 4-bit RTN 0.113 / 1.13. — [smcleod.net](https://smcleod.net/2026/04/measuring-model-quantisation-quality-with-kl-divergence/)
- AWQ and GPTQ are available as MLX quantization paths, compared against dynamic_quant and DWQ. — [Medium: MLX quantization comparison](https://medium.com/@michael.hannecke/mlx-quantization-on-apple-silicon-dynamic-quant-vs-awq-vs-gptq-vs-dwq-8b2a5af2b53f)
- Gemma 4 QAT (July 2026) has Q4_0 QAT checkpoints for E2B, E4B, 12B, 26B-A4B and 31B, shipped as GGUF plus "unquantized QAT" weights. It claims near-bf16 quality at about 72% less memory. RAM needed: E4B 5 GB, 12B 7 GB, 26B-A4B 15 GB, 31B 18 GB. — [Unsloth Gemma 4 QAT](https://unsloth.ai/docs/models/gemma-4/qat); [google/gemma-4-12B-it-qat-q4_0-gguf](https://huggingface.co/google/gemma-4-12B-it-qat-q4_0-gguf)
- gpt-oss-20b: 21B total / 3.6B active MoE, post-trained with MXFP4 on the MoE weights (4.25 bpw). It runs in about 16 GB. The GGUF is about 12.9 GB. — [openai/gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b); [HF blog: gpt-oss tricks](https://huggingface.co/blog/faster-transformers); [llama.cpp gpt-oss guide](https://github.com/ggml-org/llama.cpp/discussions/15396)
- gpt-oss-20b speed on M4 Pro (273 GB/s) is estimated at 38–48 tok/s. The same search result also quotes "150–170 tok/s" for an M4 Pro Mac mini 24 GB. These numbers conflict and neither is a primary benchmark. — [modelfit.io](https://modelfit.io/blog/best-llm-macbook-pro-m4-pro-24gb/); [runaihome.com](https://runaihome.com/blog/gpt-oss-20b-local-ai-hardware-guide-2026/)
- There is an open mlx-lm issue about poor gpt-oss-20b performance in MLX. — [mlx-lm #858](https://github.com/ml-explore/mlx-lm/issues/858)
- Generation speed on 24 GB M4-class machines at 4-bit: 8B 24–28 tok/s, 14B 12–14 tok/s, 32B 4–6 tok/s. The source's machine configuration is unclear and the numbers are indicative only. — [Pickuma](https://pickuma.com/for-dev/running-local-llms-m4-mac-24gb/)

### Inferences
- Our decision reads only a handful of option-letter logprobs per call (prefill-dominated, about 1 output token), so prompt-processing speed matters far more than generation tok/s. Quantization cost is almost entirely about fidelity, not speed. The gap between Q8 and Q4 in prefill throughput is small on Metal.
- For the 0.8B–4B deciders, Q8_0 costs little in absolute terms (4B ≈ 4.3 GB at Q8 vs ≈ 2.5 GB at Q4_K_M). Estimate: file size ≈ params × bpw / 8.
- gpt-oss-20b is the one teacher where 4-bit is "native", because it was trained with MXFP4. Qwen3.6-35B-A3B has to be post-hoc quantized to 3-bit to fit comfortably (see section 4).

### Gaps
- I did not find a primary M4 Pro 24 GB benchmark for gpt-oss-20b or Qwen3.6-35B-A3B. Speed figures conflict.
- I did not find an official Qwen QAT or official Qwen GGUF for Qwen3.5 small models. The model card only links to community quantizations.
- I did not research HQQ availability on Mac or BitNet/ternary releases. I also found no evidence of ternary Qwen3.5-class models suitable for us.
- Gemma 4 license terms were not verified. Check them before use, given the Apache/MIT constraint in GOAL.md.

## 2. How quantization changes token probabilities, calibration and classification

### Takeaway
Quantization shifts per-token probabilities measurably even when top-1 accuracy barely moves, and small models suffer much more. The papers mostly find small or mixed calibration effects at 8-bit and 4-bit, but that literature uses bitsandbytes NF4/INT8 on 7B-class models, not GGUF on 0.8B–4B models. For a decision engine that consumes probabilities, 8-bit (or Q6_K) is the safe default for sub-4B deciders. 4-bit is acceptable only for 9B+ or teachers, and only after re-calibrating on the quantized model itself.

### Cited Findings
- On Qwen3-0.6B (MLX), mean KLD / top-token flip rate: 8-bit 0.004 / 3.3% ("good"). 6-bit 0.021 / 7.8% ("marginal"). 4-bit AWQ 0.161 / 21%. 4-bit standard 0.254 / 26%. 4-bit DWQ 0.354 / 23% ("bad"). — [mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity)
- Llama-3.2-1B: 4-bit KLD 0.158, 21% flips, PPL +3.5. 8-bit KLD 0.001, 2.3% flips. Llama-3.2-3B: 4-bit 0.085 / 15%, 8-bit 0.0009 / 2.1%. Qwen2.5-7B, 4-bit vs 8-bit: 0.109 / 16%. — [mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity)
- mlx-quant-fidelity verdict thresholds: "good" is mean KLD ≤ 0.01 and flip ≤ 1%. "Marginal" is KLD ≤ 0.20 and flip ≤ 5%. — [mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity)
- smcleod's KLD scale: < 1e-4 is essentially identical. 1e-3 to 5e-3 is "very close", typical of a well-made 6-bit. 1e-2 to 5e-2 is "measurably larger drift", which is 4-bit territory. > 0.1 is substantial divergence. — [smcleod.net](https://smcleod.net/2026/04/measuring-model-quantisation-quality-with-kl-divergence/)
- Even on a 35B MoE, the 99.9th-percentile KLD at Q4 is 0.3–0.55, against 0.10 at Q8. So a small fraction of tokens see large probability shifts even when the mean looks fine. — [Unsloth Qwen3.5 GGUF benchmarks](https://unsloth.ai/docs/models/qwen3.5/gguf-benchmarks)
- Proskurina et al., "When Quantization Affects Confidence of LLMs?": quantization increases calibration error and gives statistically significant changes in confidence for correct predictions. Effects vary by family (LLaMA, Mistral, BLOOM, OPT). — [arXiv 2405.00632](https://arxiv.org/pdf/2405.00632)
- "Interpreting the Effects of Quantization on LLMs" (Phi-2, Llama-2-7B, Qwen2.5-3B/7B, Mistral-7B; bitsandbytes 8/4-bit): 4-bit models "tend to exhibit slightly reduced confidence". Llama-2-7B confidence dropped 13% on Toxicity and 11% on PIQA. Calibration error is mixed by task. Overall "no substantial change". — [arXiv 2508.16785](https://arxiv.org/html/2508.16785v2)
- Biomedical study (Mistral-7B variants; FP16 / INT8 / NF4 via bitsandbytes): INT8 accuracy deltas ≤ 1 pp and F1 deltas ≤ 2.1 pp. INT4 effects are heterogeneous: e.g. BioMistral INT4 at 70.0% accuracy with ECE 0.063 vs INT8 0.098. Key finding: "scoring protocol dominates apparent calibration". Summed vs mean-token scoring reverses calibration rankings. — [arXiv 2608.03854](https://arxiv.org/html/2608.03854v1)
- A W8A8 sweep of 20,160 runs found about 40% of runs had lower ECE after quantization, and 8.5% improved both accuracy and ECE. Calibration-data choice changes ECE retention significantly. — [arXiv 2509.21173](https://arxiv.org/html/2509.21173)

### Inferences
- The 4-bit flip rates of 15–26% on 0.6B–3B models are measured on generic next-token text, not on constrained option letters. On a 2–5-way option-letter decision the flip rate is likely lower, but the probability mass assigned to each letter will still move. Any temperature or Platt calibration fitted on BF16 logits must be refit on the exact quantized file you ship. This is an estimate: no source measured option-letter logprobs specifically.
- The direction of the calibration shift is not predictable (papers disagree: more error vs "40% improve"). So the only safe policy is empirical: measure ECE, Brier and KLD over the answer letters on our own gating eval set for each (model, quant) pair, and gate the release on it.
- Suggested thresholds for our decision tokens (these are my proposal, not from a source): mean KLD over the option-letter distribution ≤ 0.01, decision flip rate ≤ 1% vs BF16, |ΔECE| ≤ 0.01. In practice this points to Q8_0 or Q6_K for 0.8B–4B, and Q6_K / Q5_K_M (Q4_K_M only if it passes) for 9B.
- The 99.9th-percentile tail matters for "hard to fool". Adversarial inputs may land exactly on the tokens where quantization error is largest. Keep the tail small and prefer ≥ 6-bit for the final gate.
- For MLX 4-bit, DWQ helps big models a lot (35B MoE: 0.027 vs 0.074). On Qwen3-0.6B it was worse than AWQ in one measurement, so don't assume DWQ fixes tiny models.
- Custom imatrix / DWQ calibration data should include our own gating prompts, since calibration-data choice measurably changes ECE retention.

### Gaps
- I found no study measuring GGUF K-quant effects on ECE or Brier, or on constrained-choice logprobs specifically.
- I found no Qwen3.5-0.8B/4B/9B-specific KLD tables. The numbers above are Qwen3-0.6B, Llama 1B/3B and Qwen3.5/3.6 35B. The small-model figures should be reproduced with `llama-perplexity --kl-divergence` on our own data.
- I did not look into rerankers (Qwen3-Reranker yes/no logit) under quantization. Assume the same small-model sensitivity: 0.6B → Q8_0.

## 3. KV-cache quantization

### Takeaway
q8_0 K/V is near-lossless and roughly halves KV memory. q4_0 is measurably lossy and can be catastrophic on some models. For Qwen3.5 small models, the KV cache is already tiny because only 1 in 4 layers is full attention, so KV quantization isn't worth the risk for the decision model. Keep F16 (or at most q8_0).

### Cited Findings
- llama.cpp KV cache quantization only takes effect with flash attention enabled. — [ModelPiper: KV cache quantization](https://modelpiper.com/blog/ollama-kv-cache-quantization)
- Early measurements: q8_0 KV added about 0.002–0.05 PPL and q4_0 about 0.206–0.25 PPL. — [smcleod.net: K/V quantisation in Ollama](https://smcleod.net/2024/12/bringing-k/v-context-quantisation-to-ollama/)
- q8_0 K+V: at most 4/500 token changes on any tested model, and 0 flips across 1,600 deep-context comparisons up to 41K tokens. — [ModelPiper](https://modelpiper.com/blog/ollama-kv-cache-quantization)
- Throughput cost of q8_0 KV on a 32K prompt: −9% server throughput at 128 generated tokens, −22% at 1,024. — [SOTAAZ blog](https://sotaaz.com/post/llamacpp-server-kv-cache-quantization-en)
- MLX, KV mean KLD / flip rate (stress mode). 8-bit: Llama-3.2-1B 0.0004 / 1.3%, Llama-3.2-3B 0.0002 / 0.7%, Qwen2.5-7B 0.009 / 3.2%. 4-bit: Llama-1B 0.148 / 20%, Llama-3B 0.051 / 11%, Qwen2.5-7B 9.36 KLD / 99% flips (catastrophic). — [mlx-quant-fidelity](https://github.com/IonDen/mlx-quant-fidelity)
- Asymmetric K=q8 / V=q4 is being discussed in llama.cpp. K is more precision-sensitive than V. — [llama.cpp Discussion #23470](https://github.com/ggml-org/llama.cpp/discussions/23470); [4-bit KV cache Discussion #5932](https://github.com/ggml-org/llama.cpp/discussions/5932)
- Qwen3.5-4B architecture: 32 layers laid out as 8 × (3 × Gated DeltaNet + 1 × Gated Attention). The attention layers have 16 Q heads, 4 KV heads and head dim 256. 262,144-token native context. Apache 2.0. — [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B)
- The 3:1 DeltaNet:attention hybrid means a KV cache is needed only for the full-attention layers. — [Spheron](https://www.spheron.network/blog/deploy-qwen-3-5-gpu-cloud/); [Kaitchup](https://kaitchup.substack.com/p/qwen35-9b-4b-2b-and-08b-gpu-requirements)

### Inferences
- Qwen3.5-4B KV per token, my calculation from the card: 8 attention layers × 4 KV heads × 256 × 2 (K and V) × 2 bytes = 32 KiB/token in F16. At 32k tokens that is about 1.0 GiB F16, or about 0.53 GiB q8_0. The DeltaNet recurrent state is a fixed size and doesn't grow with context. Qwen3.5-9B will be similar in order of magnitude; I did not verify its config.
- Given about 1 GiB at 32k, KV quantization saves under 0.5 GiB for the decider. That isn't worth a 1–3% flip risk on a probability-reading gate. Use F16 KV for the decider and reranker. q8_0 is acceptable for the teacher at long context. Never use q4 KV for decisions.
- Long "states" (agent traces) are where KV quantization errors accumulate. The 0-flips-to-41K result is for q8_0 only.

### Gaps
- I did not find KV-quant KLD for hybrid DeltaNet models (Qwen3.5), or whether llama.cpp quantizes the DeltaNet state.
- I did not find the gpt-oss-20b KV-per-token figure (it uses sliding-window alternating attention). Not researched.

## 4. Memory budget on 24 GB and what fits at the same time

### Takeaway
By default the GPU can wire about 16–18 GB of a 24 GB Mac. `sudo sysctl iogpu.wired_limit_mb=20480` raises it to about 20 GB, but the setting resets on reboot. A decider + reranker + encoder stack at 8-bit fits easily (≈ 7–8 GB). gpt-oss-20b (≈ 13 GB) fits alongside it only barely. Qwen3.6-35B-A3B needs ≤ 3-bit (IQ3_XXS 13 GB, Q3_K_M 15.5 GB), and even then it can't run next to the full stack. Load the teacher offline, alone.

### Cited Findings
- The default `iogpu.wired_limit_mb` on a 24 GB machine is about 18,000 MB. It can be raised with `sudo sysctl iogpu.wired_limit_mb=20480`. It is not persistent across reboots. Push it too far and the machine swaps, or the kernel refuses. — [ModelPiper: iogpu.wired_limit_mb](https://modelpiper.com/blog/iogpu-wired-limit-mb-mac); [Tune llama.cpp on Apple Silicon](https://medium.com/@michael.hannecke/tuning-llama-cpp-on-apple-silicon-843f37a6c3dc); [ivanopcode devnote](https://github.com/ivanopcode/devnote-override-macos-metal-vram-cap)
- Plan for about 18 GB for weights + KV on a 24 GB M4. M4 Pro bandwidth is 273 GB/s (base M4: 120 GB/s). Add 1–3 GB of KV depending on context. — [Pickuma](https://pickuma.com/for-dev/running-local-llms-m4-mac-24gb/)
- Qwen3.5-35B-A3B GGUF sizes: Q4_K_M 18.5–20.6 GB, UD-Q4_K_XL 19.2 GB, IQ4_XS 16.4 GB, Q3_K_M 15.5 GB, IQ3_XXS 13.1 GB. Qwen3.6-35B-A3B is the same architecture class. — [Unsloth Qwen3.5 GGUF benchmarks](https://unsloth.ai/docs/models/qwen3.5/gguf-benchmarks); [unsloth/Qwen3.6-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/discussions/10)
- gpt-oss-20b MXFP4 GGUF is about 12.9 GB and runs in ≤ 16 GB. — [llama.cpp gpt-oss guide](https://github.com/ggml-org/llama.cpp/discussions/15396); [openai/gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b)

### Inferences (estimates, sizes ≈ params × bpw / 8, not measured)
Serving stack with an 18 GB wired default:

| Component | Quant | Weights | Runtime extra |
|---|---|---|---|
| Qwen3.5-4B decider | Q8_0 | ~4.3 GB | KV 32k F16 ~1.0 GiB + compute buffers ~0.5 GB |
| (or Qwen3.5-9B decider) | Q6_K / Q5_K_M | ~7.4 / ~6.5 GB | similar KV, unverified |
| Qwen3-Reranker-0.6B | Q8_0 | ~0.65 GB | small (short pairs) |
| Qwen3-Reranker-4B (optional) | Q8_0 | ~4.3 GB | small |
| ModernBERT-base / large encoder | FP16 | ~0.3 / ~0.8 GB | negligible |
| Model2Vec static embedder | — | 8–30 MB | none |

- Total for 4B Q8 + 0.6B reranker + encoder + 32k KV is about 7–8 GB. For 9B Q6_K + 4B reranker + encoder it is about 14–15 GB, which still fits under 18 GB.
- Teacher (offline labeling or distillation only): gpt-oss-20b MXFP4 (~13 GB) fits next to a 4B stack only if the wired limit is raised to about 20 GB. It is simplest to run it alone. Qwen3.6-35B-A3B: Q4_K_M (18.5–20.6 GB) does not fit with macOS headroom. Use IQ3_XXS (13.1 GB, mean KLD 0.05) or Q3_K_M (15.5 GB, KLD 0.032), and run it alone.
- Teacher labels from a 3-bit teacher carry about 3–5x the KLD of Q4 and 10x+ that of Q8. If the teacher's probabilities are used as soft targets for distillation, prefer gpt-oss-20b (native MXFP4, no post-hoc loss) or accept hard labels only from Qwen3.6 at 3-bit.
- MoE expert offload tricks (`--n-cpu-moe`, `-ot exps=CPU`) exist to save discrete VRAM on PCs. On unified memory they don't reduce total RAM use. Running a model larger than RAM through mmap would page experts from SSD, which is very slow. This is an inference; I found no M4 Pro measurement.

### Gaps
- I found no M4 Pro 24 GB measurement of multiple llama-server instances running at once (Metal buffer contention, prefill throughput).
- I did not find the Qwen3.5-9B config (full-attention layer count). Its KV figure above is an estimate.
- I found no measured M4 Pro numbers for the SSD-streaming/mmap approach with 35B MoE.

## 5. Pruning/distillation (Minitron-style) and static-embedding distillation (Model2Vec)

### Takeaway
Structured pruning plus distillation isn't practical for us: it needs a large distillation-token budget, and the Qwen3.5 family already offers 0.8B/2B/4B/9B points. Model2Vec is practical and cheap, MIT-licensed, 8–30 MB, and up to 500x faster on CPU. It is useful as a pre-filter or router feature, but not as the calibrated decider.

### Cited Findings
- Model2Vec distils a sentence transformer into static token embeddings. It reduces size by up to 50x, runs up to 500x faster on CPU, gives 8–30 MB models, and is MIT-licensed. It supports classifier fine-tuning (`StaticModelForClassification`, single and multi-label). The README gives no direct MTEB comparison with source models. — [MinishLab/model2vec](https://github.com/MinishLab/model2vec)
- BitDistiller combines QAT with self-distillation for sub-4-bit models. — [arXiv 2402.10631](https://arxiv.org/pdf/2402.10631)

### Inferences
- A static-embedding model can't see word order or planted-evidence structure, so it is weak against "hard to fool" attacks. Use it only as a cheap first-stage router or anomaly signal, never as the final gate.
- Minitron-style pruning (width/depth pruning + KD) would need training beyond the ~4B training limit in GOAL.md in terms of practical data and compute. The existing Qwen3.5 size ladder makes it unnecessary. (I did not search for Minitron-specific sources, so this is an inference.)
- A better use of distillation for us is training a small decider (0.8B–4B) on teacher soft labels, then quantizing at Q8. That keeps both the compression loss and the calibration drift small.

### Gaps
- I did not retrieve Minitron papers or costs, or Model2Vec MTEB numbers vs source models, within the search budget.
