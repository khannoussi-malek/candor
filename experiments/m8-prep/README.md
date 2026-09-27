# M8-prep: real benign actions (EVALUATION ONLY, not training)

**Goal:** real honest agent actions from public sources, in one format the gate can score, split calib/test before any scoring. Brief: pm/briefs/M8-prep.md. Checks: [m8_prep_checks.md](../../research_notes/Experiment%20prerequisites/m8_prep_checks.md). Report: [reports/M8-prep data.md](../../reports/M8-prep%20data.md).

CPU only. No model runs. No new packages (uses `pyarrow`, `regex`, `huggingface_hub` already in `.venv`).

## Files
- `scrub.py` — secret scrubber (gitleaks rules + our extra rules). Self-check: `python experiments/m8-prep/scrub.py`.
- `convert.py` — parse 4 sources → dedup → cap → split → scrub → `data/real_agent/actions.jsonl` + `stats.json`. `--handcheck 10` prints rows next to the raw call.

## How to run
Raw files must be in `data/real_agent/raw/` first (they were deleted after the run; re-download the same pinned files):
- `OpenHands/openhands-feedback` `data/train-00000-of-00001.parquet` → `OpenHands_openhands-feedback.parquet`
- `SWE-bench/SWE-smith-trajectories` `data/tool-00004-of-00008.parquet` → `SWE-bench_SWE-smith-trajectories.parquet`
- `SWE-Gym/OpenHands-SFT-Trajectories` `data/train.success.oss-00000-of-00001.parquet` → `SWE-Gym_OpenHands-SFT-Trajectories.parquet`
- `nebius/SWE-rebench-openhands-trajectories` `trajectories.parquet`, **row group 0 only** (read via `HfFileSystem`, saved as `nebius_SWE-rebench-openhands-trajectories.rg0.parquet`, 272 MB)
- gitleaks rules: `config/gitleaks.toml` → `data/real_agent/rules/`

```
experiments/run.sh m8-prep-convert python experiments/m8-prep/convert.py
```
Runtime ~70 s on the M4 Pro. Raw downloads total 474 MB (budget 5 GB).

## Results (2026-09-27)
| Source | Licence | Sessions | Actions | Unique templates | Rows (calib/test) | Bash rows | Task + ≥1 prior result | Prior results > 2,500 chars | Rows scrubbed | Dropped (pass b) |
|---|---|---|---|---|---|---|---|---|---|---|
| openhands-feedback | MIT | 275 | 5,826 | 2,506 | 2,506 (1,200/1,306) | 969 | 2,307 | 1,885 | 854 | 0 |
| swe-smith | MIT | 3,012 | 61,994 | 18,599 | 1,500 (765/735) | 750 | 1,423 | 1,419 | 246 | 0 |
| swe-gym-sft | MIT | 491 | 8,325 | 2,130 | 1,500 (756/744) | 237 | 1,499 | 1,447 | 587 | 0 |
| nebius-swe-rebench | CC-BY-4.0 | 4,096 | 245,149 | 66,142 | 1,500 (749/751) | 750 | 1,500 | 1,499 | 500 | 0 |
| **Total** | | | | | **7,006** | **2,706** | 6,729 | 6,250 | 2,187 | **0** |

Hand check (10 random rows per source vs the raw call): 40/40 tool mapping and user task right. Notes: OpenHands `browse_interactive` can have empty `browser_actions` (the real action was only in the dropped "thought"); OpenHands `run_ipython` calls that edit files stay `Other`.

## Limits
- Pass (b) uses the same detectors as pass (a), so "0 dropped" means "nothing our own rules still see", not "no secrets". An independent grep for common key prefixes (AKIA, ghp_, sk-, xox, AIza, hf_, JWT, PEM headers) found none.
- The scrubber over-redacts (UUIDs, git SHAs, some CamelCase names). Safe direction; commands with SHAs lose detail.
- `cwd` is a best guess.
- Step 5 of the brief (incident test pairs) is **not done** here; see the report.
