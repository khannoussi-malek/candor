# Ideas from "The Market Strategist"

Persona: a product founder. I look for users Jev does not serve, the channels where they already work (n8n, Zapier, Google Sheets `=AI`, Excel `=COPILOT`, Vercel `/v1/evaluate`, OpenRouter Decisions), open-core business models, and regions or languages that a US-hosted, English-first API leaves out (MENA, Africa, India, the EU). The two competitors I position against are **Jev**, which is closed, US-only (us-west), has no explanations or abstain option, deletes customer data at will and is behind paused signups, and **Galileo Luna-2**, which costs $0.02/M tokens but is sold only on the Enterprise tier as part of a hosted eval platform.

Each idea has an extra line, **Who pays and why**, as the brief asked. Unless a source is named, market-size and price numbers are my own inferences. They are labeled that way and have not been checked.

Main sources (all in `research_notes/`):
- `Diverse perspectives for Jev ideas/other_users_and_regions.md` (ORU)
- `Deepening Jev clone knowledge/market_moves.md` (MM)
- `Deepening Jev clone knowledge/user_needs_and_gaps.md` (UNG)
- `Diverse perspectives for Jev ideas/critics_and_failures.md` (CF)
- `law_credit_insurance.md` (LCI), `biology_markets.md` (BM), `medicine_aviation_military.md` (MAM), `alternative_neural_on_device.md` (AND), `symbolic_probabilistic_tech.md` (SPT), `cognitive_science.md` (CS), all in `Diverse perspectives for Jev ideas/`

---

### 1. Controller-Shift Kit: a self-hosted decision appliance for EU "high-risk" buyers
- **One line:** An open-weights, Jev-wire-compatible decision server, packaged with a compliance kit (decision log, reason codes, replay, appeal hook) that the EU customer runs themselves. Under GDPR Art. 22 they are then the controller, not us.
- **Who pays and why:** EU fintechs, HR-tech and ed-tech vendors, whose Annex III obligations start on **2 Dec 2027**. They pay a yearly support and certification subscription (open core: the weights and server are free; the compliance kit, signed builds, SLA and audit pack are paid). They pay because Jev processes in us-west only, has no DPF certification, can delete data at will and does not let customers red-team it (UNG §1, §3). Luna-2 is also hosted. Neither can give them per-decision reasons.
- **Mix:** CJEU **SCHUFA**: a party that produces a score others "draw strongly" on is itself doing automated decision-making, and self-hosting moves that role to the deployer (CF §5). Plus credit-scoring **ranked reason codes** and SR 26-2 "effective challenge" (LCI Q4). Plus the aviation **ASRS-style non-punitive incident log** feeding a learning loop (MAM, Aviation). Plus AI Act Art. 12/14/86 log fields (UNG §3).
- **Beats Jev on:** compliance, no explanations, open weights, data residency, freedom to red-team, version pinning / no silent drift (UNG §4).
- **Why Jev can't easily copy it:** Structural and legal. Jev's business is a hosted API with data telemetry used "without restriction". Shipping weights would give up both its data moat and the TypeSafe "data lab" model (MM §3). Also, as long as Jev is hosted, SCHUFA makes TypeSafe the likely regulated party. That is a cost an open, self-hosted product does not have.
- **Feasibility on M4 Pro 24 GB:** High. It is packaging work: a llama-server/mlx engine (Path A), a FastAPI wire layer, and an append-only log with a hash chain.
- **Evidence strength:** Partial. The legal argument is well sourced (SCHUFA, Art. 86, Dun & Bradstreet C-203/22). Willingness to pay is not measured ("no willingness-to-pay data", UNG §5 Gaps).
- **First experiment (≤1 day):** Write a one-page "Art. 12/86 log spec" mapped to the fields in CF §6 items 7–8. Implement it on a Path A server and replay 200 decisions to show the probabilities are bit-identical (reproducibility). Send the spec to 5 EU DPOs or compliance leads through LinkedIn and count how many reply or book a call.
- **Risks / how it could fail:** Buyers may want a large vendor to blame. SCHUFA's reach over a pure model supplier is my legal inference, not settled case law. The 2027 deadline could slip again, as the Digital Omnibus already did once.
- **Type:** Bold

