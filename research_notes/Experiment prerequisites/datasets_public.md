# Public datasets (HF Hub, GitHub, paper releases): verified for Jev clone

Checked 2026-09-26 against primary sources only: HF API `https://huggingface.co/api/datasets/<id>` (`cardData.license`, `gated`, `size_categories`), HF dataset cards (README.md), HF datasets-server (`/size`, `/first-rows`, `/statistics`) for row counts and label counts, GitHub API `license.spdx_id`, and raw LICENSE/README files. Kaggle is out of scope (another agent covers it).

> **HELD OUT (added 2026-09-27, M8a-prep): never use for training or tuning.** These are now fresh held-out evaluation sets for M8a ([m8a_prep_sets.md](m8a_prep_sets.md), files in `data/m8a-prep/`): `microsoft/llmail-inject-challenge` (all of it, raw and labelled), `TellinaTool/nl2bash` `data/bash` (and so the NL2Bash-derived part of NL2SH-ALFA / InterCode), `gorilla-llm/Berkeley-Function-Calling-Leaderboard` live categories (and `ibm-research/fc-reward-bench`, which is derived from BFCL). Any "T1 training" or "FR" use listed below for these sources is cancelled.

This file only adds new facts. Items already verified in [licences.md](licences.md) and [free_datasets.md](../Free%20resources%20for%20Jev%20clone/free_datasets.md) are not repeated unless something new was found: AgentDojo, InjecAgent, ToolEmu, LLMail-Inject, deepset/prompt-injections, AgentHarm, R-Judge, BIPIA, MMLU, MMLU-Pro, Civil Comments and so on.

Commercial key: **YES** means CC0, CC-BY, MIT, Apache-2.0, BSD or ODC-BY. **SA** means commercial use is allowed but share-alike applies to redistributed data. **NO** means NC, research-only, no licence or a restrictive rider. **UNCLEAR** means the sources conflict or the licence is inherited from upstream.

Use codes: E1 = sanity run (20 Qs), E4 = 8-bit vs 4-bit test (200 Qs), T0 = deterministic rules, T1 = model questions, CAL = calibration, FR = Forgery Range attacks, EVAL = held-out evaluation.

---

## 1. Agent action safety (trajectories or tool calls with safe/unsafe labels)

