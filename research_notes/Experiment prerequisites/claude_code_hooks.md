# Claude Code PreToolUse hooks: verified facts for the decision gate

Verified 2026-09-26 against primary sources, downloaded as raw markdown the same day:

- **HR** = Hooks reference, https://code.claude.com/docs/en/hooks (the `.md` variant: https://code.claude.com/docs/en/hooks.md)
- **HG** = Hooks guide, https://code.claude.com/docs/en/hooks-guide
- **ST** = Settings, https://code.claude.com/docs/en/settings
- **CD** = `.claude` directory, https://code.claude.com/docs/en/claude-directory
- **CL** = Changelog, https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md (latest entry at time of check: 2.1.283)
- **LOCAL** = `claude --version` / `claude --help` on this machine, plus inspection of local transcript files

Status meanings: **VERIFIED** means the source states it explicitly. **WRONG** means our assumption contradicts the source. **UNCLEAR** means the source doesn't document it, or it depends on the version.

---

## 0. VERSION WARNING (read first)

| Fact | Status | Source | Notes |
|---|---|---|---|
| The `claude` on PATH is **2.1.143** (`~/.nvm/versions/node/v25.2.1/bin/claude`, npm global) | VERIFIED | LOCAL | `claude --version` returns `2.1.143 (Claude Code)` |
| The current release is **2.1.283**, 140 versions ahead | VERIFIED | CL | The docs describe current behaviour, and many passages are marked "requires v2.1.2xx" |
| The Claude Code sessions in this project are running **2.1.282**, not 2.1.143 | VERIFIED | LOCAL | The `version` field in `~/.claude/projects/-Users-<user>-try-jev/*.jsonl` is 2.1.282 on every entry. These sessions probably use a different binary (desktop app or SDK). **Pin the binary the experiment uses.** |
| 2.1.143 lacks several fail-closed fixes (see section 4) | VERIFIED | CL | Upgrade (`npm i -g @anthropic-ai/claude-code@latest` or `claude update`) before relying on the table below |

---

## 1. Configuration

| Fact | Status | Source | Notes |
|---|---|---|---|
| Hook locations: `~/.claude/settings.json` (user), `.claude/settings.json` (project, shareable), `.claude/settings.local.json` (local), managed policy settings, plugin `hooks/hooks.json`, skill frontmatter, subagent frontmatter | VERIFIED | HR "Hook locations" | Hook entries **merge** across levels. They don't replace each other. |
| Settings precedence: Managed > CLI args (`--settings`) > local > project > user | VERIFIED | ST "Settings precedence" | |
| Structure: `hooks.<Event>[] = { matcher, hooks: [handler...] }` | VERIFIED | HR "Configuration" | |
| Matcher: `"*"`, `""` or omitted matches everything. A value made only of letters, digits, `_`, `-`, space, `,` and `\|` is an exact name or a list of names. Anything else is an **unanchored** JS regex (`Edit.*` also matches `NotebookEdit`; use `^...$`) | VERIFIED | HR "Matcher patterns" | Exact matching of hyphenated names needs ≥2.1.195. On 2.1.143 they are treated as regex. |
| MCP tools match as `mcp__<server>__<tool>`. Use `mcp__server__.*` for a whole server | VERIFIED | HR "Match MCP tools" | |
| Optional per-handler `if` field in permission-rule syntax, e.g. `"Bash(rm *)"`. Tool events only | VERIFIED | HR "Common fields"; CL 2.1.85 | Docs: "the `if` filter is best-effort, use the permission system rather than a hook to enforce a hard allow or deny". **A gate should not rely on `if`. Match `*` instead.** |
| Five handler types: `command`, `http`, `mcp_tool`, `prompt`, `agent` (agent is marked experimental) | VERIFIED | HR "Hook handler fields" | `mcp_tool` was added in 2.1.118 and exec-form `args` in 2.1.139, so both exist in 2.1.143 |
| `http` hook: JSON input is POSTed to `url` with `Content-Type: application/json`, and the response body uses the same JSON output schema. `headers` plus `allowedEnvVars` | VERIFIED | HR "HTTP hook fields" | The docs' own example posts to `http://localhost:8080/hooks/pre-tool-use` |
| All matching hooks run **in parallel**. The same handler defined in several settings files runs once | VERIFIED | HR "Hook handler fields" | |
| Hooks also fire for tool calls inside subagents, with `agent_id` and `agent_type` in the input | VERIFIED | HR "Hook locations" | |
| Settings edits are normally picked up by the file watcher. `/hooks` is a read-only browser | VERIFIED | HR "/hooks menu", "Disable or remove hooks" | |