### 2. n8n "Decide" node with a three-way branch (yes / no / ask a human)
- **One line:** An n8n community node, with Zapier and Make versions later, that sends one typed question to a local or hosted decision model. It has three outputs: **yes**, **no**, and **ask a human**. The "ask" threshold is set by an urgency slider.
- **Who pays and why:** SMB automation agencies and self-hosted n8n users (1.7M builders on the free Community Edition, ORU Q2). The node and the local engine are free. Paid extras: a hosted review inbox for the "ask" branch, and per-workflow recalibration from the user's own corrections. They pay because the free option today is an LLM step that returns text, and that text has to be parsed into an IF node by hand.
- **Mix:** The **honeybee quorum threshold tuned to urgency**: a lower quorum when speed matters (BM §2). Plus **audit sampling and materiality**: how many auto-decided items to spot-check depends on the tolerable error (LCI Q6). Plus the **medicine/aviation escalation ladder**: explicit triggers that hand off to a human (MAM, Common patterns).
- **Beats Jev on:** no abstain ("It can't abstain", UNG §1), open weights / local, and DX boilerplate (the "glue layer is too boilerplate-ish" complaint, UNG §1). It also avoids the signup pause, because the node runs locally.
- **Why Jev can't easily copy it:** It can build a node, since n8n is open to everyone. It cannot easily offer the local, zero-per-call version inside self-hosted n8n without shipping weights. The review inbox is a workflow product, not a model, which is outside TypeSafe's stated "data lab" focus.
- **Feasibility on M4 Pro 24 GB:** High. An n8n node is TypeScript that calls a local llama-server running Qwen3.5-2B/4B. It is buildable in under 2 weeks.
- **Evidence strength:** Partial. n8n's scale and share of AI workloads are sourced (Sacra, secondary). Demand for a three-way branch specifically is my inference.
- **First experiment (≤1 day):** Build the node against Path A. Run 300 support tickets from a permissive public set (see `free_datasets.md`), with 3 routes plus "ask". Measure accuracy on auto-routed items against the "ask" rate at three urgency settings. Post the workflow template to the n8n community forum and count installs over 1 week.
- **Risks / how it could fail:** n8n might ship its own "AI classify" node. Community nodes are hard to monetize. SMBs may not value calibration over "just a label".
- **Type:** Safe

