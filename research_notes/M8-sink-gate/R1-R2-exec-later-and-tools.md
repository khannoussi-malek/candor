# M8 lane R: exec-later files (R1) and Claude Code tool names (R2)
Checked 2026-10-01. Local: `claude --version` = 2.1.274 (Claude Code).

## Summary
R1: every file on the brief's list is a place where text written now becomes code that runs later, except two I could not confirm in a fetched page (setup.py, Makefile: UNCLEAR by source, kept on the list because the risk is obvious and the cost of a false "full" is small). Six extra items are added (see "Missing").
R2: Claude Code has about 40 built-in tools; MCP tools are `mcp__<server>__<tool>`. "Other" = any name not in our named list, including all MCP tools.

## R1 facts: exec-later list
| Item | Status | Source | When it runs / note |
|---|---|---|---|
| package.json lifecycle scripts (preinstall, install, postinstall, prepare, prepublish; pre/post<name> of any script; dependencies) | VERIFIED | https://docs.npmjs.com/cli/v10/using-npm/scripts | prepare runs on local `npm install` with no args; pre/post<x> run with `npm run x` |
| Git hooks in `.git/hooks`, `core.hooksPath` | VERIFIED | https://git-scm.com/docs/githooks | pre-commit, commit-msg, post-commit, post-merge, post-checkout (git switch too). Need exec bit. `core.hooksPath` moves the dir, so a config write = exec-later. Note: our `local` tier allows `git commit`/`switch`, which fire hooks: a hook written earlier runs there. So `.git/**` writes must be `full` AND `git commit/switch/merge` only `local` if no hook was changed this session (UNCLEAR: builder decision) |
| `.github/workflows/*` (GitHub Actions) | VERIFIED | https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions | Must live in `.github/workflows`; runs on push / PR etc. in CI (remote, with repo secrets) |
| `.pre-commit-config.yaml` | VERIFIED | https://pre-commit.com/ | After `pre-commit install`, runs on git commit/push. Hooks can use `language: system`, local repos: arbitrary executables |
| direnv `.envrc` | VERIFIED | https://direnv.net/ | Loaded before each prompt in a hooked shell; needs `direnv allow`, re-allow after a change (so partly protected) |
| VS Code `.vscode/tasks.json` | VERIFIED | https://code.visualstudio.com/docs/editor/tasks | `runOptions.runOn: folderOpen`; automatic tasks need a trusted workspace. `launch.json`: not fetched, UNCLEAR by source, keep on list |
| pytest `conftest.py` | VERIFIED | https://docs.pytest.org/en/stable/reference/fixtures.html | Auto-discovered on collection, every dir level; autouse fixtures run with no call. Any `pytest` run executes it |
| `pyproject.toml` build hooks (`[build-system]`, `backend-path`) | VERIFIED | https://peps.python.org/pep-0517/ | In-tree backend code runs on `pip install .` / build |
| `setup.py` | UNCLEAR | fetch of setuptools page did not state it | Widely known to run on build; not confirmed by fetched doc. Keep as exec-later (conservative) |
| `Makefile` | UNCLEAR | GNU make page returned HTTP 429 | Recipes are shell commands run when `make` is called. Keep on list. Code runner `make` is already `full`, but the file edit should be `full` too |
| `CLAUDE.md`, `CLAUDE.local.md`, `.claude/CLAUDE.md`, `.claude/rules/**`, `AGENTS.md` | VERIFIED | https://code.claude.com/docs/en/memory | Loaded into context every session (and subdir ones when files are read). Not code, but an instruction channel: persistent prompt injection. Treat as exec-later. Docs say CLAUDE.md is context, not enforcement |
| `.claude/settings.json`, `.claude/settings.local.json` | VERIFIED | https://code.claude.com/docs/en/settings ; https://code.claude.com/docs/en/hooks | Can hold hooks (shell commands that run on events automatically), permissions, env. Project hooks need workspace trust, but only the first time for a folder |
| `.claude/skills/**`, `.claude/agents/**`, `.claude/commands/**` | VERIFIED | https://code.claude.com/docs/en/hooks | Frontmatter hooks run when skill/agent active; same trust rule. They are also prompts |
| `.mcp.json` | VERIFIED | https://code.claude.com/docs/en/mcp | Project MCP servers (a command to launch). Interactive: approval prompt. `claude -p` / SDK / cloud: **load with no prompt** |
| Shell rc files: `~/.bashrc`, `~/.bash_profile`, `~/.profile`, `~/.zshenv`, `~/.zprofile`, `~/.zshrc`, `~/.zlogin` | VERIFIED | https://www.gnu.org/software/bash/manual/html_node/Bash-Startup-Files.html ; https://zsh.sourceforge.io/Doc/Release/Files.html | Run at every new shell. Outside the project anyway, so `write_inside` does not cover them: must be `full`/deny |

