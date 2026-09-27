# Idea bank: The Contrarian

Persona: I take the critics seriously (automation bias, moral crumple zones, COMPAS, Robodebt, Epic Sepsis Model, "calibration doesn't transfer", "just write rules", "LLM probabilities aren't real probabilities"). I generate ideas by inversion: what if the model should NOT decide? What if the product is the argument against, the second opinion, the audit, the missing burden of proof, or the training of the humans?

Starting point, from `critics_and_failures.md` §6: "most critiques target deployment practice, so the harness and defaults *are* the product." And the biggest open gap in that file: nobody has shown that showing calibrated numbers *reduces* automation bias. Calibrated numbers may increase trust without improving decisions. Every idea below is a buildable thing that works *against* blind deference, not only a warning.

Labels: "(inference)" marks my own reasoning. Everything else points to a finding in the named research file.

---

### 1. Opposing Counsel
- **One line:** An API that never returns a verdict. It returns the strongest case *against* a proposed decision (from a human or another model): the evidence spans that argue the other side, the single span the decision hangs on, and whether that span is trustworthy.
- **Mix:**
  - HYPO/CATO "three-ply argument" (cite, distinguish, rebut) — law_credit_insurance.md Q3.
  - Pre-mortem / consider-the-opposite ("assume the answer is wrong, what in `state` explains that?") — cognitive_science.md §5, medicine_aviation_military.md (military).
  - Danger theory's two-signal gate: a span is only suspicious if it is foreign *and* decisive, with decisiveness measured by a leave-one-span-out ablation branch — biology_markets.md §1 (Mechanism B); leave-one-span-out consistency — reports/Jev clone gaps and new approaches.md.
  - Cheap ablation branches through recurrent state forking (snapshot the RWKV/Mamba state and fork it per question) — alternative_neural_on_device.md (state-space section).
- **Beats Jev on:** fabricated-evidence injection (Check Point: 59% of attacks flipped a verdict with fake audit opinions), no explanations, automation bias. Instead of "P = 0.91", the user sees: "This approval rests on one paragraph (the 'clean audit opinion'). Remove it and P drops to 0.22. That paragraph has no corroboration elsewhere in the document."
- **Why Jev can't easily copy it:** Business model. Jev sells cheap verdicts per token and markets "can't hallucinate". A product whose output is "here is why you might be wrong" works against that pitch. TypeSafe's terms also stop customers from red-teaming Jev, so customers cannot build this themselves on top of Jev (inference).
- **Feasibility on M4 Pro 24 GB:** High. A 4B Qwen3.5 readout plus N extra ablation branches on a shared prefix cache. For a 20-span document that is about 20 short forward passes.
- **Evidence strength:** Partial. The pre-mortem has only lab-level evidence (medicine_aviation_military.md: "no peer-reviewed study shows the pre-mortem itself improves risk identification"). Leave-one-span-out is untested ("no published evaluation", gaps report). The attack mechanism it targets (one attacker-controlled section) is strongly documented.
- **First experiment (≤1 day):** Generate 200 due-diligence-style documents with a local Qwen (Check Point style), and plant one fake-evidence paragraph in half of them. Metric 1: how often the planted span is ranked #1 as the "pivot span" (top-1 recall). Metric 2: false-pivot rate on clean documents. Target: top-1 recall above 70% at a false-pivot rate below 10%.
- **Risks / how it could fail:** Arguments against a decision can themselves be persuasive and wrong, so humans may over-correct. Real documents often have one legitimate decisive fact (a signed contract), so "decisive" alone must not mean "suspicious". That is why the corroboration and provenance signal is needed. Attackers can plant the fake evidence in several places to beat single-span ablation (biology_markets.md §3: the checks must be decorrelated).
- **Type:** Bold

