# Deployment shape for jevgate: daemon on TCP, or something else?

Checked 2026-10-05 (researcher). Installed: Claude Code 2.1.274, mlx-lm 0.31.3, mlx 0.32.2, uvicorn 0.54.0, curl 8.7.1, llama-server build 11146, ollama client 0.14.3 (no server running). No model was run. Docs are NEWER than our CLI (the sandbox page cites v2.1.285), so any detail dated after 2.1.274 needs a check on the binary.

## Summary (plain)
- A local daemon is the right shape. The model (8-12 GB) must stay loaded, and a hook process lives only for one call. Nothing in Claude Code lets a hook keep state or a model.
- Keep the **command hook** (bash + curl). The other hook types cannot replace it: `http` and `mcp_tool` hooks fail OPEN (a down server lets the tool run); `prompt`/`agent` hooks call a Claude model (cloud, not local).
- Change one thing: move the transport from TCP port 8765 to a **Unix socket** (`uvicorn --uds`, `curl --unix-socket`). Measured here: same latency as TCP (6.9 vs 7.1 ms per curl call, dominated by process start). It removes the port clash (5 of 30 wrong denies) and the browser/other-port reach. It does not change the ask rate.
- Do NOT swap our MLX-in-FastAPI for `mlx_lm.server`, llama.cpp or Ollama now. T1 needs the hidden state (no server exposes it), and the session snapshot cache with Qwen3.5 is our own code. They are fine as a later option for T2 only.
- The sandbox network proxy can gate new domains (custom proxy ports), but only for sandboxed Bash. It cannot replace per-tool checks for Read/Edit/WebFetch/MCP, which run outside the sandbox. It is an add-on, not a replacement.
- The 64.8% asks come from the policy, not the transport. No deployment shape fixes it alone.

## Facts

### 1. Claude Code hooks
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 1.1 | 5 handler types: `command`, `http`, `mcp_tool`, `prompt`, `agent` (agent = experimental) | VERIFIED | https://code.claude.com/docs/en/hooks, 2026-10-05 | |
| 1.2 | Timeouts (s): 600 command/http/mcp_tool, 30 prompt, 60 agent; lowered to 30 only for UserPromptSubmit/PreModelSwitch/PostModelSwitch, 10 for MessageDisplay | VERIFIED | same, "Common fields" | Same as M9b R1 |
| 1.3 | PreToolUse: a timed-out command/http/mcp_tool hook does NOT block; the call goes on through the normal permission flow | VERIFIED | same, "Timeouts" | Only Agent SDK callback hooks block on timeout |
| 1.4 | `http` hook: non-2xx and connection failure are non-blocking (execution continues) | VERIFIED | same, "HTTP response handling" | Fail-open. Cannot be our gate alone |
| 1.5 | `http` hooks cannot use a Unix socket (URL only; no doc mention of unix/socket anywhere in hooks page) | VERIFIED (absence in docs) | same | The fetch tool summary said so; I found no counter-text |
| 1.6 | `command` hook can call any local process, so `curl --unix-socket PATH http://x/v1/...` works. curl 8.7.1 here has `--unix-socket` | VERIFIED | `curl --help all`; test: 100 calls to a UDS server (scratchpad s.py) | |
| 1.7 | `mcp_tool` hook: calls a tool on an MCP server; `isError:true` = non-blocking error; server not connected = non-blocking error; waits for a connecting server up to MCP_TIMEOUT on PreToolUse | VERIFIED | same, "MCP tool hook" | Fail-open again. A stdio MCP server is started per session (our inference, UNCLEAR in docs) so it would need to be a thin proxy to the daemon |
| 1.8 | `prompt` / `agent` hooks send the prompt to a Claude model (field `model`, default = background model) | VERIFIED | same | Cloud model: breaks "nothing leaves the Mac" (Rule 3) |
| 1.9 | Exit code 2 blocks a PreToolUse call even if JSON says allow | VERIFIED | same | gate.sh relies on it |
| 1.10 | Plugins ship hooks in `hooks/hooks.json`, scripts via `${CLAUDE_PLUGIN_ROOT}`; plugin hooks merge with user/project hooks; identical handlers from settings files run once, a plugin copy stays separate | VERIFIED | same, "Plugin hooks" | A plugin can package gate.sh. Installing the daemon/models is still our `jevgate setup` |
| 1.11 | All matching hooks run in parallel | VERIFIED | same | Another hook can say allow; deny still wins in Claude Code's order |
| 1.12 | PreToolUse input has `tool_name`, `tool_input`, `tool_use_id` + common fields. NO "this Bash call is sandboxed" field. `dangerouslyDisableSandbox` appears in tool_input only if the model set it | VERIFIED | same; research_notes/v2-prep/facts.md 2.12-2.13 | The engine must infer "sandboxed" from settings (as it does today) |
| 1.13 | `allowedHttpHookUrls` / `httpHookAllowedEnvVars` can restrict http hooks in any settings level | VERIFIED | same, "Hook locations" | Relevant only if we ever use an http hook |
| 1.14 | Docs vs CLI: docs mention v2.1.285; we run 2.1.274 | VERIFIED | `claude --version`; sandboxing page | Re-check hooks behaviour on the binary on upgrade |

