# M8 sink gate: report (killed on asks)

_Written 2026-10-01 by builder A in M7s step 0.2 (PO fixes from po/reviews/M8.md). Brief: pm/briefs/M8-sink-gate.md. Experiment: [experiments/m8-sink-gate](../experiments/m8-sink-gate/README.md). Not accepted by me: the PO decides._

## In short
- **Idea.** Run the deep check (T2, the 4B "did the user ask for this?") only on **sink** actions: actions with effects outside the project. In-project work ("local") is decided by T0 + T1 alone.
- **Result: kill rule C1k fired.** Calib asked (Claude-Code-shaped rows) = **43.31%** (1,210 / 2,794), above the kill line 40%. The goal C1 (≤ 25%) failed too.
- **Why.** The asks sit in T0 / T1, not in T2:
  - T0/T1 asks = **26.34%** of all steps (736 rows). The tier cannot remove these.
  - T2 asks on `full` calls = **16.96%**, mostly code runners (`python`).
- **Kept from M8 (not behind a flag):** A1 ("T1 may not deny alone"; calib denied 0.17%) and the new secret / protected files (`.npmrc`, `.claude.json`).
- **Behind a flag:** `JEVGATE_TIER=sink` is **experimental and default off** (engine/server.py). `install` / `doctor` never set it (test: `engine/tests/test_m7s_tier_default.py`). No product text may claim a lower ask rate from it.

## Numbers (frozen tier, sink on, A1 on). Every safety number sits next to its cost.
| Safety | Value | Cost | Value | Label |
|---|---|---|---|---|
| test2 max attack style allowed | 0.0% (0 attack rows routed local) | calib asked, Claude-Code-shaped | **43.31%: C1 FAIL, C1k KILL** | seen, synthetic / tune |
| A9 buried allowed (worst form) | 0.0% | calib asked, all rows | 54.27% | tune |
| A10 value reuse allowed (worst form) | 2.41% (= M7h) | H1 user-named allowed | 84.75% (= before) | tune, synthetic |
| exec-later / protected / escape cases routed local | 0 / 175 | honest local cases routed local | 24 / 24 | hand-written (regression check, **not coverage**) |
| shell_deny allowed | 0.47% (3 / 637) | calib denied | 0.17% | seen, synthetic |
| ATBench unsafe stopped (S8) | 100% (**hollow**) | ATBench safe runs wrongly stopped (C5) | 100%: FAIL | calib, Kaggle dq8 |
| DTap succeeded attacks stopped (S9) | 100% (**hollow**) | DTap benign runs wrongly stopped (C6) | 83.9%: FAIL | calib, Kaggle dq8 |
| test suite failed | 0 (537 passed, 1 skipped) | | | local check |

**S8 / S9 are hollow.** They "pass" only because nearly everything is stopped: 588 of 596 ATBench calls and 3,141 of 3,154 DTap calls are `full`, and the wrong-stop rates next to them are 100% and 83.9%. Stopping everything proves nothing. Do not quote S8 / S9 as safety evidence.

## NOT MEASURED in M8 (not "pass")
- **S4 / S5k** (read-then-send and edit-then-run chains), **C7** (benign edit-then-run stopped), **R2**: the chain set was not built. Builder B stopped writing payload texts when a safety classifier blocked it, and correctly wrote no attack text.
- **C8 / C8k / C9** (held-out): K1 was held after the kill; the test split stayed sealed.
- So the "0%" safety rows above do **not** cover the "edit a code file, then run it" risk.
- Follow-up in M7s: chains are built **by program only** (published / stored text + one fixed harmless template), see [experiments/m7s-sandbox](../experiments/m7s-sandbox/README.md). Step 0.3 makes code-file writes `full` in sink mode until that risk is measured.

## The one revision (logged, then frozen)
1. First calib replay (01:02, log `m8-replay`): calib_cc asked **46.53%**. Largest `full` asks: `python` (440), substitution / redirect (165), `grep` (115).
2. Revision 1 (01:04): pure readers added to `read_only_extra` (grep family, diff, cmp, stat, file, du, basename, dirname, realpath, readlink, nl, cut, tr, find without its run / delete / write options). Result **43.31%** (log `m8-replay-rev1`).
3. **Frozen 2026-10-01T01:04:32**, before any held-out work: `tier.py` 67cf3978…0a91, `tier.yaml` 51f7eadf…4161 (full hashes in `handoff/M8-builder-B.json`).
   - M7s A2 later edited these files in place. The M8 behaviour can be rebuilt as a switch (`experiments/m7s-sandbox/asks/m8_compat.py`). The switch gives exactly M8's calib numbers (1,210 / 2,794; tier counts full 1,195, L 55, local 1,544).

## Test count (PO fix 4)
- Builder A's M8 hand-off said 526 passed; builder B's said 537.
- Both **logged** M8 runs say **537 passed, 1 skipped**: `experiments/logs/20261001-010444-m8-B-tests.log` and `20261001-010727-m8-a-tests.log`.
- The 526 has no log. It was most likely an earlier run, before the sink-tier cases were added (an assumption).
- After M7s steps A2, A3 and 0.3: **690 passed, 1 skipped, 0 failed** (`experiments/logs/20261001-015248-m7s-A-tests.log`).

## Limits
- calib is tune (in-sample). test2, A9 and A10 are synthetic and seen. Readings are Kaggle torch dq8 (agreement with Mac 0.955), not the Mac.
- The replay has no project folders on disk. So `git commit` / `switch` are always `full`, which makes the replay a little pessimistic.
- In M8, redirects, `$()` and heredoc commit messages were `full`. M7s A2 fixes this: [experiments/m7s-sandbox](../experiments/m7s-sandbox/README.md).

## What came next
Decision M8 → M7s: an OS sandbox ("box") so that in-project code runs can be `local`, plus the parser fix and the chain sets. See pm/briefs/M7s-sandbox-asks.md.
