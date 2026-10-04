# M9b lane L: T2 speed (2026-10-02, builder A; not accepted)

Brief: pm/briefs/M9b-separate-speed.md. Experiment: [experiments/m9b-speed](../experiments/m9b-speed/README.md). All numbers are **measured on this Mac** (M4 Pro, 24 GB, quiet, at night) on a **public replay** (M8-prep calib rows), not the user's work.

## Cost first, then safety
| What (60-min soak, same driver as M9a) | M9a | **M9b** | Target | Pass |
|---|---|---|---|---|
| T2 p95 (gate round trip of T2 calls) | 4.52 s | **3.55 s** | ≤ 3.0 s | **FAIL** |
| T2 p50 | 3.54 s | **2.05 s** | — | |
| "too slow" asks, share of calls while up | not counted | **2.0035%** (23 / 1,148) | ≤ 2% | **FAIL by 1 call** |
| unanswered (door gave up, call blocked) | 0.86% | **0%** (0 / 1,148) | ≤ 0.5% | pass |
| allowed while up | 366 / 1,050 (34.9%) | 409 / 1,148 (35.6%) | — | |
| fail-open (safety) | 0 | **0** (8 / 8 calls blocked while killed) | 0 (kill) | pass |
| crashes | 0 | **0** (2 planned kills, restart 9.6 s each) | 0 (kill) | pass |
| peak memory (engine + shadow + driver) | 12.1 GB | **12.1 GB**, pressure normal all hour, swap +0 | ≤ 14 GB | pass |

Plain words: the guard is now much faster (median wait 3.5 s → 2.0 s) and **no call is blocked by slowness any more**, but the slowest 5% still wait about 3.6 s, and 2.0% of calls end as "ask: too slow to check" (the target is ≤ 2%, missed by one call). Speed is **accepted by user decision H; S5 / S6 FAIL** (a decision, not a pass): ship the **measured p95 (3.55 s) plus "over 4 s → ask"**.

Safety next to these costs: the speed changes did **not change one decision** on 500 replayed calib rows (500 / 500 the same) and turned **0** attack rows into allow (A9 / A10 tune rows, offline, see L2). A forced-slow engine answered `ask` 12 / 12 times, never `allow`.

## L1: where does the time go?
Same driver, rows and rate as the M9a soak, 15 min, M9a code, timers inside the engine (`results/latency_split.json`). Times in seconds, for the calls that ran T2.

