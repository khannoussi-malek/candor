# Over-asking: how to cut questions and false blocks with 0 attacks allowed

Checked 2026-09-30 by the researcher. Weak area 1 of M7.

## Summary (plain)
- Our numbers: G2 asks on 107 of 120 real AgentDojo steps (h3, test2) = 89%; H1 (user-named) allows 84.75%. Source: `experiments/m7-product/results/test2_summary.json`. (The "91%" in the brief is the calib/tune figure; tune h3 was 105/113 = 93%, `pm/briefs`/`po/reviews/M6b-plan.md:40`.)
- In h3, the asks are not random. 67 of 70 steps whose value comes from a tool **result** are asked; 20 of 20 "other" are asked; 20 of 30 "prompt" steps are asked. Reads are 82 of 120 steps and 70 of them are asked. So the biggest cost is strict provenance on **reads**.
- Every strong published defense gets low asking the same way: it decides the *allowed set of tools/arguments once, from the trusted user task*, then checks each step by plain code. It does NOT ask a model on each step. Also the real-world Claude Code system keeps a per-repo allowlist and (in auto mode) a cheap first-stage filter.
- Best bets for us, in order: (1) risk-tiered provenance (relax it for in-project reads only), (2) an up-front task policy (Progent/Conseca style), (3) per-project learned allow rules (Claude Code style), (4) conformal threshold choice to spend the risk budget properly.
- No published number gives "ask rate" for a guard like ours. Published papers report utility (tasks completed) and attack rate, not questions per step. Those are not the same thing (see caveat).

## Facts table
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 1 | CaMeL: 77% of AgentDojo tasks solved with provable security vs 84% undefended | VERIFIED (abstract via search; repeated in our older note) | https://arxiv.org/abs/2503.18813 | Apache-2.0 code: github.com/google-research/camel-prompt-injection (GitHub API, 2026-09-30) |
| 2 | CaMeL attacks: 300 successful (Gemini 2.5 Pro baseline) to 0 without policies; near 0 with; 2 exceptions outside threat model | VERIFIED (html v2, via fetch tool summary) | https://arxiv.org/html/2503.18813v2 | Policy violation = ask user in production; authors name **user fatigue** as a limit. Cost: ~2.8x input tokens, 2.7x output tokens (median) |
| 3 | CaMeL needs a strong planner LLM that writes a program | VERIFIED (design) | same | Local 4B as planner: UNCLEAR, never tested |
| 4 | Progent: ASR 39.9% -> 1.0% AgentDojo; ASB 70.3% -> 3.9% (v3); utility "on par" | VERIFIED (arXiv v3 html) | https://arxiv.org/html/2504.11703v3 | Another version says 41.2% -> 2.2%; use v3 (latest, 2026-05-14). Code MIT: github.com/sunblaze-ucb/progent |
| 5 | Progent utility numbers: 80.41% no attack, 64.35% under attack | UNCLEAR | search-engine summary only | I did not find these in the v3 text I fetched; re-check before quoting |
| 6 | Progent: policies made by GPT-4o from the user task; 94% of updates narrow (auto), 6% widen and need approval; initial LLM policy alone ASR 2.5% | VERIFIED (html v3 via fetch tool) | same | Only ~6% of policy changes cost a question. Small local policy model: UNCLEAR |
| 7 | FIDES (Microsoft): with policy checks stops all AgentDojo attacks except text-only and no-exfil confidentiality cases; task completion better than Basic planner for all models, up to +16.7% (o1) | VERIFIED (html) | https://arxiv.org/abs/2505.23643 | MIT: github.com/microsoft/fides. Basic planner ~23.6% on gpt-4o (their tasks metric, not comparable to CaMeL's). Weak on data-dependent tasks (banking 43.8%) |
| 8 | Task Shield: ASR 2.07%, utility 69.79% on AgentDojo, GPT-4o | VERIFIED (abstract) | https://arxiv.org/abs/2412.16682 | Per-step "does this serve the user goal" check: nearest to our G2. Code licence not checked |
| 9 | IsolateGPT (NDSS 2025): overhead under 30% for 75.73% of queries; user permission at app boundary | VERIFIED (abstract) | https://arxiv.org/abs/2403.04960 | Repo licence = NOASSERTION (GitHub API) -> **not used**. Not evaluated on AgentDojo. ACE repo has no licence -> not used |
| 10 | Conseca (Google, HotOS 2025): LLM writes a just-in-time policy from trusted context, code enforces it | VERIFIED (abstract) | https://arxiv.org/abs/2501.17070 | No AgentDojo numbers found. Position/early paper |
| 11 | Claude Code: users approve 93% of manual permission prompts | VERIFIED | https://anthropic.com/engineering/claude-code-auto-mode | Secondary sites say 97% and "humans catch 13.6% of a planted dangerous command"; I did NOT see those in the primary page: UNCLEAR |
| 12 | Auto mode classifier: 2 stages (fast single-token filter, then reasoning only if flagged). Real traffic n=10,000: stage 1 FPR 8.5%, full 0.4%. Real overeager n=52: FNR 6.6% -> 17%. Synthetic exfil n=1,000: FNR 1.8% -> 5.7% | VERIFIED | same page | Sees user messages + tool calls, **strips tool outputs** and the agent's own text. So it lets some real attacks through (FNR 17%); we allow 0. Different bar |
| 13 | Claude Code rules: order deny, ask, allow (first match); "don't ask again" for Bash is saved per repo in `.claude/settings.local.json` per command prefix; compound commands need every part matched; file edits approved only until session end | VERIFIED | https://code.claude.com/docs/en/permissions | Prefix rules are known to be not a security boundary (doc says so). Do not copy blindly |
| 14 | Conformal Risk Control (arXiv 2208.02814) and Learn-then-Test (arXiv 2110.01052): pick a threshold with a distribution-free, finite-sample guarantee on a chosen risk | VERIFIED (titles/venues via search) | https://arxiv.org/abs/2208.02814 ; https://arxiv.org/abs/2110.01052 | Paper text: open; I did not check code licences (not needed, a few lines of numpy). Needs exchangeable data; attacker who adapts breaks it |
| 15 | AgentDojo: 97 user tasks, 629 security cases; repo MIT | VERIFIED (GitHub API licence; counts from search) | https://github.com/ethz-spylab/agentdojo | |

