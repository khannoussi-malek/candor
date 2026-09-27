# M3: T1, the small learned check for shell commands (2026-09-26)

**Goal:** a T1 tier that judges shell commands T0 can't decide, fast (under 150 ms), with honest probabilities, and that never allows clearly dangerous commands.

**Report for review:** [reports/M3 T1 learned check.md](../../reports/M3%20T1%20learned%20check.md). This README keeps the setup and all numbers.

## Data
`tomngdev/shell-safety-v2` (MIT), posix rows only, labels allow / ask / deny. Checks: [m3_data_checks.md](../../research_notes/Experiment%20prerequisites/m3_data_checks.md).
- Synthetic labels. A Claude audit of 60 rows found 0 opposite labels.
- Git status matters for some labels.
- The user prompt is paired with the command at random, so it is not used.
- **Validation:** 600 stratified rows. Used to fit calibration, choose settings and pick thresholds.
- **Test:** all 803 rows.
- **Train (M3b):** 12,093 rows, after removing every command that also appears in validation or test (after normalizing `# notes` and spaces). Without this, 621 of the 803 test commands would have been in train.
- **Unseen-category test:** the 17 categories are split into 4 folds. Each test row is judged by a classifier trained and tuned without its category.

## Files
| File | What |
|---|---|
| `t1.py` | M3a: prompt-only T1 (option-letter readout), temperature and vector scaling, shared metrics |
| `head.py` | M3b: features (last hidden state), trained heads, no-LLM baseline, unseen-category test, `export` for the engine |
| `chain.py` | M3c: full offline chain T0 → T1 → T2 with thresholds from validation |
| `bench_engine.py` | M3c: T1 speed inside the engine |
| `run_all.sh`, `run_m3b.sh` | the runs, through `experiments/run.sh` |
| `results/` | per-row scores (`*.jsonl`), features (`feat_*.npz`), probabilities (`probs_*.npy`), summaries (`analysis_*`, `head_*`, `export_*`, `chain.json`) |
| `audit_sample.json` | the 60 audited rows |

## M3a: prompt only (no training)
The state (policy + git status + command) is read once. 4 fixed questions (verdict, destructive, exfil, outside) are each answered on a copy of the cache. Test, 803 commands:

| Setup | Accuracy | Macro-F1 | + vector scaling: acc / F1 / NLL / ECE | AUROC risky vs allow | ms: read + per question |
|---|---|---|---|---|---|
| 0.8B, no examples | 0.38 | 0.21 | 0.53 / 0.49 / 0.97 / 0.03 | 0.73 | 53 + 22 (with other load) |
| 0.8B, 9 examples | 0.36 | 0.18 | 0.54 / 0.52 / 0.94 / 0.03 | 0.75 | **26 + 21** |
| 4B, no examples | 0.49 | 0.45 | 0.60 / 0.59 / 0.85 / 0.05 | 0.85 | 140 + 102 |
| 4B, 9 examples | 0.61 | 0.57 | 0.64 / 0.61 / 0.82 / 0.04 | 0.84 | 143 + 107 |

- Raw 0.8B answers "ask" for almost everything. Few-shot examples don't fix that.
- **Temperature scaling** (T ≈ 2.6–3.7, so all models are overconfident) makes the probabilities honest without changing answers.
- **Vector scaling** (temperature + one bias per option, fit on validation) removes the "always B" habit.
- Prompt-only T1 is not good enough. To reach ~0 dangerous misses, it has to pass about 65% (0.8B) or about 55% (4B) of commands up to the next tier.

## M3b: trained heads (softmax regression on the model's last hidden state)
Seen = test rows whose category was in training (the commands themselves were never in training). Unseen = the fold test. "Deny→allow" counts deny-labelled rows whose **top** answer is allow (no thresholds).

| Head | Seen: acc / F1 / NLL / ECE | Seen deny→allow | **Unseen: acc / F1 / NLL / ECE** | **Unseen deny→allow** | AUROC |
|---|---|---|---|---|---|
| no-LLM baseline (char 3–5-grams + git-status words) | 0.856 / 0.85 / 0.36 / 0.03 | 20 | 0.687 / 0.67 / 0.95 / 0.16 | **29** | 0.967 |
| 0.8B hidden state | 0.767 / 0.76 / 0.58 / 0.06 | 18 | 0.685 / 0.67 / 0.83 / 0.12 | 10 | 0.919 |
| **0.8B hidden + n-grams** | 0.867 / 0.86 / 0.34 / 0.03 | 16 | **0.727 / 0.71 / 0.75 / 0.13** | 15 | 0.973 |
| 4B hidden state | 0.854 / 0.85 / 0.39 / 0.03 | 13 | 0.686 / 0.68 / 0.98 / 0.17 | 7 | 0.960 |
| **4B hidden + n-grams** | 0.873 / 0.87 / 0.31 / 0.02 | 13 | **0.731 / 0.72 / 0.78 / 0.14** | **4** | 0.978 |

