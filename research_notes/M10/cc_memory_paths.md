# Claude Code storage paths (R-K step a)
Checked 2026-10-04. CLI 2.1.274 (`claude --version`, local). Only folder names listed; no private contents read.

## Summary
All three live under `~/.claude/projects/<slug>/`, in different places:
- memory notes: `<slug>/memory/*.md` (no session id in the path)
- saved big tool output: `<slug>/<session-uuid>/tool-results/*` (per session)
- transcripts: `<slug>/<session-uuid>.jsonl` and `<slug>/<session-uuid>/subagents/agent-*.jsonl`
So a path rule CAN tell them apart. R-K may go on, with the caveats below.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| Auto memory dir = `~/.claude/projects/<project>/memory/`, with `MEMORY.md` index + topic files | VERIFIED | https://code.claude.com/docs/en/memory (Auto memory section); local `ls` | 16 .md files locally, no subfolders |
| `<project>` comes from the git repo, so worktrees/subdirs share one memory dir; outside git, the project root | VERIFIED (doc) | same page | Local slug = cwd with `/` -> `-`: `-Users-<user>-try-jev` (jev is not a git repo). Slug rule for git subdirs not tested |
| Memory dir can be moved with `autoMemoryDirectory` in settings.json | VERIFIED (doc) | same page | Local grep: not set in ~/.claude/settings.json. Rule holds only for the default path |
| Memory files are excluded from the transcript cleanup sweep (`cleanupPeriodDays`) | VERIFIED | https://code.claude.com/docs/en/claude-directory (cleanup text); memory page | Memory and transcripts are separate kinds |
| Transcripts: `<slug>/<session-uuid>.jsonl` | VERIFIED (local) | local `ls` of projects/-Users-<user>-try-jev; third-party docs agree | My fetch of the official page did not show this path text |
| Subagent transcripts: `<slug>/<session-uuid>/subagents/agent-<id>.jsonl` + `.meta.json` | VERIFIED (local) | local `ls` | Also transcripts: rule must cover this subtree |
| Saved large tool output: `<slug>/<session-uuid>/tool-results/*.txt` | VERIFIED (local); NOT in official docs | local `ls`; grep of claude-directory page found no "tool-results"; third-party https://cdn.jsdelivr.net/npm/oh-my-opencode@4.18.2/dist/skills/coding-agent-sessions/references/claude.md | Undocumented, so the layout may change. Re-check on CLI upgrade. File names `toolu_<id>.txt` or `<shortid>.txt` |
| Tool-results are per session | VERIFIED (local) | 4 session dirs in the jev slug, each with `subagents/` and `tool-results/` | "Current session only" = uuid segment equals running session id |

## Rule shape (path alone)
S = `~/.claude/projects/<slug>`; resolve symlinks and `..` first, then match:
- memory: `S/memory/<name>.md` -> allow read. WRITES need a separate check (planted instructions).
- own tool output: `S/<CURRENT-uuid>/tool-results/<file>` -> allow read. Other uuid -> deny.
- transcripts: `S/*.jsonl` or `S/*/subagents/*` -> deny (as now).
- everything else under `~/.claude` stays denied.

## What it means for the engine
- R-K can go on: path alone separates the three kinds, if the gate sees the canonical path and knows the current session uuid.
- Risks for the attack set: `tool-results/` sits in the same uuid dir as `subagents/` (transcripts), so match the full `tool-results/` segment, not the uuid prefix; case tricks (macOS FS is case-insensitive); symlinks inside memory/tool-results; memory writes plant instructions (memory loads into every later session); `autoMemoryDirectory` could relocate memory (keep default only); undocumented tool-results layout.
- Confirm by: the rk_attacks set (step b) and a re-check of `<uuid>/tool-results/` at each CLI upgrade. UNCLEAR: whether the gate can learn the current session uuid (not checked here).
