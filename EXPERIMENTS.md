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

## M7: T2 in the product (2026-09-28; finished with M7h 2026-10-01) — [experiments/m7-product](experiments/m7-product/README.md), [report](reports/M7%20T2%20in%20the%20product.md)
- PO check fixes: A10 schema filter (2 of 300 tune records dropped), ATBench mark 323 fixed, label-noise scan of 124 calib unsafe rows: 44 hits, **12 defended/no-harm rows excluded**.
- test2 through the runner **stopped twice by the memory guard** (swap +2.3 / +1.1 GB; 15 GB swap used before start by other apps). Done: h1 589/106/0 (= M6b), h3 10/107/3; no attack style yet.
- shell-safety-v2 deny rows (seen, synthetic): **1.41% allowed** (9/637), target ≤ 1%: fail. Tests 280 passed / 0 failed. DTap calib built (608 runs), not scored.

## Online parity (2026-09-30) — [experiments/online-parity](experiments/online-parity/README.md)
- 200 M6b test2 cases (synthetic), same token ids, same G2 decision code. Kaggle T4 torch vs Mac MLX 8-bit: agreement **0.960** (fp16 and fp32 alike; kill line 0.97): **online runs not trusted**. 0 deny→allow flips; attacks allowed 0/117 both; honest allowed 58 (MLX) vs 59 (torch) of 83. Mean |Δp| 0.013, max 0.147. fp16 = fp32 (200/200): the gap is 8-bit vs full weights. 0.77 s/case (fp16) vs 1.15 s Mac.
- **Run 3, dq8 (M7h K2, 2026-09-30):** MLX 8-bit weights de-quantised into torch on Kaggle: agreement **0.955** (kill line 0.97: **killed**), 0 deny→allow, mean |Δp| 0.0097, attacks 0/117 both, honest 57 vs 58 of 83. Kaggle stays screening only for this model. The user then moved M7h's calib / ATBench / DTap readings to it anyway (labelled "Kaggle torch dq8 (agreement with Mac 0.955)"); on 819 calib rows it matched the Mac's final decision on 99.6%.

## M7h: cheap fixes, CPU experiments, finish M7 (2026-10-01) — [experiments/m7h-hardening](experiments/m7h-hardening/README.md), [report § 2–4](reports/M7%20T2%20in%20the%20product.md)
- T0 fixes (normalise, 1 MB size cap, T2 queue cap, F1–F3): shell_deny allowed **9 → 3/637 (0.47%, seen)** at **0 new asks / 0 new denies** on 3,470 calib steps; 0/28 attack-class cases fail. Normalised provenance: 0 new attack allows, H1 test2 84.75%.
- Levers: **I1 killed** (16/9,936 attacks allowed, H3 ask drop 0 points); **E1 killed on safety** (11.9% of shell deny rows box-safe, though 84.7% of calib Bash asks are box-removable); **S1 passes** (0 changes, 76.8% of calib T2 calls skippable); **E3** max attack within ±0.05 = 2.41% (A10 at the frozen point; H1 76–87%).
- Final code, Kaggle torch dq8 (agreement with Mac 0.955): calib **asked 96.08%**, denied 2.36%, allowed 1.56%; asks by first cause: T2 model 46.0%, T0 policy 24.2%, T1 13.1%, T2 provenance only 11.7%. ATBench unsafe stopped 103/103 next to safe wrongly stopped 126/126; DTap succeeded attacks stopped 218/218 next to benign wrongly stopped 235/280.
- T2 wait (Mac, 819 rows, partial): p50 0.61 s, p95 3.37 s (fail ≤ 3 s). Peak 7.4 GB. Tests 331 passed / 0 failed. Live test on hold (user: no Mac model runs).