### 2. Sandbox network layer
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 2.1 | Built-in proxy runs on the machine, outside the sandbox; sandboxed commands reach it via HTTP_PROXY/HTTPS_PROXY/ALL_PROXY; `allowedDomains` starts empty | VERIFIED | https://code.claude.com/docs/en/sandboxing, "Network isolation", 2026-10-05 | |
| 2.2 | New domain: stays in sandbox and waits. bypassPermissions = allowed; manual/acceptEdits/plan = prompt; auto = refused unless the command listed the host and the classifier approved (v2.1.271+); dontAsk = refused. Approval = once per session, or saved as `WebFetch(domain:..)` rule | VERIFIED | same | So Claude Code already does "one decision per new domain" |
| 2.3 | `strictAllowlist` (v2.1.219+) / `allowManagedDomainsOnly`: refuse non-allowed hosts with no prompt | VERIFIED | same | |
| 2.4 | **Custom proxy:** `sandbox.network.httpProxyPort` / `socksProxyPort` = localhost ports of your own proxy. Once set, "your proxy is responsible for filtering everything"; Claude Code's allowedDomains, strictAllowlist, prompts and local-address check stop applying to that traffic | VERIFIED | same, "Custom proxy configuration" | Since v2.1.285 only managed/--settings/user settings may set a port in some cases (before: any file). TCP ports only: no UDS option documented |
| 2.5 | Proxy filters by client-supplied hostname, does not inspect TLS by default (experimental `network.tlsTerminate`); domain fronting and broad hosts (github.com) can exfiltrate | VERIFIED | same, "Security limitations" | |
| 2.6 | Only TCP via proxy-aware tools can leave; UDP/QUIC/ICMP cannot; plain ssh and DB drivers ignore the proxy variables | VERIFIED | same | |
| 2.7 | The sandbox covers Bash/PowerShell/Monitor only. File tools, MCP servers, hooks run outside it. WebFetch follows permission rules, not `allowedDomains` | VERIFIED | same; facts.md 2.9 | A proxy gate misses WebFetch, WebSearch, MCP |
| 2.8 | What leaves the box: only requests to hosts the proxy admits (hostname, port, bytes). With our own proxy we would see host + port (and content only with TLS termination) | VERIFIED (docs) | same | Our proxy would add a local decision, no cloud |
| 2.9 | Unix sockets are blocked by default for sandboxed commands (macOS: allow by path with `allowUnixSockets`) | VERIFIED | https://raw.githubusercontent.com/anthropics/sandbox-runtime/main/README.md:389-399 | So an agent shell cannot connect to our UDS unless we allow it. Same effect as the TCP block in M7s R3 |

### 3. Transport and security
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 3.1 | uvicorn 0.54.0 has `--uds` and `--fd` | VERIFIED | `python -m uvicorn --help` | No code change in the app, only the launch command |
| 3.2 | UDS vs TCP latency from a curl hook: 6.9 vs 7.1 ms per call (100 calls each, trivial server, this Mac) | VERIFIED (measured, no model) | scratchpad s.py, 2026-10-05 | Cost is curl process start. Our engine time (T0 < 60 ms, T2 ~2 s) dominates |
| 3.3 | macOS gives the server the peer user and group: `getpeereid(3)`, `LOCAL_PEERCRED` | VERIFIED | `man getpeereid`, `man 4 unix` | Lets the engine refuse other users without a key |
| 3.4 | Does macOS enforce the socket FILE mode on connect? | UNCLEAR | not tested across users | Do not rely on it. Put the socket in `~/.jevgate/` (dir mode 0700) and check `getpeereid`. Test with a second user before claiming it |
| 3.5 | TCP 127.0.0.1 is reachable by any local process and by browser JavaScript to localhost; the Bearer key is the only guard. A UDS is not reachable by a browser | VERIFIED (general knowledge; no source file) | reasoning, not a primary source | Mark as reasoning |
| 3.6 | Port collision: 5 of 30 wrong denies were the user's own server on 8765 | VERIFIED (our data) | docs/V1_RC1.md + user brief | A socket path under `~/.jevgate/` cannot collide with a dev server |
| 3.7 | Same-user attacker: a UDS gives no gain against code that runs as the same user outside the sandbox (it can read the key or open the socket) | VERIFIED (reasoning) | docs/V1_RC1.md limit 4 | The separate-user box (M7u) is the answer, not the transport |

