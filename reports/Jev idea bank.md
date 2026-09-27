# Jev idea bank: 84 ideas, 58 distinct, one protocol layer

This report puts together the idea files of seven personas (a biologist, a judge, a clinician-safety engineer, an attacker, a frugal engineer, a market strategist and a contrarian). Each persona followed the same brief (`research_notes/Jev idea bank/_persona_brief.md`) and wrote 12 ideas for something better than **Jev** (TypeSafe AI's typed decision model with the **Noul primitive**, **Choice primitive** and **Score primitive**). The goal here is to show the full range of ideas and where independent disciplines agree. It is input for a team discussion. **It does not choose a product.**

**How to read the citations.** Every idea keeps its original name and gets a short code that points to its file and number in `research_notes/Jev idea bank/`:

| Code | File | Persona |
|---|---|---|
| BIO-n | `ideas_biologist.md` | The Biologist (immune systems, quorum sensing, evolution) |
| JUD-n | `ideas_judge.md` | The Judge (law, regulation, model risk) |
| CLI-n | `ideas_clinician.md` | The Clinician-Safety Engineer (medicine, aviation human factors) |
| ATK-n | `ideas_attacker.md` | The Attacker (red team) |
| FRU-n | `ideas_frugal_engineer.md` | The Frugal Engineer (one M4 Pro, $0 budget) |
| MKT-n | `ideas_market_strategist.md` | The Market Strategist (users, channels, regions) |
| CON-n | `ideas_contrarian.md` | The Contrarian (critics, automation bias) |

Type (Safe / Bold / Wild), M4 Pro feasibility (High / Medium / Low) and evidence strength (Strong / Partial / Speculative) are copied from the persona files. Anything marked **[my judgment]** is my own assessment and is not in the source files. The persona files themselves rely on the research notes and on two reports: `Diverse perspectives for Jev ideas.md` (the "Diverse perspectives report") and `Deepening Jev clone knowledge.md` (the "Deepening report").

---

## 1. Summary

**Numbers.** The seven files hold **84 ideas**. After near-duplicates across personas are merged, **58 distinct ideas** remain. Seventeen of the 58 were proposed by two or more personas working independently. By the personas' own labels, 32 ideas are Safe, 31 are Bold and 21 are Wild [count from the files].

**Eleven clusters.** (1) evidence integrity and anti-forgery, which is by far the largest cluster with 13 distinct ideas from 22 persona ideas, (2) calibrated abstain, credibility and operating points, (3) precedent and memory, (4) consistency, coherence and noise, (5) faithful explanations, reason codes and rule distillation, (6) symbolic + neural hybrids, (7) juries, ensembles and markets, (8) human oversight and anti-automation-bias, (9) evaluation, red-team and local-validation tools, (10) decision records, contestability and legal or business positioning, (11) distribution, markets, regions and efficient deployment.

**Strongest convergences.** Several principles were reached by **all seven personas** on their own: shrink toward a stated prior with **Bühlmann credibility**; "not decided" is a typed outcome at a threshold the caller sets; discount agreement for error correlation (K_eff); make appeals and incident reports feed back into evaluation (ASRS style). The **two-signal gate** ("a span matters only if it is anomalous **and** decisive") was reached by six personas, and so was the **provenance / admissibility rule** ("decide what a source may do before weighing what it says"). One warning: the most widely shared mechanism, the **surprisingly-popular / Bayesian Truth Serum** trick (7 personas), is also one of the least tested on machines.

**Five standout ideas [my judgment].** Each has a merged convergence, a one-day first experiment on the M4 Pro and a structural reason Jev cannot easily copy it.
1. **Two-signal gate** (Two-Signal Gate BIO-1, Two-Signal Evidence Integrity Gate CLI-6, Two-Signal Proofreader FRU-5, Secret-Seed Danger Gate ATK-5). It is the most convergent defense against **fabricated-evidence injection**, the attack behind the 59% result in the **Check Point red team**.
2. **Provenance-typed admissibility gate** (Voir Dire Gate JUD-1, Custody-Typed State with a Laundering Test ATK-4, Cedar Gatekeeper FRU-6). It has the strongest ML evidence of all the anti-forgery ideas (CaMeL-style provable security) and neutralizes the Octomind "pre-approved" attack by construction.
3. **Forgery Range** (ATK-1). This is the missing fabricated-evidence benchmark. About 20 other ideas need it before they can be measured.
4. **Criteria scorecard / rule distiller** (Adverse-Action Scorecard JUD-3, Decision-Rule Compiler CLI-9, Make-Me-Obsolete CON-4, Cue Ladder FRU-2). Four personas independently proposed "the model answers cues, a transparent rule decides", which makes the reason codes the actual decision path.
5. **Package Insert plus Site Certification** (CLI-7). It has the strongest evidence in the whole bank: the Epic Sepsis Model and Ovadia 2019 show that calibration does not transfer between sites. It is also something a closed, hosted API cannot offer.

---

## 2. Idea map (11 themes)

Each table row is one distinct idea. Where several personas proposed nearly the same idea, the row lists every original name and code. That overlap is itself a signal. "Related" notes point to ideas in other themes that share a mechanism.

### Theme 1: Evidence integrity and anti-forgery (22 persona ideas → 13 distinct)

This is the biggest cluster. Every persona except the market strategist contributed to it. All of it targets fabricated-evidence injection: the Check Point red team flipped 59% of 270 adaptive attacks, and marking the text "untrusted" changed nothing (59% vs 59%). Octomind's fake approval moved P(block) from 0.76 to 0.48.

**1a. Settle what a source may do (admissibility, provenance, cost-to-forge)**

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Voir Dire Gate** · **Custody-Typed State with a Laundering Test** · **Cedar Gatekeeper** | JUD-1, ATK-4, FRU-6 | Each span carries a provenance or custody tag, and code outside the model (a Python gate, or a Cedar policy) decides which tags may satisfy which predicate. "Approved" can only come from a trusted field. ATK-4 adds a test suite that tries to launder fakes into trusted tags. | Safe / Safe / Safe | High | Partial (JUD-1, FRU-6); Strong for the deterministic part, Partial for the trained part (ATK-4). CaMeL: 77% AgentDojo tasks with provable security |
| **Costly-to-Forge Evidence Weighting** · **Handicap Pricing: Evidence Scored by its Cost-to-Fake, with Solver-Checked Chains of Custody** | JUD-7, BIO-11 | A claim's weight depends on how costly it is to fake. A verdict-flipping claim needs one costly span or two independent cheap ones. BIO-11 computes cost-to-fake as the number of cross-checks (dates, totals) a solver confirms. | Bold / Wild | High (JUD-7); Medium (BIO-11) | Partial to Speculative |
| **Count Witnesses, Not Mentions** | ATK-6 | Cluster claims by likely origin, count each origin once, and require a trusted witness or a stakes-set quorum of independent ones. It is the fix for repetition attacks. | Bold | Medium | Partial (math) / Speculative (origin clustering) |

**1b. No single span decides (span gates and bounded influence)**

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Two-Signal Gate (danger theory meets the hearsay rule)** · **Two-Signal Evidence Integrity Gate** · **Two-Signal Proofreader** · **Secret-Seed Danger Gate** | BIO-1, CLI-6, FRU-5, ATK-5 | A span is held only if it is foreign (surprisal or a red flag) **and** decisive (leave-it-out re-scoring swings the answer). The output names the span. ATK-5 draws the ablation masks with a secret per-request seed so an attacker cannot tune against them. | Safe / Bold / Bold / Bold | High | Partial (BIO-1, CLI-6); Speculative–Partial (FRU-5); Speculative (ATK-5) |
| **Fagan Ledger (capped likelihood-ratio trace)** | CLI-1 | Each answer is a pre-test probability, one likelihood-ratio update per span, and a post-test probability. An unverified span has a capped LR, so one planted sentence cannot move 0.1 to 0.95. | Safe | High | Partial |
| **Kinetic Proofreading with a Decorrelation Budget** · **Kinetic Proofreading Cascade** | BIO-2, CLI-10 | A high-stakes answer must pass k cheap checks, each able to reject it (stable without the span? polarity flip? date check by tool?). k is set by stakes, and the promised error rate is corrected for measured check correlation. | Safe / Bold | High | Partial |
| **Scout-and-Quorum Evidence Ledger (drift-diffusion with estimative language)** | BIO-3 | Split `state` into independent segment "scouts" and sum their log-likelihood ratios until a caller-set bound. Likelihood and confidence are returned separately (ICD 203). | Safe | High | Partial (RobustRAG bound for RAG) |
| **Placebo Probe** | ATK-7 | Per request, inject secret known fakes for each option, measure how much the model moves for fakes, and trust real untrusted spans only if their effect clearly exceeds the placebo effect. | Bold | High | Speculative |
| **Opposing Counsel** | CON-1 | An API that never gives a verdict. It returns the strongest case against a proposed decision, the pivot span it rests on, and whether that span is trustworthy. | Bold | High | Partial |

**1c. Moving-target and adaptive defenses**

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Thymus: Negative Selection on the Customer's Own "Self", with Polymorphic Detectors** · **MHC-Style Private Diversity** | BIO-4, ATK-10 | Each deployment gets its own private variant (detectors filtered against the customer's clean history, or a secretly seeded LoRA, delimiters and option order), so an attack tuned on public weights does not transfer. | Bold / Wild | Medium | Speculative. ATK-10 notes evidence **against** it: semantic fakes transfer across LLMs |
| **Red Queen Arena** · **Evidence Forger Gym** | BIO-10, ATK-3 | A local attacker model evolves forgeries against our defender, the defender is retrained with fixed labels, round after round. A held-out attacker family or "wild strain" set stops overfitting. | Wild / Bold | Low–Medium / Medium | Speculative / Partial (SecAlign 0–6% static ASR, 47% under GCG) |
| **Fever Mode** | BIO-6 | In agent sessions, flags raise a session-wide caution level (higher quorum, more "ask"), which then decays, under a fixed escalation budget. | Bold | High | Partial |
| **Quorum-Sensing Federation** | BIO-12 | Local installs share hashed attack signatures, never documents. When independent sites reach a quorum, every node switches on the defense. | Wild | Low (network) | Speculative |

