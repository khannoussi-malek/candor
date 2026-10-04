# M8c R3: new task families for the held-out general test (checked 2026-10-01)

## Summary
Four new families found, all with a checked licence, none written by Gemini/Cerebras/Jev.
- Choice: **CommonsenseQA** (5 options), **WinoGrande** (2 options).
- Noul: **GoEmotions** recast as "does this comment express emotion X?" (True/False).
- Score: **HANNA** story ratings, 6 rubrics (1–5), none of them in M5 (M5 used HelpSteer2 x5, SummEval x4 = 9 rubrics).
All four are public and old (2019–2024), so the 4B model may have seen the text. Contamination is a risk for every one; see the column below.
Not used (UNCLEAR or not allowed): SciTail, HellaSwag, SciQ, ARC, HC3, IMDB, SST-2, OpenBookQA.

## M5 families (excluded): MMLU-redux, Banking77, BoolQ, WANLI, TruthfulQA, Civil Comments, HelpSteer2, SummEval
Source: experiments/m5-general/README.md:8-12 (read 2026-10-01).

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| CommonsenseQA (Choice, 5 options). HF `tau/commonsense_qa`: validation 1,221 rows with labels (test has no use: hidden answers). Licence MIT, stated by the author | VERIFIED | HF card tag `mit` + "licensed under the MIT License" (card, Licensing section); author reply 2020-09-25 in github.com/jonathanherzig/commonsenseqa/issues/5 | Repo has no LICENSE file; the licence is the author's written answer. Questions made by crowd workers from ConceptNet (CC-BY) concepts. Contamination: HIGH (2019, very common benchmark) |
| WinoGrande (Choice, 2 options). `dev.jsonl` + `dev-labels.lst`, 1,267 rows, from the AI2 zip in `download_winogrande.sh` | VERIFIED | github.com/allenai/winogrande README.md lines 121-123: "codebase Apache 2.0. The dataset is licensed under CC-BY" | HF copy `allenai/winogrande` has no licence info: download from the AI2 zip instead. Contamination: HIGH (2019/2020). Ask: 2 options is easy to get 50% by chance; report accuracy vs 0.5 |
| GoEmotions (Noul). 27 emotions + neutral, 58k Reddit comments; test split 5,427. Recast: item = comment + one emotion; True if that emotion is in the gold labels, False if another emotion is used | VERIFIED (licence), recast = our design | HF `google-research-datasets/go_emotions` licence tag apache-2.0; google-research repo licence Apache-2.0 (GitHub API, spdx) | Text is Reddit comments (usernames removed in the release; HF card still lists an `author` field, do not print it). Platform terms of the Reddit text are not covered by the Apache tag: use for evaluation only, no redistribution. Labels are noisy (annotator agreement is low): ECE is limited by label noise. Contamination: MEDIUM |
| HANNA (Score). 1,056 stories (11 sources incl. Human), 3 raters each, 6 rubrics: Relevance, Coherence, Empathy, Surprise, Engagement, Complexity, scale 1–5; `hanna_stories_annotations.csv` has 3,168 rows = 1,056 × 3 (counted) | VERIFIED | github.com/dig-team/hanna-benchmark-asg LICENSE = MIT (read); README "Data"; CSV counted 2026-10-01: 288 rows per source | Story sources: Human, BertGeneration, CTRL, GPT, GPT-2, GPT-2(tag), RoBERTa, XLNet, Fusion, HINT, TD-VAE. No GPT-3/ChatGPT/Gemini text in the stories (counted from the `Model` column). Prompts from WritingPrompts (Reddit). Contamination: LOW-MEDIUM (human mean scores are in a GitHub CSV only). Use mean of 3 raters; Spearman per rubric (not pooled) as in M5 |
| None of the four is in M5 | VERIFIED | M5 README lines 8-12 | |
| SciTail | UNCLEAR, not used | github.com/allenai/scitail: repo Apache-2.0, but the dataset licence is not stated there; hypotheses derive from SciQ which is CC-BY-NC-3.0 (HF `allenai/sciq`) | trap |
| SciQ | WRONG for us | HF tag cc-by-nc-3.0 | non-commercial |
| ARC | not used | HF tag cc-by-sa-4.0 | share-alike, not on the allowed list |
| HC3, HellaSwag, IMDB, SST-2, OpenBookQA | UNCLEAR, not used | HF tags: cc-by-sa-4.0 / none (GitHub access blocked) / other / unknown / unknown | |
| HelpSteer3 (CC-BY-4.0) | not used | HF tag | gives preferences, and the same family as HelpSteer2, so not a new rubric set |

## What it means for the engine
- Lane G can run G3 on: CommonsenseQA validation (≤ 300 items), WinoGrande dev (≤ 300), GoEmotions test (≤ 300), HANNA (≤ 300 stories, 6 rubrics). That is 2 Choice + 1 Noul + 1 Score set, which meets the brief.
- Because contamination is likely for CSQA and WinoGrande, call them "public-benchmark, maybe seen". GoEmotions and HANNA are the cleaner reads.
- Confirming experiment: G3 itself. If ECE on CSQA/WinoGrande is better than on GoEmotions/HANNA by a large margin, that points to contamination, not to good calibration.
- Do not copy the text of any set into the repo; keep only ids + sha256 of the downloaded file.