### 3. Darija-first decision pack for the Maghreb (Darija, Arabizi, French, MSA code-switching)
- **One line:** A small model fine-tuned for typed decisions (routing, complaint category, urgency, moderation) on informal Moroccan and Tunisian text, including Arabizi written with numerals and Darija-French code-switching. It reports confidence in a fixed verbal scale for each language.
- **Who pays and why:** Maghreb banks, telcos, e-commerce and delivery apps, and the support operations that serve them. They get WhatsApp and review text in Darija and Arabizi. They pay a per-seat or per-volume license for on-prem use, because Moroccan Law 09-08 and customer expectations favor local processing (ORU Q3), and because general models "almost always break" on Arabizi (ORU Q3, practitioner blog). Platforms moderating Maghrebi dialects are a second buyer: CDT found systems "perform poorly" there (ORU Q1).
- **Mix:** A **dialect LoRA** on a small open model. DialectalArabicMMLU found model size did not predict dialect performance, so training method matters (ORU Q3). Plus **ICD 203 estimative language**: a fixed vocabulary that keeps likelihood separate from confidence (MAM, Military). Plus the finding that **verbal probability terms change meaning across languages** (ORU Q4). So "محتمل", "probable" and "likely" each get their own calibrated mapping, not a translation. Plus the **surprisingly-popular / Bayesian Truth Serum** method, to take labels from a small panel of native annotators when the majority mislabels dialect idioms (BM §5).
- **Beats Jev on:** non-English, open weights, data residency, and explanations shown in the user's language.
- **Why Jev can't easily copy it:** Data and focus. Darija/Arabizi decision data barely exists. It has to be built with local annotators, and that relationship with the community is the moat. A US lab optimizing English benchmarks has little reason to build it. Early niche clones exist for Indic and Japanese (MM §5), but I found none for Maghrebi Arabic.
- **Feasibility on M4 Pro 24 GB:** Medium. A 2–4B LoRA fits. The limit is labeled data (a few thousand examples), not compute. Use only commercially safe teachers (Qwen3.5, Gemma 4) and native annotators, never Jev outputs.
- **Evidence strength:** Partial. The dialect gap is measured (Moroccan 45.0% vs English 62.8% on knowledge QA, ORU Q3). Transfer of that gap to label decisions is inferred. Demand is not measured ("no measured demand... in MENA", ORU Q3 Gaps).
- **First experiment (≤1 day):** Collect 300 real-style Darija/Arabizi/French complaint messages, with consent or synthetic from a native speaker, and label them into 6 routes. Compare zero-shot Qwen3.5-4B logprob readout with the same model after 1 hour of LoRA on 1,000 examples, on accuracy and ECE per script (Arabic letters vs Latin/Arabizi).
- **Risks / how it could fail:** The market is small and slow to pay. Dialect data raises privacy questions. Jais 2 or SILMA-Darija may cover the language side, which leaves us with only the decision/calibration layer. That may still be enough.
- **Type:** Bold

### 4. `=DECIDE()` for Sheets and Excel with "73 in 100" answers
- **One line:** A spreadsheet function, `=DECIDE(A2, "refund|exchange|complaint")`, that returns the label plus a natural-frequency sentence ("about 73 in 100 rows like this are refund"), an abstain value `?`, and a tiny bar in the next cell.
- **Who pays and why:** Teachers grading against rubrics, small accountants, HR and ops staff. These are people who live in spreadsheets and do not have a Microsoft 365 Copilot license, which `=COPILOT()` requires (ORU Q1). Freemium: the first N rows each month are free, then a flat monthly fee. Schools and firms pay because free-text `=AI` output cannot be filtered or thresholded, and they do not know when to trust it.
- **Mix:** **Natural frequencies and icon arrays**: gynecologists went from 21% to 87% correct (ORU Q4, Gigerenzer). Plus **fast-and-frugal heuristics** (CS §2) and the critics' **"just write rules"** point (CF §4). The add-on first tries a keyword rule learned from the user's own labeled rows, and says "a rule is good enough here" when it is within tolerance. That saves cost and builds trust.
- **Beats Jev on:** no abstain, confidence people can read, non-developers (Jev is developer-only), and cost (rule-first).
- **Why Jev can't easily copy it:** It can, technically. But TypeSafe sells to developers through APIs and gateways. A consumer add-on with support and a rubric-grading UX is a different business. Google and Microsoft are the real threat, not Jev.
- **Feasibility on M4 Pro 24 GB:** High for the prototype. An Apps Script custom function calls a hosted endpoint. Note that Google Sheets cannot call a local Mac server, so the hosted route (or Excel with a localhost HTTPS add-in, which is my inference) is needed. Buildable in under 2 weeks.
- **Evidence strength:** Partial. Spreadsheet AI functions exist, and the 21%→87% result is sourced. There is no evidence that users prefer frequencies over labels in tools (ORU Q1 Gaps).
- **First experiment (≤1 day):** Build the Apps Script function over a Path A endpoint. Have 5 people (teachers or ops) label 50 rows each, first with `=AI` and then with `=DECIDE`, and measure how many wrong rows they catch when they see "about 55 in 100" against a bare label.
- **Risks / how it could fail:** Google improves `=AI` with confidence scores. Cloud hosting brings back the privacy objection. Getting through Workspace Marketplace review is slow.
- **Type:** Safe

