# M5 report: the general engine answers any question (2026-09-26)

_For review. Details and all numbers: [experiments/m5-general/README.md](../experiments/m5-general/README.md). Plan: pm/briefs/M5-general.md._

## In short
Before M5, our engine answered only the agent-safety question (allow / ask / deny). Every other question got "not decided". **Now it answers any Choice, Score or Noul question about any input**, like Jev, using the local Qwen3.5-4B:
- honest probabilities, calibrated on *other* tasks than the one being tested;
- a "not decided" flag that separates good answers from bad ones (in-sample; held-out check in M8);
- reasons, in Jev's format (the official Jev SDK works);
- on a 500-token input with 3 questions it answers in about **1.3 s** (in-process, FastAPI TestClient, one option order; not yet over a real socket), using **8 GB** of memory.

It met 6 of the 8 targets. It **missed two**: accuracy on reasoning-heavy exam questions, and calibration on 2 of 6 tasks.

## What works well
- **Routing** (a bank customer message → 1 of 10 intents): **93% correct**, and well calibrated (calibration error 0.06).
- **Reading questions** (BoolQ, "does this passage say yes?"): 89% correct.
- **Scores against a rubric** (helpfulness, correctness, summary quality …): they follow human ratings (median correlation 0.41 over 9 rubrics). Reporting the **expected level** has a better ranked-probability score than "the single most likely level" on all 9 rubrics. It beats on RPS in 9/9; on Spearman the top level is better on some rubrics (SummEval consistency 0.63 vs 0.25).
- **"Not decided" works, but the numbers are optimistic:** it flags 23–28% of answers (pooled), and those are 26–38 points less accurate than the rest. The share depends a lot on the task: **MMLU 41%**, Civil 40%, TruthfulQA 38%, WANLI 24%, BoolQ 9%, **Banking 7%** (shipped T and τ = 0.65). For a user with hard questions, "not decided" is much more common than 23%. ⚠️ The threshold was chosen on the same tasks it was measured on, so these gaps are in-sample. A held-out check comes in M8.
- **Honest limits instead of silent cuts:** input over 4,000 tokens or more than 26 options → "not decided" with the reason. It never cuts.
- **The safety gate is untouched:** a gate question never goes to the general model (tested).

## What didn't reach the target (honest)
1. **Exam questions that need reasoning: 68%, target 80%.** On knowledge subjects (history, medicine) it gets 80–100%. On maths, logic and law it gets 20–60%. One-pass answers can't do multi-step thinking. Jev has the same weakness with maths. **Options:** a "think first" slow mode for such questions, or say "not decided" more often on them.
2. **Calibration missed on 2 of 6 tasks** (BoolQ 0.10, Civil Comments 0.11; target 0.08). One temperature per question *type* doesn't fit every task. **Fix:** let a user calibrate on 20–50 of their own labelled examples (few-shot calibration), and use two option orders, which fixes Civil. ⚠️ Correction: the second order costs only about +0.1 s per question, not twice the time as I first wrote.
3. **The 0.8B model is not usable for general questions** (its correlation with human scores is about 0). General questions need the 4B.

## Things we learned
- **Option order matters a lot for scores.** Reversing the order of rubric levels changes the "most likely level" 83–90% of the time. The expected-level answer is much more stable, which is another reason to use it.
- **"Contextual calibration"**, a published label-free bias fix, **made things worse** on our tasks. We dropped it. This is why we test before we build.
- Speed is mostly reading the input (about 1.8 ms per token on the 4B). Extra questions are cheap (about 0.1 s each).

## Compared with Jev
Not compared: we have no Jev numbers on the same data and metrics, and we may not use Jev outputs. What we can say: Jev is faster (about 0.1–0.3 s server time plus the network), cloud-only, and has no "not decided". Ours is local, private and open, gives honest "not decided", and takes about 1.3 s for a medium input.

## How to use it
```
JEVGATE_GENERAL=mlx-community/Qwen3.5-4B-MLX-8bit \
JEVGATE_T1=engine/models/t1_head_0.8b-8.npz \
.venv/bin/uvicorn engine.server:app --port 8765
```
Any Jev SDK or HTTP client works, pointed at `http://127.0.0.1:8765`.

## For the product manager
- **Acceptance:** A3–A8 met; **A1 and A2 not met** (see above). No kill criterion was triggered.
- **Suggest:** keep one order; add "few-shot calibration from the user's own examples" and a "reasoning mode" to the roadmap; update the GOAL.md status (general questions are answered now).
