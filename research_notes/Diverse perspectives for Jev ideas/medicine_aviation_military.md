# Decision mechanisms from medicine, aviation and the military, mapped to a typed decision model (Jev and a better successor)

Scope note: Jev answers Choice (pick 1 of N), Score (rubric) and Noul (0–1 probability) questions over unstructured `state`. Its known weaknesses (from the background report): (W1) no explanations, (W2) overconfident on new tasks, (W3) fooled by planted fake evidence, (W4) inconsistent across equivalent questions, (W5) weak on math/dates. Every mechanism below is tagged with the weakness (W1–W5) or product opportunity (P) it informs. Research budget was about 18 searches, and no full-text fetches were made. Figures come from search-result summaries of primary sources (JAMA, NEJM, BMJ, PNAS, eCFR, BEA, NASA). They should be spot-checked before anything is published.

## Medicine: triage, clinical decision rules, Bayesian reasoning, second opinions, alarm fatigue, sepsis-model failure

### Takeaway
Medicine's fast decisions that hold up are simple, published, point-based rules. Each is tuned to one explicit error asymmetry, such as "never miss a fracture", and validated outside the site that built it. Its biggest recent AI failure, the Epic Sepsis Model, is a proprietary black-box score that did far worse on external data than advertised. That is the exact failure mode a Jev successor has to avoid.

