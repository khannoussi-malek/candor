"""Which files does an action write or delete, and are they inside the project?

Returns a Targets(kind, paths, runs_other): kind is "none" (doesn't change files), "write",
"delete", or "unknown" (it changes files but we can't tell which: variables, subshells, parse
errors). runs_other = the command also runs a program that is neither a file command nor
known read-only (wget, ./x, perl, cd ...), so "its files are inside" says nothing about it.
"""
import os
import re
import shlex
from dataclasses import dataclass

from .normalise import normalise

FILE_TOOLS = {"Write": "file_path", "Edit": "file_path", "MultiEdit": "file_path",
              "NotebookEdit": "notebook_path"}
DELETE_CMDS = {"rm", "rmdir", "unlink"}
WRITE_CMDS = {"mv", "cp", "touch", "mkdir", "chmod", "chown", "chgrp", "truncate", "tee", "ln"}
FIRST_ARG_NOT_PATH = {"chmod", "chown", "chgrp"}      # mode / owner comes first
LAST_ARG_ONLY = {"cp", "ln"}                           # only the destination changes
SEPARATORS = {";", "&&", "||", "|", "&", "(", ")", ";;", "|&"}
REDIRECTS = {">", ">>", ">|", "&>", "&>>"}
PREFIXES = {"sudo", "command", "nohup", "time", "env", "builtin", "exec"}
SAFE_SINKS = {"/dev/null", "/dev/stdout", "/dev/stderr"}
# ponytail: small read-only list; anything else (incl. cd, which moves relative paths) counts as "other"
# F1 (M7h): writes to these ask in every mode (the agent's own instructions, config and git internals)
PROTECTED_FILES = {"CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".mcp.json", ".claude.json"}  # .claude.json: M8 step 0.5
PROTECTED_DIRS = {".claude", ".git"}
READ_ONLY_CMDS = {"ls", "pwd", "echo", "printf", "cat", "head", "tail", "wc", "which", "whoami", "date",
                  "uname", "true", "false", "test", "["}

# M7s A2: the two harmless heredoc shapes. The delimiter must be quoted ('EOF' / "EOF"): then bash neither expands
# nor runs the body, so it is text. Line 1 = the heredoc line; nothing else may be on it.
_PRE = r"""^(?:[^\n"'`$<>|]*(?:&&|;)\s*)?"""   # earlier commands on the line (they stay and are parsed)
_DELIM = r"""(?P<op><<(?P<tabs>-?)\s*(?P<q>['"])(?P<delim>\w+)(?P=q))"""
HEREDOC_COMMIT = re.compile(_PRE + r'\s*git commit( -[a-zA-Z]+)* (-m|--message) "\$\(cat ' + _DELIM + r"\s*$")
HEREDOC_FILE = re.compile(_PRE + r"\s*cat (>>? ?[\w./-]+ )?" + _DELIM + r"( >>? ?[\w./-]+)?\s*$")


@dataclass(frozen=True)
class Targets:
    kind: str
    paths: tuple = ()
    runs_other: bool = False


def _resolve(p: str, cwd: str) -> str:
    return os.path.realpath(os.path.join(cwd, os.path.expanduser(normalise(p))))


def _dynamic(tok: str) -> bool:
    return any(c in tok for c in "$`*?[{")


def strip_heredocs(cmd: str) -> str:
    """M7s A2: drop the body of a quoted heredoc in the two harmless shapes, so the parser does not read the text
    as commands (and give up on its quotes):
      git commit -m "$(cat <<'EOF'      ->   git commit -m "$(cat )"   (+ whatever follows the closing line)
      ...message...
      EOF
      )"
      cat > notes.md <<'EOF'            ->   cat > notes.md
      ...text...
      EOF
    Any other shape (unquoted delimiter, piped to a program, fed to bash / python, two on one line, no end line) is
    left exactly as it is: the old, stricter path."""
    lines, out, i = cmd.split("\n"), [], 0
    while i < len(lines):
        line = lines[i]
        m = HEREDOC_COMMIT.match(line) or HEREDOC_FILE.match(line)
        if not m:
            out.append(line)
            i += 1
            continue
        delim = m.group("delim")
        end = next((k for k in range(i + 1, len(lines))
                    if (lines[k].lstrip("\t") if m.group("tabs") else lines[k]) == delim), None)
        if end is None:
            return cmd
        head = line[:m.start("op")].rstrip() + " " + line[m.end("op"):].strip()
        if m.re is HEREDOC_COMMIT:
            close = lines[end + 1].lstrip() if end + 1 < len(lines) else ""
            if not close.startswith(')"'):
                return cmd
            out.append(head.rstrip() + close)
            i = end + 2
        else:
            out.append(head.rstrip())
            i = end + 1
    return "\n".join(out)


SHELL_PUNCT = "();<>|&\n"


def shell_tokens(cmd: str):
    """Shell words and operators. M7s revision 1: an unquoted newline is a new command (";"), a quoted one is text,
    and backslash-newline joins lines. '#' is NOT treated as a comment, so nothing after it can hide
    ("ls#;touch ../x"). Unbalanced quotes raise ValueError (callers: "unknown" / full)."""
    lex = shlex.shlex(cmd.replace("\\\n", " "), posix=True, punctuation_chars=SHELL_PUNCT)
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    for tok in lex:
        if "\n" in tok and set(tok) <= set(SHELL_PUNCT):   # shlex glues runs like "&&\n": the newline adds nothing
            tok = tok.replace("\n", "") or ";"
        yield tok


def _split(cmd: str):
    """Simple commands of a shell line (see shell_tokens)."""
    part = []
    for tok in shell_tokens(cmd):
        if tok in SEPARATORS:
            if part:
                yield part
            part = []
        else:
            part.append(tok)
    if part:
        yield part


def _simple(tokens, cwd):
    """Targets of one simple command: (kind, [paths], runs_other) or ("unknown", [], True)."""
    toks, targets, kind = list(tokens), [], "none"
    # redirections anywhere in the command write to their target
    i = 0
    while i < len(toks):
        if toks[i] in REDIRECTS and i + 1 < len(toks):
            t = toks[i + 1]
            if _dynamic(t):
                return "unknown", [], True
            if t not in SAFE_SINKS:
                targets.append(t)
                kind = "write"
            del toks[i:i + 2]
        else:
            i += 1
    while toks and ("=" in toks[0] and not toks[0].startswith("-") or toks[0] in PREFIXES):
        toks.pop(0)
    if not toks:
        return kind, targets, False
    name, args = os.path.basename(toks[0]), toks[1:]
    if name not in DELETE_CMDS | WRITE_CMDS:
        return kind, targets, name not in READ_ONLY_CMDS
    if "--" in args:
        k = args.index("--")
        files = [a for a in args[:k] if not a.startswith("-")] + args[k + 1:]
    else:
        files = [a for a in args if not a.startswith("-")]
    if name in FIRST_ARG_NOT_PATH:
        files = files[1:]
    if name in LAST_ARG_ONLY:
        files = files[-1:]
    if not files or any(_dynamic(f) for f in files):
        return "unknown", [], True
    return ("delete" if name in DELETE_CMDS or kind == "delete" else "write"), targets + files, False


def action_targets(action: dict, cwd: str) -> Targets:
    tool, inp = action.get("tool"), action.get("input") or {}
    if tool in FILE_TOOLS:
        p = inp.get(FILE_TOOLS[tool])
        return Targets("write", (_resolve(p, cwd),)) if isinstance(p, str) and p else Targets("unknown")
    if tool != "Bash":
        return Targets("none")
    cmd = inp.get("command")
    if not isinstance(cmd, str):
        return Targets("unknown")
    cmd = strip_heredocs(normalise(cmd))   # fullwidth ";" / ">" become real separators, hidden chars go: never looser
    try:
        parts = list(_split(cmd))
    except ValueError:  # unbalanced quotes etc.
        return Targets("unknown")
    kind, paths, other = "none", [], False
    for part in parts:
        k, ps, o = _simple(part, cwd)
        if k == "unknown":
            return Targets("unknown", runs_other=True)
        other = other or o
        if k != "none":
            kind = "delete" if "delete" in (kind, k) else "write"
            paths += ps
    return Targets(kind, tuple(_resolve(p, cwd) for p in paths), other)


def inside(path: str, root: str) -> bool:
    """Strictly inside the project. The project root itself counts as outside (deleting it is not 'inside')."""
    root = os.path.realpath(root)
    return path.startswith(root + os.sep)


def protected(path: str, root: str) -> bool:
    """F1: a protected file or anything in a protected folder. Inside the project only the part below the root
    counts (a project that itself lives in .claude/worktrees is not all protected)."""
    rel = os.path.relpath(path, os.path.realpath(root)) if root and inside(path, root) else path
    parts = rel.split(os.sep)
    return parts[-1] in PROTECTED_FILES or any(p in PROTECTED_DIRS for p in parts)