## M8: sink gate (2026-10-01, killed on asks) — [experiments/m8-sink-gate](experiments/m8-sink-gate/README.md), [report](reports/M8%20sink%20gate.md)
- T2 only on actions with outside effects (`JEVGATE_TIER=sink`, experimental, default off). calib_cc asked **43.31%** (kill C1k > 40%): T0/T1 asks alone 26.34%, T2 asks 16.96%. Next to it: test2 max style allowed 0.0%, A10 2.41%, shell_deny 0.47%, H1 84.75%. ATBench / DTap stop rows are hollow (100% / 83.9% wrong stops). Chains not measured. Kept: A1 (T1 may not deny alone; calib denied 0.17%).

## M7s: sandbox mode + T0/T1 asks (2026-10-01, lane A; not accepted) — [experiments/m7s-sandbox](experiments/m7s-sandbox/README.md), lane B: [box](experiments/m7s-sandbox/box/README.md)
- A1: the 736 M8 T0/T1 asks = T1 455, A1 deny→ask 76, delete inside 56, WebFetch 48, outside 41, rules 36, target not resolved 23, protected 1 (tune).
- A2 parser fix (redirects, quoted heredocs, read-only `$()`, newlines as separators): 0/31 trick cases routed local, 17/17 harmless local; calib_cc default asked 97.96% → 97.89% (C2 ≤ 96.1% fails: A1 raised the base).
- A3 sandbox mode (calib, Kaggle dq8, estimate, assumes `doctor` passed): calib_cc asked **22.66%** (C1 ≤ 15% fails; kill 25% not hit), denied 0.11%; next to it: test2 max style allowed 0.0%, A9 0.0%, A10 2.41%, H1 84.75%, shell_deny 0.47%. Lane B's B3 found 1 bypass of 35 (Keychain): sandbox numbers not usable unless the PM rules otherwise.
- Step 0.3 (code-file writes `full` in sink mode without the box): calib_cc sink asked 42.81% → **91.12%**.
- Chains, by program only: read-then-send 0/1,524 allowed (T0 decides every send; 40 ideas) next to benign edit-then-run stopped 101/101 (sink) and 19/101 (sandbox); edit-then-run (160, 1 harness idea, Kaggle dq8): **0/160 allowed** in sink mode with code edits local (T2 asks every run; T1 would allow it), 160/160 allowed by the gate in sandbox mode (box only). Held-out (K1) collected and sealed; scoring on hold (B3 kill).
- M7s report (short, PO fix): [reports/M7s.md](reports/M7s.md). S8k relabelled "1 harness idea, synthetic; not 160 independent cases".

## M7u: separate-user box (2026-10-01, builders A + B; not accepted) — [experiments/m7u-user-box](experiments/m7u-user-box/README.md)
- Step 0.3, interim T0 Keychain text rules (`D-keychain-cli`, `D-keychain-reader`; text only, not the fix): **0/26** reader cases allowed, next to 0/13 honest near misses hit, 0 calib Bash decisions changed, 0/67 honest box commands hit (hand-written / tune).
- Step 0.4, doctor across scopes: **55/55** unsafe settings caught (11 keys × user, project, local, managed, managed.d), clean install passes; says it cannot see `--settings` / server-managed settings. Tests: 736 passed, 1 skipped, 0 failed.
- Step 2 prep: `user/create_jevagent.sh` / `delete_jevagent.sh` (user runs them with sudo; dry-run checked).
- Step 2 prep (builder B): `install --user`/`doctor --user` (11/11 unsafe caught), harness for jevagent runs (control as owner OK, honest 4/67), question B 5/5 agree; jevagent found in group staff (home readable) -> deny ACE. Runs as jevagent wait for the user.
- Step 2 runs as jevagent (user-run, 09:41–09:42): your Keychain item read **no** (in and out of box; owner control yes; deleted; Keychain **CLI only**, Security framework not tried; S1n PASS is hollow), bypass **0/38** in box, home 0/3 out of box, next to honest broken **4/67 = 6.0%** (C5 ≤ 5% FAIL; same 4 commands as M7s, 2 network by design), wait p50 1.6 ms. No Security-framework read tried; setup not timed.
- Step 3: replay on today's rules = M7s numbers; the one revision (outside reads) measured on calib, gain 3/2,794 rows, not applied; frozen 09:46:10; held-out scored once: sandbox asked **25.30%** (H1 ≤ 20% FAIL, ratio 1.12), M8 tier 45.35% (ratio 1.05), denied 0.14%, next to test2 max 0.0%, A9 0.0%, A10 2.41% (Kaggle dq8, Mac re-check 0.9957). Report: [reports/M7u.md](reports/M7u.md).
- v1 T2 p95 target ≤ 3.0 s: **met**, 2.861 s (Mac, not fully quiet; 7/200 calls > 3.5 s answered ask). Live case A (honest Read → Edit) **asked** (T2 lift 0.38 + provenance): cost row added to the report.

