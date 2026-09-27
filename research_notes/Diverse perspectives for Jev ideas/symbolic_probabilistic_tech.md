# Symbolic, probabilistic and tabular technologies as alternatives or complements to a Jev-like model

Scope: non-transformer and hybrid ways to make typed, calibrated decisions. For each one: what it does, how mature it is, open-source tools, whether it runs on a MacBook M4 Pro (24 GB), and which Jev weakness it could fix when paired with a neural model. The Jev weaknesses are: (W1) no explanations, (W2) overconfident on new tasks, (W3) fooled by planted fake evidence, (W4) inconsistent across equivalent questions, (W5) weak at math and dates.

Background: Jev is probably a large pretrained decoder with a probability head. It scores each question separately against a shared `state` prefix, so sibling questions never see each other ([Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/), summarised in ./reports/Deepening Jev clone knowledge.md). Because each question is scored on its own, nothing in the design forces answers to agree across related questions. That gap is what most of the technologies below target.

Note on verification: this session used about 20 search and fetch calls. Several PDF fetches came back as vague summaries without numbers (SymbolLKG, "From Policy to Logic", "TabPFN beyond Tabular Data"). Those are cited only for what they are about, never for results. Licence and Mac facts that could not be confirmed this session are listed under Gaps and marked as unverified.

## Business rules and decision standards (DMN/FEEL, Drools, OpenRules, GoRules Zen, OPA/Rego, Cedar), and how an LLM could extract facts into them

### Takeaway
Rules engines are mature, permissively licensed, CPU-only and trivially Mac-friendly. Given typed inputs they give deterministic, fully auditable decisions, which fixes W1 (explanations), W4 (consistency) and W5 (math/dates, via FEEL date and number types). The weak link is the LLM step. In the best published test of LLMs writing DMN models from legal text, GPT-5.1 fully matched the gold model's outcomes in only 33% of cases. So the practical pattern is humans author (or LLM-draft and humans review) the rules once, and the LLM only extracts input facts at run time.

