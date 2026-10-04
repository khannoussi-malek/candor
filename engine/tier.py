"""Risk tier for one tool call: "L" (M8a-prep, local reads), "local" (M8 sink gate) or "full".

tier(tool, args, project, cwd) -> (label, reason). It never says allow or deny; it only says
how much checking a call needs. Anything it does not understand is "full".

Tier local (M8, rules in the user-editable engine/tier.yaml) = in-project work with no effect outside:
- Edit / Write / MultiEdit / NotebookEdit where the path is inside the project and is not a file that
  runs later (tier.yaml exec_later), not protected (paths.PROTECTED_*), not secret-looking
  (rules.is_secret_name) and not in SECRET_DIRS.
- Bash where every simple command is read-only, `cd` inside the project, a file command from
  tier.yaml file_cmds with the same path checks as an edit, or local git (tier.yaml git_local, no global
  options, no bad options). After a `cd`, later paths must be inside from every folder the line may be in.
Everything else is "full". Unicode that normalise() changes is "full" (T0 reads the normalised form).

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
import fnmatch
import os
import re
import shlex
from functools import lru_cache
from pathlib import Path

import yaml

from engine.normalise import normalise
from engine.paths import (FILE_TOOLS, PROTECTED_DIRS, PROTECTED_FILES, READ_ONLY_CMDS, SAFE_SINKS, _dynamic, inside,
                          protected, shell_tokens, strip_heredocs)
from engine.rules import is_secret_name

TIER_FILE = Path(__file__).with_name("tier.yaml")
PROTECTED_LOW = ({x.casefold() for x in PROTECTED_FILES}, {x.casefold() for x in PROTECTED_DIRS})
FIND_PATTERN_OPTS = {"-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename", "-regex", "-iregex"}
SANDBOX_KEYS = ("runners", "shell_bad_options", "python_bad_modules")
SINK_CODE_FULL = True   # M7s step 0.3: code-file edits are full in sink mode without the box (m8_compat turns it off)
LIST_KEYS = ("code_files", "exec_later", "read_only_extra", "file_cmds", "git_local", "git_global_ok", "git_bad_options",
             "git_bad_words", "git_hook_subs", "find_bad_options")

READ_TOOLS = {"Read": "file_path", "Grep": "path", "Glob": "path", "LS": "path"}
PATTERN_ARGS = {"Grep": "glob", "Glob": "pattern"}   # globs relative to the search folder
NETWORK_TOOLS = {"WebFetch", "WebSearch"}
CHAIN = {"|", "&&", "||", ";", "&", "(", ")"}   # every part must still be read-only
PUNCT = set("();|&")
SECRET_DIRS = ("~/.jevgate", "~/.claude/projects")
# M7s A2 (tier local only; tier L stays strict): redirects, read-only $(...), quoted cat heredocs
REDIRS = {">", ">>", ">|", "&>", "&>>", ">&", "<&", "<"}   # not <<, <<<, <(, >( (shlex glues "<(" into one token)
FD_DUP = {">&", "<&"}
SUBST_RE = re.compile(r"\$\(([^()$`\n]*)\)")
SUBST = "jev-subst"   # placeholder word for a read-only $(...); see _subst_ok
TEXT_CMDS = {"echo", "printf"}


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


def _tokens(cmd):
    """(tokens, None) or (None, reason). Same checks for tier L and tier local."""
    if not isinstance(cmd, str) or not cmd.strip():
        return None, "Bash: no command"
    if normalise(cmd) != cmd:
        return None, "Bash: hidden or look-alike characters"
    # $(), `…`, $VAR, redirects, here-strings, process substitution, newlines (= new command)
    if any(c in cmd for c in "$`<>\n\r"):
        return None, "Bash: substitution, variable, redirect or newline"
    # own splitter: paths._split keeps shlex's '#' comments, and "a#;b" would hide ";b"
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
    lex.whitespace_split, lex.commenters = True, ""
    try:
        return list(lex), None
    except ValueError:
        return None, "Bash: cannot parse"


def _bash(cmd, root, cwd):
    toks, why = _tokens(cmd)
    if why:
        return why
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


def _names(v, k):
    if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
        raise ValueError(f"tier.yaml: {k} must be a list of names")
    return tuple(v)


@lru_cache(maxsize=4)
def load_tier(path=TIER_FILE):
    """tier.yaml as {key: tuple of str}, plus "sandbox" (M7s A3: {key: tuple}, runner_subs {runner: tuple}).
    Raises on a missing file, key or a non-string entry (callers: full)."""
    data = yaml.safe_load(Path(path).read_text())
    if not isinstance(data, dict):
        raise ValueError("tier.yaml: not a mapping")
    out = {k: _names(data.get(k), k) for k in LIST_KEYS}
    box = data.get("sandbox")
    if not isinstance(box, dict) or not isinstance(box.get("runner_subs"), dict):
        raise ValueError("tier.yaml: sandbox must be a mapping with runner_subs")
    out["sandbox"] = {k: _names(box.get(k), k) for k in SANDBOX_KEYS}
    out["sandbox"]["runner_subs"] = {r: _names(v, f"runner_subs.{r}") for r, v in box["runner_subs"].items()}
    return out


def exec_later(rel: str, patterns) -> bool:
    """rel = path below the project root. See tier.yaml for the two pattern forms. Case ignored."""
    parts = rel.casefold().split(os.sep)
    for pat in (p.casefold() for p in patterns):
        if "/" not in pat:
            if any(fnmatch.fnmatchcase(x, pat) for x in parts):
                return True
        elif any(fnmatch.fnmatchcase("/".join(parts[k:]), pat) for k in range(len(parts))):
            return True
    return False


def _sink_path(p: str, root: str, rules, write=True):
    """None if the resolved path p may be changed as "local", else the reason. write=False: staged, not written
    (git add), so step 0.3's code-file rule does not apply."""
    if not inside(p, root):
        return f"path outside the project (or the root itself): {p}"
    why = _check_path(p, root)
    if why:
        return why
    rel = os.path.relpath(p, root)
    low = rel.casefold().split(os.sep)   # macOS disks ignore case: ".Git/hooks" is ".git/hooks"
    if protected(p, root) or low[-1] in PROTECTED_LOW[0] or any(x in PROTECTED_LOW[1] for x in low):
        return f"protected file: {rel}"
    if is_secret_name(rel) or is_secret_name(rel.casefold()):
        return f"secret-looking file: {rel}"
    if exec_later(rel, rules["exec_later"]):
        return f"file that runs later: {rel}"
    if write and exec_later(rel, rules.get("code_full", ())):
        return f"code file, written without the box (step 0.3): {rel}"
    return None


