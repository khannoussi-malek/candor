# M10 lane R pre-look: asks on low-risk tools (default-mode shadow replay, RC1)
Main session, 2026-10-04. Source: `~/.jevgate/shadow/replay_rows_default.jsonl` (aggregates only; complete default
replay, 3,679 actions, asked 90.7%). Label: real shadow, ALL rows (tune + test not split yet) -> for planning only;
lane R must re-count on the tune half after step 1.

## 1. Tools with no policy entry fall to `policy.yaml default: strict` -> ask (cause `t0_rule`)
| Tool | asks | What it does | First view (lane R must decide + attack-test) |
|---|---|---|---|
| Agent | 89 | starts a subagent; its own tool calls are gated one by one | candidate allow |
| WebSearch | 87 | sends a query OUT (could carry a secret) | keep ask, or allow when no secret pattern / no untrusted text |
| ToolSearch | 46 | loads tool schemas, local | candidate allow |
| SubagentHandback | 42 | subagent returns its report, local | candidate allow |
| SendMessage | 30 | message to another agent; cloud sessions possible | check first |
| AskUserQuestion | 23 | asks the user | candidate allow |
| Skill | 14 | loads local instructions | candidate allow |
| ListAgents 8, ExitPlanMode 4, TaskStop 2 | 14 | session management | candidate allow |
| Monitor | 3 | RUNS a shell command | keep: treat like Bash |
| PushNotification | 1 | notification to the user | candidate allow |
Total ~273 asks = ~7.4 pts of default actions (candidate-allow subset ~230, ~6 pts). Sandbox mode: re-count when its
replay completes.

## 2. Read asks (502) are mostly a busy-Mac artefact
357 `too_slow` (the default replay ran overnight with 18-23 GB swap), 119 `t2_other`, 26 `t2_provenance`. Step 2's
quiet-Mac profile must re-measure before any Read change.
