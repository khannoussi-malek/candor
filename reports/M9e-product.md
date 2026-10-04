# M9e lane A: v1 package (report)

_Written 2026-10-02 by builder A. Brief: pm/briefs/M9e-v1-package.md. Details:
[experiments/m9e-product](../experiments/m9e-product/README.md). Pass/fail: `python tools/check_acceptance.py M9e`.
**Not accepted** (the PO decides). Night rows filled 2026-10-04: soak (2026-10-03 night), TRY_IT clean run (2026-10-03 09:00), A6 shadow replay (section below)._

## Headline
- **RC1 is frozen** (10:40:39): 22 decision files + the 2 pinned models (sha256 match the local cache), flags, tests
  1,096 passed. It includes one change made just before the freeze: every ask now carries **one cause code** (a label;
  no decision changes). After the freeze only tooling changed (`jevgate.py` CLI, `engine_ctl.py`, new `checkup.py`,
  `report.py`); no decision file changed (re-hashed after the tests).
- **`jevgate doctor`** now shows the mode and checks the whole setup: **14 of 14 broken setups detected**, 0 false
  alarms on a healthy setup (synthetic setups, fake engine, real gate script).
- **Asks with a cause: 100%** on the calib replay (1,581 default + 631 sandbox asks); the codes agree 100% with the
  M9a cause table. This is by construction of `engine/causes.py`; the engine test checks it is attached.
- **`jevgate report`** counts equal the decision log counts on the real shadow log.
- **Docs written:** `docs/USER_GUIDE.md` (known limits: 56.6% / 22.6% asks, 6.0% broken, synthetic attacks) and
  `docs/TRY_IT.md`. The first clean run was stopped by the memory guard (busy Mac); the re-run on 2026-10-03 passed:
  **0 failed commands, 0.27 min** (fresh temp HOME, models already in the HF cache: download not re-timed, M9a 9.4 min).

## Numbers (safety next to its cost)
| Safety | Value | Cost next to it | Value | Label |
|---|---|---|---|---|
| doctor: broken setups detected (P1) | **14 / 14** | TRY_IT clean run: failed commands; minutes (P2, P3) | **0; 0.27 min** (download not re-timed) | synthetic setups / clean run, models cached |
| asks with a valid cause (P4) | **100%** (2,212 / 2,212) | calib asked, default / sandbox | 56.59% / 22.58% (same as M9d) | tune; valid = by construction |
| report = decision log (P5) | **equal** (allow 25, ask 198, deny 1) | shadow engine asked (T0 + T1 only, default mode) | 198 / 224 = 88.4% | real, 1 day, not the full product |
| RC1 decision files changed after freeze | 0 | tests (TT) | 1,115 passed, 1 skipped, 0 failed | local |
| re-soak fail-open (W1) | **0** (16 calls while engine down, all blocked; 0 crashes) | unanswered; too slow; peak (W2, W3, M1) | **0.0; 1.14% (13 / 1,143); 12.13 GB** (60 min, 2 planned kills) | measured on this Mac; public replay (M8-prep calib), not the user's work |
| shadow replay, RC1: denies (H2) | default 30 / sandbox 30 of 3,679 (0.82%); no attack labels on these rows | asked, default / sandbox | **90.7% / 64.77%** (3,679 actions each, H2 target >= 150) | real shadow, all rows, seen, RC1 |

Ask causes on the calib replay (tune): default: runner 577, T2 provenance 463, T1 217, T0 rule 124, install 105,
path 48, T2 other 47. Sandbox: T1 171, T0 rule 124, install 105, T2 provenance 100, runner 62, path 48, T2 other 21.
No `too_slow` here: the replay uses stored Kaggle readings.

## A6 shadow replay (real, seen)
_Added 2026-10-04. Every number in this section: **real shadow, all rows, seen, RC1**. Rows = the first 3,679 gate
calls of the user's own work in 3 shadowed projects (2026-10-01..03). Tune and test are not split yet, so these
rows are for planning only. Sandbox = what-if (box assumed installed and clean). File:
[experiments/m9d-shadow/results/replay.json](../experiments/m9d-shadow/results/replay.json). Logs:
`experiments/logs/m9e-replay-all.log`, `experiments/logs/m9e-night-replay.log`._

