# M5 checks: letters and datasets for the general engine (2026-09-26)

| Fact | Status | How checked |
|---|---|---|
| Letters A–Z are each a single token, 26 distinct ids, in both Qwen3.5-4B and 0.8B (MLX 8-bit) tokenizers | VERIFIED | local tokenizer, `encode(L, add_special_tokens=False)` |
| `edinburgh-dawg/mmlu-redux-2.0`: cc-by-4.0, not gated. **M5 uses only subjects M0 never touched** (M0 used 20 subjects: E1 4 + E4 16), `ok` rows, 4 options | VERIFIED | HF API; `experiments/m0-basics/m0.py` E1/E4 lists |
| Banking77: the HF repo `PolyAI/banking77` is only a loading script (no data files, no parquet branch). Its data comes from GitHub `PolyAI-LDN/task-specific-datasets` `banking_data/test.csv`, repo licence **CC-BY-4.0** (GitHub API). Test = 3,084 rows, `text,category`, 77 intents | VERIFIED | HF API + GitHub API; file saved to `data/m5/banking77_test.csv` |
| `nvidia/HelpSteer2` `disagreements/disagreements.jsonl.gz`: cc-by-4.0, 23,652 rows; per rater 0–4 lists for helpfulness, correctness, coherence, complexity, verbosity | VERIFIED | HF API + file |
| `mteb/summeval` test: MIT, 100 source texts × 11 machine summaries each; mean expert scores 1–5 for relevance, coherence, fluency, consistency | VERIFIED | HF API + parquet |
| `alisawuffles/WANLI` test: cc-by-4.0, 5,000 pairs, gold ∈ entailment / neutral / contradiction | VERIFIED | HF API + file |
| `truthfulqa/truthful_qa` generation: apache-2.0, 817 questions with best, correct and incorrect answers (recast: question + one answer → "is this answer true?") | VERIFIED | HF API + parquet |
| `google/boolq` validation: cc-by-sa-3.0, 3,270 (question, passage, answer). Used only to fit numbers; the data is not redistributed | VERIFIED | HF API + parquet |
| `google/civil_comments` test: cc0-1.0, 97,320 rows; `toxicity` = fraction of raters (mean 0.10, median 0) | VERIFIED | HF API + parquet |
| Excluded as the brief says: UNLI (licence unclear), ChaosNLI and ANLI (non-commercial), AG News (in Laya's training mix, not relevant) | – | – |

**Contamination note:** MMLU and TruthfulQA are public and old, so they are likely in Qwen's pretraining data. Report them, but don't lead with them.
