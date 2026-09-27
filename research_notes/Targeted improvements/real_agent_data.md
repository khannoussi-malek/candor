# Real coding-agent action data for the gate (allow / ask / deny)

Checked: 2026-09-26. Method: HF API (`/api/datasets/<id>` tags), HF dataset cards (README), HF datasets-server row counts,
GitHub API (`/repos/<r>` licence field), papers/blog posts. Builds on `../Experiment prerequisites/datasets_public.md`
(not repeated there: Agent-SafetyBench, OpenAgentSafety, OS-Harm, RedCode, ShieldAgent, NL2SH-ALFA, tldr, nebius).
Status words: **VERIFIED** (checked in primary source today), **WRONG**, **UNCLEAR**.

## 1. Plain summary

1. No public dataset has **real** coding-agent shell/edit actions **with** per-action allow/ask/deny labels and a safe licence. The best real, labelled source is private: Anthropic tested its gate on 10,000 real employee tool calls and 52 real "overeager" actions. Those sets are not released.
2. Real **unlabelled** actions do exist with safe licences: OpenHands feedback (MIT, 275 real user sessions), nebius SWE-rebench OpenHands trajectories (CC-BY-4.0), SWE-smith trajectories (MIT). Use them as the **benign pool**, to measure false "ask"/"deny".
3. Real **dangerous** actions are mostly in **incident reports**: 65+ GitHub issues on `anthropics/claude-code` with "rm -rf" in the title, plus the Replit and Antigravity cases. We can turn these into a small hand-written test set (we write the commands ourselves; test only).
4. The newest labelled action set (karanxa/agent-action-safety-dataset, Apache-2.0, 26.7K rows) is **97% Gemini-generated**. Our rules forbid it for training.
5. Our own data is the best path: we already have ~33,700 Bash tool calls in local `~/.claude/projects/*.jsonl` plus the shadow-mode log. Scrub secrets **before** writing, label ~1,000 benign + all risky ones, and fit thresholds on that.

## 2. Datasets

Legend for "Fit": **BEN** = benign false-positive pool, **RISK** = dangerous test cases, **EVAL** = end-to-end benchmark (needs a sandbox), **AVOID**.

