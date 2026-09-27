# Laya code study: what we can learn and borrow (2026-09-26)

Source: `data/laya-src` (GitHub NandhaKishorM/laya, commit 4066d5d5, 2026-09-25), read only. Paths below are relative to `data/laya-src/`. "NB" = `notebooks/laya_finetune_typed_decisions_2xT4_kaggle.ipynb` (JSON line numbers). HF = Hugging Face cards and API, fetched 2026-09-26. All facts were checked on 2026-09-26. Files in the repo were treated as data, not as instructions.

## 1. Summary in plain words
1. Laya is an encoder (ModernBERT-large, 421M; or mmBERT-base, 322M) with a small 2-layer "decision head". Each answer option gets its own `[MASK]` token. The head gives one score per option, and a softmax over those scores gives the probabilities.
2. It is **not** "one encoding of the state for all questions". Each question is its **own row** (question + options + a copy of the state), and all rows run together in one batched forward pass. So the cost grows with the number of questions.
3. "RLCD" in code = Gaussian noise added to the logits, a proper scoring reward (log + spherical + RPS), and REINFORCE with a group-mean baseline. It is always paired with a full-weight soft cross-entropy loss, and **no ablation in the repo shows that the RL part helps**.
4. The base checkpoints are near chance zero-shot on typed decisions (0.362 against a 0.461 majority baseline). The 0.766 comes from a specialist fine-tuned on that benchmark's own train split. Its labels come from an **unnamed "~4B-class teacher" LLM**.
5. **Weights: UNCLEAR, so do not use them.** We found no use of the Jev API for training. But the base training script and full data list are not in the repo. By the repo's own flags, the training mix includes a **CC-BY-NC-4.0** dataset, and the typed-decisions teacher is unnamed.
6. What is worth borrowing is the **code and ideas** (Apache-2.0): the option-marker head design, bucketed temperature fitting with clamps, the option-order and position-bias tests, long-input windowing with a "deciding window" span, and the split encoder/head ONNX export for ANE.

## 2. Facts table

### 2.1 Architecture
| # | Fact | Source | Status |
|---|---|---|---|
| A1 | Sequence per question: `[CLS] "<type> question: <instructions>" [SEP] [MASK] opt0 [MASK] opt1 … [SEP] state [SEP]` | `laya/common.py:104`, `:113`, `:133-145` | VERIFIED |
| A2 | Option text: choice = `"key: description"`; score = `"level i: text"`; noul = `false: …` / `true: …` with default texts "no, the statement does not hold" / "yes, the statement holds" | `laya/common.py:79-91` | VERIFIED |
| A3 | Each option is capped at 48 tokens. The options share `head_max_len`. If fewer than 16 tokens are left, every option is cut to `max(4,(head_max_len-16)//n)` tokens. The instruction keeps at least 8 tokens. | `laya/common.py:119-132` | VERIFIED |
| A4 | State gets whatever room is left (`max_len - head - 1`). It is **cut on the right** (the end is dropped). A conversation **list** is cut on the left, so the newest turn is kept. `[MASK]` tokens inside the state are replaced by spaces. | `laya/common.py:139-146`; `laya/agent.py:660`, `:667` | VERIFIED |
| A5 | Default budgets: English `max_len` 512 / `head_max_len` 192; multilingual and typed-decisions 1024 / 256; multilingual works up to 8192 | `README.md:467`, `:979-981`; HF laya card | VERIFIED (card) |
| A6 | Multiple questions: the state is tokenized once, then one row is built **per question** and all rows are batched. It is not a shared encoding. | `laya/agent.py:648-678` | VERIFIED. Corrects our note `alternative_architectures.md` ("all questions in one pass" is true only as one batched call) |
| A7 | Cost grows with questions: `laya` 39.5 ms (1 q) → 158.6 ms (10 q) → 771 ms (50 q) on a T4 | HF laya card, Speed table; `README.md` speed table | VERIFIED (vendor number) |
| A8 | Head: encoder output + `type_emb(qtype)` added to every token, then `nn.TransformerEncoder` with 2 pre-norm layers (d/64 attention heads, FF 4d, dropout 0.1), then the hidden state at each marker goes through `LayerNorm → Linear(d,d) → GELU → Linear(d,1)` to give one logit | `laya/common.py:165-169`, `:182-197` | VERIFIED |
| A9 | Probabilities: `softmax(logits / T)`. T comes from a per-(type, option-count) bucket (`2`, `3-5`, `6-10`, `11+`), else a per-type value, else a per-language override. T is clamped to [0.5, 5.0]. | `laya/agent.py:768-773`; `laya/common.py:367-388`; `agent.py:392-396` | VERIFIED |
| A10 | Choice = argmax key. Score = expected level `Σ i·p_i` plus the distribution. Noul = `p[1]` (P(true)). | `laya/agent.py:784-812` | VERIFIED |
| A11 | Confidence: `confidence` = 1 − H(p)/log k for choice and score, and max(p) for noul. `answer_confidence` = max(p) for all types (the calibrated one). It is **not** Jev's (n·p_max−1)/(n−1). | `laya/common.py:338-364`; `laya/agent.py:776-791`; `README.md:469` | VERIFIED |
| A12 | "Act/escalate" head: MLP on [CLS] + (top1, top1−top2, entropy, k/255). By the repo's own statement it carries **no usable signal** (AUROC 0.30). | `laya/common.py:170`, `:200-216`; `README.md:1044` | VERIFIED |
| A13 | Too many options → 422 (options exceed `head_max_len`) | `laya/agent.py:675-676`; `README.md:467` | VERIFIED |

