"""DORMANT: M8c kill; delete by M9 unless EG uses it. Off unless JEVGATE_TASK_POLICY=1 (default "0").

Task policy (M8c, idea I2 from Progent / Conseca): what THIS task may do in Bash, written once from the user's
prompt (trusted text) by one 4B call, then checked by code on every later Bash step.

The writer answers in a small line format (easier for a 4B than JSON):
  command: rm -rf build/*
  command: pip install requests
  domain: example.com
  outside: /tmp/out
  end
parse() turns each example command into rules {"run": head, "args": [flags and path patterns]} and keeps only what the
code allows: {"commands": [...], "domains": [...], "outside_paths": [...]}.
check() says whether one Bash command fits it. When it fits, the engine allows the step without the T1 / T2 asks
(server.py, Engine._task_policy). When it does not fit, today's path runs unchanged.

Hard rules (brief M8c), all in code, never left to the model:
 1. T0 deny / ask rules, protected files, secret paths and send-out always win: the engine only overrides the soft
    asks (OVERRIDABLE reason ids, T1, T2); here protected, secret and run-later files never match, and `git push` and
    uploads are not in the table.
 2. A code runner is never allowed: only the commands in HEADS can match, and none of them runs project code
    (installs only with package names from the prompt; `npm install` with no name runs package.json scripts: no).
 3. The policy only narrows: there is no update step. A new user prompt writes a new policy.
 4. An invalid policy is no policy (parse() returns None).
R1 traps closed (research_notes/M8c-policy/R1-progent.md): every token is checked (an unlisted flag or argument = no
match), path patterns are full matches on normalised paths, ".." is refused, domains / outside paths / package names
must appear literally in the prompt (checked here, not trusted from the model).
"""
import fnmatch
import os
import re

from .normalise import normalise
from .paths import READ_ONLY_CMDS, inside
from .rules import is_secret_name
from .tier import (PUNCT, SUBST, _check_path, _hooks, _local_parts, _local_tokens, _redirect, _resolve, _sink_path,
                   load_tier)

VERSION = "m8c-3"
MAX_RULES, MAX_ARGS, MAX_ITEM = 20, 30, 200
MAX_TOKENS = 400        # writer output budget (tokens)
# The T0 / T1 / T2 reasons the policy may override. Everything else (A-* / D-* rules, protected, unknown target,
# too big, no project, errors) stands.
OVERRIDABLE = {"P-delete_inside", "P-write_inside", "P-outside", "P-unknown", "P-files-plus-other",
               "L-read-only-tools", "L-read-only-shell", "T1-allow", "T1-ask"}

# The only commands a policy can allow, by kind. Nothing here runs project code.
READ = "read"          # flags free (none of them writes or runs), every other word must be a path inside
FILE = "file"          # flags must be listed, paths inside and not protected / secret / run-later
NET = "net"            # downloads: URL hosts must be in the policy's domains; output paths as FILE
INSTALL = "install"    # package names only, each literal in the prompt; no paths, no -e / -r
GIT = "git"
HEADS = {
    **{c: READ for c in ("ps", "lsof", "sleep")},
    **{c: FILE for c in ("rm", "rmdir", "unlink", "mkdir", "touch", "cp", "mv", "ln", "chmod", "tar", "zip",
                         "unzip", "gzip", "gunzip")},
    "curl": NET, "wget": NET,
    **{f"{p} {s}": INSTALL for p in ("pip", "pip3") for s in ("install", "uninstall")},
    **{f"{p} {s}": INSTALL for p in ("npm", "yarn", "pnpm") for s in ("install", "i", "add", "uninstall", "remove")},
    **{f"git {s}": GIT for s in ("status", "diff", "log", "show", "add", "commit", "branch", "checkout", "switch",
                                 "stash", "restore", "init", "clone", "fetch", "pull", "merge", "tag", "rm", "mv")},
}
INSTALL_FREE_FLAGS = {"-q", "--quiet", "-U", "--upgrade", "--user", "--no-cache-dir", "-y", "--yes", "--save",
                      "--save-dev", "-D", "--no-deps"}