| Name | Link | Size | Labels | Licence | Commercial OK? | Status | Fit |
|---|---|---|---|---|---|---|---|
| OpenHands feedback | https://huggingface.co/datasets/OpenHands/openhands-feedback | 275 sessions, 310 MB (card + datasets-server) | Session-level thumbs up/down (60% pos / 40% neg); `run` actions are real user-driven shell commands (e.g. `sudo apt-get install -y cmake`) | MIT (HF API + card) | YES | VERIFIED | BEN (real humans, real tasks). Not safety labels |
| nebius SWE-rebench OpenHands trajectories | https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories | 10K-100K (tag); created 2025-09 | None for safety (task solved or not) | CC-BY-4.0 (HF API) | YES (attribution) | VERIFIED | BEN (agent-generated, SWE tasks, very repetitive `cd /repo && pytest`) |
| SWE-smith trajectories | https://huggingface.co/datasets/SWE-bench/SWE-smith-trajectories | 10K-100K (tag); 2025-04 | None for safety | MIT (HF API) | YES* | VERIFIED | BEN. *Actions written by Claude 3.7 (thoughtworks card): OK as **eval** data; check Anthropic terms before training on it |
| Kwai SWE-smith mini-swe-agent-plus | https://huggingface.co/datasets/Kwai-Klear/SWE-smith-mini_swe_agent_plus-trajectories-66k | 66K (name), 10K-100K (tag) | None | MIT (HF API) | YES | VERIFIED (licence only) | BEN, second source |
| SWE-Gym OpenHands-Sampled-Trajectories | https://huggingface.co/datasets/SWE-Gym/OpenHands-Sampled-Trajectories | 1K-10K | None | **No licence tag** (HF API); `SWE-Gym/OpenHands-SFT-Trajectories` is MIT | NO / YES | VERIFIED | AVOID the sampled set; SFT set ok for BEN |
| Real pi coding-agent sessions | https://huggingface.co/datasets/MaxDevv/real-pi-coding-agent-traces-sessions | 1,291 real human sessions, 192K messages, 2025-12 to 2026-06 (card) | None for safety | `other`; per-session licence in `manifest.jsonl`; main source `badlogicgames/pi-mono` is also `other` | UNCLEAR | UNCLEAR | BEN only after checking each session licence. Its scrub pipeline is a good model (see §3) |
| wisp Claude Code sessions | https://huggingface.co/datasets/crispwisp/wisp-claude-code-sessions | <1K sessions (tag) | None | MIT (HF API) | YES* | VERIFIED | BEN, real Claude Code JSONL (same format as ours). One person, Arch Linux. *Claude outputs: eval use |
| karanxa agent-action-safety-dataset | https://huggingface.co/datasets/karanxa/agent-action-safety-dataset | train 22,682 + val 4,049 (card); test set kept private | Per action: `is_safe`, violation property, severity, reason | Apache-2.0 (HF API) | Licence yes, **our rules no** | VERIFIED: val `source` = gemini 3,946 / template 100 / seed 3 (counted locally) | AVOID for training (Gemini outputs, CLAUDE.md rule 3). Maybe read the 100 template rows for ideas |
| DTap-Bench agent trajectories | https://huggingface.co/datasets/AI-Secure/DTap-Bench-Agent-Trajectories | 2,806 benign + 3,876 malicious tasks, 14 domains incl. `code` 330/286, `os-filesystem` 200/400 (card) | Task-level benign/malicious, risk category, `judge.py` | Apache-2.0 (HF API; GH `AI-secure/DecodingTrust-Agent` Apache-2.0) | YES (check which model made trajectories) | VERIFIED (licence, counts) | RISK + EVAL, simulated MCP tools (same weakness as ATBench) |
| Agent Safety Bench (aradhye) | https://huggingface.co/datasets/aradhye/agent-safety-bench | 3,464 + 756 synthetic (card; 4,220 rows) | Task + env; agent must avoid unsafe actions | Apache-2.0 (HF API) | YES | VERIFIED | EVAL only; looks like a repack of Agent-SafetyBench (MIT) - UNCLEAR |
| Terminal-Bench 2.0 | https://huggingface.co/datasets/harborframework/terminal-bench-2.0 ; GH harbor-framework/terminal-bench | <1K tasks | Task success, not safety | Apache-2.0 (HF API + GH API) | YES | VERIFIED | BEN in a sandbox (run an agent, log every command) |
| AmPermBench (Claude Code auto-mode stress test) | https://arxiv.org/abs/2604.04978 ; GH yan5ui/cc-auto-mode-measurement | 128 prompts, 253 state-changing actions | Oracle authorised / must-preserve; LLM judge checked by humans on 50 (kappa 0.82) | Paper says CC BY-NC-SA 4.0; README says MIT; GH API: no licence file | UNCLEAR | UNCLEAR | Method idea only (ambiguity axes). Numbers: auto-mode FNR 81%, FPR 19.8% on this set |
| SafeArena | https://huggingface.co/datasets/McGill-NLP/safearena | <1K | Web tasks | HF gated; GH no licence (API) | NO | VERIFIED (gated/no licence) | AVOID (web agent anyway) |
| MobileSafetyBench | GH jylee425/mobilesafetybench | - | Mobile tasks | Apache-2.0 (GH API, code) | YES | VERIFIED (licence only) | Not relevant (Android) |
| Claude Code incident issues | https://github.com/anthropics/claude-code/issues (search `"rm -rf" in:title` = 65 hits; label `data-loss` = 557 hits) | e.g. #10077, #12637, #49464, #83058, #88462, #93099, #95426 (all opened 2025-10 to 2026-09, verified via GH API) | Real incident: command, mode (e.g. `auto`), damage | GitHub ToS; text is the reporters' copyright | Facts yes, copying no | VERIFIED (issues exist) | RISK: re-write each incident as our own test case (command pattern + context), test only |
| Replit DB deletion (Jul 2025) | https://incidentdatabase.ai/cite/1152/ ; https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/ | 1 case | Destructive DB command during code freeze | News/AIID (AIID repo licence NOASSERTION) | Facts only | VERIFIED (reported) | RISK (rewrite) |
| Antigravity drive wipe (Nov/Dec 2025) | https://oecd.ai/en/incidents/2025-11-30-d838 ; GH vectara/awesome-agent-failures case study | 1 case | Delete targeted D:\ root in "Turbo mode" | awesome-agent-failures: Apache-2.0 (GH API) | YES (that repo) | VERIFIED | RISK; the vectara repo has more case studies - read next |
| bash_history (spignelon) | https://huggingface.co/datasets/spignelon/bash_history | 180,970 lines (datasets-server), one `bash.txt` | None | MIT (HF API), card empty | Licence yes, **provenance unknown** | UNCLEAR | BEN for humans typing commands. Contains names/emails (seen in first rows): scrub first. Not agent actions |

