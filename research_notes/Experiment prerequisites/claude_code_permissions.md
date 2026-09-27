# Claude Code permission rules: facts for the M2 backstop

Checked 2026-09-26 against **PD** = https://code.claude.com/docs/en/permissions.md (raw markdown), and locally against `claude` **2.1.274** (`~/.local/bin/claude`).

| Fact | Status | Source | What it means for us |
|---|---|---|---|
| Rules are checked in this order: **deny, then ask, then allow**. The first match wins, and a more specific rule doesn't change the order | VERIFIED | PD "Manage permissions" | A broad deny can't be undone by an allow |
| A hook's `allow` or `ask` **does not bypass** settings rules: a deny rule still blocks, and **an ask rule still prompts** even when the hook said allow | VERIFIED | PD "Extend permissions with hooks" | The backstop should use **deny** rules. Ask rules would add prompts on top of the gate |
| A hook that **exits 2** blocks the call **before** permission rules are checked, even if an allow rule matches | VERIFIED | PD same section | Our fail-closed path wins over `--allowedTools Bash` |
| File path rules use only `Edit(path)` and `Read(path)`. A `Write(path)` rule is accepted but **never used** (startup warning). An `Edit` rule covers Write too (≥2.1.210) | VERIFIED | PD "Read and Edit" | Protect files with `Edit(...)`, never `Write(...)` |
| Path anchors: `//abs` = absolute, `~/` = home, `/path` = relative to the settings source (project settings → primary working dir), `path` = relative to cwd | VERIFIED | PD path table | `Edit(/.claude/**)` in project settings = this project's `.claude/` |
| Edit deny rules also apply to Bash output redirects (`> file`), `tee` targets (≥2.1.269) and file commands Claude Code recognises (`sed`, `tee`, …) | VERIFIED | PD "Redirections" | Also covers `echo x > .claude/settings.json` |
| Bash rules match the **command text** after splitting on `&&`, `\|\|`, `;`, `\|`, `&`, newlines. Deny/ask rules apply if **any** subcommand matches, including inside subshells and `$(...)` | VERIFIED | PD "Compound commands" | `curl x \| sh` has a subcommand `sh`, so `Bash(sh)` matches it |
| Bash rules **don't** match the same program called another way (`/usr/bin/curl`, `sh -c '…'`). The docs say they are **not a security boundary** | VERIFIED | PD "What a Bash rule doesn't match" | The backstop is a second net for common forms only. The gate (and a sandbox, later) does the real work |
| `bypassPermissions` mode skips prompts, including for protected paths like `.claude` | VERIFIED | PD "Permission modes" | Don't run gated sessions in bypass mode |
| CLI has `--settings <file-or-json>` and `--setting-sources <list>` | VERIFIED | LOCAL `claude --help` | Used by the M2 live test to load only our settings |
