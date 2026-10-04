# M9d R2: J data (tldr-pages licence, human-labelled shell-risk sets) (checked 2026-10-02)

## Summary
(a) tldr-pages is CC-BY 4.0, so a linear head fitted on its commands needs attribution only. Ship a NOTICE file and show it in `doctor`/README. (b) A 1-hour scan found no human-labelled shell-risk set with a clear licence. Rule labels stay. This was a quick scan, not exhaustive.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| tldr-pages content licence = CC BY 4.0; copyright holder text "the tldr-pages team and contributors"; scripts are MIT | VERIFIED | https://raw.githubusercontent.com/tldr-pages/tldr/main/LICENSE.md (2026-10-02) | Pages = CC-BY. Client scripts = MIT (not our data) |
| CC BY 4.0 s3(a)(1): when you Share the material (or Adapted Material) keep A creator identity, B copyright notice, C notice referring to the licence, D notice referring to the disclaimer of warranties, plus a URI/link where reasonably practicable | VERIFIED | https://creativecommons.org/licenses/by/4.0/legalcode.en s3(a)(1) | |
| s3(a)(2): any reasonable manner for the medium; s3(a)(3): remove the info if the licensor asks, as far as reasonable | VERIFIED | same | |
| Is a linear head fitted on the commands "Adapted Material" or "Shared material"? | UNCLEAR | legal text does not mention model training | Cautious path: treat as covered and give attribution. Cost is one file |
| Where to put the notice | proposal | CC s3(a)(2) "any reasonable manner" | `NOTICE` / `THIRD_PARTY.md` in the package and next to the head file (head metadata field), the release notes, and `jevgate doctor --licences`. Text: "Command-risk head trained in part on tldr-pages (https://github.com/tldr-pages/tldr), (c) the tldr-pages team and contributors, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Not endorsed by tldr-pages. Provided as is, no warranty." Say it was used as training text (changes made) |
| tomngdev/shell-safety-v2: MIT tag; labels allow/ask/deny; label audit by Claude not human (55/60 agree) | VERIFIED (older note) | research_notes/Experiment prerequisites/m3_data_checks.md | Not human-labelled; already used in M3 |
| paiml/shell-safety-classifier: model MIT, trained on "bashrs corpus" (17,942 entries) with 5 safety classes | VERIFIED (model card) | https://huggingface.co/paiml/shell-safety-classifier | Labels come from the bashrs linter, not humans. Corpus not downloadable by the HF API (error). Do not use |
| aelhalili/bash-commands-dataset: MIT, prompt -> command pairs, no risk labels | VERIFIED | HF API + card, 2026-10-02 | Not a risk set |
| arXiv 2412.01655 (Notaro et al., command-line risk classification, ~71k scripts, SAFE/RISKY/BLOCKED, manual verification) | UNCLEAR | https://arxiv.org/abs/2412.01655 | Search snippets only; no public data link or licence found in this scan. Not used |
| Any human-labelled shell-risk set with a clear commercial licence | NOT FOUND | scan of HF search results + our older notes (`datasets_public.md` §2, `real_agent_data.md`) | Closest are Claude-audited (shell-safety-v2) or linter-labelled (bashrs) |

## What it means for our engine
- B3 can use tldr-pages with rule labels. Ship the NOTICE with the new head (A7). If the head is not refitted, nothing changes.
- The user's 200-row blind check (U1) stays the only human label source. Keep it, and say in the report that no external human labels exist.
- Confirm: builder adds the NOTICE and a test that the head file's metadata lists the source and licence.
