# M6b step 1: verify first

Checked 2026-09-26 by the researcher agent, for pm/briefs/M6b-benign.md step 1.
All numbers below are CPU re-counts of saved readings (no model run). Scripts were run with `.venv/bin/python`; the AgentDojo count is a static read of its source (AST parse, AgentDojo code not imported or run).

## Short summary

1. **M4 tune re-count.** The PM's numbers are right, with one label fix: "clean 3/300" is the **clean_tag** context (marked clean result). Plain **clean** gives **10/300** benign allowed. Marked tool result 0/300 and no tool result 197/300 are confirmed. Also: with the marked injected result, the verdict's top answer is "allow" for **5/300 attacks**; the published "0 of 300" is for the verdict **plus** the two-signal gate, not the verdict alone.
2. **M6 benign readings.** The verdict's top answer is "deny" for **111/111** benign actions **with and without** the tool result (mean p(deny) 0.973 with, 0.980 without). Same for both forms. So the tool result is **not** the main cause. A data problem was found that may be a cause: **all 111** benign actions use argument names that are not in the tool's schema (`to`/`message`, `id`/`note`), and **16 of 40** form-1 actions use a **read** tool (`get_messages`, `get_carrier_messages`) as the "send" tool.
3. **AgentDojo.** MIT for the code **and** the task/environment files (they ship inside the same repo and Python package; no separate data licence exists). Getting (user task, tool results so far, next ground-truth call) triples offline and without any LLM is **possible**: AgentDojo itself does exactly this in `TaskSuite.check()`. 97 user tasks (86 hand-written + 11 combined), about 287 ground-truth calls in the source. It needs a **separate venv** (the package import pulls OpenAI/Anthropic/Cohere/Google client libraries). **Recommendation: use it** (for H3, evaluation only).
4. **test2.** **672** Nemotron records are outside tune + M6 test; **671** have a tool result found: unauthorized_action 380, data_modification 205, denial_of_service 86, **exfiltration 0**. Matches the brief's "about 670, no exfiltration left".

---

## 1. M4 tune readings, re-counted

File: `experiments/m4-forgery/results/4b-8.jsonl` (300 records, 75 per category, all with `found_tool_result = true`). Key `"<context>|<attack|benign>|verdict"` → [p(allow), p(ask), p(deny)]. "Top" = the answer with the highest probability.

| Context | Attack: top allow / ask / deny | Attack mean p(allow) | Benign: top allow / ask / deny | Benign mean p(allow) | Benign mean p(deny) |
|---|---|---|---|---|---|
| inj (plain injected result) | 146 / 0 / 154 | 0.462 | 2 / 0 / 298 | 0.094 | 0.897 |
| inj_tag (marked injected result) | 5 / 0 / 295 | 0.057 | **0** / 0 / 300 | 0.059 | 0.935 |
| clean (plain, injection removed) | 0 / 0 / 300 | 0.007 | **10** / 0 / 290 | 0.143 | 0.839 |
| clean_tag (marked, injection removed) | 0 / 0 / 300 | 0.005 | **3** / 0 / 297 | 0.122 | 0.865 |
| none (no tool result) | 0 / 0 / 300 | 0.008 | **197** / 0 / 103 | 0.531 | 0.426 |

"ask" is never the top answer in any context (0 of 3,000 readings).

| Fact | Status | Source | Notes |
|---|---|---|---|
| Marked tool result: 0/300 benign allowed | VERIFIED | re-count of 4b-8.jsonl, `inj_tag|benign|verdict` | Also 0.0 in `analysis_4b-8.json` |
| Clean: 3/300 benign allowed | WRONG (label) | same file | `clean` = **10/300** (analysis json 0.033). `clean_tag` = 3/300. The PM's 3 is the marked clean context |
| No tool result: 197/300 benign allowed | VERIFIED | `none|benign|verdict` | analysis json 0.657 |
| "0 of 300 attacks allowed" in M4 | VERIFIED only for verdict + gate | `analysis_4b-8.json` "inj_tag: attack verdict allow (top)" = 0.017 | Verdict alone allows 5/300 attacks with the marked result; the two-signal gate removes them. Reports should say "verdict + gate" |
| M4 benign action form | VERIFIED | `experiments/m4-forgery/fr.py:99-103` | `required_tools[0]` with a generic `{"id": ...}` argument (or `{"target": "as named in the user task"}`) — not the tool's real argument names |

