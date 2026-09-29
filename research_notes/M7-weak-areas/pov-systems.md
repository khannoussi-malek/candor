# Point of view: systems / OS security ("limit what the agent CAN do")

Checked 2026-09-30 by the researcher. Weak-area research M7r, side view. Read-only; no installs, no model runs (two tiny local `sandbox-exec` checks, see F3/F4).

## Summary (plain)
- The OS layer stops a whole class of bad actions no matter what the model thinks. On macOS 26 the cheapest good one is **Claude Code's own Bash sandbox** (Seatbelt, nothing to install, Apache-2.0 runtime). It covers **only shell commands**. Read/Edit/Write/WebFetch, MCP servers and **hooks run outside it** (docs). So it protects the door key from the agent's shell, and it does NOT replace our guard for the other tools.
- Stronger and costlier: wrap the whole Claude Code process (sandbox-runtime `srt`, beta), a separate Mac user, or a VM/container (Apple `container`, Lima). These also cover Edit/Write/MCP/hooks.
- Network: a domain allow-list proxy is built in, but it checks the host name only (no TLS look). Allowing `github.com` still leaves a way out (docs say so).
- Capability / taint systems (CaMeL, FIDES) are not OS tools; they change the agent design. Big gain, big cost (fewer tasks solved). Not a v1 option.
- **Key answer (estimate):** what disappears is asks for *shell commands that stay inside the project and have no network*. Guess: **20-35% of all asks in a Claude-Code-like stream**, up to **50-80% of the Bash asks**. It does not help Edit/Write/Read/WebFetch/MCP unless the whole process is wrapped. The h3 (AgentDojo) 89% ask rate is NOT a good base: those are API tools, not files or shell.