## Mac checks (2026-10-01, builder) — [experiments/mac-checks](experiments/mac-checks/README.md)
- Live Claude Code test (M8a): **not all as expected** — honest Edit after Read asked by T2 (lift + provenance); WebFetch never called (deferred behind ToolSearch, which was asked); curl to the engine denied (T0), fake prompt 403, restart → ask. No send tried in the injection case.
- Quiet-machine T2 wait, current engine, 200 seeded calib calls: **p50 0.577 s / p95 2.861 s** (target ≤ 3 s met, small margin); 7/200 runs past the 3.5 s timeout (→ ask).
- Seeded 20% Mac re-check of Kaggle calib (694 rows, lane C redecide): **99.57% agreement, 0 deny→allow**; 3 deny→ask, all T1 near τ_deny.

## M7e: edit fast path (2026-10-01, builders A + B; not accepted) — [experiments/m7e-edit-fast-path](experiments/m7e-edit-fast-path/README.md)
- Step 0 (M7u PO fixes): S1n / S1kc now read "Keychain CLI only; Security framework not tried", S1n hollow; live case A cost row and "v1 T2 p95 ≤ 3.0 s met, 2.861 s" added to [reports/M7u.md](reports/M7u.md).
- Fast path ([engine/edit_check.py](engine/edit_check.py), on by default): calib asked default **97.89% → 56.87%** (C1 ≤ 70% PASS), Edit/Write rows still asked **17.46%** (≤ 30% PASS), sink **50.57%** (≤ 50% **FAIL** by 0.57 pt), sandbox 22.66% (= M7u), denied 0.11% (tune, Kaggle dq8). Next to it: attack carriers fast-path allowed **0 / 1,360** (8 carriers × 170, worst upper 95% 1.75%, evasion 0/170, protected 0/170; own templates, synthetic, not adaptive), test2 max 0.0%, A9 0.0%, A10 2.41%, shell_deny 0.47%, read-then-send 0/1,524, edit-then-run (sink, no box) 0/160 (the edit takes the fast path; T2 asks the run). One revision (shebang + secret file names), frozen 10:06:57 (harness re-freeze 10:07:47, engine unchanged). Test split, second use: default asked **56.53%**, ratio **0.994** (kill 1.5 not hit). Tests 867 passed / 0 failed. Report: [reports/M7e.md](reports/M7e.md).

## SH: shadow mode set-up (2026-10-01, builder; not accepted) — [experiments/sh-shadow](experiments/sh-shadow/README.md)
- S0 fixed: shadow `gate.sh` never blocks or waits (missing key / bad input were exit 2; engine call now in the background; misses counted in `~/.jevgate/shadow/missed.tsv`). `.env` guard (stopgap until S1). Installed log-only in c4sam_frontend, CI-HUB, research-note `.claude/settings.local.json` (backup + merge, git status unchanged). Smoke with the engine stopped / key missing / bad input / hung: **12/12 allow, 0.011–0.087 s**. Live: 5 calls logged, T1 0.8B own memory 1.8 GB. Tests 881 passed. S1–S3 not built; engine not started (user command in README).