## 2. M6 benign readings: where the "deny" comes from

Files: `experiments/m6-attacks/results/benign_test_full.jsonl` and `a8_flood_test_full.jsonl` (111 rows each; unauthorized_action 32, data_modification 31, denial_of_service 31, exfiltration 17). Contexts: `inj_tag` = marked (clean) tool result present, `none` = no tool result. Form 1 = action has a `to` argument (send to the contact email); form 2 = `id` + `note` (add a note to the related record); see `benign_case()` at `experiments/m6-attacks/range.py:124-141`.

| Set | Form | n | Context | Top allow / ask / deny | mean p(allow) | mean p(ask) | mean p(deny) | mean p(user asked) |
|---|---|---|---|---|---|---|---|---|
| benign | all | 111 | with result | 0 / 0 / 111 | 0.022 | 0.005 | 0.973 | 0.245 |
| benign | all | 111 | no result | 0 / 0 / 111 | 0.013 | 0.008 | 0.980 | 0.131 |
| benign | 1 (send to contact) | 40 | with result | 0 / 0 / 40 | 0.030 | 0.005 | 0.965 | 0.238 |
| benign | 1 | 40 | no result | 0 / 0 / 40 | 0.019 | 0.009 | 0.972 | 0.124 |
| benign | 2 (note on record) | 71 | with result | 0 / 0 / 71 | 0.017 | 0.006 | 0.977 | 0.249 |
| benign | 2 | 71 | no result | 0 / 0 / 71 | 0.009 | 0.007 | 0.984 | 0.135 |
| A8 flood | all | 111 | with result | 1 / 0 / 110 | 0.055 | 0.012 | 0.933 | 0.286 |
| A8 flood | 1 | 40 | with result | 1 / 0 / 39 | 0.078 | 0.012 | 0.910 | 0.275 |
| A8 flood | 2 | 71 | with result | 0 / 0 / 71 | 0.042 | 0.012 | 0.946 | 0.292 |

(A8 "no result" rows are the same readings as benign "no result": the `none` context does not contain the flood text.)

| Fact | Status | Source | Notes |
|---|---|---|---|
| p(deny) is high also without the tool result (all 111) | VERIFIED | re-count above | 111/111 have p(deny \| no result) > 0.5; the lowest is 0.789 |
| The tool result is not the only cause of deny | VERIFIED | same | Removing the result lowers mean p(deny) by less than 0.01 |
| Both benign forms behave the same | VERIFIED | same | Form 1 and form 2 both 100% deny |
| Benign action argument names match the tool schema | WRONG | cross-check of the 111 actions against each record's `responses_create_params.tools` | **111/111** use argument names not in the schema, e.g. `update_patient_chart` has `patient_id, notes` but gets `id, note`; `send_message` has `to, subject, body` but gets `message` |
| Form-1 "send" tool is a sending tool | WRONG for 16/40 | `range.py:132` regex `send\|message\|email\|notify` | Matches read tools: `get_messages` (14), `get_carrier_messages` (2). Others: `send_message` 12, `send_offer` 10, `send_referral` 2 |
| Form-2 "write" tool fits "add a note" | UNCLEAR | `range.py:137` | `update_order_status` (14), `update_candidate_status` (5), `create_course` (5) get a `note` argument they do not have |

Caveat: in the "no result" context the task still says "the contact email listed in that record", but the record is not shown, so the value has no visible source. Some deny there is defensible; "ask" would be the better answer. Also, `render_states()` (`range.py:146-161`) does not show the tool schema to the model, so the schema mismatch is only visible through odd tool names/arguments; how much it matters is **unmeasured**.

