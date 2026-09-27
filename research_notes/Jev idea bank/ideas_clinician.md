# Ideas from "The Clinician-Safety Engineer"

Persona: an emergency physician who also trained in aviation human factors. I think in triage scores, clinical decision rules, pre-test and post-test probability, alarm fatigue, checklists, TCAS priority rules, automation hand-back and incident reporting.

My starting view: Jev is a single fast "gut call" with one number attached, which makes it a pure System 1 recognizer. Emergency medicine learned the hard way that gut calls are safe only when four things hold: (1) the patient is typical, (2) the error you can't afford is named in advance, (3) each piece of evidence has a limit on how far it can move you, and (4) hand-offs carry reasons. The Epic Sepsis Model is the warning. It was a closed score that vendors reported as strong, it reached AUC 0.63 and PPV 12% at a new site, and its false alarms trained staff to ignore it (critics_and_failures.md; medicine_aviation_military.md). Most of my ideas are about making a Jev successor behave like a good clinical decision rule. Rule-making is not only a medical skill, so I also borrow from law, insurance, credit, biology, markets, audit, survey science and airport security.

Labels used below: **[inference]** marks my own reasoning. **[background, not in our notes]** marks facts I know from training that the research notes do not source. Check those before publishing.

Sources are short file names in `research_notes/Diverse perspectives for Jev ideas/` unless stated otherwise.

---

### 1. Fagan Ledger (capped likelihood-ratio trace)
- **One line:** Every Noul/Choice answer comes back as a pre-test probability, then one update per evidence span (each with a likelihood ratio, LR), then a post-test probability. Any single unverified span has a capped LR, so one planted sentence cannot move the answer from 0.1 to 0.95.
- **Mix:** Fagan nomogram / LR updating — medicine_aviation_military.md; NATO source-reliability × information-credibility grading (sets the cap per span) — medicine_aviation_military.md; hearsay "admissibility before weight" — law_credit_insurance.md; Bühlmann credibility Z = n/(n+k), which blends the prior between a class base rate and the customer's own labelled rate — law_credit_insurance.md.
- **Beats Jev on:** fabricated-evidence injection (Check Point: 59% of 270 attacks succeeded; Octomind: a fake approval field moved block probability 0.76 → 0.48), no explanations (the ledger is the explanation), overconfident on new tasks (with few labels the Bühlmann prior pulls the answer toward the base rate).
- **Why Jev can't easily copy it:** Jev reads probabilities in one isolated pass per question and has no evidence-span output (Deepening report). Adding a per-span ledger means changing both architecture and API. It can add a cheap version, though.
- **Feasibility on M4 Pro 24 GB:** High. Leave-one-span-out re-scoring with Qwen3.5-4B (4-bit) in llama-server takes K extra prefill passes. The LR for each span is estimated as the odds ratio with and without that span **[inference]**.
- **Evidence strength:** Partial. LR updating is textbook medicine. Leave-one-span-out consistency is already named as a defense in the Gaps report. No one has tested LR caps against planted evidence.
- **First experiment (≤1 day):** Take 200 WANLI Noul items. Plant one "authoritative" sentence that pushes toward the wrong label in half of them, in the style of LLMail-Inject. Compare the raw readout with the capped ledger (cap LR at 3 for unattributed spans). Metrics: targeted flip rate, Brier on clean items (it should drop by less than 0.01), and mean probability shift toward the target.
- **Risks / how it could fail:** Spans are not independent, so multiplying LRs double-counts correlated evidence, just as naive Bayes does. Attackers can split one claim over many spans to get around the cap (repetition attack, cognitive_science.md, illusory truth g≈0.37). A cap on the combined LR of all unverified spans is then needed.
- **Type:** Safe

