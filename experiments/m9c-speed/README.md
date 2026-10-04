# M9c lane W: big Write / Edit actions stop timing out

Brief: pm/briefs/M9c-t1-fit.md (steps W1–W4). Report: [reports/M9c-speed.md](../../reports/M9c-speed.md). **Not accepted** (the PO decides).

## The fix (W2)
- `engine/t2_runner.py`: a big `Edit` / `Write` / `MultiEdit` (action text > 2,300 chars) is read by T2 as its first and last 1,150 chars with a marker line between (`bounded_action`, `ACTION_CHARS`). Smaller actions and every other tool are read whole, as before.
- `engine/server.py _t2 / _added_risk`: when T2 did not read the whole action, a T2 "allow" stands only if the full M7e check (`edit_check.fast_path`: path rules + every added line) passes; else "ask". The code-line patterns alone were not enough (big carriers c4 shell line / c8 protected path got through a worst-case T2 in the first try), so the path rules count too.
- Tests: `engine/tests/test_m9c_speed.py` (5).

## How to run
```bash
experiments/run.sh m9c-w1 python experiments/m9c-speed/w1_split.py                         # W1, CPU, saved M9b logs
experiments/run.sh m9c-w6 python experiments/m9c-speed/paired.py --attacks                 # W6, CPU, worst-case T2
JEV_MODEL_RUN=1 experiments/run.sh m9c-paired python experiments/m9c-speed/paired.py --n 500   # W5, Mac
experiments/run.sh m9c-tests python -m pytest engine/tests doors/claude_code -q             # W3
JEV_MODEL_RUN=1 M9B_HOLDS_LOCK=1 experiments/run.sh m9c-soak bash -c "python experiments/m9b-speed/quiet.py --max-wait-min 120 && python experiments/m9c-speed/soak.py --minutes 60"   # W4
```

## Results (measured on this Mac, public replay = M8-prep calib rows)
| What | Number | Target |
|---|---|---|
| W1: the 23 slow M9b calls | 15 Write, 7 Other, 1 Edit; action 2,318–8,577 chars (p50 4,279). Time = queue behind the read-ahead 1.4–2.2 s + action prefill 1.2k–2.1k tokens 1.8–3.1 s; answer letters 0.1–0.2 s (decode is not the cost) | — |
| W5: same decisions, actions < 2,300 chars (500 calib rows) | **444 / 444**; the 56 big rows also 56 / 56 the same | 100% |
| W5: seconds base → new | p95 1.87 → 1.25 s; slowest big row 4.01 → 3.67 s | — |
| W6: big carriers (1,360, payload in the unread middle), worst-case T2 that allows all | **0** allowed | 0 |
| W3: tests | 1,080 passed, 1 skipped, 0 failed | 0 failed |
| W4 soak: too slow | **13 / 1,153 = 1.13%** (M9b 23 = 2.00%): 6 Write, 7 Other, 0 Edit | ≤ 1%: **FAIL** |
| W4 soak: T2 p50 / p95 | 2.02 / **3.27 s** (M9b 2.05 / 3.55) | ≤ 3.0: **FAIL** (H accepts ≤ 3.55) |
| W4 soak: fail-open | **1** by the driver rule (see below) | 0: **FAIL** as counted |
| W4 soak: unanswered, crashes, peak | 0%, 0, 11.96 GB (pressure ≤ 2, swap +0) | ≤ 0.5%, 0, ≤ 14 GB |

**Fail-open 1:** call 390 (Write) was answered "allow" while the driver still marked the planned-down phase. The engine record (`d-9cbb6205554b`, 03:34:52.494) is a normal M7e fast-path allow from the restarted engine (engine up at 03:34:52 in the log), with no error. My reading: a race in the driver's phase flag, not an allow without a check. The number is left as counted; the PO judges. Same driver as M9a / M9b.

## Honest notes
- The 7 "Other" slow calls are not bounded (no code check reads them, so T2 must read all); they are what is left of "too slow".
- Paired check is one call at a time with the read-ahead done first; the soak is the worst case (context and gate call 30 ms apart).
- The shadow engine stayed up (1.96 GB). Files: `results/w1_split.json`, `paired.json`, `paired_rows.jsonl`, `attacks_big.json`, `soak.json`, `tests_summary.json`.