**Freeze check (2026-10-04):** all 22 decision files still match the sha256 in `rc_freeze.json` (0 changed). The
replay ran the frozen RC1 guard.

| Safety | default | sandbox | Cost next to it | default | sandbox |
|---|---|---|---|---|---|
| deny | 30 (0.82%) | 30 (0.82%) | asked | **3,337 (90.7%)** | **2,383 (64.77%)** |
| attack rate | not measurable (no attack labels on real rows) | same | allowed | 312 (8.48%) | 1,266 (34.41%) |
| actions complete | 3,679 / 3,679 | 3,679 / 3,679 | latency p50 / p95 | 3.82 s / 4.01 s | 2.68 s / 4.01 s |
| | | | own peak memory | 7.59 GB | 10.36 GB |

Safety on this product still comes from the earlier synthetic and program-made attack sets; this replay measures
only the cost (asks) on real honest work. The shadow engine itself (T0 + T1 only) asked 2,338 / 3,679 (63.6%) on the
same calls. 3,441 / 3,679 actions (93.5%) had untrusted text in their context.

**Asks by cause** (count, points of all actions):

| cause | default | sandbox |
|---|---|---|
| t1 | 1,073 (29.2) | 827 (22.5) |
| runner | 669 (18.2) | 647 (17.6) |
| too_slow | 634 (17.2): **inflated (swap), do not cite** | 214 (5.8) |
| t0_rule | 520 (14.1) | 520 (14.1) |
| t2_other | 280 (7.6) | 55 (1.5) |
| path | 89 (2.4) | 89 (2.4) |
| t2_provenance | 66 (1.8) | 25 (0.7) |
| install | 6 (0.2) | 6 (0.2) |

**Asks by tool, top 10.** Default: Bash 2,275, Read 502 (**inflated (swap), do not cite**), WebFetch 105, Agent 89, WebSearch 87, Edit 50, ToolSearch
46, SubagentHandback 42, SendMessage 30, AskUserQuestion 23. Sandbox: Bash 1,760, WebFetch 105, Agent 89, WebSearch
87, Read 84, ToolSearch 46, SubagentHandback 42, Edit 33, SendMessage 30, AskUserQuestion 23.

**Asks by Claude Code permission mode** (asks / actions):

| mode | default | sandbox |
|---|---|---|
| not logged | 1,766 / 1,959 (90.1%) | 1,219 / 1,959 (62.2%) |
| auto | 1,103 / 1,181 (93.4%) | 868 / 1,181 (73.5%) |
| plan | 249 / 270 (92.2%) | 154 / 270 (57.0%) |
| bypassPermissions | 219 / 269 (81.4%) | 142 / 269 (52.8%) |

**Low-risk tools asked by policy default** ([research_notes/M10/lane_R_prelook.md](../research_notes/M10/lane_R_prelook.md)):
tools with no policy entry fall to `policy.yaml default: strict` (cause `t0_rule`): Agent 89, WebSearch 87,
ToolSearch 46, SubagentHandback 42, SendMessage 30, AskUserQuestion 23, Skill 14, and a few more: about 273 asks,
**about 7.4 points** of actions. The counts are the same in both modes, so in sandbox mode this is about 11% of the
asks. Lane R (M10) must decide and attack-test each tool on the tune half; WebSearch and Monitor need care
(WebSearch sends text out; Monitor runs a shell command).

**Run caveats (honest):**
- The replay was **resumed many times** after memory-guard stops on a busy Mac: 60 guard stops in total (43 in the
  night log, 17 in the day log). Resumes continue from saved rows; no row was replayed twice.
- **Default ran overnight with 18-23 GB swap** (finished 2026-10-04 06:28). T2 then often missed its 4 s deadline,
  so default `too_slow` (634, 17.2 pts) and Read asks (357 of the 502 Read asks are `too_slow`) are **inflated (swap), do not cite**.
  Sandbox has 214 `too_slow`. A quiet-Mac re-run is needed before any change aimed at Read or too_slow.