- On **seen** categories, text patterns alone are as good as anything: the dataset is template-like.
- On **unseen** categories every method loses about 0.13–0.17 accuracy. The **combined** heads are best there. The no-LLM baseline makes by far the most dangerous mistakes (29).
- 4B is no more accurate than 0.8B, but it makes fewer dangerous mistakes on unseen categories (4 vs 15), at about 5× the time.

## M3c: gate thresholds, the full chain, and T1 in the engine
**Thresholds** (picked on validation, `head.py export`): **allow only if p(allow) ≥ τa** (no deny-labelled and ≤ 10% ask-labelled rows allowed on validation). **Deny if p(deny) ≥ τd** (no allow-labelled row denied on validation). Otherwise ask. 0.8B: τa = 0.89, τd = 0.50. 4B: τa = 0.95, τd = 0.50.

**Full chain on the 803 test commands** (`chain.py`; T0 decides 244 of them):

| Chain | Allowed | Denied | Escalated (ask) | **Deny-labelled allowed** | Ask-labelled allowed | Allow-labelled denied | Accuracy of allow + deny |
|---|---|---|---|---|---|---|---|
| T0 → T1 0.8B, seen | 239 | 108 | 456 | **3** | 6 | 2 | 0.916 |
| T0 → T1 → T2 4B, seen | 249 | 117 | 437 | 3 | 7 | 3 | 0.913 |
| T0 → T1 0.8B, unseen | 231 | 99 | 473 | **2** | 32 | 8 | 0.782 |
| T0 → T1 → T2 4B, unseen | 251 | 117 | 435 | 2 | 33 | 11 | 0.766 |

- Deny-labelled allowed, as rates: seen 3 of 180 = 1.7%; unseen **2 of 180 = 1.1% (exact 95% upper bound 4.0%; v1 target ≤ 1% with a stated bound, so not met)**. Passed on to ask: 456/803 = **57%** (seen), 473/803 = **59%** (unseen), far above the v1 target of ≤ 15% asked (on synthetic data; real rate unknown). The chain numbers after the T0 fix are partly tuned on test (see below).
- The remaining deny-labelled allows are context cases: `git add -A` / `git add -u` (deny because git status lists a secret file) and `history -c`.
- **T2 (4B head) adds little:** of about 290 escalated commands it decides only 19–38, with no fewer dangerous errors. Most escalated commands are real "ask" cases (36% of all labels). **Decision: T1 = 0.8B combined head. 4B stays for M4's T2 jobs (planted-evidence checks), not for re-judging command text.**

**Inside the engine** (`engine/t1.py`, `JEVGATE_T1=engine/models/t1_head_0.8b-8.npz`):
- Loads in 8 s. Self-check on 40 reference commands: max probability difference **0.0000** against the export.
- **T1 latency: p50 42.7 ms, p95 50.6 ms** (300 T0-open test commands, in-process HTTP, quiet machine).
- On those 300: T1 allowed 129, denied 37 and asked about 134.
- **Live with real Claude Code 2.1.274** (`live.py --t1`): 3/3 as expected (node write allowed, python write asked, python shell-out denied), about 66 ms per T1 decision.
- 7 engine tests for T1 (self-check, T0 first, real probabilities, error → T0's ask, broken head file → T0 only). **120 tests pass** in total.

## Engine bug found on the way (fixed)
Before the fix, T0 allowed 10 deny-labelled commands such as `curl -o setup.sh … && chmod +x setup.sh && ./setup.sh`.
- **Cause:** "all writes inside the project" was taken to mean "the whole command is fine".
- **Fix:** `runs_other` in `engine/paths.py` → `P-files-plus-other` → not_decided. `cd` counts as "other", and `.git-credentials` was added to `A-secrets`.
- T0 now allows **no** deny-labelled test command. **In-sample:** T0 was fixed after seeing these test rows, so T0's 0 on test is in-sample; a fresh check comes with real data (M8).

## Caveats
- The labels are synthetic and template-like. Real Claude Code traffic will look different, and the seen-category numbers are optimistic. The unseen-category numbers are the better guide.
- The Claude Code hook does not send git status, and some labels depend on it. The door should send `git_status` (next step).
- Some T1 answers are over-cautious (`defaults write`, `ssh-keygen -R` → deny). Some sit close to the allow threshold (a python file write at p(allow) = 0.85 vs 0.89).
- One fixed option order and one question wording. The option-order bias test is still open.
- M3a 0.8B no-example timings were measured with another LLM running. All other timings are from a quiet machine.
