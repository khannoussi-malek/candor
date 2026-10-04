# M7u builder B: local checks (2026-10-01, M4 Pro, macOS 26.2)
| # | Fact | Status | Source |
|---|---|---|---|
| B1 | `sysadminctl -addUser` gave jevagent primary group staff (gid 20) | VERIFIED | `id jevagent` after the user ran create_jevagent.sh |
| B2 | Your home is `drwxr-x---` group staff; 91 of 119 top-level entries are group-readable (e.g. ~/try, ~/.claude, ~/.config) -> a staff member can read them. U3.1 ("jevagent not in staff") was WRONG | VERIFIED | `ls -led`, `find ~ -maxdepth 1 -perm -g+r` |
| B3 | `dsmemberutil checkmembership -U jevagent -G staff` = member; staff may be nested (main session), so changing the primary group alone may not remove access | UNCLEAR (nesting) | main session note; dsmemberutil |
| B4 | Fix used: one deny ACE on your home, `chmod +a "user:jevagent deny list,search" ~`. doctor --user checks it | VERIFIED as a check (doctor cases); effect as jevagent UNCLEAR until the probe runs as jevagent | doctor_user_cases.py |
| B5 | Inherited ACLs: a file the engine creates (O_EXCL, 0600) in a dir with `user:X allow read,file_inherit,only_inherit` gets `user:X inherited allow read`, mode stays 0600, so the engine's chmod check does not strip it | VERIFIED (with user nobody) | ls -le, 2026-10-01 |
| B6 | `chmod +a` of an identical entry does not duplicate it | VERIFIED | ls -le line count |
| B7 | After the deny ACE, jevagent cannot use anything under your home: node (~/.nvm), claude (~/.local/bin), the repo .venv (uv python under ~/.local). Probes use a staged copy in /Users/Shared/jevgate-probe (node+npm, homebrew python venv). For v1 jevagent needs its own Claude Code install (own HOME) or a shared path | VERIFIED (paths) | `which -a node claude python3` |
| B8 | /usr/bin/python3 (CLT) writes .pyc caches to ~/Library/Caches/com.apple.python; the box blocks that, so `py_compile` breaks; homebrew python does not | VERIFIED | control run 03:00 |
| B9 | Claude Code 2.1.274's own box agrees with our srt mirror on 5/5 single commands (denied file, outside host, write outside, mktemp broken, git config broken); in CC even `git init` (creating .git) was refused | VERIFIED (5 runs, haiku) | results/qb_runs.json |