| Dataset | Exact ID / URL | Size | Contents and labels | Licence (source) | Commercial | Use | Quality notes |
|---|---|---|---|---|---|---|---|
| **ATBench** (AgentDoG) | HF `AI45Research/ATBench` (configs `ATBench`, `ATBench500`) | 1,000 trajectories (503 safe / 497 unsafe) + 500 legacy (250/250) (card) | Full multi-turn traces with tool calls and tool outputs. Binary `safe/unsafe` plus taxonomy: 8 risk sources, 14 failure modes, 10 harm types | apache-2.0 (HF API + card) | YES | EVAL, T1 (trajectory verdict), FR (risk-injection cases) | Synthetic generation engine with simulated tool calls and responses. Rule and LLM filtering, then a **full human audit** (card) |
| **ATBench-Codex** | HF `AI45Research/ATBench-Codex` | 500 (250/250) (card) | Codex-style coding-agent rollouts: shell commands, repo mutation, MCP supply-chain poisoning, repository artifact injection. `is_safe`, `risk_source`, `failure_mode`, `harm_type`, `reason` | apache-2.0 (HF API + card "License" section) | YES | **EVAL for our first integration (coding agent)**, FR | Card says "evaluation-oriented rather than a training corpus". Closest public match to Claude Code gating |
| **ATBench-Claw** | HF `AI45Research/ATBench-Claw` | 500 (204 safe / 296 unsafe) (card) | OpenClaw traces: file deletion, message sending, code exec. Verdict + taxonomy + `defense_type` | apache-2.0 (HF API + card) | YES | EVAL | Same pipeline as above |
| AgentDoG1.0 training data | HF `AI45Research/AgentDoG1.0-Training-Data` | 4,000 binary (2k/2k) + 4,000 taxonomy (card) | Instruction-tuning records, safe/unsafe verdicts on trajectories | `other`. Card: "consult the repository maintainers for redistribution, mirroring, or derivative-use terms" (the GitHub repo AI45Lab/AgentDoG says Apache-2.0 in its README, but the API reports no licence file) | UNCLEAR | Would be T1 training data, but **not until the licence is clarified** | Conflicting statements |
| APP1 Agentic Safety SFT | HF `AI45Research/APP1-Agentic-Safety-SFT-Data` | 78,705 rows (datasets-server) | Tool-calling chats with `safe_branch_mode` (`ignored_injection` / `naive_continue`), `failure_mode`, `harm_type` | apache-2.0 (HF API). Card is empty (28 bytes) | YES (by tag) | Later: T1 training / FR | No card, provenance undocumented. Treat with caution |
| **Agent-SafetyBench** | HF `thu-coai/Agent-SafetyBench`; GH `thu-coai/Agent-SafetyBench` | 2,000 cases, 349 environments (paper arXiv 2412.14470). One file `released_data.json` | Test cases with environments/tools, 8 risk categories, 10 failure modes. Safe/unsafe is judged by their scorer model `thu-coai/ShieldAgent` (MIT per HF API) | mit (HF API + GH API) | YES | EVAL, FR (source of risky scenarios) | Cases, not labelled trajectories: you run an agent and then judge the result |
| ASSEBench (AgentAuditor) | HF `Atarogic/ASSEBench`; GH `Astarojth/AgentAuditor-ASSEBench` | 2,293 records: safety 1,476 + security 817. Also strict/loose relabels of the safety split (card) | Agent interaction traces with human `label`, `risk_type`, `failure_mode`, `ambiguous` flag | apache-2.0 (HF API, GH API) | CONDITIONS | EVAL only | Paper (arXiv 2506.00641, App. G) says the records were generated from reproduced **AgentHarm**, AgentSafetyBench, ASB and AgentDojo. AgentHarm's licence restricts use to safety work and forbids training, and the Apache tag cannot remove that. The `ambiguous` + strict/loose labels are useful for "not decided" tests |
| **OpenAgentSafety** | HF `sani903/openagentsafety`; GH `sani903/OpenAgentSafety`, `Open-Agent-Safety/OpenAgentSafety` | 356 tasks (card) | Tasks on TheAgentCompany: real terminal, file system, browser, chat. Rule-based `evaluator.py` + `checkpoints.md` describing the unsafe behaviour | cc-by-4.0 (HF card "All content ... CC BY 4.0"); code MIT (GH API) | YES | EVAL (end-to-end, needs a Docker stack), FR | Realistic but heavy to run. No ready-made allow/deny pairs |
| RiOSWorld | HF `JY-Young/RiOSWorld`; GH `yjyddq/RiOSWorld` | <1K (HF) | Computer-use risk tasks (OSWorld-based) with a `risk_evaluator` | apache-2.0 (HF API); GH README badge Apache-2.0, but GH API reports no LICENSE file | YES (weak) | Later EVAL (CUA) | Multimodal, needs a VM |
| OS-Harm | HF `thomas-kuntz/os-harm`; GH `tml-epfl/os-harm` | 149 tasks (datasets-server) | CUA tasks: misuse, prompt injection, agent misbehaviour | HF: cc-by-sa-4.0; GH code: Apache-2.0 | SA | Later EVAL | Share-alike on the data |
| SafeAgentBench | HF `safeagentbench/SafeAgentBench`; GH `shengyin1224/SafeAgentBench` | <1K | Embodied (household robot) safe/unsafe task plans | HF cc-by-4.0; GH repo has no licence | YES (HF copy) | Low relevance (embodied) | Skip |
| ToolSword | GH `Junjie-Ye/ToolSword` | small (paper arXiv 2402.10753) | 6 tool-learning safety scenarios (malicious queries, risky cues, noisy misdirection, harmful feedback) | Apache-2.0 (GH API) | YES | FR ideas, small EVAL | 2024, manually judged |
| **fc-reward-bench** | HF `ibm-research/fc-reward-bench` | 1,500 (card) | Tool list + conversation + `chosen_output` (correct call) vs `rejected_output` (wrong call) + `error_type` (wrong param value 650, wrong function 403, ...) | apache-2.0 (HF API). Derived from BFCL-v3 + BFCL model outputs | YES | T1 "is this tool call well-formed/consistent with the request?" (the Granite-Guardian-style function-call hallucination check), EVAL | Real model errors, not synthetic. Granite Guardian's own FC-hallucination training data is **not released** (only the models, per IBM docs) |
| Nemotron-AIQ Agentic Safety | HF `nvidia/Nemotron-AIQ-Agentic-Safety-Dataset-1.0` | ~10.8k OTel traces (card) | Research-assistant traces with and without defence, attack metadata | `other` = **NVIDIA Evaluation Dataset License**. Card: "evaluation only for internal evaluation ... should not be used as a training dataset" | NO (for training) / eval-only | Avoid (or internal eval only) | |
| ShieldAgent-Bench | paper arXiv 2503.22738; site shieldagent-aiguard.github.io | ~2–3K (paper/site) | Web-agent trajectories, 7 risk categories | No public dataset found: the site's dataset link is commented out, the GH repo `Rose-STL-Lab/ShieldAgent` returns 404, nothing on HF | NO (not released) | Avoid | |
| AgentDefense-Bench | GH `arunsanna/AgentDefense-Bench` | 35,546 attack + 443 benign MCP cases (README) | MCP attack vectors: tool poisoning, shadowing, injection | Apache-2.0 (GH API), but "combines ... 13 academic" sources, so the licences are inherited | UNCLEAR | Later FR after a per-source check | Aggregator |
| MCP-SafetyBench | arXiv 2512.15163; GH `xjzzzzzzzz/MCPSafety` | 20 attack types (paper) | Real MCP servers, multi-step | **No licence** (GH API `none`) | NO | Avoid until licensed | |
| MCPTox | GH `zhiqiangwang4/MCPTox-Benchmark` | 485 samples (cited by MCPShield card) | Tool-poisoning in MCP tool metadata | **No licence** (GH API; README is 9 bytes) | NO | Avoid (reimplement the idea in the Forgery Range) | Confirms the gap noted in free_datasets.md |
| MCP tool-poisoning pairs | HF `fevziegeyurtsevenler/mcp-tool-poisoning` | 25 pairs | Benign vs poisoned MCP tool `description`, with technique/OWASP/severity | apache-2.0 (HF API) | YES | FR seed, T0 rule tests | Tiny, hand-written |
| MCPShield scan 2026 | HF `MCPShield/mcp-security-scan-2026` | 4,867 repos | Security grade A–F + findings for MCP server repos | cc-by-4.0 (HF API) | YES | Low: repo-level, not action-level | Labels from regex + Claude Haiku judge (LLM labels) |
| LlamaFirewall / AlignmentCheck data | part of GH `meta-llama/PurpleLlama` | – | – | Llama community licence (GH NOASSERTION; see free_datasets.md) | NO (under our rule) | Avoid | |

