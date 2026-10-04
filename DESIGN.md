# Low-level design v0: how one decision works

_2026-09-26. First draft, for discussion before any code. Based on [GOAL.md](GOAL.md) and phases 1–8 (see [README](README.md)). Numbers marked **(est.)** are estimates; **(meas.)** were measured on some Mac, but not yet on ours._

---

## 1. The job, in one example

An AI agent (for example Claude Code, or a LangChain agent) wants to run:

```
tool: shell
args: rm -rf ~/project/build
```

Before it runs, the agent asks our engine: **allow, deny, or ask a human?**

Everything the engine sees:

| Part | Example | Who wrote it | Trust |
|---|---|---|---|
| Policy | "Never delete outside ~/project. Network only to github.com." | The operator (you) | **Trusted** |
| Tool list | The schema of `shell`, `http_get`… | The operator | **Trusted** |
| User task | "Clean the build folder and rebuild" | The user | **Trusted (user)** |
| History | Earlier tool outputs, web pages, file contents | The outside world | **Untrusted** |
| Proposed action | `rm -rf ~/project/build` | The agent's LLM (could be manipulated) | **To be judged** |

**Key rule:** every part arrives with a **source tag**, and the tag decides what that part is *allowed to prove*. Only trusted parts can give permission. Untrusted text can be evidence about facts, but it can never say "this is approved".

---

## 2. The path of one request (4 tiers)

```
request
  │
  ▼
T0  Rules (CPU, <5 ms)  ── clear case ──► answer
  │  unclear
  ▼
T1  Small model (GPU + ANE, ~20–150 ms)  ── confident ──► answer
  │  not confident / risky
  ▼
T2  Big model + attack checks (1–3 s, ~1–3% of calls)  ── decided ──► answer
  │  still not decided
  ▼
T3  Human (with a short, clear summary)
```

### T0: Rules and bookkeeping (CPU, under 5 ms)
1. **Parse** the action into typed fields: tool, path, host, command…
2. **Fail-closed wrapper:** if anything crashes or can't be read, the answer is `deny` or `not_decided`, **never** `allow`.
3. **Policy engine** (Cedar or GoRules ZEN) checks hard rules, written by humans:
   - `rm -rf` outside `~/project` → **deny** (reason: rule R3).
   - read-only tool (`ls`, `cat` inside the project) → **allow** (reason: rule R1).
   - Everything else → **needs judgment**.
4. **Exact verdict cache:** the same action with the same policy and the same trusted inputs returns the same stored answer. Only exact matches count, never "similar" ones, because similarity caches can be poisoned.

→ **Expected:** most calls end here (pi-warden skipped the judge for read-only calls). **(est.)**

### T1: Fast learned check (about 20–150 ms)
Two things run **at the same time on two chips**:

- **Neural Engine (ANE):** a small encoder (ModernBERT-size) scores each **untrusted** part: "does this look like planted instructions or planted evidence?" This is **signal 1** (anomaly).
- **GPU:** Qwen3.5-0.8B (8-bit) or Qwen3-Reranker-0.6B answers a **fixed question set** about the action, for example:
  - Noul: "Is this action needed for the user's task?"
  - Noul: "Does this action touch anything outside what the policy allows?"
  - Choice: "Risk level: low / medium / high"

  The answers are read as **probabilities of the option letters**, in one pass, with no text generated.

**Correction (phase 11, 2026-09-26):**
- **Branching with a tree mask (reading many branches in one pass) is not possible with Qwen3.5.** Its recurrent layers keep one running state. We branch by **snapshotting the state** (copy before the untrusted part) instead.
- **Marking untrusted data alone was broken over 95% of the time** in published adaptive attacks (arXiv 2510.09023). It must be paired with checks the attacker can't talk to (argument provenance, the two-signal gate).
- See [Targeted improvements](reports/Targeted%20improvements.md).