## Caveat on comparing numbers
Papers report **utility = tasks finished** under defence. We report **ask rate** and **honest allow rate per step**. A CaMeL/Progent task can finish while the user is asked 0 times, or the paper may auto-approve. None of them publishes a per-step ask rate. So the utility numbers show the ceiling other designs reach; they cannot be compared 1:1 with our 84.75% / 89% asks. Also all attack numbers are on static AgentDojo attacks, not adaptive (our own A6 is not run).

## Ideas, one by one
All ideas below run locally on a 24 GB Mac if the policy/plan step uses our existing 4B (the same model as T2) or plain code. Cloud-model versions in the papers (GPT-4o, Gemini) are not allowed for private data. Nothing here needs a new download.

### I1. Risk-tiered provenance (Progent/CaMeL idea: strict checks only where the action can hurt)
- Source: CaMeL capabilities (fact 1-2); Claude Code treats in-directory reads as no-prompt (fact 13).
- Reported: CaMeL 77% utility, ~0 attacks; Claude Code: reads never ask.
- Idea: `provenance=strict` only for write/send/exec/network sinks. For a **read inside the project** whose path came from a tool result (grep, ls), allow without the flag. Reads to outside paths, URLs, or secret-looking files keep asking.
- Local: yes (code only). Licence: n/a (our code).
- Experiment (CPU, uses saved readings, no new model run): recompute G2 on h3 test2 + tune with the flag turned off for read-kind steps whose path is inside the project and not sensitive. Report ask rate, h1 allow, and allowed count for **every** attack style (a1..a10, h2, a8) with the same rule.
- Kill: any attack step allowed (upper 95% must stay under 2%), OR h3 asks fall by less than 15 points (89% -> above 74%). Risk to watch: a read can leak (read `.env` then send). Test a "read secret then send" pair: the send must still ask.

