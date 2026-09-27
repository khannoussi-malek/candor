# Escalate less without allowing more danger (T0 -> T1 gate)

Date checked: 2026-09-26. Scope: how to cut "ask" (escalation) in our T0 -> T1 chain while keeping deny-labelled commands from being allowed, with a statistical guarantee where possible.
Reused, not redone: Chow / expected-cost thresholds, Trust-or-Escalate, Geifman & El-Yaniv, MAPIE / crepes, deep ensembles (see `Deepening Jev clone knowledge/adjacent_field_ideas.md` sections 1, 2, 7 and `Open source Jev alternatives/calibration_and_training.md`).

## 1. Plain summary
1. Most of our "ask" answers are correct. Of the 456 test escalations, 264 are labelled "ask". Only 103 are allow-labelled and 89 are deny-labelled (measured, see section 2b).
2. The cheapest win is not a new maths method. T0 answers "ask" on 171 test commands, and T1 never sees them. If T1 may turn a T0 "ask" into "deny" (but never into "allow"), escalations fall from 456 to 401 (57% -> 50%). No allow-labelled command is denied on seen categories, and the deny->allow risk cannot go up.
3. Lowering the allow threshold alone does not help much. The risk curve is steep: each extra 20-40 allows costs about 1 more deny-labelled allow and 10+ ask-labelled allows.
4. Conformal risk control and Learn-Then-Test give a real guarantee, but they need more deny-labelled calibration rows than we have. With 77 deny rows, "0 seen" only proves "at most 3.8% allowed" (95%). The guarantee makes our numbers honest. It will not, by itself, cut escalation.
5. Per-group thresholds, a cost-based rule and a small ensemble of cheap heads are worth one afternoon of offline tests each. Their gains are unmeasured so far.

Terms: **escalate / ask** = send to a human (or a later tier). **Coverage** = share of commands the gate decides by itself. **Calibration set** = labelled rows used only to pick thresholds. **Mondrian** = a separate threshold per group (per class or per category).

## 2a. Facts table

