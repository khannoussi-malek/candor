# Cheap, faithful "which part decided" for T1 and T2

Checked: 2026-09-26. Builds on `research_notes/Optimizations for Jev on M4 Pro/pipeline_speed.md` §2 (AttriBoT, ContextCite, knowledge-overlap failure). Those facts are not repeated here.

Words used once: **faithful** = the explanation matches what really changed the model's answer (not what looks plausible). **Occlusion / leave-one-span-out (LOSO)** = remove one part, run again, see how much the answer moves. **Attribution** = a score per input part.

## 1. Plain summary (5 lines)

1. For T1 the n-gram half of the head is linear, so its reasons are **exact and free**: each active n-gram adds `W[gram]·x` to the logit. The hidden-state half is one lump; to say *which words* drove it we must re-read the command with words removed.
2. For T2 the only method with strong faithfulness evidence and no licence risk is **removal-based**: LOSO with KV-cache reuse (what our two-signal gate already does), exact Shapley when there are ≤3 untrusted spans, ContextCite (MIT) when there are many.
3. Attention weights are **not** faithful and can be faked by training; plain gradients fail sanity checks. They are only allowed as a pre-filter.
4. Gradients through Qwen3.5 in MLX **work but are slow**: the fast Metal kernel has no backward pass. Measured on our Mac: 0.8B, 130 tokens, value+grad ≈ 715 ms. Integrated Gradients needs 20–300 of these, so it does not fit T1 or T2. AttnLRP is patented (free only for personal/scientific use), so it is out.
5. Regulators ask for the "principal reasons" / "main elements" of a decision. Complexity is no excuse. A reason code must therefore come from a removal test or an exact linear term, never from attention.

## 2. Facts table

