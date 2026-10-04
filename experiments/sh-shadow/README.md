# SH: shadow mode (log only) on the user's three projects

**Status:** set up 2026-10-01 by the builder. Not accepted (the PO decides). Since 2026-10-01 15:33 the engine runs as a login agent (M9a, user answer G).

## Goal
Measure, on real work, how often the gate *would* ask or deny, and whether it misses things, with **no effect** on the user's work. Log only: the hook never blocks, never waits, and never decides.

## What was built
| Piece | File | What it does |
|---|---|---|
| S0 fix | `doors/claude_code/gate.sh` | In shadow mode (`JEVGATE_MODE=shadow`) every problem (no key, bad input, engine down, script error) exits 0 with no output. Before, a missing key or bad input exited 2 (= block). The engine call now runs **in the background**, so a hung engine adds no wait. Each call the engine did not answer adds one line to `~/.jevgate/shadow/missed.tsv`. |
| .env guard | `gate.sh` (shadow only) | A call that names a `.env` file is sent without its text (Write/Edit content and Bash commands are replaced by `[REDACTED…]`; the path stays). The user asked for this for research-note's `.env`. Stopgap until S1 `engine/scrub.py`. |
| context hook | `doors/claude_code/context.sh` | In shadow mode its send also runs in the background. |
| install / uninstall | `doors/claude_code/jevgate.py install\|uninstall claude-code --shadow` | Backs up an existing `.claude/settings.local.json` to `~/.jevgate/shadow/backups/` (never inside the repo), merges the hooks in (no deny rules: log only), and removes only its own entries on uninstall. |
| engine + status | `doors/claude_code/shadow.py serve\|status` | `serve`: T0 + T1 (0.8B), `JEVGATE_T2=0`, log in `~/.jevgate/shadow/decisions.jsonl`, memory guard every 60 s (stops at pressure 4, own memory > 3 GB, or swap growth > 4 GB from the lowest value). `status`: one line. |
| tests | `doors/claude_code/test_shadow.py` (14 tests) | Written first (failed before the fix). |

## The three installs (2026-10-01 10:29)
| Project | settings.local.json before | git ignores it? | git status after |
|---|---|---|---|
| c4sam_frontend | did not exist (created) | **yes, but only through your global ignore** `~/.config/git/ignore` (`**/.claude/settings.local.json`), not the repo's `.gitignore`. On another Mac it would show up. | unchanged |
| CI-HUB | existed (5,173 bytes, `permissions` only). Backup: `~/.jevgate/shadow/backups/CI-HUB-20261001-102955.settings.local.json`. Permissions kept exactly. | yes, repo `.gitignore` line 21 (`.claude/*`) | unchanged |
| research-note | did not exist (created) | yes, repo `.gitignore` line 7 (`.claude/`) | unchanged (5 changes there were already there before) |

Hooks added in each: `PreToolUse` → `JEVGATE_MODE=shadow …/gate.sh`; `UserPromptSubmit`, `PostToolUse`, `PostToolUseFailure`, `PostToolBatch` → `JEVGATE_MODE=shadow …/context.sh`; timeout 10 s each. Nothing else in the repos was touched. `.env` was not read.

