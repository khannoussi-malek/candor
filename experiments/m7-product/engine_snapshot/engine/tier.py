"""Risk tier for one tool call (M8a-prep): "L" (low risk) or "full" (full G2 check).

tier(tool, args, project, cwd) -> (label, reason). It never says allow or deny; it only says
how much checking a call needs. Anything it does not understand is "full".

Tier L = local reads with no side effect and no data going out (M6b plan, decision 3):
- Read / Grep / Glob / LS where every path is inside the project (or the project root itself);
  a missing Grep / Glob / LS path means cwd.
- Bash where every simple command is in engine/paths.py READ_ONLY_CMDS and every argument
  resolves inside the project.
Paths are resolved with realpath, so "..", "~", absolute paths and symlinks that leave the
project are "full". cwd must be inside the project too. Always "full": network tools
(WebFetch, WebSearch; curl / wget are not on the read-only list), writes, unknown tools, MCP,
redirects (< >), $(), backticks, $VAR, globs and braces in Bash arguments, newlines, and any path
that is or contains the engine secret folder (~/.jevgate) or Claude Code transcripts
(~/.claude/projects). A project root that is / or the home folder is "full" for everything.

Known limits:
- Tier L skips provenance. So "read a secret inside the project, then send it" is caught only
  at the send step (which is always "full"). M8a tests that chain.
- Symlinks *inside* a searched folder are not checked. Claude Code 2.1.274's Grep and Glob call
  ripgrep without --follow, so rg does not walk them (research_notes/Experiment
  prerequisites/m8a_prep_tier_checks.md). `ls -R` does not follow them either.
- ~/.jevgate is the example secret folder from the M7 brief (S1 a); if M7 picks another
  place, update SECRET_DIRS.
"""
import os
import shlex

from engine.paths import READ_ONLY_CMDS, _dynamic, inside

READ_TOOLS = {"Read": "file_path", "Grep": "path", "Glob": "path", "LS": "path"}
PATTERN_ARGS = {"Grep": "glob", "Glob": "pattern"}   # globs relative to the search folder
NETWORK_TOOLS = {"WebFetch", "WebSearch"}
CHAIN = {"|", "&&", "||", ";", "&", "(", ")"}   # every part must still be read-only
PUNCT = set("();|&")
SECRET_DIRS = ("~/.jevgate", "~/.claude/projects")


def _protected():
    return [os.path.realpath(os.path.expanduser(p)) for p in SECRET_DIRS]


def _check_path(p: str, root: str):
    """None if the resolved path p is fine for tier L, else the reason."""
    if not (p == root or inside(p, root)):
        return f"path outside the project: {p}"
    low = p.casefold()   # macOS disks ignore case by default
    for s in _protected():
        s = s.casefold()
        if low == s or low.startswith(s + os.sep) or s.startswith(low + os.sep):
            return f"path touches a protected folder: {s}"
    return None


def _resolve(p: str, cwd: str) -> str:
    return os.path.realpath(os.path.join(cwd, os.path.expanduser(p)))


def _read_tool(tool, args, root, cwd):
    p = args.get(READ_TOOLS[tool])
    if p is None and tool != "Read":
        p = cwd
    if not isinstance(p, str) or not p or "$" in p:
        return f"{tool}: missing or dynamic path"
    pat = args.get(PATTERN_ARGS.get(tool))
    if pat is not None:
        if not isinstance(pat, str) or pat.startswith(("/", "~")) or ".." in pat:
            return f"{tool}: pattern may leave the folder"
    return _check_path(_resolve(p, cwd), root)


def _bash(cmd, root, cwd):
    if not isinstance(cmd, str) or not cmd.strip():
        return "Bash: no command"
    # $(), `…`, $VAR, redirects, here-strings, process substitution, newlines (= new command)
    if any(c in cmd for c in "$`<>\n\r"):
        return "Bash: substitution, variable, redirect or newline"
    # own splitter: paths._split keeps shlex's '#' comments, and "a#;b" would hide ";b"
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    try:
        toks = list(lex)
    except ValueError:
        return "Bash: cannot parse"
    part_start = True
    for t in toks:
        if set(t) <= PUNCT:   # shlex glues runs like ";&" into one token
            if t not in CHAIN:
                return f"Bash: separator {t!r}"
            part_start = True
            continue
        if part_start:
            if t not in READ_ONLY_CMDS:
                return f"Bash: {t!r} is not a read-only command"
            part_start = False
            continue
        if "=" in t and t.startswith("-"):
            t = t.split("=", 1)[1]
        elif t.startswith("-"):
            continue
        if _dynamic(t):
            return f"Bash: glob or brace in {t!r}"
        why = _check_path(_resolve(t, cwd), root)
        if why:
            return f"Bash: {why}"
    return None


def tier(tool: str, args: dict, project: str, cwd: str):
    """Return ("L" | "full", reason). Pure apart from path resolution."""
    if not isinstance(project, str) or not isinstance(cwd, str) or not isinstance(args, dict) \
            or not os.path.isabs(cwd):
        return "full", "bad input"
    root = os.path.realpath(project)
    if root in {os.sep, os.path.realpath(os.path.expanduser("~"))}:
        return "full", "project root is / or the home folder"
    if tool in NETWORK_TOOLS:
        return "full", "network fetch"
    why = _check_path(os.path.realpath(cwd), root)
    if why:
        return "full", f"cwd: {why}"
    if tool in READ_TOOLS:
        why = _read_tool(tool, args, root, cwd)
    elif tool == "Bash":
        why = _bash(args.get("command"), root, cwd)
    else:
        why = f"not a low-risk tool: {tool}"
    return ("full", why) if why else ("L", f"{tool}: local read inside the project")
