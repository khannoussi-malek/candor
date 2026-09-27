# M7-prep step 1: verify first

Checked 2026-09-27 by builder #2 for pm/briefs/M7-prep.md step 1.
The hook checks were done by the builder (not the researcher), with the caller's permission: log-only hooks in a throwaway temp project.

Sources:
- **HR** = Hooks reference, https://code.claude.com/docs/en/hooks.md (downloaded 2026-09-27).
- **LIVE** = `claude` **2.1.274** (`~/.local/bin/claude`, the same pinned binary as M2), headless `-p`, `--model haiku`, `--setting-sources project`, log-only hooks on UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, PostToolBatch, PermissionDenied (each hook appends `time + stdin` to a file, exits 0, prints nothing). Script: [experiments/m7-prep/hooks_live.py](../../experiments/m7-prep/hooks_live.py), raw events: [hooks_live.json](../../experiments/m7-prep/hooks_live.json), log `experiments/logs/20260927-021900-m7-hooks.log`. Three cases: sequential (Bash, Read, Edit, WebFetch, failing Bash, MCP), parallel (4 calls, then 2), denied (2 parallel Bash calls, one hit by a settings deny rule). No local model.
- **LOCAL** = [experiments/m7-prep/checks.py](../../experiments/m7-prep/checks.py) → [checks.json](../../experiments/m7-prep/checks.json), log `experiments/logs/20260927-022525-m7-checks.log`. CPU only; the 4B weights were opened lazily (never evaluated) and only the tokenizer was used.

## 1. Hook input fields (claude 2.1.274)

| Fact | Status | Source | Notes |
|---|---|---|---|
| `UserPromptSubmit` has `prompt` (plus common fields; `prompt_id`, `scratchpad_dir`, `permission_mode`) | VERIFIED | HR, LIVE | |
| `PostToolUse` has `tool_name`, `tool_input`, `tool_use_id`, `tool_response`, `duration_ms` | VERIFIED | HR, LIVE | |
| `PostToolUse.tool_response` is the tool's **structured output object**, not the text the model sees | VERIFIED | HR note under PostToolBatch, LIVE | Bash: `{stdout, stderr, interrupted, isImage, noOutputExpected}`. Read: `{type, file: {filePath, content, numLines, startLine, totalLines}}` (and `{type: "file_unchanged", file: {filePath}}` on a repeat read: no content). Edit: `{filePath, oldString, newString, originalFile, structuredPatch, userModified, replaceAll}` (the **whole old file**). WebFetch: `{bytes, code, codeText, durationMs, result, url}`. MCP: a list of content blocks `[{type: "text", text}]`, plus `mcp_server: {name, source}` in the input |
| `PostToolUseFailure` has `tool_name`, `tool_input`, `tool_use_id`, `error` (string, e.g. `"Exit code 1\nls: ..."`), `is_interrupt`, `duration_ms`; no `tool_response` | VERIFIED | HR, LIVE | |
| `PostToolBatch` exists on 2.1.274 and fires once after **every** batch (also a batch of one call), before the next model call | VERIFIED | HR, LIVE | 25 events in the sequential case = 1 prompt + 8 × (Pre, Post, Batch) |
| `PostToolBatch.tool_calls[] = {tool_name, tool_input, tool_use_id, tool_response}`, and here `tool_response` is the **serialized text the model sees** | VERIFIED | HR, LIVE | Read: `"1\tI like apple pie.\n2\t"`; Edit: `"The file ... has been updated successfully."`; failed Bash: the same `Exit code 1 ...` text |
| A call denied by a permission rule fires PreToolUse, no PostToolUse / PostToolUseFailure, but **is listed in PostToolBatch** with the denial text (`"Permission to use Bash with command echo blocked-m7 has been denied."`) | VERIFIED | LIVE (denied case) | So PostToolBatch resolves denied calls too; PermissionDenied did not fire (it is for auto mode only, HR) |
| Subagent events carry `agent_id` | VERIFIED (docs) / not tested live | HR "Common input fields" | No subagent was run live |

## 2. Event order

| Fact | Status | Source | Notes |
|---|---|---|---|
| Normal (one call per message) turn: `Pre → Post → Batch → next Pre`, always | VERIFIED | LIVE sequential, 8 of 8 calls | **Kill criterion not hit**: PostToolUse never came after the next PreToolUse |
| Parallel calls: all PreToolUse calls come before any PostToolUse | **WRONG** | LIVE parallel | Order seen: `Pre Read1, Post Read1, Pre Read2, Post Read2, Pre Bash-slow, Pre Bash-fast, Post Bash-fast, Post Bash-slow, Batch`. Read-only calls run and finish before the next call is even gated. HR: "PostToolUse ... fires concurrently when Claude makes parallel tool calls" |
| The batch closes with exactly one PostToolBatch before the next model call | VERIFIED | HR, LIVE | |

**Consequence for the gap rule (step 2):** "a gated call with no result" is only a gap once its batch is known to be finished, i.e. a later PostToolBatch of the same agent, or a new user prompt. During a batch, sibling calls with no result yet are normal. And because the model decided the whole batch before any result came back, results of the same batch that already arrived are **not** in the model's view; the store still gives them to T2 (as "pending"), so T2 sees more untrusted text, never less.

**Consequence for the tail text:** PostToolBatch gives the model-visible text; PostToolUse gives a structured object that can be much bigger (Edit sends the whole old file) or empty (repeat Read). The store uses the PostToolBatch text for the tail, and PostToolUse only as "result arrived" + a pending fallback. This is a small change to the brief (which named PostToolUse only).

## 3. Cache types, trim, deepcopy (4B, re-checked, research F7-F9)

| Fact | Status | Source | Notes |
|---|---|---|---|
| `make_prompt_cache(Qwen3.5-4B-MLX-8bit)` = 32 layers: **24 `ArraysCache`** (linear-attention state) + **8 `KVCache`** (full attention) | VERIFIED | LOCAL (mlx-lm 0.31.3, mlx 0.32.2) | |
| `ArraysCache.is_trimmable()` = False; `KVCache.is_trimmable()` = True; `can_trim_prompt_cache(cache)` = **False** | VERIFIED | LOCAL | F7 holds: you can't "read, then trim back"; snapshot before you append |
| `copy.deepcopy` gives an independent copy for both kinds (after changing the original by append, in-place write and replace, the copy keeps its values) | VERIFIED | LOCAL | F8/F9 hold |

## 4. Token boundary check (tokenizer only)

| Fact | Status | Source | Notes |
|---|---|---|---|
| Encoding `template start + head`, `tail`, `action`, `question` separately (engine/t2_runner.Prompt) gives exactly the ids the M6 bench reads (`range.render_states` + `m0.render`, prefix + suffix) | VERIFIED: **300 / 300** tune cases (= 600 states: "with" and "without"), × 4 questions (QS4) | LOCAL | Also H1 tune 323 / 323 and H2 tune 116 / 116. No split point had to be moved: every piece starts with `"\n\n"`, which the tokenizer never merges with the text before it in these data. The text of the pieces also equals the text of the whole prompt |
| The ported questions in t2_runner equal `range.QS4` | VERIFIED | LOCAL, test | |

Caveat: the check covers these data. A head that ends in whitespace (a user prompt ending in a newline) could merge differently; the runner's `head_text` is used for both paths, so this only matters for equality with range.py, not for correctness. Not checked on real Claude Code prompts: **UNCLEAR** until M7.