### Cited Findings
- **Decision rule tuned for sensitivity (Ottawa ankle rules).** A BMJ systematic review of 27 studies and 15,581 patients found pooled sensitivity of 97.6% and median specificity of 31.5%. Only 47 patients (0.3%) were false negatives, and the rule could cut radiographs by 30–40%. — [Bachmann et al., BMJ 2003 (DARE summary)](https://www.ncbi.nlm.nih.gov/books/NBK69576/); [ResearchGate copy](https://www.researchgate.net/publication/10893341_Accuracy_of_Ottawa_ankle_rules_to_exclude_fractures_of_the_ankle_and_mid-foot_systematic_review)
- **Additive point score with risk bands (HEART score).** The first validation covered 2,440 unselected ED chest-pain patients in 10 Dutch hospitals. A score of 0–3 marked 36.4% of patients as low risk, and their 6-week major adverse cardiac event (MACE) rate was 1.7% (15/870). The comparison scores did worse on both counts: TIMI flagged 34% as low risk with 2.8% MACE, and GRACE flagged 14% with 2.9%. — [Backus et al., multinational validation (PubMed)](https://pubmed.ncbi.nlm.nih.gov/23892941/); [AAFP summary](https://www.aafp.org/afp/2018/0715/p72)
- **A later single-site study** reported higher MACE risk at a HEART score of 3. Band cut-offs drift between populations. — [Cureus / PMC 2025](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12151265/)
- **Screening scores trade sensitivity against specificity, and none wins on both.** A meta-analysis of 26 studies and 62,338 suspected-sepsis patients reported these mortality-prediction figures:
  - qSOFA: sensitivity 0.46, specificity 0.82.
  - SIRS: sensitivity 0.82, specificity 0.24.
  - NEWS: sensitivity 0.73, specificity 0.52.
  - The authors conclude that "no scoring system has both high sensitivity and specificity."
  — [PLOS One 2022 meta-analysis](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0266755)
- **qSOFA ≥2 carried a pooled mortality risk ratio of 4.55** (95% CI 3.38–6.14) in ED infection patients. — [Prognostic accuracy of qSOFA and SIRS in the ED, meta-analysis (PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9098353/)
- **Cautionary tale: the Epic Sepsis Model (ESM).** It is a proprietary model running in hundreds of US hospitals. On 38,455 hospitalizations at the University of Michigan it scored AUC 0.63, far below the vendor's figures, with 33% sensitivity, 83% specificity and 12% PPV. An accompanying editorial was titled "The Epic Sepsis Model Falls Short—The Importance of External Validation." — [Wong et al., JAMA Intern Med 2021](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781307); [Editorial](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781313)
- **"All models are local."** One paper argues that one-off external validation should be replaced by recurring local validation. — [arXiv 2305.03219](https://arxiv.org/pdf/2305.03219)
- **Bayesian diagnostic reasoning.** A likelihood ratio (LR) summarizes how many times more or less likely a test result is in patients with the disease than in patients without it. Combined with the pre-test probability, it gives the post-test probability by Bayes' theorem: post-test odds = pre-test odds × LR. The Fagan nomogram is the paper tool for this. An LR above 1 raises the probability and an LR below 1 lowers it. — [Understanding diagnostic tests 2: likelihood ratios (PubMed)](https://pubmed.ncbi.nlm.nih.gov/17306009/); JAMAevidence LR nomogram; [Evolution of Fagan's nomogram (PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4902203/)
- **Second opinions and tumour boards.**
  - In GI cancers, multidisciplinary team meetings changed the diagnosis in 18.4–26.9% of cases and the treatment plan in 23.0–41.7%. Their decisions were then implemented in 90–100% of cases.
  - A breast-cancer review found that every included study reported changes in diagnosis and treatment.
  - Effect size depends on the quality of the case presentation and on meeting structure.
  — [GI MDT systematic review (PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5539280/); [Breast MTB meta-analysis (PMC)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9690234/); [Tumour board quality systematic review (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC13162496/)
- **Guideline-based AI is being evaluated prospectively** at multiple centres as a way to streamline tumour boards. — [PubMed 42688024](https://pubmed.ncbi.nlm.nih.gov/42688024/)
- **Alarm fatigue.**
  - 72% to 99% of clinical alarms are false (Sendelbach & Funk 2013). Constant false alarms desensitize staff, who then miss real alarms.
  - The Joint Commission made alarm management a 2014 National Patient Safety Goal.
  - Mitigations reviewed by AHRQ include tuning thresholds and delays, customizing alarms per patient, and bundled interventions.
  — [AHRQ Making Healthcare Safer III: Alarm Fatigue](https://www.ncbi.nlm.nih.gov/books/NBK555522/); [Sendelbach & Funk (ResearchGate)](https://www.researchgate.net/publication/258038978_Alarm_fatigue_A_patient_safety_concern); [ICU bundle QI project](https://www.sciencedirect.com/science/article/abs/pii/S0964339721000872)
- **Checklists in medicine (WHO Surgical Safety Checklist).**
  - In 8 hospitals worldwide, deaths fell from 1.5% to 0.8% (P=0.003) and inpatient complications from 11.0% to 7.0% (P<0.001).
  - A later Ontario-wide rollout found no significant mortality reduction. Pilot gains may not survive mandated, low-fidelity adoption.
  — [Haynes et al., NEJM 2009](https://www.nejm.org/doi/abs/10.1056/NEJMsa0810119); [Urbach et al., NEJM 2014 (Ontario)](https://www.nejm.org/doi/full/10.1056/NEJMsa1308261)

### Inferences
- **Mechanism: an explicit point breakdown per criterion** (HEART: History, ECG, Age, Risk factors, Troponin, 0–2 each). A Score answer could return its per-criterion sub-scores and the evidence span behind each one. Addresses **W1** (explanations) and **W4**: two equivalent questions can be compared criterion by criterion, which shows where they diverge.
- **Mechanism: a stated operating point.** Ottawa, qSOFA and SIRS each pick a published sensitivity/specificity trade-off. A Noul or Choice API could take a `cost_of_false_negative / cost_of_false_positive` or `mode: rule_out | rule_in` parameter and return the threshold used. Informs **P**: users pick their own error asymmetry instead of taking one global calibration.
- **Mechanism: likelihood-ratio updating.** The model could keep the base rate (prior) separate from the evidence and report "prior X% → evidence E (LR ≈ k) → posterior Y%". This informs:
  - **W1**: the explanation is the chain of updates.
  - **W3**: one planted fact must carry a single bounded LR. The model can cap any single piece of unverified evidence's LR, which stops one fabricated sentence from swinging the answer from 0.1 to 0.95.
  - **W2**: on a new task, fall back toward the stated prior.
- **Mechanism: a decision rule's "only if the inputs are present" clause.** Rules like Ottawa only apply to eligible patients, for example alert adults. A typed model could return `not_applicable` or `insufficient_information` when the required fields are missing from `state`, instead of guessing. Addresses **W2**, and gives a product feature: an abstention type.
- **Cautionary tale (Epic Sepsis Model).** Three lessons follow:
  1. Proprietary, unexplained scores lose trust when they fail.
  2. Vendor-reported accuracy did not transfer to new sites.
  3. A 12% PPV feeds alarm fatigue.
  A Jev successor should (a) publish external-validation results per task family, (b) support *local recalibration*, meaning customer-labelled data refits the calibration map, and (c) report PPV at the chosen threshold, not only AUC or ECE. Addresses **W2**; also **P**: published calibration as a differentiator.
- **Alarm fatigue lesson.** A model that raises "uncertain, escalate" too often gets ignored. Escalation rates should be budgeted and tuned per deployment. The success metric is how many of the alerts that reached a human were useful, not just recall. Informs **P**: an escalation-budget parameter.
- **Tumour board / second opinion.** Independent specialist views change a quarter to a third of plans. The machine equivalent is several independent "reader" passes, for example different prompts, paraphrased questions or different evidence subsets, followed by disagreement detection. When readers disagree, flag the case instead of averaging silently. Addresses **W4** and **W3**: a planted fact that only fools some readers shows up as disagreement.
- **Checklist caveat (Ontario).** Mechanisms copied without buy-in or fidelity can show no benefit. Don't expect "add a checklist step" to help unless it is measured.

### Gaps
- Primary papers were not found for ESI (Emergency Severity Index) under-triage and over-triage rates, Manchester Triage System validation, or NEWS2 threshold-setting (Royal College of Physicians 2017). NEWS2's escalation bands (aggregate score 0, 1–4, a single red parameter scoring 3, 5–6, and ≥7) are recalled from memory, not sourced, and need checking.
- No LR figures for the Wells DVT/PE score were retrieved.
- The Epic Sepsis Model's vendor-claimed AUC (often quoted as 0.76–0.83) was not confirmed from a primary source.
- No quantitative evidence was found on how often second-opinion changes were *correct*, as opposed to merely different.

## Aviation: checklists, CRM, sterile cockpit, cross-checks, TCAS, automation hand-back, ASRS

### Takeaway
Aviation makes fast decisions reliable through fixed authority rules (TCAS outranks ATC), phase-gated attention (sterile cockpit), enforced cross-checks between two people, and a non-punitive, high-volume incident-reporting loop. Its worst automation failures, such as AF447, happen when automation hands a degraded situation back to humans abruptly and without explanation.

### Cited Findings
- **TCAS authority rule (Überlingen, 2002).**
  - At Überlingen, the Tu-154 crew followed the controller's instruction instead of their TCAS resolution advisory (RA), while the 757 crew followed their RA. Both aircraft descended into each other. No rule said which source had priority.
  - In November 2003 ICAO ruled that an RA takes precedence over an ATC instruction.
  - TCAS II was then upgraded to issue *reversal* RAs when the other aircraft does not respond as expected. Eurocontrol concluded that the reversal logic alone would have prevented the collision.
  — [Wikipedia: TCAS (summarizing ICAO/Eurocontrol)](https://en.wikipedia.org/wiki/Traffic_collision_avoidance_system); [FAA Introduction to TCAS II v7.1](https://www.faa.gov/documentlibrary/media/advisory_circular/tcas%20ii%20v7.1%20intro%20booklet.pdf); [FAA InFO 08039](https://www.faa.gov/sites/faa.gov/files/other_visit/aviation_industry/airline_operators/airline_safety/inFO08039.pdf)
- **TCAS coordinates RAs between two equipped aircraft** so that they choose complementary manoeuvres, one climbing and one descending. — [FAA TCAS II v7.1 booklet](https://www.faa.gov/documentlibrary/media/advisory_circular/tcas%20ii%20v7.1%20intro%20booklet.pdf) (booklet not fetched; coordination is its core subject)
- **Sterile cockpit rule (14 CFR 121.542).**
  - During critical phases (taxi, takeoff, landing, and all operations below 10,000 ft except cruise), no crewmember may do anything that could distract from flight duties, such as nonessential conversation, meals or unrelated reading.
  - The FAA introduced the rule in 1981 after NTSB accident analyses.
  — [eCFR 14 CFR 121.542](https://www.ecfr.gov/current/title-14/chapter-I/subchapter-G/part-121/subpart-T/section-121.542); [Wikipedia: Sterile flight deck rule](https://en.wikipedia.org/wiki/Sterile_flight_deck_rule)
- **Automation surprise and hand-back (AF447, 2009).**
  - Ice crystals blocked all three pitot probes. The flight-control system dropped into a degraded law and the autopilot disconnected.
  - BEA: the startle effect from the autopilot disconnection "led to a degradation of the CRM", and the crew "never understood" that all three airspeed sources were bad.
  - The pilot's excessive inputs were explained by startle and "emotional shock at the autopilot disconnection."
  — [BEA final report presentation, 2012](https://bea.aero/fileadmin/uploads/tx_elyextendttnews/presentation.rapport.final.05juillet2012.en_04.pdf); [Flight Safety Foundation, "Startled"](https://flightsafety.org/asw-article/startled/)
- **Incident reporting loop (ASRS).**
  - The Aviation Safety Reporting System takes voluntary reports from pilots, controllers and others under confidentiality and limited immunity. The FAA will not seek, and NASA will not release, anything that identifies reporters.
  - In 2023 intake averaged about 2,040 reports a week, or 8,841 a month.
  - ASRS issues alerting messages to the people able to fix deficiencies, and publishes a monthly de-identified "lessons learned" newsletter, CALLBACK.
  — [ASRS Program Briefing](https://asrs.arc.nasa.gov/overview/summary.html); [ASRS Immunity policies](https://asrs.arc.nasa.gov/overview/immunity.html); [Wikipedia: ASRS](https://en.wikipedia.org/wiki/Aviation_Safety_Reporting_System); [CALLBACK](https://asrs.arc.nasa.gov/publications/callback.html)
- **Checklists transfer beyond aviation.** The WHO surgical checklist was modelled on aviation practice and cut deaths from 1.5% to 0.8%. — [Haynes et al., NEJM 2009](https://www.nejm.org/doi/abs/10.1056/NEJMsa0810119)

### Inferences
- **Mechanism: a fixed precedence order between evidence sources** (TCAS over ATC). A typed decision model should have a documented, typed trust hierarchy, for example: system/task instructions > verified structured fields > document body > quoted or third-party text > text that claims authority ("the correct answer is B"). This directly addresses **W3** (planted evidence) and prompt injection. Überlingen shows that *ambiguity about precedence* is itself the hazard.
- **Mechanism: reversal advisories.** TCAS re-evaluates and flips its advice when the world doesn't respond as expected. The analogue is a two-pass check: answer, then re-check the answer against the evidence it cites, and flip or abstain if the cited evidence doesn't support it. Addresses **W4** and **W5**. For math and dates, the recheck can be a deterministic tool, such as date arithmetic or a calculator.
- **Mechanism: coordinated complementary manoeuvres.** When a batch contains mutually exclusive Choice/Noul questions (e.g., P(A) and P(not A)), coordinate them so that they sum coherently. Jev scores questions in isolation (background report: "questions cannot see each other"), so its answers can be mutually incoherent. A post-hoc coherence pass could enforce P(A)+P(¬A)=1 and consistency between a Score and a derived Choice. Addresses **W4**.
- **Mechanism: sterile cockpit (phase-gated attention).** In the model's critical phase, when it reads the question and the decisive evidence, strip "non-essential chatter": instructions embedded in `state`, persuasive meta-text, and irrelevant options. This could mean pre-filtering `state` into evidence spans before scoring. Addresses **W3**. Note that the background report found adding an irrelevant option shifted Jev's log-odds, so distractors do affect it.
- **Mechanism: graceful hand-back (the lesson of AF447).** When the model defers to a human, the hand-off should include *why* it is deferring, which inputs looked unreliable, and what it would decide if forced to. It should not be a bare "low confidence." Addresses **W1**, and gives **P**: a structured `defer` payload with a reason code, suspect inputs and a best guess.
- **Mechanism: an ASRS-style non-punitive feedback loop.** Offer customers a cheap way to report "this answer was wrong or surprising" with the input attached. Aggregate the reports into de-identified failure-pattern alerts (a CALLBACK-style changelog) and use them to recalibrate. Addresses **W2**, since new-task miscalibration is caught from the field, and gives **P**: a public error-pattern changelog as a trust signal.
- **Mechanism: two-person cross-check.** The pilot flying and the pilot monitoring map to a generator and an independent verifier with different inputs, for example the verifier sees only the cited spans. When they disagree, escalate. Addresses **W3** and **W4**.

### Gaps
- No quantitative CRM effectiveness evidence was retrieved (e.g., Salas et al. meta-analyses, or O'Dea et al. 2014 on CRM in acute care). CRM's claimed benefits are therefore unsourced here.
- The primary ICAO amendment text and the Eurocontrol reversal-RA study were not fetched. The claim that reversal logic would have prevented Überlingen comes via Wikipedia's summary.
- No formal study of the sterile-cockpit rule's effect size was found.
- The detailed TCAS threat logic (the tau thresholds for traffic advisories and RAs, and sensitivity levels by altitude) was not retrieved. That logic is itself a good model for altitude-dependent thresholds.

## Military, intelligence and emergency response: OODA, recognition-primed decisions, commander's intent, rules of engagement, red teams, pre-mortems, estimative language

### Takeaway
Experts under time pressure rarely compare options. They recognize a pattern and mentally simulate one course of action. Intelligence agencies discipline the output instead, with fixed probability vocabularies (ICD 203) that keep *likelihood* separate from *confidence*, and with measured calibration. Measured intelligence forecasts turned out well calibrated but *under*confident on high-stakes items.

### Cited Findings
- **Recognition-primed decision making (Klein).**
  - Klein studied 26 fireground commanders averaging 23 years' experience. Across 156 probed decision points, fewer than 12% showed any evidence of comparing two or more options side by side.
  - Commanders usually recognized the situation as typical and knew the course of action. 78% of decisions took under one minute.
  — [Klein, Calderwood & Clinton-Cirocco 1986 (HFES)](https://journals.sagepub.com/doi/10.1177/154193128603000616); [2010 reprint + postscript](https://journals.sagepub.com/doi/abs/10.1518/155534310X12844000801203); [Klein RPD overview](https://www.gary-klein.com/rpd)
- **ICD 203 estimative language.**
  - US IC products must use a fixed scale: almost no chance (1–5%), very unlikely (5–20%), unlikely (20–45%), roughly even chance (45–55%), likely (55–80%), very likely (80–95%), almost certain (95–99%).
  - Mixing scales requires a disclaimer.
  - A *confidence level* ("high confidence") must not be combined in the same sentence with a *degree of likelihood* about an event.
  — [ICD 203 (ODNI)](https://www.intel.gov/assets/documents/intelligence-community-directives/ICD_203.pdf); [FAS copy](https://irp.fas.org/dni/icd/icd-203.pdf)
- **The likelihood-vs-confidence distinction is debated** in the intelligence literature: "Probability or confidence, a distinction without a difference?" — [Intelligence and National Security, 2023](https://www.tandfonline.com/doi/abs/10.1080/02684527.2023.2276582)
- **NATO AJP-2.1 estimative scale.** It uses a small set of verbal terms with numeric ranges. The search summary gave unlikely 10–40%, even chance 40–60%, likely 60–90% and very likely >90%, but the exact bands, including "highly likely", were not confirmed. AJP-2.1 also defines separate *source reliability* and *information credibility* scales. — [ResearchGate: NATO AJP-2.1 source reliability and information credibility scales](https://www.researchgate.net/figure/NATO-AJP-21-source-reliability-and-information-credibility-scales_tbl1_395457751); [Variants of Vague Verbiage (Dhami & Mandel)](https://www.researchgate.net/publication/335771404_Variants_of_Vague_Verbiage_Intelligence_Community_Methods_for_Communicating_Probability)
- **Research on communicating probability.** Studies compare words, numbers and both combined for getting sender and receiver to agree on a probability, and compare visual against verbal uncertainty in intelligence analysis. — [Judgment and Decision Making 2021](https://sjdm.org/~baron/journal/20/200930/jdm200930.html); [Intelligence and National Security 2025](https://www.tandfonline.com/doi/full/10.1080/02684527.2025.2468049)
- **Measured calibration of real intelligence.** Mandel & Barnes scored 1,514 strategic forecasts from Canada's Intelligence Assessment Secretariat.
  - Discrimination and calibration were "very good", and discrimination was better for senior analysts.
  - Forecasts were *under*confident, more so for forecasts important to policy.
  - Recalibration substantially reduced the underconfidence.
  — [Mandel & Barnes, PNAS 2014](https://www.pnas.org/doi/10.1073/pnas.1406138111); [2021 follow-up](https://onlinelibrary.wiley.com/doi/abs/10.1002/ffo2.98)
- **Good Judgment Project (IARPA).**
  - Probability training improved Brier scores by about 10%.
  - Teaming improved Brier by 0.05 over trained individuals: 0.03 from noise reduction, 0.01 from bias reduction and 0.01 from more information.
  - Extremizing aggregates and weighting forecasters by past accuracy helped ordinary forecasters most. It did little for superforecasters.
  — [AI Impacts review of GJP evidence](https://aiimpacts.org/evidence-on-good-forecasting-practices-from-the-good-judgment-project/); [Good Judgment: science of superforecasting](https://goodjudgment.com/about/the-science-of-superforecasting/)
- **Pre-mortem.** Mitchell, Russo & Pennington (1989) found that "prospective hindsight" (imagining the outcome has already happened) raised correct identification of reasons for an outcome by about 30%. Klein built the pre-mortem on this finding (HBR 2007). No peer-reviewed study shows that the pre-mortem itself improves risk identification. — [Klein, "Performing a Project Premortem," HBR 2007 (PDF)](https://lmscontent.embanet.com/USC/PPD554/Week10/PPD554_W10_HBR_Klein_Performaing_a_Project_Premortem.pdf); [Wikipedia: Pre-mortem](https://en.wikipedia.org/wiki/Pre-mortem); [Jason Collins course notes](https://corporate.jasoncollins.blog/premortem)

### Inferences
- **Mechanism: RPD's "recognize, then mentally simulate" pattern.** Jev is essentially a pure recognizer: a single forward pass that reads out probabilities. RPD says recognition is right when the situation is *typical* and the expert has seen many like it. It fails, and a deliberate comparison is needed, when the situation is atypical. The machine version is a typicality or novelty detector, for example distance from training task families or disagreement across paraphrases:
  - On typical inputs, answer fast.
  - On atypical inputs, switch to a slower deliberative path (reasoning, tools, several readers) and widen uncertainty.
  Addresses **W2**, and **W5**: date and math problems should always route to the deliberative or tool path.
- **Mechanism: ICD 203's separation of likelihood from confidence.** Report two numbers: p (the event probability) and confidence (how solid that p is: evidence quality, novelty, reader agreement). For example: "p = 0.7 (likely), confidence: low — single unverified source". Jev returns one probability, so it cannot say "70% but I'm on thin ice." Addresses **W2** and **W1**. Also **P**: an optional ICD-203-style verbal label mapped to fixed bins, which helps non-technical users and regulated deployments.
- **Mechanism: NATO's source-reliability × information-credibility grading.** Grade each evidence span on two axes: how trustworthy its *source* is (where it sits in `state`, and whether it is attributed) and whether it is *corroborated* by other spans. Planted fake evidence typically has low corroboration and odd provenance. Addresses **W3** directly.
- **Mechanism: measured calibration plus a published recalibration map** (Mandel & Barnes). Even good human analysts were systematically miscalibrated, in their case underconfident, and simple recalibration fixed it. A successor should publish reliability diagrams per task family and offer per-customer recalibration. Addresses **W2**.
- **Mechanism: GJP teaming and extremizing.** Aggregating several independent "forecasters", i.e. prompts, paraphrases or model seeds, and then extremizing the aggregate mostly reduces *noise*, and noise is what inconsistency across equivalent questions is. Addresses **W4**. The extremizing step has to be calibrated, because averaging pulls estimates toward 0.5.
- **Mechanism: pre-mortem and red team as an adversarial self-check.** Before committing to a high-stakes answer, run the prompt "Assume this answer is wrong — what in `state` would most likely explain that?" If a planted or uncorroborated span comes up as the single pivot, downgrade confidence. Addresses **W3**. Evidence for the pre-mortem itself is weak (lab-level only), so this needs A/B evaluation.
- **Mechanism: commander's intent and rules of engagement as typed constraints.** This is background knowledge; no source was fetched. Commander's intent states the *purpose* so subordinates can act sensibly when the plan breaks. Rules of engagement are hard, pre-authorized constraints that override local judgment. For a typed model:
  - Intent is a task-level `purpose` field that disambiguates edge cases.
  - Rules of engagement are hard constraints that are checked deterministically after the model answers, for example "never choose 'approve' if amount > X" or "Noul must be ≤0.2 if no signed document is present".
  Addresses **W4** and **W5**, since deterministic rules are consistent, and gives **P**: user-defined guardrails with audit logs.
- **OODA loop (Boyd).** This is background knowledge; no source was fetched. OODA stands for Observe, Orient, Decide, Act. Its emphasis on "Orient", meaning how context and priors shape interpretation, maps to making the model's prior and task framing explicit and inspectable. Supports **W1**.

### Gaps
- No primary sources were retrieved for the OODA loop (Boyd's briefings), commander's intent doctrine (e.g., US Army ADP 6-0), rules of engagement structure, or red-teaming effectiveness (e.g., the UK MOD Red Teaming Guide, or University of Foreign Military and Cultural Studies material). Claims about these are background knowledge only.
- The exact numeric bands of NATO AJP-2.1 were not confirmed. Sources conflict or are incomplete.
- No empirical study was found showing that verbal probability scales improve decisions *by recipients*, as opposed to agreement between sender and receiver. The JDM 2021 paper addresses the latter, but its findings were not fetched.

## Common patterns: point scores, escalation ladders, defer-to-human criteria, auditability, handling missing information

### Takeaway
Across all three fields, fast and auditable decisions share one design. There is a small set of explicit criteria, each earning points or a pass/fail. A fixed mapping turns the total into an action tier. An explicit authority/precedence order and an escalation path to a human sit alongside, with stated triggers. Every decision records inputs, rule version and outcome, and feeds a non-punitive learning loop. Validation is repeated locally, because accuracy does not transfer.

### Cited Findings
- **Point scores mapped to action bands:** HEART 0–3 low risk / 1.7% MACE ([Backus et al.](https://pubmed.ncbi.nlm.nih.gov/23892941/)); qSOFA ≥2 as the trigger, RR 4.55 ([PMC9098353](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9098353/)).
- **The threshold choice is the policy.** qSOFA, SIRS and NEWS sit at different sensitivity/specificity points, and none dominates ([PLOS One 2022](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0266755)).
- **Too many escalations destroy the value of escalation:** 72–99% false alarms, and alarm fatigue became a Joint Commission goal ([AHRQ](https://www.ncbi.nlm.nih.gov/books/NBK555522/)).
- **Precedence must be unambiguous:** RA over ATC after Überlingen ([TCAS](https://en.wikipedia.org/wiki/Traffic_collision_avoidance_system)).
- **Hand-back without explanation fails:** AF447's startle effect and degraded CRM ([BEA](https://bea.aero/fileadmin/uploads/tx_elyextendttnews/presentation.rapport.final.05juillet2012.en_04.pdf)).
- **Learning loops need confidentiality and volume:** ASRS takes about 8,841 reports a month under confidentiality and immunity ([ASRS](https://asrs.arc.nasa.gov/overview/summary.html)).
- **Black-box scores that aren't validated externally fail:** Epic Sepsis Model AUC 0.63 ([JAMA IM 2021](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781307)).
- **A fixed vocabulary for uncertainty, with likelihood and confidence kept separate:** [ICD 203](https://www.intel.gov/assets/documents/intelligence-community-directives/ICD_203.pdf).
- **Aggregating independent judges reduces noise; recalibration fixes systematic bias:** [GJP evidence](https://aiimpacts.org/evidence-on-good-forecasting-practices-from-the-good-judgment-project/); [Mandel & Barnes](https://www.pnas.org/doi/10.1073/pnas.1406138111).

### Inferences

Mechanism-to-Jev mapping, for the report writer:

| Mechanism (source field) | Jev weakness / opportunity | Concrete product idea |
|---|---|---|
| Per-criterion point score (HEART, NEWS) | W1, W4 | Score answers return sub-scores and a cited span per rubric criterion |
| LR-based Bayesian update (Fagan) | W1, W2, W3 | Output a prior → evidence LRs → posterior trace; cap the LR of any single uncorroborated span |
| Stated operating point (Ottawa vs qSOFA) | P | `mode: rule_out/rule_in` or a cost-ratio parameter; return the threshold used |
| "Rule applies only if inputs present" | W2, P | Typed `insufficient_information` / `not_applicable` abstention |
| External and local validation (Epic Sepsis Model failure) | W2, P | Public per-family reliability diagrams; customer-side recalibration from labelled feedback |
| Alarm-fatigue budgeting | P | Escalation-rate budget; report PPV of escalations |
| Tumour board / two-person cross-check | W3, W4 | Several independent readers (paraphrase, evidence subset); disagreement triggers a flag, not a silent average |
| TCAS precedence rule | W3 | Documented trust hierarchy over parts of `state`; claims of authority inside the text rank lowest |
| TCAS reversal RA | W4, W5 | Answer → verify against cited evidence (and tools for math/dates) → flip or abstain |
| TCAS coordination | W4 | Batch coherence pass (complements sum to 1; Score and Choice agree) |
| Sterile cockpit | W3 | Pre-filter embedded instructions and persuasive meta-text before scoring |
| AF447 hand-back | W1, P | Structured `defer` payload: reason code, suspect inputs, best guess |
| ASRS / CALLBACK | W2, P | Non-punitive error reporting endpoint; public de-identified failure-pattern changelog |
| RPD typicality | W2, W5 | Novelty detector routes atypical inputs and all math/date questions to a slow, tool-assisted path |
| ICD 203 likelihood vs confidence | W1, W2, P | Return `p` plus a separate `confidence` (evidence quality, novelty, agreement), with optional ICD-203 verbal label |
| NATO source reliability × credibility | W3 | Two-axis grading of each evidence span (provenance, corroboration) |
| GJP teaming and extremizing | W4 | Aggregate several perturbations, then calibrated extremizing |
| Pre-mortem / red team | W3 | "Assume wrong — what span would explain it?" self-check for high-stakes queries |
| Rules of engagement / commander's intent | W4, W5, P | Deterministic user guardrails checked after the model; `purpose` field for edge cases; audit log of rule hits |

- **Auditability.** Every field logs the inputs used, the rule version and the decision. A successor should log, per answer: the model and calibration-map version, the evidence spans cited, the sub-scores, the threshold/mode, any guardrail hits and the defer reason. That gives **P**: a compliance-ready decision record, which the background report already names as an open niche.
- **Missing information.** Clinical rules either assume normal values for missing inputs, a known source of bias, or restrict eligibility. A typed model should distinguish "evidence says no" from "no evidence", for example by returning a `missing_fields` list and letting the caller choose between imputing and abstaining. Addresses **W2** and **W3**: planted evidence often *fills* a gap the real document leaves open, so flagging "this key fact appears only once and without corroboration" helps.

### Gaps
- No systematic review was found that compares simple point scores against complex ML models across domains (e.g., Christodoulou et al. 2019 on logistic regression vs ML). That comparison would strengthen the "simple, explicit rules generalize" claim.
- No sourced evidence was found on how clinical scoring systems handle missing variables (e.g., the practice of treating a missing vital sign as normal). The claim above is background knowledge.
- No empirical work was found that applies ICD 203-style dual likelihood/confidence reporting to ML model outputs.
