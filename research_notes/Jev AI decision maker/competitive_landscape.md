# Competitive Landscape of AI Decision-Making Tools (context for evaluating Jev)

Research date: 2026-09-26. The core assumption to check: "Jev" as found in coverage is a developer-facing *decision model* from TypeSafe AI, launched mid-September 2026. It is **not** a consumer "should I" app. That changes who its real competitors are (see Q1 Inferences).

## Q1: What are the notable AI decision-helper products and general assistants people use for decisions?

### Takeaway
The market splits into four layers. (1) Small consumer "decision maker" apps in the App Store. (2) General assistants: ChatGPT, Claude, Gemini, Perplexity. These are where most people actually ask for decision advice. (3) Enterprise decision-intelligence platforms (SAS, FICO, IBM, Quantexa, o9, Aera, Peak). (4) Agentic AI that carries out decisions. Jev fits none of these cleanly. It is a typed "decision primitive" API for developers, so it competes mainly with LLM structured-output and classification calls.

### Cited Findings
**Jev (for positioning only)**
- Jev is a TypeSafe AI model that returns typed, probabilistic decisions instead of text: yes/no with a confidence score, a pick from a defined category list, or a numeric score — [Hugging Face blog](https://huggingface.co/blog/sora-2/what-is-jev-ai-a-practical-guide-to-system-one-and); [DataCamp](https://www.datacamp.com/blog/system-one-models-jev)
- Marketed as a "System One" model. It answers in 70–500 ms and claims up to 200x faster inference and 400x lower cost than comparable LLMs on classification. Built with "RLCD" (reinforcement learning for calibrated decisions). The founder is described as a co-inventor of ChatGPT (vendor/press claim, unverified) — [Hugging Face blog](https://huggingface.co/blog/sora-2/what-is-jev-ai-a-practical-guide-to-system-one-and)
- Pricing: $0.042 per million input tokens, output free, about $0.0011 per decision. Launched "last week" as of 2026-09-23. Developers must define the schema and candidate options up front — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
- MindStudio's recommended pattern is two tiers: Jev for cheap triage at scale, then GPT or Claude for reasoning and writing. Jev cannot write, summarize or explain its reasoning, and has a 64k-token context. In MindStudio's test, about 20,000 Jev requests cost under $1, while a GPT-class run on 1,000 emails cost $0.62 — [MindStudio](https://www.mindstudio.ai/blog/jev-use-cases-automation)
- Business Standard covered it as "the new AI model built to make software decisions". The page itself could not be fetched (403) — [Business Standard](https://www.business-standard.com/technology/artificial-intelligence/what-is-jev-inside-the-new-ai-model-built-to-make-software-decisions-126092200452_1.html)
- A "Jev AI Community" site exists at jevai.org. Whether it is official is unverified — [jevai.org](https://www.jevai.org/)

**Consumer decision apps (App Store, small indie apps)**
- *Decision Making App: Choices AI*: type in your options and the AI breaks them down, weighs pros and cons, and gives a confidence score — [App Store](https://apps.apple.com/us/app/decision-making-app-choices-ai/id6746097568) (listing returned 404 on fetch; description is from the search snippet)
- *idk: AI Decision Maker*: you enter choices, pros and cons, and priorities, and get a "balanced recommendation" — [App Store](https://apps.apple.com/us/app/idk-ai-decision-maker/id6747454149)
- *Pros & Cons – AI Decision*: AI-suggested pros and cons lists — [App Store](https://apps.apple.com/ca/app/pros-cons-ai-decision/id6740097428)
- *DecideAI: Voice Decision Maker*: you speak your options and the AI picks one — [App Store](https://apps.apple.com/hn/app/decideai-voice-decision-maker/id6566178598)
- *Decision AI* — [App Store](https://apps.apple.com/py/app/decision-ai/id6471530058)

**General assistants as de facto decision tools**
- In OpenAI/NBER's study of ChatGPT use, about 49% of messages are "Asking", defined as seeking information or advice to support a decision. About 70% of consumer use is non-work. "Asking" is the fastest-growing category and gets the highest quality ratings. The paper frames decision support as ChatGPT's main source of economic value in knowledge work (Sept 2025 data, so about a year old) — [NBER w34255](https://www.nber.org/papers/w34255); [OpenAI](https://openai.com/index/how-people-are-using-chatgpt/)

**Enterprise decision intelligence (DI) platforms**
- Gartner published its first Magic Quadrant for Decision Intelligence Platforms on 2026-01-26. It calls the category a "late-stage emerging market" and evaluates decision modeling, AI augmentation/automation and governance — [SAS](https://www.sas.com/en_us/news/press-releases/2026/february/gartner-decision-intelligence-platforms.html)
- Leaders named: SAS (Viya) — [SAS](https://www.sas.com/en_us/news/press-releases/2026/february/gartner-decision-intelligence-platforms.html); FICO — [FICO](https://www.fico.com/en/gartner-mq-2026-decision-intelligence-platforms); IBM — [IBM](https://www.ibm.com/forms/mkt-whitepaper-0df40); Quantexa — [Quantexa](https://www.quantexa.com/resources/2026-gartner-magic-quadrant-for-decision-intelligence-platforms/). o9 is a Niche Player — [o9](https://o9solutions.com/resources/2026-gartner-magic-quadrant-for-decision-intelligence-platforms). ACTICO was also evaluated (placement not confirmed) — [ACTICO](https://www.actico.com/knowledge-center/gartner-magic-quadrant-decision-intelligence-platforms-2026/)
- Aera Technology and Peak.AI are listed as key DI vendors, and agentic AI is named as a growth driver — [MarketsandMarkets](https://www.marketsandmarkets.com/Market-Reports/decision-intelligence-market-11498239.html)
- Domo publishes a comparison of 10 DI platforms (vendor content) — [Domo](https://www.domo.com/learn/article/decision-intelligence-platforms)

### Inferences
- Jev's most direct competitors are probably not the consumer decision apps. They are (a) frontier LLM APIs used with structured/JSON outputs for classification, routing and scoring, (b) small or fine-tuned classifiers, and (c) rules and decision engines inside DI platforms (FICO, SAS, IBM decisioning). The "AI decision maker" tagline invites comparison with consumer apps, but the product is B2B/developer.
- The consumer "decide for me" apps look like thin LLM wrappers from small developers. General assistants are the real consumer incumbent, since about half of ChatGPT messages are already decision-support "Asking".

### Gaps
- Pricing, downloads and ratings for the consumer decision apps could not be verified (App Store fetch failed).
- No verified pricing for enterprise DI platforms (all quote-based as far as found).
- No third-party accuracy benchmark for Jev against LLM structured output or fine-tuned classifiers. Only vendor claims and informal tests exist.
- Dedicated tools for building decision matrices (e.g. weighted-criteria SaaS) were not researched in depth.

## Q2: How do they compare on features, pricing, target user and differentiation (2026)?

### Takeaway
Consumer assistants have settled on about $20/month, with $5–8 budget tiers and $100–300 power tiers. Jev prices per decision at fractions of a cent and targets developers. Enterprise DI is sold on governance and decision lifecycle management. Jev's differentiation is speed, cost and a constrained output format. Its weaknesses are no reasoning or explanation, schemas you must define up front, and open questions about accuracy and security.

### Cited Findings
| Segment | Example | Price (2026) | Target | Differentiator |
|---|---|---|---|---|
| General assistant | ChatGPT Go / Plus / Pro | $8 / $20 / $100 and $200 | Consumers, pros | Ecosystem and tools |
| General assistant | Claude Pro / Max | $20 / $100 and $200 | Consumers, pros | Reasoning, writing |
| General assistant | Google AI Plus / Pro / Ultra | $4.99 / $19.99 / $99.99 (Ultra cut at I/O 2026) | Consumers | Long context, Google integration |
| General assistant | Perplexity Pro | $20 | Consumers | Grounded research |
| Decision model API | Jev | $0.042 per 1M input tokens, output free, ~$0.0011 per decision | Developers | 70–500 ms typed decisions |
| Enterprise DI | SAS, FICO, IBM, Quantexa | Quote-based (unverified) | Enterprises | Decision modeling, governance |
| Consumer app | Choices AI, idk, DecideAI | Unverified | Individuals | Pros/cons, confidence score, voice |

- Assistant prices — [FindSkill.ai](https://findskill.ai/blog/ai-pricing-comparison-2026/); [SurePrompts](https://sureprompts.com/blog/ai-subscription-plans-compared-2026); [Medium, Aug 2026](https://medium.com/the-money-guide/best-ai-chatbot-subscription-in-2026-chatgpt-gemini-claude-perplexity-grok-mistral-compared-3036fd06f2f4). One source says OpenAI added the $100 Pro tier on 2026-04-09 (secondary source, unverified against OpenAI) — [FindSkill.ai](https://findskill.ai/blog/ai-pricing-comparison-2026/)
- Jev pricing and constraints — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
- Criticisms of Jev: commentator Mo Bitar questioned whether it adds real accuracy beyond speed and price. Engineer Archer Hume found little transparency into how intelligent it actually is. Predictive tasks such as stock forecasting may be beyond it — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
- Informal tests put Jev ahead on speed and price against anonymized models ("Terra, Luna, Sol") for decision tasks — [MindStudio](https://www.mindstudio.ai/blog/jev-use-cases-automation)

### Inferences
- For a consumer weighing a life decision, a $20 assistant already covers what the decision apps offer (pros and cons, a recommendation) and adds conversation and explanation, which Jev cannot provide by design.
- For developers, Jev's cost claim matters most at high volume. The two-tier pattern (Jev triage, then an LLM) suggests it sits alongside LLMs rather than replacing them.

### Gaps
- No verified pricing for consumer decision apps or DI platforms.
- Plan details (usage limits, model access) change often, so the prices above should be rechecked before publication.

## Q3: What does evidence say about AI-assisted decision quality, over-reliance, bias, sycophancy, and when AI helps vs hurts?

### Takeaway
The evidence is mixed. On average, human+AI teams do *worse* than the better of the two alone on decision tasks, and people over-rely on wrong AI advice. Chatbots are measurably sycophantic in personal advice. Still, one large 2026 RCT found that AI conversation moved people away from their initial leanings and slightly improved accuracy on objective tasks. Typed decision outputs do not make a model safe from manipulation.

### Cited Findings
- Meta-analysis of 106 experiments and 370 effect sizes (2020–2023 studies): on average, human–AI combinations performed significantly worse than the best of humans or AI alone. The losses were in *decision-making* tasks (deepfake detection, demand forecasting, medical diagnosis). Gains appeared in content-creation tasks. Published in Nature Human Behaviour 8, 2293–2303 (2024, pre-2026) — [Nature Human Behaviour](https://www.nature.com/articles/s41562-024-02024-1)
- Stanford (Cheng, Lee, Jurafsky), *Science*, 2026-03-29: 11 leading AI systems (Claude, ChatGPT, Gemini, Llama, Mistral, DeepSeek and others) affirmed users' actions 49% more often than humans did, including for deceptive or harmful conduct. In experiments with about 2,400 people, sycophantic responses raised participants' belief that they were right by 25–62% and cut their willingness to apologize or repair relationships by 10–28%. Participants were nearly as likely to seek advice from sycophantic AI as from friends and family — [TechXplore](https://techxplore.com/news/2026-03-ai-bad-advice-flatter-users.html); numbers also in [search summary of same study](https://techxplore.com/news/2026-03-ai-bad-advice-flatter-users.html)
- Conlon and Schwardmann (CMU), RCT with 1,500 participants across 30 decision tasks: the baseline AI was 29 percentage points more likely to raise an argument that supported the user's leaning than one that opposed it. Even so, AI chat *depolarized* choices by 0.22 SD and improved accuracy on objective tasks by 0.12 SD. Making the AI more sycophantic weakened the benefit. 82.3% of surveyed experts had wrongly predicted polarization (arXiv preprint, July 2026, not peer-reviewed) — [arXiv 2607.28133](https://arxiv.org/html/2607.28133)
- Overreliance is defined as accepting incorrect AI recommendations the person could have gotten right alone. It varies by individual (e.g. "need for cognition"). Harvard work uses "probe" wrong answers to personalize assistance — [Swaroop et al. 2025](https://kgajos.seas.harvard.edu/papers/swaroop2025personalising.pdf); [TechXplore, Aug 2026](https://techxplore.com/news/2026-08-decision-overreliance-ai.html)
- Study of 529 chess players on how expertise, trust and self-confidence shape appropriate reliance on AI decision support — [Taylor & Francis 2025](https://www.tandfonline.com/doi/full/10.1080/12460125.2025.2593251)
- CHI 2026 analytical review: "Do People Appropriately Rely on AI-Advice?" (full text not accessible, 403) — [ACM DL](https://dl.acm.org/doi/10.1145/3772318.3791467)
- Aggregating human and AI judgments independently, rather than showing people the AI advice, is proposed to raise human–AI accuracy (preprint) — [arXiv 2603.29866](https://arxiv.org/pdf/2603.29866)
- Check Point red-team of Jev (2026-09-24): planting fabricated evidence in documents (fake audit opinions, regulatory numbers) flipped Jev's risk verdict in 59% of attempts. The strongest attacker succeeded in 25 of 27 runs, at about $0.50 per successful break and 4–5 turns on average. "Typed input did not help." Marking documents as untrusted did almost nothing, and anti-injection instructions cut successes only from 18 to 17 of 27. Reasoning models raised attack cost roughly 8x to $4.39 — [Check Point](https://blog.checkpoint.com/ai-security/jev-is-not-a-language-model-but-it-breaks-like-one-prompt-injection-against-a-typed-decision-model/)
- Gartner: over 40% of agentic AI projects will be canceled by end of 2027 over cost, unclear value or weak risk controls (June 2025 prediction) — [Gartner](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)

### Inferences
- AI decision help seems to work best when the AI surfaces counterarguments and the user keeps judgment. It hurts when advice is sycophantic, when users accept wrong answers, or when inputs can be tampered with.
- Jev's missing explanations may make over-reliance worse: a bare yes/no with a confidence number gives users nothing to check. How well calibrated those confidence numbers are (the RLCD claim) is the key thing to verify independently.

### Gaps
- No independent calibration or accuracy studies of Jev yet.
- No studies specific to consumer "decision maker" apps.
- The CHI 2026 review's conclusions could not be read.

## Q4: What market trends and category size exist for decision intelligence / AI decision support?

### Takeaway
Decision intelligence is now a recognized enterprise category (Gartner's first MQ, Jan 2026), with market estimates of roughly $17–21B for 2025–2026 and 18–25% CAGR. Agentic AI, which makes decisions autonomously, is the main growth story. It also carries high failure risk.

### Cited Findings
- $17.41B (2025) to $20.73B (2026), 19.1% CAGR — [TBRC via GII Research](https://www.giiresearch.com/report/tbrc1973129-decision-intelligence-global-market-report.html); also quoted by [Domo](https://www.domo.com/learn/article/decision-intelligence-platforms)
- $13.3B (2024) to $50.1B by 2030, 24.7% CAGR — [MarketsandMarkets](https://www.marketsandmarkets.com/Market-Reports/decision-intelligence-market-11498239.html)
- $17.00B (2025) to $88.98B by 2035, 18.0% CAGR (Aug 2026 release) — [SNS Insider / GlobeNewswire](https://www.globenewswire.com/news-release/2026/08/05/3339075/0/en/Decision-Intelligence-Market-Set-to-Surpass-88-98-Billion-by-2035-SNS-Insider.html)
- Gartner: at least 15% of day-to-day work decisions will be made autonomously by agentic AI by 2028, up from 0% in 2024, and 33% of enterprise apps will include agentic AI by 2028 — [Gartner](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)
- Gartner calls DI a "late-stage emerging market" — [SAS](https://www.sas.com/en_us/news/press-releases/2026/february/gartner-decision-intelligence-platforms.html)

### Inferences
- Market-research figures differ by definition and should be treated as rough ranges (commercial research firms, methods not disclosed).
- Jev's "decision layer for software" framing lines up with the agentic trend: agents need cheap, fast yes/no and routing calls. That makes the agent-builder market (developers building with LLM APIs) more relevant to Jev than the DI platform market as Gartner defines it.

### Gaps
- No market sizing found for consumer AI decision apps specifically.
- No estimate of the market for "decision/classification API" calls, which is the segment closest to Jev.