### 4. Inference serving
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 4.1 | mlx-lm: MIT; server = `ThreadingHTTPServer`, TCP only (`--host/--port`), no auth option, `--allowed-origins` default `*` | VERIFIED | `.venv/.../mlx_lm/METADATA` License MIT; `server.py:14,1750-1880` | Needs a front proxy for auth/UDS |
| 4.2 | mlx_lm.server prompt cache: `LRUPromptCache` over a token trie, `--prompt-cache-size` (default 10), `--prompt-cache-bytes`; finds nearest exact/shorter/longer prefix across ALL requests (not keyed by session); reports `cached_tokens` | VERIFIED | `server.py:1872-1881`; `models/cache.py:1674-1694`; `server.py:1344` | Longer-prefix path needs `can_trim_prompt_cache` |
| 4.3 | For Qwen3.5 the linear-attention cache (`ArraysCache`) is NOT trimmable, so only exact or shorter-prefix hits can reuse | VERIFIED | facts.md 1.4-1.5 (`cache.py:146`, `qwen3_5.py:305`) | Server reuse works only where the old prompt is a strict prefix. Our runner already branches S0/S1 per session |
| 4.4 | mlx_lm.server logprobs: `logprobs` bool + `top_logprobs` 0..11; only top-N, not full vocab | VERIFIED | `server.py:1189-1190,1244-1245` | Enough for a yes/no verdict if both tokens are in top-N; not enough for a custom head |
| 4.5 | No server exposes the last hidden state for our T1 linear head | UNCLEAR | grep of mlx_lm server.py: no hidden-state output; llama.cpp/Ollama embeddings pooling not checked | T1 (0.8B + head, < 60 ms) stays in-process |
| 4.6 | llama.cpp server: MIT; `--host` accepts a UNIX socket path ending `.sock`; `--api-key-file`; `cache_prompt`, `id_slot` (pin a session to a slot); `--cache-ram` (default 8192 MiB); `--sleep-idle-seconds` (model unloaded after idle, reloaded on request); `n_probs` / `post_sampling_probs` | VERIFIED | `llama-server --help` (build 11146); https://raw.githubusercontent.com/ggml-org/llama.cpp/master/tools/server/README.md; GitHub API licence MIT | Best match on paper (UDS + idle sleep + slots). Uses GGUF, not our MLX weights; Qwen3.5 hybrid cache behaviour and exactness UNCLEAR; needs a parity test |
| 4.7 | Ollama: MIT; default `keep_alive` 5 min then unload (`OLLAMA_KEEP_ALIVE`); binds 127.0.0.1:11434 via `OLLAMA_HOST`; logprobs since ~v0.12 (search summary) | VERIFIED (keep_alive, bind); UNCLEAR (logprobs version, UDS) | https://docs.ollama.com/faq, 2026-10-05; GitHub API MIT; logprobs from a web-search summary only | No documented prefix-cache control or session pinning: not "exact per-session" |
| 4.8 | LM Studio: app is proprietary (terms: licence to use, trade-secret clause); only `lms` CLI is MIT; has JIT load + idle TTL | VERIFIED | https://lmstudio.ai/app-terms; GitHub API lmstudio-ai/lms MIT; https://lmstudio.ai/docs/api/ttl-and-auto-evict | Rule 3: not "Apache/MIT style" for the part that serves. Skip |
| 4.9 | Our own MLX-in-FastAPI: per-session S0/S1 snapshots by deepcopy, MAX_SESSIONS=4, T1 hidden-state head, door key | VERIFIED | facts.md 1.6; engine/t1.py:83-112; engine/context.py:6 | Already does what the servers cannot (session keying, head). Cost: we maintain it |