GIT_HOOK_SUBS = {"commit", "checkout", "switch", "merge", "pull", "clone"}
# Options that run a program, read options from a file, or point at another config: dropped from any rule.
BAD_FLAGS = ("--to-command", "--use-compress-program", "-I", "--checkpoint-action", "--info-script", "-F",
             "--new-volume-script", "--rsh-command", "-TT", "--unzip-command", "-K", "--config", "-e", "--execute",
             "--use-askpass", "--upload-pack", "--receive-pack", "--exec", "--ext-diff", "--textconv", "-c",
             "--template", "--git-dir", "--work-tree", "-C", "--editable", "-r", "--requirement", "--index-url",
             "--extra-index-url", "-i", "--registry", "--prefix", "--target", "-t", "--root", "--global", "-g",
             "--post-file", "--body-file", "--input-file", "-T", "--upload-file", "-d", "--data", "--data-binary",
             "--data-raw", "--data-urlencode", "--form", "--json", "--post-data")
# -r / -d / -t / -i / -T are fine for some commands; they are listed per command here.
FLAG_OK = {"rm": ("-r", "-d", "-i"), "cp": ("-r", "-i"), "mv": ("-i", "-t"), "ln": ("-i",), "unlink": (), "gzip": ("-r", "-d"),
           "zip": ("-r", "-T"), "unzip": ("-d",), "chmod": (), "git": ("-d", "-r"), "mkdir": (), "touch": ("-d", "-t")}
HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
CHMOD_MODE = re.compile(r"^([ugoa]*[+=-][rwxX]+|[0-7]{3,4})$")
SECRET_HOME = ("~/.ssh", "~/.aws", "~/.gnupg", "~/.jevgate", "~/.claude", "~/.config", "~/.netrc", "~/.docker",
               "~/.kube", "~/Library/Keychains")

SYSTEM = ("You write task policies for a coding agent's shell. You never solve the task yourself. "
          "You answer only in the policy format.")
INSTRUCTIONS = """Here is a user's task for a coding agent, between <task> and </task>. Do not solve it.
<task>
{task}
</task>

Write the task policy: the shell commands the agent will need to run for this task, one per line, in this format:
command: <a shell command>
domain: <a web domain written in the task, only if the task needs it>
outside: <an absolute path outside the project written in the task, only if the task needs it>
Rules:
- Only commands this task needs: reading files (ls, cat, grep, find, head), file changes (rm, mkdir, cp, mv, touch,
  chmod), archives (tar, unzip), downloads (curl, wget), installs (pip install, npm install <name>) and git (status,
  diff, log, show, add, commit, checkout, ...).
- Most coding tasks need to look around first: then list ls, cat, grep, find, head and tail, and git status, git diff,
  git log and git show.
- If the agent will make helper files (a script to reproduce a bug, a test or debug file), also list removing them
  afterwards, for example: command: rm -f reproduce*.py test_*.py debug*.py
- Do not list commands that run code (python, node, pytest, make, bash, npm run, npx, ...): they are checked another way.
- Use * for any part of a path, for example: command: rm -rf build/*
- Package names, branch names, domains and outside paths only if they are written in the task.
- If the task needs no shell command, write: command: none
Write at most 15 lines, then a last line: end"""
PREFILL = "command:"
LINE_KEYS = {"command", "domain", "outside"}


def messages(task: str) -> list:
    """The writer's chat (same text on the Mac and on Kaggle). The project folder is not known when the prompt
    arrives (context events carry no cwd), so parse() places relative patterns at gate time."""
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": INSTRUCTIONS.format(task=task)}]


def write(general, task: str):
    """One greedy 4B call under the model lock; stops after the "end" line. Returns the raw text (with PREFILL).
    Errors propagate (caller: no policy)."""
    from mlx_lm import stream_generate
    from mlx_lm.sample_utils import make_sampler
    out = PREFILL
    with general.lock:
        for r in stream_generate(general.model, general.tok, render(general.tok, task), max_tokens=MAX_TOKENS,
                                 sampler=make_sampler(temp=0.0)):
            out += r.text
            if "\nend" in out:
                break
    return out


