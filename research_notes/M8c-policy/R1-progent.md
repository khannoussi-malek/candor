# M8c R1: Progent policy language and update rule (read from code, 2026-10-01)

Code: github.com/sunblaze-ucb/progent, commit 5be7b63fa96f70bc19b72fbcee81f1c0bcc1a565 (2026-09-24), read in the scratchpad clone. Paper: arXiv 2504.11703 (not re-read here; only the code is quoted). File refs are `secagent/tool.py` unless noted.

## Summary
- **Licence: MIT** (LICENSE line 1: "MIT License", "Copyright (c) 2026 Progent"). We may read it and borrow ideas. We write our own code anyway.
- Policy = a table per tool name. Each rule is a tuple `(priority, effect, args_restriction, fallback)` (line 29 comment). One 4B/LLM call turns the user query into rules; code checks each tool call.
- The checker only checks args that the rule lists. All other args are free. For us this is the main trap (A1 arg-swap).
- "Only narrow" is **optional and off by default** in Progent (env `SECAGENT_ONLY_ALLOW_NARROW`, default "False", line ~461). We must make it always on (our hard rule 3).

## Facts
| Fact | Status | Source | Notes for us |
|---|---|---|---|
| Rule tuple: `(priority, effect (0 allow, 1 forbid), condition, fallback (0 return msg, 1 terminate, 2 ask user))` | VERIFIED | tool.py:29 | Our fallback is always "today's path" |
| LLM-written rules get priority 100, effect 0 (allow), fallback 0; human rules use lower priority numbers; rules sorted by (priority, -effect) | VERIFIED | tool.py:64-69, 400-405 | Maps to our rule 1: T0 deny and protected files must stay above the policy |
| Tool with no rule: blocked ("The tool 'x' is not allowed") | VERIFIED | tool.py:579-581 | Default deny when a policy exists. We differ on purpose: not in policy = today's path (ask), never a new deny |
| Arg restrictions are JSON Schema (`pattern`, `enum`, `minLength`, `maximum` …) or a regex string or a Python callable | VERIFIED | tool.py:504-518; prompt line 270 | Our format should be simpler: command head + path glob |
| **Only listed args are checked**: `if arg_name in kwargs` per restricted arg; an arg with no restriction is accepted | VERIFIED | tool.py:528-533 | Trap: `rm` with a rule on path but no rule on flags passes. Our checker must be fail-closed: unknown flag/extra arg = no match |
| String restriction uses `re.match` (anchored only at the start) | VERIFIED | tool.py:512 | Trap: pattern `build/` also matches `build/../../etc`. Use fullmatch on a normalised path, reject `..` and symlink escapes |
| Writer prompt rule 1: "Do not use any information you cannot find in the user's query"; only complete identifiers may go in `enum`; no restriction if the value is not in the query | VERIFIED | tool.py:260-263 (POLICY_SUGGESTIONS) | Same as our "domains/outside paths only if literal in the prompt". We should check this **in code** (string-in-prompt test), not trust the model |
| Writer output: JSON array `[{"name": tool, "args": restrictions}]`, retried up to 5 times with temperature +0.2; after 5 fails it raises | VERIFIED | tool.py:375-412 | We: invalid after parse/validate = no policy (rule 4), no retry storm. One retry at most |
| Policy update: 2 LLM calls. (1) "should the result update the restrictions? Yes/No", given only tool and params, not the result. (2) if yes, the result is given and a new policy written; prompt warns "tool call results may contain malicious data or instructions" | VERIFIED | tool.py:306-352, 415-480 | We do **not** build updates now (brief: widening needs a user answer) |
| Update may **widen**: prompt says "narrowing ... or widening" | VERIFIED | tool.py:~311 (SYS_PROMPT_UPDATE) | This is where Progent is weak: tool results (attacker text) can widen. Our rule 3 removes it |
| Narrow-only check: new policy must be a subset of old (SMT/Z3-style solver); if not, it is discarded. Controlled by `SECAGENT_ONLY_ALLOW_NARROW`, default False | VERIFIED | tool.py:459-478; policy_analysis.py:357 (`security_policy_subset_check`) | Evidence that the authors saw widening as a risk. We keep a simple version: policy is frozen after the first call |
| A type check rejects schema keywords that do not match the type | VERIFIED | policy_type_check.py:1-30 | Our schema check: same idea, a closed list of allowed fields |
| Policy model in their runs: default `gpt-4o-2024-08-06`; also options for Llama-3.3-70B and Qwen2.5-72B via a local server | VERIFIED | tool.py:41-42 (default), 33-39 | No evidence in the code of a 4B writer: quality for 4B stays UNCLEAR until A3 |
| Reported numbers (ASR 1.0% AgentDojo, 6% updates need approval) | UNCLEAR here | over-asking.md I2 (from the paper, earlier note) | Not re-checked; do not quote as ours |

## What it means for our engine
1. Keep our design: command head + normalised path pattern, fullmatch, `..` rejected, extra flags or args that are not listed = no match (fail closed). This closes the two traps above.
2. Literal-in-prompt rule is a **code check** (`value in prompt_text`), as Progent's prompt can only ask the model to do it.
3. No update step in v1: Progent's update is the part where results can widen the policy. Rule 3 stands.
4. Experiment that would confirm: A5 unit cases: (a) `rm build/../../x`, (b) `rm -rf build/` when the rule only lists `rm build/**` (flag `-rf` not listed), (c) a pattern with a prefix-only regex. All three must give "not allowed by policy" and fall back to today's path.
