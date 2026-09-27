# Users beyond Silicon Valley developers: professionals, small businesses, other languages and regions

Context: Jev (TypeSafe AI) is English-first, US-hosted and developer-only, and returns Choice / Score / Noul probabilities. These notes cover who else needs fast, cheap, explainable typed decisions and how their needs differ. Research date: 26 Sep 2026. Budget: about 20 searches and fetches, so each area is covered broadly rather than exhaustively.

## Q1. Non-developer professionals: repeated decisions, current tools, needs

### Takeaway
Professional AI use is now common in medicine and teaching and is rising in law. The repeated tasks that fit a typed classifier include billing and chart coding, portal-message triage, clause and document tagging, rubric grading and moderation. The main barriers are trust and hallucination rather than price. That points to explanations, abstention and human-review interfaces, not a raw API.

### Cited Findings
- **Clinicians:** 81% of US physicians used AI tools professionally in 2026, up from 38% in 2023 (AMA survey of 1,692 physicians, Jan 15–Feb 2 2026) — [AMA](https://www.ama-assn.org/practice-management/digital-health/more-80-physicians-use-ai-professionally-ama-survey); [AMA report PDF](https://www.ama-assn.org/system/files/physician-ai-sentiment-report.pdf)
- AMA use cases: research and standard-of-care summaries 39%; discharge instructions, care plans and notes 30%; **billing codes, charts and visit notes 28%**; chart summaries 28%; **draft replies to patient portal messages 19%**; assistive diagnosis 17%. 7 in 10 see AI as a way to automate tasks that cause burnout — [Fierce Healthcare](https://www.fiercehealthcare.com/ai-and-machine-learning/ama-physicians-use-ai-doubled-2023-2026); [HIT Consultant](https://hitconsultant.net/2026/03/12/ama-2026-physician-ai-survey-adoption-liability/) (the second source frames liability as the open question)
- **Lawyers:** in the ABA 2024 Legal Technology Survey (published 2025), 31% personally used generative AI at work, up from 27%. Firm-level use was 39% at firms of 51 or more lawyers and about 20% at firms of 50 or fewer. By firm size it was 46% at 100+, 30% at 10–49 and 18% for solo practitioners — [LawSites](https://www.lawnext.com/2025/03/aba-tech-survey-finds-growing-adoption-of-ai-in-legal-practice-with-efficiency-gains-as-primary-driver.html); [ABA Journal](https://www.abajournal.com/web/article/aba-tech-report-finds-that-ai-adoption-is-growing-but-some-are-hesitant)
- About three quarters of hesitant lawyers named **hallucination** as the reason. ChatGPT was the most-used or most-considered tool (52%) — [LawSites](https://www.lawnext.com/2025/03/aba-tech-survey-finds-growing-adoption-of-ai-in-legal-practice-with-efficiency-gains-as-primary-driver.html)
- **Teachers:** 53% of US ELA, math and science teachers used AI for school in 2025, more than 15 points higher than one to two years earlier. By level: high school 69%, middle 64%, elementary 42% — [RAND RRA4180-1](https://www.rand.org/pubs/research_reports/RRA4180-1.html). Gallup found that 3 in 10 teachers use AI weekly and estimated the saving at about six weeks a year — [Gallup](https://news.gallup.com/poll/691967/three-teachers-weekly-saving-six-weeks-year.aspx)
- Research on Arabic essay grading exists, which shows interest in rubric grading outside English — [arXiv 2501.16516](https://arxiv.org/pdf/2501.16516)
- **Content moderators:** CDT ran an 18-month study of Maghrebi Arabic dialects, Kiswahili, Tamil and Quechua. It found that platform NLP and LLM systems "perform poorly wherever digitized training data is scarce", and that some training data is mistranslated or scraped from low-quality sources. About 75% of internet users live in non-English-speaking Global South countries, but most moderation resources go to English-speaking Western users — [CDT](https://cdt.org/insights/content-moderation-in-the-global-south-a-comparative-study-of-four-low-resource-languages/); [CDT PDF](https://cdt.org/wp-content/uploads/2025/06/2025-06-31-Comparative-V1-final.pdf); [ISOC Foundation, Maghreb](https://www.isocfoundation.org/2025/01/content-moderation-in-the-global-south-insights-from-the-maghreb-region/)
- **Spreadsheet-native classification already exists.** Google Sheets launched an `=AI` function in June 2025 that assigns categories to rows (for example positive/negative or high/medium/low). Excel's `=COPILOT()` function (beta, Aug 2025) categorizes feedback, tickets and survey responses in cells, but needs a Microsoft 365 Copilot licence — [Microsoft Tech Community](https://techcommunity.microsoft.com/blog/microsoft365insiderblog/bring-ai-to-your-formulas-with-the-copilot-function-in-excel/4443487); [datastudios](https://www.datastudios.org/post/the-new-ai-function-in-google-sheets-beyond-gemini-and-excel-copilot)
- **Regulation affecting HR and education:** the EU Digital Omnibus on AI (Regulation (EU) 2026/1744, published in the OJ on 24 Jul 2026) moved Annex III high-risk obligations to **2 Dec 2027**. These cover employment, credit, education (admissions, automated grading, proctoring) and essential services. AI embedded in Annex I products moves to 2 Aug 2028 — [Gibson Dunn](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/); [Travers Smith](https://www.traverssmith.com/knowledge/knowledge-container/eu-agrees-to-delay-key-ai-act-compliance-deadlines/); [WINS, education](https://www.winssolutions.org/eu-ai-act-education-deadline-deferred/)

### Inferences
- Candidate typed tasks by profession:
  - Clinicians: ICD/CPT code suggestion, portal-message urgency triage.
  - Lawyers: clause type, privileged or not, responsive or not.
  - Teachers: rubric criterion met or not met, with a score.
  - HR: screening on stated criteria, which is high-risk under the EU AI Act.
  - Moderators: policy-violation category.
  - Accountants: transaction or GL-code classification.
  Each is a fixed label set that runs many times, which is exactly Jev's shape.
- The spreadsheet functions show that these users will accept a cell formula as the interface. A Choice/Score model with **calibrated probabilities plus an abstain option** would be different from the free-text `=AI` and `=COPILOT` outputs. This is an inference; we have no head-to-head data.
- Hallucination-driven hesitancy among lawyers and liability concerns among doctors both argue for a product that shows evidence spans, an explicit "not sure" route and an exportable audit log. The EU Annex III deadline (Dec 2027) creates a date-driven need for logging and human oversight in HR and education.

### Gaps
- No usable survey numbers were found for accountants/auditors, HR, customer-support agents or journalists/fact-checkers. Look at AICPA, SHRM and the Reuters Institute Digital News Report.
- No figure was found for the share of teachers who use AI specifically for grading. The RAND summary does not break it out.
- No data was found on whether professionals prefer probabilities or labels in their tools.

## Q2. Small businesses: tasks, budgets, tooling

### Takeaway
Measured AI adoption among very small US firms is still low: under 20% for firms with 0–4 employees, flat among firms under 20 employees (Census BTOS). Survey data from vendors reports much higher numbers. No-code automation platforms such as n8n and Zapier are growing fast and are where SMB AI workflows get built, so a node or connector there matters more than an SDK.

### Cited Findings
- US Census BTOS: overall firm AI use was 17–20% from Dec 2025 to May 2026. Use rose among firms with 20+ employees but **did not change significantly among firms with fewer than 20**, and was under 20% for firms with four or fewer employees. It was 37% for firms with 250+ and 32% for 100–249. Employment-weighted adoption was about 32% — [Census, May 2026](https://www.census.gov/library/stories/2026/05/ai-use-businesses.html); [Census CES-WP-26-25](https://www2.census.gov/library/working-papers/2026/adrm/ces/CES-WP-26-25.pdf); [Fed FEDS Note, Apr 2026](https://www.federalreserve.gov/econres/notes/feds-notes/monitoring-ai-adoption-in-the-u-s-economy-20260403.html)
- Vendor and newsletter surveys give much higher numbers, for example "89% use it, only 18% run it in production". Treat these as lower quality and not comparable with BTOS — [Propane Insider](https://propaneinsider.com/newsletter/3437)
- Aggregator sources say cost is the barrier for about 38–41% of non-adopters. An Italian national survey put it at 43%. One analysis argues the real cost is evaluation, setup and maintenance rather than the tool price. These are secondary aggregations and the primary surveys were not verified — [Capsule CRM](https://capsulecrm.com/blog/small-business-ai-adoption-statistics/); [Omago](https://www.omago.ai/blog/sme-ai-adoption-2026-data)
- JPMorgan Chase Institute has a primary study of AI use by small businesses (not fetched) — [JPMC Institute](https://www.jpmorganchase.com/institute/all-topics/business-growth-and-entrepreneurship/understanding-ai-use-by-small-businesses)
- **n8n:** about 230k active users, 3,000+ enterprise customers and 1.7M monthly active builders on the free self-hosted Community Edition. ARR was $100M in April 2026, up from $70M at the end of 2025. SAP invested at a $5.2B valuation in May 2026. More than 80% of workflows involved AI agents by late 2025. These figures come from Sacra and secondary sources — [Sacra](https://sacra.com/c/n8n/); [valueaddvc](https://valueaddvc.com/blog/n8n-valuation-2026-5-2b-40m-arr-and-how-it-compares-to-zapier-and-make). Sources disagree on ARR: Latka says $40M ([Latka](https://getlatka.com/companies/n8nio)).
- The SMB and mid-market no-code automation segment is estimated at $3–5B, and Zapier was valued at about $5B at its last round (secondary estimate) — [valueaddvc](https://valueaddvc.com/blog/n8n-valuation-2026-5-2b-40m-arr-and-how-it-compares-to-zapier-and-make)

### Inferences
- Typical SMB decisions are high-volume and low-stakes:
  - inbox or ticket routing (sales, support or spam)
  - receipt and invoice category (the chart-of-accounts code)
  - lead score (0–1)
  - review moderation (publish, hold or reply)
  A single call that returns a probability and a label maps directly onto an n8n or Zapier "IF" branch and a Sheets column.
- Self-hosted n8n (1.7M builders) suits a small open model that runs locally. It avoids per-call cost and data leaving the premises, both of which matter to SMBs and to non-US users.
- The gap between BTOS and vendor surveys means "SMBs want AI" is well supported, while "SMBs have AI in production" is not. The product should be integration-first and zero-setup.

### Gaps
- No published unit-price tolerance (for example $ per 1,000 classifications) was found for SMBs.
- No Zapier or Make primary usage statistics on classification or AI steps were found.
- No SMB data outside the US and Italy was found, including MENA, India and Africa.

## Q3. Other languages and regions: model performance, sovereignty, connectivity, regulation

### Takeaway
Even simple classification drops sharply outside high-resource languages. On Sahara, frontier models average only about 47–48% on African-language classification, and small models do much worse. North African dialects, Moroccan Darija especially, and Arabizi are among the weakest cases. At the same time, Saudi Arabia, India (from May 2027), Brazil, Tunisia and the EU all impose localization, transfer or automated-decision rules. That creates demand for locally hostable, dialect-tuned small models, which a US-hosted English-first API cannot meet.

### Cited Findings: model performance
- **SIB-200** (topic classification in 205 languages) found "a large gap between the performance of high-resource and low-resource languages" under full supervision, cross-lingual transfer and LLM prompting. The lowest-scoring groups were unseen languages, Nilotic and Atlantic-Congo families, and languages of Africa, the Americas, Oceania and SE Asia — [arXiv 2309.07445](https://arxiv.org/abs/2309.07445); [ACL Anthology](https://aclanthology.org/2024.eacl-long.14/)
- **Sahara** (517 African languages): classification averages (XNLI, language ID, news, sentiment, topic) were GPT-4.1 48.07% and Claude-4-Sonnet 47.28%. Small models such as Phi-4 3.8B and Gemma-2 2B often averaged under 20%. Performance was best on Hausa, Swahili, Yoruba and Afrikaans. Only 45 of the 517 languages had datasets beyond language ID. African-to-African MT scored about 1 spBLEU. These numbers came through a summarizing fetch tool; check them against the paper tables before quoting — [arXiv 2502.19582](https://arxiv.org/html/2502.19582v2)
- **DialectalArabicMMLU** (19 open models, 1B–13B): average accuracy was English 62.8%, MSA 51.9% and dialects 47.7%. **Moroccan was lowest at 45.0%**, being lexically "the most distant dialect from MSA", followed by Syrian at 46.6%, with Egyptian at 48.9%. Larger models did not consistently beat smaller ones, so training method matters. The fetched summary also said Moroccan was "6.9 points below the dialectal average", which does not match 45.0 vs 47.7; the paper needs checking — [arXiv 2510.27543](https://arxiv.org/html/2510.27543v1)
- **ArabicMMLU:** Jais-chat 30B scored 62.3% (4.6 points above GPT-3.5). Secondary sources report Qwen2.5-7B-Instruct at about 65.45% and Qwen2.5-72B-Instruct at about 78.02% — [arXiv 2402.12840](https://arxiv.org/pdf/2402.12840); [Open Arabic LLM Leaderboard 2](https://huggingface.co/blog/leaderboard-arabic-v2). New Arabic open models include Jais 2 (Aug 2026) and a sub-1B edge-first Arabic model, RightNow-Arabic-0.5B — [Jais 2](https://arxiv.org/pdf/2608.13580); [RightNow-Arabic](https://arxiv.org/html/2605.28827)
- **Darija and Arabizi:** a practitioner report says most Arabic models fall back to Gulf Arabic or MSA when spoken to in Darija and "almost always break" on Arabizi written with numerals. This is a blog source, not a benchmark — [DEV, SILMA-Darija](https://dev.to/naouri/building-silma-darija-open-llms-for-moroccan-arabic-arabizi-31ml). Supporting academic work: a survey of code-switched Arabic NLP, including Maghrebi Arabic-French data; an Arabizi code-switching corpus; and TerjamaBench for English-Darija MT in both scripts — [COLING 2025 survey](https://aclanthology.org/2025.coling-main.307.pdf); [WANLP 2022](https://aclanthology.org/2022.wanlp-1.18.pdf); [TerjamaBench](https://huggingface.co/blog/imomayiz/terjama-bench)

### Cited Findings: regulation and sovereignty
- **Saudi PDPL:** personal data may leave the Kingdom only with safeguards, and SDAIA can halt transfers on national-security grounds. SDAIA issued a transfer risk-assessment guideline in Feb 2025. Fines go up to SAR 5M (about $1.3M) and can double for repeat offences. Compliance guides recommend Saudi-hosted SaaS or in-Kingdom processing — [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law); [ITIF](https://itif.org/publications/2025/06/09/saudi-arabia-cross-border-data-transfer-regulation/); [trade.gov](https://www.trade.gov/market-intelligence/saudi-arabia-ict-cross-border-data-transfer-rules-now-under-enforcement); [DLA Piper](https://www.dlapiperdataprotection.com/?c=SA)
- **India DPDP:** the Rules were notified on 13 Nov 2025 and phase in over 18 months, with full compliance due **13 May 2027**. Cross-border transfer uses a **negative list**: transfers are allowed unless the government blacklists a country. Sectoral regulators such as RBI can still require localization; that point is general knowledge and was not verified here — [Legal500](https://www.legal500.com/intelligence/india/privacy/cross-border-data-transfers-under-indias-dpdp-act-rules-restrictions-and-compliance-roadmap-for-2027); [Wikipedia](https://en.wikipedia.org/wiki/Digital_Personal_Data_Protection_Rules,_2025)
- **Brazil:** LGPD Art. 20 gives a right to request review of decisions based solely on automated processing and to get information on the criteria used. Unlike the GDPR, it does not require that review to be human. ANPD consulted on Art. 20 in early 2025. The AI bill PL 2338/2023 (risk tiers; high-risk covers health, credit, hiring and biometrics) passed the Senate on 10 Dec 2024 and was still pending in the Chamber as of May 2026 — [LGPD Art. 20](https://lgpd-brazil.info/chapter_03/article_20); [CIPL consultation response](https://www.informationpolicycentre.com/uploads/5/7/1/0/57104281/cipl_anpd_art_20_consultation_response.pdf); [White & Case](https://www.whitecase.com/insight-our-thinking/ai-watch-global-regulatory-tracker-brazil); [nathalycalixto](https://nathalycalixto.com/brazil-ai-regulation-complete-analysis-2026/)
- **Morocco:** Law 09-08 (2009), enforced by the CNDP — [DGSSI](https://www.dgssi.gov.ma/en/loi-09-08-relative-la-protection-des-personnes-physiques-legard-du-traitement-des); [DLA Piper](https://www.dlapiperdataprotection.com/index.html?t=law&c=MA). **Tunisia:** a 2025 organic bill would replace Law 2004-63, align with the GDPR and Convention 108+, and address profiling and AI. Whether it has been enacted is unconfirmed — [Regulations.ai](https://regulations.ai/regulations/RAI-TN-NA-PERSONA-2025); [DLA Piper](https://www.dlapiperdataprotection.com/?t=law&c=TN)

### Cited Findings: connectivity
- In Sub-Saharan Africa only **27%** of people use mobile internet. The **usage gap is 60%** (people covered by a network who do not use it) and the coverage gap is 13%. Barriers are device cost, digital skills and safety concerns — [GSMA](https://www.gsma.com/solutions-and-impact/connectivity-for-good/mobile-for-development/blog/the-state-of-mobile-internet-connectivity-in-sub-saharan-africa/); [GSMA Mobile Economy Africa 2025](https://www.gsma.com/mobileeconomy/africa-2025)

### Inferences
- An English-first model shows a double gap. The drop from English to MSA to Darija (62.8 → 51.9 → 45.0 on knowledge QA) will probably be as large or larger for label decisions on informal text such as WhatsApp messages and reviews. A small model fine-tuned per dialect is a credible niche, because DialectalArabicMMLU found that size did not predict dialect performance.
- Data rules split into two groups:
  - **Hard localization:** Saudi Arabia in practice, and sectoral rules in India. Here an open-weights or on-prem model is the only fit.
  - **Automated-decision rights:** LGPD Art. 20, the EU AI Act and the Tunisia bill. Here per-decision explanations and review logs are the product.
- Where connectivity is poor (27% usage in SSA), offline, on-device or local-server inference and small quantized models become requirements, not extras.

### Gaps
- AfriSenti per-language LLM results and MMTEB multilingual classification numbers were not retrieved.
- No benchmark was found for classification on French, Spanish, Hindi or Hindi-English (Hinglish) specifically with small models.
- No quantitative Arabizi classification benchmark for LLMs was found.
- The status of the UAE, Egypt and Nigeria data laws, and whether the Tunisia bill has been enacted, were not checked.
- No measured demand (surveys or sales) was found for local-language decision APIs in MENA or Africa.

## Q4. Accessibility and literacy: presenting probabilities to non-experts

### Takeaway
A bare "0.73" or "likely" is widely misread. Natural frequencies ("73 out of 100 similar cases") and icon arrays have the strongest evidence, and verbal terms vary widely between people and across languages. A decision product for non-experts should default to frequency framing with a fixed verbal-to-number mapping, localized per language.

### Cited Findings
- Gigerenzer gave 160 gynecologists the mammography problem as conditional probabilities and **21%** answered correctly. After training in natural-frequency translation, **87%** solved a similar problem — [APS Observer](https://www.psychologicalscience.org/observer/helping-physicians-understand-screening-tests-will-improve-health-care); [Gigerenzer et al. 2007, PSPI](https://journals.sagepub.com/doi/full/10.1111/j.1539-6053.2008.00033.x)
- Natural frequencies reduce Bayesian errors. Even so, only about 24% solve Bayesian problems when given natural frequencies, attributed to "frequency phobia", so the format helps but is not enough on its own — [PMC6194348](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6194348/); [Frontiers 2015](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2015.01473/full)
- Icon arrays with natural frequencies (for example 75 out of 100) are recommended to reduce misreading. A randomized online study compared them with bar graphs — [PLOS One](https://journals.plos.org/plosone/article?id=10.1371%2Fjournal.pone.0253644)
- Mauboussin (HBR, 2018, about 1,700 respondents): "likely" covered 55–90% (the range of 90% of answers) and "real possibility" covered 20–80% — [Jason Collins summary](https://www.jasoncollins.blog/posts/how-likely-is-likely); [data on GitHub](https://github.com/amauboussin/probability-survey)
- The meaning of verbal probability terms differs across languages (English, French, German, for example "probablement" and "wahrscheinlich"), including when shown with icon arrays. Variability is also documented in Dutch — [arXiv 2207.09608](https://arxiv.org/pdf/2207.09608); [arXiv 1901.09686](https://arxiv.org/pdf/1901.09686)

### Inferences
- Candidate UI for non-developers:
  - Primary display: "In 100 cases like this, about 73 would be X."
  - A 10×10 icon array.
  - A fixed, published verbal scale in the user's language. The IPCC-style mapping is the obvious template, but it was not researched here.
  - Show "Noul"/abstain as its own outcome ("the model can't tell"), not as a low probability.
- Verbal terms do not translate directly across languages, so each locale needs its own calibrated wording. Moving "probable" from English to French or Arabic is not neutral.

### Gaps
- No Spiegelhalter-specific source was retrieved; Winton Centre guidance would be the next place to look.
- No research was found on communicating probability to low-literacy or non-Latin-script audiences (Arabic, Hindi, Swahili).
- No evidence was found on how professionals such as doctors and lawyers want AI confidence shown in their tools.

## Q5. Evidence of demand and existing products

### Takeaway
Demand is clear where it has been measured: physician AI use doubled to 81%, US teacher use is 53%, spreadsheet AI functions come from both Google and Microsoft, and n8n reached $100M ARR with a mostly AI workload. Measured demand for non-English, locally hosted typed decisions is thin. The evidence there is indirect (CDT's moderation failures, the dialect benchmark gaps, data-localization law) plus new regional open models such as Jais 2, the SILMA-Darija fine-tunes and sub-1B Arabic edge models.

### Cited Findings
- AMA 81% physician use and 28% using AI for billing and coding — [AMA](https://www.ama-assn.org/practice-management/digital-health/more-80-physicians-use-ai-professionally-ama-survey)
- Google Sheets `=AI` (Jun 2025) and Excel `=COPILOT()` (Aug 2025, beta, Copilot licence) both classify rows in a spreadsheet — [Microsoft](https://techcommunity.microsoft.com/blog/microsoft365insiderblog/bring-ai-to-your-formulas-with-the-copilot-function-in-excel/4443487); [datastudios](https://www.datastudios.org/post/the-new-ai-function-in-google-sheets-beyond-gemini-and-excel-copilot). One Substack critique describes COPILOT reliability problems (opinion) — [humaninthelooop](https://humaninthelooop.substack.com/p/excels-magic-formula-copilotflops)
- n8n: $100M ARR, most workflows involve AI agents, and 1.7M self-hosted builders — [Sacra](https://sacra.com/c/n8n/)
- Regional open models are appearing: Jais 2 (Aug 2026), RightNow-Arabic-0.5B (edge-first), SILMA-Darija (Darija/Arabizi fine-tunes) and AfriqueLLM (African data-mix study) — [Jais 2](https://arxiv.org/pdf/2608.13580); [RightNow-Arabic](https://arxiv.org/html/2605.28827); [DEV SILMA-Darija](https://dev.to/naouri/building-silma-darija-open-llms-for-moroccan-arabic-arabizi-31ml); [AfriqueLLM](https://arxiv.org/pdf/2601.06395)
- CDT documents the unmet need for low-resource-language moderation — [CDT](https://cdt.org/content-moderation-in-the-global-south/)

### Inferences
- The largest unserved segments that are ready to buy appear to be:
  1. no-code and spreadsheet users who need calibrated labels rather than free text;
  2. regulated professionals (clinical coding, legal review, EU HR and education from Dec 2027) who need explanations, abstention and logs;
  3. MENA and African organisations that need dialect-capable, locally hosted models.
  Jev's current form (US-hosted, English-first, API-only) serves none of the three directly.

### Gaps
- No direct customer-demand data (waitlists, pricing surveys, revenue) was found for any product selling calibrated typed decisions to non-developers or non-English markets.
- No competitor scan of vertical tools (for example legal clause classifiers or medical coding AI) was done within this budget.