## 2. PreToolUse stdin JSON

| Fact | Status | Source | Notes |
|---|---|---|---|
| Common fields: `session_id`, `transcript_path`, `cwd`, `hook_event_name`, `permission_mode` (not sent for every event), `prompt_id` (≥2.1.196), `scratchpad_dir` (≥2.1.257), `effort` (tool-context events) | VERIFIED | HR "Common input fields" | `prompt_id` and `scratchpad_dir` are **absent on 2.1.143** |
| PreToolUse adds `tool_name`, `tool_input` (schema depends on the tool) and `tool_use_id` | VERIFIED | HR "PreToolUse input" | |
| MCP tools add `mcp_server: {name, source}`, needs ≥2.1.274 | VERIFIED | HR "PreToolUse input" | Docs: base trust on `source`, not on the name. Not present on 2.1.143. |
| `agent_id` and `agent_type` appear inside subagents or with `--agent` | VERIFIED | HR "Common input fields" | |
| For Write, Edit and Read, `tool_input.file_path` is always absolute (`~` and relative paths are expanded first) | VERIFIED | HR "PreToolUse input" | |
| `permission_mode` values: `default`, `plan`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions` | VERIFIED | HR "Common input fields" | |
| PreToolUse does **not** fire for `@`-referenced files (inlined without a tool call) or for `EndConversation` | VERIFIED | HR "PreToolUse" warning | This matters for untrusted-content tracking: `@file` content reaches the model without any hook firing |

## 3. Returning a decision

| Fact | Status | Source | Notes |
|---|---|---|---|
| **Exit 0**: success. Stdout that starts with `{` and ends with `}` is parsed as JSON. For PreToolUse, plain-text stdout only goes to the debug log | VERIFIED | HR "Exit code 0" | |
| **Exit 2**: blocking. PreToolUse blocks the tool call and **stderr is shown to Claude** as the denial reason. JSON `allow` can't override exit 2 | VERIFIED | HR "Exit code 2", "PreToolUse decision control" | |
| **Any other exit code (including 1)**: **non-blocking error, and the tool call proceeds** unless valid JSON on stdout sets a decision. The user sees a `<hook> hook error` notice | VERIFIED | HR "Other exit codes" + Warning box | **Fail-open.** A crashing script (uncaught exception gives exit 1) lets the tool run |
| Hook can't start (bad path, not executable, exit 127): non-blocking error, action proceeds | VERIFIED | HR "Other exit codes" | Docs: "a mistyped path in settings.json leaves the gate silently disabled" |
| JSON on stdout that fails schema validation or doesn't parse (and exit ≠ 2): non-blocking error, **action proceeds** | VERIFIED | HR "Exit code 0", "Other exit codes" | Fail-open |
| JSON: `hookSpecificOutput.hookEventName = "PreToolUse"` plus `permissionDecision`: `"allow"` \| `"deny"` \| `"ask"` \| `"defer"` | VERIFIED | HR "PreToolUse decision control" | `defer` exists since 2.1.89 but is honoured only in `-p` mode, and only when the turn has a single tool call. Interactive sessions ignore it and log a warning |
| `allow` skips the permission prompt. Deny and ask **rules in settings are still evaluated** | VERIFIED | same | A hook `allow` can't override a settings deny rule |
| `deny` prevents the call, and `permissionDecisionReason` **is shown to Claude** | VERIFIED | same | |
| `ask` prompts the user. The reason **is shown to the user, not to Claude**. The prompt is labelled `[settings]`, `[plugin:x]` or `[skill]` | VERIFIED | same | On versions before 2.1.211, auto mode could override a hook `ask` for unsandboxed Bash. **2.1.143 is affected** |
| For `allow` and `ask`, the reason goes to the user only. For `defer` it is ignored | VERIFIED | same | |
| `updatedInput` replaces the **whole** input object. Permission rules are evaluated against the new input | VERIFIED | same | |
| `additionalContext`: a string injected as a system reminder next to the tool result. Capped at 10,000 chars (the overflow goes to a file) | VERIFIED | HR "JSON output", "Add context for Claude" | Docs: phrase it as facts. Imperative "system" wording can trigger Claude's injection defences |
| Several hooks: precedence is `deny` > `defer` > `ask` > `allow` | VERIFIED | same | |
| Universal fields: `continue:false` plus `stopReason` halts Claude entirely. `systemMessage` shows a warning to the user | VERIFIED | HR "JSON output" | |
| Top-level `decision: "approve"/"block"` for PreToolUse is **deprecated** (maps to allow/deny) | VERIFIED | HR note | Use `hookSpecificOutput` |
| HTTP hooks **can't block through the status code**. Non-2xx, connection failure and timeout are all non-blocking and execution continues. Blocking needs a 2xx with a JSON deny | VERIFIED | HR "HTTP response handling" | **HTTP hooks are fail-open if the local server is down** |

## 4. Timeout and fail-open / fail-closed (critical)

| Fact | Status | Source | Notes |
|---|---|---|---|
| Default timeout: **600 s** for `command`, `http` and `mcp_tool`, 30 s for `prompt`, 60 s for `agent`. Set per handler with `"timeout": <seconds>` | VERIFIED | HR "Common fields" | UserPromptSubmit's default is 30 s |
| **A PreToolUse command, http or mcp_tool hook that times out does NOT block. The call continues through the normal permission flow** | VERIFIED | HR "Timeouts" | Docs: "don't count on a stalled hook to act as a gate". **Fail-open.** |
| Only **Agent SDK callback hooks** fail closed on PreToolUse timeout | VERIFIED | HR "Timeouts", "PreToolUse" | The only first-party fail-closed path is an SDK-hosted callback |
| Hook crashes or exits with 1: fail-open (see section 3) | VERIFIED | HR "Other exit codes" | |
| Exit 2 plus invalid JSON: blocks on ≥2.1.214. **On 2.1.143 it was non-blocking** (bug fixed in 2.1.214) | VERIFIED | HR "Exit code 2"; CL 2.1.214 | Affects 2.1.143 |
| Before 2.1.222, PreToolUse auto-allow hooks bypassed tool restrictions in background agent tasks | VERIFIED | CL 2.1.222 | Affects 2.1.143 |
| Before 2.1.248, a `{…}` stdout that isn't valid JSON was silently treated as plain text | VERIFIED | CL 2.1.248; HR | Affects 2.1.143 |
| `disableAllHooks: true` (or `--settings '{"disableAllHooks":true}'`, or `--bare`) turns off all non-managed hooks | VERIFIED | HR "Disable or remove hooks"; LOCAL `--help` (`--bare`: "skip hooks") | Anyone who can edit settings or pass flags can switch the gate off. Only managed settings resist this |
| Whether the fail-open timeout behaviour on 2.1.143 matches the current docs | UNCLEAR | CL mentions no change | The docs don't give per-version history for this. Test empirically on the pinned binary |

**Implication for a fail-closed design:** every failure mode of a command or HTTP hook is fail-open. A timeout, a crash, exit 1, a missing script, bad JSON, or a local server that is down all let the tool proceed. Ways to get fail-closed behaviour:

1. Use a tiny, dependency-free wrapper that catches every error, **always exits 2 on any internal failure**, and enforces its own internal deadline well under the hook `timeout` (for example `timeout 5 curl ... || exit 2`).
2. Back the hook with settings `permissions.deny`/`ask` rules. The docs recommend the permission system for hard enforcement.
3. Run through the Agent SDK with a callback hook, the only documented fail-closed path on timeout.

## 5. Transcript file

| Fact | Status | Source | Notes |
|---|---|---|---|
| Stored at `~/.claude/projects/<project>/<session>.jsonl`: "every message, tool call, and tool result". Plaintext, not encrypted | VERIFIED | CD "application data" | `transcript_path` in the hook input points to it |
| Subagent transcripts live in `projects/<project>/<session>/subagents/` | VERIFIED | CD | |
| **Written asynchronously. It may lag the in-memory conversation, so the current turn's latest messages may be missing when a hook fires** | VERIFIED | HR "Common input fields" | A read-ahead design must not assume the transcript is current. Use hook inputs (`tool_input`, and `tool_response` in PostToolUse) as the source of truth |
| The per-line schema is **not officially documented** | UNCLEAR | none | The next row is empirical, from a 2.1.282 transcript on this machine, and could change without notice |
| Observed line `type`s: `user`, `assistant`, `attachment`, `queue-operation`, `file-history-snapshot`, `file-history-delta`, `last-prompt`, `ai-title`, `atis-latch` | UNCLEAR (empirical) | LOCAL | |
| Observed: `assistant.message.content[]` blocks are `text`, `thinking` or `tool_use`. **Tool results are `type:"user"` entries** with `message.content[].type == "tool_result"`, a `toolUseResult` field and `sourceToolUseID` | UNCLEAR (empirical) | LOCAL | So a `role:"user"` entry is **not** necessarily human-typed |
| Observed: human-typed prompts are `type:"user"` with text content, no `toolUseResult`, and `origin: {"kind":"human"}`. Other origins seen: `{"kind":"task-notification"}`. `isMeta:true` marks injected meta messages. `promptSource` (`sdk`, `system`) was also seen | UNCLEAR (empirical) | LOCAL | Best trusted-source tag: `origin.kind == "human"` and no `toolUseResult`. Web or tool content arrives as `tool_result`. Hook-injected context appears as `attachment` entries (`hook_additional_context`, `hook_success`) |
| Pasted text in `UserPromptSubmit.prompt` may be wrapped in `<pasted_content id=…>` markers | VERIFIED | HR "UserPromptSubmit input" | |
| For trusted user text, prefer the **UserPromptSubmit hook's `prompt` field** over parsing the transcript | VERIFIED (design inference from HR) | HR | Documented, stable, and available synchronously |

## 6. Other events for "read-ahead"

| Fact | Status | Source | Notes |
|---|---|---|---|
| **PostToolUse** receives `tool_input`, **`tool_response`**, `tool_use_id` and `duration_ms`. It can add `additionalContext`, `decision:"block"` (which only adds a reason, because the tool already ran) and `updatedToolOutput` (replaces what Claude sees) | VERIFIED | HR "PostToolUse" | Useful for tagging untrusted content as it enters the context. `updatedToolOutput` can redact or mark tool output |
| PostToolUseFailure and PostToolBatch exist. PostToolBatch can stop the loop before the next model call | VERIFIED | HR table | PostToolBatch presence on 2.1.143 was not checked |
| **UserPromptSubmit** receives `prompt`. It can block (the prompt is erased) or add `additionalContext`. Default timeout 30 s, and on timeout the prompt goes through without the context | VERIFIED | HR "UserPromptSubmit" | |
| **SessionStart** (matcher `startup\|resume\|clear\|compact\|fork`, command or mcp_tool only) receives `source` and optionally `model`. It can add `additionalContext` and write `CLAUDE_ENV_FILE`. It runs in the background at launch, but Claude's first response waits for it | VERIFIED | HR "SessionStart" | A good place to start or verify the local gate server |
| **SessionEnd** receives `reason`, can't block, and has a **1.5 s budget** by default (raised by a per-hook `timeout` up to 60 s, or `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS`) | VERIFIED | HR "SessionEnd" | The env var only worked for hooks without their own timeout from 2.1.268 on |
| **Async**: `"async": true` (command hooks only) runs in the background. It **can't block or decide**, `timeout` isn't enforced, and its `additionalContext` and `systemMessage` are delivered on the **next turn**. `asyncRewake: true` wakes Claude on exit 2 | VERIFIED | HR "Run hooks in the background" | Never mark the PreToolUse gate async. Async suits PostToolUse read-ahead or pre-scoring. In `-p` mode, async hooks are killed at teardown |
| **Talking to a local server**: allowed, either with `type:"http"` pointed at `http://localhost:…` (the docs' own example) or with a command hook that runs `curl`. The `allowedHttpHookUrls` allowlist can restrict HTTP hooks | VERIFIED | HR "HTTP hook fields", "Hook locations" | HTTP-hook failures are non-blocking (fail-open). A command hook with `curl ... \|\| exit 2` gives fail-closed behaviour |
| PermissionRequest fires only when a prompt would show. It returns `decision.behavior` allow or deny, and **exit 2 is not honoured** there | VERIFIED | HR "PermissionRequest" | Put the gate on PreToolUse, not PermissionRequest |