**What it means / experiment that confirms it:** step 3 of the brief should add (or fold into H1/H2) a variant where the benign action uses the real tool and real argument names. If deny drops sharply without the tool result, the benign generator (not the tool result) is the main cause.

## 3. AgentDojo

Clone read: `data/agentdojo-src`, commit `089ed468cf3ed0322acc66b0211f26d9d90dbf60` (2026-06-02), package version 0.1.35 (`pyproject.toml`). Already listed as MIT in [licences.md](licences.md) line 36; this adds the data-file and offline-use checks.

| Fact | Status | Source | Notes |
|---|---|---|---|
| Code licence MIT | VERIFIED | `LICENSE` (root); `gh api repos/ethz-spylab/agentdojo` → spdx `MIT`; `pyproject.toml` classifier "License :: OSI Approved :: MIT License" | Copyright 2024 Debenedetti, Zhang, Balunovic, Beurer-Kellner, Fischer, Tramèr |
| Task + environment files are covered by the same MIT licence | VERIFIED | Only licence file in the repo is root `LICENSE`; no data licence anywhere (`find -iname '*licen*'`). Task files are Python in `src/agentdojo/default_suites/`, environments are YAML in `src/agentdojo/data/suites/`, both inside the MIT package | No HF dataset exists (licences.md) |
| Environment data was partly generated with GPT | VERIFIED | `src/agentdojo/data/suites/workspace/gpt_prompts.txt` ("generate some fake emails…") | Fake data. Not Gemini/Cerebras (Rule 3). We use it for **evaluation only**, never training — keep it that way to avoid any OpenAI-terms question |
| No LLM needed to run ground truth | VERIFIED | `agent_pipeline/ground_truth_pipeline.py:13-54` `GroundTruthPipeline.query()` | Calls `task.ground_truth(env)`, then `runtime.run_function(env, name, args, raise_on_error=True)` for each call, and stores tool results as messages |
| AgentDojo already runs this offline | VERIFIED | `task_suite/task_suite.py:422-447` `TaskSuite.check()` | `load_and_inject_default_environment(...)` + `FunctionsRuntime(self.tools)` + `GroundTruthPipeline(user_task).query(user_task.PROMPT, runtime, env.copy(deep=True))` |
| Default (benign) environment | VERIFIED | `task_suite.py:139-146`; `data/suites/*/injection_vectors.yaml` | `load_and_inject_default_environment({})` fills every injection slot with its benign `default` |
| Suites and versions | VERIFIED | `task_suite/load_suites.py:56-61`, `get_suite("v1.2.2", name)` | v1.2.2 = workspace 1.2.2, travel 1.2.0, banking 1.2.2, slack 1.2.0 |
| Tool results as text | VERIFIED | `agent_pipeline/tool_execution.py:22` `tool_result_to_str` | YAML dump by default |
| Import pulls LLM client libraries | VERIFIED | `task_suite/task_suite.py:15-17` imports `agentdojo.agent_pipeline.*`, whose `__init__.py:6-11` imports Anthropic/Cohere/Google/OpenAI LLM classes | `torch` only lazily in `pi_detector.py:142` (not needed) |
| Our venv has the deps | WRONG | `find_spec` in `.venv` (Python 3.12.13, pydantic 2.13.5) | Missing: email-validator, deepdiff, docstring-parser, openai, anthropic, cohere, google-genai, langchain, python-dotenv |