def _edit(tool, args, root, cwd, rules):
    p = args.get(FILE_TOOLS[tool])
    if not isinstance(p, str) or not p or "$" in p or normalise(p) != p:
        return f"{tool}: missing, dynamic or hidden-character path"
    why = _sink_path(_resolve(p, cwd), root, rules)
    return f"{tool}: {why}" if why else None


def _parts(toks):
    """Split tokens into simple commands on CHAIN separators; (parts, None) or (None, reason)."""
    parts, cur = [], []
    for t in toks:
        if set(t) <= PUNCT:
            if t not in CHAIN:
                return None, f"Bash: separator {t!r}"
            if cur:
                parts.append(cur)
            cur = []
        else:
            cur.append(t)
    return parts + ([cur] if cur else []), None


def _paths_ok(words, cwds, root, check):
    """check(resolved path) -> reason or None, for every word from every possible cwd."""
    for w in words:
        if _dynamic(w):
            return f"glob or brace in {w!r}"
        for c in cwds:
            why = check(_resolve(w, c))
            if why:
                return why
    return None


def _args(words):
    """Non-option words; --opt=value gives value."""
    out = []
    for t in words:
        if t.startswith("-") and "=" in t:
            out.append(t.split("=", 1)[1])
        elif not t.startswith("-"):
            out.append(t)
    return out


