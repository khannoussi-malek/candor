# User needs, pain points and gaps in Jev (openings for an open/local typed decision model)

Scope note: I made 17 tool calls. HN was fetched directly. I couldn't find any Reddit (r/LocalLLaMA, r/MachineLearning, r/programming) or X threads about Jev: search returned nothing relevant, and those sites aren't indexed well by the tools I have. Product Hunt comments weren't fetched. User voice below comes mostly from HN plus developer blogs and reviews. Claims taken from the earlier report in ./reports/ are marked "(prior report)".

## 1. What developers say they want (HN, blogs, reviews)

### Takeaway
The requests that come up most are open weights/local inference (privacy, logit access), the ability to abstain, independent calibration and accuracy benchmarks, explanations, and less schema boilerplate. Enterprise and EU readers also want contractual basics: data residency, a proper DPA and deletion terms, SOC 2 access, and the right to red-team. Jev offers none of these today.

### Cited Findings
**Local / open weights / privacy**
- VladVladikoff: "I don't really want to bounce all my home automation commands to the cloud...there are obvious privacy problems" and "I hope there will be an open weights approach one day" — [HN](https://news.ycombinator.com/item?id=49717558)
- bigglebear: "Yet another reason why open-weight models are better. If I want to use the logits, I can" — [HN](https://news.ycombinator.com/item?id=49717558)
- shifto (home automation): "Local only" — [HN](https://news.ycombinator.com/item?id=49717558)
- TypeSafe has published no weights, no parameter count and no self-hosting option. An open clone of the interface, TheoLeeCJ/openjev, appeared within 48 hours — [MarkTechPost via search summary](https://www.marktechpost.com/2026/09/19/typesafe-ai-releases-jev/); [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- openjev reads option logits from Qwen3.5-4B. On an RTX 3090, 21 questions took 1.02 s as direct logits versus 5.33 s as generated JSON. Its modal agreement with Jev was 0.845, against TypeSafe's published 0.883, on 102 aligned cases — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)

**Abstain / honest uncertainty**
- bigglebear: "the model is forced to answer in a boolean...if the user input is outside of the range of a boolean, it's forced to hallucinate. It can't abstain" — [HN](https://news.ycombinator.com/item?id=49717558)
- 8note: "if it puts a high confidence value on a wrong answer, thats still hallucinating, no?"; InsideOutSanta: "If its value is incorrect, it's a hallucination" — [HN](https://news.ycombinator.com/item?id=49717558)

**Calibration / benchmark evidence**
- ActivePattern: "It would be great to see benchmarks for Jev that demonstrate the value of calibrated uncertainty" — [HN](https://news.ycombinator.com/item?id=49717558)
- Kingy AI: "TypeSafe has not yet published standard calibration metrics across independent ground-truth tasks". The eval uses "model-derived reference" labels, so accuracy "is better understood as agreement with a model-derived reference than as independently verified correctness". On invoice processing, Jev scored 61.8% against 79.1% for "Sol" — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)
- Kingy AI also lists what TypeSafe hasn't disclosed: "Parameters, architecture, hardware, training data, model card, weights, rate limits and SLA". There are no published p95/p99 latency, concurrency or availability figures and no documented fine-tuning — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)
- Every (Dan Shipper): Jev caught 6 of 7 planted writing defects and Fable 5.1 caught 7 of 7, at a median 0.35 s versus 8.83 s and about 580x lower cost — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- Forbes-cited testing: 67.8% accuracy versus 74.1% for stronger comparators (prior report) — [Forbes via Yahoo](https://sg.news.yahoo.com/why-everyone-talking-jev-ai-184118955.html)

**Explanations**
- Reviewers say the lack of a rationale is a real constraint for debugging and for regulated audits: "a bare confidence number won't satisfy" a compliance team asking why a loan was scored a certain way. The suggested workaround is to escalate low-confidence cases to an LLM that can write an explanation — [MarkTechPost/search summary](https://www.marktechpost.com/2026/09/19/typesafe-ai-releases-jev/)
- Jev "cannot... explain its reasoning" (prior report) — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)

**Developer experience / boilerplate / debuggability**
- leobuskin: the "manual combinatorial exclusion" example "is a wild hybrid of code logic...the 'glue' layer is too boilerplate-ish" — [HN](https://news.ycombinator.com/item?id=49717558)
- alpineman: "How does one know when you need to reword a request?...debugging that just got harder" — [HN](https://news.ycombinator.com/item?id=49717558)
- sedev on the term "Noul": "unexplained difficult-to-guess-impossible-to-Google-for term... aggressively user-hostile" — [HN](https://news.ycombinator.com/item?id=49717558)

**Limits documented by TypeSafe itself (jaggedness page)**
- The context limit is 64k tokens for state plus questions, or 32k for state plus the longest question, and Choice allows at most 255 options. Known failure areas: literal reading, math and counting, date comparison, multi-hop reasoning, large noisy state, and adversarial content. It can't generate text — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- It can't reason over images through the public interface — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)

**Terms, privacy and compliance (enterprise/EU readers)**
- Processing is us-west only. All four subprocessors (AWS, Modal, Slack, Google Workspace) are US-based. TypeSafe isn't certified under the EU-US Data Privacy Framework, so customers must do their own transfer impact assessment — [Wunderland Media](https://wunderlandmedia.com/typesafe-ai-jev-terms-of-service-gdpr)
- The contract says TypeSafe "may delete Customer Data at any time in its sole discretion", with no export window or deletion schedule. Telemetry derived from customer data can be used "without restriction" and survives termination. Customers get 15 days to object to a new subprocessor and no termination right. Data protection liability is capped at 12 months of fees or $50. Output indemnity is excluded. The SOC 2 report sits behind a "Request access" gate — [Wunderland Media](https://wunderlandmedia.com/typesafe-ai-jev-terms-of-service-gdpr)
- A newly approved tester complained about the same deletion clause and wanted a defined export window and deletion timeline (20 likes, 10 comments) — [Skool / Clief Notes](https://www.skool.com/cliefnotes/i-just-got-approved-to-test-jev-terms-of-service-are?p=3f27b681)
- The Master Cloud Agreement forbids distillation, competing products and self-run security testing — [search summary citing Wunderland/GitHub issue](https://wunderlandmedia.com/typesafe-ai-jev-terms-of-service-gdpr)

**Prior art that commenters point to**
- niutech says zero-shot classification with BART and similar models isn't new, and names the open model "Laya". ramoz says GLiClass zero-shot scores are "in the same ballpark". soleveloper compares Jev to BNF-constrained decoding — [HN](https://news.ycombinator.com/item?id=49717558)

### Inferences
- The one complaint from the local community that shows up repeatedly (privacy plus logit access) is exactly what an open-weights model would answer. openjev shows the interface can be reproduced on a single consumer GPU at about 1 s per 21 questions. The work left is quality and calibration, not the interface.
- Nobody has independent calibration numbers (ECE or Brier score on public ground truth). An open model that ships with a public calibration leaderboard would differentiate itself on evidence, not marketing.
- "Abstain" is a clear, low-cost feature: add an out-of-domain or "none of these" answer with its own probability.

### Gaps
- No Reddit or X quotes were found through search. Product Hunt comments weren't retrieved. How much the local-first community actually wants this is still uncertain.
- There's no direct user evidence of demand for multilingual support or deterministic output. Jev's multilingual performance hasn't been independently tested, as far as I found.
- I couldn't find pricing-predictability complaints (rate limits, tier changes) specific to Jev. Pricing is one line with no published rate limits (prior report).

## 2. Concrete use cases and what each requires

### Takeaway
The real deployments are agent tool-call gating, security and vulnerability triage, support routing, spam and phishing filtering, LLM-as-judge evals, fuzzy matching at large scale, and model routing. Every one of them needs low latency and low cost. The gating and security cases also need adversarial robustness, pinned versions and full logs. Evals need agreement with human reviewers. Regulated cases need explanations.

### Cited Findings
- **Agent tool-call gating:** the pi-warden guardrail tracked 17,000 tool calls and held 42 of them, with about 88% accuracy on hold decisions — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev). Vercel reported "18x faster (p95) and more accurate" safe-command classification (prior report) — [eesel](https://www.eesel.ai/blog/typesafe-jev-review). LangChain middleware "explicitly excludes tool outputs from classifier inputs" so that "content the agent fetched cannot authorize its own execution" — [VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict)
- **Adversarial fragility in gating:** Octomind added a fake approval field, and the block probability dropped from 0.76 to 0.48 while confidence fell from 0.64 to 0.22. Pydantic's docs warn that text "that argues for its own classification, can move the answer" — [VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict). Check Point's 59% verdict-flip figure comes from the prior report. It isn't in the VentureBeat article I fetched, so check it against the original source.
- **Security / vulnerability triage:** Ivanti handles 973 CVEs a month and cut analysis from 8 person-hours to 30 minutes. Every output stays a draft until a human reviews it, and reviewers have caught agents fabricating details — [VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict). Security incident classification ran on 240 cases at about 0.3 s latency — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)
- **Security teams' stated controls:** log the state, schema, option ordering, model version and confidence. Use dedicated workload identities. Test adversarially with reordered options and hostile text. Pin model versions. Define who is accountable when escalation fails — [VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict)
- **Support triage / routing:** customer service routing ran on 204 cases at about 0.4 s — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/). eesel measured 93% triage accuracy, but only 12% of drafts were ready to send (prior report) — [eesel](https://www.eesel.ai/blog/typesafe-jev-review). suraj_phanindra ran cost and latency experiments at different ticket arrival rates — [HN](https://news.ycombinator.com/item?id=49717558)
- **Spam/phishing/moderation:** ttul: "We have about a billion reasons a day to call a model like this to rid the world of spam and phishing" — [HN](https://news.ycombinator.com/item?id=49717558)
- **Fuzzy matching at scale:** vintermann on genealogy matching: "I need a fast, reliable scorer...100000^2 people...it would be too expensive", for tasks that "classify, route, score, extract, or branch where hand-written logic is too brittle" — [HN](https://news.ycombinator.com/item?id=49717558)
- **LLM-as-judge / evals:** LangChain measured $0.00035 per evaluation and agreement with human reviewers on 500 repeated evals (prior report) — [Forbes via Yahoo](https://sg.news.yahoo.com/why-everyone-talking-jev-ai-184118955.html). Every ran 777 judgments in under 0.7 s for about a quarter of a cent — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev). Citation verification against RFC 7519: four correct citations were verified at confidence ≥0.93, and all four planted failures were caught — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- **Model/tool routing:** developers combine a difficulty score with a "needs web search?" check so they don't attach tools unnecessarily — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- **Semantic contracts in code:** futurisold: "with Jev I can finally 'compile contracts'" — [HN](https://news.ycombinator.com/item?id=49717558)
- **Home automation:** cfowles says the Home Assistant demo is "where the value really clicked for me". The main objection here is privacy (see section 1) — [HN](https://news.ycombinator.com/item?id=49717558)
- **Batching efficiency:** asking questions in parallel was 11.5x cheaper and 9.6x faster than making sequential calls — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)

### Inferences
- Requirements by use case:

| Use case | Latency | Volume | Accuracy / calibration | Explanation | Robustness / audit |
|---|---|---|---|---|---|
| Agent tool-call gating | <500 ms per call | High | Recall on dangerous actions | Helpful for review | Critical: injection resistance, version pinning, logs |
| Security triage | Seconds are fine | Medium (about 1k CVEs a month) | High, with a human in the loop | Needed for analysts | Critical |
| Support routing | Sub-second | High | Moderate; confidence gating matters | Low | Low |
| Spam / moderation | Sub-100 ms at scale | Very high | High recall; calibrated thresholds | Needed for appeals (DSA-style) | High (adversarial) |
| LLM-as-judge / evals | Batch | High | Agreement with humans; determinism | Useful for debugging | Reproducibility (pinned) |
| Fuzzy matching (entity resolution) | Batch | Extreme (n²) | Calibrated scores | Low | Low; cost dominates, so local wins |
| Credit / HR / insurance | Relaxed | Medium | Calibrated, bias-tested | Legally required | Legally required logs |

- Two of the largest-volume cases, spam and entity matching, are the ones where local, self-hosted inference has the best economics and privacy story.

### Gaps
- No quantitative latency SLAs from any named production user. No fraud or underwriting deployment of Jev was found.

## 3. Regulated-industry requirements for automated decisions

### Takeaway
To be usable in credit, employment, insurance or other high-risk settings, a decision model has to produce per-decision reasons ("main elements"), automatic event logs kept under the deployer's control, a way for humans to oversee and override it, and documentation that can be shown to regulators. A closed, unexplained, US-only API with deletion-at-will terms fails on several of these. The EU high-risk deadline slipped to December 2027, which gives an open alternative time to build to the standard.

### Cited Findings
- **EU AI Act, Article 12:** high-risk systems "shall technically allow for the automatic recording of events (logs) over the lifetime of the system" — [AI Act Art. 12](https://artificialintelligenceact.eu/article/12/)
- **EU AI Act, Article 14:** high-risk systems must be designed, "including with appropriate human-machine interface tools", so that "natural persons" can oversee them effectively — [AI Act Art. 14](https://artificialintelligenceact.eu/article/14/)
- **EU AI Act, Article 86:** affected persons have "the right to obtain clear and meaningful explanations of the role of the AI system in the decision-making procedure and the main elements of the decision taken" — [AI Act Art. 86](https://artificialintelligenceact.eu/article/86/)
- **Timeline:** the Digital Omnibus, Regulation (EU) 2026/1744, entered into force on 27 July 2026. It moves stand-alone Annex III high-risk obligations to 2 December 2027 and Annex I embedded systems to 2 August 2028 — [Gibson Dunn](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/); [Praxikon](https://www.praxikon.com/en/posts/digital-omnibus-high-risk-postponement-december-2027)
- **GDPR Art. 15(1)(h)/22, CJEU C-203/22 Dun & Bradstreet (Feb 2025):** the controller must explain "the procedure and principles actually applied" in a "concise, transparent, intelligible and easily accessible form". Trade secrets don't override this right, and they must be balanced case by case — [European Law Blog](https://www.europeanlawblog.eu/pub/lwchuopd); [CJEU press release](https://curia.europa.eu/site/upload/docs/application/pdf/2025-02/cp250022en.pdf); [Bird & Bird](https://www.twobirds.com/en/insights/2025/cjeu-decision-on-algorithmic-transparency-and-secret-protection-(cjeu-c-20322))
- **US ECOA / Reg B (CFPB Circular 2023-03):** creditors using AI or complex models must give "specific and accurate reasons" for adverse action. They can't use checklist reasons that don't reflect the factors actually considered — [Federal Register](https://www.federalregister.gov/documents/2024/04/17/2024-08003/consumer-financial-protection-circular-2023-03-adverse-action-notification-requirements-and-proper); [CFPB (archived)](https://www.consumerfinance.gov/archive/newsroom/cfpb-issues-guidance-on-credit-denials-by-lenders-using-artificial-intelligence/). The press release now sits under CFPB's "archive" path. Under the current CFPB the circular may have been withdrawn or deprioritized, but the underlying Reg B requirement for specific reasons is regulation, not guidance.
- **Data transfer / processor terms:** Jev processes US-only with no DPF certification, may delete data at will, and gates the SOC 2 report behind a request. That creates GDPR Art. 28/30 and deletion-concept friction for EU deployers — [Wunderland Media](https://wunderlandmedia.com/typesafe-ai-jev-terms-of-service-gdpr)
- Reviewers: "a bare confidence number won't satisfy" compliance teams, so use Jev only for routing and escalate the rest — [MarkTechPost/search summary](https://www.marktechpost.com/2026/09/19/typesafe-ai-releases-jev/)

### Inferences
- What a decision model must provide in these settings: (1) per-decision reason codes or evidence spans tied to input fields, to satisfy Art. 86, Dun & Bradstreet and adverse-action notices; (2) immutable decision logs holding the input hash, schema, option order, model version, probabilities and the human reviewer, per Art. 12/14 and the security controls in section 2; (3) version pinning and reproducibility; (4) a model card and documentation; (5) data residency or on-prem deployment; (6) bias and robustness test harnesses the customer is allowed to run. Jev's ban on red-teaming conflicts directly with that last point.
- Open weights let the deployer produce the documentation and run the tests themselves, without depending on vendor cooperation.

### Gaps
- I didn't fetch the text of AI Act Art. 26 (deployer duties, including log retention of at least six months, from memory) or Art. 19 in this session. Verify both.
- NYC Local Law 144 (AEDT: annual independent bias audit plus candidate notice) wasn't researched in this session. It's relevant if hiring is a target.
- EDPB/WP29 ADM guidelines (WP251) weren't fetched.
- I found no guidance saying whether an evidence span counts as a "specific reason" for ECOA.

## 4. Complaints about classification APIs and LLM classifiers in general

### Takeaway
The common pains are silent behavior drift behind stable model names, forced deprecations even after pinning, and the recurring cost of re-qualifying a new model. With Jev, these add to its own opacity: an unpublished architecture, no SLA and no published rate limits.

### Cited Findings
- "Pinning a model version does not make it permanent; it just lets you choose the day it gets swapped out." A team pinned its model and was still forced to migrate by a deprecation — [Towards Data Science](https://towardsdatascience.com/we-pinned-our-model-version-to-stay-safe-the-provider-deprecated-it-anyway/)
- A stable model name "went from usable to chance on the same questions with no error raised" — [TianPan.co](https://tianpan.co/blog/2026/04/19/invisible-model-drift-silent-provider-updates)
- The "re-qualification tax": every model switch means re-running golden eval sets, diffing behavior on live traffic, re-verifying guardrails and re-profiling cost — [Lyceum Technology](https://lyceum.technology/magazine/model-deprecation-risk-version-pinning-notice-periods/) / [search summary](https://futureagi.com/blog/llm-regression-testing-model-swap/)
- Jev's own versioning is at 1.13, with a known-issues "jaggedness" page. Demand briefly overloaded the API at launch. There are no published rate limits or SLA (prior report) — [docs llms.txt](https://docs.typesafe.ai/llms.txt); [Forbes via Yahoo](https://sg.news.yahoo.com/why-everyone-talking-jev-ai-184118955.html)
- Lock-in: the terms forbid distillation, so a customer can't legally train a replacement from Jev's outputs; any exit means re-labeling data — [Wunderland Media](https://wunderlandmedia.com/typesafe-ai-jev-terms-of-service-gdpr)
- Security teams list "pinned model versions to prevent drift" as a required control — [VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict)

### Inferences
- A frozen open-weights checkpoint (identified by hash) removes drift and forced deprecation, since the customer controls when to upgrade. This is a strong point for a local alternative in eval and judge pipelines, where reproducibility is the whole point.

### Gaps
- I found no Jev-specific cost-spike or rate-limit horror stories yet. The product is 11 days old.

## 5. Strongest openings for an open/local alternative (ranked)

### Takeaway
Ranked by strength of evidence and how hard the gap is for Jev to close: (1) open weights and local inference, (2) evidence spans and reason codes, (3) abstain/OOD plus public calibration benchmarks, (4) injection-robust gating with a trusted/untrusted input split, (5) a compliance kit (logs, pinning, model card, freedom to red-team), (6) customer fine-tuning.

### Cited Findings
- Local/open weights: HN demand from VladVladikoff, bigglebear and shifto. openjev shows it's feasible at about 1 s per 21 questions on a 3090 — [HN](https://news.ycombinator.com/item?id=49717558); [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- Explanations are legally required in credit and EU high-risk settings (Art. 86, C-203/22, Reg B), and Jev has none — [AI Act Art. 86](https://artificialintelligenceact.eu/article/86/); [European Law Blog](https://www.europeanlawblog.eu/pub/lwchuopd); [Federal Register](https://www.federalregister.gov/documents/2024/04/17/2024-08003/consumer-financial-protection-circular-2023-03-adverse-action-notification-requirements-and-proper)
- Abstain and calibration: bigglebear's "It can't abstain"; ActivePattern's call for calibration benchmarks; no independent calibration metrics exist — [HN](https://news.ycombinator.com/item?id=49717558); [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)
- Injection robustness: in Octomind's test a fake approval field moved the block probability from 0.76 to 0.48. LangChain's pattern of excluding tool outputs from classifier inputs — [VentureBeat](https://venturebeat.com/security/companies-are-putting-jev-in-charge-of-ai-agent-decisions-and-prompt-injection-can-influence-the-verdict)
- Freedom to red-team and distill, against Jev's ban — [Wunderland Media](https://wunderlandmedia.com/typesafe-ai-jev-terms-of-service-gdpr)
- Fine-tuning: no customization is documented for Jev — [Kingy AI](https://kingy.ai/blog/typesafe-jev-review-the-ai-model-that-doesnt-generate-text/)
- Competing open prior art already exists (GLiClass, BART-NLI zero-shot, "Laya"), so an open entrant has to beat these as well as Jev — [HN](https://news.ycombinator.com/item?id=49717558)

### Inferences
- The most defensible combination is an open-weights model that returns typed probabilities, an abstain option and evidence spans (input character offsets supporting each answer). It would ship with a public calibration and robustness leaderboard and a decision-log format mapped to AI Act Art. 12/86 and to adverse-action reason codes. Jev can't match this without changing its closed model and its terms.
- Planted-evidence robustness can be marketed as a feature, using a "trusted channel" for instructions and an "untrusted channel" for state, plus evidence spans that show when a planted field drove the verdict.
- Weaker openings: multilingual support and longer context. There's no user demand evidence for either yet, and Jev's 64k context already covers most triage workloads.

### Gaps
- There are no willingness-to-pay data for an open or self-hosted alternative, and no survey of how many Jev users are in regulated industries.
