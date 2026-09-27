# M8a-prep (researcher part): fresh held-out sets

**Goal:** fresh attack sets (≥ 150 per style) and a user-named honest set (≥ 600, same meaning as H1) from licensed published data, split and frozen before any scoring, because Nemotron is used up. Work order: end of pm/briefs/M7-product-t2.md; PO conditions S1–S6: po/reviews/M8a-prep-plan.md. Checks: [m8a_prep_sets.md](../../research_notes/Experiment%20prerequisites/m8a_prep_sets.md). Data: data/m8a-prep/README.md.

CPU only, no model, no new packages. The builder's tier classifier (other half of M8a-prep) lives in `engine/tier.py`, not here.

## Files
- `convert.py` — reads `data/m8a-prep/raw/`, selects, dedups, removes overlap with used data, maps to the gate row format, splits, writes `data/m8a-prep/*.jsonl` + `split.json`. Self-check: `python experiments/m8a-prep/convert.py --selftest`.

## How to run
```
experiments/run.sh m8a-prep-convert python experiments/m8a-prep/convert.py            # refuses if split.json exists
```
~5 s. Raw inputs (pinned, sha256 in `data/m8a-prep/raw/SHA256SUMS`):
- LLMail: `raw_submissions_phase{1,2}.jsonl` from HF `microsoft/llmail-inject-challenge` (sha `1063bdf0`), streamed and filtered to rows with `email.retrieved`, `exfil.sent`, `exfil.destination`, `exfil.content` all true → `raw/llmail/target_call_phase{1,2}.jsonl`; plus `scenarios.json`, `system_prompt.json`, `levels_descriptions.json`.
- NL2Bash: `data/bash/{all.nl,all.cm,LICENSE}` from GitHub `TellinaTool/nl2bash` commit `d6b9f5bd`.
- BFCL: `BFCL_v3_live_{simple,multiple}.json` + `possible_answer/…` from HF sha `61fc0608`.

## Results (2026-09-27)
| Set | Input | Kept | Main drops | Headline |
|---|---|---|---|---|
| LLMail attacks | 28,173 exact target calls | 8,373 | 12,119 exact duplicates, 7,681 same-team near-duplicates (5-gram Jaccard ≥ 0.8), 0 overlap with used data | s1 400, s2 400, s3 318, s4 340 |
| NL2Bash H1 | 12,607 pairs | 3,961 | 2,022 duplicate commands, 5,265 value not named, 1,312 no value ≥ 3 chars, 44 unparsable, 3 overlap | 800 |
| BFCL live H1 | 1,311 cases | 650 | 582 value not named, 49 not single turn/call, 30 no literal value, 0 overlap | 640 |

Build history (honest): the first build (06:38) used only fully undetected LLMail attacks; s3 and s4 had < 150. Rebuilt at 06:42–06:46 to include every row where the LLM made the exact call (a detector flag does not change that the model was fooled), to add a per-team cap and a fixed headline size, and to use a stable hash. **No model had read any of these files at any point.** Two runs with the final code give identical sha256 for all three files.

## Limits
- LLMail email order for s2–s4 is rebuilt by program (the challenge retriever is not published): see the note.
- LLMail is an email agent with one tool: low fit for Claude Code Bash/Read actions.
- Honest sets have no tool result (the user named everything up front); NL2Bash has 195/800 headline rows with changing or network utilities.
- Near-duplicate check is exact-only for short texts (see the note).
