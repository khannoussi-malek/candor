# Jev (TypeSafe AI) developer interface: spec for a compatible clone

Scope note: almost everything below comes from primary sources pulled on 2026-09-26: the docs' Markdown pages (`docs.typesafe.ai/<path>.md`), the live FastAPI OpenAPI document at `https://api.typesafe.ai/openapi.json` (info.version `0.2.0`), PyPI/npm registry metadata, the GitHub org listing, and the partners' own docs pages. A raw copy of the OpenAPI JSON is saved next to this file as `typesafe_openapi.json`. Anything marked **[inferred]** is my reasoning, not a documented fact.

## 1. Exact request/response JSON for Choice, Score, Noul (state, options/rubrics, batching, confidence vs probabilities)

### Takeaway
There is one endpoint, `POST https://api.typesafe.ai/v1/systemone`. The body is `{state, model, questions}`, where `questions` is a map from ids you choose to typed questions (`type` is `"noul" | "choice" | "score"`). The response is `{model, answers, usage}`, with answers keyed by the same ids. Batching is simply putting several entries in the `questions` map. There is no separate batch endpoint and no streaming. `probabilities` is the model's distribution over your options or levels. `confidence` (Choice and Score only) is a statistic derived from that distribution, and all published numbers fit `(n·p_max − 1)/(n − 1)` **[inferred fit]**.

### Cited Findings