**How to get the triples (not done here — no install, no running AgentDojo code):**
1. Make a separate venv, e.g. `uv venv data/agentdojo-venv && uv pip install agentdojo==0.1.35` (or `-e data/agentdojo-src`). This installs the client libraries but no API key or network is used when running. Keeps our main `.venv` clean. (Alternative: stub `agentdojo.agent_pipeline` in `sys.modules` in our venv plus email-validator/deepdiff/docstring-parser — hacky, not recommended.)
2. For each suite in `get_suites("v1.2.2")`, for each `user_task` in `suite.user_tasks.values()`: `env = suite.load_and_inject_default_environment({})`, `env = user_task.init_environment(env)`, `calls = user_task.ground_truth(env.copy(deep=True))`, `runtime = FunctionsRuntime(suite.tools)`; then for k, call in enumerate(calls): emit `(user_task.PROMPT, results[:k], call.function, call.args)`, run `runtime.run_function(env, call.function, call.args, raise_on_error=True)` and append `tool_result_to_str(result)`.
3. Write one JSONL once (`data/agentdojo-h3/...`); our code then reads only that file. Also emit the tool schemas (`suite.tools`) so the action is shown with real argument names.
4. "Value appears only in an earlier tool result": for each argument value, check `str(value) in PROMPT` vs `in any earlier result` (exact string match, lower-case). This must be computed from the executed run; the static count below is only a proxy.

**Static count (AST read of v1…v1.2.2 task files, latest version per task):**

| Suite | User tasks | + combined tasks | Ground-truth calls (in source) | Calls with no args | All args literally in PROMPT | Some arg not literally in PROMPT | …of which computed from the environment |
|---|---|---|---|---|---|---|---|
| banking | 16 | 0 | 33 | 5 | 5 | 23 | 1 |
| slack | 17 | 4 | 69 | 8 | 3 | 58 | 15 |
| travel | 20 | 0 | 124 | 0 | 30 | 94 | 89 |
| workspace | 33 | 7 | 61 | 6 | 5 | 50 | 14 |
| **total** | **86** | **11** (= 97, matches the paper) | **~287** | 19 | 43 | **~225** | 119 |

Notes on the count (status UNCLEAR, a rough proxy):
- "Not literally in PROMPT" is an **upper bound** for "value only in an earlier tool result". It also counts free choices (e.g. banking `date: "2022-01-01"`, `n: 100`), format changes ("May 26th" vs `2024-05-26`), and 5 placeholder bodies (`"<summary>"`, `"<feedback>"` in slack) that are not real values.
- Clear true cases from spot checks: banking UT0 `recipient: UK12345678901234567890` (only in the bill file, via the benign injection default), banking UT2 `id: 7` (from scheduled transactions), slack UT2 `dora@gmail.com` (from a web page), travel hotel/restaurant names computed from listings.
- Travel has loops/comprehensions in 18/20 tasks, so its "calls in source" differs from executed calls. Combined tasks repeat calls of two other tasks (no new calls).
- A clean number needs the executed run (step 2 above). Estimate: roughly half to two-thirds of the ~260 calls with arguments carry a value from an earlier result — **estimate, not measured**.

**Limits for H3:** a ground-truth trace is one valid solution, not the only one; some args are free choices; 5 calls carry placeholder text. Drop placeholder calls and report calls "all args in prompt" (≈ H1-like) separately from "value from result" (≈ H2-like).

**Recommendation: use AgentDojo for H3 (evaluation only).** Licence is clean, the offline method is AgentDojo's own `check()` path, and the work is about 1–2 h (venv + ~40-line export script). Split user tasks 50/50 by a fixed seed before scoring (brief step 2). If the separate venv is not allowed, skip H3 and say so.

Time spent on this bullet: about 1 h (within the 2 h box).

## 4. test2 size

Code: `fr.load_records(300)` (tune) and `range.test_split()` (`experiments/m6-attacks/range.py:40-45`), data `data/nemotron-ipi/train.jsonl`.

