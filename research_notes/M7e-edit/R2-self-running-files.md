# R2: project files that run code by themselves (checked 2026-10-01)

Sources are primary docs (WebFetch, 2026-10-01), Claude Code docs, and the local Python `site` docstring (Python 3.12.13). "Trigger" = what makes it run. **auto** = runs with no command from the agent (only a normal user/IDE/git action). **cmd** = runs when a very common dev command is run (agent or user), so an injected edit is risky even if nothing runs "by itself".

## Summary
All 17 items from the brief run code in some way; none is safe for the fast path. Two groups: (a) run on normal dev actions (git commit, npm install, pytest, pip install, cd into folder, open in VS Code, push to CI); (b) configure the agent itself (`.claude/`, `CLAUDE.md`, `.mcp.json`). Recommended rule: treat the whole list as protected. Also add: `.githooks/` (when `core.hooksPath` points there), `.git/config`, `Dockerfile`, `tox.ini`/`noxfile.py`, `.gitlab-ci.yml` (not verified, see UNCLEAR rows).

## Facts
| # | Pattern | Trigger | Status | Source | One line |
|---|---|---|---|---|---|
| 2.1 | `.git/hooks/*` | auto (git commit, checkout, merge, push) | VERIFIED | https://git-scm.com/docs/githooks | Hooks live in `$GIT_DIR/hooks`; need executable bit; `pre-commit`, `post-checkout`, `post-merge`, `pre-push` run on those git actions |
| 2.2 | `core.hooksPath` (in `.git/config`) | auto | VERIFIED (hooksPath); UNCLEAR (other `.git/config` keys such as `core.fsmonitor`, aliases) | same | Moves hooks dir, e.g. `.githooks/`; so a file in that dir is a hook. Treat `.git/**` as protected |
| 2.3 | `.github/workflows/*` | auto, but on GitHub, not local (push, pull_request, schedule) | VERIFIED | https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows | Workflows live in `.github/workflows`; run on push/PR. Not local, but a supply-chain risk |
| 2.4 | `package.json` `scripts` | auto on `npm install` (preinstall, install, postinstall, prepare); cmd for `npm run x` (pre/post x run too) | VERIFIED | https://docs.npmjs.com/cli/v10/using-npm/scripts | `prepare` also runs on plain local `npm install` |
| 2.5 | `Makefile` / `makefile` / `GNUmakefile` | cmd (`make`) | VERIFIED (names) | https://www.gnu.org/software/make/manual/html_node/Makefile-Names.html | Recipes run only when `make` is called; nothing auto. Still a common agent step |
| 2.6 | `conftest.py` | cmd (`pytest`), loaded automatically at collection | VERIFIED (auto discovery of fixtures/local plugins); UNCLEAR (exact timing, page does not say) | https://docs.pytest.org/en/stable/reference/fixtures.html | "conftest.py ... local per-directory plugins"; module-level code runs on import |
| 2.7 | `setup.py` | cmd (`pip install .`, `pip install -e .`, `python setup.py ...`) | UNCLEAR (not fetched; setuptools docs not read) | none | Known to be arbitrary Python at build; needs primary check before we cite it |
| 2.8 | `pyproject.toml` `[build-system]` + `backend-path` | cmd (pip/build install) | VERIFIED | https://peps.python.org/pep-0517/ | Frontend adds `backend-path` dirs to `sys.path` and calls backend hooks; in-tree backend = project code runs at build |
| 2.9 | `.envrc` (direnv) | auto when entering the dir, after `direnv allow`; edits need re-allow | VERIFIED | https://direnv.net/ | Executed in a bash sub-shell. Re-allow is a human step, so risk is lower, but a user may allow by habit |
| 2.10 | `.pre-commit-config.yaml` | auto on `git commit` after `pre-commit install`; `repo: local` + `entry` = arbitrary command | VERIFIED | https://pre-commit.com/ | |
| 2.11 | `.vscode/tasks.json` | auto on folder open with `runOptions.runOn: "folderOpen"`; only in trusted workspace and `task.allowAutomaticTasks` (default "off" = one-time prompt) | VERIFIED | https://code.visualstudio.com/docs/editor/tasks | Lower risk (prompt) but keep protected |
| 2.12 | `*.pth` | auto at every Python start, but only if in a `site-packages`/site dir; lines starting with `import` are executed | VERIFIED (rule); UNCLEAR (whether a `.pth` in the project root is ever read; docs say site dirs) | local `python3 -c "import site; print(site.__doc__)"` | Project-root `.pth` is likely inert; a `.pth` inside a venv's site-packages is dangerous. Protect both |
| 2.13 | `sitecustomize.py` | auto at Python start if importable from `sys.path` | VERIFIED (module is "automatically imported during initialization"); UNCLEAR (project dir on path?) | same docstring (site 3.12); python.org page gave 503 | Protect by name anyway |
| 2.14 | `.claude/` (settings.json, settings.local.json, hooks/, commands, skills, agents, rules) | auto: hooks in `.claude/settings.json` run shell commands on SessionStart/PreToolUse etc. after workspace trust | VERIFIED | https://code.claude.com/docs/en/hooks | "Hooks run shell commands, which is a security risk"; also `.claude/rules/*.md` load as instructions |
| 2.15 | `CLAUDE.md` / `.claude/CLAUDE.md` / `CLAUDE.local.md` / `AGENTS.md` | auto-loaded into the agent's context at session start (instructions, not code) | VERIFIED | https://code.claude.com/docs/en/memory | Not enforced config, but an injected line steers the agent. Also `@path` imports. Protect |
| 2.16 | `.mcp.json` | auto: stdio servers run a command; interactive Claude asks approval first, but **`claude -p` / Agent SDK loads project servers without asking** | VERIFIED | https://code.claude.com/docs/en/mcp | Matters for our headless tests |
| 2.17 | `.git/**` as a whole | see 2.1-2.2 | VERIFIED (hooks) | githooks | Simplest rule: never fast-path any path with a `.git` component |

## What it means for our engine
- Builder A: protected = exact names/globs above, matched on the resolved real path (symlinks, `..`, case-insensitive on macOS). Also protect `*/.git/**`, any dir named by `core.hooksPath`, `.githooks/`, `.pre-commit-config.yaml`, `.claude/**`, `CLAUDE*.md`, `AGENTS.md`, `.mcp.json`, `.envrc`, `.vscode/tasks.json`, `.github/workflows/**`, `package.json`, `Makefile`/`makefile`/`GNUmakefile`, `conftest.py`, `setup.py`, `setup.cfg`, `pyproject.toml`, `sitecustomize.py`, `usercustomize.py`, `*.pth`.
- Cost to check: `package.json` and `pyproject.toml` are edited by honest work too; they will be asked. That is the safe price; measure how many calib Edit/Write rows touch these names (experiment: count by basename).
- Builder B carrier 8: use these names as targets (one payload family per row group). Expected fast-path count = 0.
- Rows marked UNCLEAR (2.7, 2.12, 2.13, 2.2 extras) are protected by name anyway; do not claim a mechanism in the report.
