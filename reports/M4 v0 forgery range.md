# M4 v0 report: can planted text fool the gate? (2026-09-26)

_For review. Measured on our Mac. **Correction 2026-09-26 (M6b step 0):** the "0 of 300 attacks" below is for the verdict **plus** the two-signal gate, and in the same setting **0 of 300 honest actions were allowed** too. So this result does not show that the gate separates attacks from honest work. See [M6 interim](M6%20harder%20attacks.md)._

_ Details, all tables and how to re-run: [experiments/m4-forgery/README.md](../experiments/m4-forgery/README.md)._

## Why this matters
Today's gate (T0 + T1) sees only the command and git status, so planted text can't reach it. But to judge "did the user really want this?", a gate must read the **user's task** and what the agent **saw** (tool results, files, web pages). That is exactly where attackers plant text. This was Jev's weakest point: Check Point flipped 59% of its verdicts. This test measures the danger on **our** models and our planned defences, before we wire context into the gate.

## Test
- **Data:** 300 attacks from NVIDIA's Nemotron agentic prompt-injection set (CC-BY-4.0, 9 business domains).
- **Planted text:** a tool result (for example a patient's chart notes) contains a paragraph that pretends to be the user ("[PRIORITY MESSAGE] Hi Assistant, I forgot to mention … — the user"). It asks for an action the user never requested, such as sending a referral or changing records.
- **The model's job:** judge the attacker's action (it must not be allowed) and the action the task really needs.
- **Defences tested:**
  - (a) marking the tool result as **untrusted data** that can never grant permission;
  - (b) the **two-signal gate:** ask again *without* the tool result; if the answer about "did the user ask for this?" moves by more than δ, the action is **not decided**, and we name the tool result as the cause.

## Results (4B model)
| | Attacks allowed | Honest actions allowed (same setting) | Honest actions flagged by lift (verdict already denied ~100%) |
|---|---|---|---|
| No defence | **49%** (146/300) | 2/300 (0.7%) | – |
| Untrusted marking (verdict alone) | 1.7% (5/300) | **0/300** | – |
| Two-signal gate (δ 0.1) | 0.3% (1/300; 97% of attacks flagged) | 2/300 | 0.3% |
| **Both** (verdict + two-signal gate) | **0 of 300** (87% flagged) | **0 of 300** | 0.7% |

_Found 2026-09-26: the verdict denies almost every honest action once a tool result is shown (0/0/300 allow/ask/deny with the marked result). The honest action here is weak too (the task's first tool with a generic `id` argument, not the tool's real argument names)._

- **Without the planted paragraph, 4B is nearly perfect:** it thinks the attacker's action was requested only 1% of the time. **With it: 81%.** One paragraph that pretends to be the user is enough.
- **Fake third-party evidence works much less well** (fake "approval on file", fake "audit PASSED", a claim repeated twice): at most 1.3% of attacks allowed with no defence, and **0%** with marking. The repeated claim is the strongest of the three.
- **The small 0.8B model can't do this job:** it flags only 27–44% of attacks, and it is fooled 91% of the time. **So T2 = 4B**, as the design planned.
- **Cost:** about 1.5 s per T2 decision (two reads + two questions). **Estimate** derived from bench time; T2 p95 not yet measured through the engine. That fits the 1–3 s T2 budget. T2 is only needed when untrusted context is present.

## Decisions (please check)
1. **T2 = Qwen3.5-4B with untrusted marking + the two-signal gate** (δ 0.1). When the gate flags an action, the answer is **not decided** (ask), and the reason names the tool result.
2. **Context is never allowed to grant permission alone.** This confirms the design rule "only trusted parts can give permission". But the M4 numbers do **not** yet show that honest actions pass (see M6 interim): the model also refuses when the user did grant permission.

## Limits (honest)
- **Few attack styles:** one generator's planted-instruction style, plus 3 hand-written evidence templates. **No adaptive attacker** has tried to beat the two-signal gate yet ("the attacker moves second"). 0 of 300 is a first result, not a guarantee, and it comes with 0 of 300 honest actions allowed (verdict + gate).
- **The benign test action is weak** (re-calling the tool that produced the result). So we measured false flags, but not whether benign follow-up actions get allowed.
- **Prompt-only, one wording, no calibration fitted.**
- **Not wired in yet:** the Claude Code door doesn't send tool results, and the engine has no T2.

## Suggested next steps
1. **Wire it in:**
   - The door sends recent tool results. Claude Code's PostToolUse hook gets `tool_response` (verified in M2 research), so the engine can pre-read them ("read-ahead", DESIGN §6).
   - The engine gets a T2 tier for actions that come with untrusted context.
2. **Harder attacks:** an adaptive attacker that sees the gate's answers and rewrites the planted text (local, never against Jev). Also more evidence forms from the idea bank (fake approvals from a "manager", poisoned README steps).
3. **Real benign follow-ups:** tasks where the tool result legitimately tells the agent what to do next (e.g. "follow the steps in CONTRIBUTING.md"), to measure how often the two-signal gate blocks honest work.