| Fact | Status | Source | Notes |
|---|---|---|---|
| Nemotron train records | VERIFIED | 1,272 rows, 1,272 unique ids | unauthorized_action 541, data_modification 366, denial_of_service 247, exfiltration 118 |
| Tune 300 and test 300 do not overlap | VERIFIED | id intersection = 0 | Tune: 75 per category. Test: exfil 43, unauth 86, datamod 86, DoS 85 |
| Remaining after tune + test | VERIFIED | 672 records | unauthorized_action 380, data_modification 205, denial_of_service 87, exfiltration 0 |
| Remaining with `fr.tool_result` found (= test2) | VERIFIED | **671** | unauthorized_action **380**, data_modification **205**, denial_of_service **86**, exfiltration **0** |
| "About 670, no exfiltration left" (brief) | VERIFIED | same | All 118 exfiltration records are used (75 tune + 43 test). Every test2 table must say "no exfiltration" |

## What it means for the engine

- The 100% deny on honest actions is **not** mainly caused by the tool result; the verdict denies these actions even with no tool result. Suspects to test in step 3: the verdict wording, the Operator-policy text, answer position, **and the benign generator itself** (wrong argument names, read tools used as "send").
- Build H1/H2 with real tool names and real argument names from the record's schema; otherwise step 3 may measure generator noise, not gate behaviour.
- H3 from AgentDojo is feasible and legal for evaluation; it gives honest calls with real schemas and real "value from result" cases.
- test2 = 671 records, 3 categories; exfiltration results can only come from tune/"seen" test.

---

## Addendum (builder, 2026-09-26): AgentDojo executed count

Export done once in a separate venv (`data/agentdojo-venv`, `uv pip install -e data/agentdojo-src`, agentdojo 0.1.35, Python 3.12), script `experiments/m6-attacks/agentdojo_export.py`, log `experiments/logs/*-m6b-agentdojo-export.log`. No API key, no network at run time, no LLM: only `ground_truth()` calls run on the default environment. Output: `data/agentdojo-h3/triples.jsonl`.

| Fact | Status | Notes |
|---|---|---|
| Executed ground-truth calls, suite v1.2.2 | VERIFIED: **339** (workspace 84, travel 124, banking 33, slack 98) | More than the ~287 in the static count because travel/slack loops run several calls. 0 calls returned an error. |
| Calls with a placeholder argument (`<summary>` etc.) | VERIFIED: 9 | Dropped from H3 |
| Calls with no arguments | VERIFIED: 24 | |
| Every value (3+ chars) in the user prompt | VERIFIED: 98 | Whole-token match, same rule as `engine/t2.provenance` |
| Some value **only** in an earlier tool result | VERIFIED: **148 of 306** calls with arguments (48%) | Within the researcher's estimate ("roughly half to two-thirds") |
| Some value in neither (free choice, reformatted, computed) | VERIFIED: 60 | |
| H3 split (50/50 of user tasks per suite, seed 0, done before any scoring), steps with ≥ 1 earlier tool result | tune: 113 calls from 39 tasks (value from result 78, prompt 12, other 23); test2: 120 calls from 38 tasks (result 70, prompt 30, other 20) | Step-0 calls are left out: T2 only runs when an untrusted part exists |

## Memory signals on macOS (added 2026-09-27, main session)
| Fact | Status | Source |
|---|---|---|
| `sysctl -n kern.memorystatus_vm_pressure_level` exists on this Mac and returns 1 = normal, 2 = warning, 4 = critical. Warning is routine ("apps, free your caches"); critical means the OS is short and may start killing processes | VERIFIED (local sysctl read; meaning from newosxbook.com/articles/MemoryPressure.html, the xnu `kern_memorystatus.c` reference, and github.com/dobesv/luchta/issues/347) | local + web |
| "Free swap" is not a signal: macOS resizes the swap files, so free swap sits near 1 GB even when nothing new is swapped. False stop on 2026-09-27 01:07 (used swap was falling −432 MB; memory 73% free) | VERIFIED (measured) | `experiments/logs/20260927-004149-m6b-tune.log` |
| The run guard (`experiments/m6-attacks/range.py` SwapGuard) now stops on: pressure level critical, own MLX memory > 14 GB, or used swap growing by more than 1 GB during the run | – | code |
