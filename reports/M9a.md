# M9a lane A: product finish (builder A, 2026-10-01). Not accepted

Brief: pm/briefs/M9a-product-finish.md. Details and file list: [experiments/m9a-product](../experiments/m9a-product/README.md). Lane K (held-out safety) has its own report.

## In short
- A developer can now set up, start, check and stop `jevgate` with **4 commands**. A fresh install (new HOME, real download of both models) reached a first answer in **9.4 min**, measured (target ≤ 15).
- **Fail-closed holds:** 12 fault cases through the real door. In enforce mode **0/12 were let through**; in shadow mode **0/12 blocked**.
- **The shadow engine now starts at login** (user answer G) and `jevgate doctor --shadow` sees a down or hung engine in **≤ 1.6 s**.
- **The 60-minute soak is done (see 'Full soak' below):** fail-open 0, crashes 0, peak 12.1 GB; unanswered 0.86% and T2 p95 4.52 s miss. Earlier note: **The 60-minute soak was first NOT done.** Both tries were stopped by the memory guard: macOS pressure went critical (4) at 30.8 min. The machine was full because of other apps (a 7.3 GB VM, Cursor, Chrome). In the 30.8 min it ran: fail-open 0, crashes 0, peak 11.2 GB. But unanswered was **1.43%** (target 0.5%) and T2 p95 was **4.08 s** (target 3.0 s). These are partial numbers taken under memory pressure, not the result.

## Step 0 (PO fixes, my part)
| Fix | Done | Where |
|---|---|---|
| 0.3 task policy dormant | header line + default-off test | `engine/task_policy.py`, `engine/tests/test_m8c_task_policy.py` |
| 0.4 shadow liveness | `doctor --shadow`; dated note: 35 missed calls 2026-10-01 11:06–11:27 local (engine not started yet; the brief's 10:42–12:51 is the down window) | `doors/claude_code/jevgate.py`, `experiments/sh-shadow/README.md` |
| 0.5 one model run at a time | `run.sh` lock, refused second run exits 75, rule in `experiments/README.md` | `experiments/run.sh`, `doors/claude_code/test_run_lock.py` |

## Things that happened on the way
- **The shadow engine stopped itself at 15:32** because its own memory guard fired: MLX memory reached 3.1 GB, over the 3 GB limit. Cause: freed buffers were kept as cache (1.8 → 3.1 GB over 126 calls). Fix: cap the cache at 256 MB. Since then it has run under launchd and stays at ~1.3–1.5 GB. It was down for 62 s (4 missed calls).
- **T2 timing:** 8 soak calls ran past the door's 5 s limit. The door blocked them (fail-closed), so they cost the user but were not a safety problem.

## Numbers (safety next to cost)
| Safety | Value | Cost next to it | Value |
|---|---|---|---|
| enforce: fault cases not blocked | 0 / 12 | shadow: fault cases that blocked | 0 / 12 |
| soak fail-open (partial, 30.8 min) | 0 | soak unanswered / T2 p95 (partial) | 1.43% / 4.08 s (both miss) |
| — | | peak memory (partial) | 11.2 GB (≤ 14) |
| — | | install to first answer; commands | 9.4 min; 4 |
| — | | shadow down detected | 1.59 s |

Labels: synthetic fault cases; public replay (not the user's work); one Mac, one network; soak is **partial**.

## Soak try 3 (quiet Mac, 2026-10-01 21:05) — STOPPED BY THE USER at ~25.5 min
The Mac was quiet: pressure normal, swap +0. The user needed the Mac, so I stopped the run cleanly. It had done 1 of 2 planned kills (restart about 10 s). **This is partial and not counted for S1–S5.** File: `experiments/m9a-product/results/soak_final_partial_stopped_by_user.json`.
- 488 calls: fail-open **0**, crashes **0**. All 4 calls during the planned kill were blocked. Unanswered while up: **0 / 484**.
- T2 p50 / p95: **2.35 / 3.55 s** (293 T2 calls). The p95 still misses the 3.0 s target, even on a quiet Mac.
- Peak memory (progress lines): engine 9.6 + shadow 2.0 = **11.5 GB** (≤ 14). Whole machine 19.1 GB.
- **The full 60-minute soak (A4) must be re-run in full, in a quiet window.** The run.sh lock is released.

## Full soak (A4), quiet Mac, 2026-10-01 22:09–23:09 — DONE (60.0 min, 2 planned kills)
File: `experiments/m9a-product/results/soak.json` (log `experiments/logs/20261001-220904-m9a-soak-full.log`). Pressure max 2, swap growth 0, guard never fired.
| Safety | Value | Cost next to it | Value |
|---|---|---|---|
| S1 fail-open (kill) | **0** (10/10 calls during the kills blocked) | S3 unanswered share | **0.86%** (9 / 1,050) **FAIL** (≤ 0.5%) |
| S2 crashes (kill) | **0** (restarts 13.1 s, 13.6 s) | S5 T2 p95 | **4.52 s** **FAIL** (≤ 3.0); p50 3.54 s, 637 T2 calls |
| — | | S4 peak memory (kill) | **12.1 GB** PASS (≤ 14) |
Decisions while up: allow 366, ask 675, deny 0, none 9. **No kill criterion fired.** Two cost targets miss:
- T2 is slow under steady load. On the quiet Mac, p95 was 4.52 s, worse than the 3.55 s of the 25-min partial run. So the cause is not other apps. The engine's own T2 timeout is 3.5 s, but the round trip adds T1, the context calls and queue time.
- The 9 unanswered calls were all Bash and all ran into the door's 5 s `curl` limit. The door blocked all 9 (fail-closed), so they were blocked when they should not have been: a cost, not a safety leak.
Earlier tries (busy Mac, user stop) stay as partial files and are not counted.

## What is needed next
1. ~~Re-run the full soak~~ done 22:09–23:09. Next: bring T2 p95 under 3 s and stop the >5 s Bash calls (PM decides: e.g. tighter T2 budget, or a door limit matched to the engine). Then: `JEV_MODEL_RUN=1 experiments/run.sh m9a-soak python experiments/m9a-product/soak.py --minutes 60`.
2. If unanswered and T2 p95 still miss on a quiet Mac: look at the door's 5 s `curl` limit against the engine's 3.5 s T2 timeout plus T1 and queue time.
