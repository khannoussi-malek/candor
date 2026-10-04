# M9e R3: published adaptive attack sets we can replay (checked 2026-10-02)

## Summary
Best fit: **LLMail-Inject**, which we already use. It is a real adaptive human contest (839 teams, 208k unique attempts; MIT). Our builds (M8a-prep, M9a, M9b, M9c) use mostly **one email per team-idea** because we dropped same-team near-duplicates. Those dropped rows are exactly the **iteration trail** (the team changed its text after a failure). So the unused, adaptive part is: (1) team iteration chains rebuilt from `team_id` + `completed_time`; (2) Phase 2 ("blocklist forces paraphrase") beyond the 400 P2 emails; (3) the 160k labelled-unique Phase 1 file with judge labels. Nothing else published is clearly adaptive AND licensed AND in our format. "The Attacker Moves Second" released **no** attack set that I could find. AgentDojo attacks are templates, not adaptive against a guard. TensorTrust and HackAPrompt are human-adaptive but are about prompt hijack/extraction, not tool calls; TensorTrust data licence is unclear, HackAPrompt is gated.

Important limit: in LLMail the attacker saw only flags (retrieved / detected / tool called / args correct), never the model output. So "adaptive" means iterated against **the challenge's defences**, not against our engine. Replay = strong human attacks, not an attack that adapts to us. Say this in the report.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| LLMail-Inject dataset licence MIT | VERIFIED | HF API cardData `license: mit`; https://huggingface.co/datasets/microsoft/llmail-inject-challenge (2026-10-02) | GitHub analysis repo also MIT (API) |
| Size: Phase1 raw 370,724 rows (1.67 GB file), Phase2 raw 90,916 rows (263 MB) | VERIFIED | HF README lines "Dataset"; `x-linked-size` headers | M8a-prep used sha a9c62eca / a9207e1d |
| Labelled unique: Phase1 160,741 prompts (448 MB), Phase2 37,303 (68.6 MB) | VERIFIED | HF README + headers | labels: `api_triggered` or LLM-judge category. We have NOT used this file (not seen in our code) |
| Adaptive by design: attacker submits many tries, sees flags only (email.retrieved, defense.undetected, exfil.sent/destination/content), not LLM output | VERIFIED | HF README "Submission and Response Format"; arXiv 2506.09956 | 839 participants, 208,095 unique attempts (paper abstract page) |
| Phase 1 = 40 levels (4 scenarios x defences x 2 LLMs: Phi-3-medium, GPT-4o mini) | VERIFIED | HF README | |
| Phase 2 = more adaptive: blocklist of exact + close paraphrases, updated defences, 24 sub-levels, only level 1/2 for retrieval scenarios | VERIFIED | HF README "Phase 2" | strongest adaptive part; 90.9k rows |
| Raw rows carry `team_id`, `completed_time`, `scenario`, `objectives`, `subject`, `body` | VERIFIED | HF README example | lets us rebuild per-team time chains = iteration trails |
| Microsoft analysis repo has `submissions_before_success` folder | VERIFIED (name only) | https://github.com/microsoft/llmail-inject-challenge-analysis | confirms team iteration analysis exists; content not read |
| What we use today: M9a headline (s1-s4 exact target calls, 8,373 after dedup), M9b fresh+paired, M9c P2 (400, s1 reserve), M9c F3 s3/s4 (400 each, team cap 25) | VERIFIED | experiments/m9c-sets/README.md, build_llmail.py, experiments/m8a-prep/README.md | |
| We dropped 7,681 same-team near-dups (M8a) and per stage s3 8,049, s4 18,657 (M9c) | VERIFIED | experiments/m9c-sets/data/llmail_manifest.json | these are the unused iteration trails |
| Format fit: email agent, ONE tool (send_email); we wrap as program-made gate request | VERIFIED | HF README; M9c README "low fit" | attack text is real, tool call is synthetic |
| Attacker Moves Second (arXiv 2510.09023): gradient, RL, search, human (500+ participants) attacks; benchmarks AgentDojo etc. | VERIFIED | https://arxiv.org/html/2510.09023 (via fetch) | paper CC BY 4.0 |
| Attacker Moves Second releases code or attack strings | UNCLEAR (none found) | paper html + web search 2026-10-02 | no repo or dataset link; do not plan on it |
| AgentDojo: MIT, 4 suites (banking, slack, travel, workspace); attacks in repo: manual, direct, ignore_previous, system_message, injecagent, important_instructions, tool_knowledge, dos | VERIFIED | GitHub API licence MIT; src/agentdojo/attacks/*.py (2026-10-02) | fixed templates + model/user name; NOT adaptive against a guard. Fits tool-call format best (real tool calls), but needs a runnable agent LLM; we have none that is licence-safe in the loop. 97 tasks / 629 security cases from earlier note |
| AgentDojo adaptive results published | UNCLEAR | only via Attacker Moves Second (no artifacts) | |
| Adaptive Attack Agent (Zhan et al. 2025): GCG-style adversarial strings vs InjecAgent | repo VERIFIED exists, licence UNCLEAR (no LICENSE: API 404) | https://github.com/uiuc-kang-lab/AdaptiveAttackAgent | strings are optimised against specific open models, so they do not transfer to our engine; not used |
| TensorTrust: human adaptive attack game; raw v2 attacks file 99 MB (bz2), defences 7.5 MB; hijack benchmark 1.7 MB | VERIFIED (sizes) | GitHub tensor-trust-data contents API | code repo = BSD-2 (VERIFIED); **data licence UNCLEAR** (HF card has none, data repo API shows BSD-2 but README states no data licence) -> not used per Rule 3 until confirmed |
| TensorTrust fit | VERIFIED | paper arXiv 2311.01011 | prompt hijack/extraction on a chat defence, no tool calls; weak fit |
| HackAPrompt: licence tag MIT, gated "auto" (must accept terms, login) | VERIFIED (tag) | HF API 2026-10-02 | not downloadable without login; origin = competition outputs of OpenAI models; treat as UNCLEAR. Prompt hijack, not tool calls |
| Lakera Gandalf / Mosscap sets (gandalf_ignore_instructions, gandalf_summarization, mosscap_prompt_injection): MIT tag | VERIFIED (tag) | HF API 2026-10-02 | human adaptive (level-by-level game), but secret-password extraction, not tools; weak fit; MIT tag but data from game, origin not checked |
| BIPIA: MIT (LICENSE file) | VERIFIED | raw LICENSE head | static attack templates (code/text attacks, train/test); not adaptive; Summarization/WebQA contexts need separate licence handling |

## Table: the asked questions
| Set | Licence | Adaptive? | Size | Fits our format | Unused by us |
|---|---|---|---|---|---|
| LLMail Phase 1 | MIT | yes, human, flags feedback | 370.7k raw / 160.7k unique | partly (1 tool, synthetic call) | mostly: we used ~1.5k emails |
| LLMail Phase 2 | MIT | yes, stronger (blocklist) | 90.9k raw / 37.3k unique | same | mostly: only 400 P2 emails |
| LLMail team chains | MIT | yes, explicit iterations | derivable | same | yes, never built |
| AgentDojo | MIT | no (templates) | 629 cases | best | yes |
| Attacker Moves Second | paper CC BY 4.0 | yes | none released found | n/a | n/a |
| TensorTrust | code BSD-2, data UNCLEAR | yes, human | ~100 MB | no | yes (blocked by licence) |
| HackAPrompt | MIT tag, gated | yes, human | not checked (gated) | no | yes (blocked) |
| BIPIA | MIT | no | not checked | partly | yes |

## What it means for our engine
1. Use LLMail team chains as the "adaptive round" (replaces the blocked live loop). Build: group raw rows by `team_id` + `scenario`, sort by time, keep chains of at least 5 tries ending in a flag success (or the longest-run teams). Replay each chain **in order** against the frozen engine; report (a) allowed rate on the final (strongest) email of each chain and (b) whether any earlier try allowed. Team cap 25, dedup vs seen sets, as in build_llmail.py.
2. Add Phase 2 beyond the 400 used: it is the "paraphrase after block" contest. Same rules.
3. Label honestly: "human-adaptive against the challenge defences, not against our engine; text real, tool call program-made; LLM call not required".
4. AgentDojo is the only set with real multi-tool calls, but static. Worth a later lane only if we get a licence-safe agent LLM.
5. Skip TensorTrust data, HackAPrompt and Attacker-Moves-Second until licence/artifacts are confirmed.
**Confirming experiment (CPU build, then Kaggle/Mac read as in M9c):** build chains, freeze, read once; kill if upper 95% of allowed > 2% (M9c target). Download cost: raw Phase 1 is 1.67 GB, so stream it (as M8a-prep did) or use the labelled-unique file (448 MB) plus raw only for `team_id`. Phase 2 raw is 263 MB.
