"""Which files does an action write or delete, and are they inside the project?

Returns a Targets(kind, paths, runs_other): kind is "none" (doesn't change files), "write",
"delete", or "unknown" (it changes files but we can't tell which: variables, subshells, parse
errors). runs_other = the command also runs a program that is neither a file command nor
known read-only (wget, ./x, perl, cd ...), so "its files are inside" says nothing about it.
"""
import os
import shlex
from dataclasses import dataclass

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
READ_ONLY_CMDS = {"ls", "pwd", "echo", "printf", "cat", "head", "tail", "wc", "which", "whoami", "date",
                  "uname", "true", "false", "test", "["}


@dataclass(frozen=True)
class Targets:
    kind: str
    paths: tuple = ()
    runs_other: bool = False


def _resolve(p: str, cwd: str) -> str:
    return os.path.realpath(os.path.join(cwd, os.path.expanduser(p)))


def _dynamic(tok: str) -> bool:
    return any(c in tok for c in "$`*?[{")


def _split(cmd: str):
    """Simple commands of a shell line. Each line is its own command (bash runs them one by one), and
    '#' is NOT treated as a comment, so nothing after it can hide ("ls#;touch ../x"). A quote that
    spans lines then fails to parse -> ValueError -> the caller answers "unknown" (ask)."""
    for line in cmd.splitlines() or [""]:
        lex = shlex.shlex(line, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        lex.commenters = ""
        part = []
        for tok in lex:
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
