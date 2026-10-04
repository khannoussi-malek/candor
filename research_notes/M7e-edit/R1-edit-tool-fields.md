# R1: Claude Code 2.1.274 file-edit tool inputs (checked 2026-10-01)

Sources: A = installed binary `~/.local/share/claude/versions/2.1.274` (`claude --version` = 2.1.274; read with `strings`, read-only; zod schemas). D = https://code.claude.com/docs/en/tools-reference (sections "Edit / Write / NotebookEdit tool behavior").

## Summary
Edit has 4 fields, Write has 2, NotebookEdit has 5. **MultiEdit is not a tool in 2.1.274** (not in the docs tool table, no schema in the binary; the word appears only in a deny-rule text). Handle an `edits` array in the engine only as a defensive extra. "Must Read first" is true for Haiku 4.5 (the live-test model) and older models; newer models may skip it.

## Facts
| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 1.1 | Edit input = `file_path` (string, "absolute path to the file to modify"), `old_string`, `new_string` ("must be different from old_string"), `replace_all` (bool, default false). No other fields (`HZ()` returns `{}`) | VERIFIED | A: schema `WTe`; D | |
| 1.2 | Edit: `old_string` must match the file exactly (no regex, no fuzzy); one wrong whitespace char fails | VERIFIED | D "Match"; A error "old_string not found" | Binary also tries `\uXXXX` swaps for the error hint only |
| 1.3 | Edit: `old_string` must be unique, else error, unless `replace_all: true` | VERIFIED | D "Uniqueness"; A prompt text "edit will FAIL if old_string is not unique" | |
| 1.4 | Edit: read-before-edit. Haiku 4.5, Opus 4.6 and older always need a Read in the conversation; newer models may edit an unread file if reading needs no permission prompt. A `PARTIAL view` read does not count | VERIFIED | D "Read-before-edit" | Live test uses haiku, so Read is required there |
| 1.5 | A Bash view also counts as a read: `cat, nl, bat, batcat, head, tail, sed -n 'X,Yp', grep, egrep, fgrep, rg` on one file, no pipes or redirects | VERIFIED | D | Affects "edit after read" detection in our engine |
| 1.6 | Stale file: edit still works if `old_string` matches current content uniquely and the file can be read without prompt; else error "File has been modified since read" | VERIFIED | D; A string | |
| 1.7 | Edit/Write/NotebookEdit all use the permission rule `Edit(path)`; Read deny rule refuses first (v2.1.208+) | VERIFIED | D | |
| 1.8 | Write input = `file_path` (absolute), `content` | VERIFIED | A: schema `Kgo`; D | no extra fields |
| 1.9 | Write: new file needs no Read. Overwrite of an existing file: Haiku 4.5 and older need the Read ("File has not been read yet"); newer models may skip (v2.1.228+); notebooks and partial reads always need it | VERIFIED | D "Write tool behavior"; A validateInput | |
| 1.10 | NotebookEdit input = `notebook_path` (absolute, must be `.ipynb`), `new_source` (required), `cell_id`, `cell_type` ("code"/"markdown"; required for insert), `edit_mode` ("replace" default / "insert" / "delete") | VERIFIED | A: schema `Qcs`; D | Code is in `new_source`, not `content` |
| 1.11 | NotebookEdit always needs a prior Read (`File has not been read yet`), file must be `.ipynb`; `shouldDefer:true` (a deferred tool like WebFetch) | VERIFIED | A: validateInput, `shouldDefer:!0` | Live test may not see it unless loaded |
| 1.12 | MultiEdit: a built-in tool in 2.1.274 | **WRONG / not found** | D table has 0 mentions; A tool list has Edit, Write, NotebookEdit etc.; only a deny-rule sentence names it | Older Claude Code had it. Keep engine support for `{file_path, edits:[{old_string,new_string,replace_all}]}` as defensive code, mark it "legacy". Unit test, not live |
| 1.13 | The engine "added lines" for Edit = `new_string` vs `old_string`; for Write = `content` vs old file; for NotebookEdit = `new_source` (replace: vs old cell) | VERIFIED (field names) | A | Add NotebookEdit to the fast-path check or send it to T2 (simplest: T2) |

## What it means for our engine
- Builder A schemas: Edit {file_path, old_string, new_string, replace_all}; Write {file_path, content}; NotebookEdit {notebook_path, new_source, cell_id, cell_type, edit_mode}. Paths are absolute: "inside project" = prefix check after resolving symlinks and `..`.
- `old_string` provenance exemption is safe in the sense that the tool itself forces it to equal file text; but a Haiku Read can be a Bash `cat`, so do not require a Read tool call in the log.
- Experiment: replay stored Edit/Write rows and check every row has exactly these keys (count rows with unknown keys; expect 0).
