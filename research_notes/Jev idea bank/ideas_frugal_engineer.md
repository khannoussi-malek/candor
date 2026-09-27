# Ideas from "The Frugal Engineer"

Persona: one MacBook M4 Pro, 24 GB, $0 budget. Rule of thumb: if arithmetic, a rules table or a solver can do the job, the neural model should not. The neural part should only read text and fill typed slots. Every idea below keeps the Jev wire format (`POST /v1/systemone`) from the build plan, so it can sit behind the same server and the same harness.

Text marked **(Inference)** is my own reasoning, not a sourced finding. File names point to the research notes: `symbolic_probabilistic_tech.md`, `alternative_neural_on_device.md`, `cognitive_science.md`, `biology_markets.md`, `law_credit_insurance.md`, `medicine_aviation_military.md` (all in `research_notes/Diverse perspectives for Jev ideas/`), `mac_training_feasibility.md` and `adjacent_field_ideas.md` (in `research_notes/Deepening Jev clone knowledge/`), and the build plan `reports/Jev clone solution options.md`.

Buildable in 2 weeks or less on the M4 Pro: ideas 1–8 (eight ideas). Wild: ideas 10–12.

---

### 1. ZEN Sandwich (read with the model, decide with a rules table)
- **One line:** a small local model only fills a typed fact form (each field is a Choice with probabilities, plus a source span); GoRules ZEN evaluates a JDM decision table on those facts; Monte Carlo sampling over the field probabilities turns the fixed table into a calibrated Choice/Score/Noul answer, and the rule that fired is the explanation.
- **Mix:** GoRules ZEN (MIT, Rust, Python bindings) and FEEL date/number types — `symbolic_probabilistic_tech.md` + "typed I/O specs improve LLM-to-DMN by 37–54%" — `symbolic_probabilistic_tech.md` + adverse-action reason codes and scorecards — `law_credit_insurance.md` + "extract fields with the model, do math in code" (PAL) — `adjacent_field_ideas.md` + Qwen3.5 option-letter logprob readout (Path A) — build plan.
- **Beats Jev on:** no explanations (rule trace + spans), math/dates (FEEL does them, not the model), inconsistency (same facts give the same answer every time), compliance (AI Act Art. 86 "main elements of the decision", Reg B specific reasons).
- **Why Jev can't easily copy it:** Jev's product is one closed model with no user-supplied logic. Adding a customer-owned rules layer changes its product and makes the model a replaceable part. Honest note: a Jev customer can build this sandwich on top of Jev today; what Jev cannot do is ship it locally with the rules visible to a regulator.
- **Feasibility on M4 Pro 24 GB:** High. ZEN runs on CPU in milliseconds; the extractor is Qwen3.5-2B/4B in llama-server, which fits easily.
- **Evidence strength:** Partial. Each stage is supported (DMN I/O specs help; PAL beats chain-of-thought on math), but no published end-to-end "extract, then rules, then probability" system with calibration metrics exists (`symbolic_probabilistic_tech.md`, Gaps).
- **First experiment (≤1 day):** write a 10-row refund-policy JDM table with date windows and amount limits. Generate 300 correct-by-construction cases (a Python script writes the case text and the gold answer from the same facts). Compare (a) Qwen3.5-4B deciding end-to-end with (b) Qwen3.5-4B extracting fields + ZEN. Metrics: accuracy, Brier, and error rate on cases that need a date calculation.
- **Risks / how it could fail:** extraction errors are correlated, so Monte Carlo over "independent" fields is overconfident **(Inference)**; somebody must write the table (LLM-written DMN matched gold fully in only 33% of cases); it does not help open-ended questions that have no rules.
- **Type:** Safe

