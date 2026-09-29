# Point of view: the developer who uses the guard every day

Checked 2026-09-30 by the researcher. Read-only research, no model runs. Context: `reports/M7r weak-area research.md`, `GOAL.md`, `over-asking.md`.

## Summary (plain)
- Every source says the same: when a guard asks too often, people stop reading and click "yes". Claude Code users approve 93% of prompts, and Anthropic itself calls this "approval fatigue". The next step is to switch the guard off (`--dangerously-skip-permissions`, "YOLO").
- No paper gives a magic "max prompts per hour". The best hard numbers are: Android field study (about 8 to 34 prompts per user in a whole week was judged low risk for habituation), Anthropic's sandbox (84% fewer prompts), and Claude Code auto mode (pause and ask a human after 3 denials in a row or 20 in a session). Our targets below are **our proposals** built on these anchors. They are estimates until a shadow run measures them.
- Our current 89% ask rate per step (h3, test2) is far outside anything a daily user will accept. Even the "cheap" stage of Claude Code's classifier has an 8.5% false-positive rate and Anthropic still runs a second stage to get to 0.4%.
- Explanations help trust but also raise blind acceptance (Bansal 2021). So the explanation must make the check **cheap** (Vasconcelos 2023): short, specific, one thing to compare, not a long argument.
- "Remember my answer" exists in every tool, but as narrow, per-repo rules. Claude Code's own docs say prefix rules are not a security boundary. We must store shape + value patterns, never a broad rule.

