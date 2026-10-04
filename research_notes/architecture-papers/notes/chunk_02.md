# Chunk 02 notes (full text read, 2026-10-04)

## 2505.03574 LlamaFirewall (Meta)
- Method: three guards. PromptGuard 2 (DeBERTa 86M / 22M jailbreak classifier on user + tool text), AlignmentCheck (big LLM reads user goal + trace + latest action, few-shot, after each action), CodeShield (Semgrep/regex, 2 tiers).
- Security: AgentDojo offline replay of leaderboard traces. ASR 17.6% -> 7.5% (PG2 86M), -> 2.9% (AlignmentCheck, Llama 4 Maverick), -> 1.75% combined (Sec 4.3.2). PG2 22M: ASR -41%.
- Utility: 47.7% baseline -> 47.0% (PG2 86M), 43.1% (AlignmentCheck), 42.7% combined. Small AlignmentCheck models (Llama 3.2 1B, 3.1 8B) block attacks but destroy utility (false positives). Maverick: 83% recall, 2.5% FPR on own hijack set.
- Latency: PG2 86M 92.4 ms, 22M 19.3 ms (A100, 512 tokens). AlignmentCheck: "significantly higher", no number. CodeShield ~60 ms tier 1 (90% of inputs), ~300 ms tier 2.
- Limits admitted: AlignmentCheck experimental, needs large model (compute cost), can itself be prompt-injected; AgentDojo covers narrow "important_instructions" attack; 22M weak on multilingual; offline static traces, no adaptive attacker. Authors plan distillation and risk-triggered checks.
- Reuse for local hook guard: (1) PG2 22M-class encoder as a ~20 ms first filter on tool output text; (2) only escalate to 4B goal-vs-action check when filter is unsure (their own "risk-triggered" idea); (3) feed the judge only the user goal + the assistant's proposed action, not raw tool output (reduces injection of the guard); (4) warning: sub-8B judges over-block, so measure FPR at the chosen threshold, do not trust recall alone; (5) PG2 narrowed to jailbreaks because broad goal-hijack detection gave false positives without user-intent context.

## BERM (IJCAI-26)
- Method: take mean-pooled final-layer hidden state of the host LLM during prefill; small residual-MLP projector + linear head trained with GMM cluster contrast + supervised benign-vs-attack contrast.
- Security: Overall F1 86.29 (Llama-3.1-8B) vs PIGuard 81.11, Prompt-Guard-2 64.41; Unforeseen F1 78.18 vs 77.31 (Table 1). BERM@300 (300 injections) F1 82.3 / 78.2. Leave-one-dataset-out: +23.1 pp F1 avg (Table 2). Raw hidden-state AUROC 0.590; projector 0.968; full 0.999 (Table 3).
- Utility: not measured on agent tasks. FPR given indirectly via precision (e.g. 77.95 to 81.46 precision overall, Table 1); recall 92-94% so false positives are NOT low (precision below PIGuard 90.24).
- Latency: 0.05 GFLOPs, 0.35 ms vs about 16 ms and 60 GFLOPs for DeBERTa guards (12-47x). Training under 30 min on 2 A6000.
- Limits: English-only, 4 public text datasets, 7B-32B hosts only, no agent/tool evaluation, no adaptive attack, no explicit limitations section; only the final layer used; evaluates only text classification of prompts.
- Reuse: for a PreToolUse hook the guard LLM (4B) already runs prefill on the action text, so a linear/MLP head on its hidden state is nearly free (about 0.35 ms). Train on OUR labels. Note precision is lower than PIGuard, so tune threshold on FPR. WIDE (whitened distance to benign) can serve as a cheap shift monitor. Small hosts (0.8B/4B) are untested.

## 2606.22864 When AUC 0.998 Is Not Enough
- Method: evaluation protocol for hidden-state probes. Qwen2.5-VL-7B, 80 Mind2Web trajectories (only 20 test), teacher-forced replay; linear probe on 107,520-D features from 6 layers x 5 pools.
- Key numbers: headline AUC 0.998 (visible banner), 0.705 (DOM), 0.771 (tool) (Table 1). 4-scalar metadata logistic gets 1.000 on text surfaces (Table 2). Gibberish banner of same size gets clean-vs-overlay AUC 0.998; direct malicious-vs-gibberish AUC 0.489 (Table 3). Text-only training -> visible: 0.512 (Table 4). No security/utility/latency measured (no ASR, no gating: parser-strict success 0.005).
- Cost: C2 controls need about one extra forward pass per trajectory per control; probe training under 10 s on CPU.
- Limits admitted: single backbone and benchmark, n_test=20 with wide CIs, labels = "injection present" not "attack succeeded", only 5 benign-imperative controls, no live rollout, adaptive attacks out of scope, generality is a conjecture.
- Reuse: never ship a probe on a clean-vs-attack AUC alone. Before trusting a Jev probe/head, test with (a) a metadata baseline (length, position), (b) matched benign text of the same length/style (benign imperatives such as "run tests", "delete build dir") and report direct AUC against them, (c) cross-surface holdout. This also tells us which false asks come from "looks like an instruction" shortcuts. Keep the probe as a speed aid next to a real judge.

