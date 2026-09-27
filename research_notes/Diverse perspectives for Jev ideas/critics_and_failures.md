# Critics and Failures: The Steelman Case Against AI Decision Models Like Jev

Scope note: research done 2026-09-26. About 15 search/fetch calls. The HN launch thread was read in full through the Algolia API. Other items come from search snippets of primary sources (JAMA, Science, PMLR, the Royal Commission, Amnesty, CJEU commentary), and the full papers were not re-read. Anything I could not source in this session is listed under Gaps and has not been stated as fact.

## 1. Algorithmic decision-making critiques (automation bias, deskilling, moral crumple zones, feedback loops, proxies, Goodhart)

### Takeaway
The strongest general critique is that the damage is sociotechnical, not a matter of model accuracy. People defer to machine suggestions even when they are experts. Responsibility moves onto the nearest human who had little real control. Proxies and feedback loops can hide bias, even in models that score well on metrics. A decision model that outputs clean, typed, "calibrated" answers makes deference easier, not harder.

### Cited Findings
- **Automation bias affects experts.** In a prospective multicenter study, 27 radiologists read 50 mammograms with pseudo-AI BI-RADS suggestions. Readers at every experience level were led astray by incorrect suggestions, and inexperienced readers were affected most — [Dratsch et al., Radiology 2023 (PubMed)](https://pubmed.ncbi.nlm.nih.gov/37129490/); [RSNA summary](https://www.rsna.org/news/2023/may/ai-bias-may-impair-accuracy)
- **Moral crumple zones.** Responsibility "may be misattributed to a human actor who had limited control over the behavior of an automated or autonomous system". The crumple zone "protects the integrity of the technological system, at the expense of the nearest human operator", and humans become "liability sponges" — [Elish, Engaging Science, Technology, and Society](https://estsjournal.org/index.php/ests/article/view/260); [preprint (SSRN)](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2757236)
- **Runaway feedback loops.** When predictive policing retrains on *discovered* crime (arrests), police are "repeatedly sent back to the same neighborhoods regardless of the true crime rate". The authors prove this formally and show that changing how inputs are fed back removes the loop — [Ensign, Friedler, Neville, Scheidegger, Venkatasubramanian, FAT* 2018, PMLR 81](https://proceedings.mlr.press/v81/ensign18a.html)
- **Proxy discrimination.** Optum's population-health algorithm predicted *cost*, not *illness*. Because less is spent on Black patients with the same conditions (about US$1,800 less per year), equally sick Black patients got lower risk scores. The algorithm was used on about 200M people per year. Changing the label reduced the bias by 84% — [Obermeyer et al., Science 2019](https://www.science.org/doi/10.1126/science.aax2342); [Scientific American](https://www.scientificamerican.com/article/racial-bias-found-in-a-major-health-care-risk-algorithm/)
- **Choice of label and target (a Goodhart-type failure).** In Obermeyer, the model was accurate for the target it was given. The target was wrong. Fixing the target, not the model, removed most of the harm — [Science 2019](https://www.science.org/doi/10.1126/science.aax2342)
- **TypeSafe itself makes a Goodhart argument about benchmarks:** "What gets measured gets managed". Benchmarks become "streetlights" that distort priorities — [TypeSafe, Antibenchmaxxing](https://typesafe.ai/blog/antibenchmaxxing)

### Inferences (design requirements)
- **Automation bias → design against deference.** Outputs meant for human review should allow a "blind first" mode, where the human decides before seeing the model's answer. The model should have an abstain option (it can decline to answer). The UI should show uncertainty as frequencies ("wrong about 1 in 8 times on cases like this"), not only as a single number. Logs should record whether the human saw the output before deciding, so override rates can be measured. If override rates fall toward zero, treat that as a warning.
- **Moral crumple zone → spread accountability across the whole chain.** Every decision record should hold the model version, prompt/state hash, question schema, calibration set version, threshold, the owner of that threshold, and the human reviewer (if any). Ownership of the threshold should be named, because the threshold, not the model, is the actual policy.
- **Feedback loops → keep labels separate from outcomes.** Anyone who retrains on outcomes the model's own decisions produced needs exploration or holdout traffic, logging of how likely each action was, and a warning about selection bias (you only see outcomes for the cases you approved). For anything that feeds its own training data, this should be built in, not left to the user.
- **Proxies → audit the label, not only the classifier.** A "Choice/Score" API makes it easy to ask the wrong question. The schema should carry a required `target_rationale`/`what_this_score_means` field, and the eval harness should support per-subgroup metrics.

### Gaps
- Books not re-read this session: O'Neil *Weapons of Math Destruction* (opacity, scale, damage), Eubanks *Automating Inequality*, Benjamin *Race After Technology* ("New Jim Code"), Bainbridge "Ironies of Automation" (1983, deskilling). These are the canonical sources for the scale, opacity and deskilling arguments, but I have no fetched citations for them here.
- AI Now / Data & Society reports (e.g. AI Now's "Algorithmic Accountability Policy Toolkit", Data & Society's "Algorithmic Accountability: A Primer") were not fetched.
- I found no primary empirical study on *deskilling* (as opposed to automation bias) in this pass. Evidence from endoscopy/colonoscopy AI on deskilling reportedly exists, but it was not verified.

## 2. Documented failures of automated decision systems: what went wrong structurally

### Takeaway
None of the famous failures was mainly a "bad model". Each one mixed several of these: a wrong target or proxy, deployment beyond its validated setting, the burden of proof moved onto the person affected, no working appeal, vendor opacity, and institutions ignoring early warnings. Most were simple statistics or rules, not deep learning. So "use a better model" does not answer them.

### Cited Findings
- **Robodebt (Australia, 2015/16–2019).** The system averaged annual ATO income across fortnights and compared it with declared income. It then sent letters asking people to *disprove* the debt or pay it. The Royal Commission found it was "devised without regard to the social security law" and that averaging "was essentially unfair, treating many people as though they had received income at a time when they had not". Legal advice in November 2014 said averaging "did not accord with legislation". Senior officials misled Cabinet. The scheme ran on despite AAT tribunal decisions striking it down. Final report 7 July 2023, 57 recommendations, and a sealed section referring individuals for prosecution — [Royal Commission report](https://robodebt.royalcommission.gov.au/publications/report); [Law Society Journal](https://lsj.com.au/articles/crude-cruel-and-unlawful-robodebt-royal-commission-findings/); [Wikipedia summary](https://en.wikipedia.org/wiki/Royal_Commission_into_the_Robodebt_Scheme)
  - Structural lesson: the automation reversed the onus of proof and scaled an unlawful rule. Tribunal "contestations" were won one case at a time but never fed back into the system.
- **Dutch childcare benefits (toeslagenaffaire, 2013–2019).** The Tax and Customs Administration used a self-learning risk-classification algorithm to flag fraud. "Dutch nationality yes/no" was one risk indicator. Tens of thousands of mostly low-income and immigrant-background parents were falsely accused. Amnesty called it discrimination and racial profiling and asked for a ban on such use — [Amnesty, Xenophobic Machines (Oct 2021)](https://www.amnesty.org/en/documents/eur35/4686/2021/en/); [AIAAIC entry](https://www.aiaaic.org/aiaaic-repository/ai-algorithmic-and-automation-incidents/netherlands-childcare-benefits-fraud-automation); [European Parliament question](https://www.europarl.europa.eu/doceo/document/O-9-2022-000028_EN.html)
  - Structural lesson: a protected attribute was used directly as a feature. There was an opaque "self-learning" component and harsh all-or-nothing consequences (full repayment for small errors), with no proportionality.
- **UK A-level algorithm (Ofqual, 2020).** About 39% of teacher-assessed grades were downgraded. Small cohorts were partly or fully excluded from the statistical moderation, which favored small schools and niche subjects (and so private schools). A*/A rose 4.7% at private schools versus 0.3% at sixth-form colleges. Students of lower socio-economic status were more likely to be downgraded. The government dropped the algorithm after public outcry — [Wikipedia: Ofqual exam results algorithm](https://en.wikipedia.org/wiki/Ofqual_exam_results_algorithm); [BERA](https://www.bera.ac.uk/blog/the-great-algorithm-fiasco); [CNBC](https://www.cnbc.com/2020/08/21/computer-algorithm-caused-a-grading-crisis-in-british-schools.html)
  - Structural lesson: the model was fit to preserve *distributions* (school history), and individuals were judged by their group's past. It was well-behaved at the aggregate level and unjust at the individual level.
- **Epic Sepsis Model.** External validation at Michigan Medicine covered 38,455 hospitalizations (Dec 2018–Oct 2019). AUC was 0.63 against the vendor's much higher claims. Sensitivity 33%, specificity 83%, PPV 12%. It was used in hundreds of US hospitals and was proprietary. An editorial title: "The Epic Sepsis Model Falls Short — The Importance of External Validation" — [Wong et al., JAMA Intern Med 2021](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781307); [editorial](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781313). A follow-up argument: "all models are local", so replace one-time external validation with recurrent local validation — [arXiv 2305.03219](https://arxiv.org/pdf/2305.03219)
  - Structural lesson: vendor-reported performance did not transfer to a new site. The closed model blocked independent checks. Alert fatigue came from low PPV.
- **Amazon hiring tool (2014–2017).** It scored applicants 1–5 stars and was trained on ten years of mostly male résumés. It penalized "women's" (as in "women's chess club captain") and downgraded graduates of two all-women's colleges. The project was scrapped — [Reuters via SSRC MediaWell](https://mediawell.ssrc.org/news-items/amazon-scraps-secret-ai-recruiting-tool-that-showed-bias-against-women-reuters/)
  - Structural lesson: historical labels carry historical bias, and removing explicit gender fields does not remove proxies.
- **COMPAS.** ProPublica found higher false-positive rates for Black defendants, who were more often labeled high risk but did not reoffend — [ProPublica, Machine Bias](https://www.propublica.org/article/machine-bias-risk-assessments-in-criminal-sentencing); [methodology](https://www.propublica.org/article/how-we-analyzed-the-compas-recidivism-algorithm). Northpointe answered that the score was *calibrated* across groups. Chouldechova and Kleinberg et al. showed that when base rates differ, calibration and equal error rates cannot both hold — [Chouldechova, "Fair prediction with disparate impact"](https://arxiv.org/pdf/1703.00056)
  - Structural lesson, directly relevant to Jev: **"we are calibrated" is not a defense against unfairness.** Calibration is one fairness criterion, and it conflicts with others.

### Inferences (design requirements)
- The model must never be the *only* evidence for an adverse decision about a person. The API/docs should state this, and the log format should record which decisions were adverse.
- Contestability built into the data model: every decision needs an ID a person can cite, a reproducible replay (same model version + state gives the same probabilities), and a way to feed corrections back into eval sets.
- **Local validation as a first-class feature** (lesson from Epic): ship a harness that lets each deployer measure accuracy, calibration and subgroup errors on *their own* labeled sample before going live, and on a recurring schedule after.
- No protected attributes in `state` by default for person-affecting schemas. A lint or warning should fire when fields such as nationality, ethnicity or gender appear (lesson from the Dutch case). Proxies still need subgroup audits.
- Onus of proof: build it so that humans *confirm* adverse outcomes, rather than the model's output standing unless someone objects (lesson from Robodebt).

### Gaps
- The Dutch parliamentary report *Ongekend onrecht* (Dec 2020) and the government's resignation in Jan 2021 were not fetched this session.
- Robodebt figures (number of wrongful debts, the ~A$1.8bn settlement total) were not verified this session and should be checked before quoting.
- ProPublica's exact FPR figures (commonly quoted as about 45% vs 23%) were not verified from the primary page this session. A search snippet gave different figures (16% vs 5%), probably for a different outcome. Quote the headline only ("nearly twice as likely to be falsely flagged") until checked.
- Epic's rebuttal and later versions of the sepsis model were not researched.

## 3. Critiques specific to Jev / "decision models"

### Takeaway
The public Jev skeptics raise five points: it is "just a zero-shot classifier"; "cannot hallucinate" oversells it because it can still be confidently wrong; refusing public benchmarks looks like hiding bad scores; it is a closed stealth vendor (a compliance and lock-in problem); and the launch marketing was called misleading. TypeSafe's defense, dated one-off evals and "radical honesty", is a stated commitment that cannot be checked from outside.

### Cited Findings
- **"Just a classifier."** "effectively this is a classification model. It excels at specific certain types of workloads, and obviously will fail at others" (meric_). "This is basically a zero-shot classifier that can accept raw text" (petesergeant). The CEO agreed: "exactly right!" — [HN launch thread](https://news.ycombinator.com/item?id=49717558)
- **"Can't hallucinate" is misleading.** "while the model can't hallucinate, it can still be wrong. It just can't make up data" (adroitboss). "saying it can't hallucinate is crazy. It can still forward a billing query to the dev department incorrectly. It can still get an obvious yes/no question completely wrong" (StevenWaterman) — [HN](https://news.ycombinator.com/item?id=49717558)
- **Benchmark avoidance.** On TypeSafe's line "We deliberately chose not to publish performance against public benchmarks…": "lol, I bet they would publish them if their score on those benchmarks were good" (jceg). "They gesture at not using benchmarks for some reason..." (simianwords). "they talk as skeptics but don't offer a ton of evidence, other than a couple videos of demos" (pennomi) — [HN](https://news.ycombinator.com/item?id=49717558)
- **TypeSafe's position:** evals will be "dated snapshots and immediately retired once posted rather than hill-climbed", and published "alongside the caveats, any cherry-picking, and evidence that looks bad for us" — [TypeSafe, Antibenchmaxxing](https://typesafe.ai/blog/antibenchmaxxing)
- **Trust / marketing.** "the irony of this while putting out the most misleading, dishonest marketing campaign I've seen in months … doesn't exactly scream 'trustworthy'" (bigglebear) — [HN](https://news.ycombinator.com/item?id=49717558)
- **Vendor / compliance friction.** "It's hard to justify adding new model vendors directly with all the heightened concerns about privacy and security" (mushufasa). On aggregators: "That's still ultimately privacy by contract … rather than privacy by design" (hobofan). The CEO says hubs "don't like adding stealth startups" — [HN](https://news.ycombinator.com/item?id=49717558)
- **Closed architecture.** The CEO said "architecture is close to the chest for now", and that "data is probably far most interesting than architecture". It is not a language model: "it doesn't generate language" — [HN](https://news.ycombinator.com/item?id=49717558)
- **Limits of no generation.** "without generation you are extremely limited in the use cases" (adroitboss) — [HN](https://news.ycombinator.com/item?id=49717558)
- **Demo fidelity.** On the Doom demo, one commenter noted that when told "do not fire, simply dodge", the agent moved *closer* to the enemy (einpoklum). This is an anecdote about instruction-following — [HN](https://news.ycombinator.com/item?id=49717558)
- **Counterpoint (fairness to Jev):** commenters saw real value for bulk classification at embedding-level cost ("Terra-level classification ability with the cost/speed I need", jawns), and noted comparisons on cost and speed against chain-of-thought LLMs (why_only_15) — [HN](https://news.ycombinator.com/item?id=49717558). Independent probing found MMLU-Pro 84.6% with ECE 0.031 — see background report, citing [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)

### Inferences (design requirements for an open alternative)
- Say "can be wrong, and tells you how often" in place of "can't hallucinate". Marketing that overclaims is itself an attack surface.
- Publish evals that others can reproduce: open eval sets plus a harness anyone can run against both our model and Jev. The "we won't benchmark" stance is the easiest point for an open project to beat.
- Open weights and local inference directly answer the vendor-review and "privacy by contract" objections.
- Position honestly as a *calibrated classifier/ranker*. Do not claim reasoning or general intelligence.

### Gaps
- Beyond the HN thread, I found no long-form critical blog posts about Jev specifically. Searches were not exhaustive. Twitter/X critiques were not accessible.
- No independent audit of Jev's calibration *on out-of-distribution, real customer tasks* was found. Hume's ECE is on MMLU-Pro, which is in-distribution for a knowledge-heavy model.

## 4. Contrarian technical views (LLM probabilities, calibration transfer, LLM-as-judge, brittleness, "just write rules")

### Takeaway
Three technical critiques hold up. (a) Probabilities from LLMs are shaped by training objectives (RLHF in particular) and are not frequencies. (b) Calibration measured on one distribution degrades under dataset shift, and standard post-hoc fixes do not survive shift. (c) LLM judges, and so any synthetic labels made by LLMs, have systematic biases. A distilled small decision model inherits all three.

### Cited Findings
- **RLHF causes overconfidence.** Reward models "exhibit inherent biases towards high-confidence scores regardless of the actual quality of responses". RLHF leads to verbalized overconfidence. Proposed fixes: PPO-M and PPO-C — ["Taming Overconfidence in LLMs: Reward Calibration in RLHF" (arXiv 2410.09724)](https://arxiv.org/abs/2410.09724)
- **Verbalized vs. logit confidence differ.** Verbalized confidence from RLHF models can be *better* calibrated than their token probabilities in some settings — [Tian et al., "Just Ask for Calibration" (arXiv 2305.14975)](https://arxiv.org/pdf/2305.14975). Newer work reports protocol sensitivity: the same model gives different confidence depending on how it is asked — [arXiv 2605.27752](https://arxiv.org/html/2605.27752v2); and [LLMs overconfident in own responses (arXiv 2606.03437)](https://arxiv.org/pdf/2606.03437) (only the snippet was read)
- **Calibration does not survive shift.** In a large benchmark, accuracy *and* calibration degrade under dataset shift. "traditional post-hoc calibration does indeed fall short". Methods that marginalize over models (ensembles) held up best — [Ovadia et al., NeurIPS 2019 (arXiv 1906.02530)](https://arxiv.org/abs/1906.02530)
- **"All models are local."** Performance at deployment sites differs from validation, so ongoing local validation is needed — [arXiv 2305.03219](https://arxiv.org/pdf/2305.03219); the Epic case above is the real-world example.
- **LLM-as-judge biases.** Position bias (reordering candidates changes the verdict), verbosity bias, self-preference bias; judges "frequently express high confidence even when their judgments are unreliable". Mitigations reduce these biases but do not remove them — [Self-Preference Bias in LLM-as-a-Judge (arXiv 2410.21819)](https://arxiv.org/pdf/2410.21819); [ScienceDirect survey](https://www.sciencedirect.com/science/article/pii/S2666675825004564); [The Coin Flip Judge? (arXiv 2606.13685)](https://arxiv.org/pdf/2606.13685)
- **Jev-specific wrinkle:** independent probing found that adding an irrelevant option changed the log-odds between existing options. So Jev's probabilities depend on how the option set is framed (a violation of independence of irrelevant alternatives) — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/) (via background report)

### Inferences (design requirements)
- **Calibration is a property of (model, distribution, schema), not of the model.** Ship per-task recalibration (temperature/Platt/isotonic fitting on the user's labeled sample) and report ECE with confidence intervals on *their* data. Never ship one global "calibrated" badge.
- **Shift detection:** flag inputs that fall outside the calibration distribution (density or embedding distance, or ensemble disagreement) and widen or abstain on those. Ovadia's result points to ensembles or multiple checkpoints as the robust option.
- **Framing sensitivity test:** the harness should permute option order, add or remove distractor options, and paraphrase questions, and report how much the probabilities move. That turns the IIA criticism into a published metric.
- **Teacher-label bias:** if Path B distills from an LLM teacher, audit the teacher's labels with position swaps and against a human-labeled gold subset. Report agreement between teacher and gold separately from agreement between student and teacher.
- **"Just write rules" deserves a real answer.** Where a deterministic rule reaches the needed accuracy, it wins: it is auditable, free and contestable (the Royal Commission shows rules also fail, but at least visibly). The product should make it trivial to compare the model against a baseline (regex, keyword or logistic regression) in the harness, and should *recommend the rule* when it is within tolerance. That builds credibility.

### Gaps
- I found no rigorous source for the claim that small models are "brittle" beyond the general dataset-shift literature. A targeted source on robustness of small distilled classifiers vs. large models (e.g. adversarial/paraphrase robustness) was not found in this pass.
- No published head-to-head of "rules vs. LLM classifier" TCO in production was found.

## 5. Philosophical and legal positions: when should machines not decide?

### Takeaway
EU law already draws hard lines. Article 5 of the AI Act (in force since 2 Feb 2025) bans social scoring and other practices outright. GDPR Article 22 limits decisions made solely by automation that have legal or similarly significant effects. The CJEU's *SCHUFA* ruling extends Article 22 to *the party that produces the probability score* when others "draw strongly" on it. That last point hits a probability-as-a-service API directly: a Jev-like provider can itself become the regulated decision-maker.

### Cited Findings
- **AI Act Art. 5(1)(c)** bans AI social scoring that classifies people by social behaviour or personal characteristics and leads to detrimental treatment in unrelated contexts, or treatment that is disproportionate. It has applied since 2 Feb 2025 — [FPF analysis](https://fpf.org/blog/red-lines-under-the-eu-ai-act-unpacking-social-scoring-as-a-prohibited-ai-practice/); [EC AI Act Service Desk FAQ](https://ai-act-service-desk.ec.europa.eu/en/ai-act/faq/what-systems-are-prohibited-under-article-5-ai-act-eg-social-scoring-emotion-recognition); WilmerHale deep dive
- **CJEU SCHUFA (C-634/21, 7 Dec 2023).** Automatically producing a probability value (a credit score) is itself "automated individual decision-making" under GDPR Art. 22 when a third party "draws strongly" on it. The obligation falls on the scoring agency, not only on the lender — [A&O Shearman](https://www.aoshearman.com/en/insights/ao-shearman-on-data/cjeu-rules-that-a-credit-score-constitutes-automated-decision-making-under-the-gdpr); [IAPP](https://iapp.org/news/a/key-takeaways-from-the-cjeus-recent-automated-decision-making-rulings); [Cloisters](https://www.cloisters.com/latest/cjeus-first-ruling-on-article-22-gdpr-credit-scoring-is-an-automated-decision)
- **Contestability beyond explanation.** Recent work argues that explainability does not deliver contestability. The two need separate design — [Explainable AI Isn't Enough! Rethinking Algorithmic Contestability (arXiv 2605.16041)](https://arxiv.org/pdf/2605.16041) (only the title and snippet were read)
- **Amnesty** asked for a ban on using nationality or ethnicity in risk profiling, and for human-rights impact assessments before deployment — [Amnesty, Xenophobic Machines](https://www.amnesty.org/en/documents/eur35/4686/2021/en/); [EDRi](https://edri.org/our-work/amnesty-international-calls-to-ban-discriminatory-algorithms-in-its-report-xenophobic-machines/). The Dutch government later developed the IAMA (Impact Assessment for Human Rights and Algorithms) — [Utrecht University](https://www.uu.nl/en/news/iama-makes-careful-decision-about-deployment-of-algorithms-possible)

### Inferences (design requirements)
- **Acceptable-use boundary in the license/ToS and in code:** refuse or warn on schemas that look like social scoring, or like emotion recognition in the workplace or education (Art. 5). For Annex III high-risk domains (employment, credit, education, essential services, law enforcement, migration), require a deployer declaration and turn on "high-risk mode": full logging, human review required, and no silent auto-decisions.
- **SCHUFA exposure:** if we host an API that returns person-level probabilities used for significant decisions, we may be the Art. 22 controller. Open weights and self-hosting move that role to the deployer. That is a legal argument for the open design, not only a philosophical one.
- **Right to a human decision / dignity:** the "Noul/Choice" outputs should be usable as *triage and ranking for humans* by default, not as final verdicts about people. Docs should state which decision classes the project considers out of scope (for example, sentencing and benefits eligibility as a sole basis).
- **Contestability kit:** a decision ID, a human-readable summary of which evidence in `state` drove the result (even if approximate), a replay endpoint, and an appeal hook that writes the dispute into the eval set.

### Gaps
- The exact wording of AI Act Article 86 (right to an explanation of individual decision-making for high-risk systems) was not retrieved this session. Verify before citing.
- Status of any 2025–2026 "Digital Omnibus" changes to AI Act timelines or GDPR Art. 22 was not checked; this may have changed by Sep 2026.
- Philosophical literature on dignity-based objections (e.g. that being judged by statistics treats a person as a member of a reference class, not an individual) was not sourced this session.

## 6. Cross-cutting: minimum design requirements implied by the critiques (synthesis)

### Takeaway
To survive the steelman critique, an open decision model needs to be more than a better model. It must come with local validation, recalibration, abstention, reproducible and contestable decision records, subgroup and framing-robustness reports, rule baselines, and acceptable-use guardrails. Most critiques target deployment practice, so the harness and defaults *are* the product.

### Cited Findings
- Local, recurring validation needed (Epic ESM, AUC 0.63 at a new site) — [JAMA IM 2021](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2781307); [arXiv 2305.03219](https://arxiv.org/pdf/2305.03219)
- Calibration fails under shift; ensembles hold up best — [Ovadia 2019](https://arxiv.org/abs/1906.02530)
- Calibration is not the same as fairness — [Chouldechova](https://arxiv.org/pdf/1703.00056)
- The target/proxy is the main failure point — [Obermeyer 2019](https://www.science.org/doi/10.1126/science.aax2342)
- Humans defer to machine suggestions — [Dratsch 2023](https://pubmed.ncbi.nlm.nih.gov/37129490/)
- A score provider can be the regulated decision-maker — [SCHUFA via IAPP](https://iapp.org/news/a/key-takeaways-from-the-cjeus-recent-automated-decision-making-rulings)

### Inferences (requirement checklist, one line each, mapped to the critique)
1. Abstain option + out-of-distribution flag → confidence ≠ correctness, dataset shift.
2. Per-deployment recalibration + local ECE with CIs → "calibration doesn't transfer", Epic.
3. Subgroup error and calibration report, with the fairness trade-off stated openly → COMPAS/Chouldechova.
4. `target` / label-rationale field + proxy warnings; protected-attribute lint → Optum, Dutch case, Amazon.
5. Framing-robustness metrics (option permutation/addition, paraphrase) → IIA sensitivity, LLM-judge position bias.
6. Rule/logistic-regression baseline in the harness, with honest "use the rule" guidance → "just write rules".
7. Immutable decision records (model hash, schema, threshold owner, reviewer, whether the reviewer saw the output first) → moral crumple zones, Robodebt.
8. Replay + appeal hook feeding disputes into evals → contestability, Robodebt tribunal wins never feeding back.
9. Exploration/holdout + logged action probabilities for anyone retraining on outcomes → Ensign feedback loops.
10. Open weights, self-host, open reproducible evals → HN lock-in, "privacy by contract", benchmark-avoidance skepticism, SCHUFA controller exposure.
11. Acceptable-use policy + high-risk mode, with no sole-basis adverse decisions about people → AI Act Art. 5 / Annex III, GDPR Art. 22.
12. Honest positioning ("calibrated classifier that tells you how often it's wrong") → the HN "can't hallucinate is crazy" critique.

### Gaps
- No evidence was found on whether any of these mitigations (e.g. showing calibrated probabilities to users) actually *reduces* automation bias in practice. The HCI literature on uncertainty display and reliance (e.g. work on AI-assisted decisions at CHI/FAccT) was not sourced this session. This is the biggest open question: calibrated numbers may *increase* trust without improving decisions.
