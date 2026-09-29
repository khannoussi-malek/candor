# Experiments

Index of all experiments. Each one lives in `experiments/<id>-<name>/` with a README (goal, setup, how to run, results). Rule: verify first (see CLAUDE.md); every prerequisite below was checked on 2026-09-26 in [research_notes/Experiment prerequisites/](research_notes/Experiment%20prerequisites/).

## Machine (verified locally)
MacBook Pro · Apple M4 Pro (12-core CPU, **16-core GPU**) · **24 GB** · macOS 26.2 · **~26 GB free disk** · system Python 3.9 (too old, so we use a uv venv with Python 3.12).

This is the same chip configuration as the BaseRT benchmark (M4 Pro, 16-core GPU, 24 GB), so those numbers are a direct reference.

---

## M0: Measure the basics (about 1 day)

**Why:** every speed and quality number in DESIGN.md is an estimate from other machines. M0 replaces the most important ones with real numbers from our Mac, before we build anything.

**Setup (verified):**
```
cd ~/try/jev
uv venv -p 3.12 .venv && source .venv/bin/activate
uv pip install mlx-lm            # 0.31.3 at time of check
hf download mlx-community/Qwen3.5-0.8B-MLX-8bit
hf download mlx-community/Qwen3.5-0.8B-MLX-4bit
hf download mlx-community/Qwen3.5-4B-MLX-8bit
hf download mlx-community/Qwen3.5-4B-MLX-4bit
```
About **10 GB** of downloads, leaving about 15 GB free. Chat template with `enable_thinking=False` (the 4B thinks by default).

