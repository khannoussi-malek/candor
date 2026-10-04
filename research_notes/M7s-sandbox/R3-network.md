# R3: network inside the box (strict allow-list, localhost)
Checked 2026-10-01 by the researcher. Read-only: srt 0.0.78 source (npm tarball unpacked in scratchpad), Claude Code 2.1.274 binary strings, docs. No box was run.

## Summary (plain)
- With an **empty** `allowedDomains` array the Seatbelt profile allows outbound only to the box's own proxy port on localhost. Every other host and every other localhost port is blocked by the OS rule. So a connect to a dummy "engine port" is blocked unless that port is the proxy port or `allowLocalBinding` is true.
- Trap 1: if `allowedDomains` is **missing** (undefined) in srt, the profile is `(allow network*)`: no network limit at all. Claude Code always sends `network:{allowedDomains:...}` (seen in the binary), but our own srt config in B3 must always set `allowedDomains: []`.
- Trap 2: `allowLocalBinding:true` adds `(allow network-outbound (remote ip "localhost:*"))`: the engine port would be reachable. Never set it.
- Trap 3: without `strictAllowlist`, a not-allowed host makes Claude Code **ask the user** (prompt). With `strictAllowlist:true` (user/managed/`--settings` scope only; ignored in project files; needs CC >= 2.1.219) the host is denied silently. We run 2.1.274: ok. Because project files cannot set it, `install --sandbox` must write it to user settings (or `--settings`).
- Through the proxy, hostnames that resolve to loopback, link-local, this Mac's own addresses are refused (resolved-address check), unless the IP literal is itself allow-listed.
- Still open: DNS and allowed-host tricks (domain fronting; allowed host = exit, F10). Real-profile test belongs to B3.

## Facts
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| R3.1 | srt: "An empty allowedDomains list means no network access" | VERIFIED | srt README.md:122 (raw GitHub main), 2026-10-01 | |
| R3.2 | Profile: needsNetworkRestriction false => `(allow network*)`; true => only listed rules. `hasNetworkConfig = allowedDomains !== undefined` | VERIFIED | package/dist/sandbox/macos-sandbox-utils.js:847-849 ; sandbox-manager.js:1320-1323 (srt 0.0.78) | Undefined = open network. B3 must set `[]` |
| R3.3 | Localhost outbound rule exists only for proxy ports and, if `allowLocalBinding`, `localhost:*` | VERIFIED | macos-sandbox-utils.js:872-876, 901-913 | Answers F3 for the real generator. Raw-profile test F3 was on a hand profile |
| R3.4 | Claude Code 2.1.274 embeds the same generator (function signature `({readConfig,writeConfig,httpProxyPort,socksProxyPort,needsNetworkRestriction,allowUnixSockets,allowAllUnixSockets,allowLocalBinding,...})`) and always passes `network:{allowedDomains:w}` | VERIFIED | binary strings 2026-10-01 | Same code, so same profile logic |
| R3.5 | `strictAllowlist`: denies hosts not in allowlist, no prompt; only user, managed or `--settings` scope; needs v2.1.219+; applies to sandboxed commands only (WebFetch still follows its own rules) | VERIFIED | https://code.claude.com/docs/en/sandboxing (network section); binary `restrictive:!0` list | Project settings cannot enable it |
| R3.6 | Resolved-address guard: allowed hostname resolving to loopback / link-local / own interface IPs / metadata IPs is refused; IP literal in allow-list overrides | VERIFIED | srt README.md:361-365 | |
| R3.7 | Unix sockets blocked by default on macOS unless `allowUnixSockets` / `allowAllUnixSockets` | VERIFIED | macos-sandbox-utils.js:880-900 comment; README:389-398 | Do not allow `docker.sock` etc. |
| R3.8 | In an empty-allow-list box, is a raw TCP connect to 127.0.0.1:<port> really blocked, DNS too? | UNCLEAR (code says yes; not run) | - | B3 try list: raw socket, curl, `nc`, Python `socket`, DNS lookup |
| R3.9 | Does a not-allowed host in default (non-strict) mode send an ask to the user? | VERIFIED (docs) | sandboxing docs "Domain restrictions" | Adds asks; use `strictAllowlist` |

## What it means for our engine
- `--sandbox` writes: `allowedDomains` narrow (or `[]`), `strictAllowlist:true` in USER settings, never `allowLocalBinding`, no unix sockets. `doctor` fails on `allowLocalBinding:true`, `allowAllUnixSockets`, or a missing `strictAllowlist`.
- Experiment: B3 sends curl, raw socket, nc, python socket to the dummy port inside the box: 0 may connect.