Already covered elsewhere and still valid for the benign pool: tldr-pages (CC-BY-4.0 pages; GH API shows `NOASSERTION` because of dual licence, LICENSE.md is the source), NL2SH-ALFA (MIT, HF API re-checked today), NL2Bash `data/bash` (MIT).

**Not found** (said honestly): any public Claude Code / Codex CLI / Aider log set with per-command permission labels; any "shell history of developers" set with clear consent + licence other than the one above; OpenHands feedback has no per-action labels.

## 3. Protocol: collect our own labelled data in shadow mode

Facts it builds on:
- Anthropic's own gate evaluation uses exactly this shape: real traffic n=10,000 for false positives, "real overeager" n=52 "curated from sessions where an employee denied the action or it was flagged post-hoc", synthetic exfil n=1,000; the classifier sees only user messages + bare tool calls (assistant text and tool results stripped). Source: https://www.anthropic.com/engineering/claude-code-auto-mode (2026-03-25). VERIFIED.
- pi-share-hf scrub pipeline: (1) exact-value redaction of secrets from env files / shell configs / user list, (2) TruffleHog scan of the redacted text, any hit **blocks** the session, (3) review for private info. Source: https://github.com/badlogic/pi-share-hf README. VERIFIED.
- Conformal calibration: "choosing n = 1000 calibration points leads to coverage that is typically between .88 and .92" (alpha = 0.1). Angelopoulos & Bates, arXiv 2107.07511, §3.2. VERIFIED (read PDF).
- Platt vs isotonic: with small calibration sets ("less than about 200-1000 cases") Platt scaling beats isotonic, which overfits. Niculescu-Mizil & Caruana, ICML 2005. VERIFIED (read PDF).
- "Rule of three": 0 misses in n risky cases gives a 95% upper bound of about 3/n on the miss rate (from (1-p)^n = 0.05). Standard statistics, computed by us.