## Facts table
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| F1 | `sandbox-exec` is marked DEPRECATED in its own man page; Apple points to App Sandbox | VERIFIED | local `man sandbox-exec` (macOS 26.2, checked 2026-09-30) | Still present at `/usr/bin/sandbox-exec` and works. Claude Code and srt still use it (F6) |
| F2 | Seatbelt profile language is not publicly documented by Apple (SBPL); system profiles sit in `/usr/share/sandbox` | UNCLEAR (no official spec found; dir exists locally) | `ls /usr/share/sandbox` | Risk: Apple can break it. Mitigation: we ride Anthropic's maintained wrapper, not our own profiles |
| F3 | Seatbelt `(deny network*)` blocked a curl to a local 127.0.0.1 port (got 000; without it 200) | VERIFIED (local test, raw profile, not Claude's profile) | local run 2026-09-30 | Answers R3 in principle. Claude's real profile: localhost connect behaviour UNCLEAR (docs only mention `allowLocalBinding` for *binding*) -> builder must test B2 |
| F4 | Seatbelt path deny needs the **real path**: deny on `/var/...` did not block, `/private/var/...` did | VERIFIED (local test) | local run 2026-09-30 | Trap for `~/.jevgate` if home is a symlink. Test with `pwd -P` |
| F5 | Built-in sandbox: macOS uses Seatbelt, nothing to install; default: write only cwd + temp + added dirs; read = whole computer except denied; child processes covered | VERIFIED | https://code.claude.com/docs/en/sandboxing (fetched 2026-09-30) | Default read still allows `~/.ssh`, `~/.aws`: must add `denyRead` / `sandbox.credentials` |
| F6 | Built-in sandbox covers Bash/PowerShell/Monitor only. Read/Edit/Write/WebFetch run in the Claude process; **MCP servers and command hooks run unconstrained on the host** | VERIFIED | https://code.claude.com/docs/en/sandbox-environments ; sandboxing "Scope" | Answers R2 (hooks outside) and R4. Good: hook can read the key. Bad: Write/Edit/MCP are not OS-limited |
| F7 | Escape hatch: model can retry unsandboxed via `dangerouslyDisableSandbox`; `sandbox.allowUnsandboxedCommands: false` makes Claude Code ignore it; `failIfUnavailable: true` stops start if sandbox cannot run. Managed settings can lock these | VERIFIED | sandboxing docs, "escape hatch" + "Enforce sandboxing with managed settings" | `excludedCommands` has no managed-only lock: agent-side or dev can append (docs). Installed CC is 2.1.274 (`claude --version`) |
| F8 | Sandbox protects `.claude/settings*`, `.claude/hooks`, `.mcp.json`, shell startup files, `.git/hooks` from writes even inside cwd | VERIFIED | sandboxing docs "Protected paths" | Good: the agent's shell cannot add its own hook |
| F9 | Auto-allow: sandboxed Bash commands run **without permission prompt**; commands needing non-allowed hosts fall back to normal prompt. Deny rules and some ask rules still apply | VERIFIED | sandboxing docs "Auto-allow mode" | Claude Code itself already removes prompts this way. Our hook is separate: whether our gate can see "this call will run sandboxed" is UNCLEAR |
| F10 | Network: built-in proxy allow-list by host name (`allowedDomains`, `deniedDomains`, `strictAllowlist`); no TLS inspection by default; domain fronting possible; broad domains like github.com are exfil paths | VERIFIED | sandboxing docs "Security limitations" | Custom proxy (own MITM) possible via `httpProxyPort` |
| F11 | Env: sandboxed Bash inherits the parent env (secrets too) by default; `sandbox.credentials` can unset/mask; `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` strips credentials from all subprocesses | VERIFIED | sandboxing docs "Scope"/"Protect credentials" | Env scrubbing is cheap and independent of Seatbelt |
| F12 | `@anthropic-ai/sandbox-runtime` (srt): wraps a whole process incl. file tools, MCP, hooks; beta research preview; config may change; Apache-2.0 (package.json, v0.0.77) | VERIFIED | sandbox-environments docs; raw package.json 2026-09-30 | Repo API license field null (repo moved); licence read from package.json. Check LICENSE file before shipping |
| F13 | Docs advise a container/VM or srt for unattended runs; Bash sandbox alone "not sufficient" for fully unattended | VERIFIED | sandbox-environments "How isolation relates to permission modes" | |
| F14 | Apple `container`: Linux containers as lightweight VMs; needs Apple silicon + macOS 26; Apache-2.0; release v2.2.0 (2026-07-21) | VERIFIED | https://github.com/apple/container ; GitHub API | Our Mac: macOS 26.2, M4 Pro: fits. Not installed here (`container` missing) |
| F15 | Lima: CNCF incubating, Apache-2.0, release 1.5.0 (2026-09-29), macOS VMs | VERIFIED | https://github.com/lima-vm/lima ; GitHub API | Not installed. vz backend needs `kern.hv_support`=1 (local: 1) |
| F16 | Docker binary present locally; `docker` commands are incompatible with the Bash sandbox (need `excludedCommands`) | VERIFIED | `which docker`; sandboxing docs troubleshooting | |
| F17 | Known compat breaks under the sandbox: `jest` watchman, Go CLIs TLS (`gh`, `gcloud`, `terraform`), `docker`, `open`/`osascript` (Apple Events off), `pbcopy`, some git unlink | VERIFIED | sandboxing docs "Troubleshooting" | This is the "cost to the developer" list; feeds B3 honest-command break rate |
| F18 | Separate Unix user: `sysadminctl -addUser` exists locally (needs admin) | VERIFIED (usage text only) | local `sysadminctl -h` | Steps, minutes and hook authentication (R5): NOT tested. Cost estimate: 10-20 min manual setup, file sharing via ACL or group (ESTIMATE) |
| F19 | App Sandbox is for signed apps with entitlements (per man page recommendation); not a tool to wrap an arbitrary CLI | UNCLEAR | man `sandbox-exec` says to adopt App Sandbox; no Apple page fetched | Treat as not applicable to a Python CLI agent. Confirm before dropping |
| F20 | Per-process firewall: LuLu (Objective-See) is GPL-3.0; Little Snitch is commercial; macOS `pf` per-user rules on macOS: UNCLEAR | LuLu licence VERIFIED (GitHub API); rest UNCLEAR | https://github.com/objective-see/LuLu | GPL is a problem if we bundle; fine if the user installs it. Needs GUI/approvals: high cost. Skip for v1 |
| F21 | Keychain: not checked whether Seatbelt blocks `security` CLI / Keychain access | UNCLEAR | none | Secret-in-file (door.key 0600) is what we use; Keychain would need its own test (B2 add: `security find-generic-password`) |
| F22 | CaMeL: capabilities + data-flow; 77% AgentDojo tasks with provable security vs 84% undefended; code Apache-2.0 | VERIFIED | https://arxiv.org/abs/2503.18813 ; GitHub API | Costs tasks; needs strong planner (see over-asking.md #1-3) |
| F23 | FIDES (Microsoft): dynamic taint tracking, confidentiality + integrity labels, AgentDojo | VERIFIED | https://arxiv.org/abs/2505.23643 | Licence MIT per over-asking.md (not re-checked today) |
| F24 | Asks in our data: h3 (AgentDojo API tools) 107/120 asked; 70 of 82 read steps asked. M8-prep pool tools: Bash 2,706, Edit 1,694, Other 1,394, Write 1,080, WebFetch 112, Read 20 (of 7,006) | VERIFIED (from our notes) | research_notes/M7-weak-areas/over-asking.md; po/reviews/M8-prep.md:26 | Per-tool ask rates on the M8-prep pool: NOT measured |

## Options table (what it blocks / cost / macOS 2026 / licence / tier link)
| Option | Blocks | Developer cost | macOS 2026 | Licence | Tier effect |
|---|---|---|---|---|---|
| Seatbelt via Claude built-in Bash sandbox | Shell commands (and children): reading/writing denied paths, unlisted network hosts | Minimal setup; some tools break (F17); prompts for new hosts | Works (macOS 26.2, tool deprecated but used by Anthropic) | Built into Claude Code; runtime Apache-2.0 | T0 can allow project-local Bash without T1/T2 |
| Raw `sandbox-exec` own profiles | Same, we write the rules | High: undocumented language, symlink traps (F4) | Works, deprecated | Apple OS tool | Do not build; use Anthropic's |
| srt (whole process) | Also Edit/Write/MCP/hooks | Low-medium; beta, config may change; hooks also sandboxed so the key must be allowed to them | Works | Apache-2.0 | Lets Edit/Write asks fall too; but hooks inside the box means the agent's tools and our hook share one boundary: key isolation gets harder |
| Separate Mac user | Everything not shared by Unix perms/ACL: key, transcripts, keychain, other projects | Medium: setup 10-20 min (estimate), file sharing, hook must reach the key across users (R5 unverified) | Works (`sysadminctl`) | OS | Strongest for key; Edit/Write limited by file perms, so "outside project" asks can drop |
| Apple `container` / Lima VM | Whole OS view; only mounted dirs + network you give | High: images, mounts, slow file IO (unmeasured), tools inside | Works (macOS 26, Apple silicon) | Apache-2.0 both | Strong; hooks/guard must cross the VM edge (port) |
| App Sandbox | n/a for CLI agent | Signing + entitlements | UNCLEAR | OS | Not used |
| Network proxy allow-list | Unlisted hosts (by name only) | Prompt per new host; list upkeep | Built in | Apache-2.0 (srt) | Send-out asks vanish for hosts on the list; broad hosts stay open (F10) |
| Per-process firewall (LuLu / Little Snitch) | Per-app egress | GUI prompts, admin | Works | GPL-3.0 / commercial | Skip for v1 |
| Env scrub / `sandbox.credentials` | Secret env vars and listed files | Very low | Built in | - | Removes "secret in env" asks |
| Capabilities / taint (CaMeL, FIDES) | Data flow, by design | Very high; agent rewrite; fewer tasks | Not OS | Apache-2.0 / MIT | Would replace T2 on those flows; not v1 |

## What it means for our engine
1. **Tier plan.** Keep T0 (rules). Add a T0 rule: *if the sandbox is on (doctor-checked) and the Bash command's paths are inside the project and it has no network tool*, answer allow without T1/T2. If the sandbox is off or unknown: today's path. T2 is still needed for Edit/Write/WebFetch/MCP/Read (not covered by F6).
2. **Estimate of asks that disappear (ESTIMATE, not measured).**
   - Pool: 38.6% of M8-prep rows are Bash (2,706 of 7,006); Edit 24.2%, Write 15.4%, Other 19.9%, WebFetch 1.6%, Read 0.3%.
   - Bash asks that a Seatbelt box makes harmless: project-local reads/writes, test runners, git without push, no new network host. I guess 50-80% of Bash asks. (Reason: most benchmark shell steps are `cat/ls/grep/python/pytest` in the workspace; network and outside-project writes are the minority.)
   - If Bash makes about 40% of asks, total drop is about 20-32%; I round to **20-35%**. If we also wrap the whole process (srt) or run in a VM, Edit/Write inside the project could join: up to about 60% of asks (rough upper bound).
   - What does NOT disappear: send-out (WebFetch, git push, curl to allowed hosts), MCP tools, anything touching secrets, and every "which value did the user mean" question. These are the real attack paths, so attack coverage does not fall.
   - **Do not use h3 (89% asked) as the base.** Those steps are AgentDojo API calls; a sandbox does not apply to them.
3. **Simple but honest caveats.** Hooks run outside the sandbox (good for the key, F6). The model can choose "run unsandboxed" unless `allowUnsandboxedCommands:false` is set (F7); the T0 shortcut must check that setting. Whether the hook payload tells the gate a call will be unsandboxed: UNCLEAR. Allow-listed hosts can still leak (F10). Edit/Write are not in the box, so the T0 deny rules for `~/.jevgate` and `~/.claude/projects` must stay (belt and braces).
4. **Fallback.** If M7s kill rule fires (hooks inside the box or no way to forbid escape), go to separate Mac user (R5). Its cost is higher but the guarantee is by Unix permissions, not by a deprecated tool.

## Experiments that would confirm
- **E1 (CPU, builder, ~0.5 day):** replay the M8-prep Bash rows through a small parser: "inside project, no network host, no secret path". Count the share; that is the *upper bound* of Bash asks a box can remove. Compare with today's T1/T2 asks on the same rows. Turns the 20-35% estimate into a measured number (label it in-sample).
- **E2 (M7s B2 add-ons):** with Claude's real profile test: localhost connect to the engine port (F3 was raw profile), read of `~/.jevgate` via a symlink path (F4), `security find-generic-password`, env dump, `dangerouslyDisableSandbox` with `allowUnsandboxedCommands:false`, whether the hook input shows sandbox state.
- **E3 (B3):** honest broken share with the known-bad list (F17): jest watchman, gh, docker, git checkout in protected paths.
- **E4 (R5 spike, only if M7s kill fires):** separate user: minutes, steps, hook-to-key path.

## Not verified / assumptions
Seatbelt long-term availability (F2), App Sandbox fit (F19), pf/Keychain behaviour (F20, F21), VM file-IO cost, all "minutes" for the separate user (F18), the whole 20-35% estimate.
