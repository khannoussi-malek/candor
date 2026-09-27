# Open-weight models that could replicate Jev's typed decision primitives (Choice / Score / Noul) on an Apple Silicon Mac

Research date: 2026-09-26. Budget-limited pass (~17 tool calls). Anything marked "[prior knowledge]" was not re-verified this session and should be checked before relying on it.

Context on the target: Jev is described as "transformer-based, but not a large language model"; TypeSafe has not disclosed architecture, parameter count or weights; it is a hosted, waitlisted API; latency 70-500 ms; calibration via "Reinforcement Learning for Calibrated Decisions (RLCD)"; vendor-run benchmarks only — [MarkTechPost, 2026-09-19](https://www.marktechpost.com/2026/09/19/typesafe-ai-releases-jev/). Choice returns per-option probabilities + confidence; Score rates against ordered levels returning a continuous score, the distribution and a confidence; Noul returns P(statement true); all questions answered in parallel in one call — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev), [Cloudflare AI docs](https://developers.cloudflare.com/ai/models/typesafe/jev/). Pricing $0.042 per M input tokens, output free; not trained to generate text — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev).

## Zero-shot / NLI classifiers (DeBERTa-v3 NLI, ModernBERT, GLiClass, tasksource, BART-MNLI) — how good for Choice/Noul, speed, context?

### Takeaway
Encoder classifiers are the closest architectural match to Jev ("transformer, not an LLM", sub-100 ms) and are trivially Mac-feasible (150-450M params, <2 GB RAM), all under permissive licenses. GLiClass v3 scores all labels in one pass (~5x faster than a DeBERTa cross-encoder) and ModernBERT-based NLI models give long context (8k) and a natural Noul head (P(entailment)), but raw zero-shot accuracy is modest (GLiClass-modern-base avg F1 0.56 across 14 datasets) and calibration must be added (temperature scaling).

### Cited Findings
- GLiClass is a zero-shot sequence classifier using a BERT-like bidirectional encoder that scores arbitrary label sets in a single forward pass (GLiNER-style), avoiding one pass per text-label pair; claimed ~10x faster than cross-encoders at competitive accuracy; supports single- and multi-label — [GLiClass GitHub](https://github.com/knowledgator/gliclass), [Knowledgator docs](https://docs.knowledgator.com/docs/frameworks/gliclass/intro/).
- gliclass-modern-base-v3.0: 151M params (~606 MB), Apache-2.0, zero-shot avg F1 0.5577 over 14 datasets (SST2 0.896, IMDB 0.916, SST5 0.276); 54.46 examples/s vs 10.63 for DeBERTa-v3-base cross-encoder (A6000, batch 1). v3 family: edge 32.7M, modern-base 151M, base 187M, modern-large 399M, large 439M — [HF model card](https://huggingface.co/knowledgator/gliclass-modern-base-v3.0).
- tasksource/ModernBERT-large-nli: ModernBERT multi-task fine-tuned on MNLI, ANLI, SICK, WANLI, doc-nli, LingNLI, FOLIO, FOL-NLI, LogicNLI, Label-NLI; card claims it beats Llama 3.1 8B Instruct on ANLI and FOLIO, good at long-context reasoning and zero-shot classification with new labels; base variant also exists — [HF card (via search)](https://huggingface.co/tasksource/ModernBERT-large-nli), [base](https://huggingface.co/tasksource/ModernBERT-base-nli). (Card fetch timed out; license/context not verified here.)
- ModernBERT-Large-Instruct (Answer.AI) used as a generative/masked classifier reaches 93% of Llama-3.2-1B's MMLU with 60% fewer params — [arXiv 2502.03793](https://arxiv.org/abs/2502.03793), [Answer.AI post](https://www.answer.ai/posts/2025-02-10-modernbert-instruct.html).
- Knowledgator's blog on re-doing zero-shot classification with ModernBERT — [HF blog](https://huggingface.co/blog/Ihor/refreshing-zero-shot-classification).
- poorjev (MIT) wraps a single ~400 MB local zero-shot NLI model, adds temperature scaling (5-fold CV) + conformal abstention; ECE 0.170 -> 0.071 on its own 55-item / 160-decision eval set, accuracy 0.781 unchanged; Banking77 accuracy 0.656 (vs 0.838 for "von"); runs on CPU offline — [poorjev GitHub](https://github.com/rupeshpoojary9/poorjev).
- Laya (Apache-2.0): ModernBERT-large (421M) and mmBERT-base (322M) based Jev-style model; tested on M3 Pro at ~66 ms; 0.583 on the pinggy comparison benchmark — [Pinggy](https://pinggy.io/blog/best_open_source_jev_alternatives_self_hosted_decision_models/); ~1 GB RAM, "86.5 decisions/sec, P50 ~9 ms" — [madewithjev](https://madewithjev.com/open-source-jev) (numbers differ between sources; both unaudited).
- OpenJev "Verdict 2.0": a 151M non-autoregressive model (size matches GLiClass-modern-base / ModernBERT-base), runs in WebGPU; self-reported 77.10% accuracy, Brier 0.0636, ECE 0.0144 — [madewithjev](https://madewithjev.com/open-source-jev).

### Inferences
- Mapping: Noul = P(entailment) from an NLI model with hypothesis = statement; Choice = GLiClass single-label softmax or NLI entailment over "This is about {option}" hypotheses renormalised; Score = Choice over ordered rubric levels with expected value as the continuous score. This is exactly what poorjev/Laya do.
- Mac: all these fit easily on any M-series Mac (8 GB+); ONNX/CoreML or PyTorch MPS. Latency should be tens of ms.
- Weakness: NLI models are trained on short premise/hypothesis pairs; complex "state" (agent traces, JSON) and multi-step reasoning degrade accuracy. Calibration out of the box is poor (poorjev's 0.170 raw ECE) and needs a held-out fit.
- [prior knowledge] MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli and the "deberta-v3-*-zeroshot-v2.0" family (MIT; some variants trained on non-commercial data), facebook/bart-large-mnli (MIT, 407M, 1024-token context), DeBERTa-v3 has 512-token practical context. Still competitive baselines but superseded by ModernBERT variants for context length (8,192 tokens).

### Gaps
- No independent head-to-head accuracy/ECE of GLiClass v3 vs tasksource ModernBERT-NLI vs DeBERTa-v3 on decision-style (agent state) tasks found.
- tasksource ModernBERT-large-nli license and exact benchmark numbers not verified (page timed out).
- No Apple Silicon latency measurements from primary sources except Laya's self-report.

## Small instruction LLMs via token logprobs (Qwen3/3.5, Gemma, Llama, Phi-4-mini, SmolLM3, Granite, 2026 releases) — Mac sizes, classification ability, calibration

### Takeaway
The strongest open replication so far is "LLM + restricted next-token logprobs over single-token option labels": ikermoel/open-alternative-jev with Qwen3.6-27B 8-bit matches Jev's accuracy on a typed-decisions benchmark (73.7% vs 72.7%) with much better calibration (KL 0.27 vs 1.44). On a Mac the practical sweet spot is Qwen3.5 4B/9B (Apache-2.0, 262K context) via MLX; 27B 8-bit needs ~32 GB+ unified memory. Calibration of raw logprobs is decent for base-ish multiple-choice but degraded by RLHF/DPO, so a temperature fit is still advisable.

### Cited Findings
- Qwen3.5 Small (0.8B, 2B, 4B, 9B) released 2026-03-02; dense, Apache-2.0, 262K context, native vision, hybrid thinking/non-thinking — [MarkTechPost](https://www.marktechpost.com/2026/03/02/alibaba-just-released-qwen-3-5-small-models-a-family-of-0-8b-to-9b-parameters-built-for-on-device-applications/), [Artificial Analysis](https://artificialanalysis.ai/articles/qwen3-5-small-models), [HF Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B).
- Newer Qwen generations exist (a QwenLM/Qwen3.8 repo; Qwen3.6-27B used below) — [QwenLM/Qwen3.8 GitHub](https://github.com/QwenLM/Qwen3.8); a Granite 4.2 vs Gemma 4 vs Qwen 3.8 benchmark exists — [KGP Talkie](https://kgptalkie.com/tutorials/llm-benchmarking/granite-4-2-vs-gemma-4-vs-qwen-3-8-benchmark) (not fetched; details unverified).
- open-alternative-jev (Apache-2.0): renders each question as a chat turn, reads logits only at readout positions, softmaxes over the option-letter tokens (labels must be single tokens); tested on Qwen 2.5-0.5B through 3.6-27B, any ChatML model works. Qwen3.6-27B 8-bit: RACE-H 92.9% acc / ECE 0.012; MMLU 84.2% / ECE 2.1%; typed-decisions (400 cases) 73.7% / ECE 0.020 / KL 0.27 at 582 ms/case vs Jev 72.7% / KL 1.44 / 710 ms. Backends: HF Transformers and vLLM on CUDA — no MLX mentioned — [GitHub](https://github.com/ikermoel/open-alternative-jev).
- Kev (Apache-2.0): Qwen3.5 0.8B/4B/9B + LoRA, MLX backend, 47-77 ms, 0.822 vs Jev's 0.857 (pinggy benchmark) — [Pinggy](https://pinggy.io/blog/best_open_source_jev_alternatives_self_hosted_decision_models/); madewithjev instead lists kev as Qwen2.5-0.5B + LoRA, 79.7% vs Jev 81.1% — [madewithjev](https://madewithjev.com/open-source-jev) (sources conflict, probably different versions).
- SemIf (MIT): frozen Qwen3.5-4B, MPS supported, 0.845 modal agreement; NanoJev (MIT): Qwen3-0.6B + decision heads, CUDA only, 128/128 on a ViZDoom task vs Jev 56/128; jevlike (MIT): byte encoder or frozen HF encoder — [Pinggy](https://pinggy.io/blog/best_open_source_jev_alternatives_self_hosted_decision_models/).
- Pinggy summary: "The open ecosystem reproduced Jev's interface in about a day" but on an independent benchmark Jev scores 0.966 macro accuracy vs 0.704 for the best open alternative — [Pinggy](https://pinggy.io/blog/best_open_source_jev_alternatives_self_hosted_decision_models/). Note: conflicts with open-alternative-jev's own result where it slightly beats Jev.
- OpenJev (zhangcy122): typed probabilistic decision API (Choice, Noul, Score) on open LLMs with constrained logprob calibration — [GitHub](https://github.com/zhangcy122/OpenJev/tree/main).
- Calibration literature: preference alignment (RLHF/DPO) tends to degrade probability calibration — [arXiv 2601.13284](https://arxiv.org/html/2601.13284v1); a 2026 paper argues the standard "prefer logprobs" advice no longer holds for post-2025 proprietary judge models, where verbalized confidence is better (driven partly by logprob access disappearing from closed APIs); it also checks generalisation on Phi-4-mini (3.8B) and Gemma-3 (4B) — [arXiv 2609.10996](https://arxiv.org/abs/2609.10996). Pitfalls/sparsity limits of LLM confidence estimates for classification — [arXiv 2608.04899](https://arxiv.org/pdf/2608.04899).

### Inferences
- For a local system you control logits, so the restricted-softmax-over-option-tokens method is available and cheap (one prefill, no decoding); "all questions in parallel" can be done by batching or by shared-prefix KV cache over the state.
- RAM rule of thumb [prior knowledge]: ~0.6 GB per B params at 4-bit, ~1.1 GB/B at 8-bit, plus KV cache. So Qwen3.5-4B 8-bit ≈ 5 GB (fine on 16 GB Mac); 9B 8-bit ≈ 10 GB (16-24 GB Mac); 27B 8-bit ≈ 30 GB (needs 48-64 GB Mac).
- Use non-thinking mode; thinking tokens break single-prefill readout.
- [prior knowledge, not re-verified] License notes: Qwen3/3.5 Apache-2.0; Gemma 3 under Gemma Terms of Use (custom, use restrictions); Llama 3.x under Llama Community License (700M MAU cap, acceptable use policy); Phi-4-mini MIT; SmolLM3 Apache-2.0; IBM Granite Apache-2.0.

### Gaps
- No independent calibration study specifically comparing Qwen3.5 vs Gemma 3/4 vs Phi-4-mini vs SmolLM3 logprob ECE on classification found in this pass.
- No verified details on Gemma 4 / Granite 4.2 / Qwen3.8 sizes and licenses (2026 releases; only seen in search titles).
- The "typed-decisions" benchmark and the pinggy benchmark are community/author-run; methodology not audited.

## Judge / reward models for Score (Prometheus 2, Skywork-Reward, Atla Selene, Flow-Judge)

### Takeaway
Rubric-based generative judges (Prometheus 2 7B, Selene 1 Mini 8B, Flow-Judge ~3.8B) are the natural Score engines: prompt with rubric levels and read the logprob distribution over the score token (1-5) instead of sampling. Selene Mini is reported as the strongest 8B judge; Skywork-Reward-V2 is SOTA as a scalar reward model but outputs an uncalibrated scalar, not a rubric distribution. All fit a 16 GB Mac at 4-8 bit.

### Cited Findings
- Prometheus 2 (7B) supports direct assessment (rubric scoring) and pairwise comparison; built by training separate DA and PWC models then merging weights; trained to emulate GPT-4 fine-grained evaluation — [arXiv 2405.01535](https://arxiv.org/pdf/2405.01535).
- Atla Selene 1 Mini (2025-01-29): 8B, built on Llama-3.1-8B; outperforms GPT-4o-mini, SFR-Judge, Glider, Flow Judge and Prometheus 2 overall; highest-scoring 8B generative model on RewardBench; beats GPT-4o on RewardBench, EvalBiasBench, Auto-J; supports pass/fail, 1-5 Likert, multi-class and pairwise — [HF blog](https://huggingface.co/blog/AtlaAI/selene-1-mini). License not stated in the post (Llama 3.1 base implies Llama Community License terms apply [prior knowledge]).
- Skywork-Reward-V2: eight reward models trained on 26M curated preference pairs, SOTA on RewardBench v1/v2, PPE Preference/Correctness, RMB, RM-Bench, JudgeBench; includes a Qwen3-8B variant — [arXiv 2507.01352](https://arxiv.org/pdf/2507.01352), [HF Qwen3-8B variant](https://huggingface.co/Skywork/Skywork-Reward-V2-Qwen3-8B).
- IF-RewardBench (2026) benchmarks judge models on instruction-following evaluation — [arXiv 2603.04738](https://arxiv.org/html/2603.04738v2).

### Inferences
- For Score, expected value over the 1-5 token distribution gives Jev's "continuous score + distribution + confidence" shape directly.
- Reward models (Skywork) give pairwise/relative quality, better suited to ranking Choice options ("which action is best") than to absolute rubric scores; they'd need calibration (e.g. Platt scaling) to become probabilities.
- [prior knowledge] Flow-Judge-v0.1 is ~3.8B on Phi-3.5-mini, Apache-2.0; Prometheus 2 7B is Mistral-7B based, Apache-2.0; also an 8x7B variant too large for most Macs.
- Dated: Prometheus 2 (2024) and Selene Mini (Jan 2025) predate the Qwen3.5 generation; a fine-tuned Qwen3.5-9B judge may beat them — unverified.

### Gaps
- Flow-Judge details and Prometheus 2 license not verified this session.
- No calibration (ECE) data for any judge's score-token distribution found.
- No 2026 open judge releases identified in this pass.

## Guard / safety classifiers as Noul-style gates (Llama Guard 3/4, ShieldGemma, Granite Guardian, Prompt Guard 2, injection detectors)

### Takeaway
Guard models are ready-made Noul gates (P(unsafe) from the "unsafe" token logprob or a classifier head), but default thresholds are badly calibrated for real traffic: Prompt Guard 2 went from 1% to 99% detection only after moving the threshold from 0.5 to 0.003. In a 2026 14-model benchmark, Qwen Guard 4B had the best recall and near-top F1; Granite Guardian 8B remains strong and uniquely covers hallucination/groundedness risks. All are Mac-feasible (22M to 12B).

### Cited Findings
- 2026 benchmark of 14 open guard models on 79,331 samples: Qwen Guard 4B highest recall 83.97%, F1 0.756; Nemotron Safety 8B F1 0.761 / AUC 0.730; WildGuard 7B F1 0.734; Granite Guardian 8B F1 0.726 / AUC 0.718; Llama Guard (12B) and GPT-OSS Safeguard (20B) conservative, missing up to 75% of unsafe content; ShieldGemma 2B highest precision (82.2%) but 45.5% recall; "no single model dominates"; also tested DuoGuard 0.5B, GuardReasoner 3B, DynaGuard 8B and small encoders (110-270M) — [arXiv 2605.28830](https://arxiv.org/html/2605.28830v1).
- Granite Guardian 3.0 8B: AUC 0.871 / AUPRC 0.846 / F1 0.758 on aggregated harm datasets vs best Llama Guard (Llama-Guard-2-8B AUC 0.841) and ShieldGemma-27B AUC 0.772 — [arXiv 2412.07724](https://arxiv.org/html/2412.07724v1) (older, late 2024). Granite Guardian leads on prompt-injection and hallucination categories; Llama Guard 3 (8B, 1B) best on multi-category moderation taxonomy; ShieldGemma 2B is the latency option — [FutureAGI guide 2026](https://futureagi.com/blog/ultimate-guide-llm-guardrails-2026/) (secondary source).
- Llama Prompt Guard 2: 86M (multilingual) and 22M (English, ~75% lower latency/compute) classifiers for injection and jailbreak; energy-based loss penalising large negative energy on benign prompts; 86M cuts attack success 57%, 22M 41% in LlamaFirewall eval — [Meta blog](https://ai.meta.com/blog/ai-defenders-program-llama-protection-tools/), [model card](https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M), [LlamaFirewall arXiv 2505.03574](https://arxiv.org/pdf/2505.03574).
- Independent test of 10 injection detectors on 629 agent attacks: at defaults jailbreak-detector-large caught 51% (2% FP), protectai-deberta-v2 23% (4% FP), llm-guard 20%, Prompt Guard 2 86M 1%, 22M 0%; deepset-deberta and fmops-distilbert caught 100% but blocked 98% of benign traffic; with threshold tuned to a 2% false-alarm budget Prompt Guard 2 86M hit 99% detection on unseen domains (threshold 0.003 vs default 0.5) — [DEV Community](https://dev.to/rudratosh/i-tested-10-prompt-injection-detectors-on-629-real-ai-agent-attacks-291h). Post date extracted as 2024-09-24, which is impossible given Prompt Guard 2 shipped in 2025 — date unreliable; single-author, unaudited.
- WebAgentGuard: reasoning-driven guard for prompt injection in web agents — [arXiv 2604.12284](https://arxiv.org/pdf/2604.12284).

### Inferences
- The key lesson for a Jev clone: every Noul gate needs per-deployment threshold/temperature calibration on in-domain data; default 0.5 cut-offs are meaningless.
- Guards are fixed-taxonomy; for arbitrary Noul statements a general NLI or LLM-logprob engine is needed, with guards as specialised gates.
- [prior knowledge] Licenses: Llama Guard 3/4 and Prompt Guard 2 under Llama Community Licenses (restricted); ShieldGemma under Gemma terms; Granite Guardian Apache-2.0 (most permissive of the major guards); Qwen Guard presumably Apache-2.0 — verify. Llama Guard 4 is 12B (multimodal) per the benchmark's "Llama Guard (12B)".

### Gaps
- Granite Guardian 3.3 specifics and Llama Guard 4 vs ShieldGemma 2 head-to-head not found.
- Exact licenses of Qwen Guard, Nemotron Safety, DuoGuard not verified.

## Existing open-source projects explicitly cloning Jev / "typed decision models"

### Takeaway
Yes, many (a dozen-plus within ~a week of launch; one aggregator claims 35). They split into (a) wrappers that read restricted logprobs from any open LLM (open-alternative-jev, OpenJev, AnyJev, Simple Jev) and (b) small trained models (Laya, Kev, NanoJev, JevK5, OpenJev Verdict 2.0, KaLM-Jev, poorjev). Mac-ready ones: Kev (MLX), Laya, SemIf (MPS), poorjev (CPU), von, OpenJev Verdict (WebGPU). No calibration comparison has been run by anyone other than each project's author.

### Cited Findings
- GitHub projects: open-alternative-jev (Apache-2.0) — [GitHub](https://github.com/ikermoel/open-alternative-jev); poorjev (MIT) — [GitHub](https://github.com/rupeshpoojary9/poorjev); OpenJev — [GitHub](https://github.com/zhangcy122/OpenJev/tree/main); JevK5 ("typed decisions with probabilities in one forward pass; Apache-2.0 weights and code") — [GitHub](https://github.com/allebee/jevk5); topic pages — [jev-alternative](https://github.com/topics/jev-alternative), [typed-decisions](https://github.com/topics/typed-decisions), [typesafe-jev](https://github.com/topics/typesafe-jev).
- Aggregator "Is Jev open source? No, but 35 open alternatives are" lists Laya, kev, OpenJev Verdict 2.0, NanoJev, KaLM-Jev (Nano/Small/Large), wrappers Simple Jev, AnyJev, Open Alternative to Jev, and "von" (<15 ms per decision locally); notes "No alternative has published a calibration comparison run by anyone other than its own author" — [madewithjev](https://madewithjev.com/open-source-jev).
- Pinggy roundup of 5 (Laya, Kev, SemIf, NanoJev, jevlike) with dates 2026-09-18 to 09-23 — [Pinggy](https://pinggy.io/blog/best_open_source_jev_alternatives_self_hosted_decision_models/).
- MarkTechPost mentions Contrastive-LM's CLM-8B as an "open system one model" that scores actions faster than Jev — [MarkTechPost](https://www.marktechpost.com/2026/09/19/typesafe-ai-releases-jev/).
- SCX Router (arXiv, Sep 2026): streaming zero-shot model selection with a decoder-KV classifier — related technique — [arXiv 2609.02292](https://arxiv.org/pdf/2609.02292).

### Inferences
- Best-evidenced local stack today: Qwen3.5-4B/9B (Apache-2.0) + restricted-logprob readout (open-alternative-jev method, ported to MLX as Kev does) for general Choice/Score/Noul; ModernBERT/GLiClass encoder (Laya/poorjev style) as a fast path; Granite Guardian / Prompt Guard 2 as tuned safety gates; temperature scaling + conformal abstention on a held-out set for calibration.
- Treat all clone benchmarks as marketing-grade until reproduced; they conflict (Pinggy: Jev 0.966 vs best open 0.704; open-alternative-jev: open 73.7% vs Jev 72.7%).

### Gaps
- CLM-8B (Contrastive-LM) size, license and weights not verified.
- JevK5, KaLM-Jev, von, AnyJev internals and benchmarks not fetched.
- The full list of 35 alternatives not enumerated.