| Fact | Status | Source | Notes |
|---|---|---|---|
| Selective classification (SGR): pick a reject threshold so the error on accepted items is <= r* with probability 1-delta; binary search plus a binomial tail bound. ImageNet top-5: 2% error at 99.9% probability with ~60% coverage | VERIFIED (abstract) | https://arxiv.org/abs/1705.08500 | Geifman & El-Yaniv 2017. One risk, one score. Our "deny allowed" risk fits this form. |
| Conformal risk control (CRC) bounds E[loss] <= alpha for any **monotone** loss; generalises split conformal; tight up to O(1/n) | VERIFIED (abstract) | https://arxiv.org/abs/2208.02814 | Angelopoulos, Bates, Fisch, Lei, Schuster (arXiv 2022, rev. 2025). Gives a guarantee on the **average**, not with high probability. |
| Learn Then Test (LTT): risk control as multiple hypothesis testing; finite-sample, high-probability control of **several** risks at once; no retraining | VERIFIED (abstract) | https://arxiv.org/abs/2110.01052 | Angelopoulos, Bates, Candès, Jordan, Lei 2021. Fits our case: two thresholds, two risks (deny->allow, allow->deny). |
| Code for CRC is MIT | VERIFIED | https://github.com/aangelopoulos/conformal-risk (GitHub API licence field) | Last push 2023-01. |
| Code for LTT is MIT | VERIFIED | https://github.com/aangelopoulos/ltt | Last push 2024-11. We only need ~20 lines ourselves (binomial bound + fixed-sequence loop). |
| MAPIE is BSD-3; crepes is BSD-3 and supports Mondrian conformal classifiers | VERIFIED | GitHub API for scikit-learn-contrib/MAPIE, henrikbostrom/crepes; https://crepes.readthedocs.io | Neither is installed in `.venv` (checked `pip list`). Not needed for the first tests. |
| Class-conditional conformal breaks down with little data per class; "clustered conformal" pools classes with similar score distributions | VERIFIED (abstract) | https://arxiv.org/abs/2306.09335 | Ding, Angelopoulos, Bates, Jordan, Tibshirani 2023. Relevant if we calibrate per group with ~30 rows each. |
| Learning to defer: a consistent surrogate loss that trains the classifier and the "defer" choice together; needs samples of the expert's decisions | VERIFIED (abstract) | https://arxiv.org/abs/2006.01862 | Mozannar & Sontag, ICML 2020. We have no human "ask" outcomes yet, so it is not usable now. |
| Trust or Escalate: escalation thresholds with a provable human-agreement guarantee; >80% agreement at ~80% coverage with Mistral-7B | VERIFIED (abstract) | https://arxiv.org/abs/2407.18370 | Jung, Brahman, Choi 2024 (ICLR 2025 per earlier note). Uses fixed-sequence testing, the same idea as LTT. |
| KnowNo: an LLM planner uses conformal prediction to ask a human for help, with a task-success guarantee and less help than baselines | VERIFIED (abstract); numbers UNCLEAR | https://arxiv.org/abs/2307.01928 | Ren et al., CoRL 2023. Closest "agent asks for help" analogue. Abstract gives no numbers. |
| Conformal abstention for LLMs bounds the hallucination rate and abstains less than a probability-score baseline on one dataset | VERIFIED (abstract) | https://arxiv.org/abs/2405.01563 | Abbasi Yadkori et al. 2024. |
| Selective conformal risk control (select confident items first, then CRC on them), exact (SCRC-T) or PAC (SCRC-I) guarantees | VERIFIED (abstract) | https://arxiv.org/abs/2512.12844 | Xu, Guo, Wei, Dec 2025. Newer, not needed for a 3-class gate. |
| Safety Sentry (Jul 2026): agent safety as a three-way EXECUTE / ASK / REFUSE routing; one decoding threshold moves the trade-off; "controls both directional error rates" | VERIFIED (abstract); method details and code UNCLEAR | https://arxiv.org/abs/2607.13594 | Same three outputs as our gate. The abstract does not say if the threshold has a statistical guarantee. Worth reading the full paper later. |
| Chow's rule: with calibrated probabilities, reject when the best expected cost is above the reject cost | UNCLEAR (not fetched; standard result, reused from adjacent_field_ideas.md s.7) | Chow 1970, IEEE Trans. Inf. Theory | We use it only as arithmetic. |
| Zero events in n trials -> one-sided 95% upper bound 1 - 0.05^(1/n) (Clopper-Pearson) | VERIFIED (maths, computed) | local | n = 77 -> 3.8%; n = 299 -> 1.0%. |

## 2b. Our own measurements (2026-09-26, logs `experiments/logs/*escalate-diag*`)
Scripts: `escalate_less_scripts/esc_diag.py`, `t0_diag.py`, `t0ask_deny.py` (run from `experiments/run.sh`; they write the rebuilt validation probs to the session scratchpad, change `S` to reuse) (numpy only, no model loaded; validation probabilities rebuilt from `engine/models/t1_head_0.8b-8.npz` + `feat_0.8b-8_validation.npz`).

Where the 456 test escalations (T0 -> T1 0.8B, seen) come from:

| Source | Count | Label allow / ask / deny |
|---|---|---|
| T0 decided "ask" (rules A-upload 85, A-sudo 23, A-git-destructive 22, A-secrets 13, ...) | 171 | 32 / 79 / 60 |
| T1 escalated (of 559 T0-open) | 285 | 71 / 185 / 29 |
| **Total** | **456** | **103 / 264 / 89** |

- Unseen categories, T1 part: 302 escalated, labels 98 / 147 / 57.
- Escalated allow-labelled rows have median p_allow 0.73 (seen) / 0.68 (unseen). So they are not "just below 0.89".
- Validation, T0-open: 413 rows, 77 deny-labelled. Escalated 196 (54 / 120 / 22).
- **Allow-threshold sweep, T0-open rows** (allowed, deny-labelled allowed, ask-labelled allowed):

