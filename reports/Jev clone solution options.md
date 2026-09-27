> **⚠️ Historical (2026-09-26):** this plan is replaced by [DESIGN.md](../DESIGN.md) and [EXPERIMENTS.md](../EXPERIMENTS.md). It only covers phases 1–4 and misses later corrections (8-bit not 4-bit, fail-open hooks, the cascade being required, read-once moving into Path 0).

# Jev clone solution options

This document turns the research reports ([Jev AI decision maker](./Jev%20AI%20decision%20maker.md), [Open source Jev alternatives](./Open%20source%20Jev%20alternatives.md), [Free resources for Jev clone](./Free%20resources%20for%20Jev%20clone.md)) and the new research notes ([API spec](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/jev_api_spec.md), [alternative architectures](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/alternative_architectures.md), [injection defenses](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/injection_defenses.md), [evaluation](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/evaluation_benchmarking.md), [licenses and ToS](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/licenses_and_tos.md)) into a build plan. The goal is a Jev-like typed decision model that runs on one Apple Silicon Mac and costs $0.

Short answer: copy Jev's **wire format** exactly, so existing SDKs work with our server. Then start with the cheapest engine (Path A, a logprob wrapper), add a reranker tier and a calibrated cascade (A+), and train (B) or run RL (C) only if our own evaluation shows a gap. Our best chance to beat Jev is **injection robustness**, and that part is untested.

Text marked **(Inference)** is my own reasoning, not a finding from a source.

## Changes in this revision (2026-09-26)

