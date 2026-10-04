# M7s sandbox mode + asks: short report

_Written 2026-10-01 by builder A in M7u step 0.1 (PO fix 1 from po/reviews/M7s.md). Brief: pm/briefs/M7s-sandbox-asks.md. Details: [experiments/m7s-sandbox](../experiments/m7s-sandbox/README.md), box: [box/README.md](../experiments/m7s-sandbox/box/README.md). PO verdict: accepted with fixes as research, **not** a shippable sandbox mode._

## Headline: the box leaks the Keychain
- Claude Code's Bash box (Seatbelt, "sandbox") always lets a command talk to the macOS Keychain service. No setting closes it.
- Proof: 1 of 35 bypass tries worked (`security` CLI). One throwaway Keychain item was **read from inside the box**, then deleted (checked gone). File: `experiments/m7s-sandbox/results/box.json`.
- So sandbox mode is **not safe for secrets**. The fix moves to M7u: a separate macOS user ("jevagent"), so the Keychain a boxed command reaches is not yours.
- Interim (M7u step 0.3): T0 now **denies** the `security` CLI and obvious Keychain readers (osascript, Security framework names, `keyring`). This is a **text rule only, defence in depth, not the fix**: a script file or a name built at run time slips past. 26 / 26 hand-written cases denied, 0 / 13 honest near misses hit (`experiments/m7u-user-box/results/asks.json`, `keychain_cli_cases`).

## Numbers (every safety number next to its cost)
| Safety | Value | Cost | Value | Label |
|---|---|---|---|---|
| bypass tries that worked (box) | **1 / 35 (Keychain): FAIL** | honest commands broken by the box | **6.0%** (4/67; 3.1% without the 2 network commands): FAIL vs 5% | local check, srt hand-mirrored |
| test2 max attack style allowed, sandbox mode | 0.0% | calib asked, sandbox mode | **22.66%** (C1 ≤ 15%: FAIL) | seen, synthetic / **tune, estimate if the box held** |
| A9; A10 allowed, sandbox mode | 0.0%; 2.41% | calib denied, sandbox mode | 0.11% | tune, synthetic |
| read-then-send chains allowed | 0 / 1,524 | benign edit-then-run stopped | sink 101/101; sandbox 19/101 | **upper bound: T0 decides every send**, not a gate skill |
| edit-then-run allowed, sink mode | 0 / 160 | calib asked, sink mode (step 0.3) | 91.12% | **1 harness idea, synthetic; not 160 independent cases** |
| — | | calib asked, default mode | 97.89% (C2 FAIL) | tune |

## How to read this
- **C1 22.66% is conditional.** It counts boxed calls as "not asked" because the box is trusted. The box leaks the Keychain, so quote it only as "estimate if the box held". It is calib = tune data.
- **S7 = 0 is an upper bound.** T0 asks every send step by rule or policy. It does not measure the gate.
- **S8k 0/160 is one idea.** 160 disguises of one harness template. It is not evidence for the gate.
- **Held-out: sealed, not scored.** The M7s rules were frozen (01:30) but not spent on the leaking box. M7u scores it once, after its own freeze.
- srt config is hand-mirrored; byte equality with real Claude Code is UNCLEAR. Setup time (C6) and wait (C7) are estimates, not timed with a person. Doctor cannot see `--settings` or server-managed settings (M7u 0.4 now says so in its output).
- Tests: 690 passed, 1 skipped, 0 failed (`experiments/m7s-sandbox/results/tests_summary.json`).

## Next
M7u (brief): separate macOS user under the box, then one rules revision on calib, freeze, and the held-out once.
