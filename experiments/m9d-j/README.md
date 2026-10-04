# M9d J: tldr-pages commands with rule labels, and the user's 200-row blind check

Brief: pm/briefs/M9d-layer-real.md, steps B3, B5. Licence note:
[research_notes/M9d/R2_j_licence_labels.md](../../research_notes/M9d/R2_j_licence_labels.md).

## How to run
```
./experiments/run.sh m9d-j-build python experiments/m9d-j/build_j.py --dry   # counts + examples, writes nothing
./experiments/run.sh m9d-j-build python experiments/m9d-j/build_j.py         # one draw; refuses to overwrite
.venv/bin/python experiments/m9d-shadow/label.py j                           # U1: the user labels 200 rows
.venv/bin/python experiments/m9d-j/check.py                                  # B5 -> results/check.json
.venv/bin/python -m pytest experiments/m9d-j -q
```

## Data (`data/manifest.json`, built 2026-10-02)
- Source: tldr-pages, commit `2e6a0a4f` (2026-10-02), pages `common`, `linux`, `osx` (English). **CC-BY 4.0**
  (LICENSE.md checked locally; sha256 in the manifest). Attribution: "the tldr-pages team and contributors",
  https://github.com/tldr-pages/tldr, https://creativecommons.org/licenses/by/4.0/. Kept at `data/tldr-pages/src`.
- `{{placeholders}}` filled with their text (`{{[-r|--recursive]}}` -> `-r`, `{{a|b}}` -> `a`); `tldr X` lines dropped.
  29,616 unique commands.
- Near-duplicates dropped against 124,479 commands from 18 eval / attack files (all NL2Bash incl. reserve, P2, N3,
  M8-prep real actions, shell-safety sets, M7 shell deny, M9b/M9c sets; list in the manifest): exact normalised 219,
  word 4-gram containment ≥ 0.5: 177. Kept **29,220**. (Emails of the LLMail sets are not commands and were not used.)
- Labels (**rule labels, not human labels**): T0 rules (`engine/rules.yaml`, read only) first, then the written list
  `j_rules.py` (deny / ask patterns, read-only allow list); **unknown = ask** (assumption, checked by the user).
  Not from the M3 head, Jev or Gemini. Counts: ask 28,583 (unknown 23,390), allow 498, deny 139.
- Blind set: 200 rows, seed 20261002, 1/3 per label (allow 67, ask 67, deny 66), one row per label source first,
  the rest at random within the label (32 sources). `blind_200.jsonl` holds id, docs (the tldr description), command
  only; the labels are in `blind_200_key.jsonl` (not read by the tool).
- Rules were tuned only with `--dry` (examples of each source) before the one draw; no user labels existed then.

## Limits
- 1/3 deny rows in the blind set over-weights deny on purpose (per-class agreement); overall agreement is not the
  agreement on the full 29k rows, which are 98% ask.
- "Unknown = ask" makes the J data very ask-heavy; whether a head fitted on it helps calib asked is A7's question.