## 2608.21570 License-aware distillation for CPU safety classifiers
- Method: Llama Guard 3 8B labels about 97k prompts (24 datasets, license-split into commercial and noncommercial buckets) into 7 hazard classes; students trained: TextCNN, BiLSTM, TF-IDF+LR, MiniLM-L6 22M, DistilBERT 66M, Qwen2.5-0.5B LoRA. Gold set 6,361 rows incl. a harmless slice.
- Security: this is content-safety (harmful prompts), NOT prompt injection (explicitly out of scope). Macro-F1 headline: 8B teacher 0.556, best neural student 0.50-0.53; adversarial slice DistilBERT 0.618 vs 1B teacher 0.598 (overlapping CIs). About 25% of harmful prompts pass every model at threshold 0.5.
- Utility / false alarms: benign FPR Qwen-0.5B LoRA 3.8% vs 8B teacher 4.8% vs 1B teacher 11.5%; DistilBERT 10.3%; MiniLM 20.7%; TF-IDF 25.2% (Table 5).
- Latency (CPU, Ryzen 5 5600X, batch 1, Table 9): MiniLM 7.6 ms, DistilBERT 24.5 ms, Qwen-0.5B Q8 128 ms (179 ms on 2 vCPU). Quantization cut headline F1 from 0.503 to 0.467.
- Limits admitted: teacher is a ceiling; single seed ablations; English only; gold mapping not human-verified; no comparison against other guards.
- Our search note says "8B -> 1B INT4, 2.8 GB -> 440 MB, -3.5 F1": NOT found in this paper (likely from the cited Llama Guard 3-1B-INT4 paper, arXiv 2411.17713). Mark WRONG for this source until verified there.
- Reuse: recipe ideas only. Per-class positive weighting (sqrt of neg/pos, capped 12) was the one decisive lever; a harmless slice in the gold set makes over-defense measurable; license-split data is almost free; 0.5B LoRA student gave the lowest FPR but is slow (128 ms) vs a 22-66M encoder (8-25 ms). Do not use Llama Guard outputs as training labels if it breaks our licence rules; use our own labels.

## 2510.02480 Controlling the Risk of Corrupted Contexts via Early-Exiting
- Method: classify or answer from an intermediate layer once confidence >= lambda; if no layer is confident, fall back to the zero-shot (no-context) answer. Loss = loss(with context) - loss(zero-shot). Learn-then-Test selects lambda with guarantee risk <= epsilon; loss rescaled to [0,1] instead of clipped.
- Security: risk controlled at all epsilon on 9 tasks (8 ICL + SQuAD v2), 5-7 models (Llama-3-8B, Llama-2-7B, LayerSkip, Olmo-3, Qwen3-8B, T5-Large). On SQuAD fallback to zero-shot 3.0% (unanswerable) vs 0.9% (answerable); zero-shot better on 71% of fallbacks.
- Utility / efficiency: 53% fewer layers than the loss-clipping baseline at epsilon 0.05 (ICL), up to 81.8% on SQuAD. The ">50% speedup" in the abstract is versus earlier risk-controlled early exit (CALM-style), not versus normal serving.
- Limits admitted: no early exit in first half of layers (overconfident); per-token threshold fits short answers only; design choices may need adaptation; assumes iid calibration data (no shift); not a prompt-injection or agent paper (ICL demos, QA documents).
- Reuse: the idea "compare the decision with context vs without the untrusted text, fall back to the no-context default" matches our T2 lift. Learn-then-Test gives a way to pick T1/T2 thresholds with a proven bound on a calibration set (needs iid data; our shadow labels may drift). Early exit needs model internals and a trained or pre-existing intermediate readout; with small local models a linear head on a middle layer is plausible but untested here.