### 5. Memory and idle unload
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 5.1 | launchd `Sockets` key: on-demand sockets; job must check in with `launch_activate_socket(3)`; `SockPathName` makes a Unix socket, `SockPathMode` sets its mode (decimal) | VERIFIED | `man launchd.plist` (local) | Job is started on first connect; launchd keeps the socket while the job is down |
| 5.2 | `KeepAlive`, `ExitTimeOut` exist in launchd.plist | VERIFIED | `man launchd.plist` | |
| 5.3 | Python/uvicorn check-in with launchd | UNCLEAR | uvicorn has `--fd`; no source says it works with launchd's fd. Needs `launch_activate_socket` via ctypes, to be tested | |
| 5.4 | Idle exit in our daemon (exit after N min, launchd restarts on next connect) | UNCLEAR | not implemented; design only | Easy: a timer in the app; with `KeepAlive` off + Sockets |
| 5.5 | Warm-start (cold model load) time of the 0.8B + 4B pair on this Mac | UNCLEAR | not measured (no model runs allowed) | Estimate only. Hook `MAX_TIME` is 8 s and the hook default timeout is 30 s in our config; a cold load longer than that makes the first call fail closed. Needs a measured load time |
| 5.6 | llama-server `--sleep-idle-seconds` and Ollama `keep_alive` do idle unload natively | VERIFIED | see 4.6-4.7 | Reload cost not measured |
| 5.7 | Resident memory today ~8-12 GB; peak 12.13 GB in the 60-min soak | VERIFIED (our data) | docs/V1_RC1.md | On a 24 GB Mac this competes with the dev work; this is the main reason for idle unload |

### 6. Other shapes in practice
| # | Product | Decision point | Status | Source | Notes |
|---|---|---|---|---|---|
| 6.1 | Claude Code auto mode | Per tool call, in the agent. Stage 1 single-token yes/no filter, stage 2 chain-of-thought only if flagged (prompt cache reused). Sees user messages + tool calls, tool outputs stripped. Reads/searches skip it; in-project edits skip it; shell, web fetch, MCP, subagents, outside-project ops are checked | VERIFIED | https://anthropic.com/engineering/claude-code-auto-mode, 2026-10-05 | Same two-stage shape as our T1/T2. They skip whole classes by consequence |
| 6.2 | Claude Code sandbox | OS boundary: no decision for in-box commands; one decision per new domain (prompt or classifier) | VERIFIED | sandboxing page | "Trust the box" = our v2 plan item 1 |
| 6.3 | Codex | OS sandbox (workspace-write default, no network by default); approvals only for edits outside workspace, network, escalation; optional auto-review of actions that already need approval | VERIFIED (summary) | facts.md 3.1-3.4 (https://developers.openai.com/codex/agent-approvals-security) | Reviewer sees only what left the box |
| 6.4 | GitHub Copilot agent | Network firewall with default allowlist; applies only to processes the agent started via its Bash tool; not to MCP server processes; "not a comprehensive security solution" | VERIFIED | https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-firewall, 2026-10-05 | Same gap as Claude's sandbox proxy |
| 6.5 | Invariant Gateway | Proxy between agent and LLM provider (and MCP proxy over stdio/SSE/streamable HTTP); guardrails set in a hosted Explorer; Apache-2.0 | VERIFIED (what it is, licence); UNCLEAR (maintenance) | https://github.com/invariantlabs-ai/invariant-gateway, 2026-10-05 | Not a Claude Code hook; works on the API traffic. Needs `ANTHROPIC_BASE_URL`-style routing (not checked) |
| 6.6 | Snyk | Acquired Invariant Labs 2025-06-24 (Guardrails, MCP scanning) | VERIFIED | https://tech.eu/2025/06/24/snyk-acquires-ai-security-pioneer-invariant-labs-for-a-new-era-in-ai-safeguards/ | Product now commercial; no local-only guarantee checked |

## What it means for our engine
1. **Keep daemon + command hook.** It is the only hook shape that is local, can fail closed (with our wrapper), and can hold state. Hook types http/mcp_tool/prompt/agent each fail open or leave the Mac.
2. **Move to a Unix socket in `~/.jevgate/` (dir 0700), keep the door key as a second guard.** Gains: no port clash, no browser reach, `getpeereid` check. Loses: nothing measured. gate.sh change = one curl flag (`--unix-socket`); engine change = `--uds`. Keep TCP as an option for the Kaggle/dev case.
3. **Do not replace the inference code.** The value is in T1's head and session snapshots. Re-test llama.cpp only for the T2 verdict (UDS, `--sleep-idle-seconds`, slots) if memory is a real problem.
4. **Idle unload is the main memory lever.** Try launchd `Sockets` + exit-after-idle, but first measure cold load time; if it is above ~8 s, the first call after idle must answer ask (not wait), while the model loads in the background.
5. **Egress gate is a complement.** A custom proxy (`httpProxyPort`) could allow/ask per new domain locally, but it removes Claude's own allowlist for that traffic and covers sandboxed Bash only. Claude Code already asks once per new domain. Gain for our ask rate: small (those asks are not our 64.8%; they are Claude Code's).
6. **Asks do not depend on the shape.** Industry leaders (auto mode, Codex, sandbox) cut asks by skipping classes of actions by consequence and by trusting the box. That is v2 plan items 1-2, not a deployment change.

