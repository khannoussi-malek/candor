# Keeping a multi-step typed decision pipeline fast and cheap (Jev-style gate on an M4 Pro)

Scope: the extra work Stacks A and B add on top of one model call (provenance gate, two-signal gate with leave-one-span-out (LOSO), per-segment quorum, credibility blending, paraphrase/polarity twins, and the encoder → Qwen3.5 → human cascade). Local context: the idea bank records Jev at 57–218 ms and names "per-branch latency on the M4 Pro for K ∈ {1, 4, 16, 64}" as the key unmeasured number ([Jev idea bank](../../reports/Jev%20idea%20bank.md), lines 278, 372, 386).

## 1. Latency budgets that agent frameworks and guardrails tolerate

### Takeaway
Published guardrail detectors aim for roughly 20–100 ms per check (p95 ~50–300 ms by input size). A full LLM-judge rail adds about 0.4 s. Agent tool-call gates get away with about 0.3 s because they fire on only a small share of calls: cheap local rules pass everything else. A realistic target for us is <50 ms p50 on the fast path (most calls) and <1–2 s p95 on the rare escalated path.

### Cited Findings
- Lakera's evaluation guide gives p95 detector latency of ~50 ms for 1,000 chars with 1 detector, ~100 ms with 16 detectors and ~300 ms for 5,000 chars with 16 detectors, before network. Marketing says "sub-50 ms". Network, TLS and encoding add a further 5–15 ms p50 and 30–60 ms p95 under load. — [futureagi.com Lakera alternatives (secondary, quoting Lakera guide)](https://futureagi.com/blog/best-lakera-guard-alternatives-2026/); [Lakera Guard page](https://www.lakera.ai/lakera-guard)
- NVIDIA NeMo Guardrails benchmark (Llama 3.1 70B main model, NemoGuard 8B safety/topic rails, 215 interactions): the no-rail baseline is p50 0.93 s / p95 0.97 s. Content safety alone gives p50 1.31 s / p95 1.38 s (+0.38 s). All three rails give p50 1.50 s / p95 1.66 s. "The first guardrail incurs the most latency, but subsequent additions have minimal impact" because the rails run in parallel. Violation detection rose from 75% to 98.9%. — [NVIDIA Technical Blog](https://developer.nvidia.com/blog/measuring-the-effectiveness-and-performance-of-ai-guardrails-in-generative-ai-applications/)
- NeMo docs: parallel rails help I/O-bound rails (API calls to models) and independent rails. They say to avoid parallel execution for CPU-bound rails because it "might not improve performance and can introduce overhead". — [NeMo parallel rails tutorial](https://docs.nvidia.com/nemo/microservices/26.3.1/guardrails/tutorials/parallel-rails.html)
- Llama Prompt Guard 2 at 512 tokens on an A100: 86M = 92.4 ms, 22M = 19.3 ms (~75% less). Recall at 1% FPR is 97.5% vs 88.7%. For longer inputs it recommends "split prompts into segments and scan them in parallel". — [HF model card](https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M)
- pi-warden (Jev-based tool-call guard): "a judgment costs about 1,000 input tokens (~$0.00004) and lands in about 0.3 s, which is why it can fire on every guarded call" (search-snippet summary of the README). Read-only operations (git status, ls, read) skip the judge entirely. Of 19,695 guarded actions over four days, 143 were held ("3 holds per 1,000 calls"). A failing backend is paused rather than "costing a timeout per action", and the guard fails open, saying so. — [pi-warden README (DevMortimer)](https://github.com/DevMortimer/pi-warden); [search result listing](https://github.com/bge-kernel-panic/pi-warden)
- Jev latency is 57–218 ms. No idea in our bank sets a latency budget. — [Jev idea bank](../../reports/Jev%20idea%20bank.md)

### Inferences
- For tool-call gating the budget that matters is **per guarded call, weighted by the escalation rate**. If about 97–99% of calls are settled by rules or the encoder in under 20 ms, a 1–3 s deep path on the rest averages out below Jev's 100 ms.
- NVIDIA's plateau result suggests that running the extra checks as independent parallel branches costs about as much as the slowest branch, not the sum. On one Mac this holds only if the branches use different compute units or batch together (see Q5).
- Proposed tiers (my judgment, to be validated): T0 rules/Cedar <5 ms; T1 encoder/reranker 10–40 ms; T2 a single Qwen3.5 logprob readout on a cached prefix ~100–300 ms; T3 the full two-signal gate + twins ~1–3 s; T4 human.

### Gaps
- I found no published latency numbers for LangChain agent middleware (human-in-the-loop / guardrail middleware) or for OpenAI Agents SDK guardrails. No source I found states p50/p95 SLOs for them.
- The Lakera numbers come via a secondary blog quoting Lakera's evaluation guide. I did not see the primary guide.
- I found no published Llama Guard 3 1B/8B latency on Apple Silicon.

## 2. Cheap span attribution instead of full leave-one-span-out

### Takeaway
You do not need K full re-runs. AttriBoT approximates LOO faithfully at over 300× lower cost by combining KV-cache reuse (~1.6×), hierarchical coarse-to-fine pruning (≈H× for H spans per group) and a smaller same-family proxy model (P/P′×). ContextCite fits a sparse linear surrogate from about 32 random ablations whatever the number of spans. Attention and gradient scores are cheaper but lose to both on faithfulness. All removal-based methods share one blind spot: evidence the model already "knows" gets near-zero attribution.

### Cited Findings
- AttriBoT: KV caching gives ~1.6× with minimal accuracy loss. Hierarchical attribution gives a speedup approaching H. Paragraph-level and sentence-level scores correlate at R=0.97. A proxy model gives P/P′ speedup; an 8B proxy for Llama-70B reaches Pearson 0.94 and a 1B proxy 0.88. An 8B proxy keeping only the top-10 spans recovers 85% of outlier sources. Combined, it is ">300× speedup" over exact LOO and "30× faster than generating the response itself". It is Pareto-optimal against attention, gradient norm, embedding similarity and ContextCite, and costs orders of magnitude less than ContextCite at comparable accuracy. It was tested on QA only (SQuAD 2.0, HotpotQA, QASPER) with Llama 3.1 and Qwen 2.5 on 4×A100. — [AttriBoT arXiv 2411.15102](https://arxiv.org/html/2411.15102v1); [code](https://github.com/r-three/AttriBoT)
- ContextCite: random ablation masks, one forward pass each, then a LASSO fit mapping mask → change in logit-probability. It "consistently outperforms baselines even with only 32 ablations", with O(s log n) ablations needed for s relevant out of n sources. It beats attention (last-layer average), embedding similarity and gradient norm on LDS and top-k drop. The authors list "finding poisoned context" as an application. — [ContextCite blog](https://gradientscience.org/contextcite/); [arXiv 2409.00729](https://arxiv.org/pdf/2409.00729)
- Knowledge-overlap failure: ContextCite, TokenShapley, AttriBoT and TracLLM all score ~50% (chance) at telling whether a segment matters through context or through weights. "A supporting segment that also exists in the weights may receive a near-zero score because removing it does not impact the output." Cross-model attribution consistency is only 0.34–0.56. Likelihood metrics (Drop@k, LDS) cannot reveal this. — [How Context Attribution Handles What the Model Already Knows, arXiv 2607.23804](https://arxiv.org/html/2607.23804)

### Inferences
- **Our case is cheaper than the papers' case.** They score a whole generated response. We score one typed readout (a choice or Noul logprob: one position, no decoding). Each ablation is then just a re-prefill of the tokens *after* the removed span, plus one logit read.
- **Order the prompt for ablation.** Put the trusted prefix (policy, question, tool schema, trusted fields) first and untrusted spans last. Removing untrusted span i then reuses the KV cache up to span i and re-prefills only the tail. Put the question/readout suffix after the spans, and keep it short.
- **Recommended LOSO recipe:** (1) run the two-signal gate's cheap "anomalous" signal first (encoder or surprisal), and ablate only spans that are anomalous or in the top-k. That is the "two signals" design used as a pruning rule. (2) Go hierarchical: ablate paragraphs/segments first and descend only into segments whose removal swings the answer (R=0.97 supports this). (3) Optionally, a 0.8–2B Qwen3.5 proxy picks candidates and the 9B confirms only the top 3–5. Expected ablations drop from K (16–64) to about 4–8.
- **ContextCite vs LOO for us:** with K ≤ ~16 spans, exact LOO over pruned candidates costs about as much as 32 ContextCite ablations. ContextCite pays off only when K is large (long documents, Stack B). Its random masks also fit ATK-5's "secret-seed masks" idea for free.
- **Security note:** attention and gradient attributions are cheap but unfaithful, and an attacker can shape them. Use them only as a pre-filter, never as the decisive signal.
- **Knowledge overlap cuts both ways.** A planted fake that restates something the model already believes will look "not decisive" under LOSO. The two-signal gate should hold such a span on provenance alone, not wait for decisiveness.

### Gaps
- No published faithfulness evaluation of LOSO/ContextCite on typed classifiers or tool-call gating. All evidence is QA/RAG.
- No published timing of AttriBoT or ContextCite on Apple Silicon or llama.cpp.

## 3. Cascades and early exit (only pay for the gate when the case is risky or close)

### Takeaway
Cascades are the biggest lever. pi-warden already shows about 99% of tool calls resolved by local rules. FrugalGPT-style confidence-gated cascades report up to 98% cost reduction at matched quality. Newer work adds early abstention and calibrated deferral thresholds, which match our allow/ask/deny design.

### Cited Findings
- FrugalGPT (Chen, Zaharia, Zou): send the query to the cheap model first and escalate only when a scorer's confidence is below threshold. Reported savings are up to 98% at GPT-4-level quality; secondary summaries quote 50–98% across benchmarks. A DistilBERT scorer does the routing. — [Portkey summary](https://portkey.ai/blog/implementing-frugalgpt-smarter-llm-usage-for-lower-costs/); [TMLS overview](https://www.tmls.nyc/research/model-routing-cascades)
- Cascades with early abstention: the cascade loss sets both deferral and abstention thresholds. A higher cost penalty lowers the deferral threshold (more small-model use), and a higher abstention penalty means less abstention. — [arXiv 2502.09054](https://arxiv.org/pdf/2502.09054)
- Calibrated uncertainty for cost-optimal cascade routing (UCCI) and confidence tuning for cascades are recent follow-ups. — [UCCI arXiv 2605.18796](https://arxiv.org/html/2605.18796); [Confidence tuning, OpenReview](https://openreview.net/pdf?id=qYI4fw3g4v)
- pi-warden: read-only calls never reach the judge, and irreversible actions are caught "instantly" by local detection before any remote judgment. 143 of 19,695 guarded actions were held. — [pi-warden](https://github.com/DevMortimer/pi-warden)

### Inferences
- **Skip rules for the expensive checks.** Run LOSO and twins only when all of these hold: (a) the action is not already denied or allowed by the provenance/Cedar rule; (b) some untrusted span is present in the evidence; (c) the T2 score falls within a margin δ of the decision threshold, or stakes are high (irreversible tool, Fever Mode raised). This is BIO-2 and CLI-10's "k set by stakes", used as a cost control.
- **One-sided asymmetry helps.** For `rule_out` (deny-biased) gating, a confident *deny* never needs LOSO. Only an "allow" that leans on untrusted spans does, because the attack is to talk the gate into yes. That alone probably cuts the deep-path rate by more than half. This is an inference to measure.
- Deferral thresholds must come from calibrated scores (temperature scaling, Stack D). Otherwise the cascade escalates the wrong cases.
- **Adversarial caveat:** an attacker who knows the fast path will aim for inputs that land confidently on "allow" at T1/T2. The provenance rule, which says untrusted spans cannot *raise* the permission level, must therefore sit before the cascade, not inside it.

### Gaps
- No published cascade study specific to tool-call gating or adversarial inputs. Cost-savings numbers come from benign benchmarks.
- I did not verify FrugalGPT's 98% figure from the primary paper (arXiv 2305.05176) in this session; it comes via secondary summaries.

## 4. Caching decisions, precedents and per-span scores

### Takeaway
Exact-match caching (a hash of the canonicalised action, the policy version and the hashes of trusted state) is safe and cheap. **Semantic (embedding-similarity) caching of decisions is dangerous for a security gate.** Published attacks hit 86% response hijacking via embedding collisions, and poisoning worked on major cloud semantic caches. Use similarity only to retrieve *precedents as evidence*, never to *return a verdict*.

### Cited Findings
- CacheAttack (arXiv 2601.23088): the locality that semantic caches need "fundamentally conflicts with the cryptographic avalanche effect necessary for collision resistance". Black-box adversarial suffixes make a malicious prompt's embedding collide with a benign cached query, giving an 86% hijack hit rate that transfers across embedding models. — [arXiv 2601.23088](https://arxiv.org/html/2601.23088v1)
- NDSS 2026 papers show semantic cache poisoning in LLM systems and cache-related threats in LLM serving frameworks (a Medium write-up says this covered AWS, Azure and Alibaba services). — [NDSS: When Cache Poisoning Meets LLM Systems](https://www.ndss-symposium.org/wp-content/uploads/2026-f200-paper.pdf); [NDSS: Cache Me, Catch You](https://www.ndss-symposium.org/wp-content/uploads/2026-f2812-paper.pdf); [Medium summary](https://medium.com/@instatunnel/semantic-cache-poisoning-corrupting-the-fast-path-e14b7a6cbc1f)
- LaCache proposes robust semantic caching for LLM serving (defense line). — [arXiv 2608.01718](https://arxiv.org/pdf/2608.01718)
- The idea bank's precedent store (JUD-5 / ATK-8) already includes probation and independent-confirmation credibility against poisoning. — [Jev idea bank](../../reports/Jev%20idea%20bank.md)

### Inferences
- **Safe cache layers, from safest to riskiest:** (1) KV/prefix cache of the static prompt (policy + question + schema). This is pure compute reuse with no semantic risk. (2) Exact decision cache keyed by `sha256(canonical tool call ∥ policy_version ∥ trusted-state hash ∥ model hash)`. (3) Per-span score cache keyed by `hash(span) ∥ question ∥ model`. This can reuse the "anomalous" signal (encoder/surprisal score, which depends only on the span). It cannot reuse the "decisive" signal, which depends on the rest of the context. (4) Semantic neighbour lookup used only as a Bühlmann prior or a cited precedent, with credibility weight capped and never allowed to *upgrade* to allow.
- Staleness: invalidate on policy_version, model hash or calibration change. Give entries a TTL in agent sessions, since Fever Mode changes thresholds.
- Hit rates for agent tool calls are probably high for repetitive commands (e.g. `npm test`), but that is exactly the traffic rules already handle. The marginal gain of caching the deep path is unknown.

### Gaps
- No published hit-rate or savings data for decision caching in guardrails or tool-call gating.

## 5. Parallelism on one Mac (ANE/CPU encoder while the GPU runs the LLM; batched ablations)

### Takeaway
Two sources of parallelism exist. (a) Encoders/rerankers on the ANE via Core ML leave the GPU free for Qwen: MiniLM runs in ~0.5 ms and DistilBERT in ~3.5 ms on the ANE. (b) Ablations and twins are independent sequences that share a prefix, so they should be submitted as one batch (llama-server `--parallel` slots with prompt caching, or MLX batched prefill) rather than one after another. Neither has published M4 Pro concurrency numbers, so we need to measure.

### Cited Findings
- Apple's recipe for ANE-resident transformers: (B,C,1,S) channels-first layout, Conv2d instead of Linear, split attention heads. — [Apple ML Research](https://machinelearning.apple.com/research/neural-engine-transformers)
- Hand-converted Core ML: DistilBERT 3.5 ms and MiniLM 0.53 ms on the ANE (M5 Pro, per search summary). ModernBERT-base on the ANE reaches 3.0 TFLOP/s at 2.1 W with 1024-token input. — [Core ML patterns blog](https://blakecrosley.com/blog/core-ml-on-device-inference); [ModernBERT-AppleNeuralEngine](https://github.com/smpanaro/ModernBERT-AppleNeuralEngine)
- eeANE (ModernBERT/BERT/XLM-R embed + rerank on the ANE, OpenAI-compatible server): up to ~13,600 tokens/s embedding, 2–3× over MPS GPU, 2.6–3.8× better energy per token. A 36-document rerank takes 2.0–5.6 s over HTTP (2–8× faster than MPS). Measured on M2 only. It "leaves the GPU entirely free", but no simultaneous GPU+ANE load test is reported. — [eeANE](https://github.com/xhighhongo41/eeANE)
- On M4 Pro, llama.cpp token generation for a Qwen3-Next Q4_K_M MoE is ~24 tok/s, reported as ~1/3 of MLX for that model. — [llama.cpp issue #19366](https://github.com/ggml-org/llama.cpp/issues/19366)
- Prompt processing, not generation, dominates time for long-context prompts. — [askwell issue #661](https://github.com/Rumeasiyan/askwell/issues/661)
- NeMo: parallelism helps independent I/O-bound rails but not CPU-bound ones. — [NeMo docs](https://docs.nvidia.com/nemo/microservices/26.3.1/guardrails/tutorials/parallel-rails.html)

### Inferences
- Our workload is **all prefill, no decoding**: typed readouts are single-position logprobs. So throughput is set by prompt-processing tok/s and by how much prefix is reused. Generation speed benchmarks are mostly irrelevant.
- Batching K ablations that share a KV prefix turns K small, latency-bound prefills into one larger compute-bound batch. On Apple GPUs that usually improves utilisation, but the gain for our sizes (tails of 100–1,000 tokens, K=4–16) is unmeasured.
- Put T1 (encoder anomaly scoring of every span, Prompt-Guard-style segment scan) on the ANE and start it at the same time as the T2 Qwen prefill on the GPU. The anomaly signal is then ready when T2 finishes, which hides T1's latency.
- Memory: a ~9B 4-bit model plus several parallel slots' KV cache has to fit in 24 GB of unified memory shared with the OS and the agent. Limit slot count and context per slot.

### Gaps
- No published M4 Pro numbers for Qwen3.5 prefill tok/s, batched multi-sequence prefill with a shared prefix, or GPU+ANE contention. This is exactly the K ∈ {1,4,16,64} benchmark the idea bank already calls for.
- I found no primary source on the llama-server prompt cache / `--parallel` behaviour with forked sequences (one search timed out).

## 6. Reducing input size (compression, pruning, relevant-span selection)

### Takeaway
LLMLingua-2 (a token-classification encoder) compresses prompts 2–5× and cuts end-to-end latency 1.6–2.9×. For a security gate, though, compression is itself an attack surface and a way to lose evidence. Use it only on trusted, bulky context (logs, tool output) and never on the untrusted spans the gate must judge.

### Cited Findings
- LLMLingua-2: 3–6× faster than earlier compressors, end-to-end speedup 1.6–2.9× at 2–5× compression. It uses a small encoder (XLM-RoBERTa-large / mBERT) classifying tokens to keep, framed as keeping the result "faithful" to the original. Evaluated on MeetingBank, LongBench, ZeroScrolls, GSM8K and BBH. — [arXiv 2403.12968](https://arxiv.org/abs/2403.12968); [LLMLingua repo](https://github.com/microsoft/LLMLingua)
- pi-warden trims oversized tool output (~123,000 tokens trimmed across traced sessions) before judgment. — [pi-warden](https://github.com/DevMortimer/pi-warden)
- Prompt Guard 2 splits long inputs into 512-token segments and scans them in parallel instead of compressing. — [HF model card](https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M)

### Inferences
- **Evidence-drop risk:** a learned compressor decides what the judge sees, so an attacker can craft text the compressor keeps (salient imperatives) while dropping the benign context that would contradict it. That runs against "hard to fool" and "explainable": the named decisive span must be a span of the *original* input.
- Safer reductions: (a) structural pruning by provenance, where trusted typed fields go in verbatim and untrusted blobs are segmented; (b) retrieval of only the segments relevant to the question (embedding or reranker on the ANE), while logging what was dropped and keeping dropped segments open to the anomaly scan; (c) truncating tool output with head/tail kept, as pi-warden does. Any dropped segment that the T1 anomaly scan flags should force it back in.
- Since each LOSO ablation re-prefills the tail, shrinking the untrusted tail by 2× cuts deep-path cost about 2×. That is where reduction pays most.

### Gaps
- No published study of prompt compression under adversarial or prompt-injection conditions, or of its effect on attribution faithfulness.
- Selective Context and LongLLMLingua were not examined in detail in this session.