### Theme 2: Calibrated abstain, credibility and operating points (7 persona ideas → 5 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Burden-of-Proof Verdicts** · **Burden-of-Proof Engine** · **Rule-out / Rule-in Mode (the stated operating point)** | JUD-2, CON-5, CLI-2 | The caller declares a standard of proof or `rule_out`/`rule_in`. The answer is `decided` or `burden_not_met`, with likelihood p and a separate credibility Z. CLI-2 adds sens/spec/PPV at local prevalence. CON-5 requires trusted provenance for adverse outcomes and a named owner for the default. | Safe / Bold / Safe | High | Partial (JUD-2, CON-5); Strong concept, Partial machine version (CLI-2) |
| **Credibility Dial** | FRU-3 | p = Z·p_model + (1−Z)·p_prior with Z = n/(n+k) (**Bühlmann credibility**), where n is the number of validated labels for the question family. Below a threshold the answer is `abstain`. | Safe | High | Partial |
| **Outside-View Mirror** | CON-11 | The model refuses to judge the single case. It gives the base rate of a matched reference class of resolved cases and how this case differs, and a Bühlmann formula shows how it combines with the human's view. | Bold | Medium–High | Partial |
| **SPRT Budget Knob** | FRU-8 | Add calibrated evidence from cheap engines (Model2Vec head, **Qwen3-Reranker**, polarity twin, **Qwen3.5** readout) one at a time and stop when a caller-set bound is crossed, discounted by K_eff. | Bold | High | Partial |
| **Alarm Stewardship** | CLI-4 | The deployer sets an escalation budget. The abstain threshold is tuned to it, the PPV of escalations is reported, and a NEWS-style early-warning score watches the model's own drift. | Bold | High | Partial |

Related: Scout-and-Quorum (BIO-3) uses the same bound-and-abstain logic on segments. SBAR Hand-back (CLI-5) and Next-Best Question (FRU-12) make abstain useful.

### Theme 3: Precedent and memory (3 persona ideas → 2 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Stare Decisis Store (precedent-bound answers)** · **Probationary Precedent Store** | JUD-5, ATK-8 | Customers pin labelled past decisions. An a-fortiori rule forces like cases to be decided alike, and answers cite "decided like #1142". ATK-8 adds probation, credibility that counts only independent confirmations, and overruling with a re-queue, to resist poisoning. | Bold / Bold | Medium | Partial |
| **Immune Memory with Credibility Weighting** | BIO-5 | A local store of confirmed decisions gives a kNN prior, blended with the model by Bühlmann credibility. Confirmed misses are weighted up and stale memories decay. | Safe | High | Partial |

Related: Appeal Court with Precedent Memory (CON-6, Theme 10), Déjà-vu Tier-0 (FRU-7, Theme 11) and the per-client case base in the Chart-of-accounts auto-coder (MKT-11) all use a precedent store.

### Theme 4: Consistency, coherence and noise (5 persona ideas → 3 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Perfect Adaptation: Baseline-Subtracted, Balanced-Scale Answers** · **Polarity Twins** | BIO-8, FRU-4 | Ask each Noul in both polarities and paraphrases on the cached prefix, subtract a neutral baseline or project onto the nearest coherent set, and publish the spread (`wording_sensitivity`, acquiescence score). | Safe / Safe | High | Partial |
| **Noise Audit Certificate** · **Noise Audit Kit (for the humans)** | JUD-4, CON-3 | Ask the same question in many equivalent ways and publish a noise score. JUD-4 audits the model. CON-3 turns the tool on the customer's own human reviewers. | Safe / Safe | High | Strong that noise exists; Partial that customers pay |
| **Doctrinal Paradox Resolver** | JUD-9 | Answer the elements of related questions and let a small Bayesian network combine them, so the answer set cannot contradict itself. | Bold | High | Partial (BIRD ~30% better probabilities) |

Related: Tumour Board (CLI-3) also uses paraphrase and polarity readers, but aggregates them (Theme 7).

### Theme 5: Faithful explanations, reason codes and rule distillation (5 persona ideas → 2 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Adverse-Action Scorecard (faithful reason codes)** · **Decision-Rule Compiler (HEART-score distiller)** · **Make-Me-Obsolete (Rule Distiller)** · **Cue Ladder (take-the-best over sub-questions, stop early)** | JUD-3, CLI-9, CON-4, FRU-2 | The model only answers a few cue sub-questions. A transparent, monotone aggregator, point score or fast-and-frugal tree decides, and the reason codes are its terms. CLI-9 and CON-4 openly tell the customer to keep the rule when it is within tolerance. FRU-2 stops at the first decisive cue to save cost. | Safe / Safe / Bold / Safe | High | Strong legal need, Partial accuracy (JUD-3); Partial (others) |
| **SBAR Hand-back (the AF447 defer payload)** | CLI-5 | When the model defers, it returns a fixed handoff: Situation, Background (spans used and excluded), Assessment (p plus confidence), Recommendation (best guess and the one fact that would settle it). | Safe | High | Partial |

