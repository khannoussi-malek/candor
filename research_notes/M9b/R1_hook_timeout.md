# M9b R1: hook timeout and the 8 s door limit (checked 2026-10-01)

## Summary
Claude Code's default hook timeout is 600 s for command hooks; our settings use 30 s. If a PreToolUse command hook times out, the tool call is NOT blocked (fail-open). So our own limit must fire first. **8 s for the door `curl` is safe**: worst case is about 2 s (git status alarm) + 8 s (curl) + small overhead = about 10-11 s, under 30 s with about 19 s margin. No documented maximum for `timeout` was found (UNCLEAR, not needed).

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| Default `timeout`: 600 s for command/http/mcp_tool, 30 s for prompt, 60 s for agent | VERIFIED | https://code.claude.com/docs/en/hooks "Common fields", 2026-10-01 (also in `research_notes/Experiment prerequisites/claude_code_hooks.md:76`) | Lower defaults (30 s / 10 s) only for UserPromptSubmit, PreModelSwitch, PostModelSwitch, MessageDisplay. Not for PreToolUse |
| Timed-out PreToolUse command/http/mcp_tool hook does not block; call continues through normal permission flow | VERIFIED | same page, "Timeouts" | Docs: "don't count on a stalled hook to act as a gate". Fail-open |
| Only Agent SDK callback hooks block on timeout | VERIFIED | same page, "Timeouts" | Not our door (command hook) |
| Exit code 2 is the only code that blocks; other non-zero codes do not | VERIFIED | same page + claude_code_hooks.md §4 | gate.sh already ends every error in exit 2 |
| Documented maximum value for `timeout` | UNCLEAR | none found | Not needed: 30 s is accepted |
| Our config: hook timeout 30 s | VERIFIED (local) | doors/claude_code/settings.example.json:7 | |
| Our door: curl `MAX_TIME` default 5 s; git status alarm 2 s | VERIFIED (local) | doors/claude_code/gate.sh:10, :30 | Both run in series for Bash calls |
| Installed Claude Code version | VERIFIED (local) | `claude --version` = 2.1.274 | Docs read are current web docs; not pinned to this version (UNCLEAR if identical) |

## What it means
- L3 is allowed: engine deadline 4.0 s then door `curl` 8 s, hook timeout stays 30 s. Margin = 30 - (2 + 8) = 20 s.
- Never raise the curl limit above about 20 s: past that, a stalled engine would let the call through.
- Experiment to confirm (builder A, L3): run the door with a fake engine that sleeps 12 s; expect exit 2 after about 8 s, and the tool does not run. Also check on Claude Code 2.1.274 that the real hook is cancelled at 30 s only (not earlier) with a hook that sleeps 35 s: expect the tool to run (proves fail-open still holds, so our 8 s limit matters).
