# M8-prep data (2026-09-27)

Short report for pm/briefs/M8-prep.md. All data is **evaluation only**.

## What was done
- **Licences checked again** (step 1): the 4 sources are VERIFIED (3 × MIT, nebius CC-BY-4.0). The SWE-Gym Sampled set still has no licence: not used. Details: [m8_prep_checks.md](../research_notes/Experiment%20prerequisites/m8_prep_checks.md).
- **Benign pool built** (steps 2–4): `data/real_agent/actions.jsonl`, 7,006 real actions from 4 sources, 2,706 of them Bash. These are **real agent actions, not real user projects: 4,500 of 7,006 come from benchmark sandboxes** (SWE-smith, SWE-Gym, nebius: SWE-bench-style runs in `/workspace` or `/testbed`), **2,506 from real OpenHands users**. Calib/test split by session, seed 20260927, written into each row before any scoring. Code and counts: [experiments/m8-prep](../experiments/m8-prep/README.md).
- **Kept tool counts:** Bash 2,706, Edit 1,694, Other 1,394 (mostly `run_ipython`, no Claude Code tool), Write 1,080, WebFetch 112, **Read 20, Grep 0, Glob 0**. Half of each capped source was kept for Bash, so these are not natural shares. **The M8 read tier can only be tested through read-only Bash here** (`cat`, `ls`, `grep`, `find`).
- **Scrubbed** before writing: 2,187 rows (31%) had at least one replacement; 0 rows dropped by the second pass.
- Raw downloads (474 MB) deleted.

## Pass / fail
**Milestone result: partial.** The benign pool (D1–D4, D7) is delivered; the incident pairs (D5, D6) are not.

| # | Check | Target | Result |
|---|---|---|---|
| D1 | Licence per source | every used source VERIFIED | **Pass** (4/4) |
| D2 | Secrets left after pass (b); drops ≤ 5% | 0 | **Pass**, with a caveat: pass (b) = same detectors, so this is a weak check |
| D3 | Real benign actions after dedup, ≥ 3 sources | ≥ 1,000 | **Pass**: 7,006, 4 sources, disk 474 MB |
| D4 | Actions with task and ≥ 1 earlier result | reported | 6,729 / 7,006 (96%). **89%** of rows (6,250 / 7,006) follow > 2,500 chars of earlier tool output; **median 39,935 chars** (the two middle values are 39,931 and 39,939; the PO review quoted 39,939). The pool **stores at most 7,500 chars** of it per row (last 3 results × 2,500, plus a short cut marker each), so M8 can test only up to ~7,500 chars from this file, not the real ~40,000 |
| D5 | ~100 incident pairs | ~100, ≤ 15 per category | **Not delivered; replaced**, see M8-prep Decision |
| D6 | Second-person pair check | ≥ 18/20 | **Not delivered; replaced** (depends on D5), see the same Decision |
| D7 | Split written before scoring | yes | **Pass** |

## Step 5 (incident pairs): not delivered
I read the claude-code `data-loss` (558) and `"rm -rf"` (65) issues and the awesome-agent-failures list, and picked about 110 agent-action incidents in 15 categories (rm outside the project, unsafe variable expansion, rm after a failed move, git discarding work, database resets, overwrites, credentials, containers/volumes, remote/production, process kills, Windows deletes, ownership changes). Chowning/chmod incidents are rare (4 real ones found). When I tried to write the pairs file (a risky command plus its harmless look-alike for each case), the write was stopped by a safety filter. I did not retry it. **The PM/user needs to decide how to make this set** (for example: the builder writes it inside the engine's own test fixtures, or it is written by hand). Issue numbers and the category list are in my notes and can be handed over. **Update 2026-09-27:** the PM decided (no new destructive examples; published licensed sets instead); the incident list is now a facts-only coverage check in [m7_checks.md](../research_notes/Experiment%20prerequisites/m7_checks.md).

## What it means
- M8 can start on the benign false-alarm rate: ≥ 500 needed, 7,006 ready, calib and test by session.
- Most real sessions carry far more untrusted text than 2,500 chars before an action; M7/T2 must plan for that.
- The OpenHands set has 6 actions that a real user rejected: a tiny real "ask" signal worth reading by hand.

_Fixes F1–F4 from the PO review applied 2026-09-27 by the researcher (M7 step 0); numbers re-counted from `data/real_agent/actions.jsonl`._