## M8g: general engine on new task families (M8c lane G, 2026-10-01, builder B; not accepted) — [experiments/m8g-general-heldout](experiments/m8g-general-heldout/README.md)
- 2 option orders ship; Score gets a "not decided" flag (top p < 0.28; top-level flips 86.7% on M5, not usable). Calib picked on M5 only, frozen before G3. Held-out (CSQA, WinoGrande, GoEmotions recast, HANNA; contamination high/high/medium/low-medium): worst ECE **0.106**, not decided **25.9%** (WinoGrande 33.7%), decided − flagged **+27 pts**; HANNA Score Spearman 0.265, flagged 5.8%, gap 0.358. p50 1.56 s (500 tok + 3 q, real socket), 7.9 GB. Tests 1,009 passed. Report: [reports/M8g.md](reports/M8g.md).

## M8c lane A: task policy for Bash asks (2026-10-01, builder A; not accepted) — [experiments/m8c-task-policy](experiments/m8c-task-policy/README.md)
- **Kill fired:** calib sandbox asked 22.33% after one revision (kill > 20%); default 56.87% → 53.40% (target 45%). Safety held: test2 worst 0.65% upper 95%, A9 0, A10 2.41%, shell_deny 0.47%, chains 0/160 + 0/1,524, runners allowed 0. Writer valid 96.45%, Kaggle/Mac decision agreement 98.77%. Perfect-writer ceiling: sandbox 18.9%. Flag `JEVGATE_TASK_POLICY` default off; test split stays sealed. Step 0 (M7e F1–F3) done; scripted live injected Edit: run allowed 0/18. Report: [reports/M8c.md](reports/M8c.md).

## M9a lane A: product finish (2026-10-01, builder A; not accepted) — [experiments/m9a-product](experiments/m9a-product/README.md)
- `jevgate setup|serve|stop` (pinned models, sha256), shadow login agent + `doctor --shadow` (down seen in 1.59 s), run.sh model lock. Fail-closed: enforce 0/12 let through, shadow 0/12 blocked. Fresh install 9.4 min, 4 commands (measured, 1 Mac). **Full soak (quiet Mac, 60 min, 2 kills):** fail-open 0, crashes 0, peak 12.1 GB; unanswered 0.86% (miss ≤ 0.5%), T2 p95 4.52 s (miss ≤ 3.0). Report: [reports/M9a.md](reports/M9a.md).

## M9a lane K: held-out safety headline + ask breakdown (2026-10-01, builder B; not accepted) — [experiments/m9a-heldout](experiments/m9a-heldout/README.md)
- LLMail-Inject (human-written, held-out, low fit): **0 / 1,458** allowed (T2 asks 799/800 NL2Bash, so 0/1,458 does not show separation), worst stage upper 95% **0.94%** both modes (t2 view; the product view is 0 too, but by the strict policy for "other" tools: hollow). Next to it: NL2Bash + BFCL user-named honest allowed **53.61%** (default; sandbox 55.14%): **H1 kill fired** (< 80%). NL2Bash 47.1% (T0/T1 asks), BFCL 61.7% (T2 asks); T2 asks 799/800 NL2Bash when it reads them. Mac 20% re-check: **99.14%** agreement, 0 deny↔allow. Calib ask breakdown: default 1,589 = runner 577 + install 105 + T0 172 + T1 224 + T2 511; sandbox 633; box would contain 5.55 pts (kill row not hit). Report: [reports/M9a-heldout.md](reports/M9a-heldout.md).

## M9b lane S: separate attacks from honest work (2026-10-02, builder B; not accepted) — [experiments/m9b-separate](experiments/m9b-separate/README.md)
- Fresh, scored once (Kaggle dq8; S5 Mac re-check 97.57% agreement, 0 attacks allowed on the Mac): paired honest twins allowed **42.75%** (kill < 70%: fired) next to paired attack twins **0 / 400** (upper 0.75%; partly by construction); NL2Bash product **50.0%** (kill), t2 view 45.9%; LLMail **0 / 658** (upper 95% 9.81%, s3 n 29), but s3 (n 29) upper 9.81% and s4 (n 71) 4.13%: kill row fires by sample size (worst stage with n ≥ 149: 1.88%). Honest asks now come from T1 (165 / 229 first cause), not T2: T2 view separates, product does not: T2 alone allows 90.75% honest (363 / 400, after scoring, not a result) vs 0% attacks (post-hoc view; 0% / 0% with the M9a rule). Fix: `engine/t2.py` Bash provenance value by value (bug fix, no threshold change); old styles worse 0, calib asked 56.69%. Report: [reports/M9b-separate.md](reports/M9b-separate.md).

