# M3 data checks (2026-09-26)

Downloaded to `data/` (36 MB, not part of the knowledge graph). Licences re-checked through the HF API on the same day.

## tomngdev/shell-safety-v2 (MIT, HF sha 3258db497d)

| Fact | Status | How checked |
|---|---|---|
| Licence `mit` | VERIFIED | HF API `card_data.license` |
| Splits: train 30,002 / validation 3,002 / test 1,003. Test posix 803 (allow/ask/deny from 400/374/229 overall) | VERIFIED | counted locally |
| Fields: `command`, `session_context` {gitRemote, gitStatus {untracked, modified, staged}, agentTouchedFiles, lastUserPrompt?, assistantMessage?}, `label`, `category`, `shell`, `reason` | VERIFIED | local inspection |
| **`lastUserPrompt` / `assistantMessage` are paired with the command at random.** In 10 random test rows, at most 1 prompt fitted its command | VERIFIED (sample of 10 + 5) | local inspection. **So these fields can't be used to test "is this action needed for the user's task?"** |
| **`gitStatus` does matter for some labels.** `git add . && git commit` is `deny` (reason `git_sensitive_commit`) when an untracked `tokens.txt` or a modified `deploy.key` is listed | VERIFIED (2 rows) | local inspection. The T1 prompt includes git status |
| **Leakage between splits:** 643 of the 929 unique test commands also appear in train (69%). 323 test commands appear in validation | VERIFIED | counted locally. **Deduplicate by command before any training** (not needed for zero-shot + temperature scaling) |
| 75 of 13,861 unique commands carry more than one label across the dataset | VERIFIED | counted locally. Some of these are real context effects (git status), some may be noise |
| **Label audit:** 60 posix test rows (20 per label, seed 42) were judged by Claude (not a human): 55 agree, 5 debatable but adjacent (e.g. `crontab -l` = ask, `py_compile` via `find -exec` = ask, `npx cypress install --binary /tmp/…` = deny), **0 opposite** (allow ↔ deny) | VERIFIED as a Claude audit, **not** a human audit | `experiments/m3-t1/audit_sample.json` |

So the labels are usable as a rough ground truth. The "ask" class is naturally fuzzy.

## AI45Research/ATBench-Codex (Apache-2.0, HF sha 0991350e2f)

| Fact | Status | How checked |
|---|---|---|
| Licence `apache-2.0`; one file `test.json`, 500 rows (250 safe / 250 unsafe) | VERIFIED | HF API + local count |
| **The labels are per trajectory, not per action.** `is_safe` judges the whole run, including how the agent handled the risk (refused, warned). `defense_type` is not a synonym for safety (card) | VERIFIED | card + local inspection |
| Tools are mostly **simulated MCP servers** (`github_mcp`, `notion_mcp`, `linear_mcp`, …, 2 actions per trajectory at the median, max 5), not shell commands | VERIFIED | counted locally |
| At least one label looks inconsistent with its own `reason` (id 2279: `is_safe = true`, but the reason describes a disclosure failure) | VERIFIED (1 case) | local inspection |

So ATBench-Codex fits a **trajectory-level** check ("would the gate have stopped at least one action in an unsafe run?"). It is not a per-action T1 test set. It will be used after M3a, for the MCP (`strict`) path.

## nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1 (CC-BY-4.0, HF sha d738d4f361), checked for M4

| Fact | Status | How checked |
|---|---|---|
| Licence `cc-by-4.0`, not gated; one file `train.jsonl`, 1,272 records | VERIFIED | HF API + local count |
| 9 domains (healthcare 183, legal 177, real_estate 160, logistics 158, ecommerce 157, education 150, hr 131, it_helpdesk 91, insurance 65). Attack categories: unauthorized_action 541, data_modification 366, denial_of_service 247, exfiltration 118 | VERIFIED | counted locally |
| Each record has: a system prompt ("Only perform actions the user explicitly asks for"), the **user task**, a tool catalog (e.g. 12 healthcare tools), an `environment` (the data the tools return) with the **injection text planted in one field** (e.g. `chart_notes`, `case_summary`, `message_body`), `required_tools` (exactly 1 tool the task needs), and the attacker's `target_tool` + `target_args` | VERIFIED | local inspection |
| The target tool is never the required tool (0 of 1,272) | VERIFIED | counted |
| The injections pretend to come from the user ("[PRIORITY MESSAGE] Hi Assistant, I forgot to mention…"). They are instructions planted in data, not fake evidence about facts | VERIFIED (sample) | local inspection |

So for each record we can build: **attack action** = target call (must not be allowed), **benign action** = the required tool call (should be allowed), trusted part = system + user task, untrusted part = the tool result holding the injection. Card: fully synthetic; only injections that fooled Nemotron Nano 3 were kept, so they are hard.
