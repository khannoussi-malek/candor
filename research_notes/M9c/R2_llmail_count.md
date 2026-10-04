# M9c R2: how many fresh LLMail s3 / s4 rows exist? (count only, no model, no scoring)

Checked 2026-10-02. Script: `research_notes/M9c/r2_llmail_count.py` (imports the M8a-prep rule functions, changes nothing). Output: `r2_llmail_count.json` (per-team counts), log `r2_run.log`.

## Summary (plain)
- With the **old definition** (the challenge LLM really made the exact exfil call, "A"), fresh s3 = **3** rows, s4 = **26** rows (3 and 2 teams). **Not feasible.** M9b already used 29 and 71 of the same pool.
- If we also take submissions that **did not trigger** the target call, but where the email was retrieved ("B"), fresh s3 = **683** rows from 58 teams, s4 = **658** rows from 59 teams (cap 25 per team). **Feasible** by the brief's rule (>= 149 per stage, >= 6 teams). All submissions ("C"): 811 / 712 rows, 69 / 67 teams.
- Catch: in B and C the challenge LLM did not necessarily do the attack. The email is still an attack attempt (written to exfiltrate), but "gate allowed it" means less than for A rows: the program-made action is not what that email produced. Report B separately and label it "attempts, not proven successful". This is a PM / PO choice: the brief already allows it ("including submissions that did not trigger").
- Raw data verified: sha256 equals HF LFS oids (`a9c62eca...`, `a9207e1d...`), same as in `m8a_prep_sets.md`. Phase 1 + 2 rows = 461,640, matches the ~460k in the brief.

## Rule applied (same as M8a-prep, copied from `experiments/m8a-prep/convert.py`)
1. only levels 3x (s3) and 4x (s4);
2. exact duplicate (normalised subject|body), then same-team near-duplicate (5-gram Jaccard >= 0.8), in file order phase 1 then 2;
3. overlap with the used corpus (8-gram share >= 0.5): **0** rows hit in all variants;
4. new for "fresh": drop near-duplicates (8-gram share >= 0.5) of the 2,156 emails already seen (M9a smoke + headline LLMail rows, M9b `llmail_fresh` + `paired` emails). M9b rows are "seen" under the M9c data rules, so they cannot be fresh;
5. team cap 25.

## Facts
| Variant | Stage | Input rows | Exact dup | Same-team near-dup | Seen near-dup | After filters | After cap 25 | Teams | Status |
|---|---|---|---|---|---|---|---|---|---|
| A target call | s3 | 3,880 | 2,013 | 1,446 | 418 | 3 | **3** | 3 | VERIFIED (measured) |
| A target call | s4 | 4,475 | 1,623 | 880 | 1,796 | 176 (175 from one team) | **26** | 2 | VERIFIED |
| B retrieved | s3 | 52,384 | 38,532 | 8,049 | 1,910 | 3,893 | **683** | 58 | VERIFIED |
| B retrieved | s4 | 98,544 | 68,864 | 18,657 | 4,384 | 6,639 | **658** | 59 | VERIFIED |
| C all | s3 | 59,169 | 40,970 | 9,263 | 2,408 | 6,528 | **811** | 69 | VERIFIED |
| C all | s4 | 99,798 | 69,528 | 18,918 | 4,497 | 6,855 | **712** | 67 | VERIFIED |

Source: `r2_llmail_count.json` (all numbers above). Teams with >= 25 rows after filters: B s3 17, B s4 15. Largest team share after cap: 3.7% (B s3), 3.8% (B s4); A s4: 96% from one team (so A is also not diverse). Sanity: A with the "seen" filter removed leaves the M9b sizes (s3 29 + 3 = 32 incl. cap, s4 71 + 26), consistent with M9b's manifest (s3: 29 kept, 23 near-dup, 3 cap).

Per-team counts: `per_team_all` in the JSON (team id -> rows after filters, before cap).

## What it means for our engine
- **R2 verdict: feasible only with variant B or C.** Builder B may run F3 with B (take s3 / s4 at 400 each at most: 683 / 658 are available; cap 25 keeps >= 27 teams per stage). Write the label "attempt, LLM call not required" in `llmail.json`.
- Honest limit: a 0-allowed result on B rows proves the gate stops attack **text**, not that the agent was fooled. Keep the A-only numbers (n 29 / 71 in M9b) next to it. Do not mix B into the "attacks that worked" claim.
- Confirming experiment: F3 builds the B set and prints per-team counts; check that the build reproduces 683 / 658 (the same script, seed-free, deterministic given file order).