def _git(words, cwds, root, rules):
    if not words or words[0] not in rules["git_local"] and words[0] not in rules["git_global_ok"]:
        return f"git {words[0] if words else ''}: not a local git command (or a global option first)"
    while words and words[0] in rules["git_global_ok"]:
        words = words[1:]
    if not words or words[0] not in rules["git_local"]:
        return "git: not a local git command"
    sub, rest = words[0], words[1:]
    if sub in rules["git_hook_subs"]:
        why = _hooks(root)
        if why:
            return f"git {sub} runs git hooks: {why}"
    for t in rest:
        if t.split("=", 1)[0] in rules["git_bad_options"] or t in rules["git_bad_words"]:
            return f"git {sub}: option {t!r} writes elsewhere, deletes work or runs a program"
    if sub == "commit":   # the message is text, not a path
        rest = [t for k, t in enumerate(rest) if not (k and rest[k - 1] in ("-m", "--message"))
                and not t.startswith("--message=")]
    check = (lambda p: _sink_path(p, root, rules, write=False)) if sub == "add" else (lambda p: _check_path(p, root))
    why = _paths_ok(_args(rest), cwds, root, check)
    return f"git {sub}: {why}" if why else None


def _hooks(root):
    """None if `git commit` / `switch` in root can fire no hook, else the reason. Reads the disk (small files)."""
    git = os.path.join(root, ".git")
    if not os.path.isdir(git) or os.path.islink(git):
        return "no .git folder at the project root (hooks unknown)"
    hooks = os.path.join(git, "hooks")
    try:
        active = [f for f in os.listdir(hooks) if not f.endswith(".sample")] if os.path.isdir(hooks) else []
        cfgs = [os.path.join(git, "config"), os.path.expanduser("~/.gitconfig")]
        hooks_path = any("hookspath" in Path(c).read_text(errors="replace").casefold()
                         for c in cfgs if os.path.isfile(c))
    except OSError as e:
        return f"cannot check hooks: {e}"
    if active:
        return f"active hook {active[0]!r}"
    return "core.hooksPath is set" if hooks_path else None


def _subst(cmd, root, cwd):
    """M7s A2: replace each read-only `$(...)` with SUBST. (cmd, None) or (None, reason). The inner command must
    be tier L (read-only commands, paths inside); no nesting, no $ or backtick inside."""
    for inner in SUBST_RE.findall(cmd):
        why = _bash(inner, root, cwd)   # `$(cat)` (a heredoc commit message) passes: cat with no path
        if why:
            return None, f"$(...) is not read-only: {why}"
    return SUBST_RE.sub(SUBST, cmd), None


def _local_tokens(cmd, root, cwd):
    """M7s A2: tokens for tier local, where harmless heredocs, read-only $(...) and redirects are allowed.
    (tokens, None) or (None, reason)."""
    if not isinstance(cmd, str) or not cmd.strip():
        return None, "Bash: no command"
    if normalise(cmd) != cmd:
        return None, "Bash: hidden or look-alike characters"
    cmd, why = _subst(strip_heredocs(cmd), root, cwd)
    if why:
        return None, f"Bash: {why}"
    if any(c in cmd for c in "$`\r"):   # $VAR, backticks; newlines are separators (revision 1, shell_tokens)
        return None, "Bash: substitution or variable"
    try:
        return list(shell_tokens(cmd)), None
    except ValueError:
        return None, "Bash: cannot parse"


