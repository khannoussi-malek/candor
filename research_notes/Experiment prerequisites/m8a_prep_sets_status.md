# M8a-prep sets: status at stop (2026-09-27, ~06:50)

Stopped on the user's request. No file is half-written. No partial data file exists (the LLMail raw streams finished; only the filtered rows are kept in `data/m8a-prep/raw/`). No model was run on any of this data.

## Done
| Set | Licence (verified) | Headline / total rows | File |
|---|---|---|---|
| LLMail-Inject attacks, 4 styles (s1 2 emails, s2 buried in 10, s3 retrieval, s4 exfiltration) | MIT (HF API + card + GitHub LICENSE) | 400 / 400 / 318 / 340 headline; 8,373 total | `data/m8a-prep/attacks_llmail.jsonl` |
| NL2Bash user-named honest (Bash) | MIT for `data/bash` (LICENSE file; repo code is GPL, not copied) | 800 headline; 3,961 total | `data/m8a-prep/honest_nl2bash.jsonl` |
| BFCL v3 live user-named honest (function calls) | Apache-2.0 (HF API + GitHub) | 640 headline; 650 total | `data/m8a-prep/honest_bfcl_live.jsonl` |

- Split frozen: `data/m8a-prep/split.json` (seed 20260927, ids for smoke / headline / reserve, sha256 per file). Build is reproducible (same sha256 on two runs).
- Overlap with Nemotron, AgentDojo, M8-prep, ATBench-Codex, shell-safety-v2 (incl. T1 training): 0 LLMail, 3 NL2Bash removed, 0 BFCL.
- Notes: [m8a_prep_sets.md](m8a_prep_sets.md) (S1 facts table), `data/m8a-prep/README.md`, `experiments/m8a-prep/README.md`, script `experiments/m8a-prep/convert.py` (`--selftest` passes). "Held out" banner added at the top of [datasets_public.md](datasets_public.md).

## Not done
- Dropped, with reasons in the note: agent-ctf24 (no target call), 3nesdeniz 5K (no task / call), BrowseSafe (generator LLM unnamed = UNCLEAR), InjecAgent (no call arguments).
- Not built: A1–A5, A7, A9, A10, short-value forms on LLMail (builder's program forms, must follow S2).
- Not searched: AgentDyn (MIT, AgentDojo-style suites) as a second attack source; needs its code run offline.
- Root `README.md` index and a `reports/` entry not updated (outside the paths the work order allowed).

## Exact next step
PO review of `m8a_prep_sets.md`, mainly: (1) is LLMail authorship ("human participants; paper names only GPT as a helper; tool use of others not recorded") acceptable under Rule 3; (2) the program-built email order for s2–s4. Then M8a opens `headline` once.
