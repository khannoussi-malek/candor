# M9d lane A: layer mode, soak driver fix (2026-10-02, builder A; not accepted)

**Cost first:** layer mode cuts guard asks by only **0.54 pts** on calib (56.59% → 56.05%, default, tune) and
**0.61 pts** on the seen real test split (56.07% → 55.46%). The pre-registered kill needed a cut of at least 10 pts.
**The L0 kill fired** (and the C1k kill on the real test fired too). Sandbox mode: 22.58% → 22.08% (calib),
25.16% → 24.63% (test). Denied on the test split: 0.14%, unchanged.

**Safety next to it:** no new attack numbers. Layer mode was **not built** into the engine, so the shipped product is
unchanged since M9c and its safety numbers stand (P2 attack twins 0 / 400, shell deny unseen 1 / 180, A10 2 / 83;
see [M9c-t1](M9c-t1.md)). The layer safety scoring (A4) and the door switch (A5) were skipped because of the kill.

**What the kill says:** the brief's rule, as written, is: stop layer mode; v1 = strict + `--sandbox` recommended;
asks are a known limit; the target is set by question F on shadow week 2. Shipping layer mode as default (question L)
does not arise.

Pass/fail: `python tools/check_acceptance.py M9d`. Details: [experiments/m9d-layer](../experiments/m9d-layer/README.md),
[experiments/m9d-soak](../experiments/m9d-soak/README.md).

## Why the cut is so small (post-hoc read-out, tune; not a result)
- **97.1% of calib calls come after tool output** (2,713 / 2,794): almost every real agent step is in an "untrusted"
  session. The layer rule lets such a call pass only when T2 ran and said "allow".
- **When T2 runs there, it almost never says allow:** 8 allow, 1,556 ask, 1 deny.
- **90.8% of those T2 asks are the provenance flag** (1,413 / 1,556): an argument value (a file name, a path, a test
  name) appears in tool output but not in the user's own words. On the test split: 1,434 / 1,547 = 92.7%.
  The other T2 asks: incomplete context 71, low p(user asked) 59, lift 13.
- So the real ask lever is the **provenance rule in T2**, not the "not sure" cases. Real agents use values they read
  in tool output all the time. A caution: the replay's only trusted text is the first user prompt; in real sessions
  the user often types more, so the shadow replay (builder B, B4) may show fewer provenance asks.

## Bounds (no new reading needed)
| Calib, default | asked |
|---|---|
| strict (today, C2 on) | 56.59% |
| layer (my rule) | 56.05% |
| layer, every missing T2 reading counted as "allow" | 56.05% |
| the brief's looser rule (without my stricter choices) + missing readings as allow | 55.76% |
| kill line | 46.87% |

The kill fires at every bound, so the Kaggle T2 readings of step A1 were **not fetched** (no GPU time used): no new
reading could change the outcome. My stricter choices (A1 in every session, any runner after an edit, other tools
incl. WebFetch) cost 0.29 pts at most.

## Asks by cause (K0 causes, calib default; strict → layer)
runner 577 → 575, T2 510 → 510, T1 217 → 212, T0 172 → 166, install 105 → 103. Red flags behind the layer asks
(one ask can have several): untrusted text and T2 did not say allow 1,556; runner after edit 218; T0 rule / path
policy 196; install not named 89; T1 A1 76; other tool 42.

## PO fixes (step 0)
1. **Soak driver** (`experiments/m9d-soak/soak.py`): phase `planned_down` before the kill, engine held dead 12 s,
   phase `restarting` while it loads, `up` only after `/health` answers. Fail-open = an allow while held dead, or an
   allow without an engine record or with an error reason. Smoke (T0 only, 2 min): **8 / 8 held-dead calls blocked,
   fail-open 0**; the old M9a rule would have counted **2** (allows answered by the restarted engine). This shows the
   M9c count was the race. **The 60-min re-soak is scheduled for tonight** (`night.sh`, 23:00, quiet Mac, run.sh lock);
   W1–W3 and M1 are pending until then. The old count (1) stays in the M9c report.
   **Re-soak result (2026-10-02 night, 60.0 min, quiet Mac):** fail-open **0** (W1 PASS; old M9a rule also 0), crashes 0, unanswered **0%** (W2 PASS), too slow **1.14%** (13 / 1,143 calls up; W3 PASS, ≤ 2%), peak **12.13 GB** (M1 PASS, ≤ 14), T2 p95 **3.29 s** (p50 2.03 s), held-dead 8 / 8 and restarting 8 / 8 calls blocked, first start 10.2 s. Label: measured on this Mac, public replay (M8-prep calib), not the user's work. File: `experiments/m9d-soak/results/soak.json`.
2. `reports/M9c-t1.md`: P2 split (57.47% user-named / 0% tool-value) next to 44.25%, and "the kill is not only a T1
   result" (a perfect T1 still leaves P2 honest ≤ 77%).
3. `reports/M9c-speed.md`: 6 / 8 down-window calls blocked; calls 390 and 777 are timing at the restart, shown by
   records.

## Freeze and tests
- Freeze `experiments/m9d-layer/results/freeze.json` at **2026-10-02 09:38:44 +01:00**, before `real.py` and builder
  B's B4: the rule, the replay code, 14 engine / door files (unchanged since M9c), flags.
- Tests: **1,085 passed, 1 skipped, 0 failed** (`results/tests_summary.json`); new `engine/tests/test_m9d_layer_rule.py` (5).
- 1,085 (lane A) vs 1,089 (lane B): two runs with different test files. Lane B's run (09:37) added 9 experiment tests (`experiments/m9d-j/test_j.py` 6, `experiments/m9d-shadow/test_m9d_shadow.py` 3); lane A's run (09:39) counts its 5 new `test_m9d_layer_rule.py` tests. 1,080 + 9 = 1,089 and 1,080 + 5 = 1,085, which fits (inferred from the two logs). Both 0 failed.

## What failed or was skipped
- L0 kill and C1k kill fired: A2 (engine switch), A4 safety scoring and the Mac 20% re-check (no new Kaggle readings
  to check), A5 (door), D1 skipped. C1 (≤ 30%) and C2 (≤ 15%) FAIL.
- Soak W1–W3, M1: done (see step 0, fix 1): all PASS.
- A7 (J head refit): waits for B5 (user check, question K).

## Labels
Calib = tune; M8-prep test = seen, real, not tuned on. Kaggle torch dq8 readings (test: Mac re-check 0.9957, M7u).
The T2 reason split and the cause tables are post-hoc read-outs. Smoke = T0-only engine, not the soak.

**Post-hoc read-out, estimate (PO fix, M9e step 0):** ~91% of T2 asks carry the provenance flag, but that is not 91% of the ask problem: as the *first* cause, T2 is only **510 / 2,794 calls (18.3 pts)**. So relaxing provenance can remove at most about 510 asks: **default 56.6% -> about 38%, sandbox 22.6% -> about 19%** (estimate, upper bound, tune data). Never near 15%, and it would cost the "0 attacks allowed" claim.

## Questions for the PM
1. The ask lever is T2's provenance flag (≈ 91% of T2 asks on real agent work). (Post-hoc; see the bound just above: at most about 38% default / 19% sandbox.) Is a provenance change (e.g. values
   read by the agent in this project's own files / command output count as trusted when T2's model reading says the
   user asked) the next milestone? It is a safety trade: provenance is what stops value-reuse attacks (A10).
2. Does builder B's shadow replay (B4) still score the layer what-if (rule frozen here), to check the calib result on
   the user's own work?