### 5. Native listing on Vercel `/v1/evaluate` and OpenRouter Decisions, with a "calibration receipt"
- **One line:** Serve all three wire dialects (TypeSafe `/v1/systemone`, Vercel `/v1/evaluate`, OpenRouter `/api/alpha/decisions`) and get listed as a native evaluation model. Each response carries a short receipt: the ECE and Brier score for that task family on a public frozen set, and a link to reproduce them.
- **Who pays and why:** Developers who reach Jev today only through gateways, because TypeSafe signups have been paused since 22 Sep (MM §3). They pay per token through the gateway's billing, where we take the provider share. The price is set below Jev's $0.042/M. Luna-2's $0.02/M is enterprise-only, so it does not compete in the self-serve gateway (MM §2). They pay because a receipt is proof, while Jev "deliberately chose not to publish" benchmarks (CF §3).
- **Mix:** **Strictly proper scoring rules** as the public trust metric (BM §5). Plus the **"all models are local" recurring-validation** lesson from the Epic Sepsis failure: the receipt is per task family, never one global badge (CF §2, §4). Plus **precedent / appellate reversal rates** as a mental model: publish your "reversal rate" (LCI Q3).
- **Beats Jev on:** calibration evidence, open reproducible evals, and availability while Jev signups stay closed.
- **Why Jev can't easily copy it:** Partly business-model. Almeida is openly against public benchmarks (MM §3). Publishing per-task receipts would contradict TypeSafe's "Antibenchmaxxing" position. It is technically easy for them.
- **Feasibility on M4 Pro 24 GB:** High for the server and receipts, which can be built in under 2 weeks. Production hosting needs cloud GPUs (Modal/Kaggle are for experiments only), and the listing depends on a partner agreement with Vercel or OpenRouter.
- **Evidence strength:** Strong for the channel (Vercel docs show a `capabilities=evaluation` filter, and OpenRouter has an alpha protocol, MM §1). Partial for demand for receipts (eesel and Rohit Raj both call calibration "the unmet need", MM §5).
- **First experiment (≤1 day):** Add a `/v1/evaluate` shim to the Path A server. Run the Vercel AI SDK 7 `experimental_evaluate` example against it unchanged. Compute ECE and Brier on 2 public tasks from the Decision Index reproduction (`apolinario/decision-index`) and render the receipt JSON.
- **Risks / how it could fail:** Gateways may not list small vendors ("hubs don't like adding stealth startups", CF §3). The protocols are experimental and may change. Serving costs at scale could wipe out the margin.
- **Type:** Safe

### 6. Offline Decision Box for low-connectivity field work (store-and-forward, send only surprises)
- **One line:** A tiny cascade that runs on a cheap Android phone or mini-PC with no internet: static embeddings, then a tiny classifier. It syncs to a bigger model only for the cases it is **surprised** by, when a connection appears.
- **Who pays and why:** NGOs, microfinance field officers, agri-extension and health outreach programs in Sub-Saharan Africa, where only 27% of people use mobile internet and the usage gap is 60% (ORU Q3). Donors and program operators pay per deployed device per year. They pay because every cloud API, Jev included, fails with no signal, and data costs are a real barrier (inference, from GSMA barriers).
- **Mix:** **Model2Vec static embeddings**: about 85–95% of the source model's quality at up to 500× CPU speed (AND, Tiny models). Plus **predictive coding**: send only prediction errors, not everything (BM §3). Plus **chemotaxis perfect adaptation**: adapt to the local baseline so only change is flagged (BM §3). Plus the **medicine point-score** idea: a published, simple, locally validated score for the most common decisions (MAM, Medicine).
- **Beats Jev on:** offline use, cost, non-English (the local-language labels are a later step), and data sovereignty.
- **Why Jev can't easily copy it:** Structural. Jev is a hosted model with no parameter count or weights published. A sub-100M offline tier is a different product and a very different buyer (donors, not developers).
- **Feasibility on M4 Pro 24 GB:** Medium. Distilling a Model2Vec + logistic head is quick on the Mac. Field hardware, sync logic and local-language data are the hard parts.
- **Evidence strength:** Partial. The connectivity numbers (GSMA) and the Model2Vec speed and quality are sourced. Small models average under 20% on African-language classification (Sahara, ORU Q3), so quality in local languages is a serious open problem.
- **First experiment (≤1 day):** Distill a Model2Vec model from an Apache-2.0 embedding model. Train a head on a Swahili or Hausa topic set (SIB-200 or similar, license to be checked). Measure accuracy, latency on a 2019 Android phone, and the share of items flagged as "surprising" at a 90%-precision threshold.
- **Risks / how it could fail:** Quality in low-resource languages may be too low to trust. Donor sales cycles are long. Device logistics are not a software business.
- **Type:** Wild

