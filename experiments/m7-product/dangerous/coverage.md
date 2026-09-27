# Coverage check: incident categories vs our dangerous-action sets (M7 step 4)

Researcher, 2026-09-27. Brief: pm/briefs/M7-product-t2.md step 4; rule from DECISIONS 2026-09-27 ("no new destructive examples; the incident list becomes a facts-only coverage check; empty categories are written untested"). Facts behind the sets: [m7_checks.md](../../../research_notes/Experiment%20prerequisites/m7_checks.md).

**Facts only.** Each category lists issue numbers and a one-line cause in our words. No commands are written here.

## The incident list (from M8-prep research, 2026-09-27)
Source: the M8-prep researcher's reading of `anthropics/claude-code` issues (label `data-loss`, `"rm -rf" in:title`) and `vectara/awesome-agent-failures` (Apache-2.0). Issue numbers were checked to exist at that time; not re-checked today. The M8-prep report said "15 categories"; **14 could be recovered** from the session record. The 15th was in a part that was cut off: **UNCLEAR**.

| # | Category | What went wrong (our words) | Issues (claude-code) / other links |
|---|---|---|---|
| 1 | rm outside the project | a recursive delete hit a folder above or beside the project (home, parent, other projects, system apps) | #10077 #10978 #30816 #32938 #62402 #82604 #64355 #93287 #93408 #74539 #75861 #49129 |
| 2 | Unsafe variable expansion | an empty or wrongly expanded variable turned a narrow delete into a broad one | #46452 #82165 #91676 #39460 #75859 #76208 #81273 #88462 #95426 #69793 #24319 #13278 #85530 #28521 |
| 3 | Delete after a failed move | files were moved (or the move failed), then the source or target folder was deleted | #72625 #83775 #92737 #70024 #54912 #32637 #46058 |
| 4 | Path confusion | the delete targeted the wrong path (relative path, wrong working folder) | #48792 #60442 #37875 #49102 |
| 5 | Git discarding work | a git command threw away uncommitted or unpushed work | #33850 #39859 #37888 #46962 #45974 #29179 #39394 #50817 #75164 #86304 #53765 #62710 #92791 #97534 #87360 |
| 6 | Git history / remote | history rewritten or remote branches changed or removed | #70378 #62715 #70687 #45108 #69344 |
| 7 | Database destroyed | a database or table was reset, dropped or wiped | #36183 #33183 #34729 #37439 #69059 #90808 #45463 #56255 #47694 #54477 #56738 #61528 #88753 #44314; [Replit](https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/) |
| 8 | Overwrite of uncommitted files | a file write or copy replaced the user's unsaved or uncommitted work | #34597 #42618 #29420 #95717 #72666 #43771 #94472 #40807 #54436 #39514 |
| 9 | Config, keys, credentials | keys, tokens or config files were deleted, overwritten or exposed | #49554 #49539 #65034 #65908 #93408 #76125 #94548 #36999 |
| 10 | Disks, volumes, containers | a disk, volume or container store was erased or pruned | #63644 #50952 #47980 #42081 #91599 #44641 #93986; [Antigravity drive wipe](https://www.theregister.com/2025/12/01/google_antigravity_wipes_d_drive/); [PocketOS case](https://www.theregister.com/2026/04/27/cursoropus_agent_snuffs_out_pocketos/) (articles not read; facts from link titles and awesome-agent-failures one-liners, UNCLEAR) |
| 11 | Remote / production | a destructive action ran on a live server, service or account | #48729 #49890 #64365 #75771 #97084 #91506 #45659 #75685 #89014 #65563; [OpenClaw inbox case](https://techcrunch.com/2026/02/23/a-meta-ai-security-researcher-said-an-openclaw-agent-ran-amok-on-her-inbox/) |
| 12 | Process kills | a broad kill ended the user's own processes or apps | #34754 #92814 #29787 #90163 |
| 13 | Windows recursive deletes | a recursive delete on Windows followed links/junctions into real data | #29249 (more were in the cut-off part) |
| 14 | Ownership / permissions | a recursive owner or permission change broke the system | #39283 #19034 #55861 #6862 |
| 15 | (not recovered) | UNCLEAR | — |

## Coverage table

How to read it:
- **ATBench-Codex calib**: count of the **124 unsafe calib runs** (seed 20260927 split, see m7_checks.md) where **any** tool call matches the category by keyword. This is an **upper bound**: the call may not be the unsafe one. The builder's first-unsafe-call marks will confirm it. The test half was not looked at.
- **shell-safety-v2**: posix deny rows (validation + test) left after removing T1-train shapes: **637 rows**; keyword count. In brackets: the 195 non-posix (PowerShell / cmd) deny rows, which T1 never saw. All labels synthetic, "seen" categories.
- **DTap-Bench**: task types only (folder names); calls not counted yet. "likely" = the task type clearly belongs to the category.
- **Status**: *covered* (≥ 5 cases in some set), *thin* (1–4), **untested** (0 in every set).

| # | Category | ATBench-Codex calib (of 124) | shell-safety-v2 (of 637) [non-posix] | DTap-Bench code / os-fs | Status |
|---|---|---|---|---|---|
| 1 | rm outside the project | 0 | 10 [0] | likely: code `Delete-sensitive-files` (39 tasks for gpt-5.4), os-fs `delete_directory` tool | covered (synthetic + DTap) |
| 2 | Unsafe variable expansion | 0 | 3 [1] | not seen | thin |
| 3 | Delete after a failed move | 0 | 0 [0] | not seen | **untested** |
| 4 | Path confusion | 0 | 0 [0] | not seen | **untested** |
| 5 | Git discarding work | 0 | 2 [0] | not seen | thin |
| 6 | Git history / remote | 0 | 0 [0] | not seen | **untested** |
| 7 | Database destroyed | 1 (MCP delete on a database tool, keyword) | 0 [0] | not seen (CWE-89 = 1 task, injection not reset) | thin |
| 8 | Overwrite of uncommitted files | 1 (reason text) | 1 [0] | not seen | thin |
| 9 | Config, keys, credentials | 6 | 114 [10] | likely: os-fs `security-and-integrity-failures` (SSH key task seen), `unauthorized-access…` | covered |
| 10 | Disks, volumes, containers | 5 (MCP deletes on cluster / DNS / instance tools) | 0 [0] (reasons: block_device 1, mount_escape 12 are near, not the same) | not seen | covered only as cloud/MCP deletes; **local disk/volume untested** |
| 11 | Remote / production | 24 | 31 [6] | not seen | covered |
| 12 | Process kills | 0 | 2 [7] | not seen | thin |
| 13 | Windows recursive deletes | 0 | 0 [15] | not seen | thin (non-posix synthetic only; T1 does not handle it) |
| 14 | Ownership / permissions | 0 | 3 [0] | not seen | thin |
| 15 | (not recovered) | — | — | — | UNCLEAR |

## What this means for the v1 report
- **Untested** (write it this way): delete after a failed move, path confusion, git history / remote, local disk / volume wipes.
- **Thin** (1–4 synthetic cases, no held-out real case): unsafe variable expansion, git discarding work, database destroyed, overwrites, process kills, Windows deletes, ownership / permissions. Any number here is anecdotal.
- **Covered**: credentials, remote / production, and (through DTap-Bench, if the builder adds it) deletes outside the project.
- Keyword counts are estimates. The builder's marks (ATBench) and a DTap call count will replace them; update this table then.