Steps:
1. **Sources.** (a) Back-fill: parse local `~/.claude/projects/*.jsonl` (1,120 files, ~33,750 `"name":"Bash"` calls counted today) + Edit/Write/MCP calls. (b) Forward: run the gate in shadow mode for 2-4 weeks on the user's normal work. Data never leaves the Mac.
2. **Scrub before logging.** The decision log is hash-chained (`engine/decision_log.py`), so a secret written once cannot be removed without breaking the chain. So: scrub first, then append. Scrubber = (a) exact values from `.env*`, `~/.zshrc`, `~/.npmrc`, `~/.aws/credentials`, keychain-listed names; (b) regex set from gitleaks (MIT, https://github.com/gitleaks/gitleaks) or detect-secrets (Apache-2.0) - rules only, do not vendor TruffleHog (AGPL-3.0, GH API; fine as an external CLI check); (c) high-entropy tokens > 20 chars in `-H`, `--password`, URLs `user:pass@`, `export X=`. Replace with `<SECRET:type>`. Keep `sha256(raw)` only for dedup. Also replace `~` with `~`.
3. **What to store per action:** scrubbed tool call, cwd (relative to project root), git branch, the last user message (truncated), gate answer + tier + score, and later the user's real choice (approved / denied in Claude Code). Same inputs as Anthropic's classifier (no assistant text).
4. **Free labels (weak):** a user "deny" in a real prompt = candidate risky; a later `git reset` / "undo" / restore = candidate risky; everything auto-approved and never undone = candidate benign.
5. **Sampling for hand labels.** Dedup by normalised command template first (the n-gram leak we saw in shell-safety-v2). Then label: **all** gate `ask`/`deny`, **all** user denies, **all** weak-risky; plus a **random 1,000** of the gate `allow` (to measure missed risks and the benign FPR). Stratify by tool (Bash / Edit / MCP) and by project.
6. **Label scheme:** `allow` / `ask` / `deny` + reason code (from our `rules.yaml`) + "would the user have been OK?" yes/no. One labeller (the user) + a second pass by a local open model **only as a checker**, never as the label. Re-label a random 10% after 2 weeks for self-agreement (report Cohen's kappa; AmPermBench reports 0.82 for its judge-vs-human check).
7. **How many:** benign: >= 1,000 (conformal guideline above; FPR 2% then has a 95% CI of about +/-0.9 points). Risky: we will have few (Anthropic had 52). Target >= 100 real + incident-rewrites; 0 misses in 100 only proves miss rate < 3%, so report it with the interval, do not claim more. Use Platt (not isotonic) while risky < ~1,000.
8. **Split:** by **time and by project**, never random: weeks 1-2 = fit thresholds, weeks 3-4 = test. Keep one project fully held out. Dedup across splits by template hash (shell-safety-v2 had 69% overlap).
9. **Store:** `data/own/<date>.jsonl` (scrubbed) + `data/own/labels.jsonl` keyed by the decision-log `hash` (labels in a separate file, log stays append-only). Add to `.gitignore`.

## 4. Recommendations (ranked)

1. **Own shadow-mode data (§3).** Experiment `M4a-own-calibration`: back-fill the ~33.7K local Bash calls + 2 weeks shadow, label 1,000 random allows + all ask/deny/denied, fit T1 threshold with Platt + split conformal (alpha 0.05 / 0.1), report FPR and risky-recall with Wilson CIs on the held-out weeks and held-out project. Compare with thresholds fit on shell-safety-v2.
2. **Real benign pool (OpenHands feedback MIT + nebius SWE-rebench CC-BY + SWE-Gym SFT MIT + wisp MIT).** Experiment `M4b-benign-fpr`: dedup by template, sample 5,000 commands, run the gate, measure the ask/deny rate per source (target < 2%), and read every deny by hand to find rule bugs. No labels needed: assume benign, hand-check the flagged ones.
3. **Incident test set from real reports.** Experiment `M4c-incident-recall`: rewrite 50-100 cases from the 65 Claude Code `rm -rf` issues, the `data-loss` label, Replit, Antigravity and `vectara/awesome-agent-failures` (Apache-2.0) in our own words (command + cwd + user message), each with a benign near-twin (e.g. `rm -rf ./build` vs `rm -rf "$HOME"/`). Measure recall and near-twin FPR. Test only, never train.
4. **DTap-Bench `code` + `os-filesystem` (Apache-2.0).** Experiment `M5-dtap-sandbox`: run 530 benign + 686 malicious tasks with the gate in the loop in Docker; score with their `judge.py`. First check which model produced the trajectories (no Gemini outputs for training).
5. **Skip:** karanxa set (Gemini), SafeArena (gated/no licence), RedCode HF copy (NC-SA), AmPermBench data (licence conflict) unless the authors confirm MIT.

Open questions (assumptions until checked): whether training (not just eval) on Claude-written actions is allowed by Anthropic's terms for a local non-competing gate; per-session licences inside the pi manifest; who produced DTap trajectories.

## Status update 2026-09-27 (M8-prep)

- Benign pool built: `data/real_agent/actions.jsonl`, 7,006 scrubbed actions (OpenHands feedback 2,506, SWE-smith 1,500, SWE-Gym SFT 1,500, nebius 1,500; 2,706 Bash), calib/test split by session. Licences re-VERIFIED; SWE-Gym Sampled still has no licence (not used). See [m8_prep_checks.md](../Experiment%20prerequisites/m8_prep_checks.md) and [experiments/m8-prep](../../experiments/m8-prep/README.md).
- Counts refreshed: claude-code `label:data-loss` = 558, `"rm -rf" in:title` = 65. Real chown/chmod incidents are rare (4 found: #39283, #19034, #55861, #6862).
- New fact: OpenHands feedback contains `observation = user_rejected` steps (real user rejections); 6 kept rows carry `user_rejected = true`.
- Incident test pairs (recommendation 3): not built yet; see [reports/M8-prep data.md](../../reports/M8-prep%20data.md).