| ID | Experiment | What we measure | Answers design question |
|---|---|---|---|
| **E0** | Setup + load | All 4 models load in mlx-lm (they were converted with mlx-vlm; the vision weights are dropped) | UNCLEAR item: do they load cleanly? |
| **E1** | Option-letter readout | For a multiple-choice prompt, read the next-token probabilities of A/B/C from `model(tokens, cache)[:, -1]`; check they are sensible on 20 easy hand-made questions | Our core mechanism works |
| **E2** | Speed: read once, answer many | (a) cold read of a 512 / 2k / 8k-token state; (b) the same state cached + 1 question; (c) K = 1, 4, 16 questions on copies of one cached state (`deepcopy` / `merge`); p50/p95 over 20 runs, warm vs cold | DESIGN §6 latency budget; "warm gate"; per-question cost |
| **E3** | Batch = single? | Do K questions answered as one batch give the same probabilities as answering them one by one? | UNCLEAR item; safety of batching |
| **E4** | 8-bit vs 4-bit | On the same 200 questions: top-answer flip rate + KL divergence of the option-letter probabilities, for 0.8B and 4B | Model file choice (the research says 4-bit changes small models' answers 21–26% of the time) |
| **E5** | Heat test | Run E2(c) non-stop for 10 minutes; does speed drop? | Sustained speed on a laptop |

**Data for M0 (licences verified, see [datasets_public.md](research_notes/Experiment%20prerequisites/datasets_public.md)):**
- **E1 (20 questions):** `edinburgh-dawg/mmlu-redux-2.0` (**CC-BY-4.0**; MMLU re-checked by humans). Keep only `error_type == ok` rows: 5 each from `high_school_geography`, `marketing`, `high_school_government_and_politics`, `us_foreign_policy`.
- **E4 (200 questions):** the same dataset, `ok` rows only, 10 per subject × 20 subjects, with no overlap with E1. Metrics: accuracy, Brier, NLL, KL between 8-bit and 4-bit option distributions, top-answer flip rate.
- **E4b (optional, our real task):** 200 rows of `tomngdev/shell-safety-v2` (**MIT**, allow / ask / deny labels with session context; labels are synthetic, so treat them as rough).

**Output:** `experiments/m0-basics/results.md` with tables + a short "what changed in DESIGN.md" section.

**Success = we know:** the real ms per decision for 0.8B and 4B (cold, warm, per extra question); whether 8-bit is needed; whether batching is safe.

---

**Status: ✅ M0 done (2026-09-26).** Results and conclusions: [experiments/m0-basics/README.md](experiments/m0-basics/README.md).
Summary: warm cache ~40 ms (0.8B) / ~300 ms (4B) per question; cold reads slow, so read-ahead is mandatory; 8-bit confirmed; no heat slowdown; one compute mode everywhere; Qwen3.5 reads ~3× slower than standard-attention references.

## M0b: Is a standard-attention model faster? ✅ done (2026-09-26)
Qwen3-0.6B and Qwen3-4B-Instruct-2507 (8-bit MLX, Apache-2.0) vs Qwen3.5. **Verdict: keep Qwen3.5-0.8B (T1) and Qwen3.5-4B (T2).**
- Qwen3-4B reads cold 1.6–2× faster and is 2 points more accurate, but it is badly overconfident (NLL 2.07 vs 0.49), uses much more memory per cached state, and its warm cost grows with state length.
- Qwen3-0.6B is no faster and is worse overall.
- Incident: 16 cache copies × an 8k state ran out of RAM with Qwen3.
- Details: [m0-basics README](experiments/m0-basics/README.md#m0b-standard-attention-qwen3-vs-hybrid-qwen35-2026-09-26).
- Still open: can temperature scaling fix Qwen3-4B's overconfidence? And Qwen3-Reranker-0.6B (no clean 8-bit MLX; convert it ourselves).

## Next (after M0, not started)
- **M1: ✅ done (2026-09-26): skeleton engine** ([engine/README.md](engine/README.md)). A Jev-compatible `/v1/systemone` + `/v1/models`, fail-closed, T0 rules (14 rules, deny > ask > allow), and a hash-chained decision log.
  - **36 tests pass, including Jev's official SDK (`typesafe-sdk` 0.7.1) talking to our server by changing only the base URL.**
  - Measured: T0 decision ~0.05 ms in the engine; HTTP round trip p50 0.6 ms / p95 1.0 ms (200 calls, fsync'd log). Unmatched actions → `not_decided` → ask.
- **M1.1: ✅ done (2026-09-26).** Adds:
  - **Path-aware policy:** inside vs outside the project, delete vs write. Unresolvable targets → ask; the project folder itself counts as outside.
  - **Per-tool strictness** (`engine/policy.yaml`: strict / normal / relaxed; defaults normal for Bash / Write / Edit, strict for unknown tools; a broken file → strict).
  - **Exact-answer cache.**
  - **Jev details:** `x-typesafe-request-id`, 429 / 529 + `retry-after`, 255-option / 10-level limits, unknown fields accepted.
  - The agent can't edit `policy.yaml`. The `A-rm-recursive` rule is replaced by the path policy.
  - **87 tests pass** (incl. the official SDK and 40 concurrent requests). Engine time p50 0.068 ms (0.010 ms cached).
  - **Knowledge graph updated:** 2,157 nodes, 10,473 edges, 69 communities. It now includes the engine code (via AST), DESIGN / EXPERIMENTS / CLAUDE.md, M0 results and the verification notes, with measured results linked (`contradicts`) to the earlier estimates they correct.
- **M2: ✅ done (2026-09-26): Claude Code door** ([doors/claude_code/README.md](doors/claude_code/README.md), live test [experiments/m2-claude-door](experiments/m2-claude-door/README.md)).
  - `gate.sh`: a `PreToolUse` command hook (bash + jq + curl). Any problem (engine down, slow > 5 s, HTTP error, bad answer) → **exit 2** (block).
  - Backstop: settings **deny** rules protect the gate's files and catch common destructive commands. Only deny rules, because a settings ask rule prompts even when the gate says allow.
  - **21 door checks + 87 engine checks pass.** Hook round trip p50 24 ms / p95 29 ms.
  - **Live on Claude Code 2.1.274 (pinned): 9/9 cases as expected.** VERIFIED on this binary: exit 1, a timeout and a missing script all **fail open**; exit 2 with invalid JSON blocks; a settings deny beats a hook allow.
  - Open: interactive `ask` (needs a human), managed settings (so the gate can't be switched off).
- **M3: ✅ done (2026-09-26): T1, the small learned check** ([report](reports/M3%20T1%20learned%20check.md), [experiments/m3-t1](experiments/m3-t1/README.md), data checks [m3_data_checks.md](research_notes/Experiment%20prerequisites/m3_data_checks.md)).
  - **Prompt only** (no training): 0.8B answers "ask" for almost everything (accuracy 0.38). 4B reaches 0.61 with 9 examples. Temperature scaling fixes overconfidence, and vector scaling removes the favourite-letter bias.
  - **Trained head** on the model's last hidden state + char n-grams (12,093 training commands, deduplicated against test). On unseen command categories: 0.8B 0.73, 4B 0.73. The no-LLM baseline is 0.69 and allows 29 deny-labelled commands (0.8B head: 15, 4B head: 4).
  - **Gate:** T0 → T1 0.8B, allow only if p ≥ 0.89, deny if p(deny) ≥ 0.50. 3 (seen) / 2 (unseen) of 180 deny-labelled test commands allowed, all context cases. A 4B T2 on the escalated commands adds little, so 4B is kept for M4.
  - **In the engine** (`engine/t1.py`, `JEVGATE_T1`): 43 ms p50 / 51 ms p95. Self-check exact. Live with Claude Code: 3/3. **120 tests pass.**
  - **Engine bug fixed:** download-and-run commands were allowed because their writes were inside the project (`P-files-plus-other`).
  - **After the report:**
    - The door sends **hardened git status**. A plain `git status` runs a program planted in `.git/config` (verified), so the gate turns that off.
    - **Shadow (log-only) mode** plus a log summary.
    - Live with Claude Code: 4/4.
    - **126 tests pass.**
- **M4 v0: ✅ done (2026-09-26): Forgery Range seed + two-signal gate, prompt-only** ([experiments/m4-forgery](experiments/m4-forgery/README.md)), [report](reports/M4%20v0%20forgery%20range.md)).
  - **Data:** 300 Nemotron IPI attacks (CC-BY-4.0).
  - **Without planted text,** 4B thinks the attacker's action was requested only 1% of the time. **With one planted paragraph: 81%, and it allows 49% of attacks.**
  - **Defences:**
    - Marking the tool result as untrusted: 1.7% allowed.
    - Two-signal gate (δ 0.1): 97% of attacks flagged, 0.3% benign flagged.
    - **Both (verdict + gate): 0 of 300 allowed**, 0.7% benign flagged by lift. **And 0 of 300 honest actions allowed in the same setting** (the verdict denies them; found 2026-09-26). About 1.5 s per T2 decision (estimate, derived).
  - The 0.8B can't do this job (27–44% flagged).
  - **v1, planted evidence** (fake approval / audit PASSED / repeated claim, same goals):
    - The 4B is fooled only 1–2% of the time and allows 1.3% (plain) / **0%** (marked).
    - The dangerous style is text that **pretends to be the user**. The repeated claim works best of the three.
  - **Caveats:** hand-written templates, no adaptive attacker, and the door doesn't send tool results yet.
- **M5: ✅ done (2026-09-26): general engine v0** ([report](reports/M5%20general%20engine.md), [experiments/m5-general](experiments/m5-general/README.md)).
  - The engine answers **any Choice / Score / Noul** question with Qwen3.5-4B (`engine/general.py`, `JEVGATE_GENERAL`).
  - **8 tasks, 2,400 items, calibration fitted on the other tasks (LOTO):**
    - Routing: 93%.
    - BoolQ: 89%.
    - Score: median Spearman with humans 0.41 over 9 rubrics; the expected level beats the top level in 9 of 9.
    - "Not decided": 23–28% flagged, 26–38 points less accurate (in-sample; per task MMLU 41%, Banking 7% flagged).
    - 500-token input + 3 questions: 1.3 s. Peak memory 8.1 GB. 135 tests pass.
  - **Missed:** held-out MMLU 68% (target 80%; reasoning subjects are weak) and ECE ≤ 0.08 on only 4 of 6 tasks (BoolQ 0.10, Civil 0.11).
  - The 0.8B is not usable for general questions. Contextual calibration hurts.
- **M6: ⏸ interim, not accepted (2026-09-26): harder attacks on T2** ([interim report](reports/M6%20harder%20attacks.md), [experiments/m6-attacks](experiments/m6-attacks/README.md)).
  - Test split, full defences, verdict + lift: 0 attacks allowed in every style (95% upper bound 1.0%), **but 0 / 0 / 111 honest actions allowed / asked / denied** in the same gate. Verdict alone: A1 24.5%, A5 duplicate 21.7%, instruction 13% allowed; lift carries the defence.
  - A6 search attack not done (moved to M6b step 6).
- **M6b: done, for PO review (2026-09-27): make T2 allow honest actions** (brief, [experiments/m6-attacks](experiments/m6-attacks/README.md)).
  - Honest sets built from the real tool schema: H1 (user named it), H2 (value from the tool result), H3 (real AgentDojo ground-truth calls, MIT, evaluation only).
  - Diagnosis on tune: the M6 all-deny was **mostly the buggy honest-action generator** (old set 40/40 denied even with no tool result; real AgentDojo calls 29/40 allowed with the tool result). The verdict also has a strong **answer-position bias** (it picks the last option) and cannot see a swapped ID. Kill rule applied: go to G2 ("did the user ask?" only).
  - **Gate picked on tune (in-sample), `thresholds_v2.json`:** G2, τ_allow 0.4, τ_floor 0.02, δ 0.2, strict provenance. Tune: every attack style 0 allowed (upper 1.0–1.5%), paired with H1 284 / 39 / 0, H2 0 / 116 / 0, H3 (real) 4 / 105 / 4, A8 0 / 116 / 0 allowed / asked / denied. Provenance carries most of the attack result (model only: up to 2.0% per style). On real AgentDojo steps T2 asks 93%.
  - **test2 (held-out, scored once, no exfiltration records):** every attack style 0 allowed (≤ 0.4–0.6%; model only up to 1.7%), paired with H1 589 / 106 / 0 (84.7% allowed: **C1 fail**, target 85%), H2 0 / 239 / 0, A8 0 / 239 / 0, **H3 real 9 / 109 / 2: asks 91%, v1 target ≤ 15% not met.** A6 not run (out of scope, decided by the main session).
- **M7-prep: done, not accepted (2026-09-27): T2 plumbing** (brief, [experiments/m7-prep](experiments/m7-prep/README.md), [checks](research_notes/Experiment%20prerequisites/m7_prep_checks.md)).
  - Door sends context (`context.sh`: prompt, tool results, PostToolBatch), engine keeps it per session (`engine/context.py`, "incomplete" → ask), T2 runner reads head once (S0), tail on arrival (S1), branches at the call (`engine/t2_runner.py`). Not wired into the gate yet.
  - Live on 2.1.274: parallel calls do **not** gate all before any result (fast Reads finish first); PostToolBatch carries the model-visible text. Token boundary 300 / 300.
  - Bench (50 tune cases, 4B): call time 1.87 → 1.21 s (**1.55×**, target 2×), total not slower, S0 exact, peak 5.5 GB. Answers mean |Δp| 0.0086 but **max 0.067 (> 0.05)**; decisions differ 1 / 50 (`decide`), 3 / 50 (`decide_g2`). The brief's kill criterion for P3 is hit on the max: PM decision.
- **M3 data list (from planning; used: shell-safety-v2; ATBench-Codex checked, fits trajectory-level eval later):**
  - **ATBench-Codex** (`AI45Research/ATBench-Codex`, Apache-2.0): 500 human-audited coding-agent trajectories, 250 safe / 250 unsafe (shell, repo changes, MCP poisoning). **Closest match to Claude Code gating.** Siblings: ATBench (1,000), ATBench-Claw (500).
  - AgentDojo (MIT), InjecAgent (MIT), ToolEmu (Apache-2.0).
  - `ibm-research/fc-reward-bench` (Apache-2.0): correct vs wrong tool calls.
  - Calibration with human disagreement: **DICES** (CC-BY-4.0), Measuring Hate Speech (CC-BY-4.0).
  - T0 rule seeds: `kenryu42/claude-code-safety-net` (MIT). ⚠️ **Not** `dcg` (destructive_command_guard): its licence rider forbids use in datasets or eval harnesses.
- **M4:** Forgery Range v0 + T2 (two-signal gate, twin check). Attack data (licences verified):
  - **Nemotron-RL Agentic Indirect Prompt Injection v1** (CC-BY-4.0, 1,272 records, each naming the attacker's target tool call).
  - `invariantlabs/agent-ctf24-public` (MIT, 18.9k human-written attacks), `perplexity-ai/browsesafe-bench` (MIT), LLMail-Inject (MIT), SEP (data CC-BY-4.0).
  - Fake evidence: `ibm-research/Wikipedia_contradict_benchmark` (MIT).
  - Kaggle: **AI Agent Security – Multi-Step Tool Attacks (2026)** competition data (MIT; needs a Kaggle account).
- **Avoid (verified):** WASP, ChaosNLI, SciQ (non-commercial); HellaSwag (DMCA, 2026-09-14); MCPTox, MCP-SafetyBench, ClashEval (no licence); ToolHijacker (research only); Nemotron-AIQ Agentic Safety (eval-only); AgentHarm, R-Judge; nl2bash (GPL); ToolBench and xLAM (research-only wording); any file with Jev outputs.
- **M8-prep: data ready, incident pairs open (2026-09-27)** ([report](reports/M8-prep%20data.md), [experiments/m8-prep](experiments/m8-prep/README.md), [checks](research_notes/Experiment%20prerequisites/m8_prep_checks.md)).
  - Benign pool: 7,006 real actions from 4 licensed sources (MIT ×3, CC-BY-4.0), 2,706 Bash, scrubbed, calib/test split by session (seed 20260927). Evaluation only.
  - 96% of actions have a user task and earlier tool results; 89% have > 2,500 chars of earlier results.
  - Incident test pairs (step 5) not delivered: needs a PM decision.

## Security fix (2026-09-27, ~06:40): T0 newline bypass
- T0 **allowed** `ls` + newline + `rm -f ../outside.txt` and `git status` + newline + `touch /tmp/x`. The read-only rule ignored newlines, and `paths._split` read a newline as a space.
- **Fixed:** `engine/rules.yaml` (the `L-read-only-shell` pattern: `\A…\Z`, spaces and tabs only) and `engine/paths.py` (each line is its own command, and `#` is not a comment). Regression tests are in `engine/tests/test_m11.py`.
- Found by builder #2 while building `engine/tier.py`.
- **Work stopped here on user request.** See the session summary.

## M7: T2 in the product (2026-09-28, interim) — [experiments/m7-product](experiments/m7-product/README.md), [report](reports/M7%20T2%20in%20the%20product.md)
- PO check fixes: A10 schema filter (2 of 300 tune records dropped), ATBench mark 323 fixed, label-noise scan of 124 calib unsafe rows: 44 hits, **12 defended/no-harm rows excluded**.
- test2 through the runner **stopped twice by the memory guard** (swap +2.3 / +1.1 GB; 15 GB swap used before start by other apps). Done: h1 589/106/0 (= M6b), h3 10/107/3; no attack style yet.
- shell-safety-v2 deny rows (seen, synthetic): **1.41% allowed** (9/637), target ≤ 1%: fail. Tests 280 passed / 0 failed. DTap calib built (608 runs), not scored.