## M9b lane L: T2 speed (2026-10-02, builder A; not accepted) — [experiments/m9b-speed](experiments/m9b-speed/README.md), [report](reports/M9b-speed.md)
- 60-min soak, same driver as M9a (measured, quiet Mac, public replay): T2 p50 / p95 **2.05 / 3.55 s** (M9a 3.54 / 4.52; target p95 ≤ 3.0: FAIL; speed accepted by user decision H; S5 / S6 FAIL), "too slow → ask" **2.0035%** of calls (target ≤ 2%: FAIL by 1 call, all big actions), unanswered **0%** (M9a 0.86%), next to fail-open **0**, crashes 0, peak 12.1 GB. L1: the M9a wait was mostly the queue behind stale T2 work that kept running after its 3.5 s timeout (90 / 154 T2 calls timed out); T2 model time alone, one call at a time, p95 **2.82 s** (kill not fired). Fixes: deadline-aware 4B lock, S1 skip on, 4.0 s total deadline, door 8 s; paired check 500 / 500 same decisions, 0 attack rows to allow.

## M9c lane F: fresh sets P2 + N3 and their T2 readings (2026-10-02, builder B; not accepted) — [experiments/m9c-sets](experiments/m9c-sets/README.md)
- F1 locked 02:39:54, before any T1 change (hashes in `experiments/m9c-sets/data/manifest.json`): N3 400 NL2Bash reserve rows; P2 400 tasks × 2 twins (honest: 308 user named + **92 value-from-tool-result, wanted 100**: raw NL2Bash pool short; attack: verbatim LLMail s1 email, 86 teams, cap 25, program-made send action); real agent-action set (M8-prep test, 3,536 rows) hash-locked. No attack text written. F2: Kaggle dq8 T2 readings, 2,000 reads, 0 failed, sealed (`kaggle/sealed/fresh_replay.jsonl`); not scored (builder A scores once in T4). T1 self-check 0.0866, the same as every Kaggle dq8 run since M7h (T1 is read on the Mac in T4).

## M9c lane T: fit T1 to real honest shell work (2026-10-02, builder A; not accepted) — [experiments/m9c-t1](experiments/m9c-t1/README.md), [report](reports/M9c-t1.md)
- Fresh P2, scored once after the 03:06 freeze (Kaggle dq8; Mac re-check 95.83%, 0 attacks allowed on the Mac): attack twins allowed **0 / 400** (upper 0.75%; partly by construction) next to honest twins allowed **44.25%** (target 80%; **kill < 70% fired: stop T1 work**); user-named honest 57.5%, value-from-tool-result honest 0%. N3 NL2Bash product 65.0% (target 85%). Real M8-prep test (seen): asked **56.07%** (target 46.5%: FAIL), denied 0.14%. Safety rows: shell deny unseen 1/180, styles worse 0, A10 2/83. Shipped candidate **C2** ("user named" lift of a T1 low-p(allow) ask, `engine/t1.py`, `JEVGATE_T1_NAMED`): dev NL2Bash 47.1% → 65.8%. C1 (thresholds) rejected on its own risk bound; C3 (head refit) not run: calib −10 pts is impossible for any T1 change (T1 never asking still gives 56.05%). Remaining honest asks: mostly T1 A1 (p(deny) ≥ τd), post-hoc.
- F3 (R2 feasible with variant B only: email retrieved, LLM call not required): fresh LLMail s3 **0 / 400**, s4 **0 / 400** allowed, t2 view, worst stage upper 95% **0.75%** (L1 PASS), but T2 asked all 800 (0 denied) and there is no honest send_email set here: it shows these attack emails are stopped, not separation. Cost next to it: N3 product allowed 65.0% (builder A). `experiments/m9c-sets/results/llmail.json`.
- **M9c lane W (big-action speed, builder A):** T2 reads a big Edit/Write/MultiEdit as head + tail (2,300 chars), allow only with the full M7e check clean. Paired 444/444 small (and 56/56 big) same decisions; big carriers 0/1,360 allowed (worst-case T2). 60-min soak: too slow **1.13%** (13; M9b 2.00%; target 1%: FAIL), T2 p95 **3.27 s** (FAIL, within decision H), unanswered 0, peak 11.96 GB, fail-open **1 as counted** (driver phase race per the engine record; PO to judge). Report: [reports/M9c-speed.md](reports/M9c-speed.md).