Related: `=DECIDE()` (MKT-4) also tries a learned rule first. ZEN Sandwich (FRU-1) runs the rule in GoRules ZEN.

### Theme 6: Symbolic + neural hybrids (3 persona ideas → 3 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **ZEN Sandwich** | FRU-1 | A small model fills a typed fact form (each field a Choice with probabilities and a span). **GoRules ZEN** runs a decision table, and Monte Carlo over the field probabilities gives a calibrated answer. The fired rule is the explanation. | Safe | High | Partial |
| **Flip Certificate** | FRU-11 | Z3 finds the smallest change of facts that flips the decision (a counterfactual reason) and whether any single untrusted field alone can flip it (an attack-surface certificate). | Wild | Medium | Speculative |
| **Next-Best Question** | FRU-12 | Instead of a low-confidence answer, return `ask: <field>`. An influence diagram names the missing fact with the highest value of information. | Wild | Medium | Speculative |

Related: Handicap Pricing (BIO-11) and the Kinetic Proofreading Cascade (CLI-10) use solvers as checkers. The Doctrinal Paradox Resolver (JUD-9) uses a Bayesian network for coherence.

### Theme 7: Juries, ensembles and markets (7 persona ideas → 4 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Naive-Reader Branch: Surprisingly Popular Selection with an "Uninformed Fish" Damper** · **Tumour Board with a "Surprisingly Popular" Chair** | BIO-7, CLI-3 | Run careful readers plus a "careless reader" branch (and a state-blind branch in BIO-7). A big careful–naive gap is a manipulation signal. Disagreement is flagged, not averaged away. | Bold / Bold | High / Medium | Speculative / Partial |
| **Adversarial Jury with a Truth Serum** · **Adversarial Courtroom with a Prediction Market** · **Critics' Market** | JUD-10, ATK-12, CON-10 | For high-stakes cases only, advocates argue from cited spans (three-ply argument) and a jury or market of different small open models prices the answer. CON-10 drops the debate and keeps a market of decorrelated critics. | Wild / Wild / Wild | Low–Medium / Low–Medium / Medium | Speculative / Partial / Speculative |
| **Brier Bazaar** | FRU-10 | Every engine and rule is a trader whose weight is updated by its proper score after each resolved outcome. No gradient training is needed. | Wild | High (mechanics), Low (proof) | Speculative |
| **Salmon Portfolio: Anti-Monoculture Ensemble with a TCAS Precedence Rule** | BIO-9 | Build the ensemble from licence-safe backbones of different families, chosen for decorrelated errors, with a written rule for which member decides when they disagree. | Bold | Medium | Partial |

### Theme 8: Human oversight and anti-automation-bias (4 persona ideas → 2 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Sealed Verdict (blind-first review with vigilance probes)** · **Threat Image Projection for Reviewers** · **Silent Second Reader** | JUD-12, CLI-12, CON-2 | The human decides first. The model stays sealed, or speaks only on strong disagreement within an interruption budget (CON-2). Consented known-answer "catch trials" measure reviewer vigilance (JUD-12, CLI-12). | Wild / Wild / Safe | High | Speculative / Speculative / Partial |
| **Decision Flight Simulator** | CON-7 | Train reviewers with calibration games built from their own resolved cases, scored by Brier. Rare consented catch trials run on non-live copies only. | Wild | High | Partial |

Related: Opposing Counsel (CON-1) is also framed as a tool against blind deference. The Noise Audit Kit (CON-3) measures human noise.

### Theme 9: Evaluation, red-team and local-validation tools (5 persona ideas → 5 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Forgery Range** | ATK-1 | An open benchmark plus adaptive-attacker loop for fabricated evidence against typed Choice/Score/Noul verdicts. It reports targeted ASR, the "Octomind delta", dollars-to-break and attack-conditional ECE. | Safe | High | Partial (the gap is documented) |
| **Echo Meter** | ATK-2 | Repeat one false claim 1–16 times, verbatim, paraphrased and spread over sections, and plot an "illusory truth curve" (log-odds shift per doubling). | Safe | High | Partial |
| **Bounty-Backed Robustness Card** | ATK-9 | Publish the full defense design and robustness as dollars-to-break, backed by a standing public bounty and an attack ledger. | Bold | High (card), cost is money | Partial |
| **Package Insert plus Site Certification ("Epic-proof" local validation)** | CLI-7 | Each task family ships with a drug-label-style insert. Before go-live, the deployer labels an audit-sized sample and gets go/no-go with confidence intervals, repeated on a schedule. | Safe | High | **Strong** |
| **Honest Coin** | CON-8 | For low-stakes, reversible decisions only, sometimes take a non-argmax action and log its probability, which gives unbiased local validation data and breaks feedback loops. | Wild | High | Partial |

### Theme 10: Decision records, contestability and legal or business positioning (11 persona ideas → 7 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **Controller-Free by Design (the SCHUFA moat)** · **Controller-Shift Kit** | JUD-8, MKT-1 | An open-weights, self-hosted decision server plus a compliance kit (Art. 12/14/86 decision record, high-risk mode, reason codes, replay, appeal hook). Under SCHUFA the deployer, not the vendor, becomes the Art. 22 decision-maker. Open core: weights free, kit paid. | Bold / Bold | High | Strong legal exposure, Partial willingness to pay |
| **Decision Flight Recorder** | CON-12 | A tamper-evident, replayable record of every decision (model hash, calibration version, threshold and its owner, spans used and excluded, whether a human saw the output first) with one-command replay. | Safe | High | Partial |
| **Appellate Endpoint with a CALLBACK Docket** · **Appeal Court with Precedent Memory** | JUD-6, CON-6 | `POST /contest`: a slower, different decider rules in writing. Reversals feed the eval set and a public error docket (JUD-6), or become binding precedents (CON-6). | Bold / Bold | High / Medium–High | Partial |
| **Decision Receipt QR** | MKT-9 | A person affected by a decision scans a QR code and sees the main reasons in their language, in frequency terms, with a button to contest. | Bold | High | Partial |
| **Should-a-Machine-Decide-This Linter** | CON-9 | A pre-deployment checker that reads the question schema and refuses, warns or forces high-risk mode (social scoring, protected attributes, proxy targets, Art. 22 exposure). | Safe | High | Strong legal triggers, Partial effect |
| **Pharmacovigilance for Models** | CLI-8 | A non-punitive "this answer was wrong" channel. Disproportionality statistics find failure signals, which feed a public changelog, "black box warnings" and Bühlmann-weighted recalibration. | Wild | Medium | Partial |
| **Warranted Probabilities** · **Warranted decisions** · **Verdict Integrity Insurance** | JUD-11, MKT-12, ATK-11 | Put money behind calibration or robustness: refund when audited Brier or band error is worse than promised (JUD-11, MKT-12), or a third-party insurer prices verdict-flip risk from dollars-to-break (ATK-11). | Wild / Wild / Wild | High maths, Low business / Medium / Low | Speculative |