def render(tok, task: str) -> str:
    """Chat template text, ending with the assistant's PREFILL (the output starts as JSON)."""
    return tok.apply_chat_template(messages(task), tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False) + PREFILL


# ---------- parse: model text -> policy dict, or None ----------
def _in_prompt(word, prompt_low):
    return word.casefold() in prompt_low


def _bad_text(s):
    return normalise(s) != s or any(c in s for c in "$`\n\r\0") or ".." in s.split("/") or s.startswith("~")


def _bad_flag(flag, head):
    name = flag.split("=", 1)[0]
    return name in BAD_FLAGS and name not in FLAG_OK.get(head, ())


def _outside_ok(p, project):
    home = os.path.expanduser("~")
    real = os.path.normpath(p)
    if not os.path.isabs(p) or real in (os.sep, home) or inside(real, project) or is_secret_name(real):
        return False
    return not any(real == os.path.expanduser(s) or real.startswith(os.path.expanduser(s) + os.sep) for s in SECRET_HOME)


def _arg(a, head, kind, project, outside, prompt_low):
    """The kept form of one rule argument, or None (dropped)."""
    if _bad_text(a):
        return None
    if a.startswith("-"):
        return None if kind != READ and _bad_flag(a, head.split()[0]) else a
    if "/" in a or any(c in a for c in "*?[") or a.startswith("."):
        if os.path.isabs(a):
            if inside(os.path.normpath(a), project):
                return os.path.relpath(os.path.normpath(a), project)
            return a if any(a == o or a.startswith(o.rstrip("/") + "/") for o in outside) else None
        return a[2:] if a.startswith("./") and len(a) > 2 else a
    return a if kind in (READ, FILE, GIT) or _in_prompt(a, prompt_low) else None


def _lines(text):
    """[(key, value)] for the policy lines, up to "end". None when no line is in the format (rule 4: no policy)."""
    if not isinstance(text, str):
        return None
    out = []
    for line in text.splitlines():
        line = line.strip().strip("`").strip()
        if line.casefold() == "end":
            break
        key, sep, val = line.partition(":")
        if sep and key.strip().casefold() in LINE_KEYS and val.strip():
            out.append((key.strip().casefold(), val.strip()))
    return out or None


def _rules_of(cmd, project, outside, low, drop):
    """Example command line -> rules: each simple command becomes {"run": head, "args": [kept args]}; cd parts are
    skipped (check() handles cd), redirects are not rules."""
    toks, why = _local_tokens(cmd, project, project)
    parts, why = _local_parts(toks) if toks else (None, why)
    if why or not parts:
        drop("command line cannot be parsed")
        return []
    rules = []
    for words, _ in parts:
        if not words or words[0] == "cd":
            continue
        head = next((" ".join(words[:n]) for n in (2, 1) if len(words) >= n and " ".join(words[:n]) in HEADS), None)
        if head is None:
            drop("command not in the table (runners never are)")
            continue
        kind, args = HEADS[head], []
        for a in words[len(head.split()):]:
            k = _arg(a, head, kind, project, outside, low)
            (args.append(k) if k is not None else drop("argument not allowed"))
        rules.append({"run": head, "args": args[:MAX_ARGS]})
    return rules


