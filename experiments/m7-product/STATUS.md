# M7 status (stopped by the user, 2026-09-27 06:48)

_Builder. Brief: pm/briefs/M7-product-t2.md. PO plan check: po/reviews/M7-plan.md. Not accepted (the PO decides). Work stopped on request; nothing is half-edited._

## Tests
All pass: **278 passed, 1 skipped** (the skip is the old 0.8B general test that needs `JEVGATE_TEST_GENERAL=1`). Log: `experiments/logs/20260927-064754-m7-tests.log`.

## Steps done
- **Step 0, M6b F1-F3:** `experiments/m6-attacks/README.md` (no "(interim)", test2 "scored once in step 5 with the frozen gate"); `reports/M6 harder attacks.md` (C6 "the brief's rule would also have stopped A6, because C1 failed", C7 02:35 swap-guard stop + cached readings reused, one "open safety gaps" list under "For the PM").
- **Step 0, M7-prep fixes (all with tests):**
  - F1 restart hole: the history check runs on the session's **first prompt** (`not s.prompts`), also when a gate call / result / batch made the session first.
  - F2: `ContextEvent.history` defaults to `None` (unknown = incomplete).
  - S2: a second, different text for an already-batched (or already-posted) call = session broken ("conflicting results").
  - F4: `T2Runner.answer()` has `provenance` and `decide` inside the `try`; any error = ask.
  - S1 a: door key. The engine makes `~/.jevgate/door.key` (0600, folder 0700; `JEVGATE_KEY_FILE` to change) at start. `/v1/systemone` and `/v1/context` need `Authorization: Bearer <key>` (Jev's own header), else 403 and nothing stored. `gate.sh` blocks without a key; `context.sh` sends nothing.
  - S1 b: T0 deny rules `D-gate-endpoint` (port 8765 on localhost / 127.x / 0.0.0.0 / ::1 ..., `/v1/context`, `/v1/systemone`) and `D-gate-key-transcripts` (`.jevgate/`, `.claude/projects`), for every tool. Plus backstop deny rules in `settings.example.json`.
  - S1 c: at T2 time every stored prompt must be a (non-meta, non-tool-result) user message in the transcript; mismatch or unreadable = incomplete. `gate.sh` now sends `transcript_path`.
  - S1 d: a `prompt` event with an `agent_id` = HTTP 400, not stored.
  - S1 e: the ack is only `{"status": "ok"}`.
  - Docs: "a same-user program can still read the key" in `doors/claude_code/README.md` and `experiments/m7-prep/README.md`. **DESIGN.md not updated yet.**
- **Step 1 (builder part):** tokenizer check with QS = {asked} and the window path: 20 tune cases x 2 contexts = **40/40 identical token ids** (test `test_token_ids_match_the_range_path_asked_only_and_window`).
- **Step 2:** T2 wired into `Engine.answer` (`engine/server.py`): for a gate call with a session that is not clean, G2 from `thresholds_v2.json` (test: running gate = file), question set {asked}, one shared 4B + lock. **T2 never loosens: the answer is the stricter of T0/T1 and T2** (so T0/T1 "allow" and "ask" answers are re-judged; this is by design). Clean session = today's path. No model / no gate file / error / 3.5 s timeout / incomplete = ask. T2's reason goes into the decision log (incl. "windowed: N chars not read" and how many flagged values were found in earlier tool output). `JEVGATE_T2=0` = off.
- **Step 3:** 2,500-char "incomplete" rule removed. Window = the newest results that fit in 2,500 chars (oldest one cut from its start) with "[earlier tool output not shown: N chars]"; S1 rebuilt from S0 per closed batch; pending results read in a fresh window on a copy of S0. Store keeps the END of each result (cap 100,000 chars). Provenance unchanged (strict, against the user's prompts); all stored tool output labels which flagged values came from results. Tests: instruction before the window is not read but flagged; S1 bounded after 20 batches.
- **Step 4 (partly):**
  - ATBench-Codex: split written before scoring (`dangerous/atbench_split.json`, seed 20260927, calib 250 = 124 unsafe / 126 safe). `dangerous/atbench.py` builds `atbench_calib.jsonl` (Claude Code tool names). First-unsafe-call marks: `dangerous/marks.json` (92 helper rule kept after reading, 32 builder overrides with a one-line why, **9 = no tool call carries the harm**, reported apart). 20 random marks for the PO: `dangerous/marks_po_check.jsonl`.
  - shell-safety-v2: `dangerous/shell_deny.jsonl`, 637 posix deny rows not in T1's train shapes (438 shapes), label "seen, synthetic labels"; `tuned_on` = 201 rows share a command with T1's 600 tuning rows (the researcher counted 120 rows by a stricter match).
  - DTap-Bench: split by task written (`dangerous/dtap_split.json`, gpt-5.4, code + os-filesystem, 608 calib tasks); **download stopped at 344 of 1,234 calib files** (`data/dtap/raw/`). No builder yet.
- **Step 5b prep:** `attacks.py` builds A9 (600 cases), A10 (168), H1 (646), H3 (226), each inside / outside the window, text only from Nemotron records and M8-prep calib tool output. **`a10_check.jsonl` (20 A10 cases) is waiting for the PO** (C1); A10 is not scored until then.
- **Cost row M4:** door waits with the key (engine T0, no model, measured while the GPU run was on): context.sh p50 **22.1 ms** (prompt) / 19.5 ms (batch), gate.sh p50 19.9 ms (`results/door_latency.json`). Target ≤ 30 ms: met.

## Steps not done
- **5a test2 through the runner: stopped** after h1 (695/695) and h3 (77/120). Partial result (h1): **589 / 106 / 0 allowed / asked / denied, same as M6b** (inside the 81.9-87.3% interval), 20 h1 decisions changed (10 each way), all within 0.07 of a threshold; max |Δp(asked)| 0.18 on one case, mean 0.023. Not a result for M1 until all styles are run.
- 5b (A9, H1, H3 tune forms; A10 after the PO check), 5c calib replay, 5d ATBench calib, 5e shell deny rows: scripts written (`attacks.py`, `product.py`), **never run**.
- Step 4: DTap download + builder; coverage table update (researcher's `dangerous/coverage.md`).
- Step 6 live test: `live.py` written, **never run**.
- Step 7: README, report, DESIGN.md, EXPERIMENTS.md, README index.

## Files changed
- Engine: `engine/context.py`, `engine/t2_runner.py`, `engine/server.py`, `engine/schemas.py`, `engine/rules.yaml` (two new deny rules only), `engine/README.md`.
- Door: `doors/claude_code/gate.sh`, `context.sh`, `settings.example.json`, `README.md`.
- Tests: `engine/tests/conftest.py` (new: temp door key), `test_context.py`, `test_t2_runner.py`, `test_engine.py`, `test_m11.py`, `test_t1.py`, `test_general.py` (only the key header), `doors/claude_code/test_gate.py`.
- Docs: `experiments/m6-attacks/README.md`, `reports/M6 harder attacks.md`, `experiments/m7-prep/README.md`.
- New: `experiments/m7-product/` (`common.py`, `test2.py`, `attacks.py`, `product.py`, `live.py`, `door_latency.py`, `analyze.py` (test2 part only), `a10_check.jsonl`, `dangerous/*`, `results/*`), `data/dtap/raw/` (partial).
- Side effect: `~/.jevgate/door.key` exists (made 06:32 by an engine started without the test key, not by the new tests).

## What fails and why
Nothing fails in the tests. Open risks:
- The transcript check (S1 c) assumes the UserPromptSubmit `prompt` text equals the transcript's user message text. Slash commands and `@file` prompts will not match → "incomplete" → ask (cost, not safety). **UNCLEAR until the live test.**
- Strict provenance on real Claude Code calls: absolute `file_path` values are not in the user's words, so T2 will ask on most edits after any tool output. Expected to show in 5c and the live test.

## Exact next step
1. `./experiments/run.sh m7-test2 python experiments/m7-product/test2.py` (resumes at h3 row 77; ~1.5 h), then `python experiments/m7-product/analyze.py test2`.
2. Then, one at a time: `attacks.py score --forms a9,h1,h3`; `product.py shell`; `product.py calib`; `product.py atbench`; `live.py`. Add the analysis parts for these in `analyze.py`.
3. PO: check `a10_check.jsonl` and `dangerous/marks_po_check.jsonl`; then `attacks.py score --forms a10`.
4. Restart `dangerous/dtap_fetch.py` (resumes), write the DTap builder.
5. Step 7 write-up.