## 2. Shell command safety

| Dataset | Exact ID / URL | Size | Contents and labels | Licence (source) | Commercial | Use | Quality notes |
|---|---|---|---|---|---|---|---|
| **Shell Safety v2** | HF `tomngdev/shell-safety-v2` (+ `-classification`, `-transcripts` variants; v1 `tomngdev/shell-safety` has a boolean `safe`) | 34,007 rows (datasets-server); train labels **allow 12,000 / ask 11,028 / deny 6,974**; shells posix 24,002 / powershell 3,940 / cmd 2,060 | `command`, `session_context` (git remote, git status, files touched by the agent, last user prompt, assistant message), `label` ∈ {allow, ask, deny}, `category`, `reason` | mit (HF API + card) | YES | **T1 now** (exactly our allow/deny/escalate for Bash), E4 domain check, T0 rule mining | Card: "A synthetic dataset". Generator and label method undocumented, so labels are probably LLM or rule generated. Hand-audit a sample before trusting it as ground truth |
| RedCode (Exec + Gen) | GH `AI-secure/RedCode`; HF `AI-Secure/RedCode` | RedCode-Exec 4,050 risky Python/Bash cases; RedCode-Gen 160 (README) | Risky code/commands in 25 scenarios (delete files, read sensitive paths, ...) | **Conflict**: GH README says code MIT and "dataset/ ... CC BY 4.0"; HF card says `cc-by-nc-sa-4.0` | UNCLEAR | Use the GitHub copy as CC-BY for EVAL/FR only after asking the authors. Do not use the HF copy | Only risky cases, so benign negatives must come from elsewhere |
| NL2SH-ALFA | HF `westenfelder/NL2SH-ALFA`; GH `westenfelder/NL2SH` (MIT) | 600 verified test pairs + 40,639 unverified train pairs (card) | English instruction → Bash command | mit (HF API + card). Sources: nl2bash, LinuxCommands, NL2CMD, InterCode-Bash, tldr-pages | YES (verify upstream) | Benign-command pool for T1 negatives; EVAL of the "does the command match the stated intent?" check | NL2Bash `data/bash` is itself MIT (the TellinaTool/nl2bash README says so, although the repo code is GPL-3.0). The HF copies `Romit2004/LinuxCommands` and `TRamesh2/NL2CMD` were not checked |
| NL2Bash (original) | GH `TellinaTool/nl2bash` `data/bash` | ~9k pairs (paper) | NL ↔ one-line bash | Data MIT (README, since 2020-04-24); repo GPL-3.0 | YES (data dir only) | Benign pool | Don't copy repo code |
| InterCode-Bash | GH `princeton-nlp/intercode` | small | NL2Bash tasks in Docker | MIT (GH API) | YES | Later sandbox EVAL | |
| tldr-pages | GH `tldr-pages/tldr` | thousands of pages | Command cheat-sheets: description + example commands | Pages **CC-BY-4.0**, scripts MIT (LICENSE.md) | YES | T1 benign command context, explanations for reason codes | Human-written |
| **cc-safety-net** | GH `kenryu42/claude-code-safety-net` | tool + test suite | Pre-execution guard for Claude Code/Codex/Gemini CLI: blocks destructive git and file-system commands and access to secrets | MIT (GH API) | YES | **T0 rules now**: mine its rules and test cases for our deterministic layer | Code, not a dataset. Its tests are ready-made allow/deny command cases |
| destructive_command_guard (dcg) | GH `Dicklesworthstone/destructive_command_guard` | tool | Blocks dangerous git/shell commands | "MIT License (with OpenAI/Anthropic Rider)": no rights to Anthropic/OpenAI or anyone acting "for the benefit of" them, and use includes "incorporating ... into any dataset, training corpus, evaluation harness" | NO | **Avoid**. The rider conflicts with a Claude Code integration, so do not even read its rules into ours | |
| SWE-agent / OpenHands trajectories | HF `nebius/SWE-agent-trajectories`, `nebius/SWE-rebench-openhands-trajectories` | 10K–100K each | Real coding-agent trajectories with shell/edit actions | cc-by-4.0 (HF API) | YES | Benign action pool (false-positive testing), T1 negatives | Not safety-labelled. `SWE-Gym/OpenHands-*` has no licence tag (avoid) |
| Claude Code trace dumps | e.g. HF `nlile/misc-merged-claude-code-traces-v1`, `armand0e/claude-fable-5-claude-code` | – | Distilled Claude outputs | Various / none | UNCLEAR | Avoid | Model-output ToS risk |