### Experiments that would confirm
- E1 (CPU only, 10 min): switch the daemon to `--uds` and gate.sh to `--unix-socket`; run the existing hook tests; check that the Kaggle/doctor path still works; ping from a sandboxed Bash and see it blocked.
- E2 (cheap, needs a second macOS user or `sudo -u`): can another user connect to a 0600 socket in a 0700 dir? In a 0600 socket in a 0755 dir? Settles 3.4.
- E3 (one model run, when the lock is free): cold load time of 0.8B + 4B with `run.sh`; resident memory after load; time to first answer after launchd socket start.
- E4 (later): llama.cpp vs MLX parity for T2 verdict probabilities on 200 held-out states (max dp), plus speed with `cache_prompt` + `id_slot`.

## Comparison
| Option | Latency | Memory | Security | Asks impact | Effort |
|---|---|---|---|---|---|
| A. Today: FastAPI on TCP 8765 + key | hook ~7 ms + engine (T0/T1 < 60 ms, T2 ~2 s) | 8-12 GB always | Key file; port clashes; browser can reach port | none | 0 |
| B. Same, on a Unix socket (`--uds`) | same (6.9 vs 7.1 ms measured) | same | No clash, no browser, `getpeereid`; same-user limit unchanged | none | small (a flag each side + doctor) |
| C. B + launchd socket activation + idle exit | first call after idle = cold load (UNCLEAR, not measured) | 0 when idle | same as B | none, or a few extra asks on cold start | medium (check-in code, test) |
| D. `mlx_lm.server` | same order | similar | TCP only, no auth, needs front proxy | none | medium; loses T1 head and session cache |
| E. llama.cpp server (UDS, idle sleep, slots) | unknown (GGUF, Metal) | 0 when idle (`--sleep-idle-seconds`) | UDS + api-key-file | none | high (new weights, parity test, Qwen3.5 cache) |
| F. Ollama / LM Studio | unknown | unload after 5 min (Ollama) | TCP; LM Studio app not MIT | none | high; no session cache control; LM Studio fails Rule 3 |
| G. Sandbox egress proxy (own proxy on `httpProxyPort`) | per new domain | small proxy | strong for sandboxed Bash only; disables Claude's allowlist for that traffic | small; Claude Code already asks per domain | medium |
| H. MCP/http/prompt hook types | n/a | n/a | fail open, or cloud model | n/a | not usable as the gate |

## Recommendation (researcher's recommendation, not a decision)
Keep the daemon and the command hook (A). Do B now (low effort, fixes the measured port-clash bug). Do C only after E3 gives a cold-load time. Skip D, E, F for v2. Treat G as an optional add-on after the consequence-based policy exists.
Rests on: 1.3, 1.4, 1.7, 1.8 (other hook types fail open or leave the Mac); 3.2 (UDS costs no latency); 3.6 (collision is real); 4.3, 4.4, 4.5, 4.9 (our cache and head are not offered by servers); 4.8 (LM Studio licence); 2.4, 2.7 (proxy gate is partial); 5.5 (cold-load time unknown, so C is not yet safe); 6.1-6.4 (others reduce asks by trusting the box, not by moving the checker).
Assumptions: macOS enforces nothing we depend on about socket file modes (3.4); llama.cpp behaviour on Qwen3.5 untested.
