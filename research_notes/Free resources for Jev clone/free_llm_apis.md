# Free LLM API tiers for building or prototyping a Jev-like typed decision model

Research date: 2026-09-26. Everything below was fetched from live pages on this date unless flagged otherwise. Free tiers change often, so re-check any number before you depend on it.

Method note: the canonical curated list `github.com/cheahjs/free-llm-api-resources` now returns HTTP 404 (repo gone or renamed as of 2026-09-26). The copy that turned up in search (`jtig37/free-llm-api-resources`) was last pushed 2024-08-21, so it is stale and I did not use it. Numbers come from official docs where I could reach them, and from secondary 2026 blogs where I could not (flagged).

## Providers, models, rate limits, card requirements

### Takeaway
As of Sep 2026, the ongoing free options that need no card are Gemini API (free quota on most Flash models), Groq (free plan), OpenRouter `:free` models, Cloudflare Workers AI (10k Neurons/day), GitHub Models, and Hugging Face ($0.10/month). Cerebras no longer has a permanent free tier: it gives $5 of credit that expires in 30 days and requires a payment method. Jev itself has no free tier. TypeSafe briefly gave $5 of signup credit and has since paused signups.

### Summary table (as of 2026-09-26)

| Provider | Free models (examples) | Free limits | Card needed? | Logprobs | JSON schema / structured | Train-on-outputs restriction | Provider trains on free data? |
|---|---|---|---|---|---|---|---|
| Google Gemini API | Gemini 3.8 Flash, 3.x Flash/Flash-Lite, 2.5 family ("Limited access to certain models") | Per-model RPM/TPM/RPD, now shown only in AI Studio (not published in the docs table). RPD resets at midnight Pacific. Limits are per project. | No | Not verified (docs page is JS-rendered; `LogprobsResult` type exists in API ref) | Yes (responseSchema / responseJsonSchema) | Yes: "may not use the Services to develop models that compete" | Yes, plus human review (outside EEA/CH/UK) |
| Groq (Free plan) | openai/gpt-oss-120b, gpt-oss-20b, qwen/qwen3.8-27b, whisper | LLMs: 30 RPM, 1K RPD, 8K TPM, 200K TPD | No (per curated lists; not verified on page) | No: `logprobs` and `top_logprobs` return a 400 error | Yes, strict mode with constrained decoding | Not verified (services agreement page failed to load) | No: inference data not retained by default |
| OpenRouter `:free` | About 19 free text models (Sep 2026, roster changes often) | 20 RPM. 50 RPD with no purchase, 1,000 RPD after buying $10 of credit once (lifetime) | No | API has `logprobs` and `top_logprobs` (0–20), but they only work if the upstream provider supports them | `response_format` supported (depends on the provider) | ToS bars "developing a competing service" (aimed at reselling OpenRouter). Upstream model terms also apply. | Depends on the provider. There is a separate opt-out setting for free models. Some free endpoints may train. |
| Cloudflare Workers AI | Open models (some large ones such as Kimi K2.6 and GLM-5.x need a paid plan) | 10,000 Neurons/day, resets 00:00 UTC | No (Workers Free) | Not verified | Not verified | No output-training clause found in the service terms | No: "does not use any Customer Content to train generative AI tools" |
| Hugging Face Inference Providers | Routes to partner providers | $0.10/month in credits for free users ("subject to change"). PRO gets $2 | No for the credits; card needed to go past them | Depends on provider | Depends on provider | Depends on provider / model license | Depends on provider |
| GitHub Models | GPT-4o/mini, Llama, DeepSeek-R1, Grok, etc. | Secondary 2026 sources: high tier 10 RPM / 50 RPD; low tier 150 RPD; 8K input / 4K output tokens per request; DeepSeek-R1 about 8 RPD | No (GitHub account) | Not verified | Not verified | Governed by each model's terms (not verified) | No: "never leveraged for training" (GitHub changelog, 2025-06-24) |
| Cerebras | gpt-oss-120b, qwen-3.8-27b | Free Trial: gpt-oss-120b 5 RPM, 30K uncached TPM, 1M TPH/TPD. $5 credit, expires in 30 days | Yes, payment method required | Yes: `logprobs` + `top_logprobs` 0–20 in the chat API | Yes: JSON schema + `strict: true` (qwen-3.8-27b) | Yes: bans use "to develop competing products or services, for benchmarking" | No: ToS says content is not used for training |
| Mistral (La Plateforme) | Not verified (tier/pricing docs are JS-rendered) | Not verified | Not verified | Not verified | Not verified | Only bans using *image* outputs to train a competing image model | Opt-in/opt-out rules, and training *is* allowed on Labs/Preview models |
| NVIDIA NIM (build.nvidia.com) | Catalog of NIM models | "Free access to NIM API endpoints for prototyping" for Developer Program members. Exact limits not verified | Not verified | Not verified | Not verified | Production requires an NVIDIA AI Enterprise license | Not verified |
| SambaNova, Together, Fireworks | Not verified (rate-limit pages were empty or not fetched) | Not verified | Not verified | Not verified | Not verified | Not verified | Not verified |
| Jev (TypeSafe) | jev-1.13 / jev-latest | No free tier. $5 signup credit from Sep 20, 2026, signups paused Sep 22. Paid access via Vercel AI Gateway and OpenRouter | Paid ($0.042 / 1M input, output free) | n/a (returns calibrated probabilities natively) | Typed Choice/Score/Noul | ToS not checked | Vercel gateway offers zero data retention |