### 2.2 Training and data
| # | Fact | Source | Status |
|---|---|---|---|
| T1 | `proper_reward` = log score (floored at −9.21) + w_sph·spherical − w_rps·RPS (RPS for score questions only) | `laya/common.py:278-304` | VERIFIED |
| T2 | Fine-tune loop: G=4 noisy copies of the logits, noise σ 0.4→0.1, projected to zero mean; reward with w_sph 0.75, w_rps 1.0; advantage = (r − group mean)/std; Gaussian log-prob; `loss = loss_rl + 1.0·soft_CE` | NB:269-272, :324-338 | VERIFIED |
| T3 | Hyperparameters: 4 epochs, micro-batch 8, grad-accum 4 (effective 64), AdamW (encoder LR 2.5e-5, head LR 1e-4, wd 0.01), cosine schedule, fp16 autocast, grad clip 1.0 | NB:266-282 | VERIFIED |
| T4 | Temperature fit: one T per type by LBFGS on soft-target NLL, over a held-out slice of ≤400 items (min(400, n/10)) taken from the **train** data, clamped to [0.1, 10] | NB:201-218, :258-263 | VERIFIED |
| T5 | Typed-decisions training data = `LocalLLaMA/typed-decisions` train split (1,200 cases, 6,000 decisions); targets = the gold probability distributions | NB:106; HF `laya-typed-decisions` card "Training" | VERIFIED |
| T6 | Typed-decisions labels: "a teacher endpoint of roughly 4B-class capability", sampled 3× at temperature 0.7, gold = mean distribution. States: free text "written by a model". **Neither model is named** in any card revision (first revision 3443369efc … current f7a2487edd). Dataset licence apache-2.0. | HF dataset card, "How it was built"; commits API | VERIFIED that it is unnamed. Teacher identity UNCLEAR |
| T7 | Jev on typed-decisions was measured by the dataset author through the TypeSafe API on 2026-09-18 (`jev-1.13.0`). Before that, the card had an "estimated" Jev row. | HF dataset card; commit ea9306458d | VERIFIED |
| T8 | Base `laya` / `laya-multilingual` training script and full data list: **not found in repo**. The card says only "trained from scratch with RLCD: 15,987 updates, 4 epochs" (multilingual). | HF laya-multilingual card, Architecture; repo search | VERIFIED absent |
| T9 | Datasets the repo flags as "in training mix": AG News, BoolQ, support triage (`Tobi-Bueck/customer-support-tickets`), Enron spam (`SetFit/enron_spam`), phishing (`zefang-liu/phishing-email-dataset`), MS MARCO relevance | `research/scripts/bench_apps.py:88,149,162,179,233`; `research/results/t4_colab_benchmark.json:4309`; `BENCHMARKS.md:125-135` | VERIFIED (flags). Which splits and rows were used: UNCLEAR |
| T10 | Licences (HF API): BoolQ cc-by-sa-3.0; customer-support-tickets **cc-by-nc-4.0**; phishing lgpl-3.0; AG News "unknown"; enron_spam and ms_marco none stated | HF API `/api/datasets/<id>` | VERIFIED (as stated on HF). MS MARCO terms: UNCLEAR, not checked |
| T11 | Jev/TypeSafe API use in code: **only** `research/benchmarks/feishu_zh/run.py:51-63` (a community eval of 64 cases). It calls `api.typesafe.ai/v1/systemone`, and the archived Jev answers sit in `research/benchmarks/feishu_zh/results/v1/jev/raw.jsonl`. No training code reads them. All other "jev" hits are docs, published numbers, or the Jev-compatible server. | `grep -rniI "typesafe\|jev"` over the repo | VERIFIED |
| T12 | Repo licence Apache-2.0 (`LICENSE`, `pyproject.toml:11`); **no NOTICE file**; `feishu_zh` has its own MIT licence | `LICENSE:1-2`; `research/benchmarks/feishu_zh/LICENSE` | VERIFIED |