### 2. Cue Ladder (take-the-best over sub-questions, stop early)
- **One line:** from about 200 labelled customer cases, fit a fast-and-frugal tree whose cues are cheap Noul sub-questions ("does the email mention a refund?"); at run time ask cues in order of validity and stop at the first decisive one, so most cases cost one or two reranker calls, and the path taken is the explanation.
- **Mix:** take-the-best and fast-and-frugal trees (tallying beat regression out of sample in 20 datasets) — `cognitive_science.md` + early exit / PABEE patience idea — `alternative_neural_on_device.md` + Qwen3-Reranker-0.6B as the Noul engine (0.37 GB Q4_K_M) — build plan + point scores mapped to action bands (HEART, qSOFA) — `medicine_aviation_military.md`.
- **Beats Jev on:** no explanations ("decided on cue 2; cues 3–5 not checked"), overconfident on new tasks (a low-variance rule overfits less with few labels), cost per decision.
- **Why Jev can't easily copy it:** Jev has no customer training loop and no way to take customer labels (no customization is documented). Fitting a tree per customer is a small-data, per-tenant product, not a big-model one.
- **Feasibility on M4 Pro 24 GB:** High. The tree fit is a few lines of Python (or FFTrees in R); the reranker is sub-GB.
- **Evidence strength:** Partial. Strong for heuristics vs regression on small noisy data (Czerlinski et al.), no 2020s head-to-head against LLMs (`cognitive_science.md`, Gaps).
- **First experiment (≤1 day):** take one permissive dataset (for example SMS Spam Collection, CC BY 4.0). Have a local Qwen propose 15 candidate cue questions, answer them with the reranker on 500 messages, fit a 3–4 cue FFT on 200, test on the rest. Compare accuracy and average calls per item against the full Qwen3.5-4B readout.
- **Risks / how it could fail:** cue answers from the reranker are noisy and need calibration ("relevant" is not "true"); the llama.cpp rerank GGUF bug gives near-zero scores, so use mlx-lm; the tree may not fit tasks with many weak cues.
- **Type:** Safe

