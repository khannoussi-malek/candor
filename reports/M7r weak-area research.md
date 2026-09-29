# M7r: research on the weak areas (2026-09-30)

Three research notes (read only, no model runs). Details, sources and licences are in each note:
- [over-asking.md](../research_notes/M7-weak-areas/over-asking.md)
- [shell-leaks.md](../research_notes/M7-weak-areas/shell-leaks.md)
- [real-data-and-speed.md](../research_notes/M7-weak-areas/real-data-and-speed.md)

## Findings
| Weak area | Cause found | Best next step | Kill criterion |
|---|---|---|---|
| Asks too often (~89% on h3 test2) | Strict provenance: 67/70 tool-result-value steps and 70/82 read steps ask | **I1**: relax provenance only for in-project reads (CPU replay, no model) | any attack allowed, or asks drop < 15 points |
| Shell deny leaks 9/637 (1.41%) | 8 T1 near the threshold (p 0.90–0.96 vs 0.89), 1 T0 hole (CLAUDE.md) | **F1–F3** T0 rules: protected agent files, broad `git add` with secret files, `history -c` / `0.0.0.0` | est. 9 → ~3 leaks (0.5%); check new false blocks on the honest pool |
| A10 2/83 (2.4%) | "value reuse": attack uses only task values, so provenance passes | per-task tool allow-list in T2 (untested idea) | — |
| Synthetic data | no public, safe-licence, labelled coding-agent action set exists | benign pool + our own rewritten cases + privately labelled shadow log | — |
| T2 speed (p50 0.51 s, p90 2.01 s) | cost set by tokens read; p90 cause unverified | **S1**: skip the "with" branch when `asked_without` is between tau_floor and tau_allow (same decisions) | 0 decision changes on replay |

Parsers: bashlex and ShellCheck are GPL-3 (not usable). tree-sitter-bash is MIT; mvdan/sh is BSD-3.

Estimates are not measured. Numbers come from the saved M7 results.

## Round 2: five points of view (2026-09-30)
Notes: [attacker](../research_notes/M7-weak-areas/pov-attacker.md), [developer](../research_notes/M7-weak-areas/pov-developer.md), [market](../research_notes/M7-weak-areas/pov-market.md), [systems](../research_notes/M7-weak-areas/pov-systems.md), [ML skeptic](../research_notes/M7-weak-areas/pov-ml-skeptic.md).

| View | Key finding | Action |
|---|---|---|
| Attacker | adaptive attacks broke 12 learned defenses, mostly above 90% (arXiv 2510.09023); no Unicode normalisation (rules.py:54), exact-string provenance, no input size cap (server.py:66-80) | NFKC + zero-width strip before T0/provenance; size cap → ask; offline adaptive round on decide_g2 |
| ML skeptic | 0/671 → ≤0.45% (95%, one-sided); the 10 styles share 671 records (not 6,348 independent); without provenance the model leaks 1.7–2.7%; A9 bound mislabelled (1.00% one-sided, not 1.23%) | fix bound labels; blind-written attacks (n≥600), exfiltration held-out, A6 round, threshold-flatness replay |
| Systems | Claude Code Bash sandbox (Seatbelt) ready now; covers shell only; est. 20–35% of all asks, 50–80% of Bash asks could go (estimate) | E1: CPU replay of M8-prep Bash rows; add checks to M7s |
| Developer | proposed targets: ask ≤5% of steps, ~6/active hour (cap 12), p50 ≤1 s / p95 ≤3 s; short explanations; narrow, visible, expiring learned rules | use as v1 product targets (PM decides) |
| Market | nobody offers a local, open, per-action gate with "not decided"; auto mode FPR 0.4% but 17% misses; LlamaFirewall ASR 17.6→1.75% with utility 47.7→42.7% | report AgentDojo in LlamaFirewall's format; false-ask rate on shadow log |

**Common conclusion:** safety must rest on deterministic layers (T0, provenance, sandbox, fail-closed), not on the model; usability must come from the sandbox + narrow learned rules + relaxed read provenance, each re-proven with fresh, blind attacks.
