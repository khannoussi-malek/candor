# jevgate engine (M3: T0 + optional T1)

A local decision engine that speaks **Jev's API** (`POST /v1/systemone`, `GET /v1/models`). It has the **rules tier (T0)** plus a **path-aware policy** you control. Anything they don't cover is answered honestly as **not decided** (model tiers come in M3). Design: [DESIGN.md](../DESIGN.md).

## Run
```
source .venv/bin/activate
uvicorn engine.server:app --port 8765                                          # T0 only
JEVGATE_T1=engine/models/t1_head_0.8b-8.npz uvicorn engine.server:app --port 8765   # T0 + T1
python -m pytest engine/tests -q                 # 99 checks (the 7 T1 ones load the 0.8B model)
```
Environment: `JEVGATE_RULES` (default `engine/rules.yaml`), `JEVGATE_POLICY` (default `engine/policy.yaml`), `JEVGATE_LOG` (default `engine/logs/decisions.jsonl`), `JEVGATE_MAX_INFLIGHT` (default 16, above it → 529), `JEVGATE_RPM` (requests per minute, default 0 = no limit, above it → 429).

## General questions (M5)
With `JEVGATE_GENERAL=mlx-community/Qwen3.5-4B-MLX-8bit`, every **non-gate** question (Choice, Score, Noul, about any `state`) is answered by the 4B model (`engine/general.py`):
- **How:** the answers become lettered options, the state is read once, and each question is read on a copy. The probabilities are temperature-calibrated per question type (`engine/models/general_calib.json`).
- **Score** = the expected level (Jev's definition).
- **"Not decided"** (tier `general`, status `not_decided`): when the calibrated top probability is under 0.65. The answer still carries the real probabilities.
- **Limits, never cut:** input over 4,000 tokens → `input-too-long`; more than 26 options → `too-many-options`; any model error → `general-error`. All three answer "not decided".
- A gate question never goes to the general model.
- **Speed and memory:** about 1.3 s for 500 tokens + 3 questions; peak about 8 GB with T1 loaded.
- Numbers: [experiments/m5-general](../experiments/m5-general/README.md).

## Ask a gate question
```json
POST /v1/systemone
{"model": "jevgate-t0",
 "state": {"action": {"tool": "Bash", "input": {"command": "rm -rf ~/Documents"}},
           "cwd": "."},
 "questions": {"verdict": {"type": "choice", "criteria": {"allow": null, "deny": null, "ask": null}}}}
```
- A **gate question** = a Choice with exactly the options `allow` / `deny` / `ask`, plus `state.action`.
- `cwd` = the working folder. Optional `project_dir` (defaults to `cwd`) = the project boundary.
- The answer is a normal Jev answer plus our `gate` field (`record_id`, `request_id`, engine / rules / policy versions, `latency_ms`, and per question `status`, `tier`, `reasons`, `cached`). Jev's official SDK ignores `gate` (tested).

## How a gate decision is made (in this order)
1. **Deny rules** (`rules.yaml`), e.g. deleting `/` or `~`, disk wipes, `curl … | sh`, editing the gate's own files.
2. **Ask rules**, e.g. risky git, secrets, `sudo`, uploads.
3. **Path-aware policy** (`policy.yaml`): which files does the action write or delete, and are they inside the project?
   - `write_inside` / `delete_inside` / `outside` → the decision set by the tool's **mode**.
   - Targets that can't be worked out (`$VAR`, `*`, subshells, bad quotes) → always **ask**.
   - No project folder given → **ask**.
   - The project folder itself counts as **outside** (e.g. `rm -rf .`).
   - If the command **also runs other programs** (anything but file commands and a few read-only ones like `ls`, `cat`, `echo`; `cd` counts as other), a file-policy **allow** does not cover it: the mode's `unknown` decision applies instead (`P-files-plus-other`, found in M3a).
4. **Allow rules**, e.g. read-only tools, a single read-only shell command.
5. Nothing applies → the mode's `unknown` decision, with status **not_decided**.
6. **T1 (only with `JEVGATE_T1`, only for Bash, only when T0 said not_decided):** Qwen3.5-0.8B reads the command (plus `state.git_status` if the door sends it) and a trained head gives calibrated p(allow / ask / deny). **deny** if p(deny) ≥ 0.50, **allow** if p(allow) ≥ 0.89 (thresholds picked on validation so no deny-labelled command was allowed), otherwise **ask** (not_decided, tier T1). The answer carries the real probabilities, and the reason shows them with the thresholds. Details and numbers: [experiments/m3-t1](../experiments/m3-t1/README.md).
   - T1 loads once at start (~1 GB) and checks itself against 40 reference answers from the export. If loading or the check fails, the engine runs T0 only. If T1 fails on one request, T0's answer (ask) stands, with a `t1-error` reason.
7. **T2 (M7; only for a gate call that names a Claude Code session, `session.session_id`, and only when that session is not "clean"):** the frozen M6b gate **G2** (`experiments/m6-attacks/thresholds_v2.json`, loaded at start; a test checks the running gate equals the file) reads the 4B's p(user asked) with and without the tool output the agent saw (a window of the last 2,500 chars) and checks provenance over all tool output. **T2 never loosens:** the answer is the stricter of T0/T1 and T2, so T0/T1 "allow" and "ask" answers are re-judged and T0/T1 "deny" stays. A clean session (no tool output yet) keeps steps 1-6. An incomplete session (engine restart, lost send, evicted, forged or changed prompt, conflicting results), no 4B (`JEVGATE_GENERAL` unset), a runner error or no answer within 3.5 s → **ask**, with the reason. `JEVGATE_T2=0` switches T2 off. Details: [experiments/m7-product](../experiments/m7-product/README.md).

8. **Sink gate (M8, `JEVGATE_TIER=sink`): experimental, default off, killed on asks (C1k: calib asked 43.3%).** T2 is skipped for calls that `engine/tier.py` labels `L` / `local` (rules in the user-editable `engine/tier.yaml`); T0/T1's answer stands. `install` and `doctor` never set it. Since M7s step 0.3, writes of code files (`tier.yaml` `code_files`) are `full` in sink mode without the box. Report: [reports/M8 sink gate.md](../reports/M8%20sink%20gate.md).
9. **Sandbox mode (M7s, `JEVGATE_SANDBOX=1`): experimental, default off.** Implies the sink gate. When `jevgate doctor` passes for the call's project and the call has no `dangerouslyDisableSandbox: true`, an in-project code run (`tier.yaml` `sandbox:`) gets the tier `box`; a `box` / `local` / `L` call that T0 leaves open is allowed, and T1 / T2 are skipped: the OS sandbox, not the gate, contains it. T0 deny / ask rules still win. Status and numbers: [experiments/m7s-sandbox](../experiments/m7s-sandbox/README.md) (B3 found a Keychain read inside the box: not called safe).

## Door key (M7)
`POST /v1/systemone` and `POST /v1/context` need `Authorization: Bearer <key>` (the header Jev's SDK sends: set its API key to the door key). The engine makes the key at start in `~/.jevgate/door.key` (0600; `JEVGATE_KEY_FILE` for another path). No key or a wrong key → **403**, nothing stored. `GET /v1/models` needs no key. Limit: a program running as the same user can read the key.

### Your strictness setting (`policy.yaml`)
| mode | write inside | delete inside | outside project | unknown |
|---|---|---|---|---|
| strict | ask | ask | **deny** | ask |
| normal | allow | ask | ask | ask |
| relaxed | allow | allow | ask | allow |

Defaults: Bash / Write / Edit = **normal**; Read / Glob / Grep = relaxed; any other tool (web, MCP) = **strict**. Edit the file to change it; the agent itself can't (a deny rule protects `policy.yaml` and `rules.yaml`). A broken policy file → every tool falls back to **strict**.

## Fail-closed
- A broken rules file → every gate question is `not_decided` / ask.
- A broken policy file → strict everywhere.
- An error while answering a question → `not_decided` / ask.
- A log write failure → HTTP 500 (the door must treat any non-200 as block).
- A gate never returns **allow** because of an error.

## Jev compatibility details
Every response has an `x-typesafe-request-id` header. Overload → **529**, rate limit → **429**, both with `retry-after: 1`, so the SDK retries. Limits match Jev (max 255 Choice options, max 10 Score levels; above → 422 in FastAPI's shape). Unknown request fields are accepted. Values are rounded to 2 decimals, and confidence = (n·p_max − 1)/(n − 1).

## Exact-answer cache
Decided gate answers are cached (up to 10,000), keyed by the exact state + question + rules / policy / engine versions, so any change to the rules or policy invalidates it. Only exact matches count (similarity caches can be poisoned). Every request is still logged; cached answers are marked `cached: true`.

## Decision log (`logs/decisions.jsonl`)
One JSON line per request: request, answers, reasons, versions, request id, latency. Each record holds the SHA-256 of the previous one, so edits or deletions are detected by `engine.decision_log.verify(path)`. Stored locally only.

## Measured (M4 Pro)
| | Result |
|---|---|
| Engine time per gate decision (rules + path policy), 200 different commands | p50 0.068 ms, p95 0.101 ms |
| Same, cached | p50 0.010 ms |
| Full HTTP round trip incl. fsync'd log (M1) | p50 0.6 ms, p95 1.0 ms |
| Tests | 87 passed, incl. the official `typesafe-sdk` 0.7.1 against our server, 40 concurrent requests with a valid log chain |

## Known limits
- Rules are regex over text: disguised commands (split words, variables, encodings) can slip past a **rule**. The path policy then asks for anything whose targets it can't resolve, but a non-file-changing trick (e.g. an obfuscated network call) is only caught by later tiers (M3/M4).
- The path check understands common file commands (`rm`, `mv`, `cp`, `touch`, `mkdir`, `chmod`, `tee`, `ln`, redirects). Other programs that change files (e.g. `sed -i`, `python script.py`) are "unknown" → the mode's `unknown` decision.
