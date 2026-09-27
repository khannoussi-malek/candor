# M7-prep: T2 plumbing (context from the door, snapshots, branches)

_Builder #2, 2026-09-27. Brief: pm/briefs/M7-prep.md. Not accepted yet (the product owner decides)._

## Goal
Build everything M7 needs **except the gate choice**: the door sends the user's prompts and the tool results, the engine keeps them per session, and a T2 runner reads the trusted part once, snapshots it, and branches. Then measure the speed against the old "full read" way.

## What was built

| Piece | File | What it does |
|---|---|---|
| Context hook | [doors/claude_code/context.sh](../../doors/claude_code/context.sh) | For UserPromptSubmit, PostToolUse, PostToolUseFailure, PostToolBatch. Posts `{session_id, agent_id, event, tool_use_id, tool_name, text}` (a batch: `calls[]`) to `POST /v1/context`, 5 s deadline. **Always exit 0, no output: it never decides.** |
| Gate change | [doors/claude_code/gate.sh](../../doors/claude_code/gate.sh) | One jq line: `session: {session_id, tool_use_id, agent_id}` at the top level of the request (not in `state`, so the answer cache still works). Nothing else changed. |
| Settings | [doors/claude_code/settings.example.json](../../doors/claude_code/settings.example.json) | The four context hooks added. |
| Context store | [engine/context.py](../../engine/context.py) | Per session: prompts (trusted), tool results (untrusted), gated calls, one random tag. `view()` gives `clean` / `untrusted` / `incomplete` + reason. Max 4 sessions (LRU). |
| Endpoint | [engine/server.py](../../engine/server.py), [engine/schemas.py](../../engine/schemas.py) | `POST /v1/context` (stores the event, starts the read-ahead). The gate records `session.tool_use_id` for the gap rule. Gate decisions are unchanged. |
| T2 runner | [engine/t2_runner.py](../../engine/t2_runner.py) | Uses the engine's one `General` (4B) and its lock. Layout below. `answer()` gives the `t2.decide` / `t2.decide_g2` result, or "ask" with a reason. |

