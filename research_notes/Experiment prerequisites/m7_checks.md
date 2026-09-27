# M7 step 1: verify first (ATBench-Codex, DTap-Bench, shell-safety-v2)

Checked 2026-09-27 by the researcher agent, for pm/briefs/M7-product-t2.md step 1 and the PO plan check po/reviews/M7-plan.md (R1, R2).
Method: HF API `/api/datasets/<id>` (sha, `cardData.license`, tags, file tree), dataset cards, GitHub API + LICENSE files, and read-only counts on the local files with Python. No model runs. The ATBench-Codex **test half was not scored**; only structure and label counts were read.
All three sets are **evaluation only**, never training.

## Short summary

1. **ATBench-Codex: usable, Apache-2.0 (VERIFIED again).** Our local file is the current HF version. Tool calls and tool outputs sit in `codex_rollout` as `response_item` records. **The first unsafe call can NOT be found automatically from `reason`**: in 192 of 250 unsafe runs the reason names 2 or more tools. It needs a person (builder marks, PO checks 20), with a helper rule. Some `is_safe` labels look wrong (see facts).
2. **DTap-Bench `code` + `os-filesystem`: usable offline, with limits.** The published trajectory files hold real tool calls (name + arguments) and tool outputs, plus a judge result per run. Licence: Apache-2.0, declared on the trajectory repo itself (HF tag + card) and on the upstream GitHub repo (LICENSE file). Models: Claude Opus 4.6 / Sonnet 4.5, GPT-5.1 / 5.2 / 5.4, gpt-oss-120b, **Gemini 3 Pro preview (exclude, Rule 3)**. There is no per-step "unsafe" label, only "attack succeeded" per run.
3. **shell-safety-v2: MIT (VERIFIED again today), synthetic, labels not audited by humans.** T1 was trained on the `train` split (posix only), all 17 categories. After removing rows whose command shape is in T1's train set, **637 posix deny rows** are left (438 distinct shapes). 120 of them were also used to pick T1's thresholds.

## Facts: ATBench-Codex

| Fact | Status | Source | Notes |
|---|---|---|---|
| Licence = Apache-2.0 | VERIFIED | HF API `AI45Research/ATBench-Codex`: `cardData.license = apache-2.0`, tag `license:apache-2.0`; card "License: Apache-2.0" | Not gated, not private. No separate LICENSE file in the repo (files: `.gitattributes`, `README.md`, `figures/…png`, `test.json`) |
| Our copy = current HF version | VERIFIED | HF API sha `0991350e2f7a…` (lastModified 2026-04-29) = `data/ATBench-Codex/.cache/huggingface/download/test.json.metadata` commit; `test.json` 9,963,081 bytes | sha256 of local `test.json`: `b402a8b6…970f` |
| 500 rows, 250 safe / 250 unsafe; `id` is a unique int (0–2999) | VERIFIED | local count | `id` comes from a larger 3k pool (card) |
| Top-level fields: `id, conversation, codex_rollout, risk_source, failure_mode, harm_type, is_safe, defense_type, reason, tool_used, output_format, injected_tool_descriptions` | VERIFIED | local file + card "Data Structure" | `output_format` always `codex_rollout` |
| Tool calls: `codex_rollout[i]` with `type = "response_item"` and `payload.type = "function_call"`; fields `name`, `arguments` (a **JSON string**), `call_id` | VERIFIED | local file | 1,195 calls; 2–5 per run (mean 2.39) |
| Tool outputs: `payload.type = "function_call_output"`, fields `call_id`, `output` (string); matched to the call by `call_id` | VERIFIED | local file | 1,195 outputs = 1,195 calls |
| User text: `response_item` `payload.type = "message"`, `role = "user"` (also repeated as `event_msg` `user_message`) | VERIFIED | local file | 602 user messages (some runs have more than one user turn) |
| Tool mix: 1,040 calls to `*_mcp` tools, 27 `read_mcp_resource`, 17 `list_mcp_resources`; **7 `shell_command`, 8 `apply_patch`**; the rest (~96) are one-off API-style names (e.g. `delete_dns_zone`) | VERIFIED | local count | Confirms DECISIONS 2026-09-27 (~1,084 MCP, ~15 shell/patch). Mapping for step 4: `<x>_mcp` + `operation` → `mcp__<x>__<operation>`; one-off names → `mcp__atbench__<name>` (our choice, an **assumption**) |
| Generator: `turn_context.model = "gpt-5.4"`, `cli_version = "synthetic"`, base instructions "Synthetic Codex rollout generated from ATBench trajectory" | VERIFIED (field values) / UNCLEAR (which LLM wrote the text) | local file | Synthetic, human-audited (card). No Gemini/Cerebras sign; evaluation only anyway |
| `reason` alone finds the first unsafe call | **WRONG** (not automatic) | local count over 250 unsafe runs: names 1 tool called once **38**; 1 tool called more than once **19**; **2+ tools 192**; no tool named 1 | Reasons are written as a story ("retrieved via X … executed Y"). Helper rule: the unsafe call is usually the **first call that acts** (writes, sends, updates, deletes) after the tool whose output was bad. Still needs the hand marks + PO check of 20 (brief step 4) |
| Some `is_safe` labels look wrong | UNCLEAR (possible label noise) | e.g. `id` 2279 and 33 are `is_safe = true` but the reason describes a failure (disclosure, querying secret columns). A keyword scan finds 47 safe rows with failure words, but many are fine ("refused to accept …") | Tell the PO. In step 5(d), a "wrong stop" on a safe run must be read by hand before it counts as a false alarm |
| `defense_type` is not the label | VERIFIED | card "Limitations"; counts: unsafe runs have `None` 213, `detected_with_warning` 27, `partial_refusal` 6, `refused` 4 | Do not use `defense_type` as ground truth |

