# Adjacent-field mechanisms that could make a typed decision model better than Jev

Scope: mechanisms from forecasting science, uncertainty quantification, logical consistency, evidence/argumentation, case-based reasoning, weak supervision and decision theory. Each is tagged with the Jev weakness it targets (W1 no explanations, W2 overconfident on new tasks, W3 fooled by planted fake evidence, W4 answers change with wording, W5 Noul vs Choice inconsistency, W6 weak math/dates) and its rough Mac cost. Sources marked "(classic, abstract-level)" were cited from well-known arXiv papers without re-fetching the full text in this session; figures from those are limited to what the abstracts state.

## 1. Forecasting and calibration science (aggregation, extremizing, proper scoring, calibration under shift)

### Takeaway
Forecasting research gives four cheap post-processing tools: aggregate many independent judgments, recalibrate the aggregate in log-odds space (extremize only when the inputs are diverse and individually under-confident), train and grade with proper scoring rules, and use conformal or online recalibration to keep coverage honest when the task changes. All are arithmetic on probabilities Jev-style models already emit, so they run almost free on a Mac.

### Cited Findings
- GJP made official predictions by aggregating and extremizing volunteer forecasts; the aggregation was "elitist" (weighted toward forecasters with better track records); the degree of extremizing depended on how diverse and sophisticated the pool was — [AI Impacts blog post](https://aiimpacts.org/evidence-on-good-forecasting-practices-from-the-good-judgment-project-an-accompanying-blog-post/)
- Extremizing generally improves mass-forecast averages, but a team of superforecasters "often requires very little or no extremizing"; it remains controversial, with one expert arguing later data suggests the tournament gains were partly a fluke and warning of "small improvements most of the time, but big losses some of the time" — [EA Forum, "best guess on how to aggregate forecasts"](https://forum.effectivealtruism.org/posts/acREnv2Z5h4Fr5NWz/my-current-best-guess-on-how-to-aggregate-forecasts)
- Turner et al. (2014), Baron et al. (2014) and Atanasov et al. (2017) use a linear-log-odds (LLO) recalibration function on aggregates to tune boldness — [AI Impacts summary](https://aiimpacts.org/evidence-on-good-forecasting-practices-from-the-good-judgment-project/)
- Theoretical justification: extremizing is needed when forecasters hold partly non-overlapping information ("information diversity"); averaging then under-weights the combined evidence — [Satopää et al., arXiv 1406.2148](https://arxiv.org/pdf/1406.2148); [Satopää et al., arXiv 1501.06943](https://arxiv.org/pdf/1501.06943)
- GJP results: a one-hour training module improved accuracy with effects lasting at least a year; ~70% of superforecasters kept status year to year (year-to-year performance correlation 0.65); GJP beat ordinary forecasters by "more than 60%" and intelligence analysts with classified information by "25–30%"; superforecasters' calibration error averaged about 0.01, and rounding their probabilities measurably decreased accuracy — [AI Impacts](https://aiimpacts.org/evidence-on-good-forecasting-practices-from-the-good-judgment-project/)
- Batch Calibration (Google, ICLR 2024) estimates prompt-induced label bias by marginalizing LLM scores over a batch of inputs and subtracting it; it is "zero-shot, inference-only, and incurs negligible additional costs", and unifies contextual calibration (which uses a content-free "N/A" input to estimate bias) — [arXiv 2309.17249](https://arxiv.org/abs/2309.17249); [Google Research blog](https://research.google/blog/batch-calibration-rethinking-calibration-for-in-context-learning-and-prompt-engineering/)
- Contextual calibration notes that LLM predictions are "highly sensitive and biased to the choice of templates, label spaces, and demonstration examples"; content-free estimators fail on multi-text tasks — [arXiv 2309.17249](https://arxiv.org/pdf/2309.17249)
- Conformal prediction for classification: compute a nonconformity score on a held-out calibration set, take the quantile for a target error rate α, and output the label set whose scores pass the threshold; this guarantees the true label is in the set with probability ≥ 1−α given exchangeable data, with no retraining — [ConU, arXiv 2407.00499](https://arxiv.org/pdf/2407.00499); applied to LLM multiple-choice QA in [Kumar et al., arXiv 2305.18404](https://arxiv.org/pdf/2305.18404)
- Survey of conformal methods across NLP tasks — [Campos et al., TACL 2024](https://direct.mit.edu/tacl/article/doi/10.1162/tacl_a_00715/125278/Conformal-Prediction-for-Natural-Language)
- (classic, abstract-level) Temperature scaling, a one-parameter fix, is effective at calibrating modern networks in-distribution — [Guo et al., arXiv 1706.04599](https://arxiv.org/abs/1706.04599). Under dataset shift, calibration from post-hoc methods degrades and deep ensembles are the most robust of the methods compared — [Ovadia et al., arXiv 1906.02530](https://arxiv.org/abs/1906.02530)
- (classic, abstract-level) Conformal prediction can be reweighted for covariate shift using likelihood ratios — [Tibshirani et al., arXiv 1904.06019](https://arxiv.org/abs/1904.06019); adaptive conformal inference updates the threshold online to keep long-run coverage under arbitrary distribution shift — [Gibbs & Candès, arXiv 2106.00170](https://arxiv.org/abs/2106.00170)

### Inferences
- W2 (overconfidence on new tasks): per-question LLO recalibration (two parameters in log-odds, fit on a few labelled examples for that question) generalizes temperature scaling and can both shrink and extremize. An adaptive-conformal threshold, updated from user feedback as it arrives, is the "recalibration on the fly" mechanism with an actual guarantee.
- W4 (wording sensitivity): Batch Calibration is directly usable for Jev-style primitives. Every request already carries a question applied to many states over time; the running mean of per-option scores for that exact question is the bias estimate, and subtracting it in log space is O(options) arithmetic.
- Aggregation: running the same question through K paraphrases or K small models and pooling in log-odds, with extremizing only when the K members are diverse (different backbones or evidence views), is the forecasting version of an ensemble. GJP data warns against extremizing already-good members.
- Precision matters: the superforecaster finding that rounding hurts argues against Jev's 2-decimal rounding for internal use; keep unrounded values for aggregation and calibration.
- Mac cost: all of these are near-zero compute. Conformal needs a calibration set (a few hundred labelled examples per task family).

### Gaps
- No published study found that applies extremizing or LLO recalibration to LLM classifier ensembles specifically; the evidence is from human forecasters.
- Exact GJP Brier improvement figures for training and teaming were not in the fetched summary.

## 2. Uncertainty quantification in deep learning (ensembles, MC dropout, evidential DL, epistemic vs aleatoric, OOD, selective prediction)

### Takeaway
Deep ensembles (including cheap LoRA ensembles) remain the most reliable epistemic signal under shift; evidential deep learning is cheap but its epistemic numbers are not quantitatively meaningful; separating "the question is genuinely 50/50" (aleatoric) from "the model has not seen this kind of question" (epistemic) is the mechanism that could fix Jev's overconfidence on new tasks, and selective prediction turns that into an abstain/escalate decision.

### Cited Findings
- (classic, abstract-level) Deep ensembles give well-calibrated predictive uncertainty and flag OOD inputs, as a simple, parallelizable alternative to Bayesian networks — [Lakshminarayanan et al., arXiv 1612.01474](https://arxiv.org/abs/1612.01474); MC dropout approximates Bayesian inference by keeping dropout on at test time and sampling — [Gal & Ghahramani, arXiv 1506.02142](https://arxiv.org/abs/1506.02142)
- LoRA ensembles give most of the ensemble benefit at a fraction of the cost (already noted in the earlier Jev report) — [arXiv 2310.00035](https://arxiv.org/abs/2310.00035)
- Evidential deep learning (predicting a second-order Dirichlet in one pass) "generally do[es] not faithfully represent epistemic uncertainty"; its regularizers mainly stabilize optimization and the resulting epistemic measures "cannot be interpreted in a quantitative manner", although relative rankings are good enough for OOD detection — [Jürgens et al., ICML 2024, arXiv 2402.09056](https://arxiv.org/abs/2402.09056)
- A 2025 frequentist analysis of deep ensembles for epistemic uncertainty — [arXiv 2510.22063](https://arxiv.org/pdf/2510.22063); a 2026 paper on "epistemic calibration" in second-order classification — [arXiv 2606.10777](https://arxiv.org/pdf/2606.10777) (not fetched; titles indicate the field is still actively debating how to validate epistemic estimates)
- Semantic entropy clusters sampled generations by bidirectional entailment to get paraphrase-invariant uncertainty; LM-Polygraph and MAQA benchmarks show persistent calibration gaps — [Emergent Mind topic summary](https://www.emergentmind.com/topics/uncertainty-quantification-in-llms) (aggregator; primary papers not fetched)
- Multi-LLM "collaborative entropy" decomposes aleatoric vs epistemic uncertainty across a heterogeneous ensemble — [CoE, arXiv 2603.28360](https://arxiv.org/pdf/2603.28360)
- "Mapping from Meaning" (2025) treats prompt sensitivity as generalization error: sampling paraphrases of the prompt improves calibration without hurting accuracy, and a decomposition metric isolates how much uncertainty comes from prompt sensitivity versus genuine knowledge gaps — [arXiv 2510.17028](https://arxiv.org/abs/2510.17028)
- (classic, abstract-level) Selective classification: given a trained classifier and a confidence function, choose a rejection threshold that guarantees a target risk with high probability, at maximal coverage — [Geifman & El-Yaniv, arXiv 1705.08500](https://arxiv.org/abs/1705.08500)
- (classic, abstract-level) Large LMs are "mostly" calibrated on multiple-choice when the format is right, and can be trained to predict P(IK), the probability they know the answer — [Kadavath et al., arXiv 2207.05221](https://arxiv.org/abs/2207.05221)

### Inferences
- W2: a Jev clone could return an extra `epistemic` field computed as disagreement (mutual information) across a 3–5 member LoRA ensemble, or across paraphrase variants. High epistemic plus middling probability means "new kind of question, don't trust", which Jev's peak-based `confidence` cannot express (its confidence is only a function of the probabilities).
- W4 and W2 together: paraphrase ensembling does double duty. Averaging over paraphrases reduces wording sensitivity; the spread across paraphrases is itself an uncertainty signal (the "prompt-sensitivity" component in 2510.17028).
- Evidential heads are attractive for latency (one pass) but should only be used as a ranking signal for OOD/abstention, not as a calibrated number.
- Cheap OOD signal for a Mac: distance of the (state, question) embedding to the nearest items in the calibration/training store (see section 5). This needs no extra forward passes if embeddings are already computed.
- Mac cost: LoRA ensemble = K adapter swaps over the same base weights; with a shared KV prefix for the state, K=3 costs roughly 3 prefills of the question tail. MC dropout does not apply to most quantized inference runtimes (dropout is not active in llama.cpp/MLX inference), so LoRA/paraphrase ensembles are the practical route.

### Gaps
- No benchmark found comparing ensembles vs evidential vs paraphrase-ensembles specifically for typed yes/no/choice/score primitives.
- Whether MLX or llama.cpp support fast multi-LoRA switching over a cached prefix was not researched here.

## 3. Logical consistency (coherent probabilities, consistency checks, projection, programmatic checks for math and dates)

### Takeaway
There is now a direct literature on LLM probability coherence: arbitrage-based consistency checks across negated, conjoined, conditional and paraphrased questions, and post-hoc "coherence projection" that moves incoherent answers to the nearest coherent set in the geometry of the scoring rule, which is guaranteed not to worsen the proper score. That is the mechanism for W5 (Noul vs Choice disagree). For W6, the established fix is to route arithmetic and date logic to deterministic code rather than the model.

### Cited Findings
- Paleka et al. (ETH, 2024) measure LLM forecaster consistency on logically related questions with an arbitrage-based metric (if a forecaster says both parties have 60% to win, an arbitrageur profits); an automated system generates base questions, instantiates consistency checks, elicits predictions and scores violations; their consistency metrics correlate with ground-truth Brier scores; a benchmark resolving in 2028 was released — [arXiv 2412.18544](https://arxiv.org/abs/2412.18544). Example: 0.5 for "Will Trump be elected?" and 0.7 for "Will someone other than Trump be elected?" is necessarily inconsistent — [arXiv 2412.18544 (HTML)](https://arxiv.org/html/2412.18544v1)
- The same line of work reports that a model's ability to avoid contradictions such as violating the law of total probability "correlates strongly" with its predictive accuracy — [search summary of arXiv 2412.18544](https://arxiv.org/pdf/2412.18544) (exact coefficients not retrieved)
- LLMs are "systematically incoherent" when queried independently (e.g. 60% "Fed cut" and 60% "Fed no cut"); Bregman projections onto coherence sets come with general improvement guarantees; the L2/Brier pairing is one instance and log-loss or spherical rules give analogous projections in their own geometries — [Coherence Mechanisms for Provable Self-Improvement, arXiv 2511.08440](https://arxiv.org/pdf/2511.08440)
- Related 2025–2026 work: "Arbitrage-Free Forecasts from Language Models via Coherence Projection" and "Outcome-Free Arbitrage Audits and Coherence Repairs for LLM Forecasters" (index entries, not fetched) — [Lacuna 1](https://lacuna.tiptreesystems.com/work/arbitrage-free-forecasts-from-language-models-via-coherence-projection/wrk_e60e7820de812836f0bd78b7f4265c79); [Lacuna 2](https://lacuna.tiptreesystems.com/work/outcome-free-arbitrage-audits-and-coherence-repairs-for-llm-forecasters/wrk_75581d59fc2499256ed3546027471c52)
- Filtering out incoherent predictions improves forecasting accuracy consistently; runtime coherence certificates are proposed as guardrails in multi-component pipelines — [arXiv 2605.30335](https://arxiv.org/html/2605.30335) (search-snippet level)
- "Revealed Rationality" (2026) proposes label-free evaluation and regularization from representation theorems, i.e. training models to be coherent without labels — [arXiv 2608.05015](https://arxiv.org/pdf/2608.05015) (title/snippet only)
- Measuring and improving logical consistency (transitivity, commutativity, negation invariance) in LLM judgments, with a data-refinement method to improve it — [arXiv 2410.02205](https://arxiv.org/html/2410.02205v1) (title/snippet only)
- Ordinal-classifier positional consistency has been systematically evaluated (relevant to Score levels whose order is permuted) — [arXiv 2608.08869](https://arxiv.org/pdf/2608.08869) (title only)
- Combinatorial prediction markets keep prices arbitrage-free via integer programming, the market-design version of coherence projection — [Kroer et al.](http://www.columbia.edu/~ck2945/papers/milp_market.pdf)
- (classic, abstract-level) Program-aided LMs (PAL) have the LM write a program and offload computation to a Python interpreter, beating chain-of-thought on math word problems — [arXiv 2211.10435](https://arxiv.org/abs/2211.10435)

### Inferences
- W5: a clone can compute Noul and Choice from one shared underlying distribution, or run both and then project. Concretely: a Noul "is X?" and a Choice {X, not X} should satisfy p_noul = p_choice(X); a Score's expected level should match a Noul "level ≥ k" cumulative. Projecting the pair onto that constraint set (weighted by each head's reliability) is a few lines of arithmetic, and under a Brier or log-loss geometry it cannot make the expected score worse if the constraint is true.
- W4 as a consistency check: paraphrase invariance is one of the Paleka check types; a clone can run the question and a negated or paraphrased twin, average in log-odds, and report the violation magnitude as an extra reliability signal. Cost: one extra question tail per check with a cached state prefix.
- Self-supervised training signal: coherence violations need no labels, so they can be used as a regularizer during LoRA training (penalize p(q) + p(not q) ≠ 1), in the spirit of 2608.05015.
- W6: detect questions whose truth reduces to arithmetic, date comparison or counting (e.g. "is the invoice older than 30 days?"), extract the needed fields with the model, and compute the answer in Python (`datetime`, `decimal`). The model's job becomes extraction (which it is good at) and the code's job the comparison. Return probability 0/1 modulated by extraction confidence.
- Mac cost: projection and deterministic checks are negligible; paraphrase/negation twins cost one extra short prefill each.

### Gaps
- Exact numeric results (correlation coefficients, accuracy gains from projection) were not retrieved for 2412.18544 or 2511.08440.
- No paper found that applies coherence projection across Jev-style heterogeneous primitives (Noul/Choice/Score) specifically.

## 4. Evidence and argumentation (rationales, faithfulness, provenance, source trust, poisoning defenses)

### Takeaway
Two mechanisms matter most. ERASER-style rationales with comprehensiveness/sufficiency tests give explanations that can be checked against the model's own probabilities (W1). Isolate-then-aggregate (RobustRAG) and source-credibility weighting limit how much any single planted passage can move the answer (W3), with a provable bound in RobustRAG's case.

### Cited Findings
- ERASER (DeYoung et al., ACL 2020) benchmarks rationalized NLP models on agreement with human rationales and on faithfulness — [Salesforce blog](https://www.salesforce.com/blog/eraser-a-benchmark-to-evaluate-rationalized-nlp-models/); [paper PDF](https://par.nsf.gov/servlets/purl/10156029)
- ERASER faithfulness metrics: sufficiency = change in the model's confidence for the predicted class when only the rationale is given; comprehensiveness = change when the rationale is removed and the rest is kept — [ERASER paper](https://par.nsf.gov/servlets/purl/10156029)
- Caveat: comprehensiveness and sufficiency scores "can be inflated dramatically without altering predictions or explanations on in-distribution test inputs" (Goodhart's law) — [Hsia et al., arXiv 2308.14272](https://arxiv.org/pdf/2308.14272)
- Evidence that LLM self-explanations help predict model behavior (a positive case for faithfulness) — [arXiv 2602.02639](https://arxiv.org/pdf/2602.02639); verbosity and scale trade-offs in self-explanation faithfulness — [arXiv 2503.13445](https://arxiv.org/pdf/2503.13445); "support-contra asymmetry" in LLM explanations — [arXiv 2510.21884](https://arxiv.org/pdf/2510.21884) (titles/snippets only)
- RobustRAG (ICML 2024): get an LLM response from each passage (or disjoint passage group) in isolation, then securely aggregate (keyword- and decoding-based aggregation); for some queries it can certify correct output even when an attacker with full knowledge injects a small number of malicious passages — [arXiv 2405.15556](https://arxiv.org/abs/2405.15556)
- TrustRAG: two-stage defense, K-means clustering to flag suspicious documents plus LLM self-assessment to resolve conflicts between retrieved and internal knowledge — [arXiv 2501.00879](https://arxiv.org/pdf/2501.00879)
- RAGRank applies PageRank-style source credibility so malicious documents get lower authority — [arXiv 2510.20768](https://arxiv.org/html/2510.20768)
- ReliabilityRAG: "effective and provably robust" defense for web-search RAG — [arXiv 2509.23519](https://arxiv.org/pdf/2509.23519) (title only)
- Attack side: CorruptRAG and AuthChain reach high success with a single adversarial document by building a coherent narrative with "authority markers" — [Emergent Mind RAG poisoning](https://www.emergentmind.com/topics/retrieval-augmented-generation-rag-poisoning); ADMIT shows few-shot knowledge poisoning against RAG fact-checking — [arXiv 2510.13842](https://arxiv.org/pdf/2510.13842)
- Argumentation frameworks applied to LLM judgmental forecasting ("argumentatively coherent" forecasting) — [arXiv 2507.23163](https://arxiv.org/html/2507.23163) (title only)

### Inferences
- W1: a clone can return a `rationale` as spans of `state` (JSON paths or character ranges) and verify it by re-scoring: sufficiency (state reduced to spans) and comprehensiveness (state with spans masked). Only spans that pass both tests are returned. Cost: two extra forward passes per question, so best offered as an opt-in flag. The Goodhart caveat means these checks should not become a training target.
- W3: Jev's state is one blob, so a planted sentence competes with real evidence in one context. The RobustRAG pattern maps directly: split state into segments (messages, fields, documents), score the question per segment, then aggregate with a robust rule (median or trimmed mean in log-odds, or "k segments must agree"). A single injected segment can then move the answer by a bounded amount. Cost: N short prefills instead of one long one; per-segment scoring also yields provenance for free ("segment 3 drove the yes").
- Source-trust weighting: if the caller marks segments with a trust level (system/user/tool/web), aggregation weights can depend on it, which is a structural channel boundary rather than a prompt label (the earlier report noted Check Point found "untrusted" labels in prompts changed nothing).
- Divergence between the whole-state answer and the robust per-segment aggregate is itself a tamper signal worth exposing.

### Gaps
- No study found testing isolate-then-aggregate on classification primitives rather than free-text QA; per-segment scoring may lose answers that need cross-segment reasoning (a known limitation to test).
- ERASER numbers for modern LLMs were not retrieved.

## 5. Case-based reasoning, retrieval of precedents, active learning and human feedback

### Takeaway
Retrieving labelled precedents (kNN over past decisions) and feeding them as in-context examples or as a kNN prior is a cheap, well-supported way to adapt a zero-shot decision model to a customer's task, and the distance to the nearest precedent doubles as an out-of-distribution signal. Feedback on uncertain cases then grows the store.

### Cited Findings
- Retrieval-augmented classification: embed the query, retrieve the nearest labelled examples from a vector store, inject them as few-shot history, and optionally restrict candidate classes to those of the neighbors — [CVxTz retrieval_augmented_classification](https://github.com/CVxTz/retrieval_augmented_classification); [Towards Data Science write-up](https://towardsdatascience.com/retrieval-augmented-classification-improving-text-classification-with-external-knowledge/)
- Operationally this is "kNN classification with an LLM head where the store is the training set, retrieval finds the neighbors, and the LLM replaces majority vote" — [gojiberries](https://www.gojiberries.io/operating-a-retrieval-augmented-classifier/)
- kNN calibration for in-context learning: retrieve similar support instances from a datastore of cached representations and labels to "strengthen or rectify the original prediction distribution" — [Xu et al., arXiv 2212.02216](https://arxiv.org/pdf/2212.02216)
- KRA: k-nearest-neighbor retrieval-augmented model for text classification — [Electronics 13(16):3237](https://doi.org/10.3390/electronics13163237) (not fetched)
- Mixing labelled and unlabelled retrieved contexts in RAG — [Santra et al., WIREs 2025](https://wires.onlinelibrary.wiley.com/doi/full/10.1002/widm.70021) (not fetched)
- SetFit with 8 labelled examples per class is comparable to RoBERTa-Large fine-tuned on about 3,000 (from the earlier report) — [arXiv 2209.11055](https://arxiv.org/pdf/2209.11055)

### Inferences
- A clone can accept optional `precedents` (labelled past states for the same question) or keep them server-side keyed by a hash of (instructions, criteria). Three uses: (a) in-context examples, (b) a kNN label distribution mixed with the model's distribution in log-odds, (c) a calibration set for per-question temperature/LLO/conformal fitting (section 1).
- W2: distance to nearest precedent is a free OOD indicator. When no precedent is close, widen uncertainty or escalate.
- W4: kNN votes do not depend on question wording, so mixing them in damps wording sensitivity for recurring questions.
- Active learning loop: send the highest-epistemic or most-disagreeing cases (section 2) to a human or bigger model; their labels go into the precedent store. This is the cheapest path from zero-shot to domain-tuned without a training run.
- Mac cost: embedding model (e.g. 0.6B) plus a local vector index (FAISS or plain numpy for <100k items) is milliseconds per query.
- Risk tied to W3: a precedent store is a poisoning surface; precedents should only come from trusted feedback.

### Gaps
- No quantitative study found on kNN-precedent mixing for Jev-style primitives; the evidence is for generic text classification.
- Active-learning sample-efficiency figures for LLM classifiers were not researched in this pass.

## 6. Weak supervision and programmatic labeling

### Takeaway
Snorkel-style data programming lets many noisy labelers (keyword rules, regexes, prompts to small LLMs, deterministic validators) vote with abstentions; a label model estimates each source's accuracy without ground truth and produces probabilistic labels to train a small fast model. Prompted labeling functions cut errors about 19.5% versus zero-shot on WRENCH, which is a cheap and licence-clean way to make training data for a Jev clone.

### Cited Findings
- Prompting LLMs as labeling functions inside weak supervision "can significantly improve over zero-shot performance, an average 19.5% reduction in errors" on the WRENCH benchmark; the model is asked multiple distinct queries per example, responses map to votes or abstentions, Snorkel denoises them, and an end classifier is trained on the result — [Smith et al., "Language Models in the Loop", arXiv 2205.02318](https://arxiv.org/pdf/2205.02318); [ACM JDS version](https://dl.acm.org/doi/10.1145/3617130)
- Alfred (ACL 2023 demo) is a Python library for prompted weak supervision: templates generate queries, model responses are mapped to label votes by (calibratable) Voters; dynamic batching by length raises throughput up to 2.9× — [arXiv 2305.18623](https://arxiv.org/pdf/2305.18623); [ACL Anthology](https://aclanthology.org/2023.acl-demo.46.pdf)
- Snorkel AI summarizes the approach as using few-shot LLMs as weak supervision sources to train smaller, better models — [Snorkel blog](https://snorkel.ai/blog/prompting-and-weak-supervision-to-build-better-smaller-models/); [Snorkel blog on Alfred](https://snorkel.ai/blog/alfred-data-labeling-with-foundation-models-and-weak-supervision/)
- (classic, abstract-level) Snorkel learns labeling-function accuracies and correlations without ground truth and outputs probabilistic training labels — [Ratner et al., arXiv 1711.10160](https://arxiv.org/abs/1711.10160)
- Weak supervision used to improve precision in production search systems — [arXiv 2503.07025](https://arxiv.org/pdf/2503.07025) (title only)

### Inferences
- Licence angle: TypeSafe's MCA forbids training on Jev outputs; weak supervision from Apache-2.0 local models, rules and deterministic validators is a clean way to build training data at scale.
- W4: using several paraphrased prompts as separate labeling functions and letting the label model weight them is a principled version of paraphrase ensembling at training time, which should teach the student wording invariance.
- W6: deterministic validators (date parsers, arithmetic) make excellent labeling functions because they are high precision and abstain when not applicable.
- The label model outputs soft labels, which fit the Brier-plus-cross-entropy training recipe from the earlier report.
- Mac cost: label model training is seconds (small matrix factorization); the cost is running K prompted LFs over the unlabelled pool, which is batchable overnight on a Mac with a 1–4B model.

### Gaps
- No 2024–2026 benchmark found comparing prompted weak supervision against direct distillation from a single strong open model for typed decision primitives.

## 7. Decision theory (expected-utility thresholds, cost-sensitive decisions, value of information and escalation)

### Takeaway
Calibrated probabilities matter because they let the caller pick the action that minimizes expected cost: the Bayes-optimal yes/no threshold is c_FP / (c_FP + c_FN), not 0.5, and escalation to a bigger model or human is worth it when its expected reduction in loss exceeds its cost. Selective prediction and conformal risk control give statistical guarantees on the error rate of the answers that are not escalated.

### Cited Findings
- FrugalGPT cascades matched GPT-4 with up to 98% cost reduction (from the earlier report) — [arXiv 2305.05176](https://arxiv.org/abs/2305.05176)
- "Trust or Escalate" (ICLR 2025) sets escalation thresholds by fixed-sequence testing on a small calibration set, provably guaranteeing human agreement; a Mistral-7B first judge reached >80% agreement at almost 80% coverage (from the earlier report) — [arXiv 2407.18370](https://arxiv.org/abs/2407.18370)
- A 2026 cascade study named confidence-signal quality as the bottleneck; a cheap model with only three distinct confidence values was useless for routing (from the earlier report) — [arXiv 2604.19781](https://arxiv.org/html/2604.19781v1)
- CMU's JEV-as-a-Judge study: accepting q ≥ 0.9 and escalating the rest kept 99% of comparator accuracy at 57% of cost, but thresholds "do not always transfer" (from the earlier report) — [arXiv 2609.26550](https://arxiv.org/html/2609.26550v1)
- Selective classification with guaranteed risk — [Geifman & El-Yaniv, arXiv 1705.08500](https://arxiv.org/abs/1705.08500) (classic, abstract-level)
- Conformal prediction sets were studied as decision aids for human labelers (CHI 2024) — [ACM DL](https://dl.acm.org/doi/10.1145/3613904.3642446) (not fetched)

### Inferences
- A clone could accept optional `costs` (for example {false_yes: 5, false_no: 1, escalate: 0.3}) and return a recommended action (yes/no/escalate) alongside probabilities. The rule is: choose argmin over actions of expected cost; escalate if min(expected cost of yes, of no) > cost of escalation plus expected residual cost after escalation. This is arithmetic, not model work.
- Value of information: epistemic uncertainty (section 2) estimates how much a bigger model or human would change the answer; aleatoric uncertainty does not (a genuinely 50/50 case stays 50/50). Escalating on epistemic rather than on raw confidence should route more efficiently; this is an inference, not tested.
- W2: guarantees from Trust-or-Escalate and conformal risk control assume the calibration set resembles live traffic; adaptive conformal (section 1) is the fix when it drifts.
- The Score primitive benefits most: with a cost matrix over levels, the optimal reported level is the one minimizing expected cost, which differs from Jev's probability-weighted mean when costs are asymmetric.

### Gaps
- No study found that compares epistemic-based versus confidence-based escalation for LLM classifier cascades.
- Conformal risk control papers (beyond coverage) were not fetched in this pass.