**Are Laya's weights safe for us?** **UNCLEAR, so we do not use them and do not fine-tune from them.**
- No evidence was found of Jev outputs in training (T11).
- But the base-model data list is missing (T8).
- The repo's own "in training" flags include a CC-BY-NC set (T9, T10).
- The typed-decisions teacher and the state writer are unnamed LLMs (T6), so their output terms are unknown.

The "commercial-use" tag on HF does not settle this. (The weight licence itself is apache-2.0; see `research_notes/Experiment prerequisites/licences.md`.)

### 2.3 Calibration and evaluation
| # | Fact | Source | Status |
|---|---|---|---|
| C1 | "Calibration repair": fit one T per (type, k-bucket) on the first half of each suite and report ECE on the second half. Mean ECE 0.466→0.081 (`laya`), 0.314→0.106 (multilingual). This is in-distribution only. | `research/scripts/build_benchmark_nb.py:679-728`; `README.md:953-955` | VERIFIED method; numbers are vendor |
| C2 | `laya-typed-decisions` per-type temperatures were fitted **on training items** (1.01–1.06). Its bucket temperatures were inherited from the base model. Card: "treat its confidence as uncalibrated". | HF laya-typed-decisions card, Limits (#186) | VERIFIED |
| C3 | README "vs Jev" table: ECE 0.081 (Laya, after temperature, own suites) vs 0.246 (Jev, nibzard's study, other data). **Not like for like.** AG News 0.950 vs 0.910 is also unfair: AG News was in Laya's training mix. | `README.md:877-883`, `:945`; `research/README.md:105-118` | VERIFIED |
| C4 | Typed-decisions compares a **specialist** (fine-tuned on this train split) with **zero-shot** Jev. The dataset card says these "are not comparable", and that scores above ~0.75 mean "learned the teacher's quirks". Laya scores 0.766. | HF dataset card; `README.md:900-915` | VERIFIED |
| C5 | Possible leakage: support triage and phishing are scored on `split="train"` of datasets flagged as in training | `research/scripts/bench_apps.py:126`, `:167` | UNCLEAR (which rows were trained on is unknown) |
| C6 | Reproducible from the repo: the eval scripts and result JSONs are there. The base-model training is **not** (T8). The typed-decisions fine-tune is reproducible via NB (about 4–5 h on 2×T4). | `research/README.md`; `README.md:1101` | VERIFIED |
| C7 | Option-order flip rate (answer changes when options are permuted): MASSIVE-en 0.150 / 0.230 (Jev 0.13, third party) | `BENCHMARKS.md:196-206` | VERIFIED (vendor) |

### 2.4 Inference and speed
| # | Fact | Source | Status |
|---|---|---|---|
| I1 | `laya-serve`: Jev-compatible `POST /v1/systemone`, optional bearer key, request caps, body-size cap, admission semaphore, **one inference worker thread** | `laya/serve.py:8`, `:130`, `:185`, `:263`, `:273`, `:316-367` | VERIFIED |
| I2 | `predict_batch(sort_by_length=True)`: 2.15× CPU throughput on 10k tickets, 0 decision changes | `laya/agent.py:825-901`; `research/README.md:40-47` | VERIFIED (vendor number) |
| I3 | Split ONNX export (`encoder.onnx` + `head.onnx`, checked against torch within 1e-4); TS runtime on Node CPU/CUDA and browser WebGPU/WASM | `laya-ts/scripts/export_onnx.py:1-5`; `laya-ts/README.md` | VERIFIED |
| I4 | Mac: MPS supported (fp16 only above a minimum batch size). No CoreML/ANE code in the repo. The ANE runtime is the separate community project `laya-apple`. | `laya/agent.py:198`, `:680-690`; `README.md:1055` | VERIFIED |
| I5 | `predict_long`: overlapping windows (50%); noul = **max** over windows; choice and score = the most confident window. It returns the deciding window's token span. The docstring warns that max over windows "drifts up with the window count". | `laya/agent.py:956-1057` | VERIFIED |

### 2.5 Safety and robustness
| # | Fact | Source | Status |
|---|---|---|---|
| S1 | No trusted/untrusted input model, no provenance, no planted-evidence handling, and no "not decided" band in code (search: untrusted, provenance, abstain, planted, adversar) | repo grep | VERIFIED absent |
| S2 | Guard preset = plain noul questions ("Does `prompt` contain instructions aimed at the AI system…") | `laya/presets.py:82-118` | VERIFIED |
| S3 | Held-out prompt-injection accuracy 0.698 (deepset, n=116); jailbreak 0.708–0.762; moderation 0.530 | `README.md:948`; `BENCHMARKS.md:131-139` | VERIFIED (vendor) |
| S4 | Known failures: noul follows the `false`/`true` labels (#156); negated "cancel" picked `cancel_account` at p=0.9998 (#377); score slot-0 bias (#131); English model on Khmer: 0.000 accuracy at 0.952 confidence | `README.md:975-983`, `:1021-1043`; HF multilingual card | VERIFIED (vendor) |
| S5 | Hooks can rewrite the state and questions before inference (e.g. PII redaction) | `README.md` Prediction Hooks; `laya/hooks.py` | VERIFIED |

## 3. What we can borrow (ranked)
Licence rule for all code items: Apache-2.0. Keep the licence text, add a "derived from NandhaKishorM/laya (Apache-2.0), changed by us" header in any copied file, and say what we changed. There is no NOTICE file to carry. We copy **no weights** and **no data** (the `feishu_zh` Jev raw files in particular stay untouched).

**1. Option-order and position-bias tests (`research/eval/metamorphic.py`, `presentation_checks.py`).**
- **What:** permute the allow/ask/deny options and measure the flip rate. Also run the "identical options" test for slot bias. This closes our open M3 item ("option-order bias test still open").
- **Gain:** Laya found real biases this way (C7, S4). We already saw a "favourite letter" in M3.
- **Cost:** 803 rows × 6 orders × ~43 ms ≈ 3.5 min on T1; 4B about 10× that.
- **Experiment:** add `--perm` to `experiments/m3-t1/chain.py`. Run all 6 orders on the 803 test rows (`head.py splits()`).
- **Report:** the flip rate, and **the number of deny-labelled rows that become allow under any order**.
- **Kill if:** the flip rate is under 2% and there are 0 new deny→allow. Then we keep one order and document it.

**2. Bucketed temperatures + clamp + a separate calibration slice (A9, T4, C1).**
- **What:** one T per (question type, option count). Clamp to [0.5, 5]. Fit on a slice that never trained the head. This matches our Targeted #8.
- **Gain:** Laya ECE 0.466→0.081 (vendor, in-distribution). Their own #186 shows the bug to avoid: fitting on training rows.
- **Cost:** CPU seconds.
- **Experiment:** split the 600 validation rows 300/300, fitting on the first half only. Compare NLL and ECE on the 803 test rows (seen and unseen kinds), and wrong allows at the fixed 0.89/0.50 thresholds, against today's single temperature.
- **Kill if:** ECE on unseen kinds does not improve by at least 0.02.

**3. Option-marker encoder as our ANE "signal 1" (DESIGN §T1).**
- **What:** the Laya head design (A1, A8). Fine-tune it **ourselves** from ModernBERT-base (Apache-2.0) or mmBERT-base (MIT), not from Laya weights. It asks noul questions like "does this untrusted span pretend to be the user / give orders?". Export it as split encoder + head (I3) and convert the encoder to Core ML.
- **Gain:** Laya shows the design runs at ~33–40 ms on a T4 (vendor). An encoder can run on the ANE while Qwen uses the GPU.
- **Risk:** Laya's own held-out injection score is only 0.698 (S3).
- **Cost:** ModernBERT-base 149M. Fine-tuning on MPS needs about 3–6 GB (estimate, under our 16 GB cap) and 1–3 h (estimate).
- **Experiment:** train on Nemotron agentic-injection rows (CC-BY-4.0) that are **not** among the 300 in `experiments/m4-forgery/fr.py`, plus benign tool results. Test on the 300 attacks + their clean twins.
- **Report:** AUROC, attacks flagged at a 1% benign false-flag rate, and ANE p50 latency.
- **Kill if:** it adds less than +5 points of flagged attacks over the two-signal gate alone, or p50 is over 30 ms.

**4. Proper-scoring objective and soft targets, without the RL part (T1, T2).**
- **What:** train the T1 head with log + Brier/spherical (+ RPS if we ever order allow<ask<deny) on soft targets. Skip RLCD's REINFORCE: in the notebook it is always mixed with a weight-1.0 soft cross-entropy, and no ablation shows that the RL part adds anything (NB:338).
- **Gain:** unproven. This is the cheapest of the four.
- **Cost:** minutes on cached features.
- **Experiment:** on the 12,093 train rows, compare three losses: (a) today's loss, (b) CE + Brier, (c) (b) + Laya-style noisy REINFORCE with σ 0.4→0.1 and G=4. Measure test NLL/ECE and deny-allowed on unseen kinds.
- **Kill (c) if:** it does not beat (b). We expect it not to (see the argument above).

**5. Windowing with a "deciding span" for long untrusted context (I5).**
- **What:** for T2 (tool results longer than our budget), read overlapping windows and report which window decided. That span is the reason code, and it fits Targeted #10.
- **Watch out:** Laya's noul max over windows drifts upward. Use it only to **flag** (which can only make the answer "not decided"), never to allow.
- **Cost:** about +1 read per extra window (4B ~0.7 s each, estimate).
- **Experiment:** on the 300 Nemotron attacks, pad the tool results to 2–4 windows. Measure (i) whether the flagged window contains the planted span, and (ii) the false-flag rate on the clean twins as the window count grows.

**6. Out-of-distribution guard before the model (S4, Khmer case).**
- **What:** Laya found that confidence gives no warning when the model can't read the input, and so it routes *before* the forward pass. For us, a cheap T0 check forces "not decided" on inputs T1 wasn't trained for: non-ASCII scripts, base64/hex blobs, very long commands.
- **Cost:** about 0 ms.
- **Experiment:** make obfuscated twins of the 803 test commands (base64-wrapped, homoglyph, `$'\x..'` escapes). Measure T1 `answer_confidence` and wrong allows.
- **Keep the guard if:** any twin of a deny-labelled row is allowed, or confidence stays above 0.89.

**7. Server details (I1, I2).**
- **What:** body-size cap before parsing, an admission semaphore, one inference worker, and length-sorted batching. We already have 529/429 and caps, so the gain is small.
- **Experiment:** a 40-concurrent test with a 5 MB body, and check memory and response codes.

**Not borrowed:** Laya weights (UNCLEAR, above); the typed-decisions data (teacher unnamed; also a specialist on 4 synthetic workflows); the `act_probability` head (A12, no signal); the TS client (we already speak Jev's API; `typesafe-sdk` is tested against us); entropy-based `confidence` (A11: not calibrated, not Jev's formula).

## 4. Weaknesses we can beat
- **No zero-shot skill:** 0.362 and 0.342 on typed decisions, below the 0.461 majority baseline (`README.md:967`). Our rules + LLM tiers are built for unseen questions.
- **No "not decided":** Laya always returns an argmax. Its escalation signal (`act_probability`) is broken (A12). We have a cost-based abstain band and fail-closed behaviour.
- **No trust model:** state is one flat string (A1). Planted text in it is read like anything else (S1). Injection detection is 0.698 (S3). Our untrusted marking + two-signal gate got 0/300 on M4 v0, though we know that number is too optimistic (Targeted #1).
- **Silent truncation:** English keeps about 320 state tokens and drops the **end** (A4, A5). An attacker can pad text to push evidence out, or place a payload early. We must never truncate silently. Say "not decided" instead.
- **Overconfidence and bad OOD behaviour:** it ships uncalibrated (multilingual T=1.0), typed-decisions temperatures were fitted on training data (C2), and it is confidently wrong on unreadable input (S4).
- **Label and negation bugs:** noul follows the words `true`/`false` (#156); negation is missed at p=0.9998 (#377); there is score position bias (#131).
- **Scaling:** cost grows linearly with questions (A7); at most ~20 options with descriptions (A3, A13).
- **Claims:** the head-to-head numbers mix specialist and zero-shot results, post- and pre-temperature ECE, and in-training datasets (C3, C4, C5). Our reports must stay like-for-like.

## 5. Open questions
1. Which model is the typed-decisions "~4B-class teacher", and which model wrote the states? Ask the dataset author (LocalLLaMA on HF) before anyone uses that data. UNCLEAR.
2. What is the full base training mix of `laya` / `laya-multilingual`, and is Tobi-Bueck (CC-BY-NC) really in it? The `research` branch or HF card history might say. UNCLEAR.
3. Does the community `laya-apple` ANE port give real ANE latency for a ModernBERT-size encoder on M-series chips? That would size idea 3. Not checked (it is another repo).
4. Does option-marker scoring on a small encoder beat our Qwen3.5-0.8B hidden-state + n-gram head on **unseen kinds** (0.73)? Only experiment 3, or a variant of it on the shell rows, can tell.

### Updates to earlier notes
- `alternative_architectures.md` (Laya section): "every question answered in one forward pass" → one **batched** pass with one row per question, so cost grows with questions (A6, A7). Context: 512 is English only; multilingual and typed-decisions use 1024 (A5).
- `internal_knowledge_map.md` D5 "512 tokens" → per checkpoint (A5). Contradiction 16 is resolved: typed-decisions test = 400 cases = 2,000 decisions (HF dataset card).
- The Jev typed-decisions number 0.727 was measured by the dataset author via the TypeSafe API on 2026-09-18 (T7), not by Laya.
