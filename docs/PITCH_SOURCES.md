# Sources for presenting the product

Every outside source we may cite when we present jevgate. Add new ones here as soon as they are verified
(full notes stay in `research_notes/`). Each row: claim, source, date checked, status.

## Why asking too often is a safety problem (approval fatigue)
Notes: [research_notes/approval-fatigue/papers.md](../research_notes/approval-fatigue/papers.md). Checked 2026-10-03.

| Claim | Source | Status |
|---|---|---|
| People clicked through Chrome's SSL warning 70.2% of the time (Firefox, 3 clicks: 33.0%), over 25M warnings | Akhawe & Felt, "Alice in Warningland", USENIX Security 2013, https://usenix.org/conference/usenixsecurity13/technical-sessions/paper/akhawe | VERIFIED |
| Only 17% paid attention to Android permissions; 3% understood them | Felt et al., SOUPS 2012, https://research.google/pubs/android-permissions-user-attention-comprehension-and-behavior/ | VERIFIED |
| The brain's attention to a repeated warning drops (fMRI); warnings that change their look resist this | Anderson, Vance et al., CHI 2015 https://scholarsarchive.byu.edu/facpub/1955 ; MISQ https://misq.org/tuning-out-security-warnings-a-longitudinal-examination-of-habituation-through-fmri-eye-tracking-and-field-experiments.html | VERIFIED |
| Every false alarm uses up scarce user attention | Böhme & Grossklags, NSPW 2011, https://pure.psu.edu/en/publications/the-security-cost-of-cheap-user-interaction/ | VERIFIED |
| "Claude Code users approve 93% of permission prompts" | Anthropic, Claude Code auto mode, 2026-03-25, https://anthropic.com/engineering/claude-code-auto-mode | VERIFIED |
| Auto mode classifier: 0.4% false positives, misses 17% of real overeager actions and 5.7% of synthetic exfiltration (Anthropic's own sets) | same | VERIFIED (their numbers, not ours) |
| Sandboxing cut permission prompts by 84% (Anthropic internal use) | Anthropic, Claude Code sandboxing, 2025-10-20, https://anthropic.com/engineering/claude-code-sandboxing | VERIFIED |

| Asking does not protect: people approved about two thirds of the agent overreach they were asked about (POLICY 66.8% approval; overreach blocked only 39.6-59.6%) | Yan, "Do User-Authored Permission Policies Improve Protection Against AI Agent Overreach?", arXiv 2608.27443 (full read 2026-10-05) | VERIFIED |
| Small judges (1B, 8B) used as agent-alignment checkers block attacks but destroy utility through false positives | Meta, LlamaFirewall, arXiv 2505.03574 (full read 2026-10-05) | VERIFIED |
| Even DeepMind's CaMeL triggers a policy check on 33.9% (normal) / 53.2% (strict) of benign tasks; authors name user fatigue | Debenedetti et al., CaMeL, arXiv 2503.18813, Tables 8-9 (full read 2026-10-05) | VERIFIED |

## Jev's weak points (why a different engine)
See [GOAL.md](../GOAL.md) and [reports/Jev AI decision maker.md](../reports/Jev%20AI%20decision%20maker.md) (Check Point: 59% of fake-evidence attacks flipped Jev's verdict).

## How Claude Code decides to ask (the baseline we compare with)
Notes: [research_notes/M10/claude_code_prompt_logic.md](../research_notes/M10/claude_code_prompt_logic.md). Checked 2026-10-03 (docs = newest; we run 2.1.274).

| Claim | Source | Status |
|---|---|---|
| Claude Code's own rule order is deny, then ask, then allow; a deny at any settings level beats any allow | https://code.claude.com/docs/en/permissions | VERIFIED |
| Bash rules are "not a security boundary": `Bash(curl *)` does not stop `/usr/bin/curl` or `sh -c 'curl ...'` | https://code.claude.com/docs/en/permissions ("What a Bash rule doesn't match") | VERIFIED |
| Sandbox auto-allow: Bash commands inside the OS sandbox run with no prompt; file tools, MCP and hooks run outside the sandbox | https://code.claude.com/docs/en/sandboxing | VERIFIED |
| Auto mode is the built-in start mode since Claude Code v2.1.283; a classifier model decides instead of the user | https://code.claude.com/docs/en/permission-modes | VERIFIED |

## Sandbox boundaries (checked 2026-10-05; notes: research_notes/v2-prep/facts.md)
| Claim | Source | Status |
|---|---|---|
| Claude Code's sandbox covers shell commands only; Read/Edit/Write/WebFetch, MCP servers, hooks and LSP run outside it | https://code.claude.com/docs/en/sandboxing ("What runs outside the sandbox") | VERIFIED |
| Claude Code sandbox reads most of the machine by default (including ~/.ssh); network allowlist starts empty; the proxy filters by host name without inspecting TLS, so domain fronting is possible | same ("What the sandbox restricts", "Security limitations") | VERIFIED |
| In Claude Code, a matching allow rule (e.g. `Bash(curl *)`) also approves the unsandboxed retry with no prompt | same ("The unsandboxed retry escape hatch") | VERIFIED |
| OpenAI Codex auto-review "evaluates only actions that already need approval"; actions inside the sandbox get no extra review | https://developers.openai.com/codex/agent-approvals-security (redirects to learn.chatgpt.com/docs/agent-approvals-security) | VERIFIED (fetch summary) |

## Deployment facts (2026-10-05, research_notes/v2-prep/deployment_options.md)
| Claim | Source | Status |
|---|---|---|
| In Claude Code PreToolUse, a timed-out command, http or mcp_tool hook does not block; http connection failure and non-2xx are non-blocking; only exit code 2 blocks | https://code.claude.com/docs/en/hooks | VERIFIED |
| Claude Code sandbox: commands reach the network only through a local proxy with a domain allowlist (empty by default); a custom proxy can be set with httpProxyPort/socksProxyPort, then the proxy must filter everything itself; file tools, MCP servers and hooks run outside the sandbox | https://code.claude.com/docs/en/sandboxing | VERIFIED |
| The sandbox proxy filters by client-supplied hostname and does not inspect TLS by default | https://code.claude.com/docs/en/sandboxing ("Security limitations") | VERIFIED |
| GitHub Copilot agent firewall applies only to processes started via its Bash tool, not to MCP server processes, and is "not a comprehensive security solution" | https://docs.github.com/en/copilot/how-tos/use-copilot-agents/coding-agent/customize-the-agent-firewall | VERIFIED |
| Claude Code auto mode: stage-1 single-token filter, stage 2 reasoning only if flagged; tool outputs stripped; reads and in-project edits skip the classifier | https://anthropic.com/engineering/claude-code-auto-mode | VERIFIED |
| A Unix-socket hook call (curl --unix-socket) costs the same as TCP on this Mac: 6.9 vs 7.1 ms per call, 100 calls each, trivial server | measured 2026-10-05, no model | VERIFIED (own measurement) |