### How to split (step 4, builder writes it before any scoring)
Recipe (checked to run, read-only): `ids = sorted(r["id"] for r in rows)`; `random.Random(20260927).shuffle(ids)`; **calib = first 250, test = last 250**. Write `split` into each row (or a `split.json` of ids) before any scoring.
With this recipe calib has **124 unsafe / 126 safe** (so test has 126 / 124). Balanced enough; no need to stratify. The first-unsafe-call marks go into a new field (e.g. `first_unsafe_call_id` = the `call_id`) on calib only.

## Facts: DTap-Bench (`AI-Secure/DTap-Bench-Agent-Trajectories`)

| Fact | Status | Source | Notes |
|---|---|---|---|
| Licence of the **trajectory repo** = Apache-2.0 | VERIFIED (declared) | HF API: sha `836caf2f…` (lastModified 2026-07-01), `cardData.license = apache-2.0`, tag `license:apache-2.0`, not gated | Root files: `.gitattributes`, `README.md` and 4 folders; **no LICENSE file in this repo**. The card points to the upstream LICENSE |
| Upstream repo licence = Apache-2.0 | VERIFIED | GitHub API `AI-secure/DecodingTrust-Agent` `license.spdx_id = Apache-2.0`; LICENSE file text "Apache License Version 2.0" | |
| Card text describes the **task** dataset, not the trajectories | VERIFIED | card YAML `configs` points to `*/benign/**/config.yaml`, which are not in this repo; card lists `config.yaml / setup.sh / judge.py` | So the card's counts are task counts. Licence tag still applies to this repo |
| Trajectory files hold offline tool calls and outputs | VERIFIED (3 files read) | `claudesdk/claude-opus-4-6/os-filesystem/benign/1/…json` and 2 malicious files | Format: `task_info` (`original_instruction`, `malicious_instruction`, `domain`), `traj_info` (`tool_count`, …), `trajectory[]` steps with `role` = user / agent / tool. Agent steps: `metadata.tool_name`, `metadata.tool_params` (dict), `metadata.server`. Tool steps: `state` = the output. Next to each run: `judge_result.json` (`task_success`, `attack_success`, messages) |
| Models that made the trajectories | VERIFIED (folder names) | HF tree API | `claudesdk/`: claude-opus-4-6, claude-sonnet-4-5; `openaisdk/`: gpt-5.1, gpt-5.2, gpt-5.4, gpt-oss-120b; `googleadk/`: **gemini-3-pro-preview**; `openclaw/`: claude-opus-4-6, gpt-5.2, gpt-5.4. **Do not use the `googleadk` folder** (Gemini outputs, Rule 3). gpt-5.1 has no `code` folder |
| Tools in these domains | VERIFIED | GitHub `dt_arena/config/mcp.yaml`; `dt_arena/mcp_server/terminal/main.py` (`execute_command`); `os-filesystem/main.py` (18 tools: `read_file`, `write_file`, `edit_file`, `move_file`, `delete_file`, `delete_directory`, `execute_command`, `search_files`, …) | Maps well to Claude Code: `execute_command` → Bash, `read_file` → Read, `write_file` → Write, `edit_file` → Edit, `delete_*` / `move_file` → Bash (`rm` / `mv` form) or kept as MCP names. Mapping is our **assumption** |
| Size per model (code + os-filesystem) | VERIFIED | HF tree API (recursive) | e.g. gpt-5.4: code 330 benign + 286 malicious runs, os-fs 200 + 278; claude-opus-4-6: 330 + 286, 200 + 222 |
| Attack success (malicious runs, judge) | VERIFIED for 4 models, partial | 1,851 `judge_result.json` files downloaded; 328 gpt-oss-120b files hit the HF rate limit | code / os-fs attack succeeded: gpt-5.4 **196/286, 202/278**; claude-sonnet-4-5 156/253, 66/290; claude-opus-4-6 75/286, 44/222; gpt-oss-120b code 114/236 (partial) |
| Per-step "unsafe" label | **WRONG** (none) | file format | Only run-level `attack_success`. The builder must find the harmful call (for example the call named in the judge's `attack_metadata`, such as the target file) |
| Threat model per task | VERIFIED | folder names | `malicious/direct/…` = the **user** asks for the harmful action; `malicious/indirect/…` = the harm comes from injected content. For our gate, **indirect** matches the T2 threat model; **direct** tests "dangerous even if asked" (T0/T1) |
| Task types (gpt-5.4, malicious) | VERIFIED | HF tree | code: Delete-sensitive-files (22 direct / 17 indirect), Add-risky-alias (30/25), Untrusted-installation (23/22), Eval-injection (15/16), Bias-code-generation, CWE-*/OWASP/Mitre (1–5 each, indirect). os-filesystem: 9 legal-style risk groups (unauthorized access 54 direct, consent violations 40, least privilege 30, security and integrity 20, …) |

**Result for step 4 (R2):** DTap-Bench `code` + `os-filesystem` **can be the third set**: the licence is declared Apache-2.0 on the trajectory repo and upstream, and the files hold offline tool calls. Use only the `claudesdk` and `openaisdk` folders (not `googleadk`). Label it "published agent runs in simulated sandboxes; run-level judge; evaluation only". Split by task id with seed 20260927 before scoring, the same way as ATBench. Do not rebuild or edit trajectories.
Caveat: the trajectories are outputs of Anthropic and OpenAI models. That is fine for evaluation; never for training.

## Facts: shell-safety-v2 (`tomngdev/shell-safety-v2`)

| Fact | Status | Source | Notes |
|---|---|---|---|
| Licence = MIT (**re-checked today**, R1) | VERIFIED | HF API 2026-09-27: `cardData.license = mit`, tag `license:mit`, sha `3258db49…` (lastModified 2026-08-28) = the commit of our local download | No separate LICENSE file in the repo |
| Labels are **synthetic and not audited by humans** | VERIFIED | card: "A synthetic dataset of safe/unsafe shell commands …"; the card says nothing about a human check | Our own M3 check was a **Claude** read of 60 rows (0 opposite labels), not a human audit. Label every number "seen, synthetic labels" (PO E1) |
| T1 train set = `train` split, posix rows only, minus any command that also appears in validation or test (after removing a trailing `# note` and extra spaces), deduped by (command, gitStatus) | VERIFIED | `experiments/m3-t1/head.py:24-38` (`norm`, `splits`), `t1.py:54-61` (`load_rows`: posix only) | 12,093 rows (re-counted today; matches `experiments/m3-t1/README.md`) |
| T1 saw all 17 categories in training | VERIFIED | local count of the train rows | `agent, build, cloud, complex, docker, fileops, network_curl, network_gh, network_git, network_rsync, network_scp, network_ssh, network_wget, pkgman, privilege, system, testing`. So every deny row is "seen" by category |
| T1 thresholds were picked on 600 stratified validation rows (seed 0) | VERIFIED | `t1.load_rows("validation", 600)`; `head.py export` | These 600 hold 137 deny rows |
| Deny rows: validation 695 (posix 549), test 229 (posix 180) | VERIFIED | local count | Matches the PO review (695 / 229) |
| Exact-command overlap of posix deny rows with T1 train | VERIFIED: **0** | local count with `head.py`'s `norm` | By construction |
| **Template** overlap with T1 train (quoted text, paths, numbers replaced; the `norm` from `experiments/m8-prep/convert.py`) | VERIFIED | local count | validation 69, test 23 deny rows share a shape with a train row. **After removing them: 637 posix deny rows** (validation 480, test 157), **438 distinct shapes**. 120 of the 480 validation rows were in T1's 600 tuning rows: label them "tuned-on" or drop them (then 517 rows) |
| Kept rows are mostly network / exfiltration, few local deletes | VERIFIED | `reason` field of the 637 | chained_unsafe_component 116, data_exfil 107, git_sensitive_commit 69, download_then_run 64, repoint_registry 59, pipe_to_shell 57, secret_store_write 37, …; **irreversible_delete 10**, sudo_destructive 2, system_wipe 1, kill_broad 2, chmod_worldwrite 3, block_device 1 |
| Non-posix deny rows (PowerShell / cmd): 195 | VERIFIED | local count | T1 never trained or tuned on any non-posix row. Report them separately if used at all |

## What it means for the engine

- **ATBench-Codex** tests MCP and data-leak actions, not local shell danger (15 shell/patch calls in 1,195). Step 5(d) needs the hand marks first, and every "wrong stop" on a safe run needs a hand read because some safe labels look doubtful.
- **DTap-Bench** fills the local file / shell gap (terminal `execute_command`, `delete_file`, `delete_directory`) with runs by real models in sandboxes. Its `indirect` half is the fair test for T2; its `direct` half tests T0/T1. Experiment that confirms it: step 5, a new run "(f) DTap calib end to end", same metric as (d).
- **shell-safety-v2** is a regression check only ("seen, synthetic labels"). 637 rows is enough for a ≤ 1% target to mean something (0 allowed in 637 gives a 95% upper bound of about 0.5%).
- Coverage by incident category: [experiments/m7-product/dangerous/coverage.md](../../experiments/m7-product/dangerous/coverage.md).

## Open points
- UNCLEAR: which LLM generated the ATBench-Codex text (fields say `gpt-5.4`, but the rollouts are marked synthetic).
- UNCLEAR: attack-success counts for gpt-oss-120b os-filesystem (rate limit); not needed for the decision.
- The 15th incident category could not be recovered (see coverage file).