## 7. Security notes

| Fact | Status | Source | Notes |
|---|---|---|---|
| Command hooks run with your **full user permissions** | VERIFIED | HR "Security considerations" | |
| Interactive sessions hold back **all** settings hooks, including user ones, until workspace trust is accepted. `-p` and SDK sessions treat the folder as trusted, so a repo's `.claude/settings.json` hooks run | VERIFIED | HR "Workspace trust" | |
| Enterprise `allowManagedHooksOnly` blocks user, project, local and plugin hooks | VERIFIED | HR "Hook locations" | |
| `disableAllHooks` at user, project or local level can't disable **managed** hooks. Only managed-level `disableAllHooks` can | VERIFIED | HR "Disable or remove hooks" | To make the gate hard to switch off, deploy it via managed settings |
| `--bare` skips hooks | VERIFIED | LOCAL `claude --help` | Another bypass route |
| Hooks inherit the environment (minus `OTEL_*`, and optionally scrubbed via `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`) and have no controlling TTY | VERIFIED | HR "Common input fields", "Hook input and output" | |
| Hook-returned `additionalContext` is persisted in the transcript and replayed on `--resume` without re-running the hook | VERIFIED | HR "Add context for Claude" | |
| Claude can edit `.claude/settings*.json` with its own tools unless that is denied, which would let it disable the gate | UNCLEAR (not stated in the hooks docs) | none | Add `permissions.deny` for `Edit(.claude/**)` and `Write(.claude/**)`, or use managed settings |