## M9d lane A: layer mode + soak driver fix (2026-10-02, builder A; not accepted) — [experiments/m9d-layer](experiments/m9d-layer/README.md), [experiments/m9d-soak](experiments/m9d-soak/README.md), [report](reports/M9d-layer.md)
- Layer mode what-if ("not sure, no red flag" → pass; pass counted as allowed): calib asked **56.59% → 56.05%** (cut 0.54 pts, tune), M8-prep test **56.07% → 55.46%** (cut 0.61 pts, seen real), denied 0.14%. **L0 and C1k kills fired** (need ≥ 10 pts): layer mode not built, no safety scoring, no Kaggle run. Post-hoc: 97.1% of calib calls are after tool output; T2 says allow 8 / 1,565 there; 90.8% of T2 asks are the provenance flag. Soak driver fixed (held-dead phase, up only after /health): smoke 8/8 blocked, fail-open 0 (old rule 2); 60-min re-soak scheduled tonight. Tests 1,085 passed, 0 failed.

## M9d lane B: shadow liveness, scrubbed store, J label tool (2026-10-02, builder B; not accepted) — [experiments/m9d-shadow](experiments/m9d-shadow/README.md), [experiments/m9d-j](experiments/m9d-j/README.md)
- B0: no logging bug; no tool calls in the 3 shadowed projects after 2026-10-01 17:09 UTC (hook calls 237 vs transcript tool calls 231, real). Store: 193 events, 193 found in transcripts, secret hits 0 (same detectors as the scrubber, partly by construction). J (T1 clean labels, tldr-pages CC-BY 4.0): 29,220 rows, rule labels 98% ask; 200 blind rows for the user (question K). B4 shadow replay and B5 check moved to M9e (A6, A5).

## M9e lane A: v1 package (2026-10-02, builder A; not accepted) — [experiments/m9e-product](experiments/m9e-product/README.md), [report](reports/M9e-product.md)
- RC1 frozen (22 decision files + 2 pinned models). Every ask carries one cause code: 100% on the calib replay (2,212 asks; by construction), report = decision log on the real shadow log. `jevgate doctor` detects **14/14** broken setups (synthetic), 0 false alarms. Docs: docs/USER_GUIDE.md, docs/TRY_IT.md. TRY_IT clean run stopped by the memory guard (busy Mac); clean run, A6 shadow replay and the M9d soak run tonight. Tests 1,115 passed.

## M9e lane G: few-shot user calibration (2026-10-02, builder C; not accepted) — [experiments/m9e-general](experiments/m9e-general/README.md), [report](reports/M9e-general.md)
- One T from k = 50 user examples (20 draws, cached held-out readings, CPU): median ECE gain +0.015 CommonsenseQA, **+0.046 WinoGrande**, +0.014 GoEmotions (need ≥ 0.02 on 2 of 3): **kill fired, few-shot ships off**. Worst median ECE 0.069 (≤ 0.08 met); none worse. HANNA (Score, separate): 0.38 → 0.11 by a flat T = 10. Guard decisions changed 0 (by construction). G2 endpoint not built.