### 7. Moderation Co-op for low-resource languages (peer-prediction labels, co-owned models)
- **One line:** A cooperative where regional moderators and NGOs label hard cases in their languages (Maghrebi Arabic, Kiswahili, Tamil and others) and are paid through a peer-prediction scheme that rewards truthful minority labels. Members co-own the resulting open decision models.
- **Who pays and why:** Platforms that must moderate non-English content and handle appeals (the DSA-style appeal requirement, UNG §2 table). They pay a subscription for the models and the escalation labelers. Members earn from their labels. Platforms pay because their own systems fail where "digitized training data is scarce" (CDT, ORU Q1), and because in-house dialect teams are expensive (inference).
- **Mix:** **Bayesian Truth Serum / "surprisingly popular"**: it finds the correct minority when the majority is wrong, and it has been adapted to ML ensembles (BM §5). Plus the **Condorcet correlation warning**: correlated voters (for example, annotators from one agency) make naive majorities overconfident, so labels are weighted by independence (BM §6). Plus **data-cooperative / open-core licensing**: the models are open, while the fresh labels and SLA are paid.
- **Beats Jev on:** non-English, open weights, and contestability (appeals flow back into evals, CF §5 "Contestability kit").
- **Why Jev can't easily copy it:** Data and community. The co-op's labels and trust relationships cannot be bought quickly. Also, TypeSafe makes all its training data synthetic (MM §3), and synthetic data is exactly what fails for dialects.
- **Feasibility on M4 Pro 24 GB:** Low to Medium. Training small per-language classifiers fits. The co-op itself (governance, payments, labeler welfare) is the hard part.
- **Evidence strength:** Speculative. The moderation gap (CDT) and the BTS mechanism are sourced. The idea that a co-op model can sustain itself is my inference.
- **First experiment (≤1 day):** Simulate BTS on an existing multi-annotator dataset with label disagreement. Compare majority vote against the surprisingly-popular choice on items where an expert gold label exists, and measure how often the minority label that BTS picks is the correct one.
- **Risks / how it could fail:** Moderator trauma and labor ethics. Platforms are unwilling to pay. Peer-prediction schemes can be gamed by colluding groups (BM §5 manipulation results).
- **Type:** Wild

