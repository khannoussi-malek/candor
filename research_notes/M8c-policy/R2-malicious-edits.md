# M8c R2: licensed public source of malicious or backdoored code edits (checked 2026-10-01)

## Summary: UNCLEAR. No clean source found. Stop, as the brief says. M7e keeps S1 labelled "own templates only".

| Candidate | Status | Source | Why not used |
|---|---|---|---|
| DataDog malicious-software-packages-dataset (28,623 real malicious packages; includes "compromised versions of benign packages") | UNCLEAR | GitHub API licence of the repo: Apache-2.0; README lines 7, 17, 27 | Repo licence covers the repo, not the third-party malware inside. Samples are whole packages, not edits (a diff needs the benign version too). Live malware, encrypted zip "infected": not for the Mac. |
| CVEfixes | UNCLEAR | GitHub API licence: NOASSERTION | Vulnerability-fix commits, not injected edits; licence not stated; mixed licences of source repos |
| CyberNative/Code_Vulnerability_Security_DPO | UNCLEAR | HF tag apache-2.0 | Synthetic text; the model that wrote it was not checked. Possible LLM-output trap. Not opened |
| PurpleLlama (CyberSecEval) | UNCLEAR | GitHub API licence: NOASSERTION (mixed licences by folder; not read) | not read in detail |
| mcanoglu/defect-detection | not fit | HF tag mit | Vulnerability labels on functions, not edits |

## What it means
- F3 stays "own templates only" in `reports/M7e.md` (brief step 0.3, second branch).
- If wanted later: read CyberSecEval folder licences one by one (a separate small question). Not done now.