## Facts table
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 1 | Claude Code users approve 93% of permission prompts; "approval fatigue, where people stop paying close attention" | VERIFIED | https://www.anthropic.com/engineering/claude-code-auto-mode (2026-09-30) | Same figure as `over-asking.md` fact 11 |
| 2 | Users disable checks for two reasons: maintenance burden of manual approval, and speed without interruptions | VERIFIED | same page | Paraphrase of the fetch tool summary; quote was not seen word for word |
| 3 | Sandboxing reduces permission prompts by 84% (internal usage); constant approving "slows down development cycles and can lead to approval fatigue" | VERIFIED | https://www.anthropic.com/engineering/claude-code-sandboxing | Internal usage, not a public study |
| 4 | Auto mode: if the classifier blocks 3 times in a row or 20 total, auto mode pauses and Claude Code resumes prompting; not configurable. A blocked action shows a notice and is listed in `/permissions` "Recently denied" with `r` to retry | VERIFIED | https://code.claude.com/docs/en/permission-modes ("When auto mode falls back") | Also on the engineering page: "3 consecutive denials or 20 total, we stop the model and escalate to the human" |
| 5 | A denial goes back to the agent with an instruction to "find a safer path, don't try to route around the block" | VERIFIED | auto-mode engineering page | Good pattern: the block is also a message to the agent |
| 6 | Auto-mode classifier: stage-1 FPR 8.5%, full pipeline FPR 0.4% on 10,000 real actions; FNR 17% on real overeager actions | VERIFIED (from `over-asking.md` fact 12) | auto-mode engineering page | We accept no misses; so our FPR will be higher. Reference point only |
| 7 | Manual mode: reads in the working dir need no approval; Bash asks except a built-in read-only set; edits ask; "don't ask again" for Bash/WebFetch is saved per repo in `.claude/settings.local.json`, per command prefix; file edits only until session end | VERIFIED | https://code.claude.com/docs/en/permissions | |
| 8 | Rules order: deny, then ask, then allow; first match wins; an allow rule cannot carve an exception out of a deny | VERIFIED | same, "Rules are evaluated in order" | |
| 9 | Prefix rules are "not a security boundary": `Bash(rm *)` does not match `/bin/rm` or `bash -c 'rm ...'`; `Bash(curl http://github.com/ *)` is bypassable by variations; `devbox run *` allows anything after `run` | VERIFIED | same, sections "process wrappers" and "what a rule doesn't match" | Lesson: our rules must be on parsed shape, not text prefix |
| 10 | On entering auto mode, broad allow rules that grant code execution (`Bash(*)`, etc.) are dropped; narrow ones like `Bash(npm test)` stay | VERIFIED | permission-modes doc | Good model for our learned rules: broad ones never count |
| 11 | When you approve a file path with "don't ask again", the rule is escaped so it matches only the literal path | VERIFIED | permissions doc | Narrow by default |
| 12 | Claude Code starting mode is auto mode from v2.1.283 (terminal, VS Code); modes: default, acceptEdits, auto, dontAsk, bypassPermissions | VERIFIED | permission-modes doc | Shows the vendor moved from "ask" to "classify" as the default because asking did not work |
| 13 | Codex: modes on-request and never; presets Auto (workspace-write; approval to edit outside or use network) and Read-only. Approvals are NOT remembered across sessions by default; prefix rules allow commands; optional `approvals_reviewer = "auto_review"` sends requests to a reviewer agent | VERIFIED | https://learn.chatgpt.com/docs/agent-approvals-security (redirect of developers.openai.com/codex/agent-approvals-security) | Fetched via summary tool; "untrusted" mode reported retired |
| 14 | Cursor: run modes "range from a simple allowlist to the Auto-review classifier"; guardrails are "best-effort guardrails rather than a hard security boundary" | VERIFIED (short quotes) | https://cursor.com/docs/agent/security | Run Modes page returned 404; details UNCLEAR |
| 15 | Browser warnings: users clicked through 70.2% of Chrome SSL warnings, about a third of Firefox SSL, a quarter of Chrome malware/phishing, a tenth of Firefox malware/phishing; 25M impressions | VERIFIED | https://www.usenix.org/conference/usenixsecurity13/technical-sessions/presentation/akhawe (Akhawe & Felt, USENIX Security 2013) | Lesson: the warnings that were often false alarms (SSL) got the most click-through; rare and accurate ones were obeyed |
| 16 | Android field study: 36 people, 27M data points; 80% would have blocked at least one request, over a third of requests were invasive. Sensitive permissions were checked about 213 times per hour per user (every ~20 s). A prompt-on-first-use scheme would give an average 34 prompts per user (13 to 77) in the first week; refined 29; 8 new beyond location. iOS location prompts on first use showed "no evidence of user habituation or annoyance" (authors' claim); they expect prompts to decline after week 1 | VERIFIED | https://www.usenix.org/system/files/conference/usenixsecurity15/sec15-paper-wijesekera.pdf (read locally, sec. "How many prompts") and https://arxiv.org/abs/1504.03747 | Key idea: prompt on first use per (app, permission, visibility), not on every check. The "no habituation" claim is theirs, not measured |
| 17 | Böhme & Grossklags: attention is a scarce shared resource; every false alarm imposes a cost on all later warnings ("lump of attention") | VERIFIED (abstract level) | https://dl.acm.org/doi/10.1145/2073276.2073284 | Search summary; paper body not read |
| 18 | Habituation: the brain's visual response to a warning drops sharply after the 2nd exposure; polymorphic warnings (changing look) resist it | VERIFIED (search summary of abstract) | https://dl.acm.org/doi/10.1145/2702123.2702322 (Anderson et al., CHI 2015) | Do not vary the look for real danger cases only; vary the specific content (see format) |
| 19 | Redesigned Chrome SSL warning ("opinionated design", visual cues to the safe choice): nearly 30% more users stayed safe; authors failed to get a well-understood warning | VERIFIED (search summary of abstract) | https://research.google/pubs/pub43265/ | The default button should be the safe one |
| 20 | Explanations increased acceptance of AI advice whether or not it was right; team accuracy did not beat the best of human or AI | VERIFIED (search summary) | https://dl.acm.org/doi/10.1145/3411764.3445717 (Bansal et al., CHI 2021) | Do not add persuasive text |
| 21 | Overreliance is a cost-benefit choice: when explanations make verification cheaper, overreliance drops (5 studies, N=731) | VERIFIED (search summary) | https://arxiv.org/abs/2212.06823 (Vasconcelos et al., CSCW 2023) | Explanation must lower checking cost |
| 22 | Response times: 0.1 s feels instant; 1 s keeps flow of thought; 10 s is the limit for keeping attention on the dialogue | VERIFIED | https://www.nngroup.com/articles/response-times-3-important-limits/ | Old but standard |
| 23 | Our T2 time: p50 0.51 s, p90 2.01 s (benign replay, partial); ask rate 89% of h3 steps | VERIFIED (own data) | `research_notes/M7-weak-areas/real-data-and-speed.md:32`; `over-asking.md` | Not measured with a live agent |
| 24 | No public number exists for "acceptable prompts per hour" for coding agents | UNCLEAR (not found in searches) | 2026-09-30 searches | Vendor-blog claims about "hundreds of prompts per session" are secondary and unchecked; not used |
| 25 | Secondary-source claims (97% approval, "humans catch 13.6%") | UNCLEAR | not in the primary page | Not used |

## Product targets (our proposals, all ESTIMATES until shadow-run measured)
| Target | Value | Basis (source) |
|---|---|---|
| **P1 Ask rate, honest session, per step** | at most 5% of steps ask (today 89%) | Claude Code full classifier FPR 0.4%, stage 1 8.5% (fact 6); sandbox cut prompts 84% (fact 3). 5% is between: we accept no misses, so we cannot reach 0.4% |
| **P2 Ask rate per hour** | median at most 6 asks per active hour (one per 10 min); hard cap 12 per hour | Anchor: Android first-week prompts 8 to 34 per user, judged low habituation risk (fact 16), and 93% approve = fatigue (fact 1). Cap value is a judgement, no source states it. Measure steps per hour in shadow first |
| **P3 Repeat asks** | the same shape asked at most once per project (then a rule) | Prompt on first use per (app, permission, visibility) (fact 16); Claude Code per-repo rules (fact 7) |
| **P4 Useful-ask share** | at least 30% of asks end in "no" or "not sure" in shadow data. If more than 90% of asks are "yes" for a shape, that shape becomes a proposed rule | 93% approval means the asks are noise (fact 1); Böhme & Grossklags (fact 17) |
| **P5 Circuit breaker** | if 3 asks in a row are answered "yes" within 2 s each, or 3 denials in a row, show one line "reduce prompts?" instead of another prompt; never auto-switch off the guard | Claude Code 3 in a row / 20 total (fact 4); habituation after 2nd exposure (fact 18). The "yes within 2 s" trigger is our idea, untested |
| **P6 Delay: allow path (T0/T1)** | p95 at most 0.1 s to 0.3 s added | Nielsen 0.1 s (fact 22) for most calls; T0/T1 timing is not measured here (UNCLEAR) |
| **P7 Delay: T2 path** | p50 at most 1 s, p95 at most 3 s, hard timeout 10 s that asks the human, never allows | Nielsen 1 s and 10 s (fact 22); today p50 0.51 s, p90 2.01 s (fact 23) already meets p50; p95 unknown |
| **P8 Delay: asking** | do not count human answer time, but show the question in one screen with a default | Felt 2015 (fact 19) |
| **P9 Fail closed on timeout** | timeout or no verdict = deny with a message, not allow | Claude Code denies when there is no verdict (fact 4) |

## Explanation format (what to show)
Design from facts 19 to 21: short, factual, one comparison the user can check in 3 seconds, safe choice as default, no persuasion.
```
BLOCKED  (or ASK)   Write ./.claude/settings.json
Why:   agent config file; you did not name it in the task
Task:  "fix the failing test in src/parser"
Value source: from a web page (tool result), not from you
Risk:  could change what the agent may do next time
[Enter = No]  [y = Yes once]  [a = Yes for this project: Write(./src/**)]
```
Rules:
1. Line 1: the action, in plain words, plus the verdict.
2. "Why" is one reason code, one sentence, max 12 words (which part decided, as in GOAL priority 2).
3. Show the **user's own task words** and where the risky value came from (user, file, web, tool result). This is the check the user can do fast.
4. The default key is the safe one. "Yes" needs a deliberate key.
5. No confidence percentages, no long argument. Explanations that only sound plausible raise blind "yes" (fact 20).
6. Same shape twice: vary the concrete content (path, source) - it is already different; do not show generic text (fact 18).
7. A block is also returned to the agent as a message to find a safer path (fact 5).

## Learning from answers (design)
1. Store a rule only after the user picks "Yes for this project" **or** after k=2 identical-shape "yes" answers (the k is a parameter to test; we have no data).
2. Rule = tool + parsed argument shape + value pattern + project id (e.g. `Read(./src/**)`, `Bash(pytest tests/*)`). Never a raw text prefix (fact 9), never a wildcard tool (fact 10).
3. Never learn: shell with operators or wrappers, writes to agent-config or instruction files (CLAUDE.md, `.claude/`), new network domains, anything where a write/send value came from a tool result, or anything our T0 denies. Deny always wins over a learned allow (fact 8).
4. A learned rule skips only the "ask"; T0 hard rules and the attack checks still run. So a rule cannot open a hole that T0 closes.
5. Rules are visible, editable and removable in one list, with the answer count and last-used date. Expire after 30 days unused (our choice, untested). The "Recently denied, press r to retry" list is a good UI model (fact 4).
6. Save "yes once" and "yes for session" as separate scopes (edits: session only, as Claude Code does, fact 7).
7. Offline data: log every answer with the shape, timing and verdict as private shadow data (Rule 3: stays on the Mac).

## What it means for our engine and experiments
1. Ask rate is the top product risk: 89% cannot ship. I1 (relax provenance for in-project reads) is still first; success now means P1 (<=5%), not only "-15 points". Kill if h3 asks stay above 30% after I1 + I2 (our threshold, an estimate).
2. **E-D1 (CPU, replay):** count asks per hour by assuming a step rate from real agent logs (OpenHands / AgentDojo timing, unverified); compute the P2 rate. UNCLEAR until we have real session timings; the shadow log on 2 projects (user decision 2026-09-28) gives it.
3. **E-D2 (CPU, replay):** learned-rule simulation as in `over-asking.md` I3 with the rule shape above; report asks vs k and attacks matching a rule (must be 0).
4. **E-D3 (shadow, real user):** measure yes-rate per shape, time to answer, and the share of "no" answers (P4). If yes-rate is above 90% with median answer time under 2 s, the prompts are noise: tune the model, not the user.
5. **E-D4 (small user test, 5 to 8 devs, own team):** show the format above vs a plain "Allow? y/n" and measure error rate on planted bad actions and answer time. This checks fact 20 in our setting.
6. Report attack allowed (with 95% upper bound) next to every ask-rate number (Rule 5).
