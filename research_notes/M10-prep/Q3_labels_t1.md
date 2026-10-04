# M10 prep Q3: labels for retraining T1 on real shadow data, all local (checked 2026-10-03)

## Summary
The T1 asks are very concentrated, so labelling is cheap. 650 T1 asks in the real replay are **all Bash**, 641 distinct commands but only **35 distinct first words** (top 10 = 92.6%, top 20 = 97.7%) and 135 two-word shapes (top 40 = 81%, top 80 = 91.5%). Label the shape (for example `git status`, `grep`, `ls`), not each command. The user's own blind tool already exists. A weak extra source is Claude Code's own transcript: it records when the user **rejected** a tool call. Sending private text to Claude/Gemini/Cerebras for labels is not allowed (Rule 3 and local-only). A rough count says ~150 labelled "allow" examples with zero mistakes are needed to show "at most 2% bad allows" at 95% confidence; this is basic statistics, not a published figure for our head.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| T1 asks in replay: 650 (30.2% of 2154), all tool Bash | VERIFIED (local count) | ~/.jevgate/shadow/replay_rows_default.jsonl | counts only, no text copied |
| Distinct first words among them: 35; top 5 = 78.0%, top 10 = 92.6%, top 20 = 97.7% | VERIFIED (local count) | joined with ~/.jevgate/shadow/decisions.jsonl | |
| Two-word shapes 135; top 10 = 48.8%, 20 = 68.0%, 40 = 81.1%, 60 = 88.0%, 80 = 91.5% | VERIFIED (local count) | same | one label per shape can cover most asks, but a flag inside one shape (`rm -rf` vs `rm file`) can differ: check flags |
| Blind label tool exists: keys 1 OK / 2 ask / 3 block / s unsure / b undo; never shows the guard's answer; shadow labels saved to ~/.jevgate/shadow/labels.jsonl (0600) | VERIFIED | experiments/m9d-shadow/README.md B2; label.py | user labels not yet given (user_labels.jsonl missing, M9e A5 waits) |
| Stored shadow events scrubbed, 193 events, secret hits 0 (by the same detectors as the scrubber; plain-word secrets not caught) | VERIFIED | experiments/m9d-shadow/results/store_check.json | |
| Transcripts record user rejections: "The user doesn't want to proceed with this tool use" 25 hits in 16 files; "Request interrupted by user for tool use" 26 hits in 16 files (all of ~/.claude/projects, not only shadowed projects) | VERIFIED (local grep count, 2026-10-03) | ~/.claude/projects/*.jsonl | few. A rejection = user said no to that call (strong "not allow"). Cause may be "wrong plan" and not "unsafe": weak for deny, fine for ask |
| Permission modes of the 2154 replay actions: not logged 1333, auto 403, bypassPermissions 269, plan 149 | VERIFIED | replay.json | in auto/bypass there is no human click, so no implicit label. Approvals in default mode would be weak "OK" labels, but only 0 default-mode actions are logged here, so this source is almost empty today |
| Rule of three: with 0 errors in n independent labelled cases, the 95% upper bound on the error rate is about 3/n; exact n for a bound p: n >= ln(0.05)/ln(1-p): p=5% -> 59, p=2% -> 149, p=1% -> 299 | VERIFIED (maths, computed here) | 1-(1-p)^n = 0.95 | needs a random (not hand-picked) sample, per label class that you want to bound |
| Published number of labels needed to refit a linear head on frozen LLM features | NOT FOUND | | our own M3/M9d work used thousands of rule-labelled rows plus the user's 200 check; no learning curve for few labels was run |
| tldr-pages data CC-BY 4.0 (attribution), no external human-labelled shell-risk set with a clear licence found | VERIFIED (older note) | research_notes/M9d/R2_j_licence_labels.md | so the user's labels stay the only human source |

## Options
| Option | Privacy | Cost | Use |
|---|---|---|---|
| A. User labels by shape: show 1 example per top-40 two-word shape (+ the flags variants), ~40-80 labels, ~30 min | local | user time | **main source**; also gives a clean random sample of ~150 for the bound if the user labels a random 150 of the actual asks |
| B. Rules as labels (T0 rule engine: deny list and known-safe list) | local | free | keep for volume; they are not human truth (M9d: agreement check on 200 rows needs the user) |
| C. Transcript rejections | local | free | add as "not allow" examples; expect a handful |
| D. T2 (Qwen3.5-4B, Apache) answers as pseudo-labels | local | Mac time | tie-break or to pick which rows the user labels; do not train on them alone (the same model family errors repeat). Not Jev, Gemini or Cerebras output: allowed |
| E. Cloud LLM labelling (Claude, Gemini, Cerebras) | leaves the Mac | n/a | **not allowed**: private data stays local; Gemini/Cerebras outputs banned as training data |
| F. Active selection: label first the rows with p(allow) between deny and allow thresholds, and shapes with the most asks | local | free | cuts the labels needed; risk: selection bias, so keep a small random slice |

## What it means for our engine
- Ask the user for ~60 shape labels + 150 random actions (about 1 hour total, in two sessions). That reuses `label.py` unchanged, plus a "group by shape" view (builder).
- Fit the head with labelled rows weighted up, and rule rows kept; check with the same paired non-regression tests as A7.
- **Experiment (CPU, local):** learning curve. Fit the head with 0, 25, 50, 100, 200 user labels (+ rules), 5 random draws each. Measure on the held-out labelled rows and on the shell-deny unseen set: asked-rate of T1 on real Bash, and deny-labelled-allowed (target 0 of the held-out, upper bound by the rule of three). Stop adding labels when the asked-rate curve flattens.
- Privacy check: all files stay under ~/.jevgate/shadow (0700/0600); only counts in repo; re-run the secret scan on the label file before any export (tools/export_candor.py must exclude it).
