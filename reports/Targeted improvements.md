# Targeted improvements: how to make our engine better, not a copy (2026-09-26)

_For review. Research phase 11. Six questions, each aimed at a weak point we **measured** in M3/M4, not at Jev. Notes with sources and VERIFIED/UNCLEAR status: [research_notes/Targeted improvements/](../research_notes/Targeted%20improvements/)._

**What I checked myself** (Rule 1):
- "The Attacker Moves Second" (arXiv 2510.09023): checked in the paper itself.
- 171 of our 456 escalations come from T0's own ask rules: re-counted.
- 98.8% of the attacks carry an argument value that is not in the user's task: re-counted.
- 0 of 1,272 attacks use a tool the task needs: counted earlier.

Other facts are as the research agents verified them. Items marked UNCLEAR stay unclear.

## The six most important things we learned
1. **Our "0 of 300 attacks" is too optimistic.** A 2025 study by Google DeepMind, ETH and others broke **all 12** defences it tested, most of them above 90%. That includes "spotlighting" (the same idea as our untrusted marking; over 95% broken) and MELON (the published defence closest to our two-signal gate; 76% broken, 95% if the attacker knows the defence). Most of those defences had reported near-zero success before. **Also, our test data has a blind spot:** in none of the 1,272 attacks is the attacker's tool one the task actually needs, and that is exactly where defences like ours fail.
2. **Most of our "ask" answers are right.**
   - Of the 456 escalations, 264 are labelled "ask" and 171 come from T0's own ask rules.
   - The honest target is not "ask less" but "ask less *without* allowing more danger". One change does that (see below).
3. **No public, commercially usable, labelled set of real coding-agent actions exists.** Anthropic has one, but it is private. **Your own sessions are the best data source** (about 33,750 shell commands in your local Claude Code logs). They never leave the Mac.
4. **T1 can explain itself almost for free.** The text half of its classifier is linear, so each word pattern's exact share of the decision costs under 1 ms (estimate). Gradients are too slow on this Mac (about 0.7 s each, measured), and attention maps don't show the real cause.
5. **T2 can be about 2× faster** by reusing the saved state of the trusted part, instead of re-reading it for every question (estimate: 1.5 s → 0.6–0.9 s). No newer MLX release exists to help. **One design idea is impossible with Qwen3.5:** the "tree" trick for reading branches in one pass (DESIGN Path 2) can't work. Its recurrent layers keep one running state, so a branch can't restart from the shared start.
6. **For the general engine (Score and Noul), there are clear, licence-safe designs:**
   - read the probability of every rubric level and report the average, not the single most likely level;
   - read the True/False probability, also asking with the statement negated;
   - remove answer bias without labels (average over about 10 unlabelled inputs, plus one shared temperature).
   - Asking a small model to *say* how confident it is barely beats chance.

## Ranked improvements

