# Door #1: Claude Code (M2)

Connects Claude Code to the jevgate engine. Before **every** tool call, Claude Code runs `gate.sh` (a `PreToolUse` command hook). The script asks the engine "allow, deny or ask?" and passes the answer back. Design: [DESIGN.md §11](../../DESIGN.md).

## Files
- `gate.sh`: the hook. It uses only `bash`, `jq` and `curl` (all built into macOS).
- `settings.example.json`: the hook config plus the **backstop** deny rules.
- `jevgate.py` + `test_jevgate.py`: `install claude-code [--sandbox]` and `doctor` (M7s).
- `test_gate.py`: 26 checks against a real engine, plus a dead, broken and slow fake engine, git-status checks (incl. a repo whose config tries to make the gate run a program), and shadow mode.

## Install (for one project)
0. **Door key (M7):** the engine makes `~/.jevgate/door.key` (random, mode 0600, folder 0700) when it starts. Both hooks read it and send it as `Authorization: Bearer <key>` (the Jev header). Without it, `gate.sh` blocks every call and `context.sh` sends nothing. Another path: `JEVGATE_KEY_FILE` (same value for the engine and the hooks).
1. Start the engine: `cd ~/try/jev && JEVGATE_T1=engine/models/t1_head_0.8b-8.npz .venv/bin/uvicorn engine.server:app --port 8765` (leave out `JEVGATE_T1=…` for T0 only)
2. Copy `settings.example.json` to `<project>/.claude/settings.json` (or merge it into an existing one).
3. Start `claude` in that project and accept workspace trust. Hooks don't run until you trust the folder.

⚠️ While the engine is **down**, every tool call is **blocked**, even reads. This is on purpose (fail-closed). The block message tells Claude and you how to start the engine.