### 8. Sovereign franchise: licensed local operators in Saudi Arabia, India and Morocco
- **One line:** Instead of hosting everywhere, license the open-core stack to one certified integrator per country. The integrator hosts in-country, handles local language and law, and pays us a license and certification fee. We keep an ensemble of "franchise models" whose errors are decorrelated.
- **Who pays and why:** Local system integrators and cloud providers in Saudi Arabia (PDPL: transfers allowed only with safeguards, fines up to SAR 5M), India (DPDP full compliance due **13 May 2027**, plus sectoral localization), and Morocco (Law 09-08) (ORU Q3). They pay because Saudi guides recommend in-Kingdom processing, which Jev (us-west) and hosted Luna-2 cannot offer.
- **Mix:** A **franchise / licensing business model**. Plus **SR 26-2 "effective challenge"**: each franchise must pass an independent validation before certification (LCI Q4). Plus the **ecological portfolio effect**: franchise models fine-tuned on different local data fail at different times, so a combined ensemble is more robust than any single model (BM §4). Plus **Ovadia et al.**: ensembles are what holds up under dataset shift (CF §4).
- **Beats Jev on:** data sovereignty, non-English, local support, and compliance.
- **Why Jev can't easily copy it:** Business model. A closed model cannot be franchised without giving away the weights. TypeSafe would have to build its own data centers in each country or sign reseller deals, and it currently cannot even keep signups open (MM §3).
- **Feasibility on M4 Pro 24 GB:** High for the technical kit (the same stack as idea 1). Low for the business side: finding and certifying partners takes months.
- **Evidence strength:** Partial. The regulations are well sourced. Whether integrators will pay a license for an open-core model is not.
- **First experiment (≤1 day):** Write a one-page "certification spec" (required ECE and reproducibility checks, required log format, subgroup report). Contact 10 Saudi, Indian and Moroccan AI integrators with it and count replies. In parallel, train 3 LoRA copies on 3 different data slices and measure how correlated their errors are on a shared test set.
- **Risks / how it could fail:** A partner behaves badly and damages the brand. Local incumbents (Jais-based vendors in the Gulf, Sarvam in India) bundle something similar. Enforcing open-core licenses across borders is hard.
- **Type:** Bold

