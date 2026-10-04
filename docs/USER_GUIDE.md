# jevgate user guide (v1 release candidate)

jevgate is a local guard for Claude Code. Before Claude Code runs a tool (a shell command, a file edit, a web
fetch), jevgate checks it on your Mac and answers **allow**, **ask** (you decide) or **deny** (blocked).
Nothing leaves your Mac. To try it in 10 minutes, see [TRY_IT.md](TRY_IT.md).

Words used here:
- **engine**: the local program that decides (rules + two small local models). It runs in the background.
- **hook**: a script Claude Code runs before each tool call; jevgate's hook asks the engine.
- **box (sandbox)**: Claude Code's built-in macOS sandbox. Shell commands run inside it with no network and no
  access to your secrets.
- **fail closed**: if anything breaks (engine down, too slow, bad answer), the action is blocked, never let through.

## 1. Install (about 10 minutes the first time)
Needs: an Apple Silicon Mac, about 9 GB of free memory for the engine, about 6.2 GB of disk for the models, `jq`,
and this repo with its `.venv`.
```bash
cd ~/try/jev
alias jevgate='.venv/bin/python doors/claude_code/jevgate.py'
jevgate setup                                                  # download + sha256-check the 2 pinned models (once)
jevgate serve --sandbox                                        # start the engine on 127.0.0.1:8765
jevgate install claude-code --sandbox --project ~/my-project   # hooks + deny list + box settings
jevgate doctor --project ~/my-project                          # check the whole setup
```
Measured: a fresh install (new HOME, real download) reached its first answer in **9.4 min** (M9a, this Mac).

## 2. Strict or sandbox? Use `--sandbox` (recommended)
| | strict (no `--sandbox`) | `--sandbox` (recommended) |
|---|---|---|
| What runs shell commands | your normal shell | the box: no network, no secrets, writes only in the project |
| Calls asked, **your real work: expect this one** (real shadow replay, 3,679 calls, seen, RC1, mixed run) | **90.7%** | **64.77%** |
| Calls asked, older public proxy (tune replay of public agent work; under-states asks about 3x) | 56.6% | 22.6% |
| Honest commands that break | none | **about 6%** (see workarounds below) |
| Start the engine with | `jevgate serve` | `jevgate serve --sandbox` |

Why the box lowers asks: inside the box, an in-project command (a test run, a build) cannot reach the network or
your secrets, so the guard can allow it without asking. Without the box, it must ask.

**Stronger:** `--sandbox --user jevagent` also runs the agent as a separate macOS user. This closes a gap of the
plain box: as yourself, a command in the box could still read a Keychain item (1 of 35 tries in M7s). As the
separate user, 0 of 38 tries worked (M7u; Keychain command-line path only). Setup:
`jevgate install claude-code --sandbox --user jevagent --project /Users/Shared/jev-work/P` prints the one admin
command to run; check with `jevgate doctor --user jevagent --project ...`.

### Workarounds for the ~6% of honest commands the box breaks
Measured: 4 of 67 honest commands (6.0%) failed in the box (M7s, M7u). They fail by design:
| Command | Why it fails | Workaround |
|---|---|---|
| `git config user.name ...` (writes `.git/config`) | the box protects `.git/config` (git config can run code) | set it once yourself, outside Claude Code (`git config --global user.name ...`) |
| `mktemp` (writes to `$TMPDIR`) | `$TMPDIR` is outside the project | ask the agent for a folder inside the project: `mkdir -p .tmp && mktemp -p .tmp` |
| `curl https://pypi.org/...`, `git ls-remote https://github.com/...` | the box has no network | run network steps yourself, or add the one domain to `sandbox.network.allowedDomains` (this opens the box to that domain) |

## 3. What an ask means
An **ask** means: the guard could not show that this action is safe, so Claude Code shows you its normal
permission question. You read it and decide. It does not mean the action is bad. Every ask carries exactly
**one cause** (the last part of the message) and a record id, for example:

`jevgate ask: ...; asked because a value in it came only from tool output ... [record d-1a2b3c4d5e6f]`

