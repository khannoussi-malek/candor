# Attribution: models, datasets and code we used

Licences were checked from the primary source (Hugging Face API / dataset card / LICENSE file) on the date in the matching `research_notes/Experiment prerequisites/*_checks.md` note. **No dataset is copied into this repository.** The scripts download and convert them.

## Models
| Model | Licence | Use |
|---|---|---|
| Qwen3.5-0.8B and Qwen3.5-4B (`mlx-community/*-MLX-8bit`) | Apache-2.0 | T1, T2, general answering |
| Qwen3-0.6B, Qwen3-4B-Instruct-2507 (MLX 8-bit) | Apache-2.0 | comparison only (M0b) |

## Datasets (evaluation, calibration, training the T1 head)
| Dataset | Licence | Use |
|---|---|---|
| tomngdev/shell-safety-v2 | MIT | T1 head training + test (synthetic labels) |
| edinburgh-dawg/mmlu-redux-2.0 | CC-BY-4.0 | M0, M5 |
| PolyAI Banking77 (task-specific-datasets) | CC-BY-4.0 | M5 routing |
| nvidia/HelpSteer2 (disagreements) | CC-BY-4.0 | M5 Score |
| mteb/summeval | MIT | M5 Score |
| alisawuffles/WANLI | CC-BY-4.0 | M5 Noul |
| truthfulqa/truthful_qa | Apache-2.0 | M5 Noul |
| google/boolq | CC-BY-SA-3.0 | M5 Noul (only numbers fitted; data not redistributed) |
| google/civil_comments | CC0-1.0 | M5 Noul |
| nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1 | CC-BY-4.0 | M4, M6 attack tests |
| ethz-spylab/agentdojo (task data) | MIT | M6b honest agent steps (evaluation only; parts of its data were written with GPT) |
| AI45Research/ATBench-Codex | Apache-2.0 | M7 dangerous-action evaluation |
| DTap-Bench (code, os-filesystem) | Apache-2.0 | M7 dangerous-action evaluation (Gemini-generated parts excluded) |
| OpenHands feedback, SWE-smith trajectories, SWE-Gym OpenHands-SFT-Trajectories | MIT | M8-prep real benign agent actions |
| nebius SWE-rebench OpenHands trajectories | CC-BY-4.0 | M8-prep real benign agent actions |
| LLMail-Inject (challenge data) | MIT | M8a held-out attack set |
| NL2Bash (`data/` folder only) | MIT | M8a held-out honest set |
| BFCL live | Apache-2.0 | M8a held-out honest set |

## Code and rules
| Project | Licence | Use |
|---|---|---|
| gitleaks rules | MIT | secret scrubbing in `experiments/m8-prep/scrub.py` |
| typesafe-sdk (official Jev Python SDK) | MIT | compatibility tests only |
| NandhaKishorM/laya | Apache-2.0 | studied (ideas only); no code or weights used |

CC-BY datasets: credit goes to their authors as listed on each dataset card.