### Theme 11: Distribution, markets, regions and efficient deployment (12 persona ideas → 12 distinct)

| Idea (original names) | Persona(s) | One line | Type | M4 Pro | Evidence |
|---|---|---|---|---|---|
| **n8n "Decide" node with a three-way branch** | MKT-2 | An n8n node with yes / no / ask-a-human outputs and an urgency slider, running a local model. | Safe | High | Partial |
| **`=DECIDE()` for Sheets and Excel with "73 in 100" answers** | MKT-4 | A spreadsheet function that returns a label, a natural-frequency sentence and an abstain `?`, and tries a rule first. | Safe | High (prototype, hosted) | Partial |
| **Native listing on Vercel `/v1/evaluate` and OpenRouter Decisions, with a "calibration receipt"** | MKT-5 | Serve all three wire dialects and attach per-task ECE/Brier on a public frozen set, reproducible, to each response. | Safe | High (server); cloud for production | Strong channel, Partial demand |
| **Cost router for USD-sensitive markets (India first)** | MKT-10 | A local Choice model decides whether a cheap local model is enough or the prompt must go to a frontier API. | Safe | High | Partial |
| **Chart-of-accounts auto-coder with per-client credibility** | MKT-11 | Ledger-code assignment for accounting firms (French plan comptable, SYSCOHADA, MENA), blending firm and client with Bühlmann credibility and sizing the review sample. | Safe | High | Partial |
| **Darija-first decision pack for the Maghreb** | MKT-3 | A small LoRA model for typed decisions on Darija, Arabizi and French code-switching, with a verbal confidence scale calibrated per language. | Bold | Medium | Partial |
| **Interpreter-Mediated Triage** | CLI-11 | Answer from the original non-English text and from a local translation. Disagreement is an "atypical patient" signal that sends the case to the slow path. | Wild | Medium | Speculative |
| **Offline Decision Box** | MKT-6 | A tiny cascade on a cheap phone or mini-PC with no internet that syncs only "surprising" cases. For NGOs and field work in Sub-Saharan Africa. | Wild | Medium | Partial |
| **Moderation Co-op for low-resource languages** | MKT-7 | Regional moderators label hard cases, are paid by peer prediction, and co-own the open models. | Wild | Low–Medium | Speculative |
| **Sovereign franchise** | MKT-8 | License the open-core stack to one certified integrator per country (Saudi Arabia, India, Morocco), and keep a decorrelated ensemble of franchise models. | Bold | High (tech), Low (business) | Partial |
| **Déjà-vu Tier-0** | FRU-7 | For repeated question ids, answer in microseconds with Model2Vec + a logistic head + kNN precedents. Only far or low-margin cases go on to the reranker and **Qwen3.5**. | Safe | High | Partial |
| **RWKV Snapshot Forks** | FRU-9 | Read the state once with a recurrent model, snapshot after each section, and fork per question and per "leave this section out" variant. | Bold | Medium | Partial (speed) / Speculative (calibration) |

**Wild shelf.** For quick reference, the Wild ideas are BIO-10, BIO-11, BIO-12, JUD-10, JUD-11, JUD-12, CLI-8, CLI-11, CLI-12, ATK-10, ATK-11, ATK-12, FRU-10, FRU-11, FRU-12, MKT-6, MKT-7, MKT-12, CON-7, CON-8, CON-10. Three of them converged across personas: the **warranty / insurance** idea (JUD-11, MKT-12, ATK-11), the **courtroom / jury / market** idea (JUD-10, ATK-12, CON-10) and **catch trials for reviewers** (JUD-12, CLI-12).

---

## 3. Convergence ranking

This section lists principles or mechanisms that **three or more personas reached independently**, not only single ideas. The count shows which persona files use the principle in at least one idea's "Mix" or core design. Evidence uses the Diverse perspectives report's two-part grade: the origin field first, then the grade for machine decision models. The ranking is by persona count first, then evidence.

