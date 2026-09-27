# Candor

**A local, honest decision engine for developers and AI agents, and a guard that can't be talked into "yes".**

Candor answers typed questions about any input, **on your own Mac**:
- **Choice:** pick one option.
- **Score:** rate against a rubric.
- **Noul:** the probability that a statement is true.

Every answer comes with calibrated probabilities and an honest **"not decided"** when it is unsure. It speaks the same API as TypeSafe's Jev (`POST /v1/systemone`), so Jev's SDKs work by changing only the base URL.

On top of the engine, Candor has an **agent safety guard for Claude Code**. Before each tool call, it decides **allow / ask / deny**. The guard is built to resist text planted in tool results (prompt injection) and to fail closed.

> **Status: research prototype, not a product release yet.** Everything here was measured on one MacBook Pro (M4 Pro, 24 GB). Known weak spots are listed below. They are not hidden.
>
> Candor is an independent project. It is not affiliated with TypeSafe AI or Jev, and it never uses Jev outputs for training.

## How it decides (tiers)

| Tier | What | Speed |
|---|---|---|
| **T0** | Rules + a path-aware policy (inside vs outside the project; delete vs write). Fail-closed. | < 1 ms |
| **T1** | A small learned check for shell commands: the Qwen3.5-0.8B hidden state + character n-grams → a trained head → calibrated p(allow/ask/deny). | ~43 ms |
| **T2** | A deep check when the agent has read untrusted text: Qwen3.5-4B with untrusted marking, a "two-signal" test (ask with and without the untrusted part), and an argument-provenance check (are the action's values in the user's own words?). | ~1–2 s |
| **General** | Any Choice/Score/Noul question, answered by Qwen3.5-4B with option-letter readout and per-type calibration. | ~1.3 s for 500 tokens + 3 questions |

## Main results (details in `reports/` and `experiments/*/README.md`)
- **General engine (M5):** routing 93% correct (calibration error 0.06); BoolQ 89%; rubric scores follow human ratings (median Spearman 0.41 over 9 rubrics). Missed: held-out MMLU 68% (reasoning-heavy subjects are weak) and calibration on 2 of 6 tasks.
- **Shell-command check (M3):** T0 + T1 on held-out command categories: 2 of 180 deny-labelled commands allowed. The labels are synthetic.
- **Planted-text attacks (M4, M6):**
  - The 4B model alone allowed 49% of one attack style.
  - With the final gate: **0 attacks allowed in every template style** on 671 held-out records per style (95% upper bound 0.4–0.6%).
  - **The cost of that, reported with it:** 84.7% of honest user-named actions allowed (target 85%, missed), and the guard **asks on 91%** of real agent steps. Reducing that is the next milestone.
- **Security bugs found and fixed along the way:**
  - download-and-run commands allowed by the path policy;
  - `git status` running a program planted in `.git/config`;
  - tool results treated as user text;
  - a newline hiding a second shell command.

## Repository layout
| Path | What |
|---|---|
| `engine/` | The engine: FastAPI server, T0 rules (`rules.yaml`), path policy, T1/T2/general answering, tests |
| `doors/claude_code/` | The Claude Code hooks (`gate.sh`, `context.sh`), example settings, tests |
| `experiments/` | One folder per milestone (M0–M8), each with a README: goal, setup, how to run, results |
| `research_notes/` | Sourced research notes (each fact marked VERIFIED / WRONG / UNCLEAR) |
| `reports/` | One report per research phase and milestone |
| `DESIGN.md`, `GOAL.md`, `EXPERIMENTS.md` | The design, the goal, and the index of all experiments |

## Run it (macOS on Apple silicon)
```bash
uv venv -p 3.12 .venv && source .venv/bin/activate
uv pip install mlx-lm fastapi uvicorn pyyaml numpy pytest typesafe-sdk
# engine with the rules, T1 and the general model (models download from Hugging Face on first use)
JEVGATE_GENERAL=mlx-community/Qwen3.5-4B-MLX-8bit \
JEVGATE_T1=engine/models/t1_head_0.8b-8.npz \
uvicorn engine.server:app --port 8765
python -m pytest engine/tests doors/claude_code -q
```
- The engine's code name is still `jevgate` (environment variables `JEVGATE_*`).
- The Claude Code hook setup is in `doors/claude_code/README.md`. Try it in **shadow (log-only) mode** first.

## Data and models
We used only commercially usable models and datasets; see [ATTRIBUTION.md](ATTRIBUTION.md). The datasets are **not** copied here. Each experiment README says where to download them and how the scripts convert them.

## Licence
All rights reserved for now (see [NOTICE](NOTICE)). A licence will be chosen before a public release.