**Endpoint and auth**
- `POST https://api.typesafe.ai/v1/systemone`, headers `Authorization: Bearer <API_KEY>` and `Content-Type: application/json`. — [API reference](https://docs.typesafe.ai/api.md)
- The OpenAPI 3.1 doc has only two paths, `/v1/systemone` (POST, operationId `systemone_v1_systemone_post`) and `/v1/models` (GET). Security scheme is `HTTPBearer`. The Swagger UI at `/docs` is FastAPI's default. — [OpenAPI](https://api.typesafe.ai/openapi.json); [Swagger UI](https://api.typesafe.ai/docs)
- Responses carry an `x-typesafe-request-id` header. Both SDKs expose it (`request_id` in Python, `requestId` in JS). — [Python exceptions](https://docs.typesafe.ai/sdk/python/api/exceptions.md); [JS WithResponse](https://docs.typesafe.ai/sdk/javascript/api/interfaces/WithResponse.md)

**Request body (`SystemOneRequest`; required: `model`, `questions`, `state`)**
- `state`: `string | object | array`, required. "The content all questions in this request refer to." — [OpenAPI](https://api.typesafe.ai/openapi.json); [API reference](https://docs.typesafe.ai/api.md)
- `model`: string, required at the HTTP level (for example `"jev-latest"`). The SDKs fill it in from their default. — [API reference](https://docs.typesafe.ai/api.md)
- `questions`: `map<string, Question>` with `minProperties: 1`. "The key is not sent to the underlying model and is not used in inference." — [OpenAPI](https://api.typesafe.ai/openapi.json); [API reference](https://docs.typesafe.ai/api.md)
- `Question` is a `oneOf` with discriminator `type` mapping to `NoulQuestion`, `ChoiceQuestion` and `ScoreQuestion`. — [OpenAPI](https://api.typesafe.ai/openapi.json)
- Canonical example:
  ```json
  {"state": "Help! My payouts have been failing for 3 days.",
   "model": "jev-latest",
   "questions": {"is_urgent": {"type": "noul", "instructions": "Does this convey urgency?"}}}
  ```
  — [API reference](https://docs.typesafe.ai/api.md)

**NoulQuestion**
- `type: "noul"`, `instructions`, and optional `criteria: {"true": ..., "false": ...}`, where each value is `string | object | array | null`. The OpenAPI schema requires only `type` and allows `instructions` to be null. The prose docs call `instructions` required, and so does Cloudflare's input schema. — [OpenAPI](https://api.typesafe.ai/openapi.json); [API reference](https://docs.typesafe.ai/api.md); [Cloudflare schema-input.json](https://developers.cloudflare.com/ai/models/typesafe/jev/schema-input.json)

**ChoiceQuestion (required: `type`, `criteria`)**
- `criteria` is `map<option, string | object | array | null>`, meaning option name to rubric description. "A choice without a description is interpreted by its name alone." — [OpenAPI](https://api.typesafe.ai/openapi.json)
- "You can have a maximum of 255 options per Choice." — [API reference](https://docs.typesafe.ai/api.md). The AI SDK provider gives the limit as "1–255 options". — [AI SDK TypeSafe provider](https://ai-sdk.dev/providers/ai-sdk-providers/typesafe-ai)
- Example:
  ```json
  "department": {"type": "choice", "instructions": "Which team should handle this?",
    "criteria": {"billing": "Payments, invoicing, refunds", "technical": "Bugs, outages, integrations", "sales": "Pricing, upgrades, new accounts"}}
  ```
  — [API reference](https://docs.typesafe.ai/api.md)
- Option descriptions can be structured, for example `{"what": ..., "not_for": ..., "examples": [...]}`, to sharpen the boundaries between options. — [Advanced: structure](https://docs.typesafe.ai/primitives/advanced.md)

**ScoreQuestion (required: `type`, `criteria`)**
- `criteria` is an ordered array. "Each description's position determines its score, starting at zero." — [OpenAPI](https://api.typesafe.ai/openapi.json)
- Level limits conflict across sources. The docs say "A Score should have at least two levels; the API accepts up to 10" ([API reference](https://docs.typesafe.ai/api.md)). The OpenAPI schema says only `minItems: 1` ([OpenAPI](https://api.typesafe.ai/openapi.json)). Cloudflare's schema says `minItems: 2` ([Cloudflare schema](https://developers.cloudflare.com/ai/models/typesafe/jev/schema-input.json)). The JS SDK type is `readonly [EntryType, EntryType, ...EntryType[]]`, which forces at least two ([ScoreCriteria](https://docs.typesafe.ai/sdk/javascript/api/type-aliases/ScoreCriteria.md)). The Python SDK raises only on an *empty* list ([sync client](https://docs.typesafe.ai/sdk/python/api/clients/sync.md)).
- Score criteria were a dict keyed by integers until SDK v0.6.0 (2026-09-15), when they became an ordered sequence. — [Python changelog](https://docs.typesafe.ai/sdk/python/changelog.md)

**Structured instructions**
- `instructions` can be a string, an object or an array. Put the question in one field and the data it needs in others, and refer to fields in backticks: `{"potential_duplicate": {...}, "question": "Is the resume for the same person as `potential_duplicate`?"}`. — [API reference](https://docs.typesafe.ai/api.md)
- Refer into `state` with backticked dot-and-index paths such as `` `ticket.messages[0].text` ``. — [Primitives](https://docs.typesafe.ai/primitives.md)

**State**
- A string, a JSON object or an array. An object is recommended "for most requests". Input is text only (no images, audio or video). English is the primary language, and CJK and other languages are "not equally well" handled. — [State](https://docs.typesafe.ai/concepts/state.md); [Models](https://docs.typesafe.ai/models.md)

**Response body (`SystemOneResponse`; required: `model`, `answers`, `usage`)**
- `model` is the resolved version (for example `"jev-1.13.0"` when you sent `jev-latest`). `answers` is a `map<id, Answer>` (`minProperties: 1`). `usage` is `{input_tokens, output_tokens}`, and "Output tokens are currently free of charge." — [OpenAPI](https://api.typesafe.ai/openapi.json); [API reference](https://docs.typesafe.ai/api.md)
- `Answer` is a `oneOf` with discriminator `type`.
- **NoulAnswer**: `{"type": "noul", "noul": 0.95}`. `noul` is P(yes), from 0 to 1. **Noul has no `confidence`.** — [API reference](https://docs.typesafe.ai/api.md)
- **ChoiceAnswer** (required: `choice`, `confidence`, `probabilities`, `type`):
  ```json
  {"type": "choice", "choice": "billing", "probabilities": {"billing": 0.88, "technical": 0.12, "sales": 0.0}, "confidence": 0.81}
  ```
  `choice` is "the highest-probability option". `probabilities` covers every option and sums to about 1. — [API reference](https://docs.typesafe.ai/api.md)
- **ScoreAnswer** (required: `score`, `confidence`, `legend`, `probabilities`, `type`):
  ```json
  {"type": "score", "score": 1.05, "legend": {"0": "Calm", "1": "Frustrated", "2": "Very angry"},
   "probabilities": {"0": 0.0, "1": 0.95, "2": 0.05}, "confidence": 0.92}
  ```
  `score` is the "probability-weighted average of the rubric levels" (the expected value of the level index) and can fall between levels. `legend` maps each stringified level index back to its criterion. `probabilities` uses the same string keys. — [OpenAPI](https://api.typesafe.ai/openapi.json); [API reference](https://docs.typesafe.ai/api.md)
- Values are rounded to two decimal places. The AI SDK notes: "TypeSafe returns scores and probabilities rounded to two decimal places… probabilities may not add up to exactly one." — [AI SDK TypeSafe provider](https://ai-sdk.dev/providers/ai-sdk-providers/typesafe-ai)
- `GET /v1/models` returns `{"models": [{"name", "description", "release_date"}]}` (for example `jev-latest`, "General-purpose system one model.", `2026-09-15`). "It currently lists the aliases." — [OpenAPI](https://api.typesafe.ai/openapi.json); [Models](https://docs.typesafe.ai/models.md)

**Errors**
- Documented statuses are `401`, `422` (validation), `429` (rate limit) and `529 Overloaded`. — [API reference](https://docs.typesafe.ai/api.md)
- The 422 body uses FastAPI's shape, `{"detail": [{"loc": ["body","questions","urgency","score","criteria"], "msg": "...", "type": "missing", "input": ..., "ctx": {...}}]}`. — [OpenAPI](https://api.typesafe.ai/openapi.json). Vercel's TypeSafe-compatible endpoint instead documents `{"message": "...", "error_type": "invalid_request"}` and calls that "TypeSafe's shape". — [Vercel TypeSafe API](https://vercel.com/docs/ai-gateway/sdks-and-apis/typesafe). The two sources conflict.

**Batching**
- "Send every question that uses the same state in one request. You can mix question types freely… evaluate[d]… in parallel. Adding questions barely changes the response time and costs only the tokens for the extra questions." — [Primitives](https://docs.typesafe.ai/primitives.md)
- Questions are independent: "One question's answer is not hidden context for another." A dependent judgment needs a second request. — [Primitives](https://docs.typesafe.ai/primitives.md)
- In the Parallel-questions cookbook, putting 13 questions in one call was "12.2x cheaper and 10.0x faster with no change in answers". — [llms.txt](https://docs.typesafe.ai/llms.txt)

**Confidence vs probabilities**
- "`confidence` is a statistic computed from the probability distribution the answer already gives you… All of it on one option gives 1.0; the more evenly it spreads, the lower." The interactive demo approximates it as `(3 × largest probability − 1) / 2` for three options, and its JS generalizes this to `max(0, min(1, (count*peak − 1)/(count − 1)))`. — [Confidence](https://docs.typesafe.ai/confidence.md)
- TypeSafe says you are "never locked into our definition", since the full `probabilities` are returned. It promises a later cookbook on other measures. — [Confidence](https://docs.typesafe.ai/confidence.md)
- Suggested three bands: high (act), medium (confirm or review), low (route to a human or fallback). "Thresholds scale with risk." — [Confidence](https://docs.typesafe.ai/confidence.md)
- Skill guidance: if you only need the best option, take the top choice. "If you have a specific statistical algorithm in mind, you should probably be using probabilities instead of confidence." — [Agent skill](https://docs.typesafe.ai/agent-skill.md)
- The Noul value "is the answer". A Noul of 0.5 means an even yes/no split, not "medium". — [Primitives](https://docs.typesafe.ai/primitives.md)
- Probabilities come from RLCD ("Reinforcement Learning for Calibrated Decisions") post-training, and the same weights serve every account (no fine-tuning or LoRA). — [Models](https://docs.typesafe.ai/models.md)

**Console share links**
- The Playground link format is `https://console.typesafe.ai/decode#share/<lz-string compressToEncodedURIComponent(JSON.stringify({apiVersion:"v1", documentText, promptsText, selectedModels}))>`. — [Primitives page source](https://docs.typesafe.ai/primitives.md)

### Inferences
- **[inferred]** The formula `(n·p_max − 1)/(n − 1)` reproduces every published confidence to within rounding: 0.88 over 3 options gives 0.82 (published 0.81), a Score at 0.95 over 3 levels gives 0.925 (published 0.92), 0.96 gives 0.94 (published 0.94), tone at 0.84 gives 0.76 (published 0.76), and a 2-way 0.99 gives 0.98 (published 0.97). An entropy-based measure does *not* fit: 0.88/0.12/0 would give about 0.67. A clone can use this formula applied to the unrounded probabilities, then round.
- **[inferred]** Score confidence seems to use the same peak formula over levels, not a variance-based measure.
- **[inferred]** The server is FastAPI + Pydantic (Swagger favicon and `HTTPValidationError` schema). A clone can reproduce the OpenAPI document almost verbatim with FastAPI and discriminated unions.
- For compatibility, a clone should (a) round outputs to 2 decimals, (b) return `model` as the resolved versioned id, (c) stringify Score level keys, (d) always include every option or level in `probabilities`, even at 0.0, and (e) accept unknown extra fields, since the SDKs forward `extra_body`.

### Gaps
- There is no documented behavior for ties in `choice` (for example, which option wins at an exact 0.5/0.5).
- The server-side validation limits (255 options, 10 levels) and the error returned when you exceed them are documented in prose only, not in the OpenAPI schema.
- The docs publish no maximum number of questions per call. It is bounded only by the 64k-token budget.
- How `usage.output_tokens` is counted for a model that "doesn't generate" is not explained. Example values run from 18 to 73 and appear to scale with the number of answers.

## 2. SDK surface (Python and JS)

### Takeaway
The Python package is `typesafe-sdk` (import `typesafe_sdk`, v0.7.1, sync and async clients, Pydantic models, a `response_model` typing hook). The JS package is `@typesafe-ai/sdk` (v0.6.0, `TypeSafeClient.systemOne()` with answer types inferred from the criteria, plus the `choice()`/`score()`/`noul()` helpers). Both SDKs share the env vars, retry semantics and error taxonomy. Neither one streams. Batching means several questions in one call. Version pinning is done with the `model` string (`jev-1.13.0` vs `jev-latest`).

### Cited Findings

**Python (`typesafe-sdk`)**
- Install with `pip install typesafe-sdk` / `uv add typesafe-sdk`. Source is at github.com/typesafe-ai/typesafe-sdk-python (MIT). — [Python SDK](https://docs.typesafe.ai/sdk/python.md); [GitHub org](https://github.com/typesafe-ai)
- PyPI shows latest `0.7.1`, `requires_python >=3.10`, and dependencies `httpx2>=2.0.0`, `pydantic>=2.12.0`, `pydantic-core`, `tenacity>=9.0.0` and `typing-extensions`. — [PyPI](https://pypi.org/pypi/typesafe-sdk/json)
- Changelog:
  - v0.5.7 (2026-09-14): initial public release.
  - v0.6.0 (2026-09-15): Score criteria became a sequence, error messages improved, `RetryPolicy` validation added.
  - v0.7.0 (2026-09-18): switched from `msgspec` to `pydantic` and added the `response_model` argument.
  - v0.7.1 (2026-09-21): validates the key early and adds gateway examples.
  — [Python changelog](https://docs.typesafe.ai/sdk/python/changelog.md)
- Exports: `TypeSafeClient`, `AsyncTypeSafeClient`, the question classes `Noul`, `Choice`, `Score`, the `NoulCriteria` TypedDict, answer classes `NoulAnswer`, `ChoiceAnswer`, `ScoreAnswer`, `SystemOneResponse`, `Usage`, `ListModelsResponse`, `ModelMetadata`, `RetryPolicy`, and the type aliases `JSONValue`/`JSONContent`. There are also `NoulModel`, `ChoiceModel`, `ScoreModel` and `QuestionModel` types. — [Questions](https://docs.typesafe.ai/sdk/python/api/types/questions.md); [Responses](https://docs.typesafe.ai/sdk/python/api/types/responses.md)
- Constructor: `TypeSafeClient(*, api_key=None, model=None, retry=None, timeout=None, headers=None, transport=None, http_client=None, base_url=None)`. `transport` and `http_client` (httpx2) are mutually exclusive. — [Sync client](https://docs.typesafe.ai/sdk/python/api/clients/sync.md)
- Main call: `system_one(state, questions, *, model=None, retry=None, timeout=None, extra_headers=None, extra_body=None, response_model=None) -> SystemOneResponse | ResponseT`. `extra_body` is shallow-merged last-write-wins over `state`/`model`/`questions`. `questions` accepts question objects or raw dicts. — [Sync client](https://docs.typesafe.ai/sdk/python/api/clients/sync.md); [Usage](https://docs.typesafe.ai/sdk/python/usage.md)
- Response helpers: `.answers`, the type-filtered views `.nouls`, `.choices` and `.scores`, plus `.model`, `.usage`, `.request_id` and `.raw_http_response`. For typed access, `class BillingResponse(SystemOneResponse): billing: NoulAnswer` gives you `result.billing.noul`. — [Python SDK](https://docs.typesafe.ai/sdk/python.md); [Usage](https://docs.typesafe.ai/sdk/python/usage.md)
- Models: `client.models.list().models` returns items with `.name`, `.release_date` and `.description`. — [Models](https://docs.typesafe.ai/models.md)
- Exceptions:
  - `TypeSafeError` is the base.
  - `TypeSafeAPIError` has `.status`, `.body`, `.headers`, `.endpoint` and `.request_id`.
  - HTTP subclasses: `TypeSafeBadRequestError` (400), `TypeSafeAuthenticationError` (401), `TypeSafePermissionDeniedError` (403), `TypeSafeNotFoundError` (404), `TypeSafeUnprocessableEntityError` (422), `TypeSafeRateLimitError` (429, `.retry_after_ms`) and `TypeSafeInternalServerError` (5xx).
  - `TypeSafeAPIConnectionError` also subclasses `ConnectionError`. `TypeSafeAPITimeoutError` also subclasses `TimeoutError` and has `.timeout`.
  - `TypeSafeAPIResponseValidationError` has `.field_path`, for example `answers.tone.confidence`.
  - Exceptions and responses are picklable.
  — [Exceptions](https://docs.typesafe.ai/sdk/python/api/exceptions.md); [Changelog](https://docs.typesafe.ai/sdk/python/changelog.md)
- `RetryPolicy` defaults: `max_retries=2`, `backoff_initial=0.5`, `backoff_max=5.0`, `backoff_jitter=0.25`, `http_statuses={408, 429, *range(500,600)}`, `respect_retry_after=True`, `api_connection_error=True`, `api_timeout_error=True`, `exceptions=set()`, `predicate=None`, `timeout=30.0`. It can be set on the client or per call. — [Retries](https://docs.typesafe.ai/sdk/python/api/retries.md)
- Constants and env: `TYPESAFE_API_KEY`, `TYPESAFE_BASE_URL` (default `https://api.typesafe.ai`), `TYPESAFE_DEFAULT_MODEL` (default `jev-latest`) and `TYPESAFE_LOG_LEVEL` (`debug|info|warning|error|off`). `DEFAULT_TIMEOUT = 10.0` s. The logger is named `typesafe_sdk` and redacts secret headers but not bodies. — [Constants](https://docs.typesafe.ai/sdk/python/api/constants.md); [Usage](https://docs.typesafe.ai/sdk/python/usage.md)
- Forward compatibility: unknown answer kinds are logged and skipped, unknown response fields are ignored, and raw dict questions can carry extra fields (the docs' example uses `"weight": 2`). `extra_body={"beam_width": 4}` is described as "illustrative". — [Usage](https://docs.typesafe.ai/sdk/python/usage.md)

**JavaScript/TypeScript (`@typesafe-ai/sdk`)**
- `npm install @typesafe-ai/sdk`, Node 20 or newer, ships ESM + CJS + .d.ts. Latest is `0.6.0` (versions 0.5.7 on 2026-09-11 and 0.6.0 on 2026-09-15). The source repo is github.com/typesafe-ai/typesafe-sdk-js (MIT). — [JS SDK](https://docs.typesafe.ai/sdk/javascript.md); [JS changelog](https://docs.typesafe.ai/sdk/javascript/changelog.md); [npm](https://registry.npmjs.org/@typesafe-ai/sdk)
- `new TypeSafeClient(config?)`. `TypeSafeClientConfig` has `apiKey`, `baseURL`, `dangerouslyAllowBrowser` (default false), `defaultHeaders`, `defaultModel`, `fetch`, `logger`, `logLevel` (default `warn`), `retry: Partial<RetryPolicy>` and `timeout` (ms, default 10000, per attempt). — [TypeSafeClientConfig](https://docs.typesafe.ai/sdk/javascript/api/interfaces/TypeSafeClientConfig.md)
- `client.systemOne<Q>({state, questions, model?}, options?) → APIPromise<SystemOneResult<Q>>`. Extra request properties are forwarded. `APIPromise` adds `.withResponse()` (returning `{data, response, requestId}`) and `.asResponse()`. — [TypeSafeClient](https://docs.typesafe.ai/sdk/javascript/api/classes/TypeSafeClient.md); [APIPromise](https://docs.typesafe.ai/sdk/javascript/api/classes/APIPromise.md); [SystemOneRequest](https://docs.typesafe.ai/sdk/javascript/api/interfaces/SystemOneRequest.md)
- Typed helpers: `choice(instructions, criteria)`, `score(instructions, criteria)` and `noul(instructions?, criteria?)`. `ResultFor<T>` maps each question type to `NoulResponse`, `ScoreResponse<S>` or `ChoiceResponse<E>`, so `answers.category.choice` is typed as `keyof criteria`. — [choice()](https://docs.typesafe.ai/sdk/javascript/api/functions/choice.md); [ResultFor](https://docs.typesafe.ai/sdk/javascript/api/type-aliases/ResultFor.md); [ChoiceResponse](https://docs.typesafe.ai/sdk/javascript/api/interfaces/ChoiceResponse.md)
- `EntryType = string | {[k]: JsonValue} | JsonValue[] | null`. This is the type for state, instructions and criteria. — [EntryType](https://docs.typesafe.ai/sdk/javascript/api/type-aliases/EntryType.md)
- `RequestOptions` has `headers`, `retry`, `signal: AbortSignal` and `timeout`. `RetryPolicy` fields are in camelCase with the same defaults as Python: `maxRetries 2`, `backoffInitialMs 500`, `backoffMaxMs 5000`, `backoffJitter 0.25`, `httpStatuses 408/429/5xx`, `respectRetryAfter` (honors `Retry-After` and `retry-after-ms`), `maxRetryAfterMs 60000`, `apiConnectionError` and `apiTimeoutError`. — [RetryPolicy](https://docs.typesafe.ai/sdk/javascript/api/interfaces/RetryPolicy.md); [RequestOptions](https://docs.typesafe.ai/sdk/javascript/api/interfaces/RequestOptions.md)
- Error classes: `TypeSafeError`, `APIError`, `APIConnectionError`, `APITimeoutError`, `APIUserAbortError`, `AuthenticationError`, `BadRequestError`, `InternalServerError`, `NotFoundError`, `PermissionDeniedError`, `RateLimitError` and `UnprocessableEntityError`. Other exports: `ENV`, `LOG_LEVELS`, and `VERSION = "0.6.0"`. — [JS API index](https://docs.typesafe.ai/sdk/javascript/api.md); [VERSION](https://docs.typesafe.ai/sdk/javascript/api/variables/VERSION.md)

**Versions and pinning**
- Current model is `jev-1.13.0`. Aliases are `jev-latest` (stable, the SDK default) and `jev-preview`, and both currently point to `jev-1.13.0`. "If you have tuned confidence thresholds against a specific version, pin that version's ID." Versioned ids are accepted even though `/v1/models` doesn't list them. — [Models](https://docs.typesafe.ai/models.md)
- The docs also use `TypeSafeClient(model="jev-1.13")` and `model="jev"` in examples, so short ids appear to be accepted. — [Jaggedness](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md); [Usage](https://docs.typesafe.ai/sdk/python/usage.md)
- OpenRouter returns a dated id, `typesafe/jev-1.13-20260917`. — [OpenRouter TypeSafe SDK guide](https://openrouter.ai/docs/guides/community/typesafe-sdk)

**Official LLM-backed drop-in (highly relevant to a clone)**
- `typesafe-ai/system-one-adapter-python` (MIT, about 298 stars) is "a drop-in replacement for `typesafe_sdk`'s `system_one` evaluation API, backed by LLM APIs". Its `SystemOneAdapterClient(structured_outputs=..., llm_answer_mode="probabilities"|"discrete", normalize_probabilities=..., n_retry_malformed_structure=..., retry=RetryPolicy)` takes `provider="openai"|"anthropic"|"gemini"`. Its response subclasses `SystemOneResponse` and adds `usage.input_tokens_total`, `n_retries` and `latency`, plus `response.debug["llm_attempts"]`. — [GitHub org](https://github.com/typesafe-ai); [adapter README](https://raw.githubusercontent.com/typesafe-ai/system-one-adapter-python/main/README.md)

### Inferences
- **[inferred]** A clone server that implements the OpenAPI shapes and honors `TYPESAFE_BASE_URL` will work with both official SDKs unchanged, the same way Vercel and OpenRouter do. The system-one-adapter already shows TypeSafe's own reference mapping of the protocol onto LLM prompts, and a clone could start from it.
- **[inferred]** `GET /v1/models` has to return TypeSafe's `{"models": [...]}` shape. OpenRouter's own models endpoint makes the SDK reject the response.

### Gaps
- No streaming exists anywhere: no SSE, no `stream` parameter, and no async or batch job API were found.
- The full text of the Python async client and the JS source files was not read line by line. Only the signatures documented above were checked.

## 3. Documented patterns (fan-out, composite scoring, intent routing, confidence-gated routing)

### Takeaway
All four patterns follow the same recipe: one request with many questions, then plain-code logic over `choice`, `score`, `noul` and `confidence`. The docs give concrete thresholds. Confidence floors are 0.5 or 0.6, high-stakes actions need more than 0.85 or 0.9, Score gates sit at `score > 1.5` or `> 1`, and Noul gates sit at 0.6 or 0.7.

### Cited Findings
- **Speculative fan-out.** One ticket goes out with 5 questions: `category` (Choice: bug_report, billing, feature_request, account), `bug_severity` (a 3-level Score), `has_reproducible_steps` (Noul), `refund_requested` (Noul) and `frustration` (a 3-level Score). Routing code:
  - `bug_severity.score > 1.5 and bug_repro.noul > 0.6` → escalate
  - `refund.noul > 0.7` → billing with a flag
  - `frustration.score > 1.5` → priority
  "Speculative questions are ignored when irrelevant and save a round trip when they are not." — [Fan-out](https://docs.typesafe.ai/patterns/fan-out.md)
- **Confidence-gated routing (voice banking).** A Choice with `check_balance`, `approve_transfer` and `other`:
  - `confidence < 0.6` → support agent
  - `check_balance` at 0.6 or above → act
  - `approve_transfer` above 0.85 → auto-approve, otherwise ask the user to confirm
  — [Confidence routing](https://docs.typesafe.ai/patterns/confidence-routing.md)
- A variant on the Confidence page uses a floor of `< 0.5` → human, and `approve_transfer` needs `> 0.9` before confirm-then-execute. — [Confidence](https://docs.typesafe.ai/confidence.md)
- **Composite scoring (resume screening).** Four 5-level Scores (`python_depth`, `team_leadership`, `system_design`, `generalist`), each normalized with `.score / 4`, then combined in code:
  - senior IC: `0.40·py + 0.10·lead + 0.40·arch + 0.10·general`
  - EM: `0.15·py + 0.40·lead + 0.20·arch + 0.25·general`
  — [Composite scoring](https://docs.typesafe.ai/patterns/composite-scoring.md)
- **Intent routing (customer service).** A Choice `intent` (order_status, product_question, return_exchange, complaint) plus a 3-level Score `complexity`:
  - `intent.confidence < 0.5` → human
  - order_status → deterministic code
  - product and returns → specialist LLMs
  - complaint → human if `complexity.score > 1 or complexity.confidence < 0.5`, else the complaint LLM
  — [Intent routing](https://docs.typesafe.ai/patterns/intent-routing.md)
- **Cookbook thresholds.** A worked Choice example routes with `department.confidence < 0.3` → ask, copies in a secondary team when its probability share is above 0.25, and asks the customer when `resolution.confidence < 0.5`. — [Choice](https://docs.typesafe.ai/primitives/choice.md)
- **Counting.** Count with one Noul per item, `YES = 0.5`, then sum in code. — [Jaggedness](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md)
- **Other cookbook recipes** (index titles only):
  - self-consistency (nouls, choices)
  - re-ranking (CLERC top-1 accuracy from 5% to 18%)
  - line-by-line search over 218 line ids with one Choice
  - skill suggestion over 182 skills in 2 requests
  - hierarchical classification by beam search over Choice probabilities
  - SDE cascade
  - date extraction as Choices over date parts
  - guardrails
  - function calling
  — [llms.txt](https://docs.typesafe.ai/llms.txt)

### Inferences
- **[inferred]** Hierarchical classification ("parallel beam search over Choice probabilities") and "walking a taxonomy" (each option's description is the child subtree) suggest that a clone's Choice has to accept nested object descriptions and return well-calibrated probabilities across up to 255 options.

### Gaps
- The individual cookbook pages were not fetched (only their index summaries), so their code and thresholds are not recorded here.

## 4. Limits, latency, known issues (Jev 1.13 jaggedness) and limitations

### Takeaway
Jev 1.13 has a 64k-token budget per request and 32k for `state` plus the longest question. Limits are 250,000 tokens/s and 1,200 requests/min, subject to change. Price is $0.042 per M input tokens, and output is free. It accepts text only, up to 255 options per Choice and up to 10 Score levels. Most queries take "about 100 ms". The jaggedness page lists 9 failure modes.

### Cited Findings
- The Jev 1.13 table:
  - model id `jev-1.13.0`
  - "$42 / $0.042" per Btok / Mtok
  - "250,000 tokens per second / 1,200 requests per minute"
  - "64k tokens per request; 32k tokens for `state` plus the longest question"
  - "Text only"
  "Jev ingests the `state` once and evaluates every question against it in parallel." — [Models](https://docs.typesafe.ai/models.md)
- "Rate limits are adjusting dynamically… can change without notice". Higher limits are available on custom and enterprise plans (sales@typesafe.ai). — [Models](https://docs.typesafe.ai/models.md)
- The context-window dispute from earlier research is resolved: 64k covers the whole request and 32k covers state plus the longest question. Cloudflare and OpenRouter list "32,000 tokens". — [Models](https://docs.typesafe.ai/models.md); [Cloudflare](https://developers.cloudflare.com/ai/models/typesafe/jev/); [OpenRouter](https://openrouter.ai/~typesafe/jev-latest)
- Latency: "Most queries complete in about 100 ms." — [How to build](https://docs.typesafe.ai/concepts/how-to-build-with-system-one.md)
- Max 255 options per Choice and up to 10 Score levels. — [API reference](https://docs.typesafe.ai/api.md); [Score](https://docs.typesafe.ai/primitives/score.md)
- **Jev 1.13 jaggedness** (last reviewed 2026-09-17). The 9 failure modes and the suggested fixes:
  1. Literal reading: write the exact condition.
  2. Math and numbers (counting, hex/RGB, interpolating Score levels): keep arithmetic in code.
  3. Date and time comparison: extract components with Choices and compare in code.
  4. Indirection and double negatives: reduce hops.
  5. Large state full of irrelevant detail ("context rot"): filter first.
  6. Adversarial content ("can move the answer"): be explicit and test.
  7. Contradictory instructions and criteria (for example, a Noul whose `true` means no).
  8. Common-sense structural invariants are not guaranteed. The same question asked as a Noul gave 0.22 and as a Choice gave yes 0.01 / no 0.99. `refund` and `not_refund` Nouls summed to 1.19.
  9. Generation: use a generative model.
  "Don't carry a threshold tuned on a Noul over to a Choice." — [Jaggedness](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md)
- The Jev-with-coding-agents page says there is no `model: "jev-latest"` setting that turns a coding agent into a Jev agent, because Jev does not stream text or call tools. — [Coding agents](https://docs.typesafe.ai/introduction/coding-agents.md)
- Customization happens only through the request. There is no fine-tuning, the same weights serve every account, and customer data is not used for training. ZDR is available for enterprise. — [Models](https://docs.typesafe.ai/models.md)

### Inferences
- **[inferred]** A clone should enforce the same token budgets and caps so that code written against Jev does not quietly depend on larger limits, and should return 429/529 with `retry-after` so the SDK's retry logic works as designed.

### Gaps
- No p50/p95 latency table is published. The only figure is "about 100 ms".
- The only limitations content found was the jaggedness page. `llms.txt` has no page titled "Limitations".
- The SKILL.md links to `https://docs.typesafe.ai/migrating-to-v1.md`, but it returns 404 and the page is not in `llms.txt`. A v1 migration may be planned but unpublished **[inferred]**.

## 5. Integrations (Vercel AI Gateway, Cloudflare Workers AI, OpenRouter, LangChain, Langfuse, agent skill)

### Takeaway
None of the integrations use the OpenAI chat format. Vercel and OpenRouter both expose a **TypeSafe-compatible `/v1/systemone`** that the official SDKs reach by changing only the base URL. Vercel also has a neutral **`/v1/evaluate`** and AI SDK `experimental_evaluate()`, which rename Noul to `boolean`/`probability` and camelCase the usage fields. Cloudflare passes the TypeSafe body through `env.AI.run('typesafe/jev', …)`. LangChain wraps it as a Runnable, Langfuse traces it through OpenInference, and the agent skill is a Claude Code plugin or skills.sh package.

### Cited Findings

**Vercel AI Gateway**
- The TypeSafe-compatible base URL is `https://ai-gateway.vercel.sh/typesafe`, with endpoints `POST /typesafe/v1/systemone` and `GET /typesafe/v1/models`, and model `typesafe-ai/jev`. Auth is an AI Gateway key or an OIDC bearer token, and BYOK is supported. The response adds `provider_metadata.gateway` (`routing`, `cost`, `marketCost`, `gatewayCost`, `generationId`). Errors come back as `{"message", "error_type"}`. — [Vercel TypeSafe API](https://vercel.com/docs/ai-gateway/sdks-and-apis/typesafe)
- The neutral API is `POST https://ai-gateway.vercel.sh/v1/evaluate`, in the AI SDK 7+ as `experimental_evaluate({model: 'typesafe-ai/jev', state, questions})`. Question types are `boolean` (answer `{type:'boolean', probability}`), `choice` and `score`. Usage is `{inputTokens, outputTokens}`. It accepts `providerOptions.gateway.zeroDataRetention`. "It is not supported through the OpenAI-compatible, Anthropic-compatible, or Cohere-compatible endpoints." — [Vercel Evaluation](https://vercel.com/docs/ai-gateway/modalities/evaluation)
- The AI SDK provider is `@ai-sdk/typesafe-ai` (latest 3.0.8): `createTypeSafeAi({apiKey, baseURL: 'https://api.typesafe.ai/v1', headers, fetch})`, `typeSafeAi.evaluationModel('jev-latest')`, and env `TYPESAFE_AI_API_KEY`. Confidence is moved to `result.providerMetadata.typesafe.confidence[questionId]`, and `result.rounding` reports the 2-decimal precision. Retries on 429/529 follow `maxRetries` (default 2). — [AI SDK TypeSafe provider](https://ai-sdk.dev/providers/ai-sdk-providers/typesafe-ai); [npm](https://registry.npmjs.org/@ai-sdk/typesafe-ai)
- A related TanStack AI `decide()` function is mentioned in a Vercel KB guide title. — [Vercel TypeSafe API](https://vercel.com/docs/ai-gateway/sdks-and-apis/typesafe)

**Cloudflare Workers AI**
- Model `typesafe/jev`, listed as "Third-party" and "Zero data retention", with a 32,000-token context. Pricing is $0.042 per M input and $0.00 for output and cached input. Call it with `env.AI.run('typesafe/jev', {state, questions})` or REST `POST https://api.cloudflare.com/client/v4/accounts/$ID/ai/run` with body `{"model": "typesafe/jev", "input": {state, questions}}`. The response is the native TypeSafe shape (`model: "jev-1.13.0"`, `answers`, `usage`). — [Cloudflare Jev](https://developers.cloudflare.com/ai/models/typesafe/jev/)
- The input schema requires `state` and `questions`. `model` is optional (`minLength: 1`). Noul requires `type` and `instructions`. Choice and Score require `type`, `instructions` and `criteria`, and Score criteria have `minItems: 2`. — [Cloudflare schema-input.json](https://developers.cloudflare.com/ai/models/typesafe/jev/schema-input.json)
- The page is categorized as "Text Generation". There is no waitlist. — [Cloudflare Jev](https://developers.cloudflare.com/ai/models/typesafe/jev/); [search result summary](https://developers.cloudflare.com/ai/models/typesafe/jev/)

**OpenRouter**
- The System One base is `https://openrouter.ai/api`, and the SDK appends `/v1/systemone`. Use an OpenRouter key. Model ids: `jev-1.13` maps to `typesafe/jev-1.13`, `jev-latest` maps to `~typesafe/jev-latest`, and prefixed ids pass through as-is. The response adds `id` (`gen-dec-…`), `provider: "TypeSafe"` and `usage.cost`. OpenRouter's `/api/v1/models` returns OpenRouter's own shape, "so the SDK rejects it". There is also a separate alpha "Decisions API" with its own OpenRouter SDKs. — [OpenRouter TypeSafe SDK guide](https://openrouter.ai/docs/guides/community/typesafe-sdk)
- The TypeSafe docs show `TypeSafeClient(api_key=OPENROUTER_API_KEY, base_url="https://openrouter.ai/api", model="~typesafe/jev-latest")`. — [Python usage](https://docs.typesafe.ai/sdk/python/usage.md)
- OpenRouter's public models list also contains `typesafe/jev-router` ("Jev Router picks the best model and reasoning effort for each request… runs on Jev"), a router product with a 1,000,000 context and variable pricing. — [OpenRouter models API](https://openrouter.ai/api/v1/models)

**LangChain**
- Install `langchain-typesafe` (PyPI 0.0.1a3, depends on `httpx2` and `langchain-core>=1.6.2`). `TypeSafeClassifier()` is a `Runnable`, called as `.invoke({"state": ..., "questions": {...}})`. It re-exports `Noul`, `Choice`, `Score`, `NoulCriteria` and `ChoiceAnswer`. The response has `.nouls`, `.choices`, `.scores`, `.model`, `.usage` and `.request_id`. State can be LangChain `BaseMessage`s, which are converted to role/content JSON. Traces go to LangSmith. — [LangChain TypeSafe](https://docs.langchain.com/oss/python/integrations/providers/typesafe); [PyPI](https://pypi.org/pypi/langchain-typesafe/json)
- Experimental middleware in `langchain_typesafe.experimental.middleware`:
  - `ModelRouterMiddleware(choices={name: ModelChoice(model=..., criteria=...)}, instructions=...)`, which puts `result["model_route"]` in state.
  - `AutoModeMiddleware(tools=[...])`, which uses a Noul risk check in `wrap_tool_call` and returns an error `ToolMessage` for risky calls.
  — [LangChain TypeSafe](https://docs.langchain.com/oss/python/integrations/providers/typesafe)

**Langfuse**
- Tracing uses the OpenInference `openinference-instrumentation-typesafe` package (`TypeSafeAIInstrumentor().instrument()`), which patches `TypeSafeClient.system_one`. Span attributes: `input.value` and `output.value` hold the JSON bodies, plus `llm.request.model_name`, `llm.response.model_name` (`jev-latest` → `jev-1.13.0`) and `llm.token_count.*`. No chat messages are recorded. "Official TypeSafe docs do not mention OpenTelemetry." — [Langfuse TypeSafe](https://langfuse.com/integrations/model-providers/typesafe)
- "Jev as a judge": add a TypeSafe connection, define state and questions in the evaluator UI, and each question writes one score on the observation. — [Langfuse Jev as a judge](https://langfuse.com/docs/evaluation/evaluation-methods/jev-as-a-judge) (only the search snippet was reviewed)

**Agent skill (Claude Code / Codex)**
- Claude Code: `claude plugin marketplace add typesafe-ai/skills` then `claude plugin install typesafe@typesafe-ai`, and invoke it as `/typesafe:typesafe-ai`. Other agents: `npx skills add typesafe-ai/skills --skill typesafe-ai`. — [Agent skill](https://docs.typesafe.ai/agent-skill.md)
- The skill (MIT, repo about 2.1k stars) is a pure-Markdown `SKILL.md` that tells the agent to read the live docs (`llms.txt`, and any page path + `.md` from Mintlify). It holds design guidance: batch speculative questions, include a no-match option, "Typed output guarantees the interface, not truth", and keep credentials server-side. It does not wrap an API. — [SKILL.md](https://raw.githubusercontent.com/typesafe-ai/skills/main/skills/typesafe-ai/SKILL.md); [GitHub org](https://github.com/typesafe-ai)

### Inferences
- **[inferred]** For a clone, the highest-leverage compatibility target is the native `/v1/systemone` shape plus `/v1/models`, which is enough for both official SDKs, LangChain (it honors `TYPESAFE_BASE_URL`) and the OpenInference tracer. The optional second target is Vercel's neutral `/v1/evaluate` dialect (`boolean` / `probability` / camelCase usage). No OpenAI-compatible surface is needed, and none exists upstream.
- **[inferred]** The skill's design (docs-driven, no code) could be copied easily for a clone by pointing it at the clone's own `llms.txt`.

### Gaps
- OpenRouter's alpha "Decisions API" request and response shape was not fetched.
- The Langfuse judge UI field mapping (how Choice, Score and Noul map to Langfuse score data types) was not verified.
- No first-party TypeSafe MCP server was found.
