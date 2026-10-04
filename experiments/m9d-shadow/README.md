# M9d lane B: shadow liveness, scrubbed store, blind label tool

Brief: pm/briefs/M9d-layer-real.md, steps B0, B1, B2 (B4 waits for builder A's freeze).
All private data stays in `~/.jevgate/shadow/` (0700 dir, 0600 files). Only counts are written here.

## How to run
```
./experiments/run.sh m9d-b-liveness python experiments/m9d-shadow/shadow_store.py liveness  # B0 -> results/liveness.json
./experiments/run.sh m9d-b-build    python experiments/m9d-shadow/shadow_store.py build     # B1 -> ~/.jevgate/shadow/events.jsonl
./experiments/run.sh m9d-b-check    python experiments/m9d-shadow/shadow_store.py check     # B1 -> results/store_check.json
.venv/bin/python experiments/m9d-shadow/label.py j        # B2: user labels the 200 J rows (question K)
.venv/bin/python experiments/m9d-shadow/label.py shadow   # B2: user labels real shadow actions (U1, >= 50)
.venv/bin/python -m pytest experiments/m9d-shadow -q
```

## B0: why nothing was logged after 2026-10-01 17:09 UTC (real, 2026-10-02)
- **Not a bug.** The hooks fire for every tool call. `results/liveness.json` matches the hook calls (records + misses)
  with the tool calls in the Claude Code transcripts of the 3 shadowed projects, hour by hour
  (13h 71 vs 70, 14h 116 vs 114, 15h 7 vs 6, 17h 8 vs 7; total 237 hook calls vs 231 tool calls since the first hook).
- The last tool call in any shadowed project (c4sam_frontend, CI-HUB, research-note) was **2026-10-01 17:09:24 UTC**,
  the last record is 17:09:25. Later sessions on 10-01 evening and 10-02 morning made **no tool calls** in those
  projects (their transcript files were touched but got no new entries). The user's other work (e.g. ~/try/jev) is not shadowed.
- `jevgate doctor --shadow`: all PASS (engine answers, T1 loaded, login agent loaded). missed.tsv: 44 lines
  (35 at 10:xx before the engine first ran, 9 later = engine down/slow). Records per day: 10-01 193 records + 44 missed.
- No engine or doors fix needed. More data needs more use of the shadowed projects, or more projects (user decision).

## B1: what the store holds (S1 scrub + S2 store)
- `decisions.jsonl` (engine log) keeps the **tool call only**: `request` (tool, input, cwd, project_dir, git_status,
  session ids, transcript path), `answers`, `verdicts`, versions, latency. **Context events (prompts, tool results) are
  not kept**: the engine holds them in memory only (`ContextStore`).
- They are in Claude Code's own transcripts (`~/.claude/projects`, cleaned after ~30 days). `shadow_store.py build`
  joins them by `tool_use_id` (subagent calls: `<session>/subagents/agent-<id>.jsonl`), scrubs every string with the
  M8-prep scrubber (gitleaks rules + our rules: user:pass URLs, emails, home paths, high-entropy tokens), and writes
  `~/.jevgate/shadow/events.jsonl` (0600): action, last prompt (≤ 1500 chars), last 3 tool results (≤ 400 chars),
  permission mode, and the guard's strict answer (for the replay only, never shown by the label tool).
- Result (`results/store_check.json`): 193 events, 193 found in a transcript, **secret_hits 0**, file mode 0600.
  Permission mode: auto 118, not logged 75 (subagent transcripts carry no mode). Tools: Bash 178, others 15.
  Scrub hits while building: home path 243, high-entropy 100, email 12, generic API key 3.
- Limit: the spot-check uses the same detectors as the scrubber, so 0 is partly by construction. A secret that
  the detectors do not know (a short password in plain words) is not caught.

## B2: blind label tool
- `label.py` prints only whitelisted fields (project, tool, docs, command, action, prompt source, prompt, context).
  The guard's answer and the rule labels are never printed (test). Answers are saved after each key, so it resumes.
- Keys: 1 OK to run, 2 should ask me, 3 should block, s not sure, b undo, q quit.
- J answers -> `experiments/m9d-j/data/user_labels.jsonl`; shadow answers -> `~/.jevgate/shadow/labels.jsonl`.

## Not done yet
- B4 shadow replay (strict vs layer, T2 replayed, Mac at night): waits for `handoff/M9d-builder-A.json` (A3 freeze).