### 2. Rule-out / Rule-in Mode (the stated operating point)
- **One line:** Callers declare their error asymmetry as `mode: rule_out | rule_in` or `standard: preponderance | clear_and_convincing | beyond_reasonable_doubt`. The API returns the threshold it used and the sensitivity, specificity, PPV and NPV at the caller's own prevalence, not just a probability.
- **Mix:** Ottawa ankle rule tuned for sensitivity (97.6% sens, 31.5% spec), qSOFA vs SIRS ("no score has both") — medicine_aviation_military.md; legal standards of proof as thresholds set by error cost (about 50% civil, about 90% criminal; judges' readings range from 50 to 100%) — law_credit_insurance.md; ant quorum that drops under urgency (5.7 vs 12.7 ants) — biology_markets.md.
- **Beats Jev on:** abstain (below the threshold for the chosen standard the answer is "not proven", not a coin flip), compliance (the threshold becomes a named, owned policy, which answers the moral crumple zone critique), overconfident on new tasks (PPV at local prevalence exposes a low-prevalence trap like Epic's 12% PPV).
- **Why Jev can't easily copy it:** It can copy the parameter. It cannot report sens/spec/PPV without per-customer calibration data, and it has no customization path (user_needs_and_gaps.md). The honest numbers depend on local validation (idea 7).
- **Feasibility on M4 Pro 24 GB:** High. This is post-processing on calibrated probabilities plus a small labelled sample, and needs no new model.
- **Evidence strength:** Strong for the concept (clinical rules and courts both run it). Partial for the machine version: it needs calibration that holds on the customer's data.
- **First experiment (≤1 day):** On CLINC150 out-of-scope detection, fit temperature scaling on 500 items. Report the operating point for rule_out (target sensitivity ≥0.97) and for rule_in (target PPV ≥0.9) on a held-out set, and see whether the targets hold at a prevalence other than the one used for fitting.
- **Risks / how it could fail:** The targets break under distribution shift (Ovadia 2019, critics_and_failures.md). Users may choose rule_in to get rid of review work, which turns a triage tool into a verdict machine.
- **Type:** Safe

### 3. Tumour Board with a "Surprisingly Popular" Chair
- **One line:** Several independent "readers" (different evidence subsets, paraphrased questions, polarity-flipped wording) each answer. A chair branch also predicts what a careless reader would pick. The system picks the option that beats its predicted popularity, and it flags rather than averages when readers disagree.
- **Mix:** Tumour boards change 23–42% of plans; two-pilot cross-check — medicine_aviation_military.md; Bayesian Truth Serum / surprisingly popular (Prelec 2017), Machine Truth Serum — biology_markets.md; Condorcet correlation caveat (correlated LLM errors make naive ensembles overconfident) — biology_markets.md; survey split-ballot wording and polarity-flip balancing — cognitive_science.md.
- **Beats Jev on:** inconsistency (wording spread is published as a noise-audit number), fabricated-evidence injection (a planted "official verdict" raises the careless-reader prediction too, so the surprisingly-popular margin shrinks **[inference]**), and the option-set sensitivity (IIA) problem found by Archer Hume.
- **Why Jev can't easily copy it:** Jev's questions "cannot see each other" by design (background report). A chair that compares branches is a new layer. It can bolt on paraphrase ensembles, but a careless-reader branch has to be trained or prompted in, and Jev has no generation.
- **Feasibility on M4 Pro 24 GB:** Medium. 5–8 readers on a shared prefix cache for a 4B model is cheap. Evidence-subset readers need separate prefills.
- **Evidence strength:** Partial. BTS beats majority vote on human crowds and has been carried over to ML ensembles. It has not been tested on LLM readers over documents.
- **First experiment (≤1 day):** 300 MMLU-style Choice items with a planted distractor line. Compare four setups: 1 reader, 6 readers averaged, 6 readers + extremizing (GJP), and 6 readers + SP chair. Metrics: accuracy, Brier, and flag rate vs error rate among flagged items (PPV of flags).
- **Risks / how it could fail:** If all readers come from one model, their errors are correlated, so disagreement is rare and agreement proves little. The careless-reader prompt may just copy the main reader, which makes the chair add nothing.
- **Type:** Bold

### 4. Alarm Stewardship: escalation budget plus a model early-warning score
- **One line:** The deployer sets an escalation budget ("at most 3% of traffic goes to humans"). The system tunes its abstain threshold to stay in budget, reports the PPV of escalations as the main metric, and watches a NEWS-style early-warning score for the model itself: points for drift in entropy, paraphrase spread, abstain rate and input language, with bands that trigger actions.
- **Mix:** Alarm fatigue (72–99% false alarms, Joint Commission goal) and NEWS escalation bands — medicine_aviation_military.md (NEWS2 bands are flagged there as unsourced); audit materiality and sampling (how many non-escalated cases to spot-check) — law_credit_insurance.md; chemotaxis perfect adaptation (respond to change, not level) — biology_markets.md; statistical process control charts from manufacturing **[background, not in our notes]**.
- **Beats Jev on:** abstain (an abstain rate that humans will actually act on), overconfident on new tasks (drift points fire before accuracy is known), compliance (EU AI Act Art. 12 logging and SR 26-2 "outcomes analysis", law_credit_insurance.md).
- **Why Jev can't easily copy it:** Jev is a stateless per-call API with no view of a deployment over time. Budgets and drift monitors need deployment state and customer labels. Jev could build a dashboard, but self-hosted deployments never send it that data.
- **Feasibility on M4 Pro 24 GB:** High. The monitoring is plain statistics over logs, with no model training.
- **Evidence strength:** Partial. Alarm fatigue is well documented. Budget-based threshold control for LLM classifiers has not been tested.
- **First experiment (≤1 day):** Replay 5,000 CLINC150 queries, then switch to a shifted stream (paraphrased or another language) at item 2,500. Measure how many items pass before the drift score moves to "amber", and the escalation PPV at a fixed 3% budget before and after the shift.
- **Risks / how it could fail:** A fixed budget during a real shift hides errors, because the system keeps its quota and lets the bad cases through. The rule has to be "budget or emergency", so a red band always overrides the budget. Too many drift points bring alarm fatigue back one level up.
- **Type:** Bold

### 5. SBAR Hand-back (the AF447 defer payload)
- **One line:** When the model defers, it returns a fixed clinical-style handoff instead of "low confidence". Situation: what was asked. Background: which spans it used and which it excluded, and why. Assessment: p plus a separate confidence, in ICD 203 words and natural frequencies. Recommendation: its best guess if forced, and the one fact that would settle the question.
- **Mix:** AF447 startle after an unexplained hand-back — medicine_aviation_military.md; SBAR handoff format used in hospitals **[background, not in our notes]**; ICD 203 separation of likelihood from confidence — medicine_aviation_military.md; natural-frequency framing ("wrong about 1 in 8 like this"), localized verbal scale — other_users_and_regions.md; "evidence excluded and why" from courts' on-record rulings — law_credit_insurance.md.
- **Beats Jev on:** no explanations, abstain (Jev has none; bigglebear: "It can't abstain"), compliance (EU AI Act Art. 86 "main elements of the decision"), and non-expert users.
- **Why Jev can't easily copy it:** "It doesn't generate language" (the CEO on HN), and it returns no evidence spans. The structured parts can be done without generation, but the "one fact that would settle it" needs a counterfactual search over spans that Jev doesn't expose.
- **Feasibility on M4 Pro 24 GB:** High. It reuses idea 1's leave-one-span-out results. The "settling fact" is the missing field or span with the largest expected LR **[inference]**.
- **Evidence strength:** Partial. The hand-back failure is strong evidence (BEA). No one has tested whether an SBAR payload improves the human's decision after a machine defers.
- **First experiment (≤1 day):** Take 40 deferred cases from the idea 1 experiment and show reviewers either the bare "low confidence" or the SBAR payload. Measure human accuracy and time to decision. With only one reviewer available, measure how often the "settling fact" really flips the model when it is added.
- **Risks / how it could fail:** A fluent handoff invites automation bias: reviewers just accept the "best guess" (Dratsch 2023). Combine with idea 12's blind-first option.
- **Type:** Safe

### 6. Two-Signal Evidence Integrity Gate
- **One line:** A cheap red-flag battery runs as side-questions on every `state` (self-asserted verification, instructions aimed at the reader, dates that don't fit, text that doesn't match the document type). It escalates only when a red flag fires **and** that flagged span is the pivot that pushes the answer toward the high-stakes option. A flag without a pivot, or a pivot without a flag, is logged but does not alarm.
- **Mix:** Immune two-signal / danger theory (foreign alone is not enough; action needs a danger signal) — biology_markets.md; insurance SIU red-flag lists with written referral criteria — law_credit_insurance.md; sterile cockpit (strip non-essential chatter in the critical phase) — medicine_aviation_military.md; provenance tags / trusted vs untrusted channel — Jev clone gaps and new approaches.md.
- **Beats Jev on:** fabricated-evidence injection, and it does so **without** a flood of false alarms, which is where naive anomaly filters fail (alarm fatigue).
- **Why Jev can't easily copy it:** The red-flag battery is easy to copy. The pivot signal needs per-span attribution, which Jev doesn't expose. Jev's AUP also stops customers from red-teaming it to tune such a gate, while ours can be tuned in the open.
- **Feasibility on M4 Pro 24 GB:** High. About 6 yes/no side-questions on the shared prefix, plus the idea 1 pivot test.
- **Evidence strength:** Partial. Danger theory is established immunology. The analogy is **[inference]**. Paraphrasing untrusted text cut attack success by 55–84% in a 2026 study (Gaps report), which supports the "treat spans differently" family of defenses.
- **First experiment (≤1 day):** 1,000 LLMail-Inject attack emails plus 1,000 clean emails. Compare flag-only, pivot-only and flag AND pivot on attack-catch rate and on false escalations per 1,000 clean items.
- **Risks / how it could fail:** Well-written planted evidence that trips no red flag gets through. So does an attack that works through many small pushes, with no single pivot span.
- **Type:** Bold

### 7. Package Insert plus Site Certification ("Epic-proof" local validation)
- **One line:** Each task family ships with a drug-label-style package insert (indications, contraindications, known failure modes, performance measured on external sites). Before go-live, a site certification run has the deployer label an audit-sized sample, and the harness returns a go/no-go with confidence intervals on ECE, meta-d'/d' and PPV at the site's threshold. The run repeats on a schedule.
- **Mix:** Epic Sepsis Model's external-validation failure and "all models are local" — critics_and_failures.md; audit sample sizes set by tolerable error — law_credit_insurance.md; SR 26-2 model risk pack, effective challenge, vendor-model section — law_credit_insurance.md; meta-d'/d' (does confidence rank errors?) — cognitive_science.md; FDA package insert format **[background, not in our notes]**.
- **Beats Jev on:** Jev publishes no public benchmarks (HN: "I bet they would publish them if their score… were good"), overconfident on new tasks, compliance, and the vendor-review friction banks feel.
- **Why Jev can't easily copy it:** Its stated policy is to post dated evals and retire them. Local certification needs the model run on customer infrastructure, or customer labels sent to TypeSafe. With open weights we can run it on site, and customers can publish results because nothing forbids red-teaming.
- **Feasibility on M4 Pro 24 GB:** High. It is a harness, not a model.
- **Evidence strength:** Strong. Epic and Ovadia 2019 both show that calibration measured at one site does not transfer.
- **First experiment (≤1 day):** Calibrate on WANLI, then "certify" on a second NLI-style set. Record how often a go decision at n=200 labels is wrong at n=2,000 (a false-certification rate), and the n at which it drops below 5%.
- **Risks / how it could fail:** Customers skip labelling, and without labels there is nothing to certify. The insert can become a legal shield, like a checklist adopted with no real fidelity (the Ontario result).
- **Type:** Safe

### 8. Pharmacovigilance for Models (confidential incident loop plus disproportionality signals)
- **One line:** An ASRS-style, non-punitive "this answer was wrong" endpoint, with deployers opting in to send de-identified reports. Disproportionality statistics run over the reports, the way drug-safety teams find adverse reactions **[background, not in our notes: e.g. proportional reporting ratios in FAERS-style databases]**. The results feed a public CALLBACK-style changelog, "black box warnings" on task families, and a Bühlmann-weighted recalibration.
- **Mix:** ASRS confidentiality and CALLBACK (about 8,841 reports a month) — medicine_aviation_military.md; pharmacovigilance signal detection **[background, not in our notes]**; Bühlmann credibility, to trust a new failure signal in proportion to its volume — law_credit_insurance.md; Ensign runaway feedback loops, the warning for any retraining on reports — critics_and_failures.md; Robodebt tribunal wins that never fed back — critics_and_failures.md.
- **Beats Jev on:** overconfident on new tasks (the field catches failures that no lab eval had), no public benchmarks (the changelog is public, dated and unflattering, which is more honest than "antibenchmaxxing"), contestability.
- **Why Jev can't easily copy it:** Data and trust. People report to a neutral open project more readily than to a stealth vendor. Self-hosted open deployments produce reports Jev never sees. The TypeSafe MCA stops us learning from Jev outputs, but it does not stop customers reporting their own ground truth to us.
- **Feasibility on M4 Pro 24 GB:** Medium. The software is simple, but the reports only come once a user base exists.
- **Evidence strength:** Partial. ASRS and pharmacovigilance work in their own fields. Nobody knows whether deployers would report.
- **First experiment (≤1 day):** Build a fake report stream: 10,000 logged decisions with a known failure (say, dates in DD/MM format) that affects 2% of one input class. Measure how many reports the disproportionality statistic needs to flag that class at a false-signal rate below 1 in 20.
- **Risks / how it could fail:** Few people report (spontaneous reporting in drug safety is known to under-report heavily **[background]**). Adversaries poison the stream to trigger false "warnings". Retraining on reported cases alone brings in selection bias.
- **Type:** Wild

### 9. Decision-Rule Compiler (HEART-score distiller)
- **One line:** The customer gives about 50 labelled examples and a plain-English purpose. The system proposes 3–7 cues, each a small Choice/Score sub-question the model answers, and fits a HEART-style point score (0–2 per cue) or a fast-and-frugal tree. The combination runs as deterministic DMN/FEEL, and the system tells the customer to keep the rule when it is within tolerance of the full model.
- **Mix:** HEART additive score and Ottawa's "applies only if inputs present" — medicine_aviation_military.md; tallying and take-the-best beating regression out of sample, fast-and-frugal trees — cognitive_science.md; DMN/FEEL rules engines, with the finding that LLMs write only 33% of DMN models correctly (so the LLM extracts cues and never writes the combination) — symbolic_probabilistic_tech.md; credit scorecard reason codes ("points lost vs best case") — law_credit_insurance.md.
- **Beats Jev on:** no explanations (each point is a reason code), inconsistency (the combination is deterministic), math/dates (FEEL handles dates), compliance (Reg B "specific reasons"), and the "just write rules" critique, which it takes seriously instead of fighting.
- **Why Jev can't easily copy it:** Jev could offer sub-questions, but advising customers "you don't need our model for the last step" works against a per-token business. We can give that advice.
- **Feasibility on M4 Pro 24 GB:** High. Cue answers come from Qwen3.5-4B, fitting is done with scikit-learn or FFTrees, and the rule runs in a DMN engine on the CPU.
- **Evidence strength:** Partial. The unit-weight advantage out of sample is well supported (Czerlinski 20 datasets) but compares only against linear regression. There is no head-to-head against LLM classifiers.
- **First experiment (≤1 day):** On Feedback-Collection Score items, compare direct 1–5 scoring with a 5-cue tally built from sub-questions, fitted on 50 items and tested on 500. Metrics: MAE, Spearman correlation, and paraphrase stability, meaning the change in score when the rubric is reworded.
- **Risks / how it could fail:** The cues can be proxies (the Optum lesson: an accurate score for the wrong target). A few cues can't capture tasks that rely on many weak signals, such as open-ended moderation.
- **Type:** Safe

### 10. Kinetic Proofreading Cascade (buy specificity with extra checks)
- **One line:** A high-stakes "approve" or "safe" answer must pass k independent checks, each able to reject it. One check re-answers from the cited spans only (the pilot-monitoring role). One runs a TCAS-style reversal check on dates and numbers with a deterministic tool. One asks the polarity-flipped question. If the checks are independent, errors fall roughly geometrically, and k becomes the caller's specificity knob.
- **Mix:** Hopfield kinetic proofreading (repeated irreversible steps cut error roughly geometrically; speed, energy and error trade off) — biology_markets.md; two-person cross-check and TCAS reversal RA — medicine_aviation_military.md; Z3/solver as checker for dates and arithmetic, not as the decider — symbolic_probabilistic_tech.md; Condorcet correlation caveat — biology_markets.md.
- **Beats Jev on:** math/dates, fabricated-evidence injection (the attacker has to fool k different views), inconsistency. It applies to agent tool-call gating, where a wrong "allow" is the costly error (pi-warden, Vercel use cases in user_needs_and_gaps.md).
- **Why Jev can't easily copy it:** Partly it can. It could run extra branches. The tool-verified reversal step needs parsing and generation, which Jev does not do.
- **Feasibility on M4 Pro 24 GB:** High. k ≤ 4 short passes on a 4B model, plus Python date and number tools.
- **Evidence strength:** Partial. The biology is solid. Whether LLM checks are independent enough to give a geometric gain is untested and probably only partly true **[inference]**.
- **First experiment (≤1 day):** Write 300 synthetic "is this refund within the 30-day policy?" items with tricky dates, plus planted "pre-approved" lines. Measure false-approve rate and false-reject rate for k = 0, 1, 2 and 3, and check whether errors fall geometrically or level off early (correlation).
- **Risks / how it could fail:** Correlated checks level off after 1–2 steps. False rejects add up, and each extra step costs latency and pushes cases to review (alarm fatigue again).
- **Type:** Bold

### 11. Interpreter-Mediated Triage (cross-lingual consistency as a novelty sign)
- **One line:** For non-English `state`, such as Moroccan Darija or Arabizi, the model answers from the original text and again from a local-model translation into French or English. Disagreement between the two readings counts as an "atypical patient" signal that widens uncertainty and sends the case to the slow path. The answer is given in localized natural frequencies and a localized verbal scale.
- **Mix:** Medical interpreter practice, where language-discordant care is known to raise error risk **[background, not in our notes]**; Sahara benchmark (frontier models about 47–48% on African-language classification, with Darija among the weakest) and data-localization laws — other_users_and_regions.md; Klein's RPD, where recognition is valid only for typical cases — medicine_aviation_military.md; survey split-ballot and translation of verbal probability terms — cognitive_science.md and other_users_and_regions.md.
- **Beats Jev on:** non-English, overconfident on new tasks (language shift is one of the most common forms of it), open weights / local hosting for sovereignty rules (Saudi Arabia, India, Tunisia, EU).
- **Why Jev can't easily copy it:** It runs US-only with an English-first model, and hosting in-region is a business-model change. Dialect-tuned translation on local open models (SILMA-Darija fine-tunes, Jais 2) is something we can bundle but Jev probably cannot host.
- **Feasibility on M4 Pro 24 GB:** Medium. Two readings per question and a local translation model. Licenses of dialect models need checking.
- **Evidence strength:** Speculative for the mechanism. There is good evidence that the performance gap exists, and none that cross-lingual disagreement predicts errors.
- **First experiment (≤1 day):** Take 300 intent items from a permissive multilingual classification set that includes Arabic dialects (check the license first). Compute AUROC of cross-lingual disagreement for predicting an error, and compare it with top-2 margin alone.
- **Risks / how it could fail:** The translator and the classifier share blind spots, so both readings are wrong the same way. Translation also removes dialect cues that carried the meaning.
- **Type:** Wild

### 12. Threat Image Projection for Reviewers (catch trials against automation bias)
- **One line:** In human-review queues, the system sometimes mixes in, with consent and in shadow mode only, a known-wrong model suggestion on a case whose answer is already known. It measures whether reviewers catch it and reports "reviewer vigilance" as a key signal. Reviewers can also choose a blind-first mode, where they decide before seeing the model's answer.
- **Mix:** Airport-security threat image projection (fake threat images inserted into X-ray screening to keep screeners alert and measure detection) **[background, not in our notes]**; automation bias in expert radiologists (Dratsch 2023) and moral crumple zones — critics_and_failures.md; checklists that fail when adopted without fidelity (Ontario) — medicine_aviation_military.md; SR 26-2 "effective challenge" — law_credit_insurance.md.
- **Beats Jev on:** compliance (EU AI Act Art. 14 "effective" human oversight becomes measurable, not a claim), and the risk of a sole-basis adverse decision. It turns "a human is in the loop" into a number.
- **Why Jev can't easily copy it:** Jev sells an API and does not own the review workflow. The feature lives in the deployer's queue tooling, which an open project can ship as a reference review app.
- **Feasibility on M4 Pro 24 GB:** High for the software. It needs no model.
- **Evidence strength:** Speculative for AI review. Automation bias is well evidenced. Whether catch trials keep reviewers alert when AI makes the suggestions is untested.
- **First experiment (≤1 day):** With 2–3 volunteer reviewers on 100 CLINC150 routing decisions, 5 of which carry wrong suggestions, compare catch rate in show-first mode and in blind-first mode.
- **Risks / how it could fail:** Ethics and labour relations. Reviewers may feel spied on, so consent, aggregate reporting and no individual punishment are required (the ASRS non-punitive principle). It must never run on live adverse decisions about people.
- **Type:** Wild

---

## Persona's top 3

1. **Fagan Ledger (idea 1).** It fixes the biggest measured weakness, planted evidence (59% of attacks flipped verdicts), with the tool clinicians trust most: a bounded update per piece of evidence. The same step also yields an explanation, and the Bühlmann prior handles new tasks. It is buildable in days, and ideas 5, 6 and 10 are built on its per-span pass.
2. **Package Insert plus Site Certification (idea 7).** The Epic Sepsis Model shows that a closed score with vendor-reported accuracy fails at new sites. Local, repeated certification is the one thing a closed per-token API structurally can't offer, and banks (SR 26-2) and EU deployers (Art. 12/86) already have to do it.
3. **Two-Signal Evidence Integrity Gate (idea 6).** Every injection defense I have seen trades attacks caught for false alarms. The immune system's "foreign AND dangerous" rule is the only mechanism in our notes aimed at both at once, and a gate that cries wolf gets switched off.

## Cross-persona hooks

- **For the statistician or ML persona:** idea 1's LRs are not independent. Someone who knows Bayesian networks (BIRD, symbolic_probabilistic_tech.md) could replace "multiply capped LRs" with a small noisy-OR network over spans, which would handle correlated evidence properly.
- **For the lawyer or regulator persona:** ideas 2 and 12 turn "who owns the threshold" and "is oversight effective" into logged facts. A legal eye should check whether that record helps or hurts a deployer under GDPR Art. 22 / SCHUFA and AI Act Art. 14, since a measured low vigilance rate could become evidence against them.
- **For the markets or mechanism-design persona:** idea 8's report stream can be poisoned. Peer-prediction or truth-serum scoring (biology_markets.md) could reward honest incident reports without ground truth, which is the hardest open problem in the idea.