### Cited Findings
- Gemini pricing page: the free tier has "Limited access to certain models", "Free input & output tokens", and "Content used to improve our products". Gemini 3.8 Flash input and output are "Free of charge" on the free tier. Paid is $0.75/$3.75 per 1M through Dec 31, 2026, doubling to $1.50/$7.50 from Jan 1, 2027. — [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) (fetched 2026-09-26)
- Gemini rate limits are measured as RPM, TPM (input), and RPD. "Rate limits are applied per project, not per API key. Requests per day (RPD) quotas reset at midnight Pacific time." Per-model limits "can be viewed in Google AI Studio". The docs no longer list free-tier numbers per model. Free tier qualification: "Active project or free trial". Page last updated 2026-09-02. — [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- Gemini Batch API rate limits apply to Tier 1+ (enqueued tokens tables start at Tier 1). — [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- Groq Free Plan: openai/gpt-oss-120b, gpt-oss-20b, gpt-oss-safeguard-20b, and qwen/qwen3.8-27b each get 30 RPM, 1K RPD, 8K TPM, 200K TPD. Limits apply at the organization level. Cached tokens do not count. — [Groq rate limits](https://console.groq.com/docs/rate-limits)
- OpenRouter: 20 RPM. 50 RPD with no credits purchased, 1,000 RPD after a one-time lifetime purchase of $10 or more. About 19 free text models as of Sep 2026, "the free-model lineup changes often". — [OpenRouter free tier (pricepertoken, secondary)](https://pricepertoken.com/endpoints/openrouter/free); [OpenRouter Zendesk rate limits](https://openrouter.zendesk.com/hc/en-us/articles/39501163636379-OpenRouter-Rate-Limits-What-You-Need-to-Know). The official FAQ confirms this structure ("If you have purchased at least [X] credits... Otherwise... [Y] free model API requests per day"), but the numbers render client-side and I could not read them — [OpenRouter FAQ](https://openrouter.ai/docs/faq)
- OpenRouter: "If your account has a negative credit balance, you may see errors, including for free models." `GET /api/v1/key` returns `free_model_daily_requests {used, limit, remaining}`. — [OpenRouter limits](https://openrouter.ai/docs/api-reference/limits)
- Cloudflare: "Our free allocation allows anyone to use a total of 10,000 Neurons per day at no charge." Resets 00:00 UTC. Overage is $0.011/1,000 Neurons on Workers Paid. "Some models require a paid billing method", including @cf/moonshotai/kimi-k2.6 and @cf/zai-org/glm-5.2/5.3. — [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
- Hugging Face: free users get "$0.10, subject to change" in monthly credits for Inference Providers. PRO gets $2.00. Since July 2025, hf-inference "focuses mostly on CPU inference". — [HF Inference Providers pricing](https://huggingface.co/docs/inference-providers/pricing)
- Cerebras: "Is there a permanently free tier? No. The Free Trial is time- and credit-bounded: $5 in credits that expire 30 days after they're granted." "If you skip adding a payment method at sign-up, Playground and API access remain inactive until you do." Free Trial gpt-oss-120b: 5 RPM, 30K uncached TPM, 90K total TPM, 1M TPH, 1M TPD. — [Cerebras rate limits](https://inference-docs.cerebras.ai/support/rate-limits)
- GitHub Models (secondary sources): high-tier models get 50 RPD and 10 RPM, low-tier get 150 RPD, 8K in / 4K out tokens per request, and DeepSeek-R1 about 8 RPD. — [GetAITools GitHub Models](https://getaitools.dev/service/github-models); [toolchew review 2026](https://toolchew.com/en/review-github-models-2026/). Pay-as-you-go beyond the free limits was added on 2025-06-24 — [GitHub changelog](https://github.blog/changelog/2025-06-24-github-models-now-supports-moving-beyond-free-limits/)
- NVIDIA: "Members of the NVIDIA Developer Program have free access to NIM API endpoints for prototyping." Going to production requires an NVIDIA AI Enterprise License (90-day free evaluation available). — [NVIDIA NIM FAQ](https://docs.api.nvidia.com/nim/docs/product)
- Jev: released in limited early access on 2026-09-15, stable release jev-1.13.0, proprietary. — [Wikipedia: Jev](https://en.wikipedia.org/wiki/Jev_(AI_model)). "TypeSafe opened signups to everyone on September 20 with $5 in free credit, then paused new signups on September 22 under demand." It is on Vercel AI Gateway (`typesafe-ai/jev`, no waitlist, zero-data-retention option), and "OpenRouter lists both jev-latest and jev-1.13". — [Firecrawl: What is Jev](https://www.firecrawl.dev/blog/what-is-jev). Pricing is $0.042/MTok input, output free, 70–500 ms. — [TypeSafe launch blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev). TypeSafe "has not published weights, a parameter count, or a self-hosting option." — [MarkTechPost](https://www.marktechpost.com/2026/09/19/typesafe-ai-releases-jev/)

### Inferences
- For bulk labeling at $0, Groq's free plan is the most usable (1K RPD per model, 200K TPD, strict JSON schema, no retention). It returns no logprobs, though, so any confidence labels would have to come from self-reported numbers or repeated sampling.
- Gemini free quota is generous and supports schema-constrained output. But its ToS bars building competing models, and free-tier data is used for training and human review, so it fits a prototype better than distillation.
- OpenRouter at 50 RPD is too small for data generation unless you spend $10 once to reach 1,000 RPD. That would break the strict $0 budget.
- Jev can't be used free right now. With signups paused, the only access is paid via Vercel or OpenRouter.

### Gaps
- The exact Gemini free-tier RPM/RPD per model is no longer in the public docs (it is AI Studio only). I could not get numbers without logging in.
- I could not retrieve current limits for Mistral's free "Experiment" tier, SambaNova, Together, or Fireworks trial credits (JS-rendered or not fetched).
- I did not confirm whether Groq needs a card (it is widely reported not to, but I could not verify it on an official page).

## Logprobs / top_logprobs and JSON-schema structured outputs

### Takeaway
For calibration work, the providers with documented token logprobs are Cerebras (`top_logprobs` 0–20, but trial only) and OpenRouter (parameter passed through when the provider supports it). Groq explicitly rejects logprobs. Most providers support JSON-schema structured output: Groq strict mode, Cerebras strict, and Gemini responseSchema.

### Cited Findings
- Groq: "The following fields are currently not supported and will result in a 400 error... logprobs, logit_bias, top_logprobs". — [Groq OpenAI compatibility](https://console.groq.com/docs/openai)
- Groq Structured Outputs has "Best-effort Mode" and "Strict Mode (`strict: true`)... uses constrained decoding to guarantee" schema conformance. — [Groq structured outputs](https://console.groq.com/docs/structured-outputs)
- OpenRouter parameters: `logprobs` (boolean) and `top_logprobs` ("integer between 0 and 20"), plus `response_format`. — [OpenRouter parameters](https://openrouter.ai/docs/api-reference/parameters)
- Cerebras chat completions: `top_logprobs`, "An integer between 0 and 20... `logprobs` must also be set to `true`". — [Cerebras chat completions API](https://inference-docs.cerebras.ai/api-reference/chat-completions.md). qwen-3.8-27b supports JSON Schema and `strict: true` — [Cerebras structured outputs](https://inference-docs.cerebras.ai/capabilities/structured-outputs.md)
- Gemini API reference defines `responseLogprobs`, `logprobs`, `responseSchema`, and `responseJsonSchema` in GenerationConfig, plus a `LogprobsResult`/`TopCandidates` response type. The request context I grepped lists them as "not supported" for one specific endpoint/feature, so support needs testing per model. — [Gemini generateContent API](https://ai.google.dev/api/generate-content)

### Inferences
- A calibrated Choice/Noul answer can be approximated by constraining output to an enum (JSON schema) and reading the logprob of the first answer token. That only works on logprob-capable endpoints: Cerebras, and some OpenRouter providers (`require_parameters` routing).
- Without logprobs (Groq), you can estimate probabilities by sampling N times and counting. At 1K RPD this cuts label throughput by N.

### Gaps
- I did not verify which OpenRouter `:free` endpoints actually return logprobs. This is provider-specific and has to be tested.
- I could not confirm logprobs support on Gemini 3.x free tier, Cloudflare Workers AI, GitHub Models, or NVIDIA NIM.

## Terms: using outputs to train or distill, and provider training on free-tier data

### Takeaway
Google (Gemini) and Cerebras explicitly forbid using the service to develop competing models or products. Distilling a decision model from them is a ToS risk. Cloudflare, Groq (per its data page), GitHub Models, and Cerebras say they don't train on your data. Google does train on free-tier data, with human review. Mistral only restricts image outputs. OpenRouter defers to each upstream model's terms.

### Cited Findings
- Gemini API Additional Terms: "You may not use the Services to develop models that compete with the Services (e.g., Gemini API or Google AI Studio). You also may not attempt to reverse engineer, extract or replicate any component of the Services, including the underlying data or models (e.g., parameter weights)." — [Gemini API terms](https://ai.google.dev/gemini-api/terms) (last updated 2026-04-28)
- Gemini unpaid services: "When you use Unpaid Services, including, for example, Google AI Studio and the unpaid quota on Gemini API, Google uses the content you submit to the Services and any generated responses to provide, improve, and develop Google products and services and machine learning technologies... human reviewers may read, annotate, and process your API input and output... Do not submit sensitive, confidential, or personal information to the Unpaid Services." — [Gemini API terms](https://ai.google.dev/gemini-api/terms)
- Gemini EEA rule: "You may use only Paid Services when making API Clients available to users in the European Economic Area, Switzerland, or the United Kingdom." For users located there, the Paid-Services data terms apply even to the free quota. — [Gemini API terms](https://ai.google.dev/gemini-api/terms)
- Cerebras ToS prohibits: "Use or display the Service in competition with us, to develop competing products or services, for benchmarking or competitive analysis of the Service." Also: "the foregoing does not grant Cerebras the right to use Service Content for the purpose of training or fine-tuning models." — [Cerebras ToS](https://www.cerebras.ai/terms-of-service)
- Mistral Commercial ToS 3.3: "Customer may not use image Outputs to develop or train any image generation product that competes with a Mistral AI Product" (text outputs are not restricted). 4.2: "Mistral AI will not use Customer Data or Outputs to train its artificial intelligence models except (a) when you (i) opted-in... or (ii) have not opted-out of training on a Mistral AI Product set to opt-in by default..." Labs/Preview models grant Mistral a perpetual license to train. — [Mistral commercial terms](https://legal.mistral.ai/terms/commercial-terms-of-service)
- OpenRouter ToS (last updated Aug 31, 2026) prohibits accessing the service "for purposes of reselling API access to Models or otherwise developing a competing service". Users are bound by "applicable Model Terms". — [OpenRouter terms](https://openrouter.ai/terms). On training: "you can set whether you would like to allow routing to providers that may train on your data... There are separate settings for paid and free models." — [OpenRouter provider logging](https://openrouter.ai/docs/guides/privacy/provider-logging)
- Cloudflare: "Unless otherwise agreed, Cloudflare does not use any Customer Content to train generative AI tools." You "retain all applicable intellectual property or other proprietary rights in Inputs and Outputs". — [Cloudflare Developer Platform terms](https://www.cloudflare.com/service-specific-terms-developer-platform/)
- Groq: "By default, Groq does not retain customer data for inference requests." It only retains data for batch/fine-tuning features, or temporarily for troubleshooting and abuse. — [Groq Your Data](https://console.groq.com/docs/your-data)
- GitHub Models: "your data stays secure and is never leveraged for training." — [GitHub changelog 2025-06-24](https://github.blog/changelog/2025-06-24-github-models-now-supports-moving-beyond-free-limits/)

### Inferences
- The license of the underlying model also matters. On Groq, Cerebras, and OpenRouter, the free models are mostly open-weight (gpt-oss under Apache-2.0, Qwen). Their licenses generally allow distillation, but check each one.
- Cleanest $0 route for distillation data: open-weight models (gpt-oss-120b, Qwen) on Groq free or Cloudflare. Neither has a found anti-competition clause, neither trains on your data, and the model licenses are permissive. Avoid Gemini and Cerebras outputs for training.

### Gaps
- I could not load Groq's Services Agreement (groq.com/services-agreement returned an empty page), so I can't confirm whether it has an anti-competing-model clause. The Groq website terms I did fetch have none.
- GitHub Models, NVIDIA NIM trial terms, HF, SambaNova, Together, Fireworks, and TypeSafe ToS clauses on training with outputs were not retrieved.

## Stability: how often limits change, 2025–2026 changes

### Takeaway
Limits change often and usually get tighter. In 2025–2026: Gemini moved per-model free limits into AI Studio and announced price doubling from Jan 2027; Cerebras dropped any permanent free tier; HF cut free credits to $0.10 and moved hf-inference to CPU; OpenRouter's free roster rotates without notice; TypeSafe opened and then paused Jev signups within 2 days.

### Cited Findings
- Gemini 3.8 Flash paid prices double on Jan 1, 2027 ($0.75 to $1.50 input). The docs rate-limit page (updated 2026-09-02) points to AI Studio for per-model limits. — [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing); [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- Cerebras: "Cerebras doesn't currently offer a no-cost tier that renews." Credit is $5 for 30 days. Earlier curated lists (2024–25) listed Cerebras as free (older info, not re-verified). — [Cerebras rate limits](https://inference-docs.cerebras.ai/support/rate-limits)
- Cerebras qwen-3.8-27b total TPM was "Temporarily increased from the standard 450K... to 750K". — [Cerebras rate limits](https://inference-docs.cerebras.ai/support/rate-limits)
- HF credits for free users are "$0.10, subject to change". "As of July 2025, hf-inference focuses mostly on CPU inference." — [HF pricing](https://huggingface.co/docs/inference-providers/pricing)
- OpenRouter: "The free-model lineup changes often — models get added, retired, or moved to paid without much notice." — [pricepertoken (secondary)](https://pricepertoken.com/endpoints/openrouter/free)
- GitHub Models added paid overage on 2025-06-24. — [GitHub changelog](https://github.blog/changelog/2025-06-24-github-models-now-supports-moving-beyond-free-limits/)
- Jev: $5 free credit on Sep 20, 2026, signups paused Sep 22, 2026. — [Firecrawl](https://www.firecrawl.dev/blog/what-is-jev)
- The main curated list (cheahjs/free-llm-api-resources) is 404 as of 2026-09-26 (checked via GitHub API).

### Inferences
- Design the pipeline to be provider-agnostic (OpenAI-compatible clients) and cache every label. Assume any free quota can disappear within a quarter.

### Gaps
- No dated changelog history was found for Groq free-plan limit changes or Cloudflare Neuron allocation changes in 2025–2026.