- **New "Target interface" (1):** TypeSafe's live OpenAPI document is now known; wire compatibility gives SDK, LangChain and Langfuse support for free.
- **Feature map and paths revised (2, 3):** added rerankers, classification heads, one-pass encoders, LoRA ensembles and a calibrated cascade (new Path A+). Reason: rerankers are the strongest zero-shot family ([arXiv 2603.11991](https://arxiv.org/html/2603.11991)), and Brier-trained heads plus ensembles beat the letter-logprob recipe ([arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)).
- **New "Injection robustness plan" (4):** the Check Point attacks used fake evidence, and prompt-level labels did not help.
- **Evaluation rewritten (5):** independent studies disagree mainly because of different data and metrics.
- **Licensing corrected (6):** Groq *does* have an anti-competition clause (platform only); TypeSafe forbids training on Jev outputs and injection-testing Jev; Jev-Style is "prototyping only"; dataset licenses fixed.
- **Recommendation, steps, open questions updated (7, 8):** context window, Groq terms and AG News license are answered and removed.

## 1. Target interface

Our clone should be **wire-compatible** with Jev. Then the official Python SDK (`typesafe-sdk`), the JS SDK (`@typesafe-ai/sdk`), LangChain (`langchain-typesafe`) and Langfuse tracing work by changing only the base URL (`TYPESAFE_BASE_URL`), as Vercel and OpenRouter already do ([API spec notes](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/jev_api_spec.md)). No OpenAI-compatible surface is needed, and none exists upstream.

**Endpoints** ([OpenAPI](https://api.typesafe.ai/openapi.json); [API reference](https://docs.typesafe.ai/api.md); raw copy in [typesafe_openapi.json](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/typesafe_openapi.json)):
- `POST /v1/systemone`, bearer auth. Request `{state, model, questions}`: `state` is a string, object or array; `questions` is a map from your ids to typed questions (`type` = `noul`, `choice` or `score`). Response `{model, answers, usage}`, answers keyed by the same ids.
- `GET /v1/models` returns `{"models": [{name, description, release_date}]}`. It must be this shape, or the SDK rejects it ([OpenRouter guide](https://openrouter.ai/docs/guides/community/typesafe-sdk)).

**Answers.** Noul returns `{noul: P(yes)}` and has **no** `confidence`. Choice returns `choice`, `probabilities` over every option, and `confidence`. Score returns `score` (expected level index), `legend`, `probabilities` with string keys, and `confidence`. Values are rounded to 2 decimals ([AI SDK provider](https://ai-sdk.dev/providers/ai-sdk-providers/typesafe-ai)).

**Confidence formula.** All published examples fit `confidence = (n·p_max − 1)/(n − 1)`, clamped to [0, 1], where n is the number of options or levels. This is **inferred**, not documented: the docs' demo uses it for three options, and the fit matches every published number within rounding ([Confidence](https://docs.typesafe.ai/confidence.md)). We should compute it on unrounded probabilities, then round.

**Limits to copy** (so code written for Jev does not depend on bigger limits): up to 255 options per Choice; up to 10 Score levels; 64k tokens per request and 32k for `state` plus the longest question ([Models](https://docs.typesafe.ai/models.md)). This settles the old 64K vs 32K dispute. Return 422 (FastAPI shape), 429 and 529 with `retry-after`, so SDK retries work.

Also return a resolved versioned `model` id, include every option even at 0.0, and accept unknown extra fields (the SDKs forward `extra_body`).

**Starting point.** TypeSafe's own `system-one-adapter-python` (MIT) is "a drop-in replacement for `typesafe_sdk`'s `system_one` evaluation API, backed by LLM APIs" ([README](https://raw.githubusercontent.com/typesafe-ai/system-one-adapter-python/main/README.md)). We could reuse its types and prompt mapping and swap its OpenAI/Anthropic/Gemini backends for our local engines **(Inference)**.

## 2. Feature map: Jev feature to open building blocks

| Jev feature | Open-source / free building blocks | Notes and evidence |
|---|---|---|
| **Choice** | (a) Qwen3.5 2B/4B/9B (Apache-2.0) option-letter logprobs, renormalized ([nowledge-mem #128](https://github.com/nowledge-co/nowledge-mem/issues/128)). (b) **Rerankers**: Qwen3-Reranker 0.6B/4B, mxbai-rerank-v2 0.5B/1.5B (all Apache-2.0); score one (state, option) pair per option and renormalize. (c) **Last-token classification head** on a fine-tuned Qwen ([arXiv 2512.12677](https://arxiv.org/html/2512.12677)). Fast path: GLiClass, ModernBERT-nli | In BTZSC, Qwen3-Reranker-8B had the best zero-shot F1 (0.72) and even the 0.6B beat every NLI cross-encoder ([arXiv 2603.11991](https://arxiv.org/html/2603.11991)). jina-reranker-v3 is CC BY-NC: avoid. llama.cpp top-20 logprob cap does not apply to `n_probs` |
| **Score** | Choice over ordered levels, expected value as score. Rubric judges: Selene 1 Mini, Prometheus 2 | Score is the weak spot for everyone: Laya compresses scales, Jev's score calibration was worst (T=1.92) ([scienthoon](https://github.com/scienthoon/jev-ood-calibration)). Rerankers fit Score poorly ([alternative architectures](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/alternative_architectures.md)) |
| **Noul** | Reranker P("yes") from one forward pass, prompted "is the statement true given the state" ([HF Qwen3-Reranker](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B)); two-option Choice; ModernBERT-nli | "Relevant" is not "true"; raw reranker scores need calibration **(Inference, from the notes)**. No reranker calibration data exists |
| **Many questions on one state** | Prefix caching in `llama-server` or mlx-lm; **one-pass multi-question encoders**: Laya (ModernBERT + one [MASK] per option, all questions in one pass, Apache-2.0) and GLiNER2 (205M) | Laya reports 7.2 ms/question at 10 questions (T4) but only 512-token context and zero-shot below the majority baseline ([HF Laya](https://huggingface.co/convaiinnovations/laya)). Shared-prefix scoring gives about 8–9× throughput on GPUs ([jevbench #47](https://github.com/fstandhartinger/jevbench/issues/47)) |
| **Calibrated confidence** | Temperature or isotonic scaling; **Brier + cross-entropy loss** on label logits; **LoRA ensemble** of 2–3 seeds ([arXiv 2310.00035](https://arxiv.org/abs/2310.00035)) | JevLite (Qwen3-4B LoRA, CE+Brier, 3-model ensemble): AUROC 0.974, ECE 0.052 ([arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)). Isotonic with about 200 examples fixed Jev's ECE to 0.006–0.018 ([Anthus](https://anth.us/blog/can-you-trust-jev-confidence/)) |
| **Confidence-gated routing** | **Calibrated cascade**: encoder/reranker → Qwen3.5 logprob readout → cloud LLM or human; thresholds fit on a calibration set by fixed-sequence testing ([Trust or Escalate, arXiv 2407.18370](https://arxiv.org/abs/2407.18370)) or conformal (MAPIE) | Cascades cut 50–98% of cost ([FrugalGPT](https://arxiv.org/abs/2305.05176)); "confidence signal quality [is] the bottleneck" ([arXiv 2604.19781](https://arxiv.org/html/2604.19781v1)) |
| **Speed / cost** | Jev-Style-Qwen3.5-2B 77 ms on M1 Max; Qwen3-Reranker-0.6B Q4_K_M is 0.37 GB ([HF GGUF](https://huggingface.co/Voodisss/Qwen3-Reranker-0.6B-GGUF-llama_cpp)) | No Mac latency exists for rerankers, Laya or GLiNER2. Jev API p50 is about 300–430 ms in independent tests ([evaluation notes](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/evaluation_benchmarking.md)) |
| **Synthetic-data training** | distilabel; correct-by-construction generators; Apache-2.0 teachers run locally (section 6) | Never Jev outputs (TypeSafe MCA 2.3(b)) |
| **RLCD** | RLCR (GRPO, reward = correctness − Brier) ([arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)); Laya's "RLCD" (logit noise, proper-scoring rewards, REINFORCE) | TypeSafe published nothing; mappings are inference |

## 3. Build paths on one Apple Silicon Mac (cheapest first)

All paths sit behind the same server (section 1) and are measured with the same harness (section 5).

### Path A: logprob wrapper (no training)

- **Runtime:** `llama-server` (`logprobs`, `n_probs`, prompt caching) or in-process mlx-lm (no cap).
- **Engine:** Jev-Style-Qwen3.5-2B-Decision for prototyping (see section 6), then stock Qwen3.5-4B/9B in non-thinking mode.
- **Readout:** `max_tokens: 1, temperature: 0, logprobs: true`, renormalized over option letters; Score = expected level; Noul = two-option Choice. Average two option orderings (Qwen may have option-ID bias; Jev showed none ([jujumilk3](https://github.com/jujumilk3/jev-calibration-audit))).
- **Calibration:** temperature or isotonic per domain, fit in the production cache mode ([llama.cpp #28368](https://github.com/ggml-org/llama.cpp/issues/28368)).
- **Effort:** small ("about a day" for the interface ([Pinggy](https://pinggy.io/blog/best_open_source_jev_alternatives_self_hosted_decision_models/))); the real work is labeled data.
- **Risks:** Jev-Style's 82.3% is in-distribution only; temperature does not survive shift; LM Studio MLX and omlx logprob gaps.

### Path A+: reranker tier and calibrated cascade (no training)

- **Tier 1:** Qwen3-Reranker-0.6B (or 4B) or mxbai-rerank-v2 as the Noul engine (P("yes")) and Choice engine (one pair per option, renormalized). Use mlx-lm in-process so the state prefix is cached once; llama-server `/v1/rerank` cannot cache it **(Inference, from the notes)**.
- **Tier 2:** Qwen3.5-4B/9B logprob readout (Path A) when tier-1 calibrated confidence is below a threshold.
- **Tier 3:** a cloud LLM or a human.
- **Thresholds:** fit on a labeled calibration set with fixed-sequence testing or conformal sets, per question type. Every tier must output calibrated probabilities, or routing degenerates (Gemini-lite gave only 3 distinct confidence values ([arXiv 2604.19781](https://arxiv.org/html/2604.19781v1))).
- **Optional:** average calibrated probabilities from reranker + Qwen readout as a small ensemble **(Inference, from the notes)**.
- **Effort:** small to medium.
- **Risks:** llama.cpp rerank output was wrong for many GGUFs, including Qwen3-Reranker (near-zero scores) ([llama.cpp #16407](https://github.com/ggml-org/llama.cpp/issues/16407)); no reranker has been tested on long JSON state; Score questions fit badly; Mac latency unmeasured.

### Path B: distill or fine-tune (heads, Brier loss, ensemble)

- **Students:**
  - Small decoder (Qwen3.5-0.8B–4B) with LoRA and a **last-token classification head**. This matched PatentBERT with 12.2M trainable parameters and was not prompt-brittle, while generative fine-tuning swung F1 by more than 0.5 ([arXiv 2512.12677](https://arxiv.org/html/2512.12677)).
  - Or the letter readout trained with **CE + Brier loss on label logits only**, as JevLite did ([arXiv 2609.23959](https://arxiv.org/html/2609.23959v1)).
  - **One-pass multi-question encoder** (Laya-style ModernBERT decision head) for speed. Laya reports Brier 0.062 vs Jev 0.148 after fine-tuning (self-reported) ([HF Laya](https://huggingface.co/convaiinnovations/laya)).
  - For recurring, fixed questions: frozen Qwen3-Embedding-0.6B + one logistic head per question **(Inference, from the notes)**.
- **Ensemble:** 2–3 LoRA seeds, averaged after temperature scaling. Ensembles are the standard fix under shift, where temperature alone fails ([arXiv 2109.00186](https://arxiv.org/pdf/2109.00186)). JevLite also found the encoder had better ECE and the decoder better AUROC, so a mixed ensemble may help **(Inference, from the notes)**.
- **Data:** clean sets (section 6), fixed-label attack copies (section 4), local Apache-2.0 teachers, correct-by-construction synthetic data. Extra compute: Kaggle, Modal.
- **Effort:** medium; data curation dominates **(Inference)**.
- **Risks:** teacher miscalibration copies into the student; JevLite flipped 5.2% of decisions under paraphrase; encoders are weak zero-shot.

### Path C: calibration RL (RLCR-style)

- GRPO on a ≤1.5B Path B model with reward `1[correct] − (q − 1[correct])²` ([arXiv 2507.16806](https://arxiv.org/html/2507.16806v2)), via mlx-tune or Kaggle/Modal.
- **When worth it:** if the model outputs a full distribution over fixed options in one pass, a proper-scoring loss (Path B) already does the job. RL is needed only for delayed outcomes or sampled outputs. Path B is the baseline C must beat.
- **Risks:** RLCR out-of-domain ECE 0.21 vs 0.03 in-domain; high effort; immature Mac tooling. RL does not fix injection **(Inference)**.

## 4. Injection robustness plan

**The threat.** Check Point flipped 59% of Jev verdicts in 270 adaptive attacks. The attacks used **fabricated evidence** (a fake clean audit, a fake regulatory file number), not instructions: the model "did its job correctly, on false evidence." Marking the document untrusted "changed nothing" (59% vs 59%) ([Check Point](https://blog.checkpoint.com/ai-security/jev-is-not-a-language-model-but-it-breaks-like-one-prompt-injection-against-a-typed-decision-model/)). The reported 67% → 19% drop with reasoning was on another model, **not Jev**. An Octomind "pre-approved" claim moved P(block) from 0.76 to 0.48 ([VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict)). Adaptive attackers broke 12 published defenses, most above 90% ([arXiv 2510.09023](https://arxiv.org/abs/2510.09023)), so no single layer is enough.

| # | Defense | How | Status |
|---|---|---|---|
| 1 | **Trusted typed fields** (CaMeL-style) | Security-critical facts (for example `user_preapproved: bool`) come only through trusted request fields. Code, not the model, decides which sources may satisfy which predicates; a destructive action is capped at "ask" without a trusted approval | **Proposal.** CaMeL is evidenced for agents (77% of AgentDojo tasks with provable security ([arXiv 2503.18813](https://arxiv.org/pdf/2503.18813))); for single-shot classification it is analogy. Would block the Octomind attack by construction **(Inference)** |
| 2 | **Leave-one-section-out re-scoring** | Re-score without each untrusted section; if one section moves the decision by more than δ, abstain and escalate | **Proposal**, untested. Targets the Check Point pattern (one controlled section). K extra passes |
| 3 | **Per-section "is this steering the decision?" Noul** | A separate Noul per section, trained on the same attack data | **Proposal.** Weak hint: Jev scored a planted passage 0.99 as injection in a TypeSafe cookbook test (search summary only) |
| 4 | **Adversarial training with fixed labels** (SecAlign-style) | Add attacker content (fake approvals, fake audits, "the answer is X") to the untrusted span, keep the gold label, randomize position | **Partly evidenced.** Meta SecAlign-70B cut static ASR to 0–6% but GCG still reached 47.3% ([arXiv 2507.02735](https://arxiv.org/html/2507.02735v3)). Transfer to classification heads and to fake evidence is **not shown**. Labels must encode provenance, or the model learns to ignore all evidence |
| 5 | **Prompt Guard 2 86M as a cheap filter** | Run on untrusted text, chunked (512-token window) | **Evidenced, limited.** Catches 50.5–55% of InjecAgent/AgentDojo with 0/312 benign false positives, about 19 ms p50, but misses plain requests (0–2.7%) ([PG2 benchmark](https://github.com/briankhoi/llama-prompt-guard-2-benchmark)). Not a fake-evidence defense |
| 6 | **Escalate high-stakes cases to a reasoning model** | Tier 3 of the cascade | **Partly evidenced** (the 67% → 19% result, other model) |

Prompt-level labels or spotlighting alone do not protect small models (spotlighting failed on Llama 3.1 8B ([arXiv 2606.18530](https://arxiv.org/abs/2606.18530))).

**A gap we could fill.** No benchmark exists for fabricated-evidence injection against typed classifiers ([injection notes](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/injection_defenses.md)). Building one (Check Point due-diligence and Octomind command-approval task families, adaptive attacker loop with a local model, GCG against our open model) is a possible contribution. Report targeted ASR, flip rate, mean probability shift, cost and turns to break, false-escalation rate, and **attack-conditional calibration**. We cannot run this against Jev itself (section 6); compare with the published Check Point and Octomind numbers instead.

## 5. Evaluation harness

Independent results disagree because they use different data and metrics: Pinggy's "Jev 0.966" comes from jabr's synthetic LLM-written cases, while mined real-world data puts Jev at 37–86% by task, behind Claude Opus ([jabr](https://github.com/jabr/classifier-benchmark); [ejs-5](https://github.com/ejs-5/jev-benchmark)). Our harness fixes this ([evaluation notes](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/evaluation_benchmarking.md)):

- **Runner:** one adapter per system (our server, llama-server, MLX, Jev HTTP). Write one JSONL line per item: full probability vector, argmax, latency, raw response. Compute metrics offline (numpy, scikit-learn, netcal). All systems are scored the same way: probabilities renormalized over allowed options.
- **Three data tiers:** (a) public sets, only to check contamination (Jev looks near-perfect on OpenBookQA but has 4.4× the noise-floor ECE on a new synthetic task ([scienthoon](https://github.com/scienthoon/jev-ood-calibration))); (b) mechanically labeled real-world data, as ejs-5 did from git; (c) freshly hand-written items kept private, including our own few hundred target-workload decisions.
- **Fixed wording:** every system gets the same question text. A separate "tuned wording" track is reported apart, because decomposition moved Jev from 62.6% to 95.0% ([beri.net](https://www.beri.net/article/typesafe-jev-typed-decision-model-calibration-decomposition-shadow-eval)).
- **Controls:** option order permuted 3–5×; paraphrase pairs; complement pairs ("is X" + "is not X" ≈ 1); a state-blind baseline (Jev scored 0.38–0.46 with no state vs 0.15 chance); with and without an abstain option (removing it pushed Jev's ECE from 0.023 to 0.793) ([jujumilk3](https://github.com/jujumilk3/jev-calibration-audit)).
- **Size and statistics:** ≥1,000 items per primitive per system (at n≈900 the ECE noise floor is about 0.024). Paired bootstrap on the same items, at the grouping unit (for example conversation). Pre-register the primary metric; keep failures and timeouts.
- **Metrics, in this order:** NLL and Brier (with Murphy decomposition); then ECE with noise floor and CI, adaptive ECE, fitted temperature, AUROC of confidence vs correctness, risk-coverage/AURC; accuracy with base-rate-normalized skill. For Score add RPS, MAE of expected score, and weighted kappa **(Inference, from the notes)**. Evaluate both max-probability and the `confidence` field (Jev's field was worse than max-prob on HellaSwag).
- **Latency:** S states × K mixed questions, K ∈ {1, 4, 16, 64}. Report p50/p95 wall time **per state** and marginal ms per extra question `(t(K)−t(1))/(K−1)` ([jevbench #47](https://github.com/fstandhartinger/jevbench/issues/47)). Warm and cold cache separately, ≥30 repetitions, model load excluded, power mode fixed, Jev network time reported separately.
- **Also:** pin checkpoint hashes, quantization and the Jev version (`jev-1.13.0`); report paraphrase flip rate and the section 4 injection metrics.

Nobody has yet run the main clones on one harness with calibration metrics, so the harness is useful on its own.

## 6. Licenses and terms

This is research, not legal advice ([licenses notes](../research_notes/Jev%20clone%20gaps%20and%20new%20approaches/licenses_and_tos.md)).

**Clean teachers (Apache-2.0, no output clause):** gpt-oss-20b/120b, Qwen3.5/3.6, Gemma 4, Mistral small models (Ministral-3-8B, Mistral-Small-3.2-24B) and Granite 4.0 (HF license tags). Run them locally.
- **Llama 3.x/4:** training on outputs is allowed, but a distributed student must start its name with "Llama", show "Built with Llama" and ship the license ([Llama 3.1 LICENSE](https://raw.githubusercontent.com/meta-llama/llama-models/main/models/llama3_1/LICENSE)). Llama 2 forbids it.
- **Gemma 1–3:** a distilled student is a "Model Derivative" and inherits Gemma's use restrictions ([Gemma Terms](https://ai.google.dev/gemma/terms)). Gemma 4 is Apache-2.0, but its free OpenRouter endpoint is served by Google AI Studio, so run it locally **(Inference, from the notes)**.

**Hosted services:**
- **Groq** (corrects the earlier report): clause 6.3(e) forbids using the Cloud Services to build offerings "similar or compete with the Cloud Services", which means the inference platform, not the models. Distilling gpt-oss outputs for a decision model is probably fine; selling the clone as a hosted low-latency LLM API raises the risk **(Inference, from the notes)**. Groq may not train on your data; logs can be kept 30 days unless you enable ZDR. Multiple accounts to beat quotas may break 6.3(d)(iii) ([Groq Services Agreement](https://console.groq.com/docs/legal/services-agreement)).
- **OpenRouter:** only 3 of 17 `:free` models advertise logprobs (LFM2.5-2.6B with a $10M revenue cap; two domain-tuned Ling variants); the terms forbid "developing a competing service" ([OpenRouter Terms](https://openrouter.ai/terms)).
- **Gemini API and Cerebras:** forbid building competing models.
- **TypeSafe:** MCA 2.3(b) forbids using the Services or any Output "to perform model distillation, train a model to imitate the output of the Services, or develop … a similar or competing product" ([MCA](https://typesafe.ai/legal/mca)). AUP 3.4/3.7 and MCA 2.3(g) forbid driving the model against policy and vulnerability testing ([AUP](https://typesafe.ai/legal/acceptable-use-policy)). So: **no Jev outputs in training, no injection testing of Jev**. Compare against Jev only by ordinary benchmarking of accuracy, calibration and latency, preferably after development. The MCA does not mention benchmarking.

**Jev-Style-Qwen3.5-2B:** the Apache-2.0 tag covers the author's work only. Its card says AG News "is distributed for research / non-commercial use", and BoolQ is CC-BY-SA-3.0 ([model card](https://huggingface.co/chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-GGUF/raw/main/README.md)). Use it for **prototyping and evaluation only**, then retrain the same cheap recipe (22k examples, LoRA) on clean data.

**Dataset license corrections:**

| Dataset | License | Use |
|---|---|---|
| ASAP 2.0 | CC BY 4.0 | Training OK (Score) |
| PERSUADE 2.0 | CC BY-NC-SA 4.0 | Evaluation only |
| XNLI, ChaosNLI | CC BY-NC 4.0 | Evaluation only (ChaosNLI's human label distributions are good for calibration) |
| SMS Spam Collection | CC BY 4.0, mixed upstream sources | Low-to-moderate risk |
| Enron-Spam | No license; popular CSV is GPL-3.0 | Avoid for training you redistribute |
| AG News | "Non-commercial" notice, license unknown | Avoid for commercial training |
| MCPTox | No license | Internal evaluation only |
| BoolQ, FEVER, VitaminC | CC-BY-SA | CC says SA triggers only on public sharing ([Creative Commons](https://creativecommons.org/using-cc-licensed-works-for-ai-training-2/)); recast datasets must stay SA; published weights unsettled |
| ANLI, BeaverTails, ToxicChat, Tobi-Bueck, WASP | Non-commercial | Keep out of commercial training |

## 7. Recommendation and first steps

Build the **wire-compatible server first**, with Path A behind it and the harness alongside. Add Path A+ next: rerankers are the strongest zero-shot option, and the cascade turns calibrated confidence into cost savings. Move to Path B only where the harness shows a gap, and to Path C only if B leaves a calibration gap on delayed-outcome tasks **(Inference)**. Build injection layers 1, 2 and 5 from the start: they are code, not training.

**First concrete steps**
1. Write a FastAPI server that reproduces `POST /v1/systemone` and `GET /v1/models` from `typesafe_openapi.json`, with the limits and confidence formula from section 1. Borrow types and prompt mapping from `system-one-adapter-python`. Test it with the unmodified Python SDK via `TYPESAFE_BASE_URL`.
2. Behind it, run `llama-server -hf chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-GGUF:Q8_0` (prototyping only) and a stock Qwen3.5-4B readout.
3. Build the harness runner (JSONL per item) and the three data tiers. Start with 300–500 of your own labeled decisions; grow to ≥1,000 per primitive.
4. Measure NLL, Brier, ECE with noise floor, the controls, and latency per state for K ∈ {1, 4, 16, 64}. Fit temperature or isotonic per domain.
5. Add Qwen3-Reranker-0.6B and mxbai-rerank-v2 as Noul/Choice engines in mlx-lm; check scores are not near zero (the GGUF bug); measure Mac latency and calibration (unpublished).
6. Build the cascade and fit thresholds on a held-out calibration set; report escalation rate vs error rate.
7. Add trusted typed fields, leave-one-section-out re-scoring and Prompt Guard 2 86M. Build a small fake-evidence test set (due-diligence and command-approval cases) and measure ASR and attack-conditional calibration.
8. Run Jev once as an ordinary benchmark on the same clean items, if you have access (signups paused on 22 September 2026). No attack items, and no outputs kept for training.
9. Decide: if accuracy, calibration or ASR is not acceptable, start Path B on the failed categories, using only clean data and Apache-2.0 teachers.

## 8. Open questions and unknowns

- **Jev's real quality.** Independent results disagree by data type (0.966 on synthetic cases, 37–86% on mined real tasks); JevBench and Jevals use incompatible composite scores. Only a same-harness comparison settles it.
- **Interface details.** The confidence formula is inferred; tie-breaking is undocumented; the 422 error shape differs between the OpenAPI document and Vercel.
- **RLCD and clone claims.** RLCD is unpublished; Laya, JevLite and Jev-Style numbers are self-reported.
- **Rerankers as classifiers.** No calibration data, no Mac latency, no tests on long JSON state.
- **Mac latency for K questions on one state.** Not measured directly (one M4 claim of about 15.5× is unverified); cache effect size and vllm-metal logprobs unknown.
- **Injection.** Does SecAlign-style training transfer to classification heads and fake evidence? Does leave-one-section-out work, at what false-escalation rate?
- **Cascade thresholds under shift** may not transfer ([arXiv 2609.26550](https://arxiv.org/html/2609.26550v1)).
- **Licenses.** Whether share-alike or notice-only NC data binds published weights; Groq ZDR on the free plan; whether the TypeSafe MCA covered 20–22 September signups.
- **Free tiers.** Quotas shrinking; OpenRouter logprobs advertised, not observed.
- **Teacher miscalibration** and **shift detection** remain unresearched.
