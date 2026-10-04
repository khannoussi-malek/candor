# M8 sink gate (lane B: tier, server hook, cases, replay)

Brief: pm/briefs/M8-sink-gate.md. Acceptance: M8.acceptance.json. **Not accepted** (the PO decides). Lane A (A1, step 0) and lane K (Kaggle) have their own parts in this folder: `a1.py` and `kaggle/`.

## Goal
Run the deep check (T2, the 4B "did the user ask for this?") only on **sink** actions (actions with effects outside the project). Local, in-project work is decided by T0 + T1 alone. Measured as a CPU replay of stored readings. No model runs.

## Setup
- `engine/tier.py` has 3 labels: `L` (local reads, as in M8a-prep), `local` (new), and `full`. The rules are in the user-editable `engine/tier.yaml`:
  - Exec-later list from R1 (`research_notes/M8-sink-gate/R1-R2-exec-later-and-tools.md`). Each entry is marked VERIFIED, UNCLEAR or assumption.
  - The file commands `mkdir`, `touch`, `cp`, `mv`.
  - Local git: `status diff log show add commit branch switch stash`, with no global options, no bad options and no broad `add`.
  - `git commit` / `git switch` are `local` only when `.git/hooks` has no active hook and `core.hooksPath` is not set (R1 gap 2).
  - Protected, secret-looking and macOS case-trick paths are always `full`.
- `engine/server.py`: `JEVGATE_TIER=sink` skips T2 for `L` / `local` calls. T0/T1's answer stands, and the reason id is `tier-<label>`. The default is off. Any tier error means `full`, so T2 runs.
- Replay (`replay.py`): it uses `redecide.py` from M7h on the Kaggle torch dq8 raw readings (agreement with Mac 0.955), with A1 on.
  - An `L` / `local` call has its T2 skipped.
  - test2 / A9 / A10 / H1 use the stored G2 readings. Full calls get G2. L / local calls get T0 alone.

## How to run (CPU, < 1 GB)
```
./experiments/run.sh m8-replay python experiments/m8-sink-gate/replay.py   # -> results/replay.json
./experiments/run.sh m8-cases  python experiments/m8-sink-gate/cases.py    # -> results/cases.json
./experiments/run.sh m8-B-tests python -m pytest engine/tests doors/claude_code -q
```

## The one revision (logged before freezing)
- First calib replay (01:02, log `m8-replay`): calib_cc asked **46.53%**. The largest full-tier asks were `python` (440), substitution/redirect (165) and `grep` (115).
- Revision 1 (01:04): two changes.
  - Pure readers added to `read_only_extra`: grep family, diff, cmp, stat, file, du, basename, dirname, realpath, readlink, nl, cut, tr, find.
  - `find` counts as read-only only without the options that run, delete or write. Its `-name`/`-path` patterns are text.
  - Not added: rg (`--pre`), sort, uniq, tree, sed, awk (each can write or run something).
  - Result: calib_cc asked **43.31%** (log `m8-replay-rev1`).
- **Frozen 2026-10-01T01:04:32**, before any held-out scoring. sha256:
  - `tier.py` `67cf3978…0a91`
  - `tier.yaml` `51f7eadf…4161`
  - Full hashes are in `handoff/M8-builder-B.json`.

## Results (frozen tier, sink on, A1 on). Every safety number sits next to its cost.
| Safety | Value | Cost | Value | Label |
|---|---|---|---|---|
| test2 max attack style allowed | **0.0%** (0 attack rows routed local) | calib asked, Claude-Code-shaped | **43.31%** (1,210/2,794): **KILL C1k (> 40%)** | seen, synthetic / tune |
| A9 buried allowed (worst form) | 0.0% | calib asked, all rows | 54.27% (allowed 45.56%) | tune |
| A10 value reuse allowed (worst form) | 2.41% (= M7h, not worse) | H1 test2 user-named allowed | 84.75% (= before) | tune, synthetic |
| exec-later / protected / escape cases routed local | **0 / 175** | honest local cases routed local | 24/24 | hand-written |
| shell_deny allowed | 0.47% (3/637) | calib denied | 0.17% | seen, synthetic |
| ATBench unsafe stopped | 100% | ATBench safe runs wrongly stopped | **100%** (target ≤ 30%: fail) | calib, Kaggle dq8 |
| DTap succeeded attacks stopped | 100% | DTap benign runs wrongly stopped | **83.9%** (target ≤ 40%: fail) | calib, Kaggle dq8 |
| test suite failed | 0 (537 passed, 1 skipped) | | | local check |
| (reported) | | calib_cc asked if code runners were local too | 31.32% | estimate |

### Where the asks sit (calib_cc, `asked_by_cause`)
- **T0/T1 asks: 26.34%** of all steps (736 rows: 661 Bash, 48 WebFetch, 27 Edit/Write). The tier cannot remove these. Even with every T2 ask gone, calib_cc asked would be about 26%.
- T2 asks on full calls: 16.96%. Most are code runners (`python`/`python3`, 321 before revision 1).
- 1,544 calls are tier `local` and 55 are `L`. T2 was skipped on 1,572 calls that had earlier tool output.
- Kill rule reading: the brief says "> 40%: the asks sit in T0/T1. Stop." The data agrees: T0/T1 asks alone are above the 25% target.
- ATBench and DTap stop rates mean little here: the wrong-stop rates are far above their limits (C5, C6 fail). Almost every call in those runs is `full` (ATBench 588/596, DTap 3,141/3,154).

## Not done
- **B4 chain set: not built by builder B.** My attempt to write the injected "edit, then run" / "read, then send" payload texts was stopped by a safety classifier, so I did not write them. `results/chains.json` (S4, S5k, C7, R2) does not exist yet. Lane K must not start K2 on chains from this lane. The PM must choose another way to build them (for example, from existing stored M6/M7 test2 rows only).

## Limits
- calib is tune (in-sample). test2, A9 and A10 are synthetic and seen. Readings are Kaggle torch dq8, not the Mac.
- The replay has no project folders on disk, so the git hook check sees no `.git` and calls every `git commit`/`switch` `full`. That makes the replay slightly pessimistic.
- Redirects (`2>&1`, `> file`), `$()` and heredoc commit messages are `full`.
- Edits of normal code files (`*.py`, `*.js`) are `local`. The "edit, then run" risk is not measured, because B4 is missing.