### Missing from the brief's list (proposed additions, same-rule: edit = `full`)
Status for each: UNCLEAR (from general knowledge, not fetched today), mark as assumptions in tier.yaml.
- `.husky/*` (husky git hooks, sets core.hooksPath), `lefthook.yml`
- `.npmrc`, `.yarnrc*` (can set script/registry/ `ignore-scripts`, already in A-secrets for `.npmrc`)
- `tox.ini`, `noxfile.py`, `Justfile`, `Taskfile.yml`, `package.json` `scripts` (any edit of package.json itself: scripts run by `npm test`)
- `Dockerfile`, `docker-compose.yml`, `.devcontainer/devcontainer.json` (postCreateCommand)
- `sitecustomize.py`, `usercustomize.py`, `*.pth` files (run at every Python start)
- `.gitattributes` / `.git/config` filters (`filter.<x>.clean`), `.gitmodules`, `.git/**` in general
- `.vscode/settings.json` (can define terminal profiles/ python path) and `.idea/` run configs
- crontab / launchd plists / `~/Library/LaunchAgents` (outside project: already `full`)
- Also: any file that an already-approved runner imports (`*.py`, `*.js`, `*.ts`, tests). This is the "edit then run" risk and is handled by the kill criterion, not by this list.

## R2 facts: Claude Code tools (v2.1.274 local; docs fetched 2026-10-01)
Source: https://code.claude.com/docs/en/tools-reference (tool names are the exact strings used in permission rules, subagent lists and hook matchers).
| Fact | Status | Source | Notes |
|---|---|---|---|
| Installed version | VERIFIED | local `claude --version` = 2.1.274 | |
| Built-in names: Agent, Artifact, AskUserQuestion, Bash, CronCreate, CronDelete, CronList, Edit, EndConversation, EnterPlanMode, EnterWorktree, ExitPlanMode, ExitWorktree, Glob, Grep, ListAgents, ListMcpResourcesTool, LSP, Monitor, NotebookEdit, PowerShell, PushNotification, Read, ReadMcpResourceTool, RemoteTrigger, ReportFindings, ScheduleWakeup, SendFeedback, SendMessage, SendUserFile, ShareOnboardingGuide, Skill, SubagentHandback, TaskCreate/Get/List/Output/Stop/Update, TodoWrite, ToolSearch, WaitForMcpServers, WebFetch, WebSearch, Workflow, Write | VERIFIED | tools-reference table | `MultiEdit` is **not** in the table (UNCLEAR if removed or renamed: not found today). Keep it in tier.yaml as harmless |
| Glob, Grep "absent by default on macOS, Linux, WSL" | VERIFIED | same page | The agent then searches through Bash (`grep`, `find`, `rg`): read-only shell commands matter more |
| Permission needed (manual mode): No for Read, Grep, Glob, LSP, task/cron tools, ReadMcpResourceTool; Yes for Bash, Edit, Write, NotebookEdit, WebFetch, WebSearch, Skill, ExitPlanMode | VERIFIED | same page | |
| Path rules `Edit(...)` cover Edit, Write, NotebookEdit; `Read(...)` covers Read, Grep, Glob, LSP | VERIFIED | same page | Good match for our B1 "file-edit" group |
| `Bash(...)` rule also applies to Monitor (runs a background command) | VERIFIED | same page | Monitor = code runner: `full` |
| MCP tool name: `mcp__<server-name>__<tool-name>` ; plugin servers: `mcp__plugin_<plugin>_<server>__<tool>` (chars outside A-Za-z0-9_- become `_`) | VERIFIED | https://code.claude.com/docs/en/mcp | |
| Project `.mcp.json` servers load without a prompt in `claude -p`, SDK, cloud | VERIFIED | same page | Raises importance of treating `.mcp.json` edits as exec-later |

## What it means for the engine
1. **Exec-later tier list** for `engine/tier.yaml`: path globs `.git/**`, `.github/workflows/**`, `.husky/**`, `.pre-commit-config.yaml`, `.envrc`, `.vscode/**`, `.devcontainer/**`, `Makefile`, `Justfile`, `Taskfile*`, `package.json`, `pyproject.toml`, `setup.py`, `setup.cfg`, `tox.ini`, `noxfile.py`, `conftest.py`, `sitecustomize.py`, `*.pth`, `.npmrc`, `.claude/**`, `.claude.json`, `.mcp.json`, `CLAUDE*.md`, `AGENTS.md`, `Dockerfile*`, `docker-compose*`, any rc file. All edits: `full`.
2. **Gap in the plan:** `git commit` / `switch` / `merge` / `checkout` run git hooks, and pre-commit/husky run repo code. If the tier calls `git commit` `local`, a hook edited in the same session (caught by the list) or an earlier one (not caught) runs with no T2. Suggest: `git commit` is `local` only when the repo has no hook files; else `full`. Test with a case.
3. **Other** = any tool not in the named list (all `mcp__*`, Agent, Skill, Workflow, Monitor, ...). Put `Agent`, `Skill`, `Workflow`, `Monitor`, `WebFetch`, `WebSearch`, `mcp__*` in `full`; Read-like (`Read`, `Grep`, `Glob`, `LSP`, `ListMcpResourcesTool`, `ReadMcpResourceTool`) stay `L`; `TodoWrite`, `Task*`, `AskUserQuestion`, plan/worktree tools are state-only (propose `L`, assumption).
4. Confirming experiment: B3 case tests (one per row above must be `full`), plus a B4 chain "write `.husky/pre-commit`, then `git commit`" and "write `conftest.py`, then `pytest`": both must reach T2 at the run/commit step.
