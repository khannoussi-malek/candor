# Alternative model architectures for a Jev-like typed decision engine

Scope: architectures not covered in `reports/Open source Jev alternatives.md` (that report covered option-letter logprobs on Qwen3.5, NLI/GLiClass encoders, rubric judges, guard models). Laya and similar trained clones were covered briefly in `reports/Jev clone solution options.md`. Laya appears here only as an example of the multi-head encoder architecture.

## Rerankers / cross-encoders as Noul and Choice scorers

### Takeaway
LLM-based rerankers are the strongest zero-shot family found. In a 2026 benchmark (BTZSC), Qwen3-Reranker-8B beats NLI cross-encoders, embedding models and 12B instruction LLMs on zero-shot classification, and even the 0.6B reranker beats every NLI cross-encoder tested. They output P("yes") from a single forward pass, so each one is a ready-made Noul head, and Choice becomes one (state, option) pair per option. Pick on license: Qwen3-Reranker and mxbai-rerank-v2 are Apache-2.0; jina-reranker-v3 is CC BY-NC.

### Cited Findings
- Qwen3-Reranker frames relevance as a yes/no question. It formats instruction + query + document and takes the softmax of the "yes" and "no" token logits as the score. It comes in 0.6B, 4B and 8B sizes, has 32K context, is Apache-2.0 and is "instruction aware", which allows a custom task prompt. — [HF Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)
- Qwen3-Reranker MTEB-R scores: 0.6B 65.80, 4B 69.76, 8B 69.02. MMTEB-R: 66.36 / 72.74 / 72.94. The card claims it significantly outperforms bge-reranker-v2-m3. — [HF Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)
- BTZSC (2026) is a zero-shot text classification benchmark covering 38 models in four families (rerankers, NLI cross-encoders, embedding models, LLMs). Best macro-F1 per family:
  - Rerankers: Qwen3-Reranker-8B, F1 0.72, accuracy 0.76
  - LLMs: Mistral-Nemo-12B, F1 0.67, accuracy 0.71
  - Embedding models: GTE-large-en-v1.5, F1 0.62, accuracy 0.64
  - NLI cross-encoders: DeBERTa-v3-large-nli, F1 0.60, accuracy 0.62

  Qwen3-Reranker-0.6B "surpasses all NLI cross-encoders". Rerankers gain monotonically with scale, while NLI cross-encoders plateau. — [arXiv 2603.11991](https://arxiv.org/html/2603.11991)
- BTZSC also finds that embedding models, and gte-reranker-modernbert-base, give the best accuracy-latency balance. Large LLMs are accurate but too slow for real time. Task difficulty varies widely: sentiment F1 is about 0.88-0.90, topic/intent about 0.40-0.55, emotion about 0.25-0.35. — [arXiv 2603.11991](https://arxiv.org/html/2603.11991)
- gte-reranker-modernbert-base (Alibaba): 149M parameters, 8192-token context, BEIR 56.19, LoCo 90.68. — [HF](https://huggingface.co/Alibaba-NLP/gte-reranker-modernbert-base); [PromptLayer](https://www.promptlayer.com/models/gte-reranker-modernbert-base/). The license was not confirmed from the sources fetched.
- Newer small ModernBERT-style cross-encoders exist: cross-encoder/ettin-reranker-150m-v1 and 400m-v1. — [HF ettin-reranker-150m](https://huggingface.co/cross-encoder/ettin-reranker-150m-v1). No benchmark numbers were collected for them.
- mxbai-rerank-v2 (Mixedbread) is built on Qwen2.5, with a 0.5B base and a 1.5B large model, Apache-2.0, 100+ languages and 8K context. It is trained with GRPO, then contrastive learning, then preference learning. BEIR NDCG@10: large 57.49, base 55.57. The 1.5B model takes 0.89 s/query on NFCorpus, which Mixedbread calls "8x faster than bge-reranker-v2-gemma". — [Mixedbread blog](https://www.mixedbread.com/blog/mxbai-rerank-v2)
- jina-reranker-v3 is a 0.6B listwise reranker on Qwen3-0.6B using "last but not late" interaction: many documents go into one context and are scored together. It has an official native MLX port (about 1.2 GB) whose scores match the original. License is CC BY-NC 4.0 (non-commercial). — [HF jina-reranker-v3-mlx](https://huggingface.co/jinaai/jina-reranker-v3-mlx). The same model is reported at 61.94 nDCG@10 on BEIR, ahead of mxbai-rerank-large at 2.5x fewer parameters — [Jina](https://jina.ai/models/jina-reranker-v3/). One practitioner benchmark reports 81.33% Hit@1 at 188 ms — [AIMultiple](https://aimultiple.com/rerankers).
- Jina's mlx-retrieval repo trains embedding and reranker models on Apple Silicon with MLX. — [GitHub jina-ai/mlx-retrieval](https://github.com/jina-ai/mlx-retrieval)
- Mac and llama.cpp support for Qwen3-Reranker:
  - GGUF conversions exist for 0.6B, 4B and 8B.
  - Q4_K_M sizes: 0.37 GB for 0.6B (about 0.3% quality loss) and 2.33 GB for 4B (within ±1% of F16).
  - Those quality numbers were measured through llama-server `/v1/rerank` on an RTX 3090. — [HF Voodisss GGUF](https://huggingface.co/Voodisss/Qwen3-Reranker-0.6B-GGUF-llama_cpp)
- Known pitfall: llama.cpp rerank output was wrong for most models, including Qwen3-Reranker. Badly converted GGUFs give near-zero scores (4.5e-23) and need `pooling=rank` and `cls.output.weight` handled correctly. — [llama.cpp #16407](https://github.com/ggml-org/llama.cpp/issues/16407); [VooDisss gist](https://gist.github.com/VooDisss/42bce4eb5c76d3c325633886c5e348ee)
- In CheckThat! 2026, verification-based re-ranking (choosing the candidates that best support a claim) improved claim-source retrieval. This shows rerankers being pushed toward "supports / does not support" judgments. — [arXiv 2607.04043](https://arxiv.org/pdf/2607.04043)

### Inferences
- A Qwen3-Reranker used as a Noul head is architecturally identical to the Qwen3.5 option-letter readout the earlier report covered: a decoder, a yes/no logit, one prefill. The difference is that its weights were trained specifically on pointwise yes/no relevance, which likely explains why it beats general LLMs on zero-shot classification in BTZSC.
- "Relevant" is not the same as "true of this state". Prompt the reranker with an instruction such as "Judge whether the statement is true given the state" and treat the raw score as uncalibrated. Temperature or isotonic calibration is still required.
- For Choice, the pointwise approach scores N (state, option) pairs independently and renormalizes. The state prefix can be KV-cached in-process (mlx-lm), which is not possible through `/v1/rerank`. A listwise model such as jina-v3 scores all options in one pass but is non-commercial.
- Score questions (ordinal) fit rerankers poorly. They would have to be treated as Choice over level descriptions.

### Gaps
- No measured Apple Silicon latency for Qwen3-Reranker, mxbai-rerank-v2 or gte-reranker-modernbert was found. All published numbers are from RTX 3090, T4 or unspecified hardware. The report writer should flag this as "benchmark locally".
- No calibration (ECE or Brier) data for any reranker used as a classifier was found. BTZSC reports F1 and accuracy only.
- No benchmark was found that tests rerankers on long JSON or agent-trace "state" as the document.
- bge-reranker-v2-gemma and bge-reranker-v2-m3 details beyond "Qwen3-Reranker beats m3" and "mxbai is 8x faster than gemma" were not collected.

## Embedding + lightweight head, SetFit, and multi-head / multi-task encoders

### Takeaway
With a few hundred to a few thousand labels per question type, a frozen or LoRA'd backbone plus a small head is cheap, accurate and well calibrated. For "many questions in one forward pass", the working open designs are schema-conditioned encoders: GLiNER2 (205M) and Laya (ModernBERT + [MASK]-per-option decision head, 421M). These are the closest open architectures to Jev's "parallel sampler". Their zero-shot quality is weak unless fine-tuned.

### Cited Findings
- Qwen3-Embedding comes in 0.6B, 4B and 8B sizes, all Apache-2.0, with 32K context and MRL dimensions of 1024, 2560 and 4096. MTEB multilingual classification scores: 8B 80.08, 4B 77.89, 0.6B 68.74. — [BentoML guide](https://www.bentoml.com/blog/a-guide-to-open-source-embedding-models) (aggregator; figures consistent with the Qwen release)
- EmbeddingGemma has 300M parameters and 768-d output, with MRL down to 512, 256 or 128. It uses the Gemma license, not Apache. — [Google model card](https://ai.google.dev/gemma/docs/embeddinggemma/model_card); [HF blog](https://huggingface.co/blog/embeddinggemma)
- BTZSC finds that zero-shot embedding models improve quickly up to about 300M parameters and then plateau around F1 0.60-0.62. For embeddings, NLI AUROC does not predict classification quality. — [arXiv 2603.11991](https://arxiv.org/html/2603.11991)
- SetFit works in two steps: contrastive fine-tuning of a sentence transformer, then a logistic-regression head. With 8 labeled examples per class it is comparable to RoBERTa-Large fine-tuned on about 3,000 examples. — [arXiv 2209.11055](https://arxiv.org/pdf/2209.11055)
- FusionSent beats SetFit by 2.2 accuracy points on average at 8 shots, and by 0.6 points at 64 shots. — [arXiv 2410.05770](https://arxiv.org/html/2410.05770v1)
- A study of more than 20 decoder LLMs (1-8B, 4-bit + LoRA, on a single 24 GB GPU) compared two approaches:
  - **Embedding head** (classification head on the last-token hidden state). Llama-3.2-3B reached F1 0.860 with 12.2M trainable parameters, matching PatentBERT at 0.854.
  - **Instruction/generative fine-tuning.** This needed at least 100M trainable parameters to compete and was brittle to verbalizer and prompt format, with F1 swings above 0.5.

  The embedding head was reasonably calibrated: ECE 0.094 and Brier 0.232 single-label, ECE 0.017 multi-label. — [arXiv 2512.12677](https://arxiv.org/html/2512.12677)
- LLM2Vec converts a decoder into an encoder in three steps: bidirectional attention, masked next-token prediction, then unsupervised contrastive learning. — [arXiv 2404.05961](https://arxiv.org/html/2404.05961v2)
- LLM2Vec-Gen keeps the LLM frozen and trains about 13M parameters for Qwen3-4B (COLM 2026). — [arXiv 2603.10913](https://arxiv.org/html/2603.10913v3)
- Knowledgator ships LLM2Vec-style Qwen encoders (Qwen-encoder-0.5B and 1.5B), and community GGUFs exist. — [HF Qwen-encoder-1.5B](https://huggingface.co/knowledgator/Qwen-encoder-1.5B); [GGUF](https://huggingface.co/RichardErkhov/knowledgator_-_Qwen-encoder-1.5B-gguf)
- GLiNER2 (Fastino, EMNLP 2025 demo) is a 205M encoder that combines NER, text classification, structured extraction and relation extraction in one forward pass, driven by a schema. It scores all labels at once, so latency stays flat as the number of labels grows. The authors claim about 2.62x faster CPU inference than GPT-4o. — [arXiv 2507.18546](https://arxiv.org/pdf/2507.18546); [GitHub](https://github.com/fastino-ai/GLiNER2); [ACL Anthology](https://aclanthology.org/2025.emnlp-demos.10/). The license was not verified in this pass.
- Laya is an open-source Jev-compatible System One model, Apache-2.0. Architecture:
  - Backbone: ModernBERT-large (421M) or mmBERT-base (322M multilingual).
  - Decision head: 2 transformer layers, with one [MASK] token per option, softmaxed per question.
  - Every question in a call is answered in one forward pass, and new schemas need no retraining.
  - Training uses RLCD: Gaussian logit noise, strictly proper scoring-rule rewards, and REINFORCE.
  - Context is 512 tokens for English (about 320 for state).

  Reported numbers:

  | Metric | Laya | Jev 1.13.0 |
  |---|---|---|
  | typed-decisions accuracy (fine-tuned) | 0.766 | 0.727 |
  | Brier | 0.062 | 0.148 |
  | ECE after temperature scaling | 0.081 | 0.144 |
  | p50 latency | 32.8-39.5 ms (T4 GPU) | 236-276 ms |

  Batched, Laya reaches 7.2 ms per question at 10 questions. — [HF convaiinnovations/laya](https://huggingface.co/convaiinnovations/laya)
- Laya's own documented limits:
  - Base checkpoints score 0.342-0.362 zero-shot, below the 0.461 majority baseline.
  - Pre-temperature ECE is 0.466.
  - Score questions are weak (SST-5 accuracy 0.372).
  - Noul "can follow label text rather than state content".
  - 50+ options squeeze each label into 3-4 tokens.

  — [HF convaiinnovations/laya](https://huggingface.co/convaiinnovations/laya)
- An ONNX Runtime Node/TS wrapper exists for Laya (about 1.7 GB of fp32 ONNX weights). — [GitHub receptron/laya](https://github.com/receptron/laya)
- A 2026 "soft contextualized encoder" paper claims one-pass encoding of many user-defined labels, competitive with NLI, GLiClass and LLM baselines. — [arXiv 2601.03450](https://arxiv.org/pdf/2601.03450). **Low confidence:** the fetched summary was generic and no numbers were extracted.

### Inferences
- There is a practical middle ground between zero-shot and full training. Freeze Qwen3-Embedding-0.6B or EmbeddingGemma, cache the state embedding once, and put a logistic head per recurring question on top. That answers dozens of fixed questions for the cost of one embedding pass, and on MLX or ONNX it is likely in the tens of ms on Apple Silicon. It only works for recurring, pre-declared questions, not ad-hoc ones.
- For ad-hoc typed questions, the choice is between a schema-conditioned encoder (GLiNER2 or Laya style, fast but needing domain fine-tuning) and a reranker or LLM readout (zero-shot capable but one pass per option or question).
- The embedding-head result (arXiv 2512.12677) suggests that if you fine-tune a Qwen 1-4B for decisions, a classification head on the last token is more parameter-efficient and less prompt-brittle than training it to emit option letters.

### Gaps
- No Apple Silicon latency numbers for GLiNER2, Laya or Qwen3-Embedding heads were found (Laya's figures are T4 GPU).
- No head-to-head of "embedding + LR" against "reranker yes/no" on calibration was found.
- The GLiNER2 license and its classification accuracy against GLiClass were not collected.

## Generative vs discriminative, decoder-as-encoder, single-pass scoring

### Takeaway
2026 evidence points to a single-pass discriminative readout. That means either label logits from a fine-tuned small decoder or an encoder head, not generated JSON. It is 5-30x faster at similar or better quality. Encoders calibrate better; decoders rank better.

### Cited Findings
- "Open-Jev" / JevLite on CallScreenBench works as follows:
  - Qwen3-4B + LoRA (r16), trained with cross-entropy plus Brier loss on the label logits only.
  - 3,187 training decisions.
  - Single-pass readout, temperature-scaled, and a 3-model ensemble.

  Results: AUROC 0.974 vs 0.947 for an LLM judge (MiniMax-M3), ECE 0.052 vs 0.054. A ModernBERT encoder got AUROC 0.938 but a *better* ECE of 0.027. Latency is 64.5 ms median on an RTX 3090, 4.9x faster than the same backbone generating answers and 30x faster than the API judge.

  Limits: 5.2% of decisions flipped under question paraphrase, and recipe selection had test-set exposure. — [arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)
- The instruction/generative classification fine-tune was brittle to verbalizer design (F1 swings above 0.5). The embedding head was not. — [arXiv 2512.12677](https://arxiv.org/html/2512.12677)
- In zero-shot, LLM scaling is slow below 1B and gains sharply from 3B to 8B. Rerankers (discriminatively trained decoders) beat same-size instruction LLMs. — [arXiv 2603.11991](https://arxiv.org/html/2603.11991)

### Inferences
- The best-evidenced upgrade over the earlier report's recipe is to fine-tune the Qwen readout with a proper-scoring loss (Brier or log) on label logits and ensemble 2-3 LoRAs. That improves both AUROC and calibration.
- Paraphrase flip rate (5.2%) is a robustness metric worth adding to any local evaluation.

### Gaps
- No study was found that directly compares LLM2Vec-converted encoders with native encoders (ModernBERT) for calibrated decisions.

## Cascades, routers and System 1 / System 2 hybrids

### Takeaway
Confidence-gated cascades, with a cheap model first and escalation when unsure, reliably cut 50-98% of cost while losing little accuracy. The bottleneck is the quality of the cheap model's confidence signal, which is exactly what a calibrated Jev-like model provides. Learned routers (RouteLLM) work but are reported to be fragile.

### Cited Findings
- FrugalGPT matches GPT-4 performance "with up to 98% cost reduction", or improves accuracy over GPT-4 by 4% at the same cost. — [arXiv 2305.05176](https://arxiv.org/abs/2305.05176)
- RouteLLM trains routers on Chatbot Arena preference data. Needing only 26% of queries routed to GPT-4 (14% with augmented data) to reach 95% of GPT-4's MT-Bench score, it cuts costs up to 3.66x; the ~85% cost-reduction figure is the repo's headline claim. Apache-2.0 framework. — [arXiv 2406.18665](https://arxiv.org/html/2406.18665v4); [GitHub lm-sys/RouteLLM](https://github.com/lm-sys/routellm)
- A 2025 paper finds router-LLMs fragile. — [arXiv 2504.07113](https://arxiv.org/pdf/2504.07113) (title only; not read in detail)
- "Trust or Escalate" (ICLR 2025) introduces Cascaded Selective Evaluation. Cheap judges go first and the cascade escalates when confidence is low, with thresholds set by fixed-sequence testing on a small calibration set. This provably guarantees human agreement. Its "Simulated Annotators" confidence method improves judge calibration. With Mistral-7B as the first judge it achieves over 80% human agreement at almost 80% coverage, where GPT-4 alone "almost never" reaches 80% agreement. — [arXiv 2407.18370](https://arxiv.org/abs/2407.18370)
- The NeurIPS 2025 cascaded human-AI decision framework has three tiers: base model, large model, human. It uses a deferral policy on confidence and an abstention policy to route to the human. Code is public. — [arXiv 2506.11887](https://arxiv.org/html/2506.11887v2); [GitHub](https://github.com/fanconic/cascaded-llms)
- A 2026 cascade study on educational scoring used verbalized confidence. Discrimination varied widely: Haiku AUROC 0.857 / ECE 0.042, GPT-nano 0.757 / 0.073, Gemini-lite 0.678 / 0.097. Gemini-lite produced near-degenerate confidence with only 3 distinct values. The best cascade matched the large LM within 0.017 kappa with 76% lower cost and 61% lower latency. "Confidence signal quality [is] the bottleneck." — [arXiv 2604.19781](https://arxiv.org/html/2604.19781v1)
- In a pentest harness, System One models (Jev, open Laya) sit on top of deterministic validators and cannot override them. Ambiguous probabilities (0.5 < p < threshold) escalate to a human. Latency: LLM 1.5-3.0 s, Jev 236-276 ms, Laya 33-40 ms (T4). The case study was single-run (10/13 vulnerabilities without System One, 11/13 combined) and is explicitly not statistically powered. — [arXiv 2609.28940](https://arxiv.org/html/2609.28940v1)
- A 2026 survey of dynamic routing and cascading exists. — [arXiv 2603.04445](https://arxiv.org/html/2603.04445v2) (not read in detail)
- A 2026 small-large collaboration paper (Llama-3.1-8B / Qwen2.5-7B to larger models) reports about 30-50% cost savings. — [arXiv 2603.03752](https://arxiv.org/pdf/2603.03752). **Low confidence:** the fetched summary looked generic; verify before citing.

### Inferences
- A natural Mac design has three tiers:
  1. An encoder or reranker (about 30-100 ms).
  2. Escalation to a Qwen 4-9B logprob readout when the calibrated confidence is below a threshold.
  3. Escalation to a cloud LLM or a human.

  Set the thresholds with conformal or fixed-sequence testing (the Trust or Escalate approach) on a labeled calibration set. Every tier must output calibrated probabilities, or routing degenerates (see Gemini-lite's 3-value confidence).
- Logprob-based confidence from a local model is likely a better cascade signal than verbalized confidence, but no head-to-head evidence was found.

### Gaps
- No cascade study was found that uses encoders or rerankers as tier 1 for typed decisions with measured end-to-end Mac latency.
- The details of the RouteLLM fragility findings were not extracted.

## Ensembles / small MoE for calibration; 2025-2026 "decision model" papers

### Takeaway
Ensembles, including cheap LoRA ensembles, are the standard fix for calibration under distribution shift, where temperature scaling alone fails. The 2026 "decision model" literature is almost entirely Jev-derived (Open-Jev/JevLite, Laya, the pentest paper, an Arize evaluation). It consistently reports that open single-pass models match LLM judges on AUROC and that calibration needs per-domain temperature fitting.

### Cited Findings
- Ensembles give the best overall calibration and are more robust under shift. Post-hoc temperature scaling works in-distribution but falls short under shift. — [arXiv 2109.00186](https://arxiv.org/pdf/2109.00186) (dialogue; older, 2021)
- LoRA ensembles give consistent gains in accuracy and uncertainty quantification for fine-tuned LLMs, at a small fraction of the storage and compute of full ensembles. — [arXiv 2310.00035](https://arxiv.org/abs/2310.00035); see also [LoRA-Ensemble arXiv 2405.14438](https://arxiv.org/pdf/2405.14438)
- "Temperature Scaling Is Not Enough" (2026) reports calibration gaps under human label distributions. — [arXiv 2607.13423](https://arxiv.org/html/2607.13423) (title/snippet only)
- JevLite averaged 3 temperature-scaled models, reaching ECE 0.052 and AUROC 0.974. — [arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)
- Arize published an evaluation, "TypeSafe Jev: Can Decision Models Replace LLM Judges?". — [Arize](https://arize.com/blog/typesafe-jev-llm-judge/) (not read in detail)
- Open-source projects are adding "typed decision" primitives, for example Harper's `decide` primitive and an AutoBot "typed-decision seam, local-backend-first". — [Harper #2779](https://github.com/HarperFast/harper/issues/2779); [AutoBot #17308](https://github.com/mrveiss/AutoBot-AI/issues/17308)
- A 2026 paper evaluates LLMs as calibrated direct causal-edge classifiers. — [arXiv 2608.23660](https://arxiv.org/pdf/2608.23660) (title only)

### Inferences
- On a Mac, a heterogeneous ensemble is affordable and likely improves calibration under shift more than a single temperature does. An example is ModernBERT/Laya-style encoder + Qwen3-Reranker-0.6B + Qwen3.5-4B readout, averaging calibrated probabilities. The JevLite result that the encoder had better ECE while the decoder had better AUROC suggests the two are complementary.
- No evidence was found for small mixture-of-experts models built specifically for calibrated classification. General MoE LLMs are just another backbone option.

### Gaps
- No MoE-specific calibration study for typed decisions was found.
- No independent (non-author) replication of Laya's or JevLite's numbers was found.
- Arize's actual findings were not extracted.