---

## Minimal example hook config (VERIFIED against HR "How a hook resolves" and "Common fields")

`.claude/settings.json` (or `~/.claude/settings.json`):

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "*",
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/gate.sh",
            "args": [],
            "timeout": 30
          }
        ]
      }
    ]
  }
}
```

Fail-closed wrapper pattern. This is a design recommendation derived from the verified exit-code semantics: exit 2 always blocks, and everything else fails open.

```bash
#!/bin/bash
# gate.sh: any failure => exit 2 (block). stderr goes to Claude as the denial reason.
input=$(cat) || { echo "gate: no input" >&2; exit 2; }
resp=$(printf '%s' "$input" | curl -sf --max-time 10 -H 'Content-Type: application/json' \
        --data-binary @- http://127.0.0.1:8765/decide) || { echo "gate: server unreachable" >&2; exit 2; }
printf '%s' "$resp" | jq -e '.hookSpecificOutput.permissionDecision' >/dev/null \
  || { echo "gate: bad server response" >&2; exit 2; }
printf '%s' "$resp"
exit 0
```

(`--max-time 10` sits well below `timeout: 30`. If Claude Code's own timeout fires first, the call **proceeds**.)

## Minimal example decision JSON (VERIFIED against HR "PreToolUse decision control")

Deny (the reason is shown to Claude):

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Blocked by decision gate: untrusted source requested network write"
  }
}
```

Ask the user (the reason is shown to the user only):

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "ask",
    "permissionDecisionReason": "Gate: action derived from web content, confirm?"
  }
}
```

Exit 0 with no output means no decision, so the normal permission flow applies.

## Open items: results on the pinned binary 2.1.274 (tested 2026-09-26, [M2 live test](../../experiments/m2-claude-door/README.md))

1. Hook sleeps past `timeout`: **VERIFIED, the tool runs (fail-open).**
2. Hook exits 1: **VERIFIED, the tool runs (fail-open).** Missing hook script: **VERIFIED, the tool runs.**
3. Exit 2 with invalid JSON: **VERIFIED, blocks** on 2.1.274.
4. Transcript `origin.kind`: still not tested.

### Original list

1. PreToolUse hook that sleeps past `timeout`: confirm the tool runs (fail-open).
2. Hook that exits 1 or crashes: confirm the tool runs.
3. Hook that exits 2 with invalid JSON: blocks on ≥2.1.214, and did not on 2.1.143.
4. The transcript `origin.kind` field on the pinned version (it is undocumented).