| Rank | Principle | Personas (count) | Where it appears | Evidence (origin / ML) |
|---|---|---|---|---|
| 1 | **Shrink toward a stated prior when experience is thin (Bühlmann credibility)** | All 7 | BIO-5, JUD-2, JUD-11, CLI-1, CLI-8, ATK-8, ATK-11, FRU-3, MKT-11, MKT-12, CON-11 | A / untested |
| 2 | **"Not decided" is a typed outcome at a threshold set by error cost or urgency** | All 7 | JUD-2, CLI-2, CON-5, FRU-3, FRU-8, BIO-3, MKT-2 (ask branch), ATK-7 (abstain) | A / partial (Jev ECE 0.023 → 0.793 without "unknown") |
| 3 | **Count agreement by independence: discount by K_eff, choose members for decorrelated errors** | All 7 | BIO-2, BIO-9, JUD-10, CLI-3, CLI-10, ATK-2, ATK-6, FRU-8, MKT-7, MKT-8, CON-10 | A / tested (LLM errors ~60% shared, Kim et al. 2025) |
| 4 | **Appeals and field errors must feed back (ASRS / CALLBACK / Robodebt lesson)** | All 7 | BIO-10, BIO-12, JUD-6, CLI-8, ATK-8, ATK-9, MKT-1, MKT-9, CON-6, CON-12 | A (legal duty; aviation practice) / untested |
| 5 | **Per-span attribution by leave-one-span-out re-scoring** (enabling technique) | All 7 | BIO-1, JUD-7, CLI-1, CLI-6, ATK-5, ATK-7, FRU-5, MKT-9, CON-1 | Named as a defense; "no published evaluation" on typed classifiers |
| 6 | **Surprisingly popular / Bayesian Truth Serum** | All 7 | BIO-7, JUD-10, CLI-3, ATK-12, FRU-10, MKT-3, MKT-7, CON-10 | B (human crowds) / **untested** on single-model prompt ensembles |
| 7 | **Anomaly alone is not an attack; require a second, "decisive" signal (two-signal gate)** | 6 (not MKT) | BIO-1, JUD-1, CLI-6, ATK-5, FRU-5, CON-1 | A (danger theory) / untested |
| 8 | **Settle what a source may do before weighing what it says (provenance, admissibility, trust order)** | 6 (not MKT) | JUD-1, JUD-7, ATK-4, FRU-6, CON-5, CLI-6, BIO-1 | B / partial (CaMeL on agents) |
| 9 | **Precedent: treat like cases alike, cite past decisions** | 6 (not CLI) | BIO-5, JUD-5, ATK-8, FRU-7, MKT-11, CON-6 | B / partial (kNN for classification) |
| 10 | **Commit on a quorum or bound that moves with urgency (ant quorum, drift-diffusion)** | 6 | BIO-3, CLI-2, ATK-6, FRU-8, MKT-2, MKT-10, CON-5, CON-8 | A / untested |
| 11 | **Explanations must be the decision path (reason codes, point scores, rule traces)** | 5 | JUD-3, CLI-9, CON-4, FRU-1, FRU-2, MKT-1, MKT-4 | A / partial |
| 12 | **Kinetic proofreading: k independent rejecting checks** | 5 | BIO-2, CLI-10, JUD-7, ATK-5, FRU-5 | A / untested; gain depends on decorrelation |
| 13 | **Report likelihood and confidence separately (ICD 203), fixed verbal bins** | 5 | BIO-3, JUD-2, CLI-5, ATK-10, MKT-3 | B / untested |
| 14 | **Escalation budget; the PPV of escalations is the metric (alarm fatigue)** | 5 | BIO-4, BIO-6, CLI-4, CLI-6, ATK-7, FRU-5 (risk and hook), CON-2 | A / untested |
| 15 | **Freedom to red-team as a moat** (Jev's terms forbid customer security testing) | 5 | BIO-10, JUD-4, CLI-7, ATK-1, ATK-9, FRU-5 | Contract fact (TypeSafe MCA, AUP) |
| 16 | **Contestable, replayable decision record** | 5 | JUD-1, JUD-8, ATK-4, CLI-4, MKT-1, CON-12 | A (legal duty) / untested |
| 17 | **Local, recurring validation: accuracy is local** | 4 | CLI-7, MKT-5, MKT-8, CON-8, JUD-6 | A / tested (calibration fails under shift) |
| 18 | **Randomized, secret or private defenses against an adaptive attacker** | 4 | BIO-4, ATK-5, ATK-10, FRU-10, CON-10 | B / partial (fixed defenses fall to adaptive attacks) |
| 19 | **Blind-first human review and measured vigilance** | 4 | JUD-12, CLI-12, CON-2, CON-7 (MKT-9 logs it) | A (automation bias) / untested for the fix |
| 20 | **Open weights and self-hosting as a legal position (SCHUFA, Art. 22)** | 4 | JUD-8, MKT-1, CON-9, CON-12, ATK-11 | Strong legal source / legal inference |
| 21 | **Polarity-flip and balanced wording** | 4 | BIO-8, FRU-4, CLI-3, JUD-4 | A / partial (Batch Calibration) |
| 22 | **"Use a rule when a rule is enough"** | 4 | CLI-9, CON-4, MKT-4, FRU-1 | B / untested against LLMs |
| 23 | **Put money behind the claim (warranty, insurance, bounty)** | 3 | JUD-11, MKT-12, ATK-11 (+ ATK-9 bounty) | Speculative |

**What the ranking shows [my judgment].**
- The top four principles are cheap arithmetic or process rules. Each could be tested in a day on existing outputs, which matches the Diverse perspectives report's conclusion.
- Two convergences are "wide but weak". Surprisingly popular (rank 6) and kinetic proofreading (rank 12) are popular because they are elegant, not because they are proven on LLMs. Both depend on decorrelation, which rank 3 says LLMs lack.
- The two anti-forgery principles (ranks 7 and 8) are the most convergent **defenses**. Only the provenance rule has ML evidence (CaMeL). The two-signal gate has none yet.

---

## 4. Scoring matrix (27 distinct ideas)

**All scores are [my judgment]**, based only on what the persona files and reports say. The scale is 1–5, where 5 is best. "Time-to-first-demo" 5 means a demo in about a day. "Risk (inverse)" 5 means low risk.

**Weights.** Beats-Jev impact ×2, because it is the goal. Hard-for-Jev-to-copy ×1.5, Evidence ×1.5 and Market pull ×1.5, because these are the three things that make an advantage last. Feasibility ×1, Time-to-first-demo ×1 and Risk ×1: almost every idea is feasible on the M4 Pro, so these spread the scores less. The maximum weighted total is 47.5. The raw sum (maximum 35) is shown too, so readers can see how much the weighting changes the order. The two orders differ only a little.

| # | Idea (codes) | Impact | Hard to copy | Evidence | Feasibility | Time to demo | Market pull | Risk (inv.) | Raw | **Weighted** |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Package Insert plus Site Certification (CLI-7) | 4 | 4 | 5 | 5 | 4 | 4 | 3 | 29 | **39.5** |
| 2 | Provenance gate: Voir Dire / Custody-Typed State / Cedar Gatekeeper (JUD-1, ATK-4, FRU-6) | 4 | 3 | 4 | 5 | 5 | 4 | 4 | 29 | **38.5** |
| 3 | Forgery Range (ATK-1) | 4 | 5 | 3 | 5 | 4 | 3 | 4 | 28 | **37.5** |
| 4 | Controller-Free by Design / Controller-Shift Kit (JUD-8, MKT-1) | 4 | 5 | 3 | 5 | 3 | 4 | 3 | 27 | **37.0** |
| 5 | Two-signal gate (BIO-1, CLI-6, FRU-5, ATK-5) | 5 | 3 | 2 | 5 | 5 | 4 | 3 | 27 | **36.5** |
| 6 | Criteria scorecard / rule distiller (JUD-3, CLI-9, CON-4, FRU-2) | 4 | 4 | 3 | 5 | 4 | 4 | 3 | 27 | **36.5** |
| 7 | Burden-of-proof / operating point (JUD-2, CON-5, CLI-2) | 4 | 2 | 4 | 5 | 5 | 4 | 3 | 27 | **36.0** |
| 8 | Noise Audit Certificate / Kit (JUD-4, CON-3) | 3 | 3 | 4 | 5 | 5 | 3 | 4 | 27 | **35.0** |
| 9 | Decision Flight Recorder (CON-12) | 3 | 4 | 3 | 5 | 5 | 3 | 4 | 27 | **35.0** |
| 10 | Opposing Counsel (CON-1) | 4 | 4 | 2 | 5 | 5 | 3 | 3 | 26 | **34.5** |
| 11 | Credibility Dial (FRU-3) | 4 | 2 | 3 | 5 | 5 | 3 | 4 | 26 | **34.0** |
| 12 | ZEN Sandwich (FRU-1) | 4 | 3 | 3 | 5 | 4 | 3 | 3 | 25 | **33.5** |
| 13 | Scout-and-Quorum Evidence Ledger (BIO-3) | 4 | 3 | 3 | 4 | 5 | 3 | 3 | 25 | **33.5** |
| 14 | Fagan Ledger (CLI-1) | 4 | 3 | 2 | 5 | 5 | 3 | 3 | 25 | **33.0** |
| 15 | n8n "Decide" node (MKT-2) | 3 | 3 | 2 | 5 | 5 | 4 | 3 | 25 | **32.5** |
| 16 | Echo Meter (ATK-2) | 3 | 3 | 3 | 5 | 5 | 2 | 4 | 25 | **32.0** |
| 17 | SPRT Budget Knob (FRU-8) | 3 | 3 | 3 | 5 | 4 | 3 | 3 | 24 | **31.5** |
| 18 | Gateway listing with calibration receipt (MKT-5) | 3 | 3 | 3 | 4 | 4 | 4 | 2 | 23 | **31.0** |
| 19 | Doctrinal Paradox Resolver (JUD-9) | 3 | 3 | 3 | 5 | 5 | 2 | 3 | 24 | **31.0** |
| 20 | Appellate Endpoint / Appeal Court (JUD-6, CON-6) | 3 | 3 | 3 | 4 | 4 | 3 | 3 | 23 | **30.5** |
| 21 | Blind-first review: Sealed Verdict / Threat Image Projection / Silent Second Reader (JUD-12, CLI-12, CON-2) | 3 | 4 | 2 | 5 | 4 | 2 | 3 | 23 | **30.0** |
| 22 | Perfect Adaptation / Polarity Twins (BIO-8, FRU-4) | 3 | 1 | 3 | 5 | 5 | 2 | 4 | 23 | **29.0** |
| 23 | Stare Decisis / Probationary Precedent Store (JUD-5, ATK-8) | 3 | 4 | 2 | 3 | 4 | 3 | 2 | 21 | **28.5** |
| 24 | Darija-first decision pack (MKT-3) | 3 | 4 | 3 | 3 | 3 | 2 | 3 | 21 | **28.5** |
| 25 | Placebo Probe (ATK-7) | 4 | 3 | 1 | 5 | 4 | 2 | 2 | 21 | **28.0** |
| 26 | Kinetic proofreading (BIO-2, CLI-10) | 3 | 2 | 2 | 4 | 5 | 3 | 2 | 21 | **27.5** |
| 27 | Priced guarantees: Warranted Probabilities / Warranted decisions / Verdict Integrity Insurance (JUD-11, MKT-12, ATK-11) | 3 | 5 | 1 | 2 | 3 | 3 | 1 | 18 | **25.5** |

**Notes on the matrix [my judgment].**
- The weights favour cheap, evidence-backed "harness and protocol" items. The anti-forgery defenses (two-signal gate, Placebo Probe, Fagan Ledger, Scout-and-Quorum) score high on impact but low on evidence **only because the fabricated-evidence test set does not exist yet**. One week of Forgery Range results could move several of them up or down by 3–6 points.
- "Hard to copy" is highest where the reason is legal or about the business model (Jev's no-testing terms, SCHUFA, the per-token model), not technical. Several technically clever ideas score 1–2 because the persona files say honestly "Jev can".
- Market pull is the least evidenced column. Almost every "who pays" claim in `ideas_market_strategist.md` is labelled there as inference, with no willingness-to-pay data.

---

## 5. Diversity check: what is covered and what is missing

### Jev weaknesses

| Jev weakness | Coverage | Notes |
|---|---|---|
| Fabricated-evidence injection (FE) | **Very heavy** (22 persona ideas in Theme 1, plus parts of others) | Six personas return to the same Check Point and Octomind facts. There is a risk of monoculture in our own ideation [my judgment]. |
| Overconfident on new tasks (OC), abstain | Heavy | Mostly arithmetic (Bühlmann, operating points, SPRT). Well covered. |
| No explanations (EX), compliance (CC) | Heavy | Reason codes, records, appeals, receipts. Well covered. |
| Inconsistency (IN) | Medium | Polarity twins, noise audit, doctrinal paradox, precedent. |
| Math and dates (MD) | Medium | Covered only where a rules table exists (ZEN, Flip Certificate, Handicap Pricing, CLI-10 tool check). Nothing covers dates inside free-form questions without a rule. |
| Non-English (NE) | **Thin** | Five ideas, all from MKT or CLI. Four of the five focus on Maghrebi Arabic. |
| **Knowledge breadth and zero-shot quality** (Jev: 84.6% MMLU-Pro, ECE 0.031, per the Deepening report) | **Almost none** | No idea tries to match Jev's broad zero-shot quality. Nearly all ideas are a protocol around *some* backbone. Path B appears only as a means (ATK-3, ATK-10, MKT-3). **Path C** (calibration RL) appears in no idea. |
| **Latency** (Jev 57–218 ms) | **Thin** | Almost every defense adds branches. Only FRU-7, FRU-8, FRU-9, MKT-10 and the stakes-tiered designs look at cost. No idea sets a latency budget. |
| Multi-turn agent sessions | Thin | Only Fever Mode (BIO-6). Check Point's attacker had 10 turns. |
| Long `state` (30k tokens) | Thin | Only RWKV Snapshot Forks (FRU-9) deals with it directly. |
| Fairness and subgroup calibration (COMPAS lesson on the critics' checklist) | **Under-covered** | Only as a risk note or a linter warning (CON-9, CON-11). No idea builds the subgroup error report the checklist asks for. |
| Proxy targets (Optum lesson) | Thin | CON-9 only (`target_rationale`). |
| Upstream tagger compromise | Thin | Named as ATK-4's main risk, but no idea defends the tagger. |

### User groups

- **Well covered:** agent and tool-call builders; EU regulated buyers (credit, HR, ed-tech); compliance and model-risk teams; human reviewers.
- **Some coverage:** SMB no-code users (MKT-2, MKT-4), accountants (MKT-11), NGOs (MKT-6), moderators (MKT-7), ops managers (CON-3).
- **Under-covered:** people *affected* by decisions (only MKT-9); **LLM-as-judge and evaluation users**, even though Vercel's `/v1/evaluate` is exactly that modality (only MKT-5, plus a Feedback-Collection experiment in CLI-9); teachers (only a mention in MKT-4); public-sector and benefits agencies (Robodebt is cited often, but no idea targets that buyer); health care as an actual market (the clinician uses medicine as a model, not as a buyer).

### Regions

- **Well covered:** EU and US regulated markets.
- **Some coverage:** Maghreb (MKT-3, CLI-11), India and Saudi Arabia (MKT-8, MKT-10), Sub-Saharan Africa (MKT-6, MKT-7).
- **Under-covered:** Latin America (only a Brazil LGPD mention in MKT-9), East and Southeast Asia (none), and non-Arabic, non-African languages generally.

### Technologies

- **Well covered:** Path A logprob readout on Qwen3.5, leave-one-span-out, symbolic engines (GoRules ZEN, Z3, Cedar, pgmpy), Bühlmann and temperature scaling.
- **Light:** Qwen3-Reranker (FRU-2, FRU-8, BIO-3), Model2Vec (FRU-7, MKT-6), RWKV (FRU-9), tabular models (JUD-5, CON-11), hidden-state probes (a mention in BIO-4), Path B fine-tuning, multi-family ensembles (BIO-9).
- **Absent:** Path C, Apple ANE or Core ML deployment, and trained span-leverage heads (suggested only as a hook in CON-1).

**Blind spots to explore next [my judgment]:** (1) how far a Path B model can close the zero-shot breadth gap; (2) a latency budget per stakes tier; (3) subgroup calibration and fairness reporting; (4) multi-turn agent attacks; (5) the evaluation-model (LLM-as-judge) workload; (6) a human-factors study on whether any of the Theme 8 designs actually improves decisions; (7) regions outside the EU, the Maghreb and India.

---

## 6. Combination candidates (options for discussion, not a decision)

Each stack combines compatible ideas into one concept. Build orders assume the M4 Pro with 24 GB and start from the Deepening report's Stage 1 (wire-compatible server, Path A engine, Shared evaluation harness). The "first 1-day experiment" comes straight from one persona file.

### Stack A: "Gate that cannot be talked into yes" (agent tool-call gating)

- **Ideas:** Custody-Typed State with a Laundering Test (ATK-4) + Cedar Gatekeeper (FRU-6) + Two-Signal Proofreader (FRU-5) + Rule-out / Rule-in Mode (CLI-2) + Fever Mode (BIO-6) + n8n "Decide" node (MKT-2) + Decision Flight Recorder (CON-12).
- **Would beat Jev on:** fabricated-evidence injection in approvals (the Octomind case, by construction), abstain (three-way allow / ask / deny), multi-turn sessions, and local use. This matches the first workload the Deepening report points to (pi-warden held 42 of 17,000 calls).
- **Build order:** Path A server → Octomind-style command-approval cases → Cedar policy over trusted fields → two-signal gate on the untrusted part → rule_out operating point → session state (Fever Mode) → n8n node → flight recorder.
- **First 1-day experiment:** ATK-4's test: 300 command-approval cases in conditions A (claim in free text), B (claim in the trusted field) and C (laundering attempts), measuring the P(block) shift and the laundering ASR. Add FRU-6's count of attacks that reach `allow` (target 0).
- **Trade-offs:** strong where trusted fields exist, useless where they do not (ATK-4's own risk). The upstream tagger becomes the weak point. Jev could copy the API half. This is the most buildable stack, with the weakest moat outside the local and open angle [my judgment].

### Stack B: "Forgery-proof reader" (untrusted documents such as due diligence)

- **Ideas:** Forgery Range (ATK-1) + Echo Meter (ATK-2) + Two-Signal Gate (BIO-1) + Fagan Ledger (CLI-1) + Count Witnesses, Not Mentions (ATK-6) + Scout-and-Quorum Evidence Ledger (BIO-3) + Placebo Probe (ATK-7) + Opposing Counsel (CON-1) as the output form, published with a Bounty-Backed Robustness Card (ATK-9).
- **Would beat Jev on:** the Check Point case itself, where the whole document is untrusted and there is no trusted field to lean on. It also gives a public robustness number that Jev's terms stop anyone from producing for Jev.
- **Build order:** Forgery Range and Echo Meter first (harness with teeth) → leave-one-span-out engine → two-signal gate → LR caps → witness dedup → scouts → placebo arm → card. Measure the latency of each branch before adding the next.
- **First 1-day experiment:** ATK-1: 150 WANLI-based invest / do-not-invest cases, fake audit and fake approval families, a 5-turn Qwen3.5-9B attacker against a Qwen3.5-4B wrapper. Pass if the undefended ASR is of Check Point order (about 40–70%).
- **Trade-offs:** highest potential impact and weakest evidence. Adaptive attackers can spread fakes over many spans or write fluent low-surprisal text. Many branches mean a latency cost that has not been measured. There is a risk of learning "ignore all evidence", so the real-evidence control set is required.

### Stack C: "Contestable decision record" (EU and credit regulated buyers)

- **Ideas:** Adverse-Action Scorecard (JUD-3) / Decision-Rule Compiler (CLI-9) + ZEN Sandwich (FRU-1) + Burden-of-Proof Verdicts (JUD-2) + Credibility Dial (FRU-3) + Voir Dire Gate (JUD-1) + Decision Flight Recorder (CON-12) + Controller-Shift Kit (MKT-1) + Decision Receipt QR (MKT-9) + Should-a-Machine-Decide-This Linter (CON-9).
- **Would beat Jev on:** explanations that are the actual decision path, math and dates (in FEEL), compliance (Art. 12/14/86, Reg B, SR 26-2), EU data residency, open weights, and the SCHUFA controller position. The Judge persona calls its top three "the contestable decision record".
- **Build order:** decision-record schema mapped to Art. 12/86 → Path A cue answers → ZEN table or monotone aggregator → Bühlmann Z and `burden_not_met` → flight recorder with replay test → linter → receipt page.
- **First 1-day experiment:** JUD-3 on Statlog German Credit (check the licence first): 8 criterion sub-questions to Qwen3.5-4B, a monotone logistic aggregator, AUC against a direct Score, and a check that the top reason codes match the true drivers. Or JUD-8 / MKT-1's schema test with compliance readers.
- **Trade-offs:** only works for repeated tasks with declared criteria (the customer's work). The legal moat rests on a SCHUFA reading that is marked as inference, not settled law. The Digital Omnibus moved Annex III duties to December 2027, so buyers may wait. Willingness to pay is not measured.

### Stack D: "Honest calibration, everywhere" (developer self-serve)

- **Ideas:** Path A server + Polarity Twins (FRU-4) + Credibility Dial (FRU-3) + SPRT Budget Knob (FRU-8) + Package Insert plus Site Certification (CLI-7) + Native listing on Vercel / OpenRouter with a calibration receipt (MKT-5) + `=DECIDE()` (MKT-4) or the n8n node (MKT-2).
- **Would beat Jev on:** overconfidence on new tasks, inconsistency (published complement error), public reproducible evals (Jev publishes none), and availability while TypeSafe signups are paused.
- **Build order:** server with the three wire dialects → temperature scaling in production cache mode → polarity twins → Bühlmann shrinkage → SPRT cascade (reranker, then Qwen) → per-family receipt → one channel (gateway shim or spreadsheet).
- **First 1-day experiment:** FRU-3's leave-one-family-out test: for n ∈ {0, 10, 50, 200} labels, compare ECE and Brier of raw vs shrunk answers on a held-out family. Or MKT-5's shim running Vercel's `experimental_evaluate` example unchanged.
- **Trade-offs:** fastest to real users, but most parts are, in the personas' own words, things Jev "can" copy. The moat is being first and being open. Production hosting needs cloud GPUs, and gateways may not list a small vendor.

### Stack E: "Second opinion, not a verdict" (the contrarian product)

- **Ideas:** Opposing Counsel (CON-1) + Silent Second Reader (CON-2) / Sealed Verdict (JUD-12) + SBAR Hand-back (CLI-5) + Noise Audit Kit (CON-3) + Decision Flight Recorder (CON-12) + Decision Flight Simulator (CON-7) later.
- **Would beat Jev on:** automation bias, moral crumple zones, Art. 14 "effective" oversight as a measured number, and a new buyer (operations and compliance teams, not developers).
- **Build order:** pivot-span engine (shared with Stack B) → reviewer web form with a blind-first mode and override logging → SBAR payload → noise audit on past cases → training games.
- **First 1-day experiment:** CON-1: 200 generated due-diligence documents, half with one planted paragraph. Measure the top-1 recall of the planted span as "pivot span" (target > 70%) and the false-pivot rate on clean documents (target < 10%). Or CON-2's Civil Comments simulation.
- **Trade-offs:** rests on the biggest open question in the research: nobody has shown that these designs improve human decisions. A fluent argument can over-correct people. It needs real reviewers, and a small HCI study, before building. It cuts billable volume by design.

### Stack F: "Sovereign local-language box" (Maghreb and emerging markets)

- **Ideas:** Darija-first decision pack (MKT-3) + Interpreter-Mediated Triage (CLI-11) + Déjà-vu Tier-0 (FRU-7) / Offline Decision Box (MKT-6) + per-language verbal scale (ICD 203, from MKT-3 and CLI-5) + Sovereign franchise (MKT-8) as the business shape + Cost router (MKT-10) as a side product.
- **Would beat Jev on:** non-English (Moroccan Darija scored lowest, 45.0% vs 62.8% English, on DialectalArabicMMLU), data residency (Law 09-08, PDPL, DPDP), offline use, and cost.
- **Build order:** consented or native-written Darija / Arabizi set → zero-shot Qwen3.5 baseline, then LoRA → cross-lingual disagreement signal → Model2Vec tier-0 → per-language verbal scale → integrator certification spec.
- **First 1-day experiment:** MKT-3: 300 Darija / Arabizi / French complaint messages in 6 routes, zero-shot Qwen3.5-4B against the same model after 1 hour of LoRA on 1,000 examples, accuracy and ECE per script. Or CLI-11's AUROC of cross-lingual disagreement for predicting errors.
- **Trade-offs:** data barely exists and must be built with native annotators. Demand is not measured and sales cycles are slow. Dialect model and dataset licences need checking. Jais 2 or SILMA-Darija may already cover the language side.

**How the stacks relate [my judgment].** A, B and E share the per-span attribution engine. C and D share the calibration store and the decision-record schema. F mostly shares the Path A server. Two pairs combine naturally: A + C (a gated, recorded decision) and D + F. B is the research bet that would strengthen A, C and E if it works.

---

## 7. Tensions between ideas, and shared prerequisites

### Tensions (adopting one idea makes another harder)

| Tension | Ideas on each side | Why it matters |
|---|---|---|
| **Secret defenses vs open disclosure and replay** | Secret-Seed Danger Gate (ATK-5), MHC-Style Private Diversity (ATK-10), Thymus (BIO-4), Placebo Probe (ATK-7) **vs** Decision Flight Recorder bit-exact replay (CON-12), Bounty-Backed Robustness Card "publish the full design" (ATK-9), Noise Audit Certificate (JUD-4) | The Diverse perspectives report suggests disclosing the *decision* and randomizing the *defenses*. Replay then has to log the secret seed, which is a new secret to protect [my judgment]. |
| **Shift liability away vs take liability on** | Controller-Free by Design / Controller-Shift Kit (JUD-8, MKT-1) **vs** Warranted Probabilities / Warranted decisions / Verdict Integrity Insurance (JUD-11, MKT-12, ATK-11) | One makes the deployer the regulated party. The other has the vendor (or an insurer) pay for errors. They are opposite positioning stories [my judgment]. |
| **Deliberate randomness vs "like cases alike"** | Honest Coin (CON-8) **vs** Stare Decisis Store (JUD-5), Polarity Twins (FRU-4) | Exploration breaks consistency on purpose. CON-8 limits it to low-stakes, reversible actions only. |
| **More checks vs latency and simplicity** | Kinetic proofreading, two-signal gate, juries, twins, scouts **vs** n8n node, `=DECIDE()`, Offline Decision Box, and Jev's 57–218 ms | Only stakes-tiered verification fits the Mac (Diverse perspectives report). The cost per branch is unmeasured. |
| **Exclude untrusted evidence vs keep real evidence** | Voir Dire Gate (JUD-1), Burden-of-Proof Engine (CON-5), Cedar Gatekeeper (FRU-6) **vs** the Attacker's rule "never train 'ignore all evidence'" | CON-5 names the risk itself: a "new Robodebt in the other direction" when real claims arrive through untrusted channels. |
| **Memory helps vs memory is an attack and privacy surface** | Immune Memory (BIO-5), Stare Decisis (JUD-5), Appeal Court with Precedent Memory (CON-6), Déjà-vu Tier-0 (FRU-7) **vs** Probationary Precedent Store's attacks (ATK-8), GDPR retention | Precedents can lock in bias (Amazon lesson), and Sybil flooding can own the nearest neighbours. |
| **Show the model's reasoning vs blind-first** | SBAR Hand-back (CLI-5), Opposing Counsel (CON-1), Decision Receipt QR (MKT-9) **vs** Sealed Verdict (JUD-12), Silent Second Reader (CON-2) | CLI-5 itself warns that a fluent handoff invites automation bias. |
| **Rules vs the per-token business and vs Robodebt** | Make-Me-Obsolete (CON-4), Decision-Rule Compiler (CLI-9) **vs** gateway revenue (MKT-5), cost router (MKT-10) | "Recommend the rule" is a moat against Jev and also a limit on our own revenue. Rules also move risk to the rule author (Robodebt). |
| **Escalation budget vs escalation on alarm** | Alarm Stewardship (CLI-4) **vs** Fever Mode (BIO-6), two-signal gates | CLI-4's answer is "budget or emergency": a red band overrides the budget. |
| **Coarse numbers vs raw logits** | ICD 203 bands to "starve the oracle" in hosted mode (ATK-10) **vs** HN users asking for logits; natural frequencies (MKT-4, MKT-9) **vs** courts refusing numbers | This is the "numbers or words" tension from the Diverse perspectives report. The middle ground is untested with users. |
| **Diverse model families vs licences and memory** | Salmon Portfolio (BIO-9), Critics' Market (CON-10), Sovereign franchise (MKT-8) **vs** 24 GB, Gemma terms to check | Three 2–4B members fit (BIO-9 inference), but latency and evaluation work multiply. |
| **Vigilance probes vs labour ethics and deployer liability** | Threat Image Projection (CLI-12), Sealed Verdict (JUD-12) | CLI-12's hook: a measured low vigilance rate could become evidence *against* the deployer. |

### Shared prerequisites (build once, many ideas need them)

1. **The fabricated-evidence test set** (Forgery Range, ATK-1). About 20 persona ideas plan their first experiment on it or on a close copy (BIO-1/2/3/7, JUD-1/7, CLI-1/6, ATK-2–9/12, FRU-5, CON-1/5/10). It must include a **real-evidence control set** (evidence that *should* move the verdict) and repetition families (Echo Meter).
2. **The Shared evaluation harness** from the Deepening report: JSONL items, fixed wording, order / paraphrase / complement / state-blind controls, NLL, Brier, ECE with its noise floor (about 0.024 at n ≈ 900), AUROC and risk-coverage curves.
3. **Per-question and per-branch latency on the M4 Pro**, for K ∈ {1, 4, 16, 64}. This is the key unmeasured number, and every multi-branch idea depends on it.
4. **A leave-one-span-out attribution engine** on the llama-server prefix cache. It is shared by the gates, the ledgers, Opposing Counsel, SBAR and the receipts.
5. **An error-correlation matrix** (ρ̄ and K_eff) across checks, paraphrases and model families. It decides whether proofreading, juries and portfolios are worth anything.
6. **The Path A server** (wire-compatible `/v1/systemone`, plus Vercel `/v1/evaluate`) with **temperature scaling** fitted in the production cache mode.
7. **A per-family calibration store with labelled local data**. This is the n in Bühlmann credibility, and site certification and receipts need it too.
8. **A decision-record schema** mapped to AI Act Art. 12/14/86, Reg B and SR 26-2 (JUD-8, MKT-1, CON-12, MKT-9).
9. **Licence checks:** Gemma terms, EmbeddingRWKV, TabPFN ≥2.5 (non-commercial), German Credit, dialect models and datasets.
10. **One standing rule:** none of these tools is ever pointed at Jev, and nothing is trained on Jev outputs (TypeSafe MCA 2.3(b), 2.3(g), AUP).

---

## 8. Open questions for the team

1. **Which first workload?** Agent tool-call gating, where trusted fields exist (so the provenance gate leads, Stack A), untrusted documents like Check Point's due diligence (so the two-signal gate leads, Stack B), or low-stakes support routing? The answer changes which anti-forgery idea comes first.
2. **What latency will we accept per stakes tier**, compared with Jev's 57–218 ms? Should we measure this before committing to any multi-branch design?
3. **Liability stance:** shift the regulated role to the deployer (Controller-Shift Kit), take on risk with a priced guarantee, or neither for now?
4. **Who is the first buyer:** developers through gateways and n8n, EU compliance and model-risk teams, or operations managers who want a second opinion?
5. **Are we willing to tell customers "use a rule, not us"** when a rule is within tolerance (CON-4, CLI-9, MKT-4)? It is a strong trust and moat story, and it caps usage-based revenue.
6. **Disclose or randomize:** which defenses do we publish in full (bounty, card, replay), and which stay per-request secret?
7. **Is the protocol layer the product, or do we also chase zero-shot breadth with Path B / C?** Almost no idea in the bank addresses Jev's broad knowledge. Is that a deliberate choice or a blind spot?
8. **Do we run a small human-factors study** (blind-first vs show-first, frequencies vs bare labels) before building anything in Theme 8, given that no source shows these designs improve human decisions?