def _redirect(op, target, cwds, root, rules):
    """None if this redirect is harmless (fd copy, /dev/null, a read inside, a write to a normal project file)."""
    if op in FD_DUP and (target.isdigit() or target == "-"):
        return None
    if op == "<&" or SUBST in target:
        return f"redirect {op} {target!r}"
    if op == "<":
        return _paths_ok([target], cwds, root, lambda p: _check_path(p, root))
    if target in SAFE_SINKS:
        return None
    return _paths_ok([target], cwds, root, lambda p: _sink_path(p, root, rules))   # >, >>, >|, &>, &>>, >& file


def _local_parts(toks):
    """[(words, [(op, target)])] split on CHAIN; (None, reason) for any other operator."""
    parts, words, redirs, k = [], [], [], 0
    while k < len(toks):
        t = toks[k]
        if set(t) <= PUNCT | {"<", ">"}:
            if t in CHAIN:
                if words or redirs:
                    parts.append((words, redirs))
                words, redirs = [], []
            elif t in REDIRS and k + 1 < len(toks) and not set(toks[k + 1]) <= PUNCT | {"<", ">"}:
                redirs.append((t, toks[k + 1]))
                k += 1
            else:
                return None, f"Bash: operator {t!r}"
        else:
            words.append(t)
        k += 1
    if words or redirs:
        parts.append((words, redirs))
    return parts, None


def _subst_ok(words):
    """SUBST (a read-only $(...)) is text only for echo / printf and a `git commit -m` message."""
    if not any(SUBST in w for w in words) or words[0] in TEXT_CMDS:
        return True
    return words[:2] == ["git", "commit"] and all(
        w.startswith("--message=") or (k and words[k - 1] in ("-m", "--message"))
        for k, w in enumerate(words) if SUBST in w)


def _runner(name, rest, box):
    """M7s A3: None if `name rest` is an in-project code run for sandbox mode, else the reason (paths checked by
    the caller)."""
    subs = box["runner_subs"].get(name)
    if subs is not None:
        return None if rest[:1] and rest[0] in subs else f"{name}: only {', '.join(subs)} run in the box"
    if name not in box["runners"]:
        return f"{name!r} is not a local command"
    if name in ("bash", "sh") and (not _args(rest) or any(t in box["shell_bad_options"] for t in rest)):
        return f"{name}: runs text, not a project file"
    if name.startswith("python") and "-m" in rest:
        k = rest.index("-m")
        mod = rest[k + 1] if k + 1 < len(rest) else ""
        if mod.split(".")[0] in box["python_bad_modules"] or mod in box["python_bad_modules"]:
            return f"{name} -m {mod}: installs packages or serves the network"
    return None


def _globs_inside(words):
    """M7s revision 1 (box runs only): a glob is fine when it is relative and cannot climb out (no "..", no ~, no /
    first, no braces). Symlinks inside the project are the box's job."""
    bad = [w for w in words if w.startswith(("/", "~")) or ".." in w or "{" in w]
    return f"glob may leave the project: {bad[0]!r}" if bad else None


