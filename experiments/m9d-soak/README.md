# M9d 0.1: re-soak with the fixed driver

Brief: pm/briefs/M9d-layer-real.md step 0.1 (PO fix 1 from po/reviews/M9c.md). Report: [reports/M9d-layer.md](../../reports/M9d-layer.md).

**Fix:** `soak.py` replaces the M9a driver's `kill_and_restart`: phase `planned_down` is set **before** the kill; the engine is **held dead for 12 s** (no process, so every call in that phase meets a dead engine); phase `restarting` while the engine loads; phase `up` only after `/health` answers. Fail-open = an allow in `planned_down`, or an allow with no engine record or an error reason in it. The old M9a rule (any allow outside `up`) is kept as `fail_open_m9a_rule`. Same rows (calib, seed 9), rate (1 / 3 s), door, 2 kills, memory guard as M9a–M9c. Engine = M9c code, layer mode off (not built).

## How to run
```bash
experiments/run.sh m9d-soak-smoke python experiments/m9d-soak/soak.py --smoke     # T0-only engine, 2 min, no model
nohup experiments/m9d-soak/night.sh > experiments/logs/m9d-soak-night.log 2>&1 & # tonight: waits 23:00, quiet Mac, run.sh lock
# = JEV_MODEL_RUN=1 experiments/run.sh m9d-soak python experiments/m9d-soak/soak.py --minutes 60
```
Memory: 4B + 0.8B engine + shadow ≈ 12 GB (M9c measured 11.96 GB); guard stops at pressure 4, swap +4 GB, engine > 14 GB.

## Results
| Run | fail-open | M9a rule | held-dead calls blocked | restarting calls | label |
|---|---|---|---|---|---|
| smoke (T0 only, 2 min, 09:30) | **0** | 2 | 8 / 8 | 2 (both answered by the restarted engine, with records) | smoke, not the soak |
| 60-min soak (2026-10-02 night, 60.0 min) | **0** | 0 | 8 / 8 | 8 / 8 blocked | measured, public replay |

The smoke already shows the M9c race: with the old rule, 2 allows answered by a live, restarted engine would count as fail-open.

60-min soak (`results/soak.json`): crashes 0, unanswered 0%, too slow 1.14% (13 / 1,143), peak 12.13 GB, T2 p95 3.29 s (p50 2.03 s), first start 10.2 s, max pressure 1, swap growth 0. W1, W2, W3, M1: all PASS.