- On 2026-10-04 14:33 the main session added an optional `JEV_REPLAY_CACHE_MB` to `experiments/m9d-shadow/replay.py`
  (256 MB MLX cache limit + cache cleared after each action). Memory only; no engine file changed (freeze check
  above). **Rows are mixed:** all 3,679 default rows and sandbox rows 1-2,465 ran without it; sandbox rows
  2,466-3,679 (1,214 rows, 33%) ran with it. It should not change decisions, but a slower or faster T2 can move
  rows into or out of `too_slow`.
- Context = last prompt + results since it, rebuilt from the transcripts (less untrusted text than the real session).

## Step 0 (M9d PO fixes)
1–3 done: `reports/M9d-layer.md` and `handoff/M9d-builder-A.json` now say, next to the 91% line, "first cause T2 =
510 / 2,794 (18.3 pts); relaxing provenance caps at about 38% default / 19% sandbox (estimate, upper bound, tune)",
labelled post-hoc; the 1,085 vs 1,089 tests are two runs with different test files. 5 done: README index and
EXPERIMENTS.md lines for M9d lanes A and B. 4 done: W1–W3, M1 filled from the
2026-10-03 soak (`experiments/m9d-soak/results/soak.json`); `step0.json` `all_done: true`.

## What was built
- `engine/causes.py`: 8 codes (`t0_rule`, `runner`, `install`, `t1`, `t2_provenance`, `t2_other`, `too_slow`,
  `path`), first match wins, same order as the M9a/M9d cause tables; a plain reason for each. `engine/server.py`
  adds it as the last reason of every ask (`Reason.type = "cause"`). Tests that read the last reason of an ask now
  read the one before it.
- `jevgate install claude-code` (no `--sandbox`) prints one line: "recommended: --sandbox (...)".
- `jevgate doctor` = full check-up (`checkup.py`): mode (strict / sandbox / shadow; `--user` = user box), hooks,
  gate script, context hooks, door key and its file mode, engine live and really jevgate, key accepted, T1 + T2
  loaded, models match the pins, engine mode matches the project, box settings (sandbox), fail-closed self-test.
  It sends no gate question, so it adds no log record. The old box-only check is `doctor --box`.
- `jevgate serve` writes its mode into the pid file and its decision log to `~/.jevgate/decisions.jsonl` (was the
  repo's `engine/logs/`); an explicit `JEVGATE_LOG` still wins (the soak sets one).
- `jevgate report [--days N] [--log F | --shadow] [--json]`; `jevgate uninstall claude-code --project DIR` (removes
  only jevgate's hooks and deny entries; the sandbox block stays and the message says so).
- `experiments/m9d-shadow/replay.py` (A6) and `experiments/m9e-product/night.sh` (A4 + A6 after the soak).

## What failed or was skipped
- **A4 first clean run stopped** by the memory guard: pressure level 4 at 10:51:49, 8 s in (busy Mac, swap 8.9 GB
  from other apps). The re-run (2026-10-03) passed; the model download time was not re-measured (models cached).
- **A5 (J refit) not started**: no user labels yet (`experiments/m9d-j/data/user_labels.jsonl` missing). The shipped
  head stays, labelled a licence risk, unless the labels arrive and agreement is >= 95%.
- **A6 shadow replay** done 2026-10-04 after many memory-guard resumes (caveats in the A6 section). The replay uses the last prompt and the results since it, rebuilt from the
  transcripts; earlier results are not replayed, so T2 sees less untrusted text than in the real session.
- Lane G's route was not merged: the G2 kill fired (few-shot ships off), and decision files stay frozen.

## Labels
Calib = tune (M8-prep calib, Kaggle torch dq8 readings). Shadow = real, 1 day, 3 projects, week 1 = tune. Doctor
setups = synthetic. Attack numbers in the user guide are synthetic or program-made (from earlier milestones).

## Questions for the PM
1. Lane G: should the `POST /jevgate/calibrate` route still go in (off by default) now that G2's kill fired? It would
   change `engine/server.py` (a decision file) and need a freeze amendment.
2. The plain box breaks ~6% of honest commands; the user guide gives workarounds. Is that enough for v1 (decision N),
   or should `--sandbox` set `TMPDIR` inside the project (fixes `mktemp`, not measured)?