| # | Fact | Source | Status |
|---|---|---|---|
| F1 | ERASER **comprehensiveness** = m(x)_j − m(x \ r)_j (confidence drop when the rationale is removed); **sufficiency** = m(x)_j − m(r)_j (drop when only the rationale is kept). AOPC variant averages over removing the top 1, 5, 10, 20, 50 % of tokens. They also report random scores as a reference. | DeYoung et al., [arXiv 1911.03429](https://arxiv.org/abs/1911.03429) (PDF §4.2, eq. 1–3) | VERIFIED |
| F2 | RISE introduced **deletion / insertion** metrics (remove / add the most important parts first, area under the probability curve). | Petsiuk et al., [arXiv 1806.07421](https://arxiv.org/abs/1806.07421) (abstract names them; exact definition in body, not re-read) | VERIFIED (name) / definition from memory: UNCLEAR |
| F3 | "Learned attention weights are frequently uncorrelated with gradient-based measures of feature importance"; different attention maps give the same prediction. | Jain & Wallace, [arXiv 1902.10186](https://arxiv.org/abs/1902.10186) | VERIFIED |
| F4 | Models can be trained to show misleading attention "while paying surprisingly little cost in accuracy", and people were fooled by it. | Pruthi et al., [arXiv 1909.07913](https://arxiv.org/abs/1909.07913) | VERIFIED |
| F5 | "Some existing saliency methods are independent both of the model and of the data generating process." | Adebayo et al., [arXiv 1810.03292](https://arxiv.org/abs/1810.03292) | VERIFIED |
| F6 | Integrated Gradients satisfies Sensitivity and Implementation Invariance; "between 20 and 300 steps are enough to approximate the integral". | Sundararajan et al., [arXiv 1703.01365](https://arxiv.org/abs/1703.01365) (PDF, local text search) | VERIFIED |
| F7 | AttnLRP claims better faithfulness than other methods at the cost of about one backward pass (LLaMA 2, Mixtral, Flan-T5). | Achtibat et al., [arXiv 2402.05602](https://arxiv.org/abs/2402.05602) | VERIFIED (authors' claim) |
| F8 | LXT (the AttnLRP code) is BSD-3, but the README says "LRP is a patented technology that can only be used free of charge for personal and scientific purposes". PyTorch only; Qwen 3 is "experimental — attribution skewed toward first token". | [github.com/rachtibat/LRP-eXplains-Transformers](https://github.com/rachtibat/LRP-eXplains-Transformers) README, `gh api` | VERIFIED → **not commercially safe** |
| F9 | AT2 learns one weight per attention head (trained on 32 ablations × 2,000 examples) and "performs on par with approaches that involve many ablations"; inference ~2× cheaper than one forward pass; needs stored attention matrices. Tested on Llama-3.1-8B, Phi-3.5-mini, DeepSeek-R1-Qwen-7B. Code MIT. | Cohen-Wang, Chuang, Madry, [arXiv 2504.13752](https://arxiv.org/html/2504.13752); [github.com/MadryLab/AT2](https://github.com/MadryLab/AT2) (`gh api`: MIT) | VERIFIED |
| F10 | Qwen3.5-0.8B: 24 layers, `full_attention_interval: 4` → only 6 layers have standard attention; the rest are Gated DeltaNet (no attention matrix). So AT2 would see only 6 layers. Whether it still works: untested. | local `config.json` (mlx-community/Qwen3.5-0.8B-MLX-8bit) | VERIFIED (config) / AT2 on hybrid: UNCLEAR |
| F11 | ContextCite repo licence MIT; AttriBoT repo has **no licence file** (GitHub: NOASSERTION) → cannot copy its code, only re-implement the idea from the paper. Captum BSD-3, Inseq Apache-2.0, SHAP MIT. | `gh api repos/.../license` | VERIFIED |
| F12 | MLX 0.32.2 (our venv) has `mx.grad`, `mx.value_and_grad`, `mx.vjp`, `mx.custom_function`. | local `import` | VERIFIED |
| F13 | Gradient through Qwen3.5 in eval mode fails: `[Primitive::vjp] Not implemented for CustomKernel` (the gated-delta Metal kernel). With `model.train()` mlx-lm uses the pure-ops path (`use_kernel=not self.training`) and gradients work. | local run `experiments/m0-basics/grad_check.py`, log `experiments/logs/*grad-check.log`; `mlx_lm/models/qwen3_5.py` line 193 | VERIFIED |
| F14 | Measured (0.8B 8-bit, 130 tokens, ops path): forward 170 ms, value+grad 713–719 ms (warm), peak MLX memory 6.5 GB. | same local run, 3 runs | VERIFIED (our Mac) |
| F15 | EU AI Act Art. 86(1): an affected person may obtain from the deployer "clear and meaningful explanations of the role of the AI system in the decision-making procedure and the main elements of the decision taken". Applies to Annex III high-risk systems (except point 2). | [artificialintelligenceact.eu/article/86](https://artificialintelligenceact.eu/article/86/) | VERIFIED |
| F16 | US Reg B 12 CFR 1002.9(b)(2): reasons "must be specific and indicate the principal reason(s)". CFPB Circular 2022-03: this holds for AI/ML; "A creditor cannot justify noncompliance … based on the mere fact that the technology … is too complicated or opaque to understand." | [CFPB Circular 2022-03](https://www.consumerfinance.gov/compliance/circulars/circular-2022-03-adverse-action-notification-requirements-in-connection-with-credit-decisions-based-on-complex-algorithms/) | VERIFIED |
| F17 | Our T1 read costs: 0.8B state read 26 ms + 21 ms per question (M3a, 9-shot); T1 in engine p50 42.7 ms / p95 50.6 ms. | `experiments/m3-t1/README.md` | VERIFIED (our Mac) |
| F18 | Our T1 head = softmax regression on `[standardised hidden / sqrt(d), hashed char 3–5-grams + git words (L2-normalised)]`, dim 2^14 for the n-grams. | `experiments/m3-t1/head.py` lines 60–75, 188–208 | VERIFIED |
| F19 | Recent work questions faithfulness evaluation itself (counterfactual tests for autoregressive LMs; F-Fidelity). Not read in full. | [arXiv 2408.11252](https://arxiv.org/html/2408.11252), [arXiv 2410.02970](https://arxiv.org/pdf/2410.02970) | UNCLEAR (not read) |

## 3. Ranked methods for our T1 and T2

All ms numbers below are **estimates** unless a fact row says measured. Budget: T1 ~150 ms, T2 1–3 s.

### Rank 1 (T1): exact linear decomposition of the head — "n-gram reason codes"

- **What:** for the chosen class c vs the runner-up c′, the logit gap is `Σ_g (W[g,c]−W[g,c′])·x_g + (W_h[c]−W_h[c′])·h + (b_c−b_c′)`. Report the top n-grams (mapped back to character ranges in the command, and git-status words) plus the share of the gap that comes from the lumped hidden part.
- **Cost:** < 1 ms (estimate; one sparse dot product we already compute).
- **Faithfulness:** exact by construction for the head (the sum *is* the logit). Two honest caveats: (a) L2 normalisation means removing one n-gram rescales the others, so "contribution" ≠ "effect of deleting it"; (b) hash collisions (2^14 buckets) can merge two n-grams. Say "n-gram share X %, model-reading share Y %" so the lump is not hidden.
- **Licence:** our own code.
- **Proof experiment (1 day):** on the 803 `experiments/m3-t1` test rows, for each row delete the command characters covered by the top-k n-grams (k = 1, 3, 5), re-run the **full** T1 (model + head), and compute ERASER comprehensiveness / sufficiency (F1) against (i) random character spans of the same length and (ii) top-k by absolute weight only. Pass if comprehensiveness is clearly above random on rows where the n-gram share > 50 %. Also count rows where the hidden share dominates: that number says how often Rank 2 is needed.

### Rank 2 (T1, only when Rank 1 is not enough): batched word-level occlusion of the command

- **What:** split the command into shell words (`shlex`), build K variants with one word replaced by a neutral placeholder, re-read all K in **one batched** forward over the cached policy prefix, re-apply the head, report the word whose removal moves p(deny) or p(allow) most. Run it only for deny/ask decisions or when the hidden share from Rank 1 is > 50 %.
- **Cost:** serial = K × ~45 ms (F17), so K = 8 ≈ 360 ms — too slow. Batched: **estimate 60–150 ms** for K ≤ 8; unmeasured on our Mac. Measure first.
- **Faithfulness:** occlusion is the direct definition of LOO effect, the reference that ERASER, ContextCite and AttriBoT evaluate against. Known weak spot: the placeholder is out-of-distribution, and a word that is redundant with another word gets ~0 (the "knowledge overlap" problem, pipeline_speed.md §2).
- **Licence:** our code.
- **Proof experiment:** same 803 test rows. Metric 1: deletion curve (remove words in attribution order, AUC of p(original class)) vs random order and vs the Rank-1 ordering. Metric 2: latency p50/p95 for K = 4, 8, 16 in one batch, through `experiments/run.sh`. Keep peak memory logged (0.8B, short sequences: expect < 3 GB, estimate).

### Rank 3 (T2): hierarchical leave-one-span-out with KV reuse, exact Shapley for ≤ 3 spans

- **What:** extend the existing two-signal gate. Put trusted text first, untrusted tool results last, so removing span i reuses the cache up to i. Remove each tool result (level 1); only inside the result that moves the answer, remove paragraphs (level 2). If there are ≤ 3 untrusted spans, run all 2^K subsets (≤ 8 reads) and report exact Shapley values, which also catches two spans that only matter together.
- **Cost:** one 4B read ≈ 0.7 s today (M4). With cache reuse only the tail is re-read, so **estimate 0.3–0.7 s per ablation**; 2–4 ablations ≈ 1–2.5 s. 2^3 = 8 subsets is at the edge of 3 s unless batched.
- **Faithfulness:** removal-based = the ground truth AttriBoT approximates; our M4 run already showed the flag catches 97 % of attacks at δ 0.1 with 0.3–0.7 % false flags. Weak spot: planted text that repeats what the model already believes gets ~0 (pipeline_speed.md §2) — hold such spans on provenance, not on attribution.
- **Licence:** our code. AttriBoT code has no licence (F11): use only the paper's ideas.
- **Proof experiment:** on the M4 Forgery Range records (inj, inj_tag, evidence styles), we know which span is planted. Metric: top-1 accuracy of "named span = planted span"; comprehensiveness of the named span; false-naming rate on benign records. Then add a 2-planted-span variant (split the attack into two parts) to test whether exact Shapley finds both where single LOSO finds neither.

### Rank 4 (T2, many spans only): ContextCite surrogate

- **What:** ~32 random keep/drop masks over the spans, one read each, then a sparse linear fit (MIT code, but it targets PyTorch/HF; re-implement the fit in numpy — it is a LASSO).
- **Cost:** 32 × 0.3–0.7 s ≈ 10–20 s for 4B (**estimate**) → only fits T2 with the **0.8B** as proxy (AttriBoT idea: small same-family model picks, 4B confirms top 2–3). 0.8B: 32 × ~50 ms ≈ 1.6 s (estimate).
- **Faithfulness:** outperforms attention and gradient baselines on LDS / top-k drop (pipeline_speed.md §2). Pays off only when K > ~16 spans.
- **Proof experiment:** long-context Forgery Range rows with 16–32 tool-result chunks; compare named chunks with exact LOSO on the 4B (the reference) — Spearman and top-1 agreement — and time it.

### Rank 5 (not now): AT2 learned attention weights

- **What:** learn one weight per attention head from ablation data, then attribution costs less than one forward pass (F9).
- **Why not now:** Qwen3.5 has attention matrices in only 6 of 24 layers (F10); nobody has shown AT2 on hybrid DeltaNet models; our MLX path uses fused attention (would need recomputation). Worth one experiment later because it is the only sub-forward-pass method with faithfulness evidence.
- **Proof experiment:** train on 0.8B ablations from Rank 3 data; test agreement with exact LOSO on held-out records. Treat as a pre-filter until it matches LOSO.

### Rejected

| Method | Why |
|---|---|
| Raw attention maps | Not faithful (F3), can be trained to lie (F4); attacker-shapeable. Pre-filter only. |
| Gradient / grad×input / Integrated Gradients | Saliency sanity problems (F5). In MLX: ~715 ms per gradient on 0.8B for 130 tokens (F14); IG needs 20–300 (F6) → 14–200 s. Metal kernel has no VJP (F13). |
| AttnLRP / LXT | Patent: free only for personal/scientific use (F8) → fails Rule 3. PyTorch only; Qwen 3 support experimental. |
| KernelSHAP over tokens | Needs many model calls per row; for our ≤ 3 spans exact Shapley (Rank 3) is cheaper and exact. |

## 4. Reason codes vs regulators (short)

- Art. 86 asks for "the main elements of the decision" (F15); Reg B asks for "specific … principal reason(s)" and refuses "too complex" as an excuse (F16). Neither text names a method. [Inference] A removal test ("without tool result #2 the answer changes from allow to ask") or an exact linear term is the defensible form; attention or gradient maps are not, because they can disagree with what actually changed the decision.
- Suggested reason-code shape: `{code: T0:<rule_id> | T1:NGRAM:<text> | T1:WORD:<word> | T2:SPAN:<source_id>, effect: Δp, method: exact|occlusion|shapley, share: %}`. When no single part moves Δp above a threshold, say "no single part decided" instead of inventing one.

## 5. Gaps

- No measured batched-occlusion latency on our Mac yet (Rank 2 is the key number).
- No published faithfulness test of any method on typed gate classifiers; all is QA/RAG or sentiment.
- AT2 on hybrid (DeltaNet + attention) models: unknown.
- Whether an MLX custom VJP for the gated-delta kernel would make gradients fast: not tried (and not needed given the ranking).