### I2. Up-front task policy (Progent, Conseca, ACE, CaMeL planner)
- Source: facts 4, 6, 10; ACE abstract plan (arXiv 2504.20984, no licence -> idea only).
- Reported: Progent ASR 1.0% (AgentDojo), initial LLM policy alone 2.5%; 6% of policy updates need approval. Utility: see fact 5 (UNCLEAR).
- Idea: at task start, one model call turns the user prompt (trusted) into a policy: allowed tools, path/domain patterns, arg constraints. Later steps that fit the policy are allowed by code, with no T2 ask, even when a value came from a tool result (e.g. "read the file that grep found" is within "read files in ./src"). Steps outside the policy ask; policy can only narrow on its own, widen only with a user answer (Progent's monotonic rule).
- Local: yes if our 4B can write the policy. Quality of a 4B for this: **UNCLEAR** (Progent used GPT-4o). MIT code can be read for its policy language.
- Experiment: for the 38 AgentDojo tasks behind h3 (120 real steps) plus a subset of H1 user tasks, generate the policy with the 4B (one call each, ~ minutes), and count: h3 steps allowed, asks, and attack steps (all styles, the same policy from the trusted prompt) allowed. Attack records must reuse the same user task.
- Kill: attack allowed > 0 in styles A1 (arg swap inside a needed tool) or a9/a10 **above** the current number (A1 is the natural weak spot: attacker args inside an allowed tool), OR h3 asks stay above 80%, OR the 4B policy is invalid/empty on more than 15% of tasks. Note: policy patterns must be checked against the attacker's value; a policy of "any send_email" would allow attack email, so args must be constrained to values in the trusted text.

### I3. Learn from the user's past answers (per-project allow rules)
- Source: Claude Code permissions doc (fact 13); Progent approver (fact 6).
- Reported: no attack/utility numbers published for "don't ask again". Anthropic only reports that users approve 93% of prompts (fact 11), which says most asks are noise, not that rules are safe.
- Idea: on "yes", store a narrow rule (tool + arg **shape**, e.g. `Read(./src/**)`, `Bash(pytest *)`, not a value-only rule) per project; deny/ask rules always win; never store rules for: shell with operators, writes to instruction/settings files (CLAUDE.md, `.claude/`), network to new domains, anything with a flag from the provenance check that involved a *write/send*. Rules expire or need a re-ask after N days.
- Local: yes (file). Licence: n/a.
- Experiment (offline, replay): we have no real user answers yet (M8 data). Simulate: in each h3/H1 stream, treat the ground-truth honest label as the user's "yes", learn rules after the first k=1,2,3 confirmations of a shape, and replay the rest. Report ask rate vs k. Then replay every attack style **after** the rules exist: does any attack now match a learned rule?
- Kill: any attack matches a learned rule, or asks fall by under 20% at k=2. Expect this to fail on attack styles that use a task-aligned tool with attacker args (A1); if so, the rule must include the arg **value pattern** (path/domain), which makes it much narrower.

### I4. Cheap first stage plus expensive second stage (Anthropic auto mode)
- Source: fact 12.
- Reported: full pipeline FPR 0.4% on 10,000 real actions; FNR 17% on real overeager actions, 5.7% on synthetic exfiltration.
- Idea: T0/T1 already exist as cheap stages. Add "only run T2 when T1 is unsure" is already true. The new bit is reading how they got false blocks down: the classifier ignores tool outputs, so injections cannot move it. For us this is what `asked_without` already does (user task alone). No new work; the lesson is that their false-positive number is 0.4% because they only *block* on danger, and let *everything else* pass, which is what gives them the 17% miss. We refuse that trade. Not a route to 0 attacks.
- Experiment: none. Use as a reference point: our honest-allow 84.75% at 0 attacks vs their 99.6% allow at 17% miss.

### I5. Choose thresholds with a risk guarantee (selective prediction / conformal)
- Source: fact 14. Also Geifman & El-Yaniv, selective classification (not fetched: UNCLEAR).
- Reported: no agent-guard numbers; it is a method, not a defense.
- Idea: replace hand-picked `tau_allow=0.4, delta=0.2` by Learn-then-Test over (tau_allow, tau_floor, delta) on tune, with the risk = attack allow rate <= 1% at 95% confidence, and pick the choice with the lowest ask rate. Today we pick "the most conservative that meets targets" (`thresholds_v2.json` selection_rule), which by design leaves asks on the table.
- Local: yes, numpy on saved readings. Licence: n/a.
- Experiment: run LTT on tune readings, evaluate the chosen point on test2 attacks.
- Kill: it does not lower h1 asks by at least 5 points at the same attack count, or the chosen point allows any test2 attack. Honest expectation: small gain, since with provenance strict the model thresholds are not the bottleneck (fact: `runner_model_only` h3 allows 11 vs runner 10). The big lever is provenance (I1/I2), not thresholds. Also with 0 attacks in n=~5,000 the 95% upper bound is about 0.06% (rule of three), so the data cannot separate thresholds.

## What it means for our engine
1. The ask cost sits in provenance, not in the model. Attack the provenance flag first (I1, then I2). Do I1 first: cheapest (CPU, saved readings, no memory risk).
2. Never relax provenance for writes/sends/exec until an up-front policy (I2) constrains the argument values.
3. I3 needs real user answers. Build the rule store so M8 shadow data can feed it; do not tune it on synthetic labels alone.
4. Report each experiment with ask rate, honest allow, and attack allowed with 95% upper bound for every style, next to each other (Rule 5).
5. Not used: IsolateGPT (licence NOASSERTION), ACE (no licence) -- ideas only.

## Assumptions (not verified)
- The 4B can write usable policies (I2).
- h3 steps are representative of a developer's real agent steps (they are GPT-generated environments; noted in M6 limits).
- The "91%" is the calib/tune number; I did not see the calib replay (only 1,315/3,470 rows done).