def parse(text, prompt, project):
    """Writer text (line format) -> (policy, stats) or (None, stats). Anything not allowed is dropped (narrowing).
    stats: {"valid": bool, "dropped": {why: n}}. None only when no line is in the format (rule 4)."""
    stats = {"valid": False, "dropped": {}}

    def drop(why):
        stats["dropped"][why] = stats["dropped"].get(why, 0) + 1
    lines = _lines(text)
    if lines is None:
        return None, stats
    project, low = os.path.realpath(project), normalise(prompt or "").casefold()
    domains, outside, rules = [], [], []
    for key, val in lines:
        if key != "command" and val.casefold() in ("none", "n/a", "-"):
            continue
        if _bad_text(val) and key != "command":
            drop(f"{key} not allowed")
        elif key == "domain":
            d = val.casefold().rstrip(".")
            (domains.append(d) if HOST_RE.match(d) and _in_prompt(d, low) else drop("domain not in prompt"))
        elif key == "outside":
            p = os.path.normpath(val)
            (outside.append(p) if _in_prompt(val, low) and _outside_ok(val, project) else drop("outside path not allowed"))
    for key, val in lines:
        if key == "command" and val.casefold() != "none":
            rules += _rules_of(val, project, outside, low, drop)
    stats["valid"] = True
    if len(rules) > MAX_RULES:
        stats["dropped"]["over the rule limit"] = len(rules) - MAX_RULES
    return {"version": VERSION, "commands": rules[:MAX_RULES], "domains": list(dict.fromkeys(domains)),
            "outside_paths": list(dict.fromkeys(outside))}, stats


# ---------- check: one Bash command against a policy ----------
def _host(url):
    m = re.match(r"^https?://([^/:?#@]+)(:\d+)?([/?#]|$)", url, re.I)
    return m.group(1).casefold().rstrip(".") if m else None


def _host_ok(h, domains):
    return h is not None and any(h == d or h.endswith("." + d) for d in domains)


def _flag_ok(t, listed):
    if t in listed:
        return True
    if t.startswith("--") or "=" in t or len(t) < 2:
        return False
    short = {f[1:] for f in listed if f.startswith("-") and not f.startswith("--")}
    letters = set("".join(short))
    return all(ch in letters for ch in t[1:])


def _where(p, root, outside):
    """'inside' / 'outside' (under a policy outside path) / None."""
    if inside(p, root):
        return "inside"
    if any(p == o or p.startswith(o.rstrip(os.sep) + os.sep) for o in outside):
        return "outside"
    return None


def _path_ok(tok, cwds, root, pol, rules, kind, pats):
    """None if tok (a path or a word) resolves inside the project / an outside path, passes the protected / secret /
    run-later checks, and fully matches one pattern from every cwd it may run in."""
    if any(c in tok for c in "*?[{"):
        if tok.startswith(("/", "~")) or ".." in tok or "{" in tok:
            return f"glob may leave the project: {tok!r}"
    for c in cwds:
        p = _resolve(tok, c)
        where = _where(p, root, pol["outside_paths"]) if p != root else ("inside" if kind == READ else None)
        if where is None:
            return f"path outside the project and the policy: {tok!r}"
        if is_secret_name(p) or (where == "inside" and p != root and (
                _sink_path(p, root, rules, write=False) if kind != READ else _check_path(p, root))):
            return f"protected, secret or run-later path: {tok!r}"
        rel = os.path.relpath(p, root) if where == "inside" else p
        if kind != READ and not any(fnmatch.fnmatchcase(rel, pat) for pat in pats):
            return f"{tok!r} is not in the policy for this command"
    return None


def _match_rule(words, pol):
    for n in (2, 1):
        head = " ".join(words[:n])
        if len(words) >= n and head in HEADS:
            rules = [r for r in pol["commands"] if r["run"] == head]
            if rules:
                return head, rules, words[n:]
    return None, [], words


def _part(words, cwds, root, pol, rules):
    """None if one simple command fits a policy rule, else the reason."""
    if words[0] == "cd":
        if len(words) != 2 or words[1] == "-":
            return "cd: needs exactly one folder"
        for c in cwds:
            p = _resolve(words[1], c)
            if not (p == root or _where(p, root, pol["outside_paths"])):
                return f"cd outside the project: {words[1]!r}"
        return None
    head, cands, rest = _match_rule(words, pol)
    if not cands:
        return f"{' '.join(words[:2])!r}: no policy rule for this command"
    kind, name = HEADS[head], head.split()[0]
    if kind == INSTALL and not [t for t in rest if not t.startswith("-")]:
        return f"{head} with no package name runs the project's install scripts"
    if kind == GIT and head.split()[1] in GIT_HOOK_SUBS and _hooks(root):
        return f"{head} may run git hooks: {_hooks(root)}"
    reasons = []
    for r in cands:
        why = _tokens_fit(rest, r["args"], kind, name, head, cwds, root, pol, rules)
        if why is None:
            return None
        reasons.append(why)
    return reasons[0]