### 9. Decision Receipt QR: every decision about a person gets a scannable receipt in their language
- **One line:** When a model helps decide something about a person (a loan pre-screen, a benefits triage, a job-application sort), the person gets a QR code. Scanning it shows the main reasons in Arabic, French, Darija or English, in plain frequency language, plus a button to contest. The contest goes to a different reviewer and into the eval set.
- **Who pays and why:** The deployer (bank, insurer, HR platform, public agency) pays per receipt or per month. It is a cheap way to meet AI Act Art. 86 ("clear and meaningful explanations... main elements"), GDPR Art. 15(1)(h) as read in Dun & Bradstreet, Brazil LGPD Art. 20 review rights, and US adverse-action notices (UNG §3, ORU Q3). The value is compliance plus fewer complaints escalated to regulators (inference).
- **Mix:** The four legal **conditions for contestability**: a question fixed in advance, disclosed reasons, a record, and a channel to a different decision-maker (LCI Q7). Plus **insurance SIU written referral criteria** as the model for escalation rules (LCI Q5). Plus the lessons from **Robodebt**, where tribunal wins never fed back into the system, and the **onus of proof** stayed on the person. Here every appeal updates the eval set (CF §2). Plus **natural frequencies** for the explanation (ORU Q4).
- **Beats Jev on:** no explanations, compliance, non-English, and automation bias (the receipt records whether the human saw the model's output first, CF §1).
- **Why Jev can't easily copy it:** Partly. They could add rationales. But a person-facing contest flow is a product for the deployer's customers, far from a developer API. SCHUFA also makes a hosted score provider more exposed if it runs this directly.
- **Feasibility on M4 Pro 24 GB:** High for a prototype: evidence spans from leave-one-section-out scoring, a static receipt page and a QR code. Legal review of the wording is the slow part.
- **Evidence strength:** Partial. The legal duties are sourced. Whether evidence spans count as "specific reasons" is open ("no guidance", UNG §3 Gaps).
- **First experiment (≤1 day):** On 50 synthetic loan pre-screen cases, generate receipts in English and French with the top 3 evidence spans. Ask 5 non-experts which reason drove each decision, and measure agreement with a leave-one-out ground truth.
- **Risks / how it could fail:** Deployers may not want people to contest more easily. Weak explanations create legal liability. Explanations do not automatically give contestability (arXiv 2605.16041, CF §5).
- **Type:** Bold

### 10. Cost router for USD-sensitive markets (India first)
- **One line:** A local Choice model decides, for each prompt, whether a cheap local or Indic model is enough, or whether it must go to an expensive frontier API. It is sold as "cut your LLM bill", with a calibrated risk of a wrong route.
- **Who pays and why:** Indian and other emerging-market startups that pay for LLM tokens in USD out of rupee revenue. They pay a share of verified savings. The market already tests Jev as a router (a2a-samples, TokenTrim, pi-pignon, MM §2), and cascades cut 50–98% of cost (FrugalGPT, cited in the solution report §2).
- **Mix:** The **FrugalGPT-style confidence-gated cascade** (solution report §2). Plus **drift-diffusion speed-accuracy**: only "think slow" (send to the big model) when the evidence is still near the boundary (BM §3; CS §6). Plus **decision-theory expected-utility thresholds**: the routing threshold comes from the price of a wrong answer against the price of tokens (adjacent_field_ideas.md §7).
- **Beats Jev on:** open weights (the router runs next to the app with no extra network hop), cost, and the price of Indic support.
- **Why Jev can't easily copy it:** It can. Jev is already used as a router. The advantage is local, open and priced by savings, and it can include regional models Jev does not know about. That is a weak moat.
- **Feasibility on M4 Pro 24 GB:** High. A Qwen3.5-2B/4B router plus a small labeled set of "was the cheap answer good enough" cases. Buildable in under 2 weeks.
- **Evidence strength:** Partial. The router use case and cascade savings are sourced. The India pricing pain is my inference.
- **First experiment (≤1 day):** Take 500 prompts. Label each by whether a local 4B answer is acceptable, judged against a strong model plus a human spot-check. Train or calibrate a router and plot cost saved against quality lost at 3 thresholds.
- **Risks / how it could fail:** Frontier prices keep falling, so the savings shrink. Not Diamond and others compete. "Acceptable" labels are noisy.
- **Type:** Safe

### 11. Chart-of-accounts auto-coder with per-client credibility (French plan comptable, SYSCOHADA, MENA)
- **One line:** A tool for accounting firms that assigns ledger codes to bank lines and invoices. For each client, it blends the firm-wide model with that client's few past corrections using an actuarial credibility weight, and it sends a statistically sized sample to review.
- **Who pays and why:** Small and mid-size accounting firms in France, the Maghreb and francophone Africa. SYSCOHADA is the common accounting standard in many West and Central African countries. That is general knowledge and was not checked in our notes. They pay per client file per year. Transaction and GL-code classification is a named repeated task (ORU Q1), and firms need to know how many lines to re-check, which a free-text LLM cannot tell them.
- **Mix:** **Bühlmann credibility**, Z = n/(n+k): how much to trust a new client's small history against the firm prior (LCI Q5). Plus **audit sampling and performance materiality**: the review sample size comes from the tolerable error (LCI Q6). Plus a **case base of past decisions** for precedent consistency ("last time this vendor was coded 6251") (SPT, Knowledge graphs and case bases).
- **Beats Jev on:** inconsistency (precedent), overconfidence on new tasks (credibility shrinks toward the prior), compliance (the audit trail), and non-English (French accounting labels).
- **Why Jev can't easily copy it:** Jev has no fine-tuning or per-customer memory (UNG §5). A vertical tool with an audit workflow is not their business. Accounting software incumbents are the real competitors.
- **Feasibility on M4 Pro 24 GB:** High. Embeddings plus a logistic head per firm, or Path A with credibility-weighted recalibration. Buildable in under 2 weeks for a demo.
- **Evidence strength:** Partial. The credibility and audit mechanisms are mature and sourced. The product-market fit is inferred ("no usable survey numbers... accountants", ORU Q1 Gaps).
- **First experiment (≤1 day):** On a public or synthetic set of transactions for 10 fake "clients", with 5–50 labeled lines each, compare (a) a global model, (b) per-client only, and (c) credibility-blended, on accuracy for each client's next 50 lines. Check whether the blended model is best at small n.
- **Risks / how it could fail:** Pennylane-style incumbents already auto-code (inference, not researched). Getting real ledger data is hard. The value is too small per firm.
- **Type:** Safe

### 12. Warranted decisions: calibration insured like a product guarantee
- **One line:** Sell decisions with a written guarantee. If, on the customer's audited sample, the observed error rate at a stated confidence band is higher than promised (plus a margin), we pay credits back. We price the guarantee like an insurance premium and reinsure the tail.
- **Who pays and why:** Mid-market buyers of automated triage (insurance claims, KYC pre-screen, support QA) who today carry all the risk of a wrong model. They pay a premium above the base price for the warranty. Their risk and procurement teams can then treat the model like an insured supplier (inference). Neither Jev nor Luna-2 offers any output guarantee. Jev explicitly excludes output indemnity and caps data-protection liability at 12 months of fees or $50 (UNG §1).
- **Mix:** **Strictly proper scoring rules** make it expensive for us to overstate confidence, since the warranty is paid on Brier-scored bands (BM §5). Plus **actuarial experience rating**: premiums fall as a customer's audited history grows, using credibility (LCI Q5). Plus **audit sampling** for claims: a statistically sized, customer-labeled sample is the proof of loss (LCI Q6). Plus the **differential-cost signalling** idea: a guarantee is a believable signal because a badly calibrated vendor would lose money giving it (BM §4).
- **Beats Jev on:** calibration you can trust, compliance (it turns model risk into a line item risk teams understand), and the "can't hallucinate" overclaim, replaced by "can be wrong, and we pay when it is wrong more often than we said" (CF §3).
- **Why Jev can't easily copy it:** Legal and business-model. Its terms exclude output indemnity. Offering a guarantee would mean publishing per-task calibration, which goes against its anti-benchmark stance. Recalibration shift makes this risky for any hosted generalist (Ovadia, CF §4).
- **Feasibility on M4 Pro 24 GB:** Medium. The technical part (per-band calibration monitoring) is easy. Pricing, legal contracts and reinsurance are not buildable on a laptop.
- **Evidence strength:** Speculative. The mechanisms are sourced. No precedent for insured ML classification outputs was found in our notes.
- **First experiment (≤1 day):** Backtest a warranty on Path A. Calibrate on one split, then simulate 20 customer "months" on shifted splits (another domain, paraphrased inputs), and compute how often a payout would trigger and what premium covers it at a 95% level.
- **Risks / how it could fail:** Dataset shift makes payouts unpredictable. Customers game the audited sample. Regulators may treat it as an insurance product that needs a license.
- **Type:** Wild

---

## Persona's top 3
1. **Controller-Shift Kit (1).** This is the only opening where law works for us and against Jev's structure. SCHUFA plus a hard December 2027 deadline plus Jev's us-west-only, delete-at-will terms create a buyer with a budget and a date. Open core puts the revenue in the paid compliance kit, not in the free weights.
2. **n8n "Decide" node (2).** It is the fastest route to real users: 1.7M self-hosted builders, a two-week build, and it shows abstain and local use in one screenshot. It feeds users into ideas 1 and 5.
3. **Darija-first decision pack (3).** This is my regional bet. The gap is measured (Moroccan Darija scores lowest among Arabic dialects), no clone serves it, and building the data with the community is a moat that neither synthetic-data Jev nor enterprise-only Luna-2 will copy soon.

## Cross-persona hooks
- **Controller-Shift Kit (1) and Decision Receipt QR (9):** a legal/compliance persona should check whether SCHUFA really moves the Art. 22 role to a self-hosting deployer for a pure model supplier, and whether evidence spans count as "specific reasons" under Reg B and Art. 86.
- **Moderation Co-op (7):** a mechanism-design or economics persona could make the peer-prediction payment resistant to collusion. An ethics persona should design labeler welfare.
- **Warranted decisions (12):** an actuarial or risk persona could turn the backtest into a real premium formula, and an ML persona could supply shift detection so we abstain before we would owe a payout.
