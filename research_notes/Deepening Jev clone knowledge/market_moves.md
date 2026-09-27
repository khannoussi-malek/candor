# Market moves around Jev and typed decision models (as of 26 Sep 2026)

Scope note: this covers news after launch and the competitive landscape. It does not repeat launch facts already covered in `reports/Jev AI decision maker.md` or the clone and legal analysis in `reports/Jev clone gaps and new approaches.md`. Many sources are secondary blogs or aggregators, and each finding says which kind it comes from. GitHub and Hugging Face numbers were pulled live via API on 2026-09-26.

## 1. Responses from big labs and platforms

### Takeaway
No frontier lab (OpenAI, Anthropic, Google, Meta, Mistral, Cohere, AWS, Microsoft) has announced a decision or classification endpoint, or even made a statement, in response to Jev. So far the platform response comes from distribution layers. Vercel went furthest: AI SDK 7 turns "evaluation models" into a first-class, vendor-neutral modality, with adapters that let OpenAI, Anthropic and Google models imitate Jev's interface. OpenRouter created a new alpha "Decisions" protocol, and Netlify added Jev to its gateway.

### Cited Findings
- **Vercel AI SDK 7** has `experimental_evaluate`. Four providers implement it. TypeSafe runs "native independent-question execution semantics", while **OpenAI, Anthropic and Google go through "language-model adapters" that answer all questions in one structured-output prompt**. The docs say "This API and the evaluation model specification are experimental and may change in patch releases." — [AI SDK docs: Evaluation](https://ai-sdk.dev/docs/ai-sdk-core/evaluation)
- **Vercel AI Gateway `/v1/evaluate`** (docs last updated 2026-09-22) accepts `model`, `state` (string, object or array) and `questions`, with answer types boolean (`probability`), choice (`choice` + `probabilities`) and score (interpolated `score` + per-rung probabilities). It supports BYOK and `providerOptions.gateway.zeroDataRetention`. The docs say "some evaluation models price input tokens only." Evaluation is **not** available through the OpenAI-, Anthropic- or Cohere-compatible endpoints, and the docs have a models-page filter `capabilities=evaluation`. The only model in the examples is `typesafe-ai/jev`. — [Vercel Evaluation docs](https://vercel.com/docs/ai-gateway/modalities/evaluation)
- Vercel's related links include "eve" docs for "Automatic Model Selection" and a "Judge" that grades evals "with evaluation models using criteria, typed questions, or batches", so Vercel is building evaluation models into its own agent and eval tooling. — [Vercel Evaluation docs](https://vercel.com/docs/ai-gateway/modalities/evaluation)
- **OpenRouter** serves decision models at `POST https://openrouter.ai/api/alpha/decisions` ("alpha and may change shape"), plus a TypeSafe-compatible `/api/v1/systemone`. The model ids are `typesafe/jev-1.13` and alias `~typesafe/jev-latest`. OpenRouter's Go SDK has an `Alpha.Decisions` namespace. — [OpenRouter Go SDK Decisions](https://openrouter.ai/docs/client-sdks/go/sdks/decisions/README); [OpenRouter Jev 1.13 page](https://openrouter.ai/typesafe/jev-1.13)
- OpenRouter's own team opened PR #189 "add decision models skill and benchmark" in OpenRouterTeam/skills. — [GitHub PR](https://github.com/OpenRouterTeam/skills/pull/189)
- Framework maintainers are being asked to adopt the Decisions API: feature requests exist in pydantic-ai (#8552), NousResearch hermes-agent (#119678, "mcp_approval" aux tasks), maximhq/bifrost (#7415) and sapiom-js (#1068). Pydantic already has a "TypeSafe (Jev)" model docs page. — [pydantic-ai #8552](https://github.com/pydantic/pydantic-ai/issues/8552); [hermes-agent #119678](https://github.com/NousResearch/hermes-agent/issues/119678); [bifrost #7415](https://github.com/maximhq/bifrost/issues/7415); [Pydantic docs](https://pydantic.dev/docs/ai/models/typesafe/)
- **Netlify** published a changelog entry, "TypeSafe Jev now available in AI Gateway" (date not captured). — [Netlify changelog](https://www.netlify.com/changelog/typesafe-jev-ai-gateway/)
- An unofficial tracker says gateway providers **Vercel, Cloudflare, OpenRouter, Venice and LiteLLM** kept separate quotas, so they stayed usable while TypeSafe's own signups were paused. — [jevainews.com (unofficial)](https://jevainews.com/news/typesafe-signups-paused/)
- In the launch window, the big labs were in the news for other things. Anthropic published its internal AI R&D metrics (26% of research led by Claude, about 30k agents), and OpenAI pushed "GPT-6 Astra" into legal work. Neither announcement mentions Jev. — [Concitech AI Daily, 2026-09-17](https://ai.concitech.org/en/daily/2026-09-17/); [HatchWorks](https://hatchworks.com/blog/gen-ai/system-one-models-jev/)
- eesel's alternatives roundup (2026-09-21) lists OpenAI Structured Outputs and Gemini Structured Output as the big-lab "alternatives" at standard token rates. It notes no reactive launches by the labs. — [eesel alternatives](https://www.eesel.ai/blog/typesafe-jev-alternatives)
- Searching Cohere, Mistral and AWS Bedrock turned up only existing features, such as Cohere's `return_likelihoods` on Bedrock. Nothing new or Jev-related appeared. — [AWS Bedrock Cohere params](https://docs.aws.amazon.com/bedrock/latest/userguide/model-parameters-cohere-command.html)

### Inferences
- Vercel's adapter design turns Jev's API shape into a **commodity interface**. Any structured-output LLM can sit behind `evaluate()`. This lowers switching costs away from TypeSafe and makes it easy to plug in a clone, once a clone is listed as a gateway evaluation model.
- There are now three rival wire dialects: TypeSafe `/v1/systemone`, Vercel `/v1/evaluate` (boolean/probability) and OpenRouter `/api/alpha/decisions`. The spec is still unsettled. A clone should probably serve at least the first two.
- Big-lab silence after 11 days is weak evidence. A lab response would more likely come as a structured "classify" mode or a logprob-calibrated output option than as a separate model.

### Gaps
- No statements found from OpenAI, Anthropic, Google, Meta, Mistral, Cohere, AWS or Microsoft. I also found no news of Azure or Bedrock listing Jev.
- I could not get the full list of models under Vercel's `capabilities=evaluation` filter, so I could not check whether any non-TypeSafe native evaluation model is listed.
- The date of Netlify's changelog entry was not captured.

## 2. Other startups and products offering decision, classification or evaluator models

### Takeaway
The closest existing competitors are small evaluator and guard models sold inside eval platforms (Galileo Luna-2, Patronus Glider) and LLM routers (Not Diamond). None has publicly repositioned against Jev yet. On paper, Galileo's Luna-2 undercuts Jev's per-token price, but it is only available on the Enterprise tier. Most "alternatives" articles list structured-output libraries (BAML, Instructor, Outlines), not calibrated decision models.

### Cited Findings
- **Galileo Luna-2**: vendor-reported "$0.02 per 1M tokens, 152 ms average latency, 0.95 accuracy", "97% lower cost than LLM-based evaluation". It is **Enterprise tier only**, with contact-sales pricing. That $0.02/M is below Jev's $0.042/M input. — [Galileo Luna-2 docs](https://docs.galileo.ai/concepts/luna/luna); [Galileo blog](https://galileo.ai/blog/best-ai-agent-evaluation-platforms)
- **Patronus Glider** (Dec 2024) is a 3.8B open-source judge model that Patronus says beats GPT-4o on FLASK. It is open-weights and rubric-based, which puts it closest to Jev's Score. — [SiliconANGLE 2024-12-19](https://siliconangle.com/2024/12/19/patronus-ai-releases-glider-small-high-performance-ai-evaluator-model-models/); [Patronus docs](https://docs.patronus.ai/docs/evaluators/advanced_concepts/glider)
- **Martian**: the old model-router product page no longer resolves, and the site now emphasizes interpretability research. **Not Diamond** still sells an LLM router, and **Unify** is named as a competitor. — [qveris Martian alternatives](https://qveris.ai/guides/martian-llm-router-alternatives/); [VentureBeat on Not Diamond](https://venturebeat.com/ai/not-diamond-automatically-routes-your-query-to-the-best-llm)
- The community is testing **Jev itself as a router**: an a2a-samples proposal for `--router jev`, a TokenTrim benchmark of Jev as an LLM router, and a Pi-agent extension (pi-pignon) that switches LLMs per prompt. This overlaps the router market (Not Diamond, Martian). — [a2a-samples #708](https://github.com/a2aproject/a2a-samples/issues/708); [TokenTrim/jev-routing-experiment](https://github.com/TokenTrim/jev-routing-experiment); [siiick/pi-pignon](https://github.com/siiick/pi-pignon)
- The eesel 8-alternatives list (2026-09-21): eesel (about $0.40/ticket), OpenAI Structured Outputs, Gemini Structured Output, Cloudflare Workers AI, BAML, Instructor, Outlines and HF AutoTrain. The article's main point is that "a typed answer is not a correct answer" and that calibration is still the unmet need. — [eesel](https://www.eesel.ai/blog/typesafe-jev-alternatives)
- Skeptical adoption record: one project's ADR records why "Jev is not adopted as a production decision point (and what would change that)". — [project-forge #10140](https://github.com/Tristan578/project-forge/issues/10140)

### Inferences
- Luna-2 is the most direct commercial threat on price and latency. Its enterprise-only gating leaves the self-serve developer segment to Jev and the clones.
- Router vendors are exposed: a cheap Choice primitive with calibrated probabilities is a general-purpose router.

### Gaps
- I found no Jev-specific moves or statements from Lakera, Guardrails AI, Arize, Atla, Patronus or Galileo in September 2026. I also found no current Lakera Guard or Atla Selene pricing.
- I found no evidence of a Cohere Classify successor.

## 3. TypeSafe updates since launch

### Takeaway
The main events since launch are capacity problems and money. Signups opened to everyone on 20 Sep, an outage followed on 21 Sep, and signups paused on 22 Sep (still closed on 25 Sep). The reported $1B+ raise at a $10B+ valuation is still unconfirmed. Jev 1.13 remains the current model. Pricing is unchanged apart from the end of a free period on Vercel. The only roadmap hint is "ReasoningJev".

### Cited Findings
- **Signup timeline**: the launch on 2026-09-15 was waitlist-only. On 2026-09-20, TypeSafe said on X that Jev was open to everyone with no waitlist. On **2026-09-22 (06:19 UTC)** it paused new signups: "We have seen such an immense swell of demand that we have to temporarily pause signups for Jev… existing signups… will continue to function." — [TypeSafe on X](https://x.com/typesafeai/status/2102281508950307159); [aifront-page](https://aifront-page.com/typesafe-ai-pauses-jev-ai-model-signups-demand-surge/)
- On 2026-09-23, Almeida reportedly said "people had been abusing signups to get around rate limits". On 2026-09-24 TypeSafe posted "Signup banner removed! We'll be back real soon", and signups still stayed closed. On 2026-09-25, users reported new registration still blocked while existing consoles showed **$5 free monthly credits**. There was also a **separate API and console outage on 2026-09-21**, and no reopening date has been given. — [jevainews.com (unofficial, aggregates X posts)](https://jevainews.com/news/typesafe-signups-paused/)
- Some sites claim "general availability" and say the waitlist was dropped, but those posts predate the 22 Sep pause, so treat them as stale. — [explainx.ai](https://explainx.ai/blog/jev-general-availability-no-waitlist-2026); [jevmodel.org](https://jevmodel.org/jev-api-open/)
- **Funding**: on about 2026-09-24, The Information's Stephanie Palazzolo tweeted that TypeSafe "is raising $1B+ at a $10B+ valuation… just a week after it raised its last round at $200m". Every source describes this as talks. No lead investor is named, no close has been reported, and TypeSafe has not commented. — [HuggingNews](https://huggingnews.com/startups/typesafe-raises-1b-at-10b-valuation-a-week-after-200m-round-438abde2); [GuruFocus](https://www.gurufocus.com/news/9097041/typesafe-ai-seeks-1-billion-funding-for-jev-model-development); [RuntimeWire](https://runtimewire.com/article/typesafe-investors-discuss-a-higher-valuation-after-jev-reaches-nearly-13-of-one)
- RuntimeWire warns that the "nearly 13% of paid teams" figure is trial usage, "not proven recurring revenue". It also notes that Jev was **free on Vercel through 25 September**. — [RuntimeWire](https://runtimewire.com/article/typesafe-investors-discuss-a-higher-valuation-after-jev-reaches-nearly-13-of-one)
- **Model versions**: no jev-1.14 or newer was found. OpenRouter lists `typesafe/jev-1.13`. A search-engine summary said 1.13 was released on 2026-09-18, which I did not verify from a primary source. — [OpenRouter](https://openrouter.ai/typesafe/jev-1.13)
- **Roadmap hints** (Latent Space interview with Almeida): he hinted at **"ReasoningJev"** variants. He calls TypeSafe a "data lab" rather than a model lab, with all training data synthetic. He is skeptical of public benchmarks and prefers internal evals. He rejects refusal-style safety alignment at the API layer ("if that refuses… stochastically break because a user sent a weird message… that is insane"). The launch video reportedly reached about 40M views. — [Latent Space](https://www.latent.space/p/jev)
- I found no announcements of explanations or rationales, customer fine-tuning, on-prem or self-hosting, open weights, or price changes. — [searched: Requesty](https://www.requesty.ai/blog/typesafe-jev-explained), [MindStudio](https://www.mindstudio.ai/blog/jev-system-one-model-launch), [Latent Space](https://www.latent.space/p/jev)

### Inferences
- Paused signups plus abuse around rate limits leave a live gap: developers who cannot get a key now reach Jev only through gateways. Self-serve alternatives benefit while signups stay closed.
- "ReasoningJev" suggests TypeSafe will move up-market, toward slower and more accurate decisions, rather than toward explanations or on-prem. Almeida's position against public benchmarks means third-party indices such as the Decision Index will set the story.
- A $1B raise, if it closes, pays for serving capacity and probably enterprise and on-prem deals later. Nothing confirms that yet.

### Gaps
- No primary TypeSafe changelog or blog post after launch was found. The only official item seen is the launch blog post, [typesafe.ai blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev).
- No named partnerships beyond the gateways and frameworks. No enterprise customers have been disclosed.
- I did not fetch the date of the Latent Space episode, which is presumably launch week.

## 4. Open-source ecosystem momentum

### Takeaway
The open ecosystem is very large for an 11-day-old category. **Laya has about 24.7k GitHub stars**, making it the clear flagship, and it tops Hugging Face trending. Kev (jaredpalmer, 7.0k), SemIf-OpenJev (4.3k) and a long tail of "OpenJev" projects follow. A shared leaderboard, the **Jev Decision Index** on Hugging Face (22 Sep), now covers more than 30 open decision models. Some star counts are suspiciously high for projects this young and may be inflated.

### Cited Findings (GitHub API, pulled 2026-09-26)
- **NandhaKishorM/laya**: 24,669 stars, 2,127 forks, Apache-2.0, created 2026-09-18, last push 2026-09-25. — [GitHub](https://github.com/NandhaKishorM/laya)
- **jaredpalmer/kev** ("Jev-like family of decision models built on top of Qwen3.5/3.8 you can train"): 7,025 stars, 414 forks, Apache-2.0, created 2026-09-17. — [GitHub](https://github.com/jaredpalmer/kev). (Rohit Raj's 23 Sep note said 4.6k, which shows fast growth.) — [Rohit Raj](https://rohitraj.tech/notes/jev-alternatives-open-weights-decision-models-2026)
- **TheoLeeCJ/SemIf-OpenJev** ("Semantic ifs from open models, on a 3090 at home"): 4,323 stars, MIT, created 2026-09-16. — [GitHub](https://github.com/TheoLeeCJ/SemIf-OpenJev)
- **wfzyx/von** ("open-source System One decision model. Sub-15ms, non-autoregressive, local"): 682 stars, created 2026-09-18. — [GitHub](https://github.com/wfzyx/von)
- **razorback16/openjev** (Jev-compatible server on DiffusionGemma): 427 stars. **feder-cr/jev**: 415. **Zefan-Cai/Open-Jev**: 334. **Heman10x-NGU/openJev-verdict-2.0** (151M ModernBERT, "calibrated", claims to beat Jev and Laya): 286. **NanoJev** (TianyuCodings): 2,253. **allebee/jevk5**: 108. **daseinlabs/open-jev** ("custom finetuning"): 113. **ikermoel/open-alternative-jev**: 54. **poorjev**: 10. — [GitHub search](https://github.com/search?q=jev&type=repositories)
- Application repos built on Jev itself also draw large star counts: browser-use/jev-ultrafast (20.3k, "fastest and cheapest web agent"), tamaratran/fast-jev-compaction (6.9k, Claude Code plugin), jarrodwatts/jev-trader (2.4k), yibie/awesome-jev (1.7k). — [browser-use/jev-ultrafast](https://github.com/browser-use/jev-ultrafast); [fast-jev-compaction](https://github.com/tamaratran/fast-jev-compaction)
- **Serving infrastructure**: mode-io/vllm-jev ("Native vLLM serving for Jev decision models", created 2026-09-24). **Benchmark reproduction**: apolinario/decision-index (2026-09-22). **Black-box reverse engineering**: g0runmezadam/jev-architecture-research (2026-09-22). — [vllm-jev](https://github.com/mode-io/vllm-jev); [decision-index](https://github.com/apolinario/decision-index); [jev-architecture-research](https://github.com/g0runmezadam/jev-architecture-research)
- **Hugging Face downloads** (API, 2026-09-26): mys/laya-multilingual-GGUF 6,055; chaoliangUNSW/Jev-Style-Qwen3.5-2B-Decision-GGUF 5,279 (v2 released 2026-09-23); mys/laya-GGUF 4,021; alibiserikbay/JevK5 3,721; com-kotobalabs/open-jev-deberta-v3-large 2,255 (67 likes); jevify-gemma4-e4b/26b GGUFs about 1.9k each; argos1111/modernbert-ja-310m-jev 857; a Laya CoreML/ANE port 471. — [HF models search "jev"](https://huggingface.co/models?search=jev); [HF "laya"](https://huggingface.co/models?search=laya)
- **Jev Decision Index** (2026-09-22, by multimodalart on HF, 233 likes): a frozen suite of 132,422 requests across 37 benchmarks, with 19 scoring benchmarks in five equally weighted areas. Unsupported, errored or abstained requests score zero. It ranks Jev against 30+ open models. I could not extract the actual rankings because the Space would not render. — [AI Weekly](https://aiweekly.co/alerts/jev-decision-index-ranks-30-open-weight-decision-models); [HF Space](https://huggingface.co/spaces/multimodalart/jev-decision-index)
- Reported accuracies from a secondary source: Kev-9B 0.852 vs Jev 0.857, Laya (421M) 0.766, open-alternative-jev 0.737. The benchmark source was not stated. AINews counted six clones in two days (2026-09-19). — [Rohit Raj, 2026-09-23](https://rohitraj.tech/notes/jev-alternatives-open-weights-decision-models-2026); [Pinggy](https://pinggy.io/amp/blog/best_open_source_jev_alternatives_self_hosted_decision_models/)
- HN commenters summed Jev up as "a classifier model, incredibly useful, and not a replacement for an LLM" and as "can't emit an invalid type, but can still emit a wrong valid value". A "JevBench" was linked in the thread. — [Simon Willison, 2026-09-21](https://simonwillison.net/2026/Sep/21/jev/)

### Inferences
- The race among open models is close at the top: Kev-9B is reportedly within 0.5 points of Jev. Laya is winning on distribution (stars, GGUF and CoreML ports) rather than accuracy. A new clone needs something other than raw accuracy to stand out.
- Laya went from 0 to 24.7k stars in 8 days and browser-use/jev-ultrafast reached 20k. Numbers like these are unusual and may be inflated. Download counts (a few thousand) are a better measure of real use.
- The Decision Index is becoming the shared scoreboard, so a clone should report results on it (and its local reproduction, apolinario/decision-index).

### Gaps
- Decision Index rankings, Jev's score there, and any calibration metric (ECE or Brier) could not be retrieved.
- No independent check that the star counts are organic.
- Download counts for the Laya main repository (NandhaKishorM or Convai Innovations on HF) did not appear in the search. Only GGUF re-uploads showed.

## 5. What positioning is still unoccupied

### Takeaway
Most gaps in the category are still open. Nobody offers an open-weights model with **measured, published calibration** (ECE or Brier on the Decision Index), a decision model that **explains its answer**, a product built around **resistance to prompt injection** (after Check Point's 59% flip rate), or a **supported enterprise on-prem or VPC** Jev-compatible server. Open clones cover "local", but as hobby projects without SLAs.

### Cited Findings
- Rohit Raj (2026-09-23): no open model "explicitly emphasizes interpretability". He also flags geographic bias and adversarial-content handling as unaddressed, and calls calibration ("whether a reported 0.7 actually means seven-in-ten") more important than accuracy for routing. — [Rohit Raj](https://rohitraj.tech/notes/jev-alternatives-open-weights-decision-models-2026)
- eesel (2026-09-21) says calibration is the unmet challenge across all eight alternatives it reviewed. — [eesel](https://www.eesel.ai/blog/typesafe-jev-alternatives)
- TypeSafe has not announced explanations, fine-tuning, on-prem or open weights, and Almeida's hinted next step is "ReasoningJev". — [Latent Space](https://www.latent.space/p/jev)
- Vercel's `/v1/evaluate` supports `zeroDataRetention`, which shows demand for data-control guarantees, but hosted routes still send data to TypeSafe. — [Vercel Evaluation docs](https://vercel.com/docs/ai-gateway/modalities/evaluation)
- Only a few projects mention customer fine-tuning (daseinlabs/open-jev "custom finetuning", jaredpalmer/kev "you can train"), and none is a managed service. — [daseinlabs/open-jev](https://github.com/daseinlabs/open-jev); [jaredpalmer/kev](https://github.com/jaredpalmer/kev)
- Niche slots already have early entrants: Indic (sarvam-jev, 59 stars), Japanese (modernbert-ja-310m-jev, openvons), vision (OpenJev-Vision, 37 stars), browser TypeScript (nico-martin/open-jev) and Snowflake (Jevflake). — [sarvam-jev](https://github.com/SAGAR-TAMANG/sarvam-jev); [OpenJev-Vision](https://github.com/IamBusy/OpenJev-Vision); [HF modernbert-ja-310m-jev](https://huggingface.co/argos1111/modernbert-ja-310m-jev)

### Inferences
- Openings that look defensible, ordered from most to least open:
  1. A calibrated, injection-robust decision gate with published ECE and attack-success numbers. Nobody holds this, and it maps to the agent tool-approval use case (hermes-agent "mcp_approval", Pi auto-approve, eve auto-approve).
  2. Explainable decisions, such as per-span attribution or "which evidence moved the probability". TypeSafe has shown no sign of doing this.
  3. A Jev-wire-compatible on-prem or VPC server with support and SLAs, sold to regulated buyers. Open clones exist but none is packaged this way, and vllm-jev is an early building block.
  4. Listing as a native evaluation model on Vercel and OpenRouter. Their protocols are generic, so a clone listed there competes on equal terms with Jev.
- Areas that are crowded or about to be: generic small open Jev clones, GGUF ports, and "faster than Jev" latency claims.

### Gaps
- No market-sizing or buyer survey data exists on demand for on-prem or explainable decision models.
- I could not verify whether any vendor (for example Lakera or Guardrails) is preparing an injection-robust decision product.