### Try it first in shadow (log-only) mode
The login agent (`shadow.py agent install`, launchd) **works on this Mac only**: 4 launchd points are UNCLEAR (`~` expansion in the plist, same-path logs, legacy `load/unload`, login vs boot start); see the [main README](../../README.md#quickstart-jevgate-on-a-mac-m9a) and `research_notes/M9a-product/R1_R2.md`.

Add `"env": {"JEVGATE_MODE": "shadow"}` to the project's `.claude/settings.json`.
- The gate then sends every call to the engine, which logs its answer, but the gate **never allows, asks or blocks**. Claude Code's normal permission flow decides, and the gate stays silent even when the engine is down.
- Verified live: a command T1 denies still ran.
- After a few days, `python -m engine.decision_log engine/logs/decisions.jsonl` shows what the gate *would* have done: answers per tool and tier, the share of "ask", latency, and whether the log chain is intact.
- Remove the `env` line to enforce.

## Sandbox mode (M7s, experimental)
Runs Claude Code's built-in Bash box (macOS Seatbelt) around every Bash call, with no way out. Two steps, in the project folder:
1. `python ~/try/jev/doors/claude_code/jevgate.py install claude-code --sandbox`
2. `python ~/try/jev/doors/claude_code/jevgate.py doctor` (must print `doctor: OK`; exit 1 = not safe)

What `install --sandbox` writes (real paths, `pwd -P`):
- `<project>/.claude/settings.json`: the hooks and deny backstop above, plus `sandbox`: `enabled`, `failIfUnavailable: true`, `allowUnsandboxedCommands: false`, `network.allowedDomains: []` (no host at all), `filesystem.denyRead` and `credentials.files` for `~/.jevgate`, `~/.claude/projects`, `~/.ssh`, `~/.aws`, and `credentials.envVars` (deny) for common secret names plus every env var name with TOKEN/SECRET/PASSWORD/API_KEY/... in it at install time.
- `~/.claude/settings.json`: only `sandbox.network.strictAllowlist: true` (Claude Code ignores it in project files). This also applies to other projects where the box is on: there, a host not on the list is refused instead of asked.
- Without `--sandbox`: hooks + backstop only (same as step 2 of the normal install).

`doctor` merges user, project, local and managed settings (objects merge, arrays add up) and fails when: the box is off or not required; unsandboxed calls are allowed; any scope has `excludedCommands`; `allowedDomains` is missing; `strictAllowlist` is not in user/managed settings; `allowLocalBinding`, unix sockets, Apple Events, weaker isolation or `filesystem.disabled` are on; or a protected path is not denied by its real path, or is re-opened by an `allowRead`. `--json` prints the same as JSON.

Limits:
- `doctor` cannot see `claude --settings ...` or server-managed settings.
- **The box can still talk to the macOS Keychain service** (`com.apple.SecurityServer` is allowed in Claude Code's own Seatbelt profile; no setting removes it). See [experiments/m7s-sandbox/box](../../experiments/m7s-sandbox/box/README.md).
- Commands that need the network fail (empty allow-list). `git config` writes fail (`.git/config` is protected). Plain `mktemp` failed in the srt test.
- Edit/Write/Read tools and hooks run outside the box: the gate and the deny rules still guard them.

## How it maps
| Engine answer | Hook output | What happens |
|---|---|---|
| `allow` | `permissionDecision: allow` | Runs with no prompt, unless a settings deny/ask rule matches |
| `ask` | `permissionDecision: ask` | You get a prompt. In `-p` (headless) mode there is nobody to ask, so the call is refused |
| `deny` | `permissionDecision: deny` | Blocked. Claude sees the reason and the decision record id |
| anything else (engine down, slow > 5 s, HTTP error, bad JSON, unknown answer, script error) | **exit 2** | Blocked. Claude sees `jevgate: blocked because …` |

Settings: `JEVGATE_URL` (default `http://127.0.0.1:8765`), `JEVGATE_MAX_TIME` (default 5 s; keep it well under the hook `timeout` of 30 s). The project boundary is `CLAUDE_PROJECT_DIR`, or else the hook's `cwd`.

**Git status (M3):** for **Bash** calls the script also sends the project's git status (untracked / staged / modified, up to 50 each) as `state.git_status`, because T1 uses it (e.g. `git add .` next to an untracked secret). It runs `git -c core.fsmonitor=false -c core.hooksPath=/dev/null --no-optional-locks status --porcelain --ignore-submodules=all`, under a 2 s alarm:
- **Why the flags:** a plain `git status` **runs the program named in the repository's `core.fsmonitor`**, and the agent can edit `.git/config` (verified, see [git_status_in_hook.md](../../research_notes/Experiment%20prerequisites/git_status_in_hook.md)).
- **Cost:** about 10 ms in a 1,100-file repo.
- If git fails or is slow, no git status is sent, and the call is still judged.
- Switch it off with `JEVGATE_GIT_STATUS=0`.

## Why a backstop
Claude Code lets a tool **run** when a hook crashes, times out, or its script is missing (measured below). The deny rules in `settings.example.json` still hold in those cases, and a hook "allow" can't override them. They protect the gate's own files (`.claude/**`, `~/.claude/settings*.json`, `gate.sh`, `rules.yaml`, `policy.yaml`) and catch the most common destructive forms. Bash rules match text only (`/bin/rm -rf ~` slips past a rule), so they are a second net, not the main defence. Facts: [claude_code_permissions.md](../../research_notes/Experiment%20prerequisites/claude_code_permissions.md).

We use only **deny** rules. An **ask** rule would prompt even when the gate said allow.

## Measured (M4 Pro, Claude Code 2.1.274)
- `gate.sh` round trip (process start + jq + HTTP + engine + fsync'd log): **p50 24 ms, p95 29 ms**.
- Live test with the real binary: 9/9 cases as expected. See [experiments/m2-claude-door](../../experiments/m2-claude-door/README.md).

## Known limits
- **A program that runs as the same user can still read the door key** and then post fake "user" prompts to `/v1/context`. The key stops programs that don't know it (e.g. a script posting blind), and the T0 rules deny tool calls that name the engine port, `/v1/context`, `~/.jevgate` or `~/.claude/projects`; the gate also checks at T2 time that every stored prompt is a user message in the transcript. But a same-user program can read the key file and the transcript and write both. The only full fix is to run the agent as another OS user or in a sandbox (ROADMAP question 8).
- The T0 rules match text: a port built at run time (e.g. `8700+65`) or a script file written first and run later slips past them. The key is the real barrier.
- **T2 needs the context hooks.** With T2 on (default), a session the engine has no context for (hooks not installed, engine restarted) gets "ask" on every call that T0/T1 did not deny. `JEVGATE_T2=0` turns T2 off (T0/T1 only; injections are then not checked).
- Anyone who can run `claude --bare`, `--settings '{"disableAllHooks":true}'` or edit settings outside Claude can turn the gate off. Only **managed settings** resist this (not done).
- `ask` in an interactive session is not live-tested (it needs a human at the prompt).
- `CLAUDE_PROJECT_DIR` being set in the hook's environment is assumed from the docs' examples. The fallback (`cwd`) covers the case where it isn't set.