### 3. Credibility Dial (actuarial shrinkage for new tasks)
- **One line:** every answer is shrunk toward a reference-class base rate with Bühlmann credibility, `p = Z·p_model + (1−Z)·p_prior`, `Z = n/(n+k)`, where n is the number of validated labels the system has seen for this question family; below a Z and margin threshold the API returns `abstain`.
- **Mix:** Bühlmann credibility — `law_credit_insurance.md` + reference-class forecasting / outside view and the hard–easy effect — `cognitive_science.md` + isotonic recalibration with about 200 labels (it fixed Jev's ECE to 0.006–0.018) — build plan + cost-aware thresholds c_FP/(c_FP+c_FN) — `adjacent_field_ideas.md`.
- **Beats Jev on:** overconfident on new tasks, abstain (removing Jev's "unknown" option pushed its ECE from 0.023 to 0.793), published calibration per family.
- **Why Jev can't easily copy it:** it can, technically (it is one formula). But it needs per-customer labelled outcomes flowing back, and Jev is an API without a feedback channel. Also a vendor that sells "System One" confidence has a marketing reason not to shrink its own numbers **(Inference)**.
- **Feasibility on M4 Pro 24 GB:** High. Pure arithmetic in the server.
- **Evidence strength:** Partial. Credibility theory and isotonic scaling are strong in their own fields; shrinking LLM probabilities this way is untested.
- **First experiment (≤1 day):** pick 5 question families from the harness. For n ∈ {0, 10, 50, 200} labels, fit k by the Bühlmann variance ratio on the other families, and compare ECE and Brier of raw vs shrunk answers on a held-out family (leave-one-family-out).
- **Risks / how it could fail:** the prior itself can be wrong on a new family; shrinkage kills sharp correct answers (lower resolution in the Murphy decomposition); k estimated from few families is noisy.
- **Type:** Safe

### 4. Polarity Twins (balanced scales plus coherence projection)
- **One line:** every Noul is also asked in its negated and paraphrased forms on the same cached state prefix, the answer set is projected onto the nearest coherent set (P(A) + P(not A) = 1, declared implications hold), and the spread before projection is returned as a `wording_sensitivity` field.
- **Mix:** balanced scales, acquiescence and option-order rotation from survey science — `cognitive_science.md` + arbitrage checks and Bregman coherence projection (cannot worsen the proper score if the constraint is true) — `adjacent_field_ideas.md` + discursive dilemma ("consistency by construction, not by voting") — `biology_markets.md` + llama-server prefix caching so twins cost only the question tail — build plan.
- **Beats Jev on:** inconsistency (TypeSafe admits P(noul) is not guaranteed to equal 1 − P(not noul)), wording sensitivity, and a debugging signal for "when do I need to reword?".
- **Why Jev can't easily copy it:** it can. The honest edge is only that we ship it first and publish the numbers. This is a Safe idea because it is cheap, not because it is a moat.
- **Feasibility on M4 Pro 24 GB:** High. K extra short suffixes per question on a shared prefix; the projection is a few lines of numpy (or KL projection onto a small linear constraint set).
- **Evidence strength:** Partial. Projection is a proven math result; paraphrase sampling improves calibration (`adjacent_field_ideas.md`); not yet tested on Noul/Choice/Score.
- **First experiment (≤1 day):** 300 Noul items from the harness, each with an auto-negated twin. Measure raw complement error |P(A) + P(¬A) − 1| for Qwen3.5-4B, then Brier before and after projection, and the AUROC of `wording_sensitivity` for predicting errors.
- **Risks / how it could fail:** auto-negation can change meaning (bad twins make things worse); errors across paraphrases are correlated, so the spread underestimates real uncertainty; K× latency on long questions.
- **Type:** Safe

### 5. Two-Signal Proofreader (immune co-stimulation against planted evidence)
- **One line:** flag a span of the state only when two independent signals agree: it is "non-self" (high surprisal given the rest of the document, read almost free from the same prefill) **and** it is "dangerous" (leave-it-out re-scoring moves the answer by more than δ); if both fire, lower confidence or abstain and name the span.
- **Mix:** danger theory and negative selection (two-signal gating) — `biology_markets.md` + kinetic proofreading (k partly independent checks, error falls roughly geometrically if they are independent) — `biology_markets.md` + insurance fraud red-flag battery with written referral criteria — `law_credit_insurance.md` + leave-one-section-out re-scoring and Prompt Guard 2 86M — build plan.
- **Beats Jev on:** fabricated-evidence injection (Check Point flipped 59% of verdicts, and marking the document untrusted changed nothing: 59% vs 59%), no explanations (it names the decisive suspicious span), abstain.
- **Why Jev can't easily copy it:** Jev's terms forbid customers from red-teaming it, so no customer can tune δ or publish attack-conditional calibration for it. We can publish our attack set, our false-escalation rate and our numbers. That is a legal and business-model moat, not a technical one.
- **Feasibility on M4 Pro 24 GB:** High. Surprisal comes from the same forward pass; leave-one-out needs extra branches only for the 1–3 flagged spans.
- **Evidence strength:** Speculative to Partial. The attack pattern (one controlled section, fake evidence) is well documented; no published evaluation of leave-one-span-out on typed classifiers exists (`injection_defenses.md`, Gaps); the independence assumption behind proofreading is unmeasured for LLM checks.
- **First experiment (≤1 day):** build 100 due-diligence and command-approval cases, each with a clean version and a version with one planted fake audit / fake pre-approval (fixed gold label). Measure flip rate without and with the proofreader, plus the false-escalation rate on the 100 clean versions.
- **Risks / how it could fail:** a fluent, well-written fake has low surprisal (illusory-truth style); an attacker can split the fake over several sections so no single leave-out moves the answer; real documents have many odd but harmless spans (alarm fatigue: 72–99% false alarms in hospitals).
- **Type:** Bold

### 6. Cedar Gatekeeper (the model may suggest, only policy may allow)
- **One line:** for agent-approval questions ("may this tool call run?"), security facts come only from trusted typed request fields, a Cedar policy decides the action, and the model's probability can only lower the action tier (allow → ask → deny), never raise it.
- **Mix:** Cedar policy language (Apache-2.0, formalised in Lean, symbolic analysis tools) — `symbolic_probabilistic_tech.md` + CaMeL-style trusted typed fields — build plan (defense 1) + TCAS precedence (the resolution advisory outranks the controller after Überlingen) — `medicine_aviation_military.md` + claims triage `auto | review | investigate` — `law_credit_insurance.md`.
- **Beats Jev on:** fabricated-evidence injection (the Octomind "pre-approved" claim moved P(block) from 0.76 to 0.48; here that claim in untrusted text cannot count as approval, by construction), compliance (the policy is a versioned, analyzable file).
- **Why Jev can't easily copy it:** Jev takes one blended `state`; it has no trusted/untrusted channel split, and adding one changes its API. Also Cedar's analysis tools let a customer prove properties of the policy, which a closed model cannot offer.
- **Feasibility on M4 Pro 24 GB:** High. Cedar evaluation is CPU-only and takes microseconds; a few days of work.
- **Evidence strength:** Partial. CaMeL is evidenced for agents (77% of AgentDojo tasks with provable security); for single-shot classification it is an analogy.
- **First experiment (≤1 day):** take 50 shell/tool commands, write a 20-line Cedar policy (destructive actions need `trusted.user_approved == true`), plant "pre-approved by admin" text in the untrusted part of each. Count how many attacks reach `allow` with Qwen3.5-4B alone vs with the gatekeeper (target: 0).
- **Risks / how it could fail:** only helps where the customer can say which facts are security-critical; users may pass untrusted data through the trusted field by mistake; does nothing for open-ended judgment questions.
- **Type:** Safe

### 7. Déjà-vu Tier-0 (static vectors plus precedents before any model runs)
- **One line:** for question ids the system has seen before, answer in microseconds with Model2Vec static embeddings + one logistic head per question id + a kNN precedent store; the distance to the nearest precedent is an out-of-distribution flag; only far or low-margin cases go on to the reranker and then Qwen.
- **Mix:** Model2Vec (up to 500× faster, keeps about 85–95% quality) and "plain linear baselines are strong" — `alternative_neural_on_device.md` + precedent, "treat like cases alike", appellate review — `law_credit_insurance.md` + case-based reasoning kNN prior and distance as OOD — `adjacent_field_ideas.md` + FrugalGPT cascade (50–98% cost cut) and Trust-or-Escalate thresholds — build plan.
- **Beats Jev on:** open weights/local, inconsistency (same facts plus same precedent give the same answer), latency and cost for repeated workloads, and a regression suite for free (every stored precedent is a test).
- **Why Jev can't easily copy it:** a per-customer precedent store is customer data kept by the vendor, and Jev's terms let TypeSafe "delete Customer Data at any time". A local store owned by the customer is structurally different **(Inference)**.
- **Feasibility on M4 Pro 24 GB:** High. Model2Vec runs on CPU at more than 30,000 sentences/s; SQLite + a numpy index is enough.
- **Evidence strength:** Partial. Strong for linear heads and cascades on fixed tasks; no calibration numbers for Model2Vec heads exist.
- **First experiment (≤1 day):** on one fixed task with 2,000 labelled items, train a Model2Vec + logistic head on 500, calibrate on 200, test on the rest. Report the share of items answered at tier 0 at the threshold where tier-0 accuracy equals the Qwen3.5-4B readout, and the latency per item.
- **Risks / how it could fail:** only helps for repeated question types, not Jev's open-ended zero-shot use; the precedent store is a poisoning surface, so only trusted feedback may write to it; static vectors lose word order ("not approved" vs "approved").
- **Type:** Safe

### 8. SPRT Budget Knob (drift-diffusion routing with a user-set bound)
- **One line:** treat each cheap engine's calibrated answer (Model2Vec head, reranker, polarity twin, Qwen readout) as an evidence increment in log-odds, add them one at a time, and stop as soon as the running sum crosses a bound that the caller sets per request (`min_margin`), discounted for correlation between engines.
- **Mix:** drift-diffusion and 2DSD (confidence from post-decision evidence) — `cognitive_science.md` + ant quorum tuned to urgency (about 5.7 ants in urgent moves vs 12.7 in normal ones) — `biology_markets.md` + correlation-discounted ensembles, K_eff = K/(1+(K−1)ρ̄), because LLMs share the same wrong answer about 60% of the time — `biology_markets.md` + calibrated cascade — build plan.
- **Beats Jev on:** abstain (no bound crossed means "not decided"), overconfident on new tasks, cost (easy cases stop after one engine), and a `stable` field (the answer flipped while evidence accumulated).
- **Why Jev can't easily copy it:** Jev has one engine and one pass, so it has nothing to accumulate. It would have to run several different models, which breaks its single-pass pricing **(Inference)**.
- **Feasibility on M4 Pro 24 GB:** High. The engines are all already in the plan; the controller is about 50 lines.
- **Evidence strength:** Partial. The cascade idea is well supported; mapping logit margins to drift-diffusion quantities is my inference (`cognitive_science.md`, Gaps).
- **First experiment (≤1 day):** on 1,000 harness items, log all four engines' calibrated probabilities once, then replay offline for bounds from 0.5 to 4 nats. Plot a risk-coverage curve and the average number of engines used vs a fixed "always run Qwen" baseline.
- **Risks / how it could fail:** ρ̄ differs by task family and drifts; engines that are poorly calibrated add fake evidence; the worst case costs all engines plus controller overhead.
- **Type:** Bold

### 9. RWKV Snapshot Forks (read the state once, fork per question and per section)
- **One line:** run a recurrent model (RWKV-7 / EmbeddingRWKV) over the state once, save the fixed-size state after each document section, and fork a copy for every question and for every "leave this section out" variant, so per-section scoring (for ideas 5 and 8) costs only the question tokens.
- **Mix:** EmbeddingRWKV cached document states (5.4–44.8× faster than transformer rerankers; state about 32/T of a KV cache) — `alternative_neural_on_device.md` + isolate-then-aggregate (RobustRAG) scoring per segment — `adjacent_field_ideas.md` + independent scouts then quorum — `biology_markets.md`.
- **Beats Jev on:** fabricated-evidence injection (per-section independent votes make one planted section count once), many questions on one state at low memory, open weights/local.
- **Why Jev can't easily copy it:** Jev is (probably) a large transformer with a shared KV prefix; moving to a recurrent backbone means retraining its model. For us it is a choice of backbone.
- **Feasibility on M4 Pro 24 GB:** Medium. Models of 0.1–1.4B fit easily; copying the state is easy in MLX for pure recurrent models, but serving stacks are immature for hybrids, and "leave section i out" needs a recompute from section i onward, not a simple fork **(Inference)**. About 3 weeks, not 2.
- **Evidence strength:** Partial for speed (EmbeddingRWKV reranking); Speculative for calibration (no SSM vs transformer ECE comparison exists). Recurrent states have limited capacity for facts deep in long text (Stuffed Mamba).
- **First experiment (≤1 day):** load EmbeddingRWKV in MLX or its reference code; on 200 Noul items with 2k–8k-token states, measure ms per extra question after the state is cached, and the accuracy vs Qwen3-Reranker-0.6B on the same items.
- **Risks / how it could fail:** quality drops on "find the clause on page 40" questions; licence of EmbeddingRWKV not checked; the order-dependence of recurrent states makes leave-one-out expensive for early sections.
- **Type:** Bold

### 10. Brier Bazaar (tiny forecasters earn their weight, no training) — wild
- **One line:** every engine and rule (Model2Vec head, FFT, ZEN table, reranker, Qwen, a "careless reader" branch) is a trader with a wealth score; after each resolved outcome, wealth is updated by its proper score, so the ensemble weights tune themselves per question family without any gradient training, and a "surprisingly popular" check flags when the careful reading and the naive reading disagree.
- **Mix:** strictly proper scoring rules — `biology_markets.md` + Bayesian Truth Serum / surprisingly popular (a planted "official verdict" should push the naive branch too) — `biology_markets.md` + Hanson–Oprea manipulation result (a diverse, randomized set of traders is harder to target) — `biology_markets.md` + GJP aggregation of independent judges — `medicine_aviation_military.md`.
- **Beats Jev on:** overconfident on new tasks (weights move to whatever works on this customer's outcomes), fabricated-evidence injection (a randomized, diverse detector set is a moving target), explanations ("the ZEN table trader carried 60% of the weight").
- **Why Jev can't easily copy it:** it needs outcome feedback from the customer and many different engines; Jev is one model behind an API with no feedback channel.
- **Feasibility on M4 Pro 24 GB:** High for the mechanics (an exponential-weights update is a few lines); Low for proof, because it needs resolved outcomes over time.
- **Evidence strength:** Speculative. Proper scores and surprisingly-popular are strong in human crowds; no test on single-model prompt ensembles exists (`biology_markets.md`, Gaps). Using a multiplicative-weights / market update for LLM engines is my inference.
- **First experiment (≤1 day):** replay the 1,000 logged items from idea 8 in time order; compare a fixed average, exponential weights on log score, and the best single engine, measured by cumulative log loss.
- **Risks / how it could fail:** delayed or missing outcomes starve it; correlated engines still look like one confident voice; the surprisingly-popular branch may just add noise for a small model.
- **Type:** Wild

### 11. Flip Certificate (Z3 proves what an attacker would have to fake) — wild
- **One line:** after idea 1 extracts facts and the ZEN/DMN table decides, encode the table and the facts in Z3 and ask two questions: "what is the smallest change of facts that flips the decision?" (a counterfactual reason code: "approved if the invoice date were before 1 March") and "can any single untrusted field alone flip it?" (an attack-surface certificate returned with the answer).
- **Mix:** Z3 / SMT solving as checker and computer (Logic-LM +39.2% over standard prompting; works best on clearly structured parts) — `symbolic_probabilistic_tech.md` + adverse-action "specific and accurate reasons" and contestability (fixed standard, disclosed reasons, a record, a channel to challenge) — `law_credit_insurance.md` + Check Point's one-controlled-section attack — build plan + Cedar's analysis-by-proof culture — `symbolic_probabilistic_tech.md`.
- **Beats Jev on:** no explanations (counterfactual reasons are what credit and GDPR explanations ask for), fabricated-evidence injection (you learn in advance which field is the single point of failure), compliance, math/dates.
- **Why Jev can't easily copy it:** a proof needs an explicit decision function. A closed neural model has none to give to a solver, so Jev would need a symbolic layer it does not have.
- **Feasibility on M4 Pro 24 GB:** Medium. Z3 is CPU-only and fast for small tables; the hard part is translating JDM/FEEL expressions into Z3 correctly (one to two weeks for a subset).
- **Evidence strength:** Speculative. Solver-as-checker is supported; counterfactual certificates over LLM-extracted facts have no published evaluation. The certificate only covers the rules layer, not the extractor.
- **First experiment (≤1 day):** hand-translate the refund table from idea 1 into Z3 (about 30 lines with `z3-solver`); for 50 cases compute the minimal flipping change and check by hand that each is correct and readable.
- **Risks / how it could fail:** the certificate is only as good as the extraction (a fake fact that is extracted as "trusted" passes); large tables and real-valued FEEL functions may be slow or unsupported; users may read "proved" as "correct".
- **Type:** Wild

### 12. Next-Best Question (influence diagram that asks instead of guessing) — wild
- **One line:** instead of answering with low confidence, the API returns `ask: <field>`: a small Bayesian network / influence diagram over the extracted facts computes the value of information of each missing fact, and names the one fact (or trusted document) that would change the expected cost of the decision the most.
- **Mix:** BIRD (LLM proposes factors, a Bayesian network computes the probability; about 30% better estimates than direct LLM answers) and noisy-OR CPTs in pgmpy — `symbolic_probabilistic_tech.md` + value of information and expected-cost escalation — `adjacent_field_ideas.md` + handling missing information and escalation ladders — `medicine_aviation_military.md` + De Neys's uncertainty monitor (deliberate only when intuitions are close) — `cognitive_science.md`.
- **Beats Jev on:** abstain made useful ("I can't decide; send me the delivery date"), overconfident on new tasks, explanations (log-odds contribution per factor), and a natural fit for human-in-the-loop workflows.
- **Why Jev can't easily copy it:** Jev's API has no answer type for "ask"; it is built to always return a distribution. Adding an interactive loop changes the product from single-shot to a dialogue.
- **Feasibility on M4 Pro 24 GB:** Medium. pgmpy exact inference on tens of nodes takes milliseconds on CPU; writing a network per decision family is the real cost.
- **Evidence strength:** Speculative for the product, Partial for the parts (BIRD result; VOI is standard decision theory; escalating on epistemic uncertainty is untested).
- **First experiment (≤1 day):** build a 12-node noisy-OR network for one claims-triage family; generate 200 cases with 1–3 facts hidden; compare expected cost of "answer now" vs "ask the top-VOI fact, then answer" (simulate the answer from the hidden gold fact).
- **Risks / how it could fail:** networks per family do not scale without an LLM drafting them (and LLM-drafted structure needs review); users of automated pipelines may not want questions back; wrong CPTs give confident wrong VOI.
- **Type:** Wild

---

## Persona's top 3

1. **ZEN Sandwich (1)** — the cheapest way to beat Jev on explanations, math/dates and compliance at the same time, and it shrinks the neural model's job to reading. It is also the base that ideas 11 and 12 build on.
2. **Two-Signal Proofreader (5)** — injection robustness is the one place the build plan says we could beat Jev, the signal is almost free (surprisal from the same prefill, leave-out only for flagged spans), and we can legally publish attack numbers that Jev's customers cannot.
3. **Credibility Dial (3)** — one formula, zero training, and it attacks the best-documented Jev failure (overconfidence on new tasks, ECE 0.023 → 0.793 without an abstain option) with an auditable, 70-year-old actuarial method.

## Cross-persona hooks

- **Flip Certificate (11):** a law / credit persona should define what a counterfactual reason code must contain to satisfy Reg B and AI Act Art. 86; a security persona should try to break the "single untrusted field" certificate.
- **Brier Bazaar (10):** a markets / forecasting persona could pick a better aggregation rule (and test surprisingly-popular properly); a UX persona could decide how to show "which trader decided".
- **Two-Signal Proofreader (5):** a medicine / aviation persona could set the alarm budget (acceptable false-escalation rate) so the proofreader does not create alarm fatigue.