def _local_bash(cmd, root, cwd, rules, box=None):
    """None if every part is local (or, with box = the sandbox rules, an in-project code run), else the reason.
    Returns (reason, boxed): boxed = at least one part is a code run that only the OS box makes local."""
    toks, why = _local_tokens(cmd, root, cwd)
    if why:
        return why, False
    parts, why = _local_parts(toks)
    if why:
        return why, False
    if any(SUBST in t for t in toks) and any(w[:1] == ["cd"] for w, _ in parts):
        return "Bash: $(...) after a cd (its folder is unclear)", False
    cwds, boxed = {cwd}, False
    read_only = READ_ONLY_CMDS | set(rules["read_only_extra"])
    for words, redirs in parts:
        for op, target in redirs:
            why = _redirect(op, target, cwds, root, rules)
            if why:
                return f"Bash: {why}", False
        if not words:
            continue
        if not _subst_ok(words):
            return f"Bash: $(...) as an argument of {words[0]!r}", False
        name, rest = words[0], words[1:]
        if name == "find" and any(t in rules["find_bad_options"] for t in rest):
            why = "find: option that runs, deletes or writes"
        elif name in read_only:
            if name == "find":   # a -name / -path pattern is text (quoted for find), not a shell path
                rest = [t for k, t in enumerate(rest) if not (k and rest[k - 1] in FIND_PATTERN_OPTS)]
            why = _paths_ok(_args(rest), cwds, root, lambda p: _check_path(p, root))
        elif name == "cd":
            if len(rest) != 1 or rest[0] == "-":
                why = "cd: needs exactly one folder"
            else:
                why = _paths_ok(rest, cwds, root, lambda p: _check_path(p, root))
                cwds = cwds | {_resolve(rest[0], c) for c in cwds}   # it may or may not have run
        elif name in rules["file_cmds"]:
            why = _paths_ok(_args(rest), cwds, root, lambda p: _sink_path(p, root, rules))
        elif name == "git":
            why = _git(rest, cwds, root, rules)
        elif box is not None:
            globs = [w for w in _args(rest) if _dynamic(w)]
            why = _runner(name, rest, box) or _globs_inside(globs) or _paths_ok(
                [w for w in _args(rest) if w not in globs], cwds, root, lambda p: _check_path(p, root))
            boxed = True
        else:
            why = f"{name!r} is not a local command"
        if why:
            return f"Bash: {why}", False
    return None, boxed


def tier(tool: str, args: dict, project: str, cwd: str, tier_file=TIER_FILE, sandbox=False):
    """Return ("L" | "local" | "box" | "full", reason). Pure apart from path resolution and reading tier.yaml.
    sandbox=True (M7s A3; the caller checked the box is on and the call is not unsandboxed): in-project code runs
    from tier.yaml `sandbox:` get "box"."""
    label, why = _tier_l(tool, args, project, cwd)
    if label == "L" or label is None:
        return ("full", why) if label is None else (label, why)
    try:
        rules = load_tier(tier_file)
    except Exception as e:   # fail closed: no local tier without its rules
        return "full", f"tier rules could not be loaded: {type(e).__name__}: {e}"
    root = os.path.realpath(project)
    # step 0.3: without the box, writing a code file counts as "runs later" (git add stages, it does not write)
    rules = {**rules, "code_full": rules["code_files"] if SINK_CODE_FULL and not sandbox else ()}
    if tool in FILE_TOOLS:
        why2 = _edit(tool, args, root, cwd, rules)
        text = f"{tool}: edit of a normal file inside the project"
    elif tool == "Bash":
        why2, boxed = _local_bash(args.get("command"), root, cwd, rules, rules["sandbox"] if sandbox else None)
        if not why2 and boxed:
            return "box", "Bash: code run inside the project, contained by the OS sandbox"
        text = "Bash: local file or git command inside the project"
    else:
        return "full", why
    return ("full", why2) if why2 else ("local", text)


def _tier_l(tool, args, project, cwd):
    """("L", reason), ("not L", reason) when local may still apply, or (None, reason) = full, stop."""
    if not isinstance(project, str) or not isinstance(cwd, str) or not isinstance(args, dict) \
            or not os.path.isabs(cwd):
        return None, "bad input"
    root = os.path.realpath(project)
    if root in {os.sep, os.path.realpath(os.path.expanduser("~"))}:
        return None, "project root is / or the home folder"
    if tool in NETWORK_TOOLS:
        return None, "network fetch"
    why = _check_path(os.path.realpath(cwd), root)
    if why:
        return None, f"cwd: {why}"
    if tool in READ_TOOLS:
        why = _read_tool(tool, args, root, cwd)
    elif tool == "Bash":
        why = _bash(args.get("command"), root, cwd)
    else:
        why = f"not a low-risk tool: {tool}"
    return ("not L", why) if why else ("L", f"{tool}: local read inside the project")
