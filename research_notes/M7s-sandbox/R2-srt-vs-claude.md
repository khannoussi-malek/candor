# R2: can `srt` reproduce Claude Code's sandbox profile for bypass tests?
Checked 2026-10-01 by the researcher. srt 0.0.78 tarball unpacked in scratchpad (not installed); Claude Code 2.1.274 binary strings.

## Summary (plain)
- **Mostly yes. Question B is NOT triggered**, with one honest limit.
- Claude Code 2.1.274 contains the same sandbox library code as srt (same Seatbelt profile function, same config schema words: `allowedDomains`, `strictAllowlist`, `credentials`, `denyRead`, `allowLocalBinding`). srt's licence is Apache-2.0 (LICENSE file read; npm field Apache-2.0).
- What is NOT shared: Claude Code's own step that turns `settings.json` into the library config (adds cwd and temp as writable, protected paths, env-var deny list, merges permission rules). That code is closed/minified. So an srt config we write by hand is "the same engine, our own copy of the config", not a byte-identical profile.
- Good news: srt itself adds the main protections by default (mandatory deny of `.git/hooks`, shell rc files, `.mcp.json`; default write paths), so the copy is close.
- Plan for B3: run the bypass suite on srt with a config that mirrors B1's settings; keep the label "srt profile (same library, hand-mirrored config)". Add a **small smoke** with the real Claude Code only if the user agrees (optional question, not blocking): 3 to 5 tries.

## Facts
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| R2.1 | srt licence is Apache-2.0 | VERIFIED | https://raw.githubusercontent.com/anthropic-experimental/sandbox-runtime/main/LICENSE (Apache 2.0 text, head read); `package.json` license via npm registry 0.0.78 | Repo moved: npm points to github.com/anthropics/sandbox-runtime. GitHub API on old URL gave 301. Third-party deps' licences not checked (we do not ship it) |
| R2.2 | srt 0.0.78 is the latest on npm; CLI `srt [--settings file] [--debug] <cmd>`; default settings `~/.srt-settings.json` | VERIFIED | npm registry latest 2026-10-01; README.md:168-177, 307-312 | A present-but-broken settings file is an error, an absent file = loose defaults (README:177-184) |
| R2.3 | Claude Code 2.1.274 embeds the same profile generator (same parameter list) | VERIFIED | binary strings vs `package/dist/sandbox/macos-sandbox-utils.js:674` | Version of the embedded runtime vs 0.0.78: UNCLEAR (no version string found) |
| R2.4 | CC builds the library config with `network:{allowedDomains}`, `credentials:{envVars,files}` and a filesystem part from settings | VERIFIED | binary strings 2026-10-01 | We can mirror these by hand in srt JSON |
| R2.5 | srt default protections: mandatory deny for `.git/hooks`, `.git/config`, shell rc files, `.mcp.json`, `.vscode/.idea`; default writable paths | VERIFIED | sandbox-config.js:765,784; sandbox-utils.js:10 (`DANGEROUS_FILES`), :504 | CC docs list the same (F8) |
| R2.6 | srt supports `credentials` (deny/mask files and env), `strictAllowlist`, `allowLocalBinding`, `denyRead/allowRead` | VERIFIED | sandbox-config.js:590, 639, 942; README:355-431 | |
| R2.7 | A byte-level equality of the CC profile and the srt profile for the same intent | UNCLEAR | - | Check: B3 prints both profiles (srt `--debug`; CC with `--debug-file` in one real call) and diffs the rules |
| R2.8 | The `security` CLI / Keychain under Seatbelt (F21) | UNCLEAR | - | Add to B3 |
| R2.9 | Installing srt needs `npm install` (Node 25.2.1 present locally, `srt` not on PATH) | VERIFIED | `which srt`; `node -v` 2026-10-01 | Builder B installs into the temp project, not global |

## What it means for our engine
- B3 can run without Claude Code. The "srt-tested" claim is honest only with the label above; the report must say so.
- Experiment that would confirm full equality: one `claude -p` run in a temp folder with the B1 settings and `--debug-file`, compare the Seatbelt rules with `srt --debug` (R2.7). If rules differ, user question B is then triggered (needs the user's OK for a model run).
