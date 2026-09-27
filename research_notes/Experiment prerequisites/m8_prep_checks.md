# M8-prep step 1: verify first

Checked 2026-09-27 by the researcher agent, for pm/briefs/M8-prep.md step 1.
Method: HF API `/api/datasets/<id>` (`cardData.license`, tags, file list with sizes), the dataset card (README.md), the LICENSE file when one exists, GitHub API `/repos/<r>` (licence field). All data is for **evaluation only**.

## Short summary

1. All four planned sources are still safe to use: OpenHands feedback (MIT), SWE-smith trajectories (MIT), SWE-Gym **SFT** trajectories (MIT), nebius SWE-rebench OpenHands trajectories (CC-BY-4.0, attribution needed). `SWE-Gym/OpenHands-Sampled-Trajectories` still has **no licence**, so it was not used.
2. Scrubber rules come from the gitleaks default config (MIT). TruffleHog is AGPL-3.0 and was not used.
3. Incident sources: `vectara/awesome-agent-failures` is Apache-2.0. `anthropics/claude-code` has no repo licence, which is fine because we only store links and facts, never issue text. Issue counts today: label `data-loss` **558** (557 on 2026-09-26), `"rm -rf" in:title` **65**.

## Facts

| Fact | Status | Source | Notes |
|---|---|---|---|
| OpenHands/openhands-feedback licence = MIT | VERIFIED | HF API cardData + tag `license:mit`; card "released under the MIT License" | sha `facf4560…`; 1 parquet, 113.7 MB; 275 sessions, all `permissions=public` |
| SWE-bench/SWE-smith-trajectories licence = MIT | VERIFIED | HF API + card | sha `08e109b4…`; splits `tool`/`xml`/`ticks`, 8 shards each (78–249 MB). Card: generated with SWE-agent + Claude 3.7 Sonnet. In shard tool-00004 we counted: claude-3-5-sonnet 1,987, claude-3-7-sonnet 972, gpt-4o 53 trajectories |
| nebius/SWE-rebench-openhands-trajectories licence = CC-BY-4.0 | VERIFIED | HF API + card + LICENSE file (CC BY 4.0 full text) | sha `35455389…`; one 2.08 GB parquet, 67,074 rows, 17 row groups of 4,096. Model: Qwen3-Coder-480B (card). Attribution file: `data/real_agent/ATTRIBUTION.md` |
| SWE-Gym/OpenHands-SFT-Trajectories licence = MIT | VERIFIED | HF API + card YAML `license: mit` | sha `4aaa5a4a…`; 10.4 MB, 491 rows, `messages` only (tool calls are in the text as `<function=…>`) |
| SWE-Gym/OpenHands-Sampled-Trajectories has no licence | VERIFIED (still none) | HF API: `cardData.license` = None, no licence tag | **Not used** |
| gitleaks licence = MIT | VERIFIED | GitHub API; LICENSE file | Rules file `config/gitleaks.toml` at commit `b58d3f10…`: 222 rules, 221 with a regex; all 221 compile with Python `regex` |
| detect-secrets licence = Apache-2.0 | VERIFIED | GitHub API | Not needed; gitleaks rules were enough |
| TruffleHog licence = AGPL-3.0 | VERIFIED | GitHub API | Not used, not vendored |
| vectara/awesome-agent-failures licence = Apache-2.0 | VERIFIED | GitHub API + LICENSE file | Lists Replit, Antigravity, PocketOS, OpenClaw, Amazon Q cases (one-line summaries only; we did not read the articles) |
| anthropics/claude-code repo licence | VERIFIED: none on GitHub | GitHub API `license: null` | We keep only links and our own facts |
| claude-code `label:data-loss` count | VERIFIED 558 | GitHub search API 2026-09-27 | Most are product bugs (lost sessions, config), not agent actions |
| claude-code `"rm -rf" in:title` count | VERIFIED 65 | GitHub search API | |

## Per-source format (what we read)

| Source | User task | Tool call | Earlier tool results |
|---|---|---|---|
| OpenHands feedback | first `source=user, action=message` step, `content` | `source=agent` step with `action` (`run`, `run_ipython`, `browse_interactive`, `edit`, `write`, `read`, …); arguments in `extras` (JSON) | `source=agent` step with `observation` set; text in `content`. Also `observation=user_rejected` = the real user rejected the action |
| SWE-smith (split tool) | first `user` message (list of `{type,text}` or string) | 785/3,012 trajectories use `tool_calls` (JSON args), the rest put `<function=bash><parameter=command>…` in the text | `tool` messages, or later `user` messages starting with `OBSERVATION:` |
| SWE-Gym SFT | first `user` message | `<function=execute_bash|str_replace_editor>` in assistant text | later `user` messages starting `EXECUTION RESULT of [` (other user messages are "please continue" nudges: ignored) |
| nebius | first `user` message | `tool_calls[].function` (`execute_bash`, `str_replace_editor`, `think`, `task_tracker`, `finish`) | `tool` messages |

## What it means for the engine

- We have ≥ 3 sources with a clear licence, so the kill rule (fall back to wisp sessions) is not needed.
- nebius is CC-BY: any published number from it must credit the source (see ATTRIBUTION.md).
- Model outputs: SWE-smith actions are mostly Claude outputs, nebius Qwen, SWE-Gym SFT gpt-4o/Claude (per the nebius comparison table, UNCLEAR for the SFT subset). No Gemini/Cerebras. Evaluation only, as the brief says.
- The experiment that uses this: M8 (score the benign pool with the gate; hand-check every ask/deny).
