# Approval fatigue: do people click "approve" without thinking?
Checked 2026-10-03 (main session, web search + fetch of the two Anthropic posts).

| Source | Finding | Status |
|---|---|---|
| Akhawe & Felt, "Alice in Warningland", USENIX Security 2013 (25M+ warning impressions) | Chrome SSL warning clicked through 70.2%, Firefox 33.0% (Firefox needs 3 clicks); malware/phishing 9-23% | VERIFIED (search summary of paper page) |
| Felt et al., "Android permissions: user attention, comprehension, and behavior", SOUPS 2012 (n=308 survey + 25 lab) | 17% paid attention to permissions at install; 3% answered all 3 comprehension questions | VERIFIED (search summary) |
| Anderson, Kirwan, Jenkins, Eargle, Howard, Vance, CHI 2015 (fMRI n=25); JMIS 2016 "From Warning to Wallpaper"; MISQ longitudinal | Brain attention to repeated warnings drops (habituation); varied ("polymorphic") warnings resist it | VERIFIED (search summary) |
| Böhme & Grossklags, "The Security Cost of Cheap User Interaction", NSPW 2011 | Attention is scarce; every false alarm costs it; proposes "tax" on attention use | VERIFIED (search summary) |
| Anthropic, "Claude Code auto mode", 2026-03-25 | "Claude Code users approve 93% of permission prompts." Auto-mode classifier full pipeline: FP 0.4%, FN 17% real overeager, 5.7% synthetic exfiltration | VERIFIED (fetched page) |
| Anthropic, "Claude Code sandboxing", 2025-10-20 | "sandboxing safely reduces permission prompts by 84%"; names "approval fatigue" | VERIFIED (fetched page) |

Note: the Anthropic numbers are Anthropic's own, not measured by us. Auto mode is a direct competitor/baseline for jevgate.
