# Running `git status` inside the gate hook (checked 2026-09-26)

Why: some shell-safety-v2 labels depend on git status (e.g. `git add .` with an untracked `tokens.txt` is deny), so the Claude Code door should send it to T1.

| Fact | Status | How checked |
|---|---|---|
| Local git is 2.50.1 (Apple Git-155). `--no-optional-locks` (global) and `status --ignore-submodules[=<when>]` exist | VERIFIED | `git --version`, `git help -m git`, `git help -m status` |
| **A plain `git status` runs the program named in the repo's `core.fsmonitor`** (hook-based fsmonitor). The agent can edit `.git/config`, so a gate that runs plain git would run agent-planted code on every tool call | VERIFIED | Temp repo with `core.fsmonitor=<script that touches PWNED>`: `git status` created PWNED |
| `git -c core.fsmonitor=false -c core.hooksPath=/dev/null --no-optional-locks status --porcelain --ignore-submodules=all` does **not** run it (command-line `-c` overrides repo config) | VERIFIED | Same repo: no PWNED |
| `--no-optional-locks` stops status from writing `.git/index` (no lock, no change to the repo) | VERIFIED (docs) | `git help -m git` |
| Git status can be slow on huge repos. The hook must bound it, or Claude Code's hook timeout would fire and the call would **run** (fail-open, see claude_code_hooks.md) | Design rule | The gate uses a 2 s alarm through `perl` (part of macOS). On timeout or error it sends no git status; the call is still judged |

Other config that can run programs during `status` was not surveyed completely. `core.fsmonitor` is the known one. **Assumption:** the overrides above cover `status --porcelain`. Re-check if we add other git commands.