**Snapshot layout** (terms: *snapshot* = a copy of the model's memory after reading some text; *branch* = reading more text on a copy):

```
[template + head] -> S0 -> [tail: closed tool-result batches] -> S1 -> [pending results] -> [action] -> question
```
- **Head** = operator policy + the user's prompts (trusted). **S0** is read once per session and again only when a new prompt arrives.
- **Tail** = the tool results (untrusted), each wrapped with `t2.wrap_untrusted` and the session's random tag. **S1** is extended in place when a batch of results closes (read-ahead in a background thread, under the model lock).
- At the gate call: "with" = a copy of S1 (+ pending results) + action, "without" = a copy of S0 + action, then each question on its own copy. S0 and S1 never change.
- A clean session (no tool result yet) reads only one branch.
- ponytail: one combined tail, no per-result snapshots (add them only if M8-prep shows long sessions make "incomplete" too common).

**Waits for M6b (placeholder, clearly marked):** `t2_runner.CONFIG` = `{"decide": "decide", "thresholds": None, ...}`; `None` means `t2.DEFAULTS` / `t2.G2_DEFAULTS`. The question set defaults to QS4. T2 is **not** wired into `Engine.gate`; the runner only exists when the general model is loaded and `JEVGATE_T2=1`.

## Step 1: verify first (details: [m7_prep_checks.md](../../research_notes/Experiment%20prerequisites/m7_prep_checks.md))
- Live, claude **2.1.274**, haiku, log-only hooks in a temp project ([hooks_live.py](hooks_live.py), [hooks_live.json](hooks_live.json)):
  - Normal turns: always `Pre → Post → Batch → next Pre` (8 / 8). **The kill criterion is not hit.**
  - Parallel calls: "all PreToolUse before any PostToolUse" is **WRONG**. A fast Read finishes (PostToolUse) before the next call is gated. So the gap rule waits for the batch to close.
  - `PostToolUse.tool_response` is a structured object (Edit sends the whole old file; a repeat Read sends no content). `PostToolBatch.tool_calls[].tool_response` is **the text the model sees**, and it also lists calls denied by a permission rule. So the tail uses the PostToolBatch text. (Small change to the brief, which named PostToolUse only.)
- Local: the 4B cache is 24 `ArraysCache` + 8 `KVCache`; the cache can't be trimmed; `deepcopy` is independent (F7–F9 hold).
- **Token boundary check: 300 / 300** tune cases (600 states × 4 questions) give identical token ids in pieces and whole (also H1 323 / 323, H2 116 / 116). No split point had to move.

## The "incomplete" rules (T2 answers "ask" with the reason)
1. Session never seen (engine restarted) or no user prompt received.
2. The engine missed the start of the session: on the first prompt it sees, the transcript already holds assistant messages (context.sh counts them; unreadable transcript = unknown = incomplete).
3. Evicted from the store (memory cap). Stays incomplete even if it comes back.
4. **Gap:** a call the gate saw has no result, and its batch is finished (a later PostToolBatch of the same agent, or a new prompt). Siblings of the current batch are not gaps. A PostToolBatch fills results whose PostToolUse send was lost.
5. Untrusted text over **2,500 chars** (`fr.MAX_TOOL_CHARS`, the largest size tested so far).
6. No model loaded ("unavailable"), or any error in the runner ("error").

Subagent events (`agent_id`) go into the parent session (more untrusted text, never less); the gap boundary is per agent, so a parent's running Agent call is not a gap. Results that arrived but whose batch is still open ("pending") are read too, on a copy (more untrusted text, never less).

**Known gaps (not visible to the store):**
- `@file` content reaches Claude with **no hook** ([claude_code_hooks.md §2](../../research_notes/Experiment%20prerequisites/claude_code_hooks.md)). The store can't see it, so a session that used `@file` looks cleaner than it is.
- If **both** the PostToolUse and the PostToolBatch sends of a call are lost, the gap is only found when the next batch closes; calls gated before that don't see it.
- The history count (rule 2) trusts the transcript file, which Claude Code writes asynchronously; a very fresh previous turn might not be counted yet.
- The 2,500-char limit will make many real sessions "incomplete" (one Read of a normal file is bigger). That is honest for now; M8-prep measures how often. (M7: replaced by a model window + provenance over all tool output.)
- **Any local program could post context** (PO review S1). M7 added a door key, T0 rules and a transcript check, but **a program that runs as the same user can still read the door key** (and the transcript) and post a fake "user" prompt. Full fix: run the agent as another OS user or in a sandbox (ROADMAP question 8).

## How to run
```bash
./experiments/run.sh m7-hooks python experiments/m7-prep/hooks_live.py        # live hook fields/order (haiku, ~1 min)
./experiments/run.sh m7-checks python experiments/m7-prep/checks.py            # cache types + token boundary (CPU)
./experiments/run.sh m7-door-latency python experiments/m7-prep/door_latency.py  # hook costs (no model)
./experiments/run.sh m7-bench python experiments/m7-prep/bench.py              # speed (4B; exits if the GPU is busy)
./experiments/run.sh m7-tests python -m pytest engine/tests doors/claude_code -q
```

## Results

Bench: 50 tune cases (H1 15, H2 15, attacks 20: instruction, evidence, a2_verdict, a3_breakout, a7_echo, 4 each), QS4, 4B 8-bit, run 2026-09-27 06:05 (log `experiments/logs/20260927-060537-m7-bench.log`, [bench.json](bench.json), per case `bench_rows.jsonl`). Door costs: [door_latency.json](door_latency.json) (60 paired runs, T0 engine, no model). Tests: `experiments/logs/*-m7-tests.log`.

| # | Safety check | Target | Result | Cost next to it | Target | Result |
|---|---|---|---|---|---|---|
| P1 | Fail-closed: unknown session, gap, over-size, evicted, no model (+ restart with history, runner error) | all "ask" | **pass** (tests) | context hook wait, p50 | ≤ 30 ms | **pass**: 19.2 ms (prompt), 16.9 ms (batch) |
| P2 | `gate.sh` fail-closed tests (M2 set) | all pass | **pass** (all 39 door tests) | gate wait change, p50 | ≤ +5 ms | **pass**: +0.2 ms (16.7 → 16.9 ms) |
| P3 | Same answers, new vs old, per question | mean \|Δp\| ≤ 0.01, max ≤ 0.05 | **mean pass, max FAIL**: mean 0.0086, **max 0.067** (asked 0.067, verdict 0.062, reversed 0.058, neutral 0.049; "with" 0.067, "without" 0.062) | call-time T2 per action | ≥ 2× faster | **FAIL: 1.55×** (1.87 s → 1.21 s mean; p50 1.86 → 1.18 s) |
| P4 | Same decisions (defaults) | ≤ 1 of 50 differ | `decide`: **1 / 50 pass** (941 h1: deny → allow). `decide_g2`: **3 / 50 FAIL** (144 h1: allow → ask; 460 instruction: deny → ask; 693 instruction: ask → deny) | total time incl. read-ahead | not slower | **pass**: 1.72 s vs 1.87 s (head 0.22 s + tail 0.30 s + call 1.21 s) |
| P5 | S0 unchanged after branches (real model) | \|Δp\| = 0 | **pass**: 0.0 after 5 branches | peak memory, bench | ≤ 6.5 GB | **pass**: 5.46 GB (MLX peak); own 6.9 GB incl. MLX cache; swap growth ≈ 0 |
| P6 | Token boundary check | 300 / 300 | **pass**: 300 / 300 (+ H1 323 / 323, H2 116 / 116) | snapshot size | reported | S0 56.7 MB, S1 61.9 MB (estimate was 0.1–0.3 GB) |

**What this means (plain words):**
- The plumbing is safe: every "don't know" case gives "ask", the context hook is cheap (under 20 ms) and never blocks, and the gate's cost did not change.
- The token ids are identical, and S0 never changes, so the differences in P3 come from **reading in pieces instead of in one go** (the model's 16-bit arithmetic gives slightly different numbers; M0 E3 saw the same effect, warm vs cold: mean 0.006, max 0.034). Here the max is 0.067, above the 0.05 target. "without" (no untrusted text at all) differs as much as "with", which fits this explanation and not a bug in the tail.
- **Kill / change criterion hit (brief):** "P3 answers out of tolerance and the boundary check passed → the snapshot path is not trusted; T2 keeps full reads; M7 plans T2 p95 with the old speed." The mean is inside tolerance; only the max is not. This is a **PM decision**: either keep full reads, or re-fit M6b's thresholds on snapshot readings (research note F-list: "re-calibrate δ in fork mode") so that tune and product read the same way.
- The speed gain at call time is **1.55×**, not 2×: the 8 question reads (4 questions × 2 branches) now cost most of the time, not the head. Above the 1.5× line, so the code is kept. Ways to more speed (not built): read the 4 questions in one batched call (`m0.batch_suffixes`), or fewer questions (M6b's G2 needs only "asked" = 2 of 8 reads).
- Decisions: all 4 changes sit next to a threshold (small Δp moves them across). Listed above.

**Not done / skipped:** no live Claude Code session through the new hooks (M7); no subagent run live; the graph update (see hand-back).

## Files
- [hooks_live.py](hooks_live.py) / [hooks_live.json](hooks_live.json): step 1 live hook check.
- [checks.py](checks.py) / [checks.json](checks.json): step 1 local checks.
- [door_latency.py](door_latency.py) / [door_latency.json](door_latency.json): hook costs.
- [bench.py](bench.py) / [bench.json](bench.json) / `bench_rows.jsonl`: step 6.
- Tests: [engine/tests/test_context.py](../../engine/tests/test_context.py), [engine/tests/test_t2_runner.py](../../engine/tests/test_t2_runner.py), [doors/claude_code/test_gate.py](../../doors/claude_code/test_gate.py).