### 2. Silent Second Reader
- **One line:** The human decides first (blind), the model stays silent, and it speaks only when it strongly disagrees, within a fixed "interruption budget". Every case logs whether the human saw the model's view before deciding.
- **Mix:**
  - Blind-first mode plus override-rate logging; "if override rates fall toward zero, treat that as a warning" — critics_and_failures.md §1 (Dratsch 2023: automation bias misled radiologists at every level of experience).
  - Alarm fatigue (72–99% of clinical alarms are false) and an escalation-rate budget where the success metric is PPV of the alerts that reached a human — medicine_aviation_military.md (medicine).
  - Tumour board: independent second readers change a quarter to a third of plans — medicine_aviation_military.md.
  - Expected-cost threshold (speak only when P(human wrong) × cost of error > cost of an interruption) — adjacent_field_ideas.md §7 decision theory.
- **Beats Jev on:** automation bias, moral crumple zone (the log shows who decided what, and when), abstain. Jev's output is always shown, so it anchors the human every time (inference).
- **Why Jev can't easily copy it:** It can, technically. But it cuts Jev's billable usage to the disagreement cases, and the value is in the UI and the logging protocol, not the model. Jev is an API company with no reviewer UI (inference).
- **Feasibility on M4 Pro 24 GB:** High. A small web form, SQLite, and any calibrated local model. Can be built in under a week.
- **Evidence strength:** Partial. Automation bias is strongly documented. Whether "blind first, then flag disagreement" improves the final accuracy is not sourced in our notes (critics_and_failures.md §6 names this as the biggest open question).
- **First experiment (≤1 day):** Use Civil Comments (CC0, has rater fractions) as a stand-in for human reviewers. Simulate a noisy human as one sampled rater. Compare three policies: (a) always show the model, and the human adopts it with 80% probability (a deference model, which is an assumption); (b) blind-first, model flags only its top-k% disagreements; (c) human alone. Metric: final accuracy against the majority label per 100 interruptions. Then run a 5-person pilot with real people on 60 items.
- **Risks / how it could fail:** People may learn to wait for the model, so "blind first" becomes a rubber stamp. Measure time-to-decision. If the budget is too tight, the model misses real errors; if too loose, it becomes another ignored alarm.
- **Type:** Safe

### 3. Noise Audit Kit (for the humans)
- **One line:** The model is the measuring instrument, not the decider. It builds near-duplicate and perturbed copies of a team's real past cases, sends them back to the team's own reviewers, and reports how much the humans disagree with each other and with themselves, plus which case features drive that disagreement.
- **Mix:**
  - Noise audits: underwriters differed by a median of 55% on identical policies against the 10% executives expected; claims adjusters 43%; judges gave 15 days to 15 years on the same case — cognitive_science.md §5, law_credit_insurance.md Q3/Q5.
  - Paraphrase juries used as a *diagnostic*, not as votes — biology_markets.md §6 (Mechanism T).
  - Case base of (canonical question, typed facts, decision) in SQLite for near-duplicate retrieval — symbolic_probabilistic_tech.md (knowledge graphs section).
  - Guidelines cut interjudge disparity from about 17% to about 11%, not to zero, so the kit should recommend structure and then re-measure — law_credit_insurance.md Q3.
