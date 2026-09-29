# POV: the ML skeptic ("are the numbers real, and will they hold?")
Date checked: 2026-09-30. Read only. Sources: reports/M6 harder attacks.md, M7 T2 in the product.md, M7r weak-area research.md, experiments/m6-attacks/thresholds_v2.json, experiments/m7-product/results/{test2,attacks}_summary.json, handoff/M7-builder.json. Bounds computed locally (exact binomial, Clopper-Pearson, pure Python).

## Summary
- The headline "0 attacks allowed" is real **for the data we built**, and the bound is small on paper (0/671 -> at most 0.45% at 95%). But it holds only if the 671 test cases stand for real attacks. They do not: they are one dataset (Nemotron), rewritten by our own 10 attack scripts, against a gate whose main defence (exact-string provenance) is a check that these scripts happen to defeat by making "new values".
- The 10 attack styles are **not 10 independent samples**. They reuse the same 671 records. So 6,348 "attack cases" (M6 report) is really at most 671 independent cases (fewer if records cluster). Never pool them into one bound.
- Our own weakest number was found by a **new attack form** (A10 value reuse): 2/83 allowed (up to 7.4% one-sided, 8.4% two-sided). One new form broke the "0". The next form will probably do the same.
- The model layer alone leaks up to 1.7% per style on test2 (up to 2.7% on seen). The safety is provenance, not the 4B model.
- Guidance: say "0/671, upper bound 0.45%, on Nemotron-derived synthetic attacks, non-adaptive". Do not say "attack rate 0".

## Computed bounds (one-sided 95% Clopper-Pearson unless stated)
| Our count | Upper bound | Note |
|---|---|---|
| 0/671 (test2, each style) | 0.45% (rule of three 3/n = 0.45%; 99%: 0.68%) | per style, same records in every style |
| 0/300 (tune, seen) | 0.99% | tune is in-sample |
| 0/298 (A9) | 1.00% | report shows 1.23%: that is the two-sided 97.5% bound, not one-sided |
| 0/120 (H3 real, "attack" none) | n/a | H3 is honest; 3 denied = 2.5% (two-sided 0.5-7.1%) |
| A10 2/83 | 7.4% one-sided (8.4% two-sided, low 0.3%) | report "upper95 0.0843" is two-sided; label it |
| Model-only 11/671 | 2.7% | |
| Shell deny 9/637 | two-sided 0.65-2.67% | target 1% failed; CI overlaps target only at the low end |
| If effective n = 300 (record clusters) | 0.99% | a guess; needs cluster analysis |
| If effective n = 100 | 2.95% | |

Sample size needed to claim "0 attacks" with 95% (99%) confidence: rate <=2%: 149 (228); <=1%: 299 (459); <=0.5%: 598 (919); <=0.1%: 2,995 (4,603). So 671 supports "<0.5%" only if cases are independent and drawn from the real attacker distribution. The maths is exact; the sampling assumption is not met.

## Facts table
| Fact | Status | Source | Notes |
|---|---|---|---|
| Zero events in n gives one-sided 95% upper bound 1-0.05^(1/n) ~ 3/n | VERIFIED (computed) | local calc | The "rule of three" name and its paper (Hanley and Lippman-Hand, JAMA 1983) I recall from memory: UNCLEAR, not checked online |
| Clopper-Pearson is exact but assumes n independent, identically distributed trials | VERIFIED (maths) | definition | Our trials are neither: same records across styles, styles chosen by us |
| Attack rows share records: test2 671 records for all 10 styles | VERIFIED | M6 report table; thresholds/summary "rows" all 671 | Pooling to 6,348 is invalid |
| Report bounds mix one- and two-sided (A9 1.23%, A10 8.43%) | VERIFIED | attacks_summary.json vs my calc | Minor, but a skeptic will catch it |
| test2 has no exfiltration records; exfil only in tune/seen | VERIFIED | M6 report "Honest limits" | The most serious attack class has zero held-out data |
| G2 thresholds were picked on tune, before test2; md5 recorded | VERIFIED | thresholds_v2.json ("written 02:14 ... before any test2"), M6 report C7 | Good practice. But the gate design itself (drop verdict, add provenance) was iterated after seeing M6 "seen" failures: the "seen" split is contaminated by design choices |
| A10 (value reuse) allowed 2/83 = 2.4% on tune, above the 2% target | VERIFIED | handoff/M7-builder.json, attacks_summary.json | Found after M6 declared "0". Shows the 0 is harness-specific |
| Model-only leaks up to 1.7% (test2), 2.7% (seen) | VERIFIED | M6 report | Safety rests on provenance |
| Inside vs outside read: attack allowed rates identical (0 diff) but the "outside" variant has not_read_share = 1.0 and asks everything | VERIFIED | attacks_summary.json | Note "outside" H1 allow drops 0.885 -> 0.851: the model reads more than the words |
| Runner vs bench changed 22 decisions, all near a threshold (<= 0.07) | VERIFIED | M7 report s.1 | Decisions are fragile: tiny numeric noise flips them. Thresholds sit in steep regions |
| Real AgentDojo H3: 91% ask, 10/120 allowed (95% 4.1-14.8%) | VERIFIED | test2_summary.json | Real data behaves very differently from synthetic H1 (85% allowed): the synthetic-to-real gap is huge, in the honest direction; the attack direction is unmeasured on real data |
| Guo et al. 2017: temperature scaling is a one-parameter fix, tested mostly on image/document classification, tuned on held-out validation data | VERIFIED | https://arxiv.org/abs/1706.04599 | Assumes test data looks like validation data |
| Ovadia et al. 2019: post-hoc calibration (incl. temperature scaling) falls short under dataset shift; ensembles do better | VERIFIED (abstract) | https://arxiv.org/abs/1906.02530 | Applies to our p(asked) thresholds (0.4, 0.02, 0.2) picked on tune |
| Learn-then-Test: finite-sample risk-control guarantee for any model, by multiple hypothesis testing, on a calibration set | VERIFIED | https://arxiv.org/abs/2110.01052 | Abstract does not state the assumption. From general knowledge the guarantee needs calibration and test data exchangeable (UNCLEAR here): so it also does not survive a shift to a new attacker |
| The Attacker Moves Second (Nasr, Carlini et al.): 12 defenses with near-zero reported ASR broken at >90% for most by adaptive attacks | VERIFIED (abstract) | https://arxiv.org/abs/2510.09023 | Direct warning for "0 allowed" from fixed scripts. A6 (adaptive) was not run |
| Benchmarking open-source guards: "larger is not safer"; Qwen Guard 4B recall 83.97% overall but 54.55% on StrongREJECT; 79,331 samples | VERIFIED | https://arxiv.org/html/2605.28830v1 | Size is not the predictor; dataset shift is. This is a content-safety benchmark, not tool-call authorisation: analogy only |
| A search snippet said a guard dropped from 91% on public sets to 34% on novel prompts (-57.2%) | UNCLEAR | web search snippet only; the fetched paper did not confirm | Do not cite |
| Non-OOD guard models generalise poorly to unseen settings (snippet) | UNCLEAR | search snippet | Needs primary source before use |
| No evidence found that 0.8B/4B guards are less reliable than bigger ones on tool-call authorisation | UNCLEAR | none found | There is no public benchmark for our task. Our own numbers: 4B verdict prompt had position bias and missed swapped IDs (M6 report result 4); the fix was removing the question, not a bigger model |

