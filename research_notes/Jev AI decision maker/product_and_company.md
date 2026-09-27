# Jev ("the AI decision maker"): Product, Company and Technology

Research date: 2026-09-26. Jev launched 11 days before this date, so almost everything below is launch-week coverage. Few sources are independent of TypeSafe's own claims.

**Identification confidence: high (~95%).** "Jev" = the model from **TypeSafe AI, Inc.** (San Francisco), released 15 Sep 2026 and marketed as an AI that returns decisions instead of text. Every query variant I tried (Jev AI decision maker, "Jev" app AI decisions, jev.ai, Jev iOS/Android) led to this product. No competing product called "Jev" that is an AI decision maker turned up.

**Disambiguation notes:**
- Official domains: typesafe.ai, console.typesafe.ai, docs.typesafe.ai — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model)); [TypeSafe](https://typesafe.ai).
- jevai.net says it is Jev's site ("© 2026 Jev AI", "the System One Model from TypeSafe AI") — [jevai.net](https://jevai.net/). **Unverified as official.** It is not the domain named by Wikipedia or TypeSafe, and it may be a fan or SEO site. jevai.org calls itself a "Jev AI Community" site — [jevai.org](https://www.jevai.org/). jevlist.ai collects community projects — [JevList](https://jevlist.ai/projects/mobile-jev). Treat all three as third-party unless confirmed.
- "Jevable" is an aggregation site for Jev prototype apps, launched by Nikunj Kothari of FPV Ventures. It is not TypeSafe — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431).
- Some third-party products build on the model and use the name, e.g. a "Jev for Website to App" tool from Daniel Ch that uses "jev-1.13.0" — [X post](https://x.com/chddaniel/status/2100919415554617537). These are not TypeSafe products.
- "Jeff" and "Nimble" are separate open-source classifiers that followed Jev — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431).
- Things I did not check in detail, but which are clearly unrelated by name only: JEV as an acronym (e.g., Japanese encephalitis virus) and personal names.

## What is Jev, who makes it, and when did it launch?

### Takeaway
Jev is a proprietary "System One" AI model from TypeSafe AI, a San Francisco company founded in 2024 by ex-OpenAI researcher Diogo Almeida (CEO), Erik Gafni and Sasha Sheng. TypeSafe came out of stealth and released Jev in limited early access on 15 September 2026, together with a $40M seed round led by DCVC.