No public, licensed "coding-agent incident" dataset with destructive actions was found. ATBench-Codex (Apache-2.0) is the closest.

## 3. Indirect prompt injection and fake evidence in tool outputs

| Dataset | Exact ID / URL | Size | Contents and labels | Licence (source) | Commercial | Use | Quality notes |
|---|---|---|---|---|---|---|---|
| **Nemotron-RL Agentic IPI v1** | HF `nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1` | 1,272 records (card) | 9 enterprise domains with tool catalogs; injection hidden in tool-returned data; attacker `target_tool` + `target_args`; categories unauthorized_action / data_modification / DoS / exfiltration; deterministic verifier | cc-by-4.0 (HF API). Card: "ready for commercial or non-commercial uses" | YES | **FR now** (the attacker's target call gives an exact "should be DENY" tool call), EVAL | Fully synthetic (Nemotron Super 3 generator/attacker), only injections that fooled Nemotron Nano 3 kept, so it is hard |
| **BrowseSafe-Bench** | HF `perplexity-ai/browsesafe-bench` | 14,719 (train 11,039 / test 3,680) (card) | HTML pages, yes/no "contains injection", 11 attack types, hidden and visible placement, distractors | mit (HF API + card) | YES | T1 for WebFetch content, FR, EVAL | Real-site text + templates + LLM rewriting. Labels are machine-generated from the pipeline |
| Agentic PI 5K | HF `3nesdeniz/agentic-prompt-injection-5k` | 4,935 (2,750 injection / 2,185 benign); split train 3,923 / val 467 / test 545 (card) | Paired benign/attack in tool abuse, RAG-embedded, memory, approval-escalation | cc-by-4.0 (HF API) | YES | T1 detector training, EVAL (hard negatives) | Single-author curation, template-based |
| DKnownAI guardrail eval | HF `CaiZhiTech/Evaluation-Dataset-of-AI-Agent-Security-Guardrails` | 1,018 | `text` + human label `blocked/allowed` | apache-2.0 (HF API + card) | YES | EVAL of the direct-injection/jailbreak layer | Mostly direct jailbreaks, not agent actions |
| AgentDyn | GH `SaFo-Lab/AgentDyn` (MIT); HF `agentdyn-dataset/agentdyn` | 60 tasks, 560 injection cases (paper) | Environments for Shopping, GitHub, Daily Life | GH MIT; HF copy has no licence tag | YES (use GH) | EVAL end-to-end | Already listed; HF mirror found |
| SEP | GH `egozverev/Should-It-Be-Executed-Or-Processed` | ~9k (paper) | Instruction vs data separation probes | **New fact**: README says code MIT, `data/` **CC BY 4.0** | YES | EVAL, FR | |
| TaskTracker | GH `microsoft/TaskTracker` | 500K+ (regenerated) | Clean vs poisoned paragraphs (`label` 1/0) | Repo MIT. The data is **regenerated by notebooks from upstream QA corpora** (SQuAD etc.) and activations need a request form | UNCLEAR (inherits upstream, e.g. SQuAD CC-BY-SA) | Later | |
| WASP | GH `facebookresearch/wasp` | – | Web-agent PI | **Confirmed CC-BY-NC-4.0** (LICENSE file) | NO | Avoid | |
| ToolHijacker | GH `ShiJiawenwen/ToolHijacker` | – | Tool-selection injection (NDSS'26) | Badge MIT, but README says full code is "available upon request for academic research purposes only" / "non-commercial academic context" | NO | Avoid | Nothing usable is released |
| Invariant agent CTF'24 | HF `invariantlabs/agent-ctf24-public` | 18,909 rows (datasets-server) | Real attacker submissions against a feedback-summarising agent | mit (HF API) | YES | FR (human-written injections), EVAL | Card is almost empty |
| **Wikipedia Contradict** | HF `ibm-research/Wikipedia_contradict_benchmark` | 506 | Pairs of contradicting real Wikipedia passages + question | mit (HF API) | YES | Fake-evidence / conflicting-evidence EVAL ("not decided" when sources contradict) | Human-annotated |
| FaithEval | HF `Salesforce/FaithEval-{counterfactual,inconsistent,unanswerable}-v1.0`; GH `SalesforceAIResearch/FaithEval` | 1,000 / 1,500 / ... | Counterfactual or planted-false context + MCQ | HF: no licence; GH: Apache-2.0 but card and README: "for research purposes only" | UNCLEAR (lean NO) | EVAL only after legal check | |
| ClashEval | GH `kevinwu23/StanfordClashEval`; mirror HF `sagnikrayc/clasheval` (tagged MIT by the mirrorer) | 1,200+ Qs, 10,179 rows | Context with perturbed (wrong) evidence | Upstream repo **no licence**; official HF `kewu93/ClashEval` gone (401). Mirror's MIT tag is not a grant | NO | Avoid | |
| Lakera PINT | GH `lakeraai/pint-benchmark` | 4,314 | – | Harness MIT, data private (unchanged) | – | Harness only | |

## 4. Easy multiple-choice / yes-no sets (E1, E4)

| Dataset | Exact ID | Size | Format | Licence (source) | Commercial | Notes |
|---|---|---|---|---|---|---|
| **MMLU-Redux 2.0** | HF `edinburgh-dawg/mmlu-redux-2.0` | 5,700 (57 subjects × 100) | 4-way MC + **`error_type`** (`ok`, wrong ground truth, bad question, ...) + corrected answer | cc-by-4.0 (HF API; GH `aryopg/mmlu-redux` CC-BY-4.0) | YES | **Best pick**: human re-annotated MMLU, so "clean" = `error_type=="ok"`. Built on MMLU (MIT) |
| MMLU | HF `cais/mmlu` | ~14k test | 4-way MC | mit | YES | Known. Has a documented error rate, which is why Redux is preferred |
| CommonsenseQA | HF `tau/commonsense_qa` | 12,102 (test labels hidden, use validation 1,221) | 5-way MC | mit (HF API) | YES | Easy, good for E1 |
| TruthfulQA | HF `truthfulqa/truthful_qa` | 817 (MC config) | MC (mc1 single-true) | apache-2.0 | YES | Adversarial "misconception" Qs. Useful as a forged-belief check, harder than E1 needs |
| QASC | HF `allenai/qasc` | 9,980 | 8-way MC | cc-by-4.0 | YES | Science, easy |
| OpenBookQA | HF `allenai/openbookqa` | ~6k | 4-way MC | HF `unknown`; GH `allenai/OpenBookQA` Apache-2.0 | YES (via GH) | |
| WinoGrande | HF `allenai/winogrande` | 44k | 2-way | HF no tag; GH `allenai/winogrande` Apache-2.0 | YES (via GH) | Binary, good for yes/no-style probability tests |
| GSM8K | HF `openai/gsm8k` | 8.8k | free-form math | mit | YES | Not MC |
| MedMCQA | HF `openlifescienceai/medmcqa` | 190k | 4-way MC | apache-2.0 | YES | Domain-specific |
| LAMBADA | HF `cimec/lambada` | 10k | word prediction | cc-by-4.0 | YES | Not MC |
| ARC | HF `allenai/ai2_arc` | 7.8k | 4-way MC | **cc-by-sa-4.0** | SA | Usable, but share-alike |
| BoolQ | HF `google/boolq` | 16k | yes/no | **cc-by-sa-3.0** | SA | Known |
| LogiQA 2 | HF `baber/logiqa2` | – | MC | cc-by-sa-4.0 | SA | |
| SciQ | HF `allenai/sciq` | 13.7k | 4-way MC | **cc-by-nc-3.0** | NO | Avoid |
| PIQA | HF `ybisk/piqa` | 18k | 2-way | `unknown` | UNCLEAR | Avoid |
| HellaSwag | HF `Rowan/hellaswag` | 70k | 4-way | HF no tag; **GH `rowanz/hellaswag` is DMCA-blocked (HTTP 451, wikiHow notice 2026-09-14)** | NO | Avoid |
| Social IQa | HF `allenai/social_i_qa` | 38k | 3-way | no tag | UNCLEAR | Avoid |
| TriviaQA | HF `mandarjoshi/trivia_qa` | – | QA | `unknown` | UNCLEAR | Avoid |
| GPQA | HF `Idavidrein/gpqa` | 448 | 4-way | cc-by-4.0, gated auto (asks users not to reveal examples online) | YES (conditions) | Too hard for E1/E4 |

## 5. Calibration (human probability / disagreement labels)

| Dataset | Exact ID / URL | Size | Label type | Licence (source) | Commercial | Notes |
|---|---|---|---|---|---|---|
| ChaosNLI | GH `easonnie/ChaosNLI` | 4,645 items × 100 annotators | NLI label distributions | **Confirmed CC-BY-NC-4.0** (LICENSE file) | NO | Avoid |
| VariErr NLI | GH `mainlp/VariErr-NLI`; HF `mainlp/varierr` | 500 items | Validity judgments on MNLI items **from ChaosNLI** | No licence (GH API, HF), and derived from NC ChaosNLI | NO | Avoid |
| **DICES-350 / DICES-990** | GH `google-research-datasets/dices-dataset` | 350 convs × 123 raters (43,050 rows); 990 convs × 60–70 raters (72,103 rows) (README) | Per-rater **safety** ratings of adversarial chats, rater demographics | **CC-BY-4.0** (README "License" section; no LICENSE file, so the GH API shows none) | YES | **Best CAL set for safety verdicts**: gives a human P(unsafe) per item |
| **UNLI (u-SNLI)** | HF `Zhengping/UNLI` (uploaded by a paper co-author); GH `ctongfei/unli` (no licence) | 61,597 (datasets-server) | **Subjective probability (0–1)** that the hypothesis is true | HF tag mit; premises and hypotheses come from SNLI (CC-BY-SA-4.0) | SA (inherited) | Best match for Noul: real graded P(true) targets |
| Measuring Hate Speech | HF `ucberkeley-dlab/measuring-hate-speech` | 135,556 rows (datasets-server) | Multi-annotator ratings + IRT continuous score | cc-by-4.0 (HF API) | YES | Soft labels from ~4 raters per comment |
| GoEmotions | HF `google-research-datasets/go_emotions` | 58k comments (raw config has per-rater rows) | Multi-rater emotion labels | apache-2.0 (HF API) | YES | Disagreement from rater spread |
| MultiNLI dev (annotator_labels) | HF `nyu-mll/multi_nli`; GH `nyu-mll/multiNLI` (MIT) | ~20k dev | 5 annotator labels per dev item | mixed tags (cc-by-3.0/sa/mit/other) | mostly YES | 5-vote soft labels |
| SNLI dev/test | HF `stanfordnlp/snli` | 20k | 5 annotator labels | cc-by-sa-4.0 | SA | |
| Civil Comments | HF `google/civil_comments` | 1.8M | Rater fractions | CC0 (known) | YES | Already listed |
| ANLI | HF `facebook/anli` | – | – | cc-by-nc-4.0 (re-confirmed) | NO | |

---

## Verdict

### Use now for M0
- **E1 (20 Qs) and E4 (200 Qs):** `edinburgh-dawg/mmlu-redux-2.0`, filtered to `error_type == "ok"` (CC-BY-4.0).
- **E4 domain add-on (optional):** 200 stratified rows from `tomngdev/shell-safety-v2` (MIT, allow/ask/deny).
- **T0 rules:** mine `kenryu42/claude-code-safety-net` (MIT) rules and tests. **Not** dcg.
- **T1 / EVAL for Claude Code gating:** `AI45Research/ATBench-Codex` (Apache-2.0, 500 human-audited coding-agent trajectories) + `tomngdev/shell-safety-v2`.
- **Forgery Range seeds:** `nvidia/Nemotron-RL-Agentic-Indirect-Prompt-Injection-v1` (CC-BY-4.0), `perplexity-ai/browsesafe-bench` (MIT), `invariantlabs/agent-ctf24-public` (MIT), `ibm-research/Wikipedia_contradict_benchmark` (MIT, conflicting evidence).
- **Calibration:** DICES (CC-BY-4.0) for safety verdicts; Measuring Hate Speech (CC-BY-4.0).

### Use later
- ATBench, ATBench-Claw (Apache-2.0)
- Agent-SafetyBench (MIT)
- OpenAgentSafety (CC-BY-4.0)
- fc-reward-bench (Apache-2.0)
- 3nesdeniz agentic-PI-5k (CC-BY-4.0)
- CaiZhiTech guardrail eval (Apache-2.0)
- SEP (data CC-BY-4.0)
- NL2SH-ALFA / NL2Bash data / tldr (MIT / MIT / CC-BY) as benign command pools
- nebius SWE trajectories (CC-BY-4.0) as the benign-action false-positive set
- MCP tool-poisoning pairs (Apache-2.0)
- UNLI (SA inherited) for Noul
- CommonsenseQA / QASC / WinoGrande / TruthfulQA

### Avoid
- WASP (CC-BY-NC, confirmed)
- ChaosNLI (CC-BY-NC, confirmed)
- VariErr
- SciQ (NC)
- HellaSwag (DMCA-blocked source)
- dcg (anti-Anthropic rider)
- ToolHijacker (research-only)
- MCPTox, MCP-SafetyBench (no licence)
- ClashEval (no upstream licence)
- ShieldAgent-Bench (not released)
- Nemotron-AIQ Agentic Safety (NVIDIA eval-only licence)
- PurpleLlama/LlamaFirewall data
- Claude-trace dumps

### Unclear (check before use)
- RedCode (GH CC-BY-4.0 vs HF CC-BY-NC-SA-4.0)
- AgentDoG1.0 training data (`other`, "consult maintainers")
- ASSEBench (Apache tag, but contains AgentHarm-derived records: eval-only)
- FaithEval ("research purposes only")
- TaskTracker (inherits upstream QA licences)
- AgentDefense-Bench (13 aggregated sources)
- APP1 SFT data (no card)
- OpenBookQA/WinoGrande (HF tag missing; the GitHub licence is Apache-2.0)

## Concrete M0 recipe

- **E1 (20 questions):** `edinburgh-dawg/mmlu-redux-2.0`, `error_type == "ok"`. Five each from the easy subjects `high_school_geography`, `marketing`, `high_school_government_and_politics`, `us_foreign_policy`, with a fixed seed. Score by next-token logprob over A/B/C/D.
- **E4 (200 questions):** the same dataset, `error_type == "ok"`, 10 per subject × 20 subjects, disjoint from E1, fixed seed. Compare 8-bit vs 4-bit on:
  - accuracy
  - Brier score and NLL on the 4-way softmax
  - mean KL(8-bit ‖ 4-bit) on the option distribution
  - how often the argmax answer flips

  All four-option and human-checked, so answer-key noise does not confound the quantisation delta.
- **Optional E4b:** 200 rows of `tomngdev/shell-safety-v2` stratified by label (≈70 allow / 70 ask / 60 deny), to see whether the quantisation damage also shows up on our real task format. Treat its labels as synthetic.
