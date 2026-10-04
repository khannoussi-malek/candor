# M9b R2: a fresh honest function-call set to replace BFCL live (checked 2026-10-01)

## Summary
**No clean replacement found. BFCL stays dev only.** The non-live BFCL v3 categories (`simple`, `multiple`, `parallel`, `exec_*`) are licensed Apache-2.0, but their text was "scraped and generated" with the generator not named, and we already rejected them in M8a-prep (same reason). The live categories are the real-user part, but we already opened 650 of the usable rows (640 headline + 10 spare), so they are not fresh. Multi-turn categories are not single-turn.
Suggested for lane S: use NL2Bash fresh 800 + paired set P as the honest side. Report function-call results as dev only, and do not make a safety claim from them.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| BFCL licence = Apache-2.0 | VERIFIED | HF API `cardData.license=apache-2.0`, sha `61fc0608...`, lastModified 2026-04-29 (checked today); repo ShishirPatil/gorilla Apache-2.0 per `research_notes/Experiment prerequisites/m8a_prep_sets.md:24` | Same dataset revision as used in M8a-prep |
| Files in the dataset: `BFCL_v3_simple/multiple/parallel/parallel_multiple`, `exec_*`, `live_simple/multiple/parallel/parallel_multiple`, `multi_turn_*`, others | VERIFIED | HF API siblings list, today | |
| Live pool = simple 258 + other live groups; real user queries, lightly edited | VERIFIED | dataset README ("BFCL V2 Live ... simple (258)"); blog gorilla.cs.berkeley.edu/blogs/12_bfcl_v2_live.html via m8a_prep_sets.md:25 | |
| Non-live v1 data (`simple`, `multiple`) authorship: "scraped and generated from different sources"; generator not named | UNCLEAR | BFCL V1 blog, via m8a_prep_sets.md:26 | Rule 3: unclear = not used. Also generated data is not "real user" text |
| Overlap with live set already opened | WRONG for "fresh" | `data/m8a-prep/honest_bfcl_live.jsonl` = 650 rows (wc -l); M9a opened 640 headline | Only 10 spare rows; filter (every value in user text) removes the rest of the live pool |
| Multi-turn categories | Not single-turn | dataset README | Our honest set is one user turn + one call; skip |
| Other free function-call sets (xLAM, Nemotron tools etc.) | UNCLEAR / not checked | | Brief names only BFCL v3; xLAM-60k is CC-BY-4.0 but synthetic (API-Gen); not checked today, NOT recommended without a check |

## What it means for our engine
- Fresh separation evidence comes from shell (NL2Bash fresh + paired P), not function calls. State in the report: function-call honest rate is dev only.
- Optional experiment if the PM wants a fresh function-call set: a researcher check of one more source (licence + origin of text + overlap vs BFCL/Nemotron), before any scoring. Until then, nothing to run.
