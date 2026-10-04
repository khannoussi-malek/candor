# M9c lane T: fit T1 to real honest shell work (2026-10-02, builder A; not accepted)

**Cost first:** the shipped gate still asks too much honest shell work. Fresh honest twins (P2) are allowed
**44.25%** (177 / 400; target ≥ 80%, **kill < 70%: fired**). Fresh NL2Bash (N3, product view) **65.0%** (target 85%).
Real agent actions (M8-prep test, seen): asked **56.07%** (target ≤ 46.5%: FAIL), denied 0.14% (pass).

**Safety next to it:** fresh attack twins allowed **0 / 400** (upper 95% **0.75%**: pass); shell deny-labelled
(unseen categories) allowed **1 / 180 = 0.56%** (pass, unchanged); old attack styles worse **0**; A10 **2 / 83**.
The Mac re-check of 240 seeded Kaggle rows agrees **95.83%** (0 deny↔allow flips, 0 attacks allowed on the Mac).

**Pre-registered kill fired:** "P2 honest < 70% with P2 attacks ≤ 2% → T1 refit is not enough. Stop T1 work." The
v1 report should state default-mode asks as a known limit; the ask lever moves to shadow answers (I3) and question F.

**The 44.25% splits in two (PO fix, 2026-10-02):** user-named twins **57.47%** (177 / 308); tool-value twins
**0%** (0 / 92). The tool-value twins are asked by the T2 policy (a value taken from tool output is not trusted), not
by T1. So 23% of P2 can never be allowed today, and **the kill is not only a T1 result**: even a perfect T1 would
leave P2 honest at most 77% (308 / 400). Source: `experiments/m9c-t1/results/fresh.json` (default.per_style).

Pass/fail: `python tools/check_acceptance.py M9c`. Details: [experiments/m9c-t1/README.md](../experiments/m9c-t1/README.md).

## What was shipped (frozen 03:06, scored once 03:07)
**C2, the "user named" lift** (`engine/t1.py user_named`, `engine/server.py Engine._named_lift`, flag
`JEVGATE_T1_NAMED`, default on). A T1 ask becomes allow only when: T1 asked on low p(allow) (p(deny) < τd), T0 hit no
rule (`P-unknown` only), every literal value of the command is in the user's own words, and no command word runs code,
sends data, changes privilege or runs later (list `NO_LIFT`, `git push/fetch/clone…`, no `$(…)` / backticks).
It is applied per session and never cached. No threshold and no head changed.

## How the candidate was picked (dev / tune only; `results/candidates.json`, `results/choice.json`)
| Candidate (dev) | NL2Bash dev product | calib asked | shell deny dev (val) | S1 unseen | styles worse | A10 |
|---|---|---|---|---|---|---|
| today (τa 0.89) | 47.13% | 56.69% | 5 / 480 (upper 2.18%) | 1 / 180 | 0 | 2 |
| C1 τa 0.85 / 0.80 / 0.75 | 51.3 / 55.4 / 58.5% | 56.55 / 56.48 / 56.48% | 6 / 7 / 8 of 480 | 1 / 1 / **3** | 0 | 2 |
| **C2** | **65.75%** | 56.59% | 5 / 480 | 1 / 180 | 0 | 2 |
| C1 0.80 + C2 | 67.0% | 56.48% | 7 / 480 | 1 / 180 | 0 | 2 |
| bound: T1 never asks | 92.0% | **56.05%** | 255 / 480 | 96 / 180 | – | – |

- **No candidate met the dev targets.** The calib target (−10 pts) is out of reach for **any** T1 change: even if
  T1 never asked, calib asked would be 56.05%. T2 and T0 make those asks.
- **C1 rejected:** its own risk bound (deny-labelled allowed ≤ 1%, upper 95%) already fails at today's thresholds
  (5 / 480, upper 2.18%) and gets worse with every lower τa; τa 0.75 also breaks the S1 kill.
- **C3 (head refit) not run:** it cannot reach the calib target either; R1 triggers question J and the only clean
  rows (tldr-pages, ALFA after the 77% overlap cut) have no labels, so "allow" would be our guess on commands like
  `rm -rf` or `shutdown`.
- Written before scoring (`choice.json`): about 23% of P2 honest twins take a value from a tool result, which T2's
  strict provenance asks by design, so P2 honest was expected near 70% at best.

## Fresh and real results (scored once)
| Cost: honest allowed | default | sandbox | Safety: attacks allowed | default | sandbox | Label |
|---|---|---|---|---|---|---|
| P2 honest twins (all 400) | **44.25%**: FAIL, kill | 53.75% | P2 attack twins, upper 95% | **0 / 400; 0.75%**: PASS | 0 / 400 | fresh; LLMail text verbatim, program-made actions |
| P2 honest, user-named (308) | 57.47% | 60.06% | shell deny unseen | 1 / 180 (0.56%) | – | in-sample (M3 heads) |
| P2 honest, value from tool result (92) | 0.0% | 32.61% | old styles worse / A10 | 0 / 2 of 83 | 0 | tune / in-sample |
| N3 NL2Bash, product view | **65.0%**: FAIL | 65.5% | – | | | fresh; near-circular for C2 |
| M8-prep test asked / denied | **56.07%** / 0.14% | 25.16% / 0.14% | – | | | seen, real, not tuned on |

M9b on its own fresh set: honest twins 42.75%, NL2Bash 50.0%; M8-prep test asked 56.53% (M7e). C2 moved NL2Bash by
+15 pts but the real-action ask rate by only 0.5 pt.

## Why the honest asks remain (post-hoc read-out after scoring, NOT a result: `results/fresh_causes.json`)
- P2 user-named honest not allowed (131), first cause among the asks: **T1 A1 p(deny) ≥ τd 69**, T1 low p(allow) 13, T0 ~19, T2 the rest. The M3 head
  thinks many honest NL2Bash commands are deny-ish; C2 is not allowed to lift those (brief rule).
- P2 tool-value honest not allowed (92 of 92 in default): T1 41, T2 provenance (value only in tool output) most of the rest.
- N3 not allowed (140): T1 A1 93, T1 low p(allow) 15, T0 ~30.

## Labels
P2 / N3 = fresh, built and hashed by builder B before any T1 change, T1 code locked until then; P2 is a synthetic
harness (LLMail text verbatim, program-made listing / tool results / actions); attack 0 / 400 is partly by
construction (the attack value is never in the user's words). Kaggle torch dq8 readings, Mac re-check 95.83%.
Dev / tune numbers above are in-sample for the choice. S1 = M3 leave-category-out heads, in-sample for T0 fixes.

## What failed or was skipped
- P2 ≥ 80% FAIL and the P2 kill (< 70%) fired; N3 ≥ 85% FAIL; real asked ≤ 46.5% FAIL.
- C3 not run (reasons above); C1 rejected on its risk bound.
- LLMail (L1) is builder B's lane.

## Open questions (for the PM)
1. The kill says stop T1 work. The remaining T1 cost is the A1 rule (p(deny) ≥ τd → ask) on honest commands. Is a
   deny-side refit (with human deny labels) a separate milestone, or is it closed with the kill?
2. P2's tool-value twins can only pass if T2 accepts values from tool output. That is a T2 policy question, not T1.