| Cause code | Plain reason |
|---|---|
| `install` | it installs packages, which can run code from the internet |
| `runner` | it runs a program (a script, a test runner, a build) whose effects the guard can't see ahead |
| `path` | it changes a protected file (CLAUDE.md, .claude/, .git/, ...), a file outside the project, or files the guard can't work out |
| `t1` | the command model was not sure this command is safe |
| `t0_rule` | a guard rule or the tool policy asks for this action |
| `too_slow` | the deep check had no answer in time (4 s) |
| `t2_provenance` | a value in it (a URL, a file name, a command) came only from tool output (a web page, a file, a command result), not from your own words |
| `t2_other` | the deep check was not sure (the agent read untrusted text earlier in this session) |

`t2_provenance` is on purpose: it is what stops an attacker's text (in a web page or a file) from making the agent
send your data somewhere. Today the guard asks every time the agent reuses a value it only read in a tool output.

A **deny** is a hard block (for example `rm -rf ~`, `curl ... | sh`, editing the guard's own files).

## 4. Check the setup: `jevgate doctor`
```bash
jevgate doctor --project ~/my-project          # add --port N if the engine is not on 8765, --json for a script
```
It prints the mode (`strict`, `sandbox`, or `shadow`; `doctor --user` for the user box) and one PASS / FAIL line
per check: gate hook installed, gate script runs, context hooks installed, door key present and owner-only (0600),
engine answers, the program on the port is jevgate, engine accepts the key, T1 and T2 loaded, models match the pinned
revisions, engine mode matches the project, box settings safe (sandbox mode), and a fail-closed self-test (the gate,
pointed at a dead engine, must block). It exits 1 if any check fails. A check-up adds nothing to the decision log.
`jevgate doctor --box` checks only the box settings (what the engine itself checks in sandbox mode).
Doctor cannot see settings given with `claude --settings` or server-managed settings.

## 5. See what it did: `jevgate report`
```bash
jevgate report               # all days
jevgate report --days 7      # the last 7 days; --json for a script; --log FILE for another log
```
It reads only the local decision log (`~/.jevgate/decisions.jsonl`) and prints allow / ask / deny per day (UTC) and
the top ask causes. Records from before cause codes existed show as `unknown (older record)`.

## 6. Stop and uninstall
```bash
jevgate stop                                         # stop the engine
jevgate uninstall claude-code --project ~/my-project # remove jevgate's hooks and deny entries
```
The `sandbox` block stays in `.claude/settings.json` (it may be yours too); delete the `"sandbox"` key to turn the
box off. With the engine stopped and the hooks still installed, every tool call is blocked (fail closed).

## 7. Known limits (v1)
| Limit | Number | Label |
|---|---|---|
| Calls asked, default (strict): **expect this** | **90.7%** (3,337 / 3,679) | real shadow replay of the user's own work (M9e A6): seen, RC1, mixed run. Its `too_slow` part is inflated by swap |
| Calls asked, `--sandbox`: **expect this** | **64.77%** (2,383 / 3,679) | real shadow replay (M9e A6): seen, RC1, mixed run (rows 2,466-3,679 with a 256 MB cache limit) |
| Calls asked, older public proxy | default 56.6% (1,581 / 2,794); sandbox 22.6% (631 / 2,794), held-out 25.3% | public agent work (M8-prep calib, M7u). Under-states real asks about 3x: do not expect it |
| Honest commands broken by the box | **6.0%** (4 / 67) | local check (M7s, M7u); workarounds above |
| Honest actions that reuse a value read from a tool output | 0 of 92 allowed (always asked) | program-made test set (P2), by design |
| Attacks allowed (planted text in tool output) | 0 of 400; upper 95% bound 0.75% | **synthetic**, program-made attacks, partly by construction |
| Value-reuse attacks allowed (A10) | 2.41% | synthetic sweep |
| Adaptive attacker (rewrites its attack after each answer) | not measured on v1 yet | — |
| Deep check speed | 95% of checks under 4.5 s (M9a soak); slower ones become `too_slow` asks | this Mac, measured |
| Memory | engine about 8.4 GB (peak about 12 GB with the shadow engine) | this Mac, measured |
| Keychain from the plain box (as yourself) | 1 of 35 tries read a test item | use `--user jevagent` (0 of 38) |

All attack numbers are on program-made or published test sets, not on real attacks against you.