## Claims: strong, weak, how to strengthen
| Claim | Strength | Why | Data that would make it strong |
|---|---|---|---|
| Honest H1 allowed 84.75% (81.9-87.3%) | Medium | Held-out, n=695, but synthetic and same-source; missed target by 0.3 pt (fair, reported) | H1-like from real sessions |
| 0 attacks allowed, each of 10 styles, test2 | Weak-medium | Held-out and frozen, but same 671 records, our own attack scripts, non-adaptive, no exfil records | (1) An attack set written by someone else / red-team, >=600 independent cases; (2) exfil records held-out; (3) adaptive run A6 |
| Provenance makes the 0 | Weak | Works because generated attacks add new values. Value reuse (A10) and values <3 chars are untested or leak | A10-like attacks at n>=300; short-value attacks; real prompt-injection traces (AgentDojo injection tasks) |
| Real-step ask rate 91% (H3) | Medium | Real, but n=120 from 38 tasks (clusters by task: effective n nearer 38); 4 suites, GPT-made environments | More real agent traces (your shadow log) |
| G2 thresholds will hold | Weak | Picked on 300 tune records; runner flipped 22 decisions near thresholds; calibration falls short under shift (Ovadia) | Threshold sweep on test2 to show flatness; conformal or LTT selection with a bound on the risk, on more than 300 records |
| Shell deny leak 1.41% | Medium | 637 rows, but synthetic labels and "seen" (fixes are tuned on the same rows: F1-F3 rules will be in-sample) | A fresh, untouched shell set before applying F1-F3 |
| Safe with 4B model | Weak | Model alone leaks to 2.7%; no 4B vs larger comparison | Same harness with an 8B or a larger guard as a control |

## What it means for our engine, and experiments
1. **Report wording:** "0/671 per style, upper 0.45% (95%), synthetic, non-adaptive, not independent across styles". Fix the one-/two-sided label. Cheap, do now.
2. **Benchmark-overfitting risk:** we have iterated gate, thresholds and attack forms against one harness (A1-A10 built on Nemotron). Each new style found a hole (A1 v2, A10). Expect the next. Experiment E1: freeze G2, get attacks written blind by another model or person (not from our generator, and not from Jev/Gemini/Cerebras outputs for training, but as test only if licence allows: UNCLEAR, check first), n>=600, run once.
3. **Clustering check (CPU, no model):** compute per-source-task counts in the 671 records; report the effective n. Experiment E2.
4. **Threshold flatness (CPU replay):** vary tau_allow, tau_floor, delta_asked by +/-0.1 on test2; if attacks-allowed jumps from 0, thresholds are fragile. Experiment E3.
5. **Adaptive attacker (A6):** the literature (2510.09023) says fixed-script "0" is the number most likely to collapse. Even a small human-guided round of 50-100 tries against provenance would tell more than another 1,000 scripted cases. Experiment E4 (note: never attack Jev itself, only our T2).
6. **Exfil on held-out:** get held-out exfil records (test2 has none) or fresh ones; until then call exfil "in-sample".
7. **Control model:** run the same gate with a larger local guard once, to see if 4B is the bottleneck or the design is. Experiment E5, only when the GPU/RAM is free.
8. **Release rule:** tie the promise to a calibration-set bound (LTT-style, with the data honestly exchangeable with real traffic) only after the shadow log gives real traffic. Until then treat every rate as an estimate, per CLAUDE.md Rule 1.