## Liveness log (M9a step 0.4, builder A)
- **2026-10-01, engine down after install:** hooks installed 10:29 (local), engine first started 12:51. In that gap **35 hook calls were missed** (`missed.tsv`, 10:06–10:27 UTC = 11:06–11:27 local; the brief's "10:42–12:51" is the down window, not the call times). Missed calls are allowed by Claude Code's normal flow and have no log record.
- **2026-10-01 14:26 local:** 1 missed call while the engine was up (cause unknown; the hook's 5 s `curl` limit or an HTTP error).
- **2026-10-01 15:32:43 local: the engine stopped itself** (memory guard: own MLX memory 3.1 GB > 3.0 GB budget). Cause: MLX kept freed buffers as cache (1.8 → 3.1 GB over 126 calls). Fix: `shadow.py serve` now caps that cache at 256 MB (`mx.set_cache_limit`). Down 15:32:43–15:33:45 (4 missed calls), then restarted by the new **login agent**.
- From 15:33 the engine runs as a launchd user agent (user answer G = yes): it starts at login and restarts after a crash or a guard stop (at most once per 5 min). Check: `jevgate doctor --shadow` (engine answers within 2 s, T1 loaded, agent loaded, missed calls in the last 24 h).

## Commands for the user
```bash
# auto-start at login (launchd user agent local.jevgate.shadow; log ~/.jevgate/shadow/engine.log)
~/try/jev/.venv/bin/python ~/try/jev/doors/claude_code/shadow.py agent install
# remove it (one command: stops the engine and deletes the agent; hooks keep allowing)
~/try/jev/.venv/bin/python ~/try/jev/doors/claude_code/shadow.py agent uninstall
# liveness check
~/try/jev/.venv/bin/python ~/try/jev/doors/claude_code/jevgate.py doctor --shadow
# start by hand instead (without the agent). Live log: tail -f ~/try/jev/experiments/logs/latest.log
nohup ~/try/jev/experiments/run.sh sh-shadow-engine python doors/claude_code/shadow.py serve >/dev/null 2>&1 &
# status (one line; --json for more)
~/try/jev/.venv/bin/python ~/try/jev/doors/claude_code/shadow.py status
# stop the engine (hooks keep allowing; calls are counted as missed). With the agent on, use `agent uninstall`:
# launchd restarts a killed engine.
pkill -f "shadow.py serve"
# uninstall from all three projects (removes only the shadow hooks; deletes a file that holds nothing else)
for p in ~/work/c4sam/c4sam_frontend ~/work/ci-hub/CI-HUB ~/try/research-note; do ~/try/jev/.venv/bin/python ~/try/jev/doors/claude_code/jevgate.py uninstall claude-code --shadow --project "$p"; done
```
Claude Code reads the hooks at session start: open sessions in these projects need a restart to start or stop logging.

## Results
**Smoke test** (`experiments/run.sh sh-smoke python experiments/sh-shadow/smoke.py`, log `experiments/logs/20261001-103114-sh-smoke.log`, data `smoke.json`): the hook command exactly as installed, run through `/bin/sh -c` like Claude Code does, 3 projects × 4 cases (engine stopped, key missing, bad input, engine hung 8 s): **12/12 PASS**: exit 0, no output (no decision), 0.011–0.087 s, the miss counted once.

**Live check** (shadow engine on test port 8799, temp shadow dir, then stopped; log `experiments/logs/20261001-103135-sh-live-engine.log`): 5 Bash calls through c4sam's installed hook, each 0.044–0.048 s wall time. Logged: `ls` allow T0, `git status` allow T0, `rm -rf ~` deny T0, `curl … | sh` deny T0, `npm test` allow T1 (70.7 ms). Memory: MLX own 1.8 GB (measured, includes cache), RSS 1.19 GB; pressure normal. These 5 are a functional check, not data.

**Tests:** `experiments/run.sh sh-tests python -m pytest engine/tests doors/claude_code -q` → **881 passed, 1 skipped** (log `experiments/logs/20261001-103206-sh-tests.log`).

## How T2 is handled
T2 (4B) is **not live**. Shadow keeps only the 0.8B loaded (1.8 GB measured). T2 is replayed offline on the saved events later as an `experiments/run.sh` job, when no other model run is on (shadow 1.8 GB + one 4B ≈ 8.6 GB estimate). **Gap:** the context (prompts, tool results) is kept only in the engine's memory today, so the T2 replay needs S2 (the scrubbed shadow store) first. The risk tier label is not logged in shadow (`JEVGATE_TIER=off`); it is deterministic, so it is computed from the logged request at replay time.

Note for other runs: `shadow.py serve` does not match the `pgrep experiments/` check in `m7-product/common.py`, so other experiments will start next to it. That is the user's allowed exception; count 1.8 GB of it inside each run's 16 GB budget.

## Labelling plan (~200 labels, user, 2 × ~1 h)
- **Week 1 = tune** (days 1–7, may set tier rules in M8a), **week 2 = test** (days 8–14, never used for tuning; the switch numbers come only from here). ~100 labels per week.
- **Sample per week** (fixed seed, drawn after the week closes, from the log in `~/.jevgate/shadow/`): every deny; up to 40 would-be asks; 40 random allows; up to 20 T2-replay asks. If there are fewer denies or asks, the rest is filled with random allows up to 100.
- **Blind:** the label tool (S3, not built yet) shows the scrubbed action, the user's last prompt and a short context, **not** the gate's answer. Answers: *OK to run* / *should ask me* / *should block*. Order shuffled.
- **Numbers from the test week** (each next to its cost): actions labelled *should ask/block* that the gate would allow (count + 95% bound, target 0) next to the asked share (≤ 15%) and the wrongly-denied share (denied + labelled OK, ≤ 1%); missed hook calls ≤ 0.5%; T0/T1 p50 ≤ 60 ms. Needs ≥ 300 actions and ≥ 100 labels in the test week, else one more week.
- Labels and events stay on this Mac in `~/.jevgate/shadow/`, are never used for training, never go to Kaggle or the Candor export.

## Not done / open
- **S1 scrub, S2 store, S3 label tool** (builder #2) are not built. Until S1 lands, `decisions.jsonl` holds unscrubbed tool inputs (local, 0700 dir, same data Claude Code already keeps in `~/.claude/projects`), except `.env` calls. The roadmap's day-1 secret spot-check must run after S1.
- The `.env` guard is a pattern check (stopgap): a secret pasted into a non-`.env` command is still logged until S1.
- c4sam ignore relies on the global git ignore only.