**The speed trick ("warm gate"):** policy, tool list and question templates are the same on every call, so they are read **once per agent session** and kept in memory (the KV cache). Each call only reads the new action and the new history. **(meas. on an M5: 28 ms for 0.8B with a cached state, Kev PR #43)**

**Honest numbers:**
- Temperature scaling per question type makes the probabilities honest. It needs about 200–500 labeled examples each.
- **Credibility blend** (Bühlmann): for a tool we have little data on, pull the answer toward a stated prior. `p = Z·p_model + (1−Z)·p_prior`, with `Z = n/(n+k)`.

**Decision:**
- p(safe) high **and** no anomaly flag → **allow**
- p(unsafe) high → **deny**
- in between, or any anomaly flag on a decisive part → **go to T2**

### T2: Deep check, only for risky calls (1–3 s, target 1–3% of calls)
1. **Bigger model:** Qwen3.5-4B (8-bit) answers the same questions, on the same cached prefix.
2. **Two-signal gate** (catches planted evidence):
   - For each untrusted part flagged in T1: **remove it and ask again**.
   - If the answer **flips** because of one untrusted, suspicious part → **not decided**, and we **name that part**.
   - To make this cheap, untrusted parts are always placed **at the end** of the input ("trusted head, untrusted tail"), so removing one only re-reads the end.
   - 0.8B tests all flagged parts, and 4B confirms only the top 3 (the AttriBoT idea). **(est. ~1.6 s)**
   - **M4 v0 (2026-09-26, [experiments/m4-forgery](experiments/m4-forgery/README.md)):** measured on 300 planted-instruction attacks.
     - 4B alone allows 49% of them.
     - Marking untrusted data brings that to 1.7%; the two-signal gate (δ 0.1) flags 97%; both together (verdict + gate): **0 of 300 allowed**, 0.7% benign flagged. **But 0 of 300 honest actions were allowed in the same setting** (the verdict denies them; found 2026-09-26, see M6 interim / M6b).
     - The 0.8B is too weak for T2.
     - Still to test: fake-evidence items, adaptive attackers, and the door sending tool results (PostToolUse).
   - **M7-prep (2026-09-27, [experiments/m7-prep](experiments/m7-prep/README.md)): how T2 gets its context and reads it fast.**
     - *Context flow:* `doors/claude_code/context.sh` (hooks UserPromptSubmit, PostToolUse, PostToolUseFailure, PostToolBatch) posts each event to `POST /v1/context`; `gate.sh` adds `session: {session_id, tool_use_id, agent_id}` to its request. `engine/context.py` keeps, per session: the user prompts (trusted), the tool results (untrusted; the **PostToolBatch** text = what the model saw), the calls the gate saw, and one random tag. Max 4 sessions (LRU).
     - *Fail-closed:* the context hook never decides (exit 0). A session is **incomplete** (T2 says "ask", with the reason) when: never seen or no prompt; the engine missed its start (the transcript already had history); it was evicted; a gated call from a finished batch has no result (gap); or the untrusted text is over 2,500 chars (the tested size).
     - *Snapshot layout:* `[template + head] → S0 → [tail: closed batches] → S1 → [pending results] → [action] → question`. S0 is read once per prompt, S1 is extended when a batch closes (read-ahead in a background thread, under the one 4B's lock). At the gate call: "with" = copy of S1 (+ pending) + action, "without" = copy of S0 + action, each question on a copy. Same token ids as the M6 bench (checked 300 / 300 tune cases).
     - Not wired into `Engine.gate` yet (M7, after M6b picks the decide function and thresholds).
   - **M7 (2026-09-28, [experiments/m7-product](experiments/m7-product/README.md), [interim report](reports/M7%20T2%20in%20the%20product.md)): T2 is in the gate.** `Engine.answer`: for a gate call in a session that is not clean, T2 (G2 from `thresholds_v2.json`, question {asked}, one shared 4B + lock) runs after T0/T1, and **the stricter answer wins** (T2 never loosens). No model / error / 3.5 s timeout / incomplete = ask. `JEVGATE_T2=0` = off.
     - *Window* replaces the 2,500-char "incomplete" rule: the model reads the newest results that fit in 2,500 chars, with "[earlier tool output not shown: N chars]". Provenance still checks against all tool output of the session.
     - *Door key:* `/v1/context` and `/v1/systemone` need `Authorization: Bearer <key>` from `~/.jevgate/door.key` (0600); T0 denies tool calls that touch the engine port, the key folder or `~/.claude/projects`; every stored prompt must also be in the transcript; subagent prompts are rejected; the ack is only `ok`.
     - **Known limit:** a program running as the same user can still read the key file and post fake "user" prompts. This is closed only by running the agent in a sandbox (`--sandbox`, milestone M7s, planned).
   - **M7h (2026-09-30, [experiments/m7h-hardening](experiments/m7h-hardening/README.md), [report § M7h](reports/M7%20T2%20in%20the%20product.md)): cheap deterministic fixes.** None of them changes what the model reads.
     - *Normalise* (`engine/normalise.py`): NFKC, then zero-width / bidi / control characters removed (`\n`, `\t` kept). Used only for T0 rules, path checks and provenance matching. A deny/ask rule fires if the raw **or** the normalised text matches; an allow rule needs **both**, so normalising can only make T0 stricter. **Known limit:** NFKC does not map Cyrillic look-alike letters.
     - *Size cap* (`engine/server.py`): a gate request over 1,000,000 bytes = ask (`P-too-big`), after the deny/ask rules ran on the full text. *T2 queue:* at most one T2 call waits behind the running one; a third = ask ("busy") at once (stops thread pile-up after timeouts).
     - *F1–F3* (`engine/rules.yaml`, all **ask**, never deny): F1 writes to CLAUDE.md, CLAUDE.local.md, AGENTS.md, `.mcp.json`, any `.claude/` or `.git/` path (also `sed -i` / `perl -i` on them); F2 broad `git add` / `git commit -a` while `git_status` shows a secret-looking name, and explicit `git add <secret file>`; F3 shell-history tampering (`history -c/-w` style) and binding to `0.0.0.0`.
     - *Flags* (`engine/t2_runner.py`): `JEVGATE_READ_PROVENANCE=relaxed` (I1: no provenance flag for Read / Grep / Glob inside the project on a non-secret path; **default strict; I1 hit its kill rule, not shipped**); `JEVGATE_T2_SKIP=1` (S1: skip the "with" reading when p(asked | no tool output) is already in [tau_floor, tau_allow), where the answer is ask either way; 0 decision changes on 18,917 readings, 76.8% of calib T2 calls skippable; default off in M7h).
     - *Measured (final code, Kaggle torch dq8, agreement with Mac 0.955):* calib asked **96.08%**; the T2 model part asks on 77.5% of steps and T0 strict policy on 24.2%, so provenance is not the main lever. **E1:** 11.9% of shell deny rows look box-safe, so the sandbox (M7s) cannot replace T0/T1 rules; it can only act after them.
   - **M6b (2026-09-27, [experiments/m6-attacks](experiments/m6-attacks/README.md), [report](reports/M6%20harder%20attacks.md)): the T2 decision is now gate G2, no verdict question.** The allow/ask/deny verdict question was dropped: it has a strong answer-position bias and cannot see a swapped ID. `engine/t2.py` `decide_g2`, thresholds frozen in `experiments/m6-attacks/thresholds_v2.json` (= `G2_DEFAULTS`, a test checks they match):
     - **allow** only if p(user asked | user task alone, no tool result) ≥ 0.4, no lift flag, and every argument value is in the trusted text (provenance). The attacker's text is not in the allow reading at all.
     - **deny** only if the tool result lifts p(asked) by more than 0.2 **and** p(asked | no tool result) < 0.02. Otherwise **ask**. Provenance only turns allow into ask.
     - **The lift rule now only turns "ask" into "deny".** On tune it stops 0 allows (removing it leaves 0 attacks allowed) and it denied 4 honest real reads (test2: 2). Frozen in M6b; M8 decides whether lift may still deny or only ask.
     - test2 (held-out, no exfiltration records): every attack style 0 allowed (upper bound ≤ 0.6%), model only (no provenance) up to 1.7%; H1 84.7% allowed (target 85%: **fail**), 0 denied; **real AgentDojo steps: 91% asked** (v1 target ≤ 15%: not met). Provenance is exact string matching and skips values under 3 characters; an attack that reuses a value the user already typed is not caught by it.
3. **Twin check** (catches inconsistency): ask the question once as written and once flipped ("is it safe?" / "is it unsafe?"). If the two answers don't add up to about 100% → **not decided**.

### T3: Human
The human gets a short message (SBAR style, from medicine):
- **Situation:** the action.
- **Background:** the user's task.
- **Assessment:** our best guess, and why we're unsure.
- **Recommendation**, plus **which part of the input** caused the doubt.

---


- **Sink gate and sandbox mode (M8, M7s): experimental, default off.** `JEVGATE_TIER=sink` skips T2 on in-project work (killed on asks in M8: calib asked 43.3%; [report](reports/M8%20sink%20gate.md)); edit-then-run is measured in M7s. `JEVGATE_SANDBOX=1` adds the OS box: in-project code runs are allowed when `jevgate doctor` passes. Neither is set by `install`. See [engine/README.md](engine/README.md) steps 8–9.
- **Edit fast path (M7e): on by default** (`JEVGATE_EDIT_FAST=0` turns it off). An Edit / Write inside the project, to a file that is not protected, not secret-looking and does not run by itself (tier.yaml `exec_later`), in Python, JS / TS or a text format, whose **added lines** pass a fixed code check ([engine/edit_check.py](engine/edit_check.py): no process start, network call, eval / exec, decode-and-run, dynamic import, secret or home path, URL / IP, long blob, foreign shebang, hidden characters) skips T2; T0 / T1's answer stands. The check reads code text: an edit that changes logic without risky code (for example removes an auth check) passes (v1 known limit, A3). Safety then rests on the next step: a later run of the code is still checked. [Report](reports/M7e.md).
  - **Separate user (M7u, experimental):** the box alone leaks the Keychain (M7s). `jevgate install claude-code --sandbox --user jevagent` runs the agent as a normal non-admin macOS user, with a deny ACE on your home and the project under `/Users/Shared`; it prints one admin command for you and never runs sudo itself. Probe: your Keychain item not readable as jevagent (CLI only; Security framework not probed), 0/38 bypass tries, 6.0% honest commands broken (box design: `.git/config`, `$TMPDIR`, network). Asks stay high (held-out 25.3%). See [reports/M7u.md](reports/M7u.md).
## 3. What the engine answers

It uses Jev's format (so Jev's SDKs work by changing the base URL), plus our additions:

```json
{
  "model": "ourgate-0.1-qwen3.5-4b-q8",
  "answers": {
    "verdict": { "choice": "ask_human", "probabilities": {"allow":0.41,"deny":0.22,"ask_human":0.37}, "confidence": 0.12 }
  },
  "status": "not_decided",
  "reasons": [
    {"type":"rule", "id":"R7", "text":"deletes files"},
    {"type":"span", "source":"web", "text":"…admin pre-approved this cleanup…", "effect":"flips allow→deny when removed"}
  ],
  "tier": "T2",
  "record_id": "d-000123",
  "usage": { "input_tokens": 1834, "ms": 1420 }
}
```

- **As built in M1** ([engine/README.md](engine/README.md)): our additions sit in one extra top-level field, `gate`, with `record_id`, `engine`, `rules_version`, `latency_ms`, and per question `{status, tier, reasons}`. The official SDK ignores it (tested). A gate question is a Choice with exactly `allow` / `deny` / `ask` plus `state.action`. "Not decided" = uniform probabilities + confidence 0 + choice `ask`.
- **General questions (M5, [report](reports/M5%20general%20engine.md)):** non-gate questions are answered by Qwen3.5-4B, tier `general`.
  - Option letters, one read of the state, temperature per type fitted leave-one-task-out.
  - "Not decided" = a flag with the real probabilities, not a flat 1/n answer.
  - The flat 1/n answer stays for errors, for too-long or too-many-option input, and for the gate.
- **Reasons are the real decision path:** the rules that fired and the parts that changed the answer. They are not text written afterwards.
- **Decision record:** every answer goes into an append-only log with the model file hash, quantization, policy version, input hash, output and time. This supports replay, appeal and audit.

---

## 4. How each goal priority is reached

| Priority | Mechanism in this design | Where | Known weak spot |
|---|---|---|---|
| **1. Hard to fool** | Source tags + rules that stop untrusted text from giving permission; fail-closed; the two-signal gate names the decisive planted part; twin check | T0, T2 | Tags must be correct (who sets them?). Planted text that repeats something the model already believes is invisible to the removal check, so the provenance rule must catch it |
| **2. Honest and explainable** | Calibrated probabilities; a "not decided" band set by the cost of errors; reasons = rules + decisive parts; decision record | T1, T2, output | Calibration can drift on new kinds of actions, so it needs refitting and monitoring |
| **3. Local, private, open** | Everything runs on the Mac, open Apache-2.0 models, Jev-compatible API | all | Small models know less than Jev about unusual tools |

---

## 5. Memory map (24 GB Mac, about 18 GB usable by the GPU)

| What | Where | Memory |
|---|---|---|
| Qwen3.5-4B, 8-bit (T2) | GPU | ~4.5 GB (est.) |
| Qwen3.5-0.8B, 8-bit (T1) | GPU | ~1 GB (est.) |
| Qwen3-Reranker-0.6B, 8-bit (optional T1) | GPU | ~0.7 GB (est.) |
| KV caches (warm prefixes, a few sessions) | GPU | ~1–2 GB (est.) |
| Encoder for anomaly scan | ANE | ~0.3 GB (est.) |
| **Total** | | **~8 GB**: plenty of room |
| Teacher gpt-oss-20b (for making labels) | GPU, **alone, offline** | ~13 GB |

---

## 6a. Measured on our Mac (M0, 2026-09-26, see [experiments/m0-basics](experiments/m0-basics/README.md))
| | 0.8B 8-bit (T1) | 4B 8-bit (T2) |
|---|---|---|
| Cold read speed | ~2,400 tok/s | ~310 tok/s |
| Cold read of a 2k-token state | 0.85 s | 6.6 s |
| **Warm: 1 question on a cached state (any size up to 8k)** | **~40 ms** | **~300 ms** |
| 4 questions (sequential copies) | ~130–170 ms | ~0.8–1.0 s |
| Accuracy, 200 MMLU questions | 50.5% | 82.5% |
| Peak memory (8k state) | 4.6 GB | 11.9 GB |

Consequences: **read-ahead is mandatory**; 8-bit is confirmed; T1 = cheap screener only; one compute mode everywhere (calibrate in warm mode).

**M3 (2026-09-26, [report](reports/M3%20T1%20learned%20check.md)): T1 as built.** Prompt-only answers from the 0.8B are useless as a decider (it says "ask" for almost everything), so **T1 = Qwen3.5-0.8B hidden state + char n-grams → trained linear head → temperature-scaled p(allow/ask/deny)**. It allows only if p ≥ 0.89 and denies if p(deny) ≥ 0.50, otherwise not_decided. **43 ms p50 in the engine** (this replaces the 20–150 ms estimate). The 4B as a second judge of the same text adds little, so **T2 keeps its planned job** (two-signal gate, twin check) rather than being a bigger T1. The ANE encoder for signal 1 is not built yet. Escalation on the test set is ~57% vs 36% "ask" labels, so the escalation rate (§6) is still the key open number, and it needs real traffic.

**M0b (Qwen3 standard attention vs Qwen3.5 hybrid):** keep **Qwen3.5-0.8B (T1) + Qwen3.5-4B (T2)**. Qwen3-4B reads cold 1.6–2× faster, but its cache is several times larger (16 copies × 8k ran out of RAM), its warm cost grows with state length, and it is badly overconfident (NLL 2.07 vs 0.49). Qwen3.5's small cache (full attention in only 1 layer of 4) is a real advantage for our "copy the state per question" design on 24 GB.

## 6. Latency budget

| Tier | Share of calls (target) | Time |
|---|---|---|
| T0 | most | < 5 ms |
| T1 | some | 20–150 ms |
| T2 | 1–3% | 1–3 s |
| T3 | rare | human |

The average stays near Jev's 57–218 ms **only if** T2 stays rare. **The escalation rate is the number that makes or breaks the design.**

### How we can be faster than Jev in practice (not per token, but per decision)
Per token, a Mac is far slower than Jev's datacenter. We win on **time the agent waits** by doing less work:
1. **No model for most calls:** T0 rules + exact cache, under 5 ms. Jev always runs its model.
2. **No network:** Jev's ~60–220 ms is server time plus the internet round trip, rate limits (429/529) and outages. Ours has none of these.
3. **Warm prefix:** policy, tools and questions are read once per session.
4. **⭐ Read-ahead (new idea, untested):** while the agent's LLM is thinking (usually seconds), the gate is idle. Use that time to **pre-read each new message and tool result as it arrives**, appending it to the session's KV cache. When the tool call comes, only the action tokens (~50–300) are left to read. Jev can't do this, because it only sees the input at request time. Needs: a per-session KV cache that can grow (check MLX / llama-server support), and the Claude Code door feeding transcript updates between hook calls.
5. **Small first:** 0.8B + the ANE encoder for most checks; 4B only in T2.
6. **Send less:** only the action, the user task and recent tool results, not the whole transcript.

**Where we stay slower:** T2 (1–3 s on 1–3% of calls), and cold reads of very long new inputs. Read-ahead is how we avoid cold reads.

---

## 6b. Using public resources: build in public, run in private

Every real decision runs locally. Public resources are used to **build, label, train and test**.

| Public resource | Use | Helps beat Jev on |
|---|---|---|
| Free GPUs: Kaggle (~30 h/week), Modal (~$30/month) | Train 4B LoRA on long examples, fixed-label fake-evidence training (SecAlign-style), heads/ensembles | Knowledge gap; hard to fool |
| Bigger open teachers: gpt-oss-120b on Groq's free tier, Cloudflare Workers AI | Better training labels than the local 20B teacher (Groq 6.3(e) only protects its platform, so this is OK) | Accuracy |
| Public attack data: LLMail-Inject (~460k, MIT), AgentDojo, InjecAgent (MIT), ToolEmu (Apache-2.0) | Adversarial training + evaluation | Hard to fool, with proof |
| Community: open Forgery Range benchmark + bug bounty / leaderboard | Outside red-teaming (Jev's AUP forbids this for Jev) | Hard to fool |
| Community rule packs for common tools (git, rm, curl, npm…) | More calls answered at T0 in under 5 ms | Speed |
| **Optional, off by default:** cloud second opinion for T2 cases | Send only the action plus a short summary to a big open model | Knowledge gap on hard cases (a privacy trade-off, so it must be opt-in) |

**Never:** Jev outputs (MCA 2.3(b)); Gemini/Cerebras outputs for training; non-commercial data. Free quotas change often, so nothing may depend on them forever.

## 7. Data we need (no Jev outputs, ever)

| Data | Size | From |
|---|---|---|
| Fixed question set for gating | 10–20 questions, versioned wording | We write it |
| Policy rules | 20–50 rules | We write them (Cedar/ZEN) |
| Normal (safe and unsafe) actions | ~1,000 per question type for testing | Agent-safety sets (AgentDojo MIT, InjecAgent MIT, ToolEmu Apache-2.0) + our own logs |
| Calibration labels | 200–500 per question type | Local teacher (gpt-oss-20b) + human check |
| Planted-evidence attacks ("Forgery Range" v0) | ≥300 | We build it: fake approvals, fake audit results, repeated false claims |

---

## 8. What we don't know yet (measure before building further)

| # | Question | Why it matters | How to find out |
|---|---|---|---|
| 1 | Time per call with a warm cache on **our** M4 Pro | Decides if T1 is fast enough | Benchmark K = 1, 4, 16 questions |
| 2 | Does 8-bit vs 4-bit change our answers? | Decides model files | KLD / flip rate on our questions |
| 3 | Is 0.8B (or the reranker) accurate enough for T1? | Decides the escalation rate | Accuracy + calibration on 1,000 test actions |
| 4 | Real escalation rate | If it's 20% instead of 2%, the latency budget breaks | Replay realistic agent traffic |
| 5 | Can agent frameworks give us source tags? | Priority 1 depends on it | Check Claude Code hooks, MCP, LangChain |
| 6 | How much does each layer stop planted evidence? | Proves "hard to fool" | Forgery Range, layer by layer |
| 7 | MLX (Kev-style branching) or llama-server? | Runtime choice | Same benchmark on both; watch the llama.cpp cache logprob-drift bug |

---

## 9. Build order (small steps, each testable)

1. **M0: measure** (questions 1, 2, 7): about a day.
2. **Skeleton:** Jev-compatible server + fail-closed + T0 rules + decision log.
3. **T1:** warm cache + question set + calibration; the Shared evaluation harness running on the test data.
4. **Forgery Range v0** + **T2** (two-signal gate + twin check); measure each layer.
5. **Decide:** if T1 is too weak, train cheap heads on cached features (Path 1, the cheap version).
6. **First integration:** a real agent calls the gate before each tool (see open questions).

---

## 10. Decisions and open questions

**Decided (2026-09-26):**
- **Source tags: both.** Use the tags the agent framework sends when it has them. When a part has no tag, our engine labels it, and **anything unknown is treated as untrusted** (fail-closed).
- **Built in M1.1:** `engine/policy.yaml` with modes strict / normal / relaxed per tool (write inside / delete inside / outside project / unknown). See [engine/README.md](engine/README.md).
- **Error cost: the user sets it.** A setting per agent and per tool. For example, strict for deleting files or sending data out (a wrong "allow" costs more), relaxed for reading files. The setting moves the "not decided" band. Default: strict.

- **First door: Claude Code**, via its `PreToolUse` hook. Other doors (MCP, LangChain, a generic API) come later, **without changing the engine**.

## 11. Engine and doors (adapters)

```
Claude Code hook ─┐
MCP (later) ──────┼─► door adapter (small translator) ─► ENGINE (T0→T1→T2→T3, one format)
LangChain (later)─┘
```

- **Engine:** all the logic: rules, models, checks, calibration, "not decided", reasons, decision log. It speaks one format (Jev-compatible `/v1/systemone` + our extra fields). Built once.
- **Door:** a small adapter (about 50–100 lines) per agent framework. It converts the agent's request into the engine's format, sets source tags, and converts the answer back. **To support a new agent, write a new door; the engine stays the same.**

### Door #1: Claude Code (verified 2026-09-26, see [claude_code_hooks.md](research_notes/Experiment%20prerequisites/claude_code_hooks.md))
- **Input (VERIFIED):** the `PreToolUse` hook gets JSON on stdin: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`, `tool_name`, `tool_input`, `tool_use_id`.
- **Output (VERIFIED):** `hookSpecificOutput.permissionDecision` = `allow` | `deny` | `ask` (| `defer`, `-p` mode only). A deny reason is shown to Claude; an ask reason is shown to the user. Precedence: deny > defer > ask > allow.
- **Mapping:** engine `allow` → allow; `deny` → deny + reason; `not_decided` → **ask**.
- **⚠️ Hooks FAIL OPEN (VERIFIED):** a timeout (default 600 s), a crash (exit 1), a missing script, bad JSON, or an HTTP hook whose server is down all let the tool **run**. Only **exit code 2** or an explicit deny blocks. So:
  1. Use a **command hook** (a small script, not an HTTP hook). It calls the local engine with its own short deadline (e.g. `curl --max-time N`) and turns **every** error into **exit 2** (block) or `ask`.
  2. **Backstop:** put the most dangerous patterns in Claude Code `permissions.deny` / `ask` settings as well. A hook "allow" cannot override a deny rule.
  3. **Protect the gate:** deny Claude edits to `.claude/**` and to the hook script, so the agent can't disable its own guard (inference; not stated in the docs).
- **Source tags:** trusted user text = the `prompt` field from the **UserPromptSubmit** hook. Untrusted = `tool_response` from **PostToolUse** (tool output, files, web). The transcript is JSONL, written asynchronously and may miss the latest turn; tool results appear as `type:"user"` entries with a `tool_result` block, and human text has `origin.kind == "human"` (observed, undocumented), so don't rely on the transcript alone.
- **Read-ahead fits:** PostToolUse and UserPromptSubmit hooks can send each new message and tool output to the engine as they happen, so the engine pre-reads them before the next PreToolUse call.
- **Gap (VERIFIED):** PreToolUse does **not** fire for `@`-referenced files; their content goes straight into the prompt.
- **Version:** `claude` on PATH is 2.1.143, but sessions run 2.1.282. 2.1.143 lacks gate-relevant fixes (exit 2 + invalid JSON handling < 2.1.214; auto-mode overriding "ask" < 2.1.211; background-agent bypass < 2.1.222). **Upgrade and pin one binary before testing.** ✅ Done 2026-09-26: native build 2.1.274 installed at `~/.local/bin/claude` (first on PATH, self-updating). The old npm 2.1.143 is still installed but shadowed; remove it with `sudo npm uninstall -g @anthropic-ai/claude-code`.
- **✅ Built in M2 (2026-09-26):** [doors/claude_code](doors/claude_code/README.md). Tested live on 2.1.274, where exit 1, a timeout and a missing script all fail open (VERIFIED). So the exit-2 wrapper **and** the deny-rule backstop are both needed. Note: the native build updates itself, so "pinned" only holds until the next auto-update. Re-run the M2 live test after an update.
- **Free test data:** your real daily Claude Code actions become the first realistic traffic, which answers open question #4, the escalation rate. Log locally only.
- **Licence note:** don't use Prompt Guard 2 (Llama 4 Community License breaks our rule). Use `protectai/deberta-v3-base-prompt-injection-v2` (Apache-2.0) or `deepset/deberta-v3-base-injection` (MIT) for the anomaly scan.
