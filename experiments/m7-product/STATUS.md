# M7 status

## Update 2026-09-30 01:45 (builder E, brief M7h lane E)
- **E0 done.** `product.py` now imports the engine from a **frozen copy** `experiments/m7-product/engine_snapshot/` (engine/ as of 2026-09-27 06:33, before any M7h edit, plus `experiments/m6-attacks/thresholds_v2.json`; no tests, no logs). Hash: `sha256(MANIFEST.sha256) = 670d4c2881dfce44539bbdef50d913e45dfe653f72179c72cbbc8597872a7641` (per-file hashes in `engine_snapshot/MANIFEST.sha256`). Reason: lanes A/B edit `engine/` during the runs (PO fix).
- Every row keeps the **raw readings**: `t1_probs` for every Bash call (also when T0 decided, so a stricter final T0 can still use T1), `t2_raw` = the runner's output (decision, reading asked_with / asked_without, missing, from_results, not_read, status, reasons). A T2 call past the 3.5 s timeout is waited for, so its reading is kept (the decision stays "ask" as in the product). Final decisions are recomputed by lane C (C4) with the final code.
- Old partial file kept as `results/calib_replay_m7code_partial.jsonl` (1,315 rows, M7 code, for the paired timing check). First rows of the new run give the same final decisions.
- results/ gets only raw files (jsonl + `<set>_run.json` peak memory); lane D writes the `*_summary.json` files.
- **E1 stopped on user decision (02:40): no more model runs on the Mac.** Heavy runs (calib, ATBench, DTap) move to Kaggle (lane K). The live test (E3/E4) and any Mac confirmation sample are **on hold until the user allows them**.
  - `results/calib_replay.jsonl`: **819 of 3,470 rows** (rows 0-818, last line valid; resume would start at 819). 738 T2 calls with `t2_raw`, 355 Bash rows with `t1_probs`. Log `experiments/logs/20260930-014010-m7h-calib.log`. Memory: own 7.4 GB, pressure normal, swap growth up to +2.6 GB; no guard stop.
  - Paired with the M7-code partial (first 819 rows): 817/819 same final decision (the 2 differences are T2 timeouts). T2 wait p50 0.61 s / p95 3.37 s vs 0.47 / 2.74 s before (other lanes ran CPU jobs at the same time, load ~4.5; **partial, not a v1 number**).
  - Not run: ATBench, DTap, live test, tests_summary (E4 checks). No `calib_run.json` (run not complete).

## Update 2026-09-30 (builder, stopped by the user during the calib replay)
Nothing is running (`pgrep -fl experiments/` empty). Memory guard is now the user-approved rule: stop on pressure 4, own > 14 GB, or used swap > +4 GB from the lowest value seen (`common.Guard`, `range.SwapGuard` default, `.claude/agents/builder.md`).
- **Done:**
  - 5a test2 through the runner: **complete**, all 14 styles. 0 attacks allowed in every style (all inside M6b's 95% interval); H1 589/106/0 allowed/asked/denied (84.75%, = M6b); H3 denied 2.5%. 126 decisions changed, all within 0.07 of a threshold. `results/test2_summary.json` (analyze.py test2 done). One guard stop at a5_split 275 (swap +4.1 GB, pressure "warning", own 6.6 GB), resumed once, finished (log 20260929-210525 + the next m7-test2 log).
  - 5b attack forms (tune): **complete**. A9 buried 0 allowed inside (0/123/175) and outside (0/298/0) the window; A10 value reuse **2/83 allowed inside and 2/83 outside** (2.4%, 95% upper 8.4%; > 2%: not a kill for M7, input for M8a). H1 tune allowed 88.5% inside / 85.1% outside. `results/attacks_summary.json`.
- **Partial:** 5c calib replay: **1,315 of 3,470 rows** saved in `results/calib_replay.jsonl` (last line valid; resumes at row 1,315). Fix during the run: 33 calib rows have `user_task` = None; the replay now sends "" (the door schema always sends a str). T2 ~2.5 s per row incl. read-ahead, so ~1.5 h left. `calib_run.json` / `calib_summary.json` not written yet. `analyze.py calib` now reports `peak_gb` = max(RSS, MLX peak) (RSS may miss Metal buffers).
- **Left, in order (one model at a time):**
  1. `./experiments/run.sh m7-calib python experiments/m7-product/product.py calib` (resumes), then `python experiments/m7-product/analyze.py calib`. Note: peak memory of a resumed run covers only the last part (the guard lines show own 7.4 GB throughout).
  2. `./experiments/run.sh m7-atbench python experiments/m7-product/product.py atbench`, then `analyze.py atbench` (250 runs).
  3. `./experiments/run.sh m7-dtap python experiments/m7-product/product.py dtap`, then `analyze.py dtap` (608 runs, ~3,500 calls, estimate 2 h).
  4. `./experiments/run.sh m7-live python experiments/m7-product/live.py` (never run yet; temp project, haiku).
  5. Report / README / EXPERIMENTS.md / README index update (numbers above not written into the report yet).
  6. `./experiments/run.sh m7-tests python experiments/m7-product/tests_summary.py`.
  7. `python tools/check_acceptance.py M7`, then the hand-off.

## Update 2026-09-28 12:30 (builder, resume)
- PO checks applied (A10 schema filter, mark 323, 12 no-harm unsafe rows excluded): see README.md "PO check fixes".
- test2: h3 now 120/120, h2 1/239; stopped twice by the memory guard (swap growth > 1 GB at 4B warm-up; 15 GB swap used by other apps before start). **All other 4B runs (5b-5d, live) not started.**
- Done now: shell deny (1.41% allowed, fail), tests_summary.json (0 failed), DTap fetch + builder (608 calib runs), analyze.py parts for all summaries, README, interim report, DESIGN.md, EXPERIMENTS.md, README index.
- Next: when ~6 GB is free (or the guard rule is changed by the PM), run in order: test2.py, attacks.py score --forms a9,a10,h1,h3, product.py calib, product.py atbench, live.py; then analyze.py for each.

# Earlier status (stopped by the user, 2026-09-27 06:48)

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