### Cited Findings
- DMN is an OMG standard for representing decision logic in a clear, structured, interpretable format, widely used in business process management to separate decision logic from process flows — [arXiv 2505.11701 DMN-Guided Prompting](https://arxiv.org/html/2505.11701v2)
- Drools (Apache KIE, incubating) supports DMN 1.5 and the FEEL expression language. DMN 1.5 shipped with Apache KIE 10.0.0 in December 2024, the first release made at Apache. Licence Apache-2.0 — [Apache KIE DMN](https://kie.apache.org/drools/dmn/); [Drools licence](https://github.com/apache/incubator-kie-drools/blob/main/LICENSE)
- GoRules ZEN Engine is a cross-platform business rules engine written in Rust, with bindings for Node.js, Python, Go, Java, Kotlin, .NET, iOS (Swift) and Android. It uses the JSON Decision Model (JDM) format for decision tables, graphs and policies. MIT-licensed, free for commercial use — [GoRules zen GitHub](https://github.com/gorules/zen); [GoRules open source](https://gorules.io/open-source)
- Cedar (AWS) is an open-source authorization policy language, Apache-2.0. It is formalised in Lean, and the Rust implementation is checked against the Lean model with differential random testing. The Cedar Symbolic Compiler is written in Lean, with correctness proofs — [Lean use case: Cedar](https://lean-lang.org/use-cases/cedar/); Cedar Analysis blog; [cedar-spec](https://github.com/cedar-policy/cedar-spec)
- Recent work turns natural-language agent instructions into policy-as-code, i.e. the "LLM writes the policy" direction — [arXiv 2606.26649 Autoformalization of Agent Instructions into Policy-as-Code](https://arxiv.org/pdf/2606.26649)
- LLM-to-DMN evaluation: GPT-5.1 (1-shot, temperature 0.1, JSON mode) generated DMN from 95 production decision models under the Dutch Environment and Planning Act (the models behind the Omgevingsloket portal), 1,900 generations in total. Macro agreement with gold outcomes was 51–53%. In the best run, 33% of models were fully equivalent and 50% were at least 90% equivalent. Giving the LLM input/output specifications improved similarity by 37–54% over baseline. 36% of models with high structural similarity still had low outcome equivalence. The authors conclude human review remains essential — [arXiv 2604.17153](https://arxiv.org/html/2604.17153v1)
- LLM + RAG DMN-table generation works, but hallucinations mean prompt engineering and dataset precision still need to improve — [Springer, AI-Based Efficient Automation of Decision Logic Representation](https://link.springer.com/chapter/10.1007/978-3-032-08614-3_19)
- An older comparison found a BERT-based extractor beat GPT-3 at pulling DMN Decision Requirements Diagrams out of text — [arXiv 2604.17153 related work](https://arxiv.org/html/2604.17153v1)
- DMN-Guided Prompting uses a DMN model to steer and constrain LLM behaviour, an alternative in which DMN shapes the prompt instead of executing the decision — [arXiv 2505.11701](https://arxiv.org/html/2505.11701v2)
- Benchmark and framework for LLMs modelling business-rule flows — [arXiv 2505.18542 Business as Rulesual](https://arxiv.org/pdf/2505.18542)

### Inferences
- Recommended pattern for a Jev-compatible product: the question type maps to a typed DMN/JDM input schema. The LLM (or Jev-style model) fills each input field and gives a probability for it. ZEN (MIT, Rust, Python bindings) evaluates the table. The trace of which rule fired is the explanation (W1). The 2604.17153 result, where I/O specs give +37–54%, supports forcing the LLM into a fixed typed schema instead of letting it write the logic.
- Date and number arithmetic is done in FEEL or the engine, never by the neural model, which addresses W5.
- Rules defend against planted evidence (W3) only if the rules require provenance, e.g. "fact must come from a signed source field". The engine cannot tell fake extracted facts from real ones.
- Rules engines are deterministic, so they produce no probabilities. Calibration has to come from propagating the extractor's field-level probabilities, either by Monte Carlo over the table or through a Bayesian network (next section).
- All of these run on CPU in milliseconds; 24 GB RAM is not a constraint.

### Gaps
- OPA/Rego licence and current version were not verified this session (training knowledge, unverified: Apache-2.0, a CNCF graduated project).
- OpenRules licensing was not verified (believed to be a commercial/open-core mix; check before relying on it).
- No published head-to-head found comparing "LLM extracts facts, DMN decides" against "LLM decides end to end" on accuracy or calibration. The papers found evaluate LLMs writing the rules, not filling them.

## Probabilistic graphical models and probabilistic programming (Bayesian networks, influence diagrams, noisy-OR, pgmpy, PyMC, NumPyro, Pyro, Stan, Gen)

### Takeaway
A Bayesian network over LLM-extracted factors gives probabilities that are coherent by construction across related questions (W4), explainable through evidence propagation (W1), and less overconfident (W2). BIRD (ICLR 2025 oral) is the key published result: about 30% better probability estimates than asking the LLM directly. LLMs on their own measurably break probability laws. Everything here runs on a Mac CPU. Apple-GPU JAX (for NumPyro/PyMC) is still experimental but not needed at this scale.

### Cited Findings
- BIRD (Bayesian Inference from Abduction and Deduction; ICLR 2025 oral) has an LLM propose relevant real-world factors (abduction), aligns a Bayesian network to those LLM-generated variables, then computes probabilities in a deduction step. It reports probability estimates 30% better than direct LLM baselines, and better downstream decisions. Code and datasets are public — [arXiv 2404.12494](https://arxiv.org/abs/2404.12494); [ICLR paper](https://proceedings.iclr.cc/paper_files/paper/2025/file/19452e14fe6e0a8ac00410f1eebcbded-Paper-Conference.pdf); [GitHub CogComp/BIRD](https://github.com/CogComp/BIRD)
- BIRD's premise: LLMs cannot produce convincing numerical probabilities directly, but they can generate neutral, comprehensive factors, and make fairly accurate coarse estimates once those factors are in context — [ICLR 2025 BIRD](https://cogcomp.seas.upenn.edu/papers/FZLR25.pdf)
- A 2026 follow-up, ANCHOR, builds abductive networks with hierarchical orchestration for reliable probability inference in LLMs — [arXiv 2605.10328](https://arxiv.org/pdf/2605.10328)
- When GPT-4 gives probabilities for logically related events, probability identities built from its answers systematically deviate from zero, i.e. it violates probability theory — [PLOS One, Probabilistic coherence... neural language models as epistemic agents](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0281372)
- Modern LLMs violate the martingale property, a necessary condition for Bayesian learning under exchangeable data — [arXiv 2605.06915 LLMs are not (consistently) Bayesian](https://arxiv.org/html/2605.06915v1)
- LLMs do well at mode identification and text bandits but struggle with conditional independence and coherence — [arXiv 2602.06286 Do LLMs Act Like Rational Agents?](https://arxiv.org/html/2602.06286v1)
- Neighbourhood consistency (checking answers on related probe questions) is proposed as a diagnostic for LLM truthfulness and confidence — [arXiv 2601.05905](https://arxiv.org/pdf/2601.05905)
- Apple GPU support for JAX (and so for NumPyro and PyMC's JAX samplers) goes through jax-metal, which is experimental; not all JAX functions work — [PyMC issue #7332](https://github.com/pymc-devs/pymc/issues/7332); [PyMC Discourse jax-metal](https://discourse.pymc.io/t/jax-metal-pm-sample-with-numpyro-on-m1-m2/14591); [Pyro forum](https://forum.pyro.ai/t/numpyro-support-for-apple-silicon-gpu/6171)
- PyMC can sample with the JAX-based NumPyro and BlackJAX NUTS samplers, or with Numba — [PyMC fast sampling](https://www.pymc.io/projects/examples/en/latest/samplers/fast_sampling_with_jax_and_numba.html)

### Inferences
- The best fit for Jev's weaknesses is a small hand-built or LLM-proposed Bayesian network per decision family, with noisy-OR CPTs for "any of these red flags implies X". Siblings Choice/Score/Noul questions become queries on one joint model, so P(A) + P(not A) = 1 and implication chains hold automatically (W4).
- Explanations come from evidence propagation: "P rose from 0.2 to 0.7 mainly because of factor F3", measurable as the most-influential-evidence or change in log-odds per observed node (W1).
- Planted-evidence defence (W3): give each extracted fact a latent "source reliable" parent node, so one unverified fact can only move the posterior a bounded amount. This is my own design, not found in the literature this session.
- Mac feasibility: exact inference on networks of tens to hundreds of nodes (pgmpy variable elimination) and small NUTS models run on CPU in milliseconds to seconds. The GPU is not needed.
- Influence diagrams (decision + utility nodes) would turn "probability" into "decision under utility", useful if the product answers "should we do X". No current tool review was done.

### Gaps
- pgmpy, Pyro, Stan and Gen licences and 2026 versions were not verified this session (training knowledge, unverified: pgmpy MIT, PyMC Apache-2.0, NumPyro and Pyro Apache-2.0, Stan BSD-3, Gen.jl Apache-2.0). Confirm before use.
- BIRD's exact datasets and its metric behind "30% better" were not extracted. Read the paper before quoting a metric name.
- No published result found on Bayesian-network aggregation specifically defending against adversarial or planted evidence.

## Logic and constraint solving (SAT/SMT/Z3, clingo ASP, Datalog/Soufflé, Prolog, ProbLog, MLNs, DeepProbLog, Scallop, Logic-LM, SatLM)

### Takeaway
LLM-to-solver pipelines give large gains on deductive and constraint puzzles. Logic-LM reports +39.2% over standard prompting and +18.4% over chain-of-thought. But they break down when the LLM cannot formalise loosely structured questions; SatLM on LogiQA scored below direct prompting. For Jev-style questions the solver works best as a checker and computer, for date arithmetic, constraint consistency and cross-question implications (W4, W5), not as the main decider. Probabilistic logic (ProbLog, Scallop) adds probabilities to the facts. All the tools are CPU-native and open source.

### Cited Findings
- Logic-LM: the LLM translates the problem into a symbolic form, a solver does the inference, and a self-refinement loop uses solver error messages. It reports +39.2% over standard prompting and +18.4% over chain-of-thought across ProofWriter, PrOntoQA, FOLIO, LogicalDeduction and AR-LSAT. On FOLIO with GPT-4: 78.92% vs 70.58% (CoT) and 69.11% (standard) — [arXiv 2305.12295](https://arxiv.org/abs/2305.12295); [EMNLP Findings 2023](https://aclanthology.org/2023.findings-emnlp.248/); [GitHub Logic-LLM](https://github.com/teacherpeterpan/Logic-LLM); [Emergent Mind summary](https://www.emergentmind.com/papers/2305.12295)
- SatLM (LLM writes a declarative spec for the Z3 solver) did slightly better than LINA on ProofWriter but scored 54.41% on LogiQA, below even direct methods, because the LLM cannot write working Z3 code for loosely formatted questions. Note this figure comes from a later comparison paper, not the SatLM paper itself — [arXiv 2410.21779](https://arxiv.org/pdf/2410.21779)
- A 2025 comparative study of neurosymbolic approaches to interpretable logical reasoning — [arXiv 2508.03366](https://arxiv.org/pdf/2508.03366)
- Research on whether LLMs can simulate solvers (logic code simulation) instead of calling them — [arXiv 2403.16097](https://arxiv.org/pdf/2403.16097)
- SymbolLKG (Aug 2026) builds a logical knowledge graph from text and checks reasoning chains with symbolic solvers (constraint and SAT/SMT). It claims gains over Logic-LM; exact numbers not extracted — [arXiv 2608.26836](https://arxiv.org/pdf/2608.26836)
- Scallop is a Datalog-based language with recursion, aggregation and negation, and discrete, probabilistic and differentiable reasoning built on provenance semirings. It integrates with Python and PyTorch (PLDI 2023) — [arXiv 2304.04812](https://arxiv.org/abs/2304.04812); [scallop-lang.org](https://www.scallop-lang.org/); [GitHub](https://github.com/scallop-lang/scallop)
- ProbLog (KU Leuven, De Raedt group) is Apache-2.0. DeepProbLog extends it with neural predicates, and DeepSeaProbLog adds continuous random variables — [ProbLog Wikipedia](https://en.wikipedia.org/wiki/ProbLog); [DeepProbLog GitHub](https://github.com/ML-KULeuven/deepproblog); [DeepSeaProbLog](https://github.com/ML-KULeuven/deepseaproblog); [arXiv 1907.08194](https://arxiv.org/pdf/1907.08194)
- plingo adds probabilistic reasoning to clingo ASP (Potassco) — [GitHub potassco/plingo](https://github.com/potassco/plingo)
- NeuPSL (neural probabilistic soft logic) is another neuro-symbolic option in the Markov-logic family — [arXiv 2205.14268](https://arxiv.org/pdf/2205.14268)
- A 2026 overview of the logic-programming landscape covers SWI-Prolog, Soufflé, clingo and others. Per this secondary source, Soufflé and clingo have commercial-friendly licences — [youngju.dev 2026 deep dive](https://www.youngju.dev/blog/culture/2026-05-16-modern-logic-programming-2026-swi-prolog-mercury-tau-souffle-clingo-asp-minikanren-flora-2-deep-dive.en)

### Inferences
- The best-fit use for Jev is consistency enforcement (W4). Write the logical relations between a question family's answers as constraints (A implies B; exactly one of the options; date(X) before date(Y)). Then either reject incoherent answer sets, or, with ProbLog or Scallop, compute the marginals of a coherent joint from the neural model's soft facts.
- For W5, the LLM extracts dates and quantities as typed literals and Z3 (Python `z3-solver`) or plain Python decides comparisons and intervals. Logic-LM's self-refinement loop on solver errors is a cheap robustness add-on.
- The SatLM/LogiQA failure is a warning that Jev's free-form text questions are closer to LogiQA than ProofWriter, so full autoformalisation of every question would likely hurt. Only formalise the parts that are clearly structured.
- Mac: Z3, clingo, SWI-Prolog, Soufflé, ProbLog and Scallop are CPU tools with macOS builds or pip wheels; no GPU needed.

### Gaps
- Z3 licence (believed MIT), clingo licence (believed MIT) and Soufflé licence (believed UPL-1.0) were not confirmed from primary sources this session.
- The SatLM paper's own headline numbers were not fetched; only a third-party comparison figure is cited.
- No 2025–2026 result found that applies Logic-LM-style pipelines to probability-output tasks, as opposed to categorical answers.
- Markov logic network tooling (Alchemy, Tuffy) maturity in 2026 was not checked; it is likely dormant.

## Tabular and prior-fitted networks (TabPFN v2 to 3.5, CatBoost/LightGBM with calibration) over extracted features

### Takeaway
TabPFN is now at v3.5 (up to 1M rows and 20k features), runs on Apple Silicon via MPS, and in independent studies gives among the best-calibrated probabilities. But its weights for v2.5 and later are non-commercial, so a commercial product needs the Enterprise licence or the older TabPFN-2 (Prior Labs licence with attribution). The natural hybrid is "LLM extracts typed features, then TabPFN or calibrated CatBoost gives the calibrated probability". That fixes W2 when labelled past decisions exist, and gives feature-level explanations (W1).

### Cited Findings
- The TabPFN repository supports v2.5, 2.6, 3, 3.5 and 3.5-Fast; 3.5 is the default. TabPFN-3.5 handles up to 1,000,000 rows and 20,000 features. Code is Apache-2.0. Weights for 3.5, 3, 2.6 and 2.5 are under non-commercial licences, TabPFN-2 is under the Prior Labs License with attribution, and commercial use goes through the Enterprise Edition (which also adds Fast Inference Mode). GPU support for Apple Silicon is included automatically (PyTorch 2.13+ recommended), with a `TABPFN_MPS_MEMORY_FRACTION` setting (default 0.7) to avoid macOS crashes — [GitHub PriorLabs/TabPFN](https://github.com/PriorLabs/TabPFN); [PyPI tabpfn](https://pypi.org/project/tabpfn/)
- The TabPFN-2.5 licence allows research, testing and internal benchmarking, but not commercial or production use of the model, its derivatives or its outputs. Per the TabPFN-2.5 paper, MPS and CPU "are only suitable for small datasets" — [arXiv 2511.08667](https://arxiv.org/html/2511.08667v1); [HF Prior-Labs/tabpfn_2_5](https://huggingface.co/Prior-Labs/tabpfn_2_5)
- Papers: Nature 2025, "Accurate predictions on small data with a tabular foundation model" (Hollmann et al.); TabPFN-2.5 arXiv 2511.08667; TabPFN-3 arXiv 2605.13986; TabPFN-3.5 arXiv 2609.17895 — [GitHub PriorLabs/TabPFN](https://github.com/PriorLabs/TabPFN); [Nature](https://www.nature.com/articles/s41586-024-08328-6)
- TabPFN-2.5 beats any other model in a single forward pass on the TabArena-lite classification subset. It is strong up to 50,000 samples and 2,000 features, and is compared against XGBoost, CatBoost and LightGBM, both default and tuned for one hour — [arXiv 2511.08667](https://arxiv.org/html/2511.08667v1)
- Independent calibration evidence (one study, childhood-anaemia prediction under cross-country shift): TabPFN had the lowest mean Brier score (0.203) and ECE (0.042). XGBoost was next (0.207 / 0.048), then logistic regression (0.212 / 0.052), with LightGBM the most miscalibrated (0.213 / 0.069) — [arXiv 2605.26589](https://arxiv.org/pdf/2605.26589)
- TabPFN has also been tested on multimodal and LLM embeddings as input features, for both calibration and accuracy; numbers not extracted — [arXiv 2607.11007](https://arxiv.org/pdf/2607.11007)
- TabPFN has been used for robust calibration in NIR chemical sensing — [arXiv 2605.21544](https://arxiv.org/pdf/2605.21544)
- An earlier practitioner benchmark found TabPFN v2 struggled past about 10,000 rows because of memory — [Medium, HumbleBeeAI](https://medium.com/@humblebeeai-team/benchmarking-tabpfn-v2-against-xgboost-and-catboost-on-kaggle-datasets-7e199dfd9f77)

### Inferences
- Pattern: for each decision family, define a feature schema. The LLM fills it, including per-field confidence and "source present" flags. Historical labelled decisions form the in-context training set. TabPFN predicts in one pass with no training loop, which suits a "new task with 50–5,000 labelled examples" setting where Jev is overconfident (W2).
- TabPFN needs labelled examples per task. For true zero-shot questions it does not help; the BN/BIRD route does.
- Licence decision: for a commercial product, either license Prior Labs Enterprise, use TabPFN-2 with attribution (check the terms), or use CatBoost/LightGBM plus post-hoc calibration (isotonic or temperature scaling). LightGBM's weaker raw calibration in the anaemia study shows that post-hoc calibration is not optional.
- On an M4 Pro with 24 GB, TabPFN on MPS is fine for thousands of rows. Very large contexts would need CPU fallback or the cloud API.
- Feature-importance explanations (SHAP on CatBoost, or TabPFN's interpretability extensions) cover W1 at the feature level.

### Gaps
- TabPFN-3 and 3.5 headline benchmark numbers and their calibration metrics were not extracted (the arXiv 2609.17895 paper is very recent).
- The exact commercial terms of the TabPFN-2 Prior Labs licence were not checked.
- Specific results from the "TabPFN beyond tabular / LLM embeddings" paper were not retrievable; the fetch returned no numbers.
- CatBoost and LightGBM licences were not verified this session (believed Apache-2.0 and MIT; both have native arm64 macOS wheels).

## Knowledge graphs and case bases of past decisions and entities, for consistency and provenance

### Takeaway
Little primary evidence was found specifically on KGs or case bases as consistency layers for LLM decision APIs. The closest published work is logical-KG plus solver verification (SymbolLKG, 2026) and neighbourhood-consistency checking. As a design, a store of past decisions (with inputs, extracted facts, rules fired and outcomes) is what enables precedent-consistency checks (W4), provenance (W1, W3) and TabPFN's in-context sets.

### Cited Findings
- SymbolLKG pulls predicates and rules out of text into a logical knowledge graph, then checks reasoning chains with symbolic solvers for verifiability — [arXiv 2608.26836](https://arxiv.org/pdf/2608.26836)
- Neighbourhood consistency (querying semantically related probes) is used to diagnose whether an LLM's confidence is real — [arXiv 2601.05905](https://arxiv.org/pdf/2601.05905)
- Datalog engines such as Scallop support recursion and aggregation over relational facts, which is the natural query layer for a decision or entity graph — [Scallop arXiv 2304.04812](https://arxiv.org/abs/2304.04812)
- Rankers trained with self-training on auto-generated texts can gradually reach a probabilistically coherent belief system aligned with logical constraints. This suggests that storing and reusing past judgments can enforce coherence — [PLOS One](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0281372)

### Inferences
- Minimum viable version: an append-only SQLite (or DuckDB) table of (question_hash, canonical question form, extracted typed facts with source spans, decision, probability, model version). For a new query, retrieve near-duplicate past cases (embeddings plus exact typed-fact match) and flag disagreements. This is a cheap, direct attack on W4, and a regression suite in its own right.
- Storing source spans for each fact is what makes planted-evidence detection possible (W3): a fact with no span in a trusted field, or contradicting a KG entity attribute, gets down-weighted.
- A full graph database is probably unnecessary; relational tables plus Datalog or SQL recursive queries cover it on a Mac.

### Gaps
- No published benchmark found that measures consistency gains from a precedent or case-base layer on LLM probability outputs.
- Case-based reasoning (CBR) literature for LLMs (e.g. "CBR-RAG") was not searched this session.

## Concrete hybrid patterns ("LLM extracts typed facts, symbolic engine decides, probability model aggregates") with published results

### Takeaway
The pattern has solid published support in pieces, but no single end-to-end paper was found. BIRD (LLM factors into a Bayesian network, about 30% better probabilities), Logic-LM (LLM to solver, +18–39% on logic benchmarks), and the DMN generation study (I/O-typed schemas help, but full equivalence is only 33%) each validate one stage. Across them the evidence consistently says: let the LLM do extraction and factor proposal, let symbolic or probabilistic machinery do combination and arithmetic, and keep humans in the loop when the LLM writes rules.

### Cited Findings
- LLM proposes factors, a Bayesian network is fitted, and probability is derived: about 30% better probability estimates than direct LLM output, and better decisions — [BIRD, ICLR 2025](https://arxiv.org/abs/2404.12494)
- LLM formalises, the solver infers, and solver errors drive refinement: +39.2% vs standard prompting and +18.4% vs CoT across five logic datasets — [Logic-LM](https://arxiv.org/abs/2305.12295)
- The limit of LLM-to-Z3 formalisation: on loosely formatted LogiQA, SatLM scored 54.41%, below direct prompting — [arXiv 2410.21779](https://arxiv.org/pdf/2410.21779)
- LLM writes DMN from legal text: typed I/O specs gave +37–54% similarity; 33% full outcome equivalence in the best run; human review is required — [arXiv 2604.17153](https://arxiv.org/html/2604.17153v1)
- Policy-to-logic conversion for coverage assessment claims better efficiency (no repeated LLM calls) and interpretability. Quantitative results were not retrievable — [arXiv 2601.01266](https://arxiv.org/pdf/2601.01266)
- Autoformalising agent instructions into policy-as-code (Cedar-style) — [arXiv 2606.26649](https://arxiv.org/pdf/2606.26649)
- TabPFN as a one-pass calibrated classifier over features, with the best ECE and Brier in an independent study — [arXiv 2605.26589](https://arxiv.org/pdf/2605.26589)

### Inferences
- Proposed Jev-complement pipeline, which runs fully on an M4 Pro:
  1. A local LLM (Path A/B from the background report) extracts a typed fact record per question family, with source spans and per-field probabilities. This is the only neural step.
  2. A validator (JSON schema plus source-span check) rejects facts without provenance (W3).
  3. ZEN or Drools DMN evaluates deterministic business rules and FEEL date/number logic (W1, W5).
  4. A small Bayesian network (pgmpy) or a ProbLog/Scallop program combines the uncertain facts into coherent joint probabilities for all sibling Choice/Score/Noul questions (W4). Where labelled history exists, TabPFN or calibrated CatBoost replaces or blends with it (W2).
  5. A case-base table logs everything, for precedent checks and the evaluation harness.
- The explanation (W1) is the concatenation of extracted spans, the rules fired and the largest evidence contributions to the posterior. This is the "evidence and explanations" gap the background report names as a market opening.
- Main risk: when extraction errors are correlated (the same LLM misreads the document), aggregating them does not fix them. Calibration of the extractor's field probabilities is still needed. TabPFN or isotonic calibration on held-out labelled extractions is the obvious fix.

### Gaps
- No published end-to-end system combining all three stages (extract, then rules, then probabilistic aggregation) with calibration metrics was found in this session.
- No published head-to-head found between a hybrid of this kind and a large single-pass calibrated model like Jev on the same probability-question benchmark. That comparison would have to be built in the project's own harness.