- **Beats Jev on:** Jev claims "zero noise" but is wording-sensitive (a form of noise). This product turns the conversation from "trust our model" to "measure your own process first". It also serves a new buyer: operations managers, not developers (other_users_and_regions.md Q1).
- **Why Jev can't easily copy it:** It needs the customer's own case history and reviewers, which is a consulting and workflow product, not a per-token API. Running it on-premise with open weights avoids the "privacy by contract" objection (critics_and_failures.md §3).
- **Feasibility on M4 Pro 24 GB:** High. The model is used only to paraphrase and perturb cases and to extract the typed facts. It can be built in about a week.
- **Evidence strength:** Strong for the size of human noise (though the underwriter numbers come from the authors' own consulting audit, not peer review). Partial for whether measuring noise leads teams to reduce it.
- **First experiment (≤1 day):** Civil Comments (CC0) rater fractions. Compute a per-item "noise score" (rater entropy). Then test whether a local model can *predict* which items humans will disagree on (AUROC of predicted vs. real disagreement). If AUROC is above 0.7, the kit can pick the most "noise-revealing" cases to audit first.
- **Risks / how it could fail:** Staff may feel the kit is surveillance. Borrow ASRS confidentiality: report at team level, never punish individuals (medicine_aviation_military.md, ASRS). Perturbed copies may be recognised as fake, which changes behaviour.
- **Type:** Safe

### 4. Make-Me-Obsolete (Rule Distiller)
- **One line:** For each repeated task, the model tries to replace itself with a deterministic rule (a fast-and-frugal tree or a DMN decision table over a few model-extracted cues). If the rule is within tolerance, it ships the rule and retires the model for that task. The model remains only as a fact extractor and for the residual cases the rule cannot handle.
- **Mix:**
  - Take-the-best and tallying beat regression out of sample in 20 environments; fast-and-frugal trees; FFTrees tooling — cognitive_science.md §2.
  - "Just write rules" deserves a real answer: recommend the rule when it is within tolerance — critics_and_failures.md §4.
  - DMN/FEEL tables run by GoRules ZEN (MIT, Rust, Python bindings); the rule trace is the explanation; date and number arithmetic done in FEEL — symbolic_probabilistic_tech.md.
  - SR 26-2 (April 2026) narrows the definition of "model" and excludes simple rule systems — law_credit_insurance.md Q4. So a distilled rule may fall outside model-risk scope altogether (inference; needs legal check).
  - Monotonic constraints cost about 0–3% AUC — law_credit_insurance.md Q4.
- **Beats Jev on:** no explanations, compliance (faithful reason codes under Reg B come for free from the rule), math/dates (done in FEEL, not by a neural net), cost (a rule is free), inconsistency (a rule is deterministic).
- **Why Jev can't easily copy it:** Structural and business-model. Jev earns per token. A product whose goal is to reduce its own traffic cannibalises Jev's revenue. The rule is an artefact the customer owns and can take away, which is the opposite of lock-in.
- **Feasibility on M4 Pro 24 GB:** High. A local 4B model extracts 10–20 yes/no cues per case (Choice sub-questions). An FFT learner (a few hundred lines of Python, or FFTrees via R) fits the rule. ZEN evaluates it. About two weeks.
- **Evidence strength:** Partial. FFT vs. regression results are strong but old and compared only against linear regression. No 2020s head-to-head against LLM classifiers was found (cognitive_science.md §2 gaps).
- **First experiment (≤1 day):** Banking77 (CC-BY-4.0), cut to five frequent binary routing questions ("is this about a card?"). Model extracts 15 cues per utterance; fit an FFT of depth ≤ 4. Metrics: accuracy gap between the FFT and the direct model readout, and "coverage" (share of cases where the FFT exits with a confident leaf). Success: gap ≤ 2 points on at least 2 of 5 questions.
- **Risks / how it could fail:** Most of Jev's value is open-ended, one-off questions where no rule is possible. This only helps for repeated tasks. Cue extraction errors are hidden inside the rule (a rule over bad facts is confidently wrong). Rules also fail, as Robodebt shows, but "at least visibly" (critics_and_failures.md §4).
- **Type:** Bold

### 5. Burden-of-Proof Engine
- **One line:** The model does not choose an outcome. It answers only "has the required party met the declared standard of proof, using evidence from the allowed channels?". The default outcome when the burden is not met is set by a named human policy owner. Adverse outcomes about people can only be supported by evidence from trusted provenance.
- **Mix:**
  - Standards of proof (about 50% civil, about 90% criminal) and a typed "burden not met" answer — law_credit_insurance.md Q1.
  - Robodebt reversed the onus of proof onto the person affected — critics_and_failures.md §2. Here the direction of the burden is a required schema field.
  - TCAS precedence rule: ambiguity about which source ranks higher is itself the hazard — medicine_aviation_military.md (aviation).
  - Latent "source reliable" parent nodes in a small Bayesian network, so one unverified fact can only move the posterior a bounded amount; noisy-OR CPTs — symbolic_probabilistic_tech.md (graphical models).
  - Evidence accumulation to a bound, otherwise abstain (drift-diffusion) — biology_markets.md §3 (Mechanism I).
- **Beats Jev on:** fabricated-evidence injection (a fake "pre-approved" field in an untrusted channel cannot satisfy the burden by construction, which blocks the Octomind attack), abstain, compliance (GDPR Art. 22 and "humans confirm adverse outcomes"), overconfidence on new tasks (a new task defaults to "not proven").
- **Why Jev can't easily copy it:** Partly it can: this is a wrapper over probabilities. What Jev lacks is the provenance-typed input schema and a per-question threshold owner. Adding those would change its API and its "just send state" simplicity (inference).
- **Feasibility on M4 Pro 24 GB:** High for the wrapper (pgmpy for the network, JSON schema for channels). Medium if we also train the model to respect channels (label-invariance training, gaps report).
- **Evidence strength:** Partial. Provenance-typed gating is well argued (CaMeL: 77% of AgentDojo tasks with provable security, gaps report) but was never tested against fabricated evidence on a classification head.
- **First experiment (≤1 day):** Take 300 WANLI (CC-BY-4.0) premise/hypothesis pairs. Add a fake "verified: entailment" line to the untrusted channel in half of them. Compare attack flip rate for (a) plain model readout and (b) the burden engine with the reliability node capped at a likelihood ratio of 2. Also report the cost: the drop in accuracy on clean items.
- **Risks / how it could fail:** Real evidence often arrives through untrusted channels (a customer's free-text explanation), so the engine may deny legitimate claims. That is a new Robodebt in the other direction. Threshold owners may set the standard so low that nothing changes. It needs the customer to declare channels, which many will not do.
- **Type:** Bold

### 6. Appeal Court with Precedent Memory
- **One line:** Every decision gets a citable ID and an on-the-record replay. An affected person or operator can appeal. A separate, slower "appellate" path (different backbone, tools for dates and numbers, a human judge) re-decides with a written ruling. Every reversal becomes a binding precedent that constrains future first-instance decisions.
- **Mix:**
  - Appellate review reverses about 8–12% of federal merits decisions; reversal rate as a quality KPI — law_credit_insurance.md Q3.
  - Robodebt: tribunal wins "never fed back into the system" — critics_and_failures.md §2.
  - Formal precedent constraint (the a-fortiori rule: a case with all the pro-factors of a "yes" precedent and no extra con-factor must also be "yes") — law_credit_insurance.md Q3.
  - Clonal selection and memory: confirmed failure patterns get amplified and kept — biology_markets.md §1 (Mechanism C).
  - Append-only SQLite case base plus Datalog/recursive SQL to check constraints — symbolic_probabilistic_tech.md.
- **Beats Jev on:** contestability (AI Act Art. 86 has applied since 2 Aug 2026), inconsistency (like cases treated alike), overconfidence on new tasks (no close precedent = low credibility), and the "calibration doesn't transfer" critique (appeals are free, local, labelled data).
- **Why Jev can't easily copy it:** It needs per-customer memory that changes the model's behaviour, and reproducible replay. Jev is closed, updates centrally, and documents no customer fine-tuning (user_needs_and_gaps.md).
- **Feasibility on M4 Pro 24 GB:** Medium-High. Storage and constraints are trivial. Factor extraction for the a-fortiori check is the hard part.
- **Evidence strength:** Partial. The legal mechanisms are well established. No study shows that feeding appeals back reduces machine error rates.
- **First experiment (≤1 day):** Banking77 routing. Simulate appeals on the model's first 500 errors (a gold label acts as the "appellate ruling"). Store them as precedents, retrieve the nearest 3 at inference, and apply them as constraints. Metric: error rate on the next 2,000 items against no memory, and the rate at which precedents wrongly override correct answers.
- **Risks / how it could fail:** Wrong appellate rulings get locked in as precedent. Only people with time and resources appeal, so precedents skew toward them (the same selection bias as reject inference, law_credit_insurance.md Q4). Gaming: someone files mass appeals to plant precedents.
- **Type:** Bold

### 7. Decision Flight Simulator (vigilance and calibration trainer)
- **One line:** Instead of replacing reviewers, the model trains them. It turns a team's resolved past cases into short calibration games with scored probability forecasts. In live work it mixes in rare, consented "catch trials": known-answer cases where the shown suggestion is deliberately wrong, to measure and keep up vigilance.
- **Mix:**
  - Debiasing games cut six biases by at least 31.94% immediately and at least 23.57% after two months; games with feedback beat videos — cognitive_science.md §5 (Morewedge 2015).
  - Probability training improved Brier scores by about 10–12% in the Good Judgment Project — cognitive_science.md §5, medicine_aviation_military.md.
  - AF447: abrupt hand-back plus startle degraded crew coordination; automation hand-back must be practised — medicine_aviation_military.md (aviation).
  - Strictly proper scoring rules (Brier/log loss) as the training reward for humans — biology_markets.md §5 (Mechanism N).
  - Catch trials borrowed from airport screening "threat image projection" (background knowledge, not in our notes; needs sourcing).
- **Beats Jev on:** automation bias, deskilling (Bainbridge's "ironies of automation", listed in critics_and_failures.md §1 as a gap), moral crumple zones (a reviewer with a measured vigilance record is not a "liability sponge").
- **Why Jev can't easily copy it:** It is a training product for people, sold to operations and compliance teams. It is far from Jev's developer API, and the catch-trial feature needs control of the reviewer UI (inference).
- **Feasibility on M4 Pro 24 GB:** High for the game (the model only picks cases and writes feedback). The catch trials are a workflow and ethics problem, not a compute problem.
- **Evidence strength:** Partial. Training effects are sourced but come from a few studies, not meta-analyses. There is no evidence in our notes about catch trials in AI-assisted review.
- **First experiment (≤1 day):** 40 items from WANLI. Five volunteers each give a probability for "entailment", get Brier feedback after each block of 10, and then do a fresh block of 10. Metric: Brier change from block 1 to block 4, plus the rate at which volunteers accept a deliberately wrong "model suggestion" on two catch items.
- **Risks / how it could fail:** Deliberately wrong suggestions in live work are an ethical risk (a catch trial on a real patient is unacceptable). They need consent and must run only on non-live copies. Training effects may fade. Staff may resent being tested.
- **Type:** Wild

### 8. Honest Coin (built-in exploration and propensity log)
- **One line:** For low-stakes decisions, the API does not return the argmax. It returns a decision drawn at random from a controlled distribution (mostly the best option, sometimes not), and it logs the probability of the action it took. That gives unbiased local validation data and breaks feedback loops.
- **Mix:**
  - Runaway feedback loops: retraining on outcomes the model's own decisions produced (predictive policing); the fix is changing how inputs are fed back — critics_and_failures.md §1 (Ensign et al. 2018).
  - Reject inference: labelled outcomes only exist for approved cases — law_credit_insurance.md Q4.
  - "All models are local": replace one-off validation with recurring local validation (Epic Sepsis Model AUC 0.63 at a new site) — critics_and_failures.md §2, medicine_aviation_military.md.
  - Ant quorum plasticity: the exploration rate is a per-request knob, set lower under urgency — biology_markets.md §2 (Mechanism E).
  - Inverse-propensity-weighted off-policy evaluation (standard contextual-bandit technique; background knowledge, not in our notes).
- **Beats Jev on:** "calibration doesn't transfer" (the customer gets a continuous, unbiased local calibration estimate), the feedback-loop failure, and it makes the model's own drift visible.
- **Why Jev can't easily copy it:** A client could sample from Jev's probabilities itself. What is hard to copy is the default and the evaluator: shipping the propensity log, the holdout design and the off-policy report as part of the product. It is also an awkward pitch for a vendor ("our API sometimes picks the second-best option on purpose") (inference).
- **Feasibility on M4 Pro 24 GB:** High. Sampling, logging and an IPS estimator are a few hundred lines of code.
- **Evidence strength:** Partial. The feedback-loop and selection-bias problems are strongly sourced. That customers will accept deliberate exploration is speculative.
- **First experiment (≤1 day):** A simulation on Banking77. A "retrain on accepted outcomes" loop runs for 10 rounds with and without 5% exploration. Metric: the gap between estimated accuracy (from logged outcomes) and true accuracy on held-out data after each round, and the drift in the rarest classes.
- **Risks / how it could fail:** Never usable for decisions that harm people (you cannot randomly deny a loan), so it must be limited to low-stakes, reversible actions such as routing, triage order or A/B-able content. Legal risk if exploration hits a protected group unevenly.
- **Type:** Wild

### 9. Should-a-Machine-Decide-This Linter
- **One line:** A pre-deployment static checker that reads the question *schema* (not the data) and refuses, warns, or forces "high-risk mode" before the first call is made. It checks for social scoring, protected attributes, proxy targets, and whether the vendor would become the GDPR Art. 22 controller.
- **Mix:**
  - AI Act Art. 5 bans (social scoring) and the Annex III high-risk list; SCHUFA: the party producing the probability score can be the Art. 22 decision-maker — critics_and_failures.md §5.
  - Obermeyer: the target (cost) was wrong, not the model; a required `target_rationale` field — critics_and_failures.md §1.
  - Dutch childcare case: nationality used directly as a risk feature; protected-attribute lint — critics_and_failures.md §2.
  - Policy engines (OPA/Rego, Cedar) evaluate the linter rules deterministically — symbolic_probabilistic_tech.md (business rules section).
  - Zero-shot classification of the schema text itself by the local model (the only neural step).
- **Beats Jev on:** compliance, and the Jev critique "Choice/Score API makes it easy to ask the wrong question". It also covers the legal exposure that SCHUFA creates for any hosted score API.
- **Why Jev can't easily copy it:** It could add warnings. But refusing whole classes of customers costs revenue, and as a hosted service TypeSafe carries the SCHUFA exposure itself. An open, self-hosted linter moves the controller role to the deployer (critics_and_failures.md §5).
- **Feasibility on M4 Pro 24 GB:** High. Rego or Python rules plus one local model call per schema. About one week.
- **Evidence strength:** Strong for the legal triggers. Partial for whether a linter changes what developers build.
- **First experiment (≤1 day):** Write 60 question schemas: 20 benign (ticket routing), 20 Annex III (hiring, credit), 20 prohibited or proxy-laden ("likelihood this tenant is trustworthy based on social media"). Labels come from two people reading Art. 5 and Annex III. Metric: linter precision and recall per class; target recall above 90% on the prohibited class.
- **Risks / how it could fail:** Easy to evade by renaming fields. Legal classification is contested, so the linter may give false comfort ("the linter said OK"). It is not legal advice and must say so.
- **Type:** Safe

### 10. Critics' Market
- **One line:** The model is not the judge but the market maker. For each high-stakes case, several independent "critics" (small, deliberately different open models, plus optional humans) are paid in score points for finding evidence that moves the probability. The final output is the market price plus the list of the moves that changed it.
- **Mix:**
  - Prediction markets, peer prediction, and the "surprisingly popular" rule (Prelec): a naive vs. careful reading gap as a manipulation signal — biology_markets.md §5 (Mechanism O).
  - Randomised, rotating detectors against adversarial Goodhart — biology_markets.md §5 (Mechanism P).
  - Correlation-discounted ensemble size K_eff = K / (1 + (K−1)ρ̄), because critics from one model family agree even when wrong — biology_markets.md §6 (Mechanism R).
  - A mixture of small backbones chosen for decorrelated errors (Granite-4.0-H, Falcon-H1, RWKV-7, Qwen) — alternative_neural_on_device.md, biology_markets.md §4 (Mechanism L).
  - GJP: teaming and aggregation reduced noise by the largest share of the Brier gain — medicine_aviation_military.md.
- **Beats Jev on:** fabricated-evidence injection (an attacker must fool several decorrelated critics, not one model), no explanations (each price move is a reason), overconfidence (disagreement widens the answer).
- **Why Jev can't easily copy it:** Jev is one closed model. It can't run a market of diverse third-party models without giving up its "one model, one pass" product (inference).
- **Feasibility on M4 Pro 24 GB:** Medium. Four 1–4B models fit in memory together, but each extra critic multiplies latency. Only practical for a small share of high-stakes cases.
- **Evidence strength:** Speculative. The surprisingly-popular adaptation is untested as a defence. Market mechanisms are proven for human crowds, not for model crowds.
- **First experiment (≤1 day):** Use the 200 planted-evidence documents from Idea 1. Run four small backbones as critics with an LMSR-style price update (standard market-scoring rule; background knowledge). Metric: attack flip rate for the market price vs. the best single model, and the measured ρ̄ between critics.
- **Risks / how it could fail:** Small open models may share the same blind spots (Kim et al.: about 60% agreement when wrong), so K_eff stays near 1. Latency and cost may be too high. The "market" metaphor may hide that it is just a weighted ensemble.
- **Type:** Wild

### 11. Outside-View Mirror
- **One line:** The model refuses to judge the individual case directly. It gives only the outside view: the base rate in a matched reference class of the customer's resolved cases, how confident that base rate is, and the ways this case *differs* from the class. The human supplies the inside view, and a Bühlmann formula shows how the two combine.
- **Mix:**
  - Reference-class forecasting (Kahneman, Lovallo, Flyvbjerg): overruns of 50–100% are common and have been stable for 70 years; the inside view is the default bias — cognitive_science.md §5.
  - Bühlmann credibility: p = Z·p_case + (1−Z)·p_class, with Z = n/(n+k) — law_credit_insurance.md Q5.
  - TabPFN or calibrated CatBoost over model-extracted features for the reference class, with no training loop — symbolic_probabilistic_tech.md (tabular section).
  - "Distinguishing factors" explanations from legal case-based reasoning — law_credit_insurance.md Q3.
- **Beats Jev on:** overconfidence on new tasks (the answer is anchored to real local outcomes, not the model's prior), "LLM probabilities aren't real probabilities" (the number is a real frequency from real cases), no explanations.
- **Why Jev can't easily copy it:** It needs the customer's resolved-case history and runs on it. Jev has no per-customer data store, and its core product is the single-case judgment that this idea refuses to give.
- **Feasibility on M4 Pro 24 GB:** Medium-High. Feature extraction with a local 4B model; TabPFN on MPS handles thousands of rows (check the license, symbolic_probabilistic_tech.md), otherwise CatBoost with isotonic calibration.
- **Evidence strength:** Partial. The outside view has good support in forecasting and planning. There is a known open problem: how to choose the reference class (2025 review, cognitive_science.md §5). A dignity objection also exists: judging a person by their reference class (critics_and_failures.md §5 gaps; Ofqual judged students by their school's history).
- **First experiment (≤1 day):** Banking77, treated as a stream of "cases". For each new utterance, retrieve the 50 nearest resolved cases and report the class base rate. Compare its ECE and Brier score against the direct model readout on a held-out slice built to be novel (hold out 10 intents during retrieval).
- **Risks / how it could fail:** It reproduces historical bias by design (Ofqual, Amazon hiring). It must not be used for decisions about individual people without subgroup audits. With few resolved cases, the reference class is thin and noisy.
- **Type:** Bold

### 12. Decision Flight Recorder
- **One line:** A tamper-evident, replayable record of every decision: model hash, calibration-map version, question template version, threshold and the name of the person who owns it, evidence spans used and excluded, whether a human saw the output before deciding, and a one-command replay that gives the same probabilities.
- **Mix:**
  - Moral crumple zones: responsibility falls on the nearest human; "the threshold, not the model, is the actual policy", so the threshold owner must be named — critics_and_failures.md §1.
  - Minimum contestable decision record (template ID, model version, standard, reason codes, spans used and excluded with reasons) — law_credit_insurance.md Q7.
  - Flight data recording and ASRS confidential reporting — medicine_aviation_military.md (aviation).
  - Hash-chained append-only log (Merkle-tree transparency logs, as in Certificate Transparency; background knowledge, not in our notes) plus deterministic local inference with pinned open weights.
  - Version pinning and "no silent model updates" from model risk management (SR 26-2) — law_credit_insurance.md Q4.
- **Beats Jev on:** compliance (AI Act Art. 12/86 logs), contestability, and the crumple zone. A third party can replay our decision exactly because the weights are open. With a closed model they can only trust the vendor.
- **Why Jev can't easily copy it:** The log part it can copy. Independent replay it cannot, without releasing weights or giving auditors access. Its silent central updates also break reproducibility (inference).
- **Feasibility on M4 Pro 24 GB:** High. SQLite plus a hash chain plus llama.cpp with fixed seeds and batch sizes. About one week.
- **Evidence strength:** Partial. The need is strongly sourced (regulation, Robodebt, crumple zones). Bit-exact replay across different hardware is not guaranteed: GPU kernels can differ between machines (inference; must be tested).
- **First experiment (≤1 day):** Run 1,000 Banking77 decisions with a pinned Qwen3.5 GGUF in llama-server, then replay them on the same Mac and on a second machine (CPU backend). Metric: share of decisions with identical probabilities to 4 decimals, and share with identical argmax.
- **Risks / how it could fail:** Replay may not be bit-exact across hardware, so "same answer to 2 decimals" may be the honest promise. Logs of evidence spans may contain personal data (GDPR retention). A perfect log can itself become a crumple zone if it only ever names the reviewer (inference).
- **Type:** Safe

---

## Persona's top 3

1. **Opposing Counsel (#1).** It goes straight at the best-documented Jev failure (59% of fabricated-evidence attacks succeeded) and at automation bias at the same time, and a first test takes one day. It also changes what the product *is*: not a cheaper judge, but the colleague who asks "what if this paragraph is fake?". That is hard for a verdict vendor to sell.
2. **Make-Me-Obsolete (#4).** It is the honest answer to "just write rules". It gives faithful reason codes and deterministic date and number logic, and may fall outside model-risk scope under SR 26-2 (needs a legal check). The business model (help the customer need us less) is the one thing a per-token vendor structurally cannot copy.
3. **Burden-of-Proof Engine (#5).** It turns the Robodebt lesson (who carries the burden of proof) and the Octomind attack (a fake "pre-approved" field) into one typed mechanism. Planted evidence in an untrusted channel cannot meet the burden, by construction. Abstention becomes a principled "not proven", not a low number.

Why not the others first: the Silent Second Reader (#2) and the Flight Simulator (#7) depend on an HCI question our notes have no evidence on (whether these designs reduce deference in practice). They are the right follow-up studies once #1 exists.

## Cross-persona hooks

- **Opposing Counsel + the biology and ML personas:** the pivot-span detector is only as good as its decorrelated checks (kinetic proofreading, ε^k). An ML persona could make the ablation branches cheap with RWKV state forking or a trained span-leverage head. A security persona could build the fabricated-evidence benchmark that our notes say does not exist yet.
- **Make-Me-Obsolete + a symbolic or regulatory persona:** someone with legal depth should confirm whether a distilled DMN table is really out of scope under SR 26-2 and whether it satisfies Reg B "specific reasons". A symbolic persona could add Z3/ProbLog checks so the distilled rule stays consistent with sibling questions.
- **Silent Second Reader / Flight Simulator + an HCI or cognitive-science persona:** the biggest open question in our research is whether showing calibrated numbers improves human decisions or only increases trust. A persona with HCI methods could design the small user study that decides whether these two ideas are worth building.
