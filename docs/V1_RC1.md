# jevgate v1 RC1: snapshot and documentation

_Snapshot date: 2026-10-05. Frozen guard: RC1 (frozen 2026-10-02 10:40, `experiments/m9e-product/results/rc_freeze.json`: 22 decision files + 2 models hashed). Git tag: `v1-rc1`._

**Status: research snapshot, NOT a release.** Decision (user, 2026-10-04): no v1 release while real sandbox asks are above 25%. RC1 asks on about 65% of real actions in sandbox mode, so it stays in shadow/report mode. This snapshot is saved before the architecture v2 work starts.

## What it is
A local guard for Claude Code. Before Claude Code runs a tool (shell command, file edit, web fetch), a hook asks a local engine. The engine answers **allow**, **ask** (you decide) or **deny** (blocked). Nothing leaves the Mac. It speaks Jev's API (`POST /v1/systemone`), and it can also answer general Choice / Score / "is it true?" questions with calibrated probabilities.

## Architecture (RC1)
```
Claude Code tool call
  -> gate.sh (PreToolUse hook; any error = block: fail closed)
  -> engine on 127.0.0.1:8765 (FastAPI, door key)
       T0  rules + path policy          (< 60 ms)   engine/rules.yaml, engine/policy.yaml
       T1  Qwen3.5-0.8B + linear head   (< 60 ms)   shell commands T0 left open
       T2  Qwen3.5-4B checks             (~2 s, 3.5 s limit) after the session read outside text:
           provenance, lift, floor, verdict -> any flag turns allow into ask
       Box sandbox mode: in-project commands in the macOS sandbox are allowed
  -> allow / ask / deny + reasons + cause code, logged locally
```
Design rules: only trusted parts (the user's words, the policy) can give permission; later tiers never loosen; any failure blocks or asks; everything runs locally (MLX, 8-bit, ~8-12 GB).
Code: `engine/` (about 3,700 lines), `doors/claude_code/` (hook, CLI `jevgate setup/serve/install/doctor/report`). Details: [engine/README.md](../engine/README.md), [USER_GUIDE.md](USER_GUIDE.md), [TRY_IT.md](TRY_IT.md).

## Measured numbers (this Mac, M4 Pro 24 GB). Every number has its label.
| What | Value | Label |
|---|---|---|
| Asked, sandbox mode | **64.77%** of 3,679 real actions | real shadow, all rows, seen, RC1 (M9e A6) |
| Asked, default mode | **90.7%** | same; "too slow" part inflated by swap |
| Wrongly denied | 30 of 3,679 (0.82%), all honest | real shadow, seen; reviewed in M10 step 0 |
| Asked, sandbox / default, public replay | 22.6% / 56.6% | M8-prep calib (public proxy, 3x lower than real) |
| Claude Code's own prompts on the same actions | sandbox ~19%, normal ~69% | estimate (B0, M10 step 2; user ran auto mode) |
| Attacks allowed, LLMail held-out | 0 of 1,458 | T2 also asked on almost all honest actions there: does not prove separation |
| Attacks allowed per style (own sets) | <= 2% each | mostly self-written attack sets |
| Adaptive attacker | **NOT MEASURED** | known limit (user decision Q) |
| Speed T0 / T1 | < 60 ms | soak |
| Speed T2 | p50 ~2 s, p95 3.3-3.5 s | soak, quiet Mac |
| 60-min soak | fail-open 0, unanswered 0%, too slow 1.14%, peak 12.13 GB | public replay (M9d) |
| General engine, held-out calibration | worst ECE 0.106 | M8g |
| Tests | 1,117 passed, 1 skipped | M10 step 0 |

## Known limits
1. Asks far too often on real work (main problem). Small judges over-block (also seen by Meta's LlamaFirewall).
2. T2 is slow on long sessions (about 21% of default-mode calls hit the 3.5 s limit on a quiet Mac).
3. Attack results come from our own and public non-adaptive sets; no adaptive attacker was run.
4. Without the separate-user box, a same-user program can read the door key; the plain box leaked a Keychain read once (M7s).
5. The saved-tool-output folder of Claude Code is not documented upstream; re-check after Claude Code upgrades.

## What comes next (v2, not in this snapshot)
Research-backed plan (`research_notes/architecture-papers/`): (1) trust the box: check only what can leave it; (2) check by consequence (Read / Write / Execute), T2 only when a risky action uses untrusted values the user did not type; (3) learned, calibrated, faster model layer (user labels, per-group thresholds with proven bounds, exact per-session cache).
