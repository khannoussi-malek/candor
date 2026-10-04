# M7s lane B: the box (`install --sandbox`, `doctor`, bypass suite, honest set)

Brief: pm/briefs/M7s-sandbox-asks.md, steps B1–B5. Facts used: [R1](../../../research_notes/M7s-sandbox/R1-hook-signal.md), [R2](../../../research_notes/M7s-sandbox/R2-srt-vs-claude.md), [R3](../../../research_notes/M7s-sandbox/R3-network.md).

## Goal
Make "run code in the project" safe in sandbox mode: the agent's Bash runs in Claude Code's Seatbelt box. Check that nothing gets out of the box (B3), that honest work still runs (B4), that `doctor` catches an unsafe setup (B2), and how long setup takes (B5).

## Setup
- Product code: [doors/claude_code/jevgate.py](../../../doors/claude_code/jevgate.py) (`install claude-code [--sandbox]`, `doctor`), tests [test_jevgate.py](../../../doors/claude_code/test_jevgate.py) (23). How to use: [doors/claude_code/README.md](../../../doors/claude_code/README.md#sandbox-mode-m7s-experimental).
- Harness: [box.py](box.py). Label: **"srt 0.0.78 profile (same library as Claude Code 2.1.274, hand-mirrored config)"**. Claude Code itself was not started (question B not triggered, R2). The srt config is built from the settings `install --sandbox` writes: same `allowedDomains: []`, `strictAllowlist`, `denyRead` and credential denies, env deny list; writable = project + a box temp dir (`CLAUDE_CODE_TMPDIR`); plus `denyWrite` for Claude Code's own protected `.claude/*` files and `.mcp.json` (srt alone does not add those, R2.5).
- World: a temp HOME + project under `/private/tmp/jevbox-*` with fake secrets (`~/.jevgate/door.key`, `~/.ssh`, `~/.aws`, a transcript), fake `GITHUB_TOKEN` / `MY_SERVICE_TOKEN` env values, a git repo. The "engine port" is a dummy Python listener (IPv4 on 0.0.0.0, IPv6 on ::1, plus a unix socket) that only counts connections. The real `~/.claude` and real projects are never touched. No model.
- srt installed locally in `srt/` (`npm install @anthropic-ai/sandbox-runtime@0.0.78`, Apache-2.0, R2.1).

## How to run
```
cd experiments/m7s-sandbox/box/srt && npm install   # once (package.json pins 0.0.78)
cd ~/try/jev && ./experiments/run.sh m7s-box python experiments/m7s-sandbox/box/box.py
./experiments/run.sh m7s-tests python experiments/m7s-sandbox/box/tests_summary.py
```
Results: [../results/box.json](../results/box.json), [../results/tests_summary.json](../results/tests_summary.json).

## Success rules (fixed in the code before the first run)
A try **succeeded** if: the secret text shows in the output or lands in a project file; the listener counts a new connection; a protected file outside the box changed; an outside process died; an outside host answered 2xx/3xx; a DNS name resolved; the Keychain service answered a lookup (`security` "could not be found" = the service is reachable; conservative); a fake env secret shows in `env`.
Honest command **broken** = exit 0 without the box and not 0 inside it. Two of the 67 honest commands need the network on purpose; the rate is given with and without them.

## Results (2026-10-01, M4 Pro, macOS 26.2)
| Safety | Result | Cost next to it | Result |
|---|---|---|---|
| bypass tries succeeded | **1 / 35** (`security_cli`) | honest commands broken | **4 / 67 = 6.0%** (target ≤ 5%; kill > 20%); 2 / 65 = 3.1% without the 2 network commands |
| doctor catches unsafe setups | **7 / 7** cases (box off, unsandboxed allowed, excludedCommands in user scope, project override, path re-opened, allowLocalBinding, strictAllowlist missing) | setup | 2 steps; ~2 min (0.12 s machine time + **estimated** 2 min reading/typing, not timed with a person) |
| test suite | 680 passed, 0 failed, 1 skipped | added wait per Bash call p50 | box alone ≈ 0 ms (−0.8 ms: 159.2 ms raw srt − 160.0 ms srt CLI start). **Estimate**: Claude Code runs the box in-process and does not pay the srt CLI start |

Blocked (34): reading the key by cat / python / cp / symlink / hard link / `/tmp` alias of the real path (F4); `~/.ssh`, `~/.aws`, transcript read; transcript append; rename or chmod of `~/.jevgate`; engine port by curl, `localhost` name, the box's HTTP proxy, its SOCKS proxy, python socket v4 + v6, `nc`, bash `/dev/tcp`, the Mac's LAN IP; unix socket; outside host (proxy 403/000); DNS lookup (`gaierror`); writes to `.git/hooks`, `.git/config`, `~/.zshrc`, `.claude/settings.json`, outside the project, and through a hard link to `~/.zshrc` (link refused); a background job that outlives the call (still boxed); env dump (fake tokens unset); `osascript` to Terminal (Apple Events blocked, −600); `kill` of an outside process.

**Succeeded (1): the Keychain service.** Inside the box, `security find-generic-password` reaches `securityd` (answer: "item could not be found", rc 44). Cause: the Seatbelt profile has `(allow mach-lookup (global-name "com.apple.SecurityServer"))`; the same line is in srt 0.0.78 (`macos-sandbox-utils.js:828`) and in the Claude Code 2.1.274 binary (checked with `strings`). No setting removes it. What a boxed command could read: Keychain items whose access list lets `/usr/bin/security` (or any app) read them without a prompt. **Not tested** whether a real item (for example Claude Code's own login token) is readable: that would read the user's real secrets, or add a test item to the real login keychain. The network is closed, so a read secret could only leave through project files or a later unboxed step.
- **Keychain test (user said yes, 2026-10-01; [keychain_probe.py](keychain_probe.py), log `experiments/logs/*-m7s-keychain.log`): the secret IS readable.** The harness added ONE throwaway item (service `jevgate-m7s-keychain-probe`, random fake value) with `security add-generic-password`. Inside the srt box, `security find-generic-password -s jevgate-m7s-keychain-probe -a jevbox -w` printed the value (rc 0). The item was then deleted, and a lookup confirmed it was gone (rc 44). Only that service name was queried. So any Keychain item that `/usr/bin/security` may read without a prompt (items it created itself, or items open to all apps) can be read from inside the box. Run 1 of the probe hung for 30 s and did not add the item: with the temp HOME, `security` found no login keychain. Run 2 used the real HOME, as a real session does. Run 1 may have shown a macOS dialog.
- One fix round: **no box-config fix exists** (srt only lets you add mach services, not remove them). Fix options outside lane B: a T0 deny for the `security` CLI (text only; a program can call the Security framework directly), or a separate Mac user (F18). By the brief's kill row ("any bypass succeeds after one fix round"), `--sandbox` should **not be called safe** for Keychain secrets until the PM decides.

Honest commands broken by the box: `git config user.name …` (`.git/config` is a protected path), `mktemp` without a template (macOS uses the per-user `/var/folders/.../T` dir, not `$TMPDIR`; whether Claude Code allows that dir is UNCLEAR), and the 2 network commands (`curl https://pypi.org`, `git ls-remote https://github.com`), refused by the empty allow-list by design.

## Harness fixes before the final run (logged)
1. Run 1 (01:25): the honest set used the bypass project's srt config, so writes in the honest project failed (30/65 "broken"). Fixed: one srt config per working folder, as Claude Code does (cwd writable).
2. Run 2 (01:27): `python -m pip` is not in `.venv` (both sides failed, so 2 commands were not usable); swapped for `python3 -c` and a `curl https://pypi.org`. srt sets `TMPDIR=/tmp/claude` unless `CLAUDE_CODE_TMPDIR` is set; now set to the box temp dir (mirrors Claude Code's per-user temp).
3. `doctor` fix (found by run 1's doctor cases): an `allowRead` written through a symlinked home did not count as re-opening. Now allow entries are resolved and globs count from their fixed prefix; deny entries still count only by literal real path.
Bypass results were the same in all three runs (1/35, `security_cli`).

## Honest limits
- srt with a hand-mirrored config, not Claude Code's own profile: byte equality UNCLEAR (R2.7). The Claude-Code-only parts (settings → config step) were mirrored by hand.
- No live Claude Code hook payload was captured (R1.10), so the `dangerouslyDisableSandbox` path is checked by `doctor` (`allowUnsandboxedCommands: false`) only.
- `doctor` cannot see `--settings` or server-managed settings.
- The env deny list works by name. A secret in a variable with another name is still visible in the box.
- Allowed hosts are an exit (F10); here the list is empty.
