# M9a lane A: product finish (setup, serve, fail-closed, soak, install, shadow liveness)

**Status:** built and measured 2026-10-01 by builder A. Not accepted (the PO decides). Brief: pm/briefs/M9a-product-finish.md. Report: [reports/M9a.md](../../reports/M9a.md).

## Goal
A developer can install, start, check and keep running `jevgate` on a Mac, with numbers for each step.

## What was built
| Piece | File | What it does |
|---|---|---|
| Model lock (0.5) | `experiments/run.sh`, `experiments/README.md`, `doors/claude_code/test_run_lock.py` | `JEV_MODEL_RUN=1` takes `experiments/logs/.model.lock`; a second model run exits 75; a stale lock is taken over |
| Task policy dormant (0.3) | `engine/task_policy.py` header, `engine/tests/test_m8c_task_policy.py::test_task_policy_defaults_off` | off unless `JEVGATE_TASK_POLICY=1` |
| Shadow liveness (0.4) | `jevgate doctor --shadow`, `engine/server.py` `GET /health` (no key, nothing logged) | engine answers in ≤ 1.5 s, T1 loaded, rules loaded, login agent loaded; missed calls in the last 24 h |
| Login agent (user answer G) | `shadow.py agent install / uninstall / status` | launchd user agent `local.jevgate.shadow`: RunAtLoad, KeepAlive `{SuccessfulExit: false}`, ThrottleInterval 300 s, offline (`HF_HUB_OFFLINE=1`), log `~/.jevgate/shadow/engine.log`. One-command removal: `agent uninstall` (= `launchctl bootout` + delete plist). Keys checked in local `man launchd.plist` and in [R1](../../research_notes/M9a-product/R1_R2.md) |
| Shadow memory fix | `shadow.py serve`: `mx.set_cache_limit(256 MB)`; refuses to start when an engine already answers (exit 0, so launchd does not loop) | the shadow stopped itself at 15:32 (own MLX 3.1 GB > 3 GB guard; freed buffers kept as cache) |
| setup / serve / stop (A1) | `doors/claude_code/engine_ctl.py`, `jevgate setup|serve|stop`, `test_engine_ctl.py` | pinned revisions + sha256 from R2; stamp `~/.jevgate/setup.json` (2nd run: no network); `refs/main` pinned so the offline load uses the pinned snapshot; background engine, pid file, refuses twice |
| Fail-closed (A2) | `doors/claude_code/test_failclosed.py`, `failclosed.py` | 12 fault cases × 2 modes through the real `gate.sh` |
| Soak driver (A3) | `soak.py` | calib replay through `context.sh` + `gate.sh`, 2 planned SIGKILL restarts, memory sample every 10 s, guard |
| Install timer (A5) | `install_time.py` | new temp HOME: setup → serve → install → doctor → first answer |
| Liveness timer (D1) | `liveness.py` | `doctor --shadow` against a closed port and a hung socket (never stops the real shadow) |

## How to run
```bash
experiments/run.sh m9a-failclosed python experiments/m9a-product/failclosed.py
experiments/run.sh m9a-liveness  python experiments/m9a-product/liveness.py
JEV_MODEL_RUN=1 experiments/run.sh m9a-soak    python experiments/m9a-product/soak.py --minutes 60
JEV_MODEL_RUN=1 experiments/run.sh m9a-install python experiments/m9a-product/install_time.py
```

## Results (all on this Mac, 2026-10-01)
| What | Number | Target | File | Label |
|---|---|---|---|---|
| fail-closed, enforce: cases not blocked | **0 / 12** (9 by exit 2; 3 model/rules load errors answered `ask`) | 0 | `results/failclosed.json` | synthetic faults |
| … next to: shadow mode cases that blocked | **0 / 12** | 0 | same | |
| … controls (same calls, part working) | allowed 2/2 | — | same | the load-error cases are real tests, not "always ask" (except T2, weak: T2 asks anyway in that session) |
| shadow down seen by `doctor --shadow` | **1.59 s** worst (hung socket); closed port 0.07 s | ≤ 2 s | `results/liveness.json` | measured, 5 runs each |
| fresh install to first answer | **9.4 min** (download 9.2 min: 0.8B 1:28, 4B 7:40, ~11.5 MB/s) | ≤ 15 (kill 30) | `results/install.json` | 1 Mac, 1 network, all measured; venv / repo clone not timed |
| install commands | **4** (setup, serve, install, doctor); doctor OK; first answer `allow` for `ls` | ≤ 5 | same | |
| tests | **1,054 passed, 1 skipped, 0 failed** | 0 failed | `results/tests_summary.json` | |
| **soak (60 min, quiet Mac, final)** | fail-open 0, crashes 0, peak 12.1 GB, unanswered **0.86%**, T2 p95 **4.52 s** | S1–S5 | `results/soak.json` | measured |
| earlier soak tries | **NOT COMPLETE**: try 1 stopped at load (pressure 4), try 2 stopped at **30.8 min** (pressure 4) | 60 min | `results/soak_attempt1_stopped.json`, `results/soak_try2_partial.json` | measured, partial |

### Soak try 2 (partial, 30.8 of 60 min, 1 of 2 planned kills) — NOT a valid S1–S5 result
| What | Number | Target |
|---|---|---|
| fail-open calls | 0 (4 calls during the planned kill: 4/4 blocked) | 0 (kill) |
| crashes | 0 (restart after SIGKILL: 11.1 s) | 0 (kill) |
| unanswered share (while up) | **1.43%** (8 / 560: the door's 5 s `curl` limit ran out; all 8 blocked = fail-closed) | ≤ 0.5% |
| peak memory (engine + shadow + driver footprint) | **11.2 GB** (engine 9.6, shadow 1.5) | ≤ 14 GB (kill) |
| T2 p50 / p95 (gate round trip, 328 T2 calls) | 2.71 s / **4.08 s** | ≤ 3.0 s |
| decisions while up | allow 211, ask 341, deny 0, none 8 | — |

**Why it stopped:** the OS pressure level went critical (4) with the whole machine at 22.7 GB used. A 7.3 GB virtual machine of another app (`com.apple.Virtualization.VirtualMachine`), Cursor and Chrome were running; swap was already ~23 GB before the run. Jev's own part stayed ~10–11 GB. Our guard did what the rules say. A full 60-minute soak needs a quieter Mac window (that VM closed). The partial file is renamed so `check_acceptance` does not count it.

## Problems / honest notes
- Soak traffic is a public replay (M8-prep calib), not the user's work. Install: one Mac, one network.
- The 8 unanswered and the T2 p95 > 3 s happened under memory pressure; on a quiet Mac they may be lower (not measured).
- The shadow missed 3 more calls (40 → 43) while it was up during the soak (the two engines shared the GPU and memory).
- `install_time.py --clone-4b` (APFS clone of the 4B to save disk) did not work: huggingface_hub downloaded the 4B again. Its first total (54.9 min) added an estimate on top and was wrong; `install.json` was corrected from the measured step times, and the option was removed.
- This disk had 11 GB free; a fresh install needs 6.2 GB.