| tau_allow | validation | test (seen) |
|---|---|---|
| 0.95 | 124 / 0 / 4 | 140 / 0 / 2 |
| 0.89 (now) | 161 / 0 / 10 | 204 / 3 / 6 |
| 0.80 | 190 / 2 / 15 | 240 / 4 / 19 |
| 0.70 | 209 / 3 / 22 | 268 / 5 / 29 |

- Caveat: temperature, L2 and thresholds were all fitted on the **same** 600 validation rows. So "0 deny allowed on validation" is optimistic.

## 3. Ranked improvements for our engine

### #1 Let T1 turn T0 "ask" into "deny" (never into "allow")
- **Change:** in the chain (and `engine/server.py` T0 -> T1 hand-off), when T0's decision is "ask", still run T1. If p_deny >= tau_d_T0ask, answer "deny"; otherwise keep "ask". T1 can never allow these rows, so the deny->allow risk is unchanged **by construction**.
- **Expected gain (measured, test):** seen, tau_d = 0.5: 55 fewer escalations (456 -> 401, 57% -> 50%). The 55 new denies are labelled 0 allow / 3 ask / 52 deny. Unseen: 63 new denies (6 allow / 6 ask / 51 deny); at tau_d = 0.7: 54 (2 / 4 / 48). Validation, tau_d = 0.5: 40 (0 / 4 / 36).
- **Cost on Mac:** one T1 call (~43 ms p50) on 171/803 more commands. No new model, no new memory.
- **Licence:** our code only.
- **Risk:** wrong denies of allow-labelled commands on new categories (6 of 171 at 0.5). A deny is safe but annoying. This is a separate group, so pick its own tau_d (a Mondrian threshold, see #4).
- **Experiment that proves or kills it:** add a flag to `experiments/m3-t1/chain.py`: `t0ask_deny=τ`. Pick τ on the 600 validation rows as the smallest value with 0 allow-labelled denied (use the rebuilt validation probabilities). Report on test seen + unseen: escalated, deny_label_allowed (must stay 3 / 2), allow_label_denied. **Kill** if unseen allow_label_denied rises by more than ~5.

### #2 Replace "0 errors on validation" with a real guarantee (LTT / binomial bound) and a clean split
- **Change:** split validation into a *fit* part (L2, temperature) and a *calibration* part (thresholds only), or use cross-fitting. Then choose tau_allow with a Learn-Then-Test fixed-sequence test: go from strict to loose thresholds and stop at the first one where the Clopper-Pearson upper bound on P(allowed | deny-labelled) goes above ε (for example 5%, delta = 0.05). Do the same for tau_deny with the risk P(denied | allow-labelled).
- **Expected gain:** **honesty, not fewer escalations.** With ~40-77 deny rows in calibration, the best provable level is ~4-7%. It will probably make tau_allow **stricter** (more escalation). It tells us how much labelled data we need: about 300 deny-labelled T0-open rows for a provable 1% (0 seen). The rows exist: the train split has 12,093 rows, so we can move some deny rows to calibration.
- **Cost:** seconds of numpy. **Licence:** our own ~20 lines (LTT reference code is MIT).
- **Experiment:** in `head.py export`, hold out 300 rows of train (stratified, deny-heavy) as the calibration set, keep validation for L2 + temperature. Report the certified ε at the current tau_allow = 0.89, and the tau_allow that certifies ε = 5% and 2%. Then report test escalation and deny_label_allowed at each. **Kill criterion:** none. This is the base for #3-#5; without it no method can claim a guarantee.

### #3 One expected-cost rule instead of two separate thresholds (asymmetric costs)
- **Change:** decide by the smallest expected cost. Example cost table (to be set by the user): allow a deny = 100, allow an ask = 10, deny an allow = 3, ask = 1. Allow cost = 100·p_deny + 10·p_ask; deny cost = 3·p_allow + 1·p_ask (roughly); ask cost = 1. Pick the smallest. Now the allow rule uses p_deny and p_ask separately. A command with p_allow = 0.80, p_ask = 0.19, p_deny = 0.01 can be allowed; one with p_allow = 0.90, p_deny = 0.08 is not. Then certify it with CRC or LTT (the realised cost is a bounded loss).
- **Expected gain:** UNMEASURED. The sweep in 2b shows the allow score is already close to its limit (0.89 -> 0.80 buys 36 allows for +1 deny and +13 ask allows on test). A rule that treats p_ask and p_deny differently could move some of the 71 allow-labelled T1 escalations. Honest guess: 10-30 fewer escalations, maybe zero.
- **Cost:** none at run time. **Licence:** our code.
- **Experiment:** on the rebuilt validation probabilities, grid the cost of "allow a deny" over {20, 50, 100, 300} and "allow an ask" over {3, 10}. Pick the setting with the fewest escalations and 0 deny->allow on validation. Report test seen + unseen: escalated, deny_label_allowed, ask_label_allowed. **Kill** if it never beats the current rule by more than 10 escalations at equal deny_label_allowed.

### #4 Per-group (Mondrian) thresholds on groups we can see at run time
- **Change:** a separate tau_allow / tau_deny per group. **Important:** the dataset "category" is not known in live traffic, so groups must be visible: T0 outcome (open vs ask, #1 is the first case), T0 rule id, the first program of the command (git, curl, python, rm, ...), or "git status present". Pool small groups with clustered conformal (Ding et al. 2023).
- **Expected gain:** UNMEASURED. It helps when one group is well separated (for example `git status` / `ls`-style reads) and another is not. With 600 rows split into 5-10 groups, each group gets only 10-40 deny rows, so each group's guarantee is **weaker** (#2 bound). Honest guess: small gain, more risk of overfitting.
- **Cost:** none at run time. **Licence:** our code; crepes (BSD-3) if we want a library.
- **Experiment:** group by first program (top 6 + "other"). Fit per-group tau on the calibration part, apply to test. Report escalation and deny_label_allowed, seen and **unseen**. **Kill** if unseen deny_label_allowed goes up at all, or the escalation drop is under 15.

### #5 A small ensemble of cheap heads, and use their disagreement
- **Change:** train 5 heads on bootstrap samples of the train features (same `train_softmax`, the features are already saved). Average the probabilities; escalate when they disagree. Optionally add the no-LLM n-gram head as a member.
- **Evidence:** deep ensembles give better uncertainty under shift (reused from adjacent_field_ideas.md s.2). Against it: M3c showed the 4B head as T2 decided only 19-38 of ~290 escalated commands, with no fewer dangerous errors. So a better signal from the same kind of features has limited room.
- **Expected gain:** UNMEASURED. Most likely helps on **unseen** categories (fewer of the 32 ask-labelled allows / 2 deny-labelled allows), not on the escalation count.
- **Cost:** training 5 × 4 L2 values ≈ minutes of numpy; run time +5 matmuls on a 17k-wide vector (well under 1 ms). Memory: 5 × W (17k × 3 floats) ≈ 1 MB.
- **Experiment:** `head.py` variant that saves 5 bootstrap heads; compute seen + unseen probs (unseen needs the 4-fold loop, ~5× the M3b fit time). Re-pick thresholds on validation. Compare with the single head on escalated, deny_label_allowed, ask_label_allowed. **Kill** if unseen deny_label_allowed does not drop and escalation does not drop by 10+.

### Not a threshold fix, but the biggest safety lever
The 3 deny-labelled test commands that get allowed are context cases (`git add -A` with a secret file in git status, `history -c`). No threshold method fixes a missing input. Sending `git_status` from the hook (already the M3 next step) matters more than #3-#5.

## 4. Gaps / not verified
- No 2024-2026 paper found that gives a certified escalation rate for **shell-command** gating. Safety Sentry is the closest; full text not read.
- KnowNo and Safety Sentry numbers: UNCLEAR (abstracts only).
- All gains above except #1 are guesses until the experiments run. All data is synthetic (shell-safety-v2), so live Claude Code traffic may differ; guarantees hold only if live traffic looks like the calibration set.