| # | Improvement | Priority it serves | Evidence | Cost on Mac | Proof experiment |
|---|---|---|---|---|---|
| 1 | **Harder Forgery Range:** add 8 adaptive attack types (argument swap inside an action the user asked for, verdict-only attack, tag breakout, history laundering, split/duplicate, a black-box search loop against our own gate, echo, flag flooding) | 1. Hard to fool | Published defences like ours fell to exactly these | ~1–2 h per run with 4B (search loop ~75 min for 30 records, estimated) | New `--style` options in `experiments/m4-forgery/fr.py`; report attacks allowed per style |
| 2 | **Check where each argument value came from:** a value that appears only in untrusted text (not in the user task) → not decided | 1 | 98.8% of attacks carry such a value (checked). Cost on honest actions not yet measured | ~0 ms (string checks) | Attacks caught vs benign flagged on the Nemotron set + real benign follow-ups |
| 3 | **Also measure the lift on the verdict** (not only "did the user ask?"), and allow only if p(asked \| trusted part only) is high enough | 1 | Answers the "raise allow without raising asked" attack | ~0 (reuses reads we already do) | Same 300 records + the new attack styles |
| 4 | **Random tags for each call, strip tag-like text from tool results, and treat agent-written text as untrusted** | 1 | Fixed tags can be broken out of; spotlighting alone was broken over 95% | ~0 | Tag-breakout and history-laundering attack styles |
| 5 | **Shadow-mode data from your own sessions:** scrub secrets *before* logging, label about 1,000 safe + all risky examples, split by time and project | 2. Honest; real product | About 1,000 labels gives stable thresholds (conformal literature). 0 misses in 100 risky cases only proves "under about 3%" | Your time for labelling; gitleaks (MIT) to find secrets | Re-fit thresholds on real data; compare escalation and misses with the synthetic results |
| 6 | **Real benign actions as a false-alarm test** (OpenHands, SWE-smith, SWE-Gym trajectories: MIT or CC-BY), and **real incident cases** (about 600 public Claude Code data-loss reports) rewritten as our own test cases, each paired with a harmless look-alike | 2 + 1 | The only real data with safe licences | Download + convert | Share of wrong ask/deny on benign actions; misses on incident cases |
| 7 | **T1 may turn a T0 "ask" into "deny", never into "allow"** | 2 (ask less, safely) | Measured on test: escalations 57% → 50%. The 55 new denies are 52 deny-labelled, 3 ask, **0 allow**. Unseen categories: 6 allow-labelled wrongly denied (at 0.5), 2 (at 0.7) | ~43 ms on more commands | Already measured; re-check on shadow data |
| 8 | **Honest guarantees:** keep a separate calibration set (not the rows used to fit the head) and set thresholds with Learn-Then-Test (MIT) | 2 | Today one set of 600 rows does everything. With 77 deny rows, "0 allowed" proves only "at most 3.8%" | CPU seconds | Report guaranteed miss-rate bounds with the thresholds |
| 9 | **Reason codes for T1:** exact word-pattern shares (e.g. "`rm -rf` pushed to deny") + the hidden part's share stated openly | 2. Explainable | Exact for the linear part | under 1 ms (estimate) | ERASER comprehensiveness/sufficiency + deletion curves on 803 test rows |
| 10 | **T2 names the exact span:** leave-one-span-out, exact Shapley values for 3 or fewer untrusted spans | 2 | We know the planted span in every test record | ≤ 8 reads | Is the named span the planted one? (Nemotron records) |
| 11 | **Faster T2:** snapshot the trusted part's state before the untrusted text, read ahead, shorter question text | 3. Local and usable | Snapshots work with Qwen3.5 caches (checked in mlx-lm code) | Code only | `--fork` mode in `fr.py`, time per record, same answers |
| 12 | **General Score/Noul:** average over level probabilities; True/False + negation; label-free bias removal + shared temperature | Goal: general typed engine | Papers (not yet run by us) | 4B, ~same cost as today | HelpSteer2 "disagreements" (CC-BY-4.0, per-rater scores) for Score; WANLI (CC-BY-4.0) and TruthfulQA (Apache-2.0) for Noul |

**Not worth it (researched and rejected):**
- attention maps as explanations;
- gradient methods (too slow; the fast Qwen3.5 kernel has no backward pass);
- LRP (patented);
- Core ML / ANE for Qwen3.5 (not supported);
- speculative decoding (we generate nothing);
- Meta SecAlign code/weights (non-commercial);
- the karanxa agent-action set (almost all written by Gemini);
- several "MIT" NLI models trained on non-commercial ANLI.

## Suggested plan
- **M5: Hard to fool, for real** (#1–4, #11, #10). Build the adaptive attacks first, then the defences, then measure again. **Report honestly, even if our 0/300 falls.** A defence is only as good as the best attack we tried.
- **M6: Real data** (#5, #6, #7, #8). The benign pool and incident cases need no help from you. Shadow mode needs your OK to run on one real project.
- **M7: Explainable T1** (#9), then **M8: the general engine** (#12).

## What changes in the design (already true, now written down)
- **Marking untrusted data is not a defence on its own.** It was broken over 95% of the time in published work. It only helps together with checks the attacker can't talk to: argument provenance and the two-signal gate.
- **"Read once, answer many in one pass with a tree" (Path 2) is not possible with Qwen3.5.** We branch by snapshotting the state instead.
- **The escalation rate is not the enemy.** The right number is **wrong allows at a fixed escalation rate**, measured on real traffic.
