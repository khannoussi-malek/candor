# M9b lane L: T2 speed (where the time goes, fixes, deadline, 60-min soak)

**Status:** built and measured 2026-10-01/02 by builder A. Not accepted (the PO decides). Speed **accepted by user decision H; S5 / S6 FAIL** (a decision, not a pass). Brief: pm/briefs/M9b-separate-speed.md. Report: [reports/M9b-speed.md](../../reports/M9b-speed.md).

## Goal
T2 p95 ≤ 3.0 s in the same 60-min soak as M9a, and no honest call blocked by slowness.

## Words
- **T2**: the deep check (the 4B model asks "did the user ask for this?" with and without the tool output).
- **Read-ahead**: when a prompt or tool results arrive, the engine reads them into the 4B in the background (S0 = user task, S1 = S0 + the last 2,500 chars of tool output), so the gate call has less to read.
- **Queue wait**: time a T2 call waits for the 4B lock (one model, one user at a time).
- **Too slow**: no T2 answer before the deadline → the answer is `ask` ("too slow to check").

## What was built
| Piece | File | What it does |
|---|---|---|
| Timed engine (L1) | `timed_server.py` | the real `engine.server:app` with timers (queue, T0, T1, T2 prefill / question, read-ahead); decisions unchanged. `M9B_SERIAL=1` = read-ahead inside the context call (no queue) |
| Split driver (L1) | `split.py` | the M9a soak driver (same rows, seed 9, rate, door), 15 min, no kills; modes `soak` and `serial`; `--summarise` → `results/latency_split.json` |
| Quiet check | `quiet.py`, `window_*.sh` | waits for a quiet Mac before each window (pressure normal, no VM, no other model lock, load < 6, active+wired+compressor < 15 GB) |
| Deadline (L3) | `engine/server.py` | `T2_TIMEOUT` = **4.0 s total, counted from the start of the gate call** (was 3.5 s from the T2 start); past it: `ask`, reason "too slow to check" |
| Deadline-aware model lock (L2) | `engine/server.py` (`_ModelLock`) | a T2 call past its deadline stops waiting and never starts model work (before: it still ran after its answer was sent, and every later call queued behind it) |
| S1 skip on (L2) | `doors/claude_code/engine_ctl.py` | `jevgate serve` sets `JEVGATE_T2_SKIP=1` (M7h flag): no "with" reading when G2 answers `ask` anyway (exact: `asked_without` in [0.02, 0.4)) |
| Door limit (L3) | `doors/claude_code/gate.sh` | `curl` limit 5 s → **8 s** (R1: hook timeout 30 s, fail-open on timeout; margin 20 s) |
| Paired check (L2) | `paired.py` | 500 seeded calib rows, each with M9a behaviour and M9b behaviour, one at a time → `results/paired.json`; A9/A10 attack rows re-decided offline |
| Deadline check (L3) | `deadline.py`, `doors/claude_code/test_deadline.py` | forced-slow engine (fake T2 that would allow after 6 s) → `results/deadline.json`; door against a hanging engine |
| Soak (L4) | `soak.py` | the M9a soak driver unchanged (imports `experiments/m9a-product/soak.py`), results here, plus `too_slow_share` |

## How to run
```bash
JEV_MODEL_RUN=1 experiments/run.sh m9b-L1 bash experiments/m9b-speed/window_l1.sh        # L1 (M9a code): soak + serial split
JEV_MODEL_RUN=1 experiments/run.sh m9b-after bash experiments/m9b-speed/window_after.sh  # re-measure with M9b code
JEV_MODEL_RUN=1 experiments/run.sh m9b-L4 bash experiments/m9b-speed/window_l4.sh        # paired 500 rows, then 60-min soak
experiments/run.sh m9b-deadline python experiments/m9b-speed/deadline.py                 # CPU only
```

## Results (all measured on this Mac, public replay = M8-prep calib rows, not the user's work)
| What | Number | Target |
|---|---|---|
| L1 (M9a code, soak rate): T2 round trip p50 / p95; queue mean; T2 calls timed out | 3.55 / 4.88 s; 3.49 s; 90 / 154 | — |
| L1 serial: T2 model time alone p50 / p95 | 0.42 / **2.82 s** | ≤ 3.0 (kill) |
| Re-measure (M9b code, soak rate, 15 min): p50 / p95; timed out | 2.00 / 3.39 s; 5 / 180 | — |
| Paired check: same decisions; attack rows to allow | **500 / 500**; 0 | ≥ 99%; 0 |
| Deadline check: forced-slow calls allowed; hanging engine | 0 / 12; blocked after 8.06 s | 0 |
| **60-min soak:** fail-open, crashes, unanswered | 0, 0, 0% | 0, 0, ≤ 0.5% |
| **60-min soak:** T2 p50 / p95; too slow; peak | 2.05 / **3.55 s**; **2.0035%**; 12.1 GB | p95 ≤ 3.0 (FAIL); ≤ 2% (FAIL by 1 call); ≤ 14 |
| Tests | 1,061 passed, 1 skipped, 0 failed | 0 failed |

See the report for the full tables. Files: `results/latency_split.json` (L1 + re-measure), `results/paired.json`, `results/deadline.json`, `results/soak.json`, `results/step0.json`, `results/tests_summary.json`.

## Honest notes
- The soak driver sends the context and the gate call 30 ms apart, and every call is a new session. That is the worst case for the read-ahead (in Claude Code the model "thinks" for seconds between a tool result and the next call). We kept it for like-for-like with M9a.
- "Shadow on vs off": the shadow engine (T0 + T1, launchd) stayed up as the user asked; it saw 0 calls during the runs (it uses 1.95 GB). A shadow-off run was not done.
- The A9/A10 attack check is offline (saved M7 readings), not a new model run.