### Cited Findings
- Jev is a proprietary AI model from TypeSafe AI, a San Francisco company founded in 2024. It was released in limited early access on 15 Sep 2026, with a US$40M seed round led by DCVC — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model))
- Founders: Diogo Almeida (CEO), Erik Gafni, Sasha Sheng — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model)); [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/)
- Almeida spent about four years at OpenAI on RLHF, InstructGPT, ChatGPT and GPT-4, and left in 2024 — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model)). jevai.net markets him as a "ChatGPT co-inventor" — [jevai.net](https://jevai.net/). SiliconANGLE's bios of Gafni and Sheng say only "extensive AI experience" — [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/)
- The legal entity is "TypeSafe AI, Inc.". The privacy policy gives no street address — [Privacy Policy](https://typesafe.ai/legal/privacy-policy)
- The name comes from economist William Stanley Jevons and the Jevons paradox: cheaper AI should lead to much wider use — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model)); [Business Standard](https://www.business-standard.com/technology/artificial-intelligence/what-is-jev-inside-the-new-ai-model-built-to-make-software-decisions-126092200452_1.html)
- The website footer says "Made in SF", "Version: 0.01" and gives the contact hello@typesafe.ai — [TypeSafe](https://typesafe.ai)
- Product Hunt makers are listed as "KP", Diogo Almeida and Sasha Sheng. On launch day Jev ranked #2 with 538 upvotes — [Product Hunt](https://www.producthunt.com/products/jev)
- The launch video reportedly drew about 40M views on X — [Bloomberg via Yahoo](https://finance.yahoo.com/technology/ai/articles/jev-ai-model-t-chat-100610738.html)

### Inferences
- Jev is an **infrastructure or developer model**, not a consumer "help me decide" app. If the user means a consumer decision-helper app, that is a different product, and I found none called Jev.

### Gaps
- Who "KP" on Product Hunt is, and full LinkedIn backgrounds for Gafni and Sheng (not fetched).
- The date TypeSafe was incorporated and its office address.

## What does it do: decision types, features, workflow, platforms?

### Takeaway
Jev makes machine-facing decisions inside software. You send it unstructured "state" plus typed questions. It answers each question in parallel with one of three typed primitives (Choice, Score, Noul), each with probabilities and a confidence value, in about 70–500 ms. Access is through a web console, an HTTP API, and Python and JavaScript SDKs. There is no consumer app and no chat.

### Cited Findings
- Tagline: "unstructured state in, typed probabilistic decisions out" — [Product Hunt](https://www.producthunt.com/products/jev). Other taglines: "Decisions, not strings", "not chat", "Zero Hallucinations" — [TypeSafe](https://typesafe.ai)
- The three primitives:
  - **Choice** picks an option from a list and returns `choice`, `probabilities` and `confidence`.
  - **Score** rates the state on a rubric and returns `score`, `probabilities` and `confidence`.
  - **Noul** answers "is this statement true?" with a 0–1 value.
  - Source: [TypeSafe Docs](https://docs.typesafe.ai/)
- One call can mix all three question types. The questions are evaluated independently and in parallel, so "adding questions barely changes the response time" — [TypeSafe Docs](https://docs.typesafe.ai/)
- Developers must define schemas and candidate options up front, which means more setup than open-ended LLM prompting — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
- Jev cannot write, summarize, brainstorm or explain its reasoning, and it has no conversational ability — [The Rundown AI / search summary](https://www.therundown.ai/news/typesafe-jev-ai-decisions-software); [Bloomberg via Yahoo](https://finance.yahoo.com/technology/ai/articles/jev-ai-model-t-chat-100610738.html)
- Target uses named at launch: insurance underwriting, classifying service requests, evaluating invoices, triaging security alerts, reviewing AI agent results — [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/). Demos covered email classification, spreadsheet analysis, game optimization and virtual clothing fitting — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
- Documented patterns: fan-out, confidence-gated routing (act on your own or escalate), composite scoring, intent routing — [docs llms.txt](https://docs.typesafe.ai/llms.txt)
- Platforms:
  - Web console at console.typesafe.ai — [TypeSafe](https://typesafe.ai)
  - HTTP API, a Python SDK (sync and async clients), a JavaScript SDK (`TypeSafeClient`), and an "Agent skill" for Claude Code, Codex and other agent environments — [docs llms.txt](https://docs.typesafe.ai/llms.txt)
- Third-party mobile use: callstack tested Jev for AI-driven mobile QA — [Callstack](https://www.callstack.com/blog/exploring-jev-for-mobile-qa-with-agent-device). A community Kotlin Android UI-agent SDK uses Jev to choose the next UI action — [JevList](https://jevlist.ai/projects/jev-android)
- Headline (unverified): Vercel and Cloudflare "rushed to add" Jev — [Forbes, 19 Sep 2026](https://www.forbes.com/sites/josipamajic/2026/09/19/jev-cuts-ai-decision-costs-100x-and-vercel-cloudflare-rushed-to-add-it/) (paywalled/403; body not read)
- Access status conflicts:
  - "Early-access waitlist only" — [SiliconANGLE, 16 Sep](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/)
  - "Free options available; no waitlist required" — [Product Hunt](https://www.producthunt.com/products/jev)
  - "Early access available" — [TypeSafe](https://typesafe.ai)
- Pricing:
  - $0.042 per million input tokens ("$42 per billion"), with output tokens free — [TypeSafe](https://typesafe.ai); [jevai.net](https://jevai.net/)
  - Example: $0.0011 per decision in a clothing-app demo — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
  - $0.39 per 1,000 workflows, versus $3.31 for "GPT-5.6 Luna" and $19.49 for Claude Haiku 4.5 (TypeSafe's own comparison) — [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/)

### Inferences
- The access conflict probably means access widened during launch week, from waitlist to open sign-up. This is not confirmed.
- On the user's categories: Jev makes **autonomous in-software decisions** (classification, routing, scoring, safety checks). It is not built for personal or business decision-coaching.

### Gaps
- API base URL, rate-limit numbers, context-window size and SDK package names (the index mentions them but does not give values).
- Details of the free tier.
- Confirmed Vercel and Cloudflare integration details.
- No native iOS or Android app from TypeSafe was found.

## How does it work technically: models, methods, data, privacy?

### Takeaway
According to TypeSafe and Wikipedia, Jev is a proprietary transformer-based model. It is post-trained with a method TypeSafe calls "Reinforcement Learning for Calibrated Decisions" (RLCD), trained only on synthetic data, and decodes typed answers through parallel (non-autoregressive) sampling. The internals are not public. Privacy policy: customer inputs are not used for training.

### Cited Findings
- Transformer-based and proprietary, trained only on synthetic data with RLCD — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model)); RLCD is also named on [TypeSafe](https://typesafe.ai)
- The name "System One" comes from Kahneman's fast, intuitive System 1 thinking — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model))
- The architecture is described as "parallel sampling", and one article calls it "non-autoregressive" — [Forbes/search summary](https://www.forbes.com/sites/the-prompt/2026/09/15/this-200-million-startup-wants-to-fix-ais-overconfidence-problem/); [MindStudio](https://www.mindstudio.ai/blog/jev-system-one-model-launch). A community member describes it as LLMs "post trained … to work like machines instead of please humans" — [Product Hunt](https://www.producthunt.com/products/jev). Check Point says "nobody knows exactly what happens inside it" — [Check Point](https://blog.checkpoint.com/ai-security/jev-is-not-a-language-model-but-it-breaks-like-one-prompt-injection-against-a-typed-decision-model/)
- Confidence is reported on a separate axis from probability — [docs llms.txt](https://docs.typesafe.ai/llms.txt)
- The docs have a known-issues page, "Jev 1.13 jaggedness", which suggests the current model version is 1.13 — [docs llms.txt](https://docs.typesafe.ai/llms.txt). A third party refers to "jev-1.13.0" — [X](https://x.com/chddaniel/status/2100919415554617537)
- Performance claims (all from TypeSafe):
  - 193.6x faster (0.114 s vs 8.566 s) and 444.6x cheaper on a sample workflow — [TypeSafe](https://typesafe.ai)
  - 40–200x faster and 40–400x cheaper overall — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model))
  - Under 100 ms in one article — [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/)
  - TypeSafe admits "possible bias" in its self-tested workflows — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model))
- "Zero hallucinations" and "type errors are mathematically impossible" refer to the output format being constrained. They are not claims about correctness — [TypeSafe](https://typesafe.ai); [search summary](https://www.therundown.ai/news/typesafe-jev-ai-decisions-software)
- Skepticism:
  - Analyst Mo Bitar: "How intelligent is this model? That's what I'm not able to figure out" — [The Register](https://www.theregister.com/devops/2026/09/23/shut-up-and-calculate-jevs-new-ai-primitives-for-coders/5298431)
  - Check Point (24 Sep 2026) found every configuration vulnerable to prompt injection. 59% of attacks flipped a due-diligence verdict, at about $0.50 per success. Marking documents as "untrusted" or adding anti-injection instructions made almost no difference (18/27 vs 17/27 breaks) — [Check Point](https://blog.checkpoint.com/ai-security/jev-is-not-a-language-model-but-it-breaks-like-one-prompt-injection-against-a-typed-decision-model/)
- Privacy policy:
  - It states: "We will not train or fine tune any artificial intelligence or machine learning models on your prompts or other Input". Inputs are shared only with service providers.
  - Data collected: account details, inputs, device/IP data, usage analytics (Google Analytics), and payment data (through processors).
  - Retention: "as long as reasonably necessary", with no fixed periods. No list of subprocessors is published.
  - Last updated 19 Nov 2025, before launch.
  - Source: [Privacy Policy](https://typesafe.ai/legal/privacy-policy)
- Terms of Use and an Acceptable Use Policy also exist — [TypeSafe](https://typesafe.ai) (not read)

### Inferences
- "Synthetic data only" plus RLCD suggests an LLM-style base model post-trained for calibrated classification. This is unconfirmed: TypeSafe has not said whether it trained its own base model or which one it used.

### Gaps
- Base model and parameter count, context length, hosting and cloud provider, SOC2 or other compliance, data residency, and whether zero-retention options exist.
- No independent benchmarks of accuracy or calibration were found.

## Funding, stage, team, announcements, roadmap (as of Sep 2026)

### Takeaway
The only confirmed round is a $40M seed led by DCVC at a reported $200M valuation (Sep 2026). Within about nine days there were reports of talks to raise at least $1B at a valuation above $10B. These are unconfirmed and rest on reporting from Forbes, the FT and others. The company is early-stage, with the product at v0.01 on the site and model v1.13. Team size is undisclosed.

### Cited Findings
- $40M seed led by DCVC, valuing TypeSafe at $200M (Forbes, citing a person familiar with the deal) — [Forbes](https://www.forbes.com/sites/the-prompt/2026/09/15/this-200-million-startup-wants-to-fix-ais-overconfidence-problem/); [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/). No other seed investors are named.
- DCVC's James Hardiman said TypeSafe tackles "one of the biggest remaining challenges in AI" — [SiliconANGLE](https://siliconangle.com/2026/09/16/typesafe-ai-exits-stealth-with-40m-to-build-ai-for-use-by-software/)
- Reported early talks to raise at least $1B at a valuation above $10B — [search summary / VARINDIA](https://www.varindia.com/news/typesafe-10b-jev-bet); investor offers above $10B per the FT, via [Bloomberg/Yahoo](https://finance.yahoo.com/technology/ai/articles/jev-ai-model-t-chat-100610738.html). **This is unconfirmed and conflicts with the $200M seed valuation from a week earlier.**
- Claim: Jev reached "nearly 13% of one gateway's paid teams" — [RuntimeWire](https://runtimewire.com/article/typesafe-investors-discuss-a-higher-valuation-after-jev-reaches-nearly-13-of-one) (source reliability unknown; not read)
- Hiring on Ashby — [TypeSafe](https://typesafe.ai) → jobs.ashbyhq.com/typesafe-ai
- Timeline:
  - 15 Sep 2026: launch and funding — [Wikipedia](https://en.wikipedia.org/wiki/Jev_(AI_model))
  - 16 Sep: SiliconANGLE coverage
  - 19 Sep: Forbes piece on Vercel and Cloudflare
  - 23 Sep: The Register
  - 24 Sep: Check Point security research
  - 25 Sep: Bloomberg feature — [Bloomberg](https://www.bloomberg.com/news/articles/2026-09-25/jev-an-ai-model-that-can-t-chat-takes-on-bigger-rivals)
- Changelogs exist for the Python and JS SDKs — [docs llms.txt](https://docs.typesafe.ai/llms.txt) (entries not read)

### Inferences
- The size and speed of the reported valuation jump suggest heavy launch hype. Treat the $10B+ figures as rumor until a round closes.

### Gaps
- Team size and headcount (not in any fetched source; LinkedIn not checked).
- Named customers (SiliconANGLE listed none).
- A public roadmap. No roadmap was found beyond the "first of a class" framing.
- Crunchbase and LinkedIn were not checked.