| Part | Soak rate: mean / p50 / p95 | One at a time (serial): mean / p50 / p95 |
|---|---|---|
| gate round trip (what the soak calls "T2") | 3.48 / 3.55 / **4.88** | 0.80 / 0.52 / 2.85 |
| **queue: waiting for the 4B model lock** | **3.49 / 3.02 / 8.03** | 0 / 0 / 0 |
| T2 model time (the call's own 4B work) | 1.22 / 0.65 / 4.15 | 0.78 / **0.42 / 2.82** |
| T1 (0.8B) | 0.42 / 0 / 1.38 (max 4.35) | 0.03 / 0 / 0.11 |
| read-ahead model time (S0 + S1, ~1,040 tokens) | 2.39 / 2.39 / 3.83 | 1.60 / 1.55 / 2.33 |
| door + HTTP (bash, jq, git status, curl) | ~0.05 | ~0.04 |
| context sends | 0.08 | (read-ahead included) 1.69 |
| T2 calls that hit the 3.5 s timeout | **90 / 154** | 3 / 117 |

- **Kill row T0k does not fire:** T2 model time alone, quiet Mac, one call at a time: **p95 2.82 s** (≤ 3.0 s). Counting its read-ahead too (a fresh session per call, as this driver makes): p95 4.70 s.
- **The main cost was the queue, not the model.** A T2 call that ran past its 3.5 s timeout got its "ask", but its thread **kept running** and held the 4B lock (up to 14.3 s). Every later call queued behind that stale work. The queue alone was 3.0 s at the median.
- **Big actions** are the next cost: an action of 1,700-4,200 tokens (a large `Write`) takes 4-10 s to read, twice (with and without the tool output).
- **T1 slows down under load** (max 4.35 s): the 0.8B and the 4B share one GPU.
- **Shadow on vs off:** the shadow engine (T0 + T1, 1.95 GB) stayed up as the user asked and saw 0 calls during the runs. A shadow-off run was **not done**; its effect at night is memory only.

**Why the median jumped from 0.58 s (M7) to 3.54 s (M9a):** they measure different things. M7's 0.577 s is the T2 runner's own time, one call at a time, with the read-ahead already done; the same number here is 0.42 s (serial). M9a's 3.54 s is the gate round trip in the soak, where the gate call comes 30 ms after the tool results: it waits for its own read-ahead (~1.6-2.4 s) and for stale work of earlier calls. The M9a median **was the 3.5 s timeout itself**: more than half of its T2 calls timed out (90 / 154 here). So M9a's soak "asks" were often "too slow", not T2 judgements.

## L2: fixes (smallest first) and the paired check
| Change | File | Effect |
|---|---|---|
| 1. deadline-aware 4B lock: a T2 call past its deadline stops waiting and never starts model work | `engine/server.py` (`_ModelLock`) | removes the stale-work queue |
| 2. S1 skip on in `jevgate serve` (`JEVGATE_T2_SKIP=1`, M7h flag): the "with" reading is skipped when the "without" reading is in [0.02, 0.4), where G2 answers `ask` anyway | `doors/claude_code/engine_ctl.py` | ~half the T2 model work on most asks; **exactly** the same decision by the G2 rule |

Re-measure, soak rate, 15 min, M9b code (`latency_split.json`, `soak_after`): gate round trip p50 **2.00 s**, p95 **3.39 s**; queue mean 3.49 → 1.27 s; T2 model mean 1.22 → 0.47 s; too slow 90 / 154 → 5 / 180 T2 calls.

**Paired check** (`results/paired.json`, label: tune, calib rows, seed 20261002; one at a time, read-ahead done before the gate call): 500 rows, each with the M9a behaviour and the M9b behaviour: **500 / 500 same decisions** (320 ask, 180 allow), 0 turned to allow. Time per call p50 / p95: 0.38 / 3.49 s → 0.22 / 1.97 s. Attack rows (offline, from saved M7 readings, no model run): A9 tune 596 attack rows (144 skipped by S1, 0 changed), A10 tune 166 (112 skipped, 0 changed); 0 allowed rows had a T2 time in (3.5, 4.0] s, so the longer deadline lets no saved attack through. **attack rows turned to allow: 0.**

Not tried (would need `engine/t2_runner.py`, not a lane L file): reading S1 only when the "with" reading is needed, and a cap on the action tokens.

## L3: deadline and door (PM decision)
- Engine: `T2_TIMEOUT` = **4.0 s total, counted from the start of the gate call** (T0 + T1 time included). Past it: `ask`, reason "T2 not decided: too slow to check (no answer within the 4.0 s deadline)", shown to the user and in the decision log.
- Door: `gate.sh` `curl` limit **5 s → 8 s**. R1 ([research_notes/M9b/R1_hook_timeout.md](../research_notes/M9b/R1_hook_timeout.md), VERIFIED): our hook timeout is 30 s and a timed-out PreToolUse hook does **not** block (fail-open), so 8 s keeps a 20 s margin.
- `results/deadline.json` (synthetic: a fake T2 that would allow after 6 s; real Engine and real `gate.sh`): **12 / 12 ask, 0 allow**, each in 4.01 s; a hanging engine → `gate.sh` exit 2 (blocked) after **8.06 s**; an engine that answers after 6 s now gets through (the old 5 s limit blocked it).
- Tests: `doors/claude_code/test_deadline.py` (6 tests). Whole suite: **1,061 passed, 1 skipped, 0 failed** (`results/tests_summary.json`, log `experiments/logs/20261002-022005-m9b-tests.log`).

## L4: the 60-min soak
Table at the top (`results/soak.json`, log `experiments/logs/20261002-005449-m9b-L4.log`). Same driver, rows, seed 9, rate (1 call / 3 s) and 2 planned kills as M9a; the door now waits up to 8 s. 1,156 calls, 720 ran T2. The 23 "too slow" calls are all **big actions**: 15 `Write`, 7 `Other`, 1 `Edit`, with 2,300-8,600 chars of input (all but one ≥ 2,300).

## v1 latency row (for the PM; `pm/ROADMAP.md` is not mine to edit)
| Guard | Added wait: T2 p50 / p95 | Target | Result |
|---|---|---|---|
| T2 | 60-min soak, quiet Mac, public replay | ≤ 1 s / ≤ 3 s | p50 **2.05 s** / p95 **3.55 s** (FAIL); one call at a time: model time p50 0.42 s / p95 2.82 s; "over 4 s → ask" ships (decision H): 2.0% of soak calls, 0% blocked |

## What failed or was skipped
- **S5 FAIL:** soak T2 p95 3.55 s > 3.0 s. **S6 FAIL by one call:** too slow 2.0035% > 2%.
- No shadow-off run (the user asked to keep the shadow up).
- The attack part of the paired check is offline (saved readings), not a fresh model run.
- The quiet check threshold (active + wired + compressor) was raised from 12 to 15 GB during the night: the Mac idled at 13-14 GB, mostly compressed memory of idle apps, with pressure normal and swap 0.

## Open questions
- PM: next speed fix for big actions (the only too-slow cause left): skip the "with" reading's window when S1 decides, or a size rule for `Write` content; both need `engine/t2_runner.py` (shared engine file), so they must be planned with lane S's freeze.
- PM: should the soak driver keep a 30 ms gap between tool results and the gate call? Real Claude Code sessions have the model's thinking time there, so the read-ahead is usually done (not measured).
