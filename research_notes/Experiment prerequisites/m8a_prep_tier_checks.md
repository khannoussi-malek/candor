# M8a-prep tier classifier: local checks

_Builder #2, checked 2026-09-27 on the MacBook M4 Pro. Used by `engine/tier.py`._

| # | Fact | How checked | Result |
|---|---|---|---|
| 1 | Claude Code version on this Mac is 2.1.274 | `claude --version` | VERIFIED |
| 2 | Read tool input: `file_path` ("The absolute path to the file to read") | `strings` on the 2.1.274 binary | VERIFIED |
| 3 | Grep tool input: `pattern` (regex), `path` optional ("File or directory to search in (rg PATH). Defaults to current working directory."), `glob` optional | same | VERIFIED |
| 4 | Glob tool input: `pattern` (glob), `path` optional (directory; if missing, cwd) | same | VERIFIED |
| 5 | Glob runs `rg --files --null --glob <pattern> --sort=modified --no-ignore --hidden`; Grep runs rg with `--hidden`; **neither passes `--follow`**, so ripgrep does not walk symlinks inside the searched folder (rg default) | `strings` on the binary, rg argument lists | VERIFIED for 2.1.274; may change in later versions |
| 6 | An `LS` tool name does not appear in 2.1.274 (`name:"LS"` = 0 hits) | same | VERIFIED; `tier.py` still handles LS (the spec names it) |
| 7 | Engine secret file place: `~/.jevgate/door.key` is only the example in the M7 brief (S1 a) | `pm/briefs/M7-product-t2.md` line 33; no code uses it yet | UNCLEAR, **assumption** in `SECRET_DIRS` |
| 8 | `engine/paths.py` `_split` keeps shlex `#` comments and treats a newline as a space: `cat README.md#;touch ../x` and `ls\ntouch ../x` both give `Targets(kind="none")` | local Python call to `action_targets` | VERIFIED (a gap in the existing path policy; `tier.py` uses its own splitter and rejects newlines) |