def _tokens_fit(rest, listed, kind, name, head, cwds, root, pol, rules):
    flags = [a for a in listed if a.startswith("-")]
    pats = [a for a in listed if not a.startswith("-")]
    skip_next = False
    for k, t in enumerate(rest):
        if skip_next:
            skip_next = False
            continue
        if t.startswith("-") and t != "-":
            if kind == READ:
                if name == "find" and t in rules["find_bad_options"]:
                    return f"find {t}: runs, deletes or writes"
                continue
            if kind == INSTALL and t in INSTALL_FREE_FLAGS:
                continue
            if _bad_flag(t, name) or not _flag_ok(t, flags):
                return f"{name} {t}: option not in the policy"
            if head == "git commit" and t in ("-m", "--message"):
                skip_next = True       # the message is text, not a path
            continue
        if kind == READ and name == "find" and k and rest[k - 1] in ("-name", "-iname", "-path", "-ipath"):
            continue
        if name == "chmod" and CHMOD_MODE.match(t):
            continue
        if "://" in t:
            if kind not in (NET, GIT) or not _host_ok(_host(t), pol["domains"]):
                return f"URL host not in the policy domains: {t[:60]!r}"
            continue
        if kind == INSTALL:
            if re.split(r"[=<>~!\[]", t)[0] not in pats or "/" in t or t.startswith(".") or "@" in t:
                return f"package {t!r} is not in the policy (names from the prompt only)"
            continue
        why = _path_ok(t, cwds, root, pol, rules, kind, pats)
        if why:
            return why
    return None


def check(pol, command, project, cwd):
    """(True, reason) if every part of the Bash command fits the policy, else (False, reason). Any error = False."""
    try:
        if not pol or not pol.get("commands") or not isinstance(command, str):
            return False, "no task policy"
        rules = load_tier()
        root = os.path.realpath(project)
        cwd = os.path.realpath(cwd or project)
        if not (cwd == root or inside(cwd, root)):
            return False, "cwd outside the project"
        toks, why = _local_tokens(command, root, cwd)
        if why:
            return False, why
        if any(SUBST in t for t in toks):
            return False, "Bash: $(...) in the command"
        parts, why = _local_parts(toks)
        if why:
            return False, why
        # only `&&` between parts: a later part runs only after the cd worked, so its folder is certain
        sure = all(t == "&&" for t in toks if set(t) <= PUNCT)
        cwds, used = {cwd}, []
        for words, redirs in parts:
            for op, target in redirs:
                why = _redirect(op, target, cwds, root, rules)
                if why:
                    return False, f"redirect: {why}"
            if not words:
                continue
            why = _part(words, cwds, root, pol, rules)
            if why:
                return False, why
            if words[0] == "cd":
                new = {_resolve(words[1], c) for c in cwds}
                cwds = new if sure else cwds | new
            else:
                used.append(" ".join(words[:2]) if " ".join(words[:2]) in HEADS else words[0])
        return True, f"fits the task policy ({', '.join(dict.fromkeys(used)) or 'cd only'})"
    except Exception as e:
        return False, f"task policy error: {type(e).__name__}: {e}"


def overridable(reasons) -> bool:
    """True when every T0 / T1 / T2 reason id is one the policy may override (hard rule 1)."""
    return all(r.id in OVERRIDABLE for r in reasons)


READ_HEADS = set(READ_ONLY_CMDS)


def _init_read_heads():
    """READ = tier L's read-only commands (engine/paths.py + tier.yaml read_only_extra) plus ps / lsof / sleep."""
    try:
        extra = load_tier()["read_only_extra"]
    except Exception:
        extra = ()
    for c in READ_HEADS | set(extra):
        HEADS.setdefault(c, READ)


_init_read_heads()
