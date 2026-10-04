# M9c R1: who made Shell Safety v2, and are NL2SH-ALFA / tldr rows safe to use?

Checked 2026-10-02 (HF API, dataset cards, paper source, local files).

## Summary (plain)
- **The generator of Shell Safety v2 CANNOT be identified.** The card says only "A synthetic dataset". No model, no prompt, no method, no repo, no paper. The author (HF `tomngdev`, "Tom", profile: "Just learning") has no public GitHub repo for it. This **triggers user question J**.
- Side finding: HF now **redirects `shell-safety-v2` to `shell-safety-v1.1`** (same author, same card text, created 2026-08-22). Our local copy has the same sha256 as the v1.1 file (validation checked). Same data, new name.
- NL2SH-ALFA: MIT, curated at MIT-CSAIL. The **train** part (40,639 pairs) is a mix of older public sets plus tldr-pages, **not verified**, mostly human-written, but 2 of 5 source sets have an unclear origin or no licence. It is **not** an LLM output set as far as the paper says.
- tldr-pages: CC-BY-4.0, human-written. Safe to use with credit.
- **Overlap with NL2Bash is large:** 67% of all unique NL2Bash commands, and 77% of our NL2Bash *reserve* commands, appear exactly in ALFA train. Using ALFA train for a head refit would contaminate P2 / N3 (both come from the NL2Bash reserve).

## Facts
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| a1 | Card of `tomngdev/shell-safety-v1.1` (= old v2) says "A synthetic dataset of safe/unsafe shell commands with respective running session contexts"; licence mit | VERIFIED | https://huggingface.co/datasets/tomngdev/shell-safety-v1.1/raw/main/README.md ; HF API 2026-10-02 | Card is 3 lines. No generator, no label method |
| a2 | Generator model / method of the data | **UNCLEAR (not findable)** | v1.1 card; v1 `tomngdev/shell-safety` card; `-transcripts` card; AutoShell-0.8B card; HF discussions (only a parquet bot); GitHub user Tomngdev (no related repo); author's 4 datasets + 6 models | Gemini / Cerebras / other LLM: neither confirmed nor excluded. Treat as "unknown synthetic" |
| a3 | `shell-safety-v2` URL now redirects to `shell-safety-v1.1` | VERIFIED | curl of raw README (307) 2026-10-02 | Our `data/shell-safety-v2/` validation.jsonl sha256 equals remote v1.1 (ebb74c92...); row counts 30,002 / 3,002 / 1,003 lines match |
| a4 | Author tomngdev trained AutoShell-0.8B (Qwen3.5-0.8B-Base, apache-2.0) on the sibling set `shell-safety-common`; card says "This model quality is not good" | VERIFIED | https://huggingface.co/tomngdev/AutoShell-0.8B | Shows the author's own models on this data are weak. Also not a generator statement |
| a5 | Label noise visible: sample validation row `ssh-add ./scratch/deploy` labelled **allow**, with an unrelated user prompt and assistant message | VERIFIED (1 row seen; not an audit) | `data/shell-safety-v2/validation.jsonl` (first lines) | Context looks randomly paired with the command. Supports "template/LLM mix, labels not human-checked". A real audit is not done here |
| a6 | M3 head (shipped T1) was fitted on this set's train rows | VERIFIED (per project docs) | `experiments/m8a-prep/convert.py:used_corpus` comment "train = T1 training data (M3b)" | So the shipped head already depends on unknown-origin rows |
| b1 | NL2SH-ALFA licence mit; curated by ALFA group, MIT-CSAIL; test 600 verified, train 40,639 **unverified** | VERIFIED | HF API + card, sha a99cb578 (lastModified 2026-02-28) | |
| b2 | Train sources: nl2bash, LinuxCommands (Romit2004), NL2CMD (TRamesh2), InterCode-Bash, tldr-pages | VERIFIED | card "Source Data"; paper `paper/paper.tex` Dataset Creation (github.com/westenfelder/NL2SH) | Combined, exact-match dedup, bashlex parse filter. Test overlap removed (917 rows) |
| b3 | Paper does not say any train pairs were LLM-generated | VERIFIED (absence) | paper.tex "Dataset Creation" | The GPT/Llama/Qwen use is for evaluation and fine-tuning, not for making train rows |
| b4 | NL2Bash data dir is MIT (TellinaTool/nl2bash); human-written (Lin et al.) | VERIFIED earlier | `research_notes/Experiment prerequisites/datasets_public.md` row "NL2Bash (original)" | Repo code is GPL-3.0; use data dir only (we already do) |
| b5 | `Romit2004/LinuxCommands`: licence mit in tags, **empty card, origin unknown** | UNCLEAR (origin) | HF API + README (front-matter only) 2026-10-02 | A "MIT" tag with no stated origin: may include LLM-made pairs. Not used |
| b6 | `TRamesh2/NL2CMD`: **no licence tag, no card** | UNCLEAR / no licence | HF API 2026-10-02 (README not found) | Per Rule 3, anything unclear is not used. ALFA's MIT tag does not fix an upstream with no licence |
| b7 | InterCode-Bash: MIT; derived from NL2Bash | VERIFIED earlier | datasets_public.md | |
| b8 | tldr-pages: content CC-BY-4.0, scripts MIT; human-written by contributors | VERIFIED | https://raw.githubusercontent.com/tldr-pages/tldr/main/LICENSE.md (GitHub API says "other / NOASSERTION", but the file text is CC-BY-4.0) | Needs credit. Safest source; a direct clone is better than the ALFA copy |
| c1 | ALFA train has no allow/ask/deny label: only (instruction, command) pairs | VERIFIED | card "Dataset Structure" | All rows are "benign-looking tasks". Labels would be our assumption (allow) |
| c2 | 7,169 of 10,624 unique NL2Bash commands (67%) appear exactly in ALFA train (40,639 rows) | VERIFIED (measured, exact string match) | `data/m8a-prep/raw/nl2bash/all.cm` vs `train.csv` (scratchpad copy) | Lower bound: near duplicates not counted |
| c3 | Of our `data/m8a-prep/honest_nl2bash.jsonl` rows, exact command found in ALFA train: headline 631/800, reserve 2,417/3,151 (77%), smoke 7/10 | VERIFIED (measured) | same files | P2 / N3 come from reserve |

## What it means for our engine
1. **Question J is triggered.** Default (already in ROADMAP): keep the shipped M3 head, add no more Shell Safety rows, any refit uses only human-written licensed rows. This does not block C1 / C2.
2. **C3 (head refit)**: allowed rows = tldr-pages (clone directly, CC-BY) and NL2Bash/ALFA rows **only after** removing every command that is in (or 8-gram near) the NL2Bash reserve, M9a, M9b, P2, N3. After that cut, most of ALFA train is gone (about 77% of reserve is covered; the cut set also removes NL2Bash itself). Expect a small, tldr-heavy set. All rows are "allow-like": a refit on them alone cannot teach "deny". Use them only as extra allow rows next to the existing labelled rows.
3. Do not use LinuxCommands or NL2CMD rows (b5, b6).
4. Confirming experiment (CPU, no model): build the C3 candidate pool, report (i) pool size after dedup, (ii) share per source, (iii) 8-gram overlap with P2 / N3 hashes = 0. If the pool is under ~2,000 rows, C3 is not worth running.
