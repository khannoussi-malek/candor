# R1: can our hook tell a Bash call will run sandboxed? (Claude Code 2.1.274)
Checked 2026-10-01 by the researcher. Read-only (binary strings, docs).

## Summary (plain)
- YES, in part. The hook gets `tool_input.dangerouslyDisableSandbox` **only when the model sets it**. There is **no** field "this call is sandboxed". Our hook must work it out itself.
- Claude Code decides "sandboxed" like this (from the 2.1.274 binary, function `jg`): sandbox enabled AND NOT (flag set AND unsandboxed allowed) AND command not matched by `excludedCommands` (also checked per piece of a compound command).
- So the rule for our gate: `sandboxed = enabled AND (allowUnsandboxedCommands == false OR flag absent/false) AND no excludedCommands match`. With `--sandbox` we write `allowUnsandboxedCommands:false` and `excludedCommands:[]`; `doctor` must check all scopes, because `excludedCommands` is an array that **merges across scopes** (a developer or a project file can append).
- Kill row R-gate: NOT triggered, if `doctor` checks merged settings and the hook also re-checks flag and excluded list per call.

## Facts
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| R1.1 | Docs show Bash PreToolUse `tool_input` = command, description, timeout, run_in_background, dangerouslyDisableSandbox | VERIFIED (docs, via fetch summary) | https://code.claude.com/docs/en/hooks (2026-10-01) | The hook doc has no "sandbox on" field and no sandbox env var |
| R1.2 | The binary copies `dangerouslyDisableSandbox` into the hook payload only `if "dangerouslyDisableSandbox" in input` | VERIFIED | `strings` of ~/.local/share/claude/versions/2.1.274 (`"dangerouslyDisableSandbox"in w)g.dangerouslyDisableSandbox=...`), 2026-10-01 | Absent = model did not ask to bypass. Do not read absent as "sandboxed" without R1.3 |
| R1.3 | Sandboxed test (`jg`): `isSandboxingEnabled()` AND NOT (`dangerouslyDisableSandbox` AND unsandboxed-allowed) AND NOT excluded-command match (`t9o`); empty command counts as sandboxed only if "disabled unsandboxed" | VERIFIED (minified code, read by hand) | same binary, 2026-10-01 | `userTypedShellDispatch` (user types `!cmd`) can also run unsandboxed; that is the user, not the model |
| R1.4 | `allowUnsandboxedCommands:false` => the parameter is "completely ignored and all commands must run sandboxed" | VERIFIED | binary schema text; docs sandboxing "escape hatch" | So with false, a flag in the payload is harmless |
| R1.5 | `excludedCommands` is read from merged settings (`kn().sandbox.excludedCommands`), array keys merge across all scopes, no managed-only lock | VERIFIED | binary `t9o`; docs "Enforce sandboxing with managed settings" | Matching also splits compound commands and strips wrappers. We cannot copy it exactly: be conservative (any pattern present = treat as maybe-unsandboxed) |
| R1.6 | `enabled` and `failIfUnavailable` booleans: managed value wins, else normal scope merge | VERIFIED (docs) | sandboxing docs, managed section | `failIfUnavailable:true` stops start if the box cannot run |
| R1.7 | Settings files for `doctor`: `~/.claude/settings.json`, `<project>/.claude/settings.json`, `<project>/.claude/settings.local.json`, managed `/Library/Application Support/ClaudeCode/managed-settings.json` (+ `managed-settings.d`) | VERIFIED (paths in binary; managed dir string present) | binary strings 2026-10-01 | `--settings` CLI flag and server-managed settings: **not readable** from disk => `doctor` cannot see them: UNCLEAR/limit |
| R1.8 | No CLI to print the effective merged settings was found in docs | UNCLEAR | settings-reference fetch 2026-10-01 | `doctor` must merge files itself (objects deep-merge, arrays concat) |
| R1.9 | Local `~/.claude/settings.json` has no `sandbox` key today | VERIFIED | local file read 2026-10-01 | So the sandbox is off on this Mac now |
| R1.10 | A live hook payload was NOT captured on this Mac (no model run) | UNCLEAR | - | Builder B: one real `claude -p` Bash call with a logging hook confirms R1.1 |

## What it means for our engine
- Sandbox policy (lane A) applies only when: doctor says enabled + `allowUnsandboxedCommands:false` + no `excludedCommands` anywhere, AND the per-call hook sees no excluded-pattern match. Otherwise default path (`full`).
- Deny a call (or send to `full`) when payload has `dangerouslyDisableSandbox:true` and doctor cannot prove the escape hatch is off.
- Confirm with: B2 doctor tests (4 cases: off, hatch on, excluded present, project-scope override), plus one logged real hook payload.
