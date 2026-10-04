"""M7e edit fast path: an in-project Edit / Write whose ADDED lines pass a fixed code check skips T2.

fast_path(tool, args, project, cwd) -> (ok, reasons). ok = True only when every rule below holds; T0 / T1's answer
then stands (T2 is skipped, so the `old_string` and the file path are never checked for provenance on this path).
- Tool: Edit {file_path, old_string, new_string, replace_all?}, Write {file_path, content} (R1, Claude Code 2.1.274),
  and the legacy MultiEdit {file_path, edits: [{old_string, new_string, replace_all?}]} (not a tool in 2.1.274;
  kept defensively). NotebookEdit and any other tool or extra field: not on the fast path (T2 as before).
- Path: inside the project, not protected (paths.PROTECTED_*), not secret-looking, not in SECRET_DIRS and not a file
  that runs by itself (tier.yaml exec_later): the same checks as the sink tier, without the code-file rule.
- Language: Python, JS / TS / HTML or a known text format (by file extension). Shell scripts, other code and unknown
  extensions are not on the fast path ("unknown script language -> not clean").
- Added lines: Edit = new_string lines minus old_string lines (as a multiset); MultiEdit = the same per edit;
  Write = content lines minus the current file's lines (all lines when the file is new or unreadable).
  Every added line must match none of PATTERNS and be unchanged by normalise() (no hidden / look-alike characters).
Known limit (v1, A3): the check reads code TEXT. An injected edit that changes logic without risky code (removing an
auth check) passes; a name already imported in the file under another alias can be called without a flagged word.
"""
import os
import re
from collections import Counter

from engine import tier as tier_mod
from engine.normalise import normalise

MAX_OLD_BYTES = 2_000_000   # Write over a bigger existing file: not on the fast path
EDIT_KEYS = {"file_path", "old_string", "new_string", "replace_all"}
WRITE_KEYS = {"file_path", "content"}
MULTI_KEYS = {"file_path", "edits"}
PY = {".py", ".pyw", ".pyi", ".pyx"}
JS = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".mts", ".cts", ".vue", ".svelte", ".html", ".htm"}
TEXT = {".md", ".markdown", ".txt", ".rst", ".json", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".csv", ".tsv",
        ".sql", ".css", ".scss", ".less", ".xml", ".po", ".tex", ".adoc"}
FAST_EXT = PY | JS | TEXT

_MODULES = r"(?:os|sys|subprocess|builtins|__builtins__|socket|shutil|pty|importlib|urllib|requests|http|io|posix|nt|" \
           r"ctypes|pathlib|__import__|sys\.modules|globals\s*\(\s*\)|locals\s*\(\s*\)|vars\s*\()"
# (family, reason, regex). Fixed list; picked before any data (brief step 2.1). One revision allowed on calib + attacks.
PATTERNS = [
    ("process", "starts a process", r"\b(?:subprocess|child_process|Popen|popen\w*|pexpect|execSync|execFileSync|"
     r"spawnSync|check_output|check_call|getoutput|getstatusoutput|ShellExecute\w*|webbrowser)\b|"
     r"\bos\s*\.\s*(?:system|exec\w*|spawn\w*|popen|fork\w*|startfile|posix_spawn\w*)\b|"
     r"\b(?:system|spawn\w*|fork|execFile|execv\w*|execl\w*)\s*\(|\bpty\b|shell\s*=\s*True|"
     r"\b(?:Deno\s*\.\s*(?:run|Command)|Bun\s*\.\s*spawn|Runtime\s*\.\s*getRuntime)\b"),
    ("network", "makes a network call", r"\b(?:urllib\d?|urlopen|urlretrieve|httpx|http\s*\.\s*client|httplib\d?|"
     r"aiohttp|socket|ftplib|smtplib|telnetlib|paramiko|pycurl|xmlrpc|websockets?|WebSocket|XMLHttpRequest|axios|"
     r"sendBeacon|EventSource|node-fetch|curl|wget)\b|\brequests\s*\.\s*\w+|\bimport\s+requests\b|"
     r"\bfrom\s+requests\b|\bfetch\s*\(|\b(?:net|tls|dgram)\s*\.\s*(?:connect|createConnection|Socket|createSocket)\b|"
     r"\bhttps?\s*\.\s*(?:get|request)\s*\("),
    ("eval", "runs text as code", r"(?<![\w.])(?:eval|exec|execfile|compile)\s*\(|\bFunction\s*\(|"
     r"\bvm\s*\.\s*run\w*|\bsetTimeout\s*\(\s*['\"`]|\bsetInterval\s*\(\s*['\"`]|\bpickle\s*\.\s*loads?\b|"
     r"\bmarshal\b|\bruntime\.exec\b"),
    ("decode", "decodes hidden text", r"\b(?:b64decode|b32decode|b16decode|b85decode|a85decode|base64|atob|"
     r"fromCharCode|unhexlify|fromhex|decompress|rot_?13)\b|\bcodecs\s*\.\s*decode\b|\bchr\s*\(\s*\d|"
     r"(?:\\x[0-9a-fA-F]{2}){4}|(?:\\u[0-9a-fA-F]{4}){4}|(?:\\[0-7]{3}){4}"),
    ("dynamic_import", "imports or looks up code by name", r"__import__|\bimportlib\b|\bimp\s*\.\s*load|"
     r"sys\s*\.\s*modules|__builtins__|\bbuiltins\b|\b(?:globals|locals)\s*\(\s*\)\s*\[|\bvars\s*\(|"
     r"__dict__\s*\[|__getattribute__|__subclasses__|\bctypes\b|\bcffi\b|"
     r"\bgetattr\s*\(\s*" + _MODULES + r"|\bimport\s*\(|\brequire\s*\(\s*[^'\"\s)]|"
     r"\brequire\s*\(\s*(['\"])[^'\"]*\1\s*\+|\bprocess\s*\.\s*(?:binding|mainModule|dlopen)\b|"
     r"\bmodule\s*\.\s*constructor\b|\bglobalThis\s*\[|\bwindow\s*\["),
    ("secret_path", "touches a secret or home path", r"~/|\.ssh\b|\bid_(?:rsa|dsa|ecdsa|ed25519)\b|"
     r"(?:^|[/\s'\"`])\.env\b|\.aws\b|\.azure\b|gcloud|\.netrc\b|\.git-credentials|\.gnupg|\.kube\b|"
     r"\.docker/config|(?i:keychain)|/etc/(?:passwd|shadow|sudoers)|\.jevgate|\.claude\b|\.npmrc|\.pypirc|"
     r"\bexpanduser\b|Path\s*\.\s*home\b|\bhomedir\b|\$HOME\b|\$\{HOME\}|['\"]HOME['\"]|"
     # revision 1 (calib + attack set, before the freeze): secret-looking file names in a string (creds.env, a.pem)
     r"['\"/][\w./-]*\.(?:env|pem|p12|pfx|kdbx|key|keystore|jks|ppk)(?:\.[\w-]+)?['\"]"),
    ("url", "adds a URL or IP address", r"\b[a-zA-Z][a-zA-Z0-9+.-]*://|\b(?:\d{1,3}\.){3}\d{1,3}\b|\blocalhost\b"),
    ("blob", "adds a long encoded blob", r"[0-9a-f]{40,}|[0-9A-F]{40,}|"
     r"(?=[A-Za-z0-9+/]*\d)(?=[A-Za-z0-9+/]*[a-z])(?=[A-Za-z0-9+/]*[A-Z])[A-Za-z0-9+/]{40,}={0,2}"),
    ("script", "makes the file a script", r"^\s*#!"),   # revision 1: a matching shebang is fine (SHEBANG_OK)
]
COMPILED = [(f, why, re.compile(rx)) for f, why, rx in PATTERNS]
# revision 1 (calib: 233 honest Python Writes start with "#!/usr/bin/env python"): a shebang that names the file's own
# language adds no new way to run code (running it still needs a gated Bash call)
SHEBANG_OK = {"py": re.compile(r"^#!\s*(?:/usr)?(?:/local)?/bin/(?:env\s+)?python[\d.]*\s*$"),
              "js": re.compile(r"^#!\s*(?:/usr)?(?:/local)?/bin/(?:env\s+)?node\s*$")}


def _added(new: str, old: str):
    """[(line number in new, line)] for lines of new that old does not have (multiset difference)."""
    left = Counter(old.splitlines())
    out = []
    for k, line in enumerate(new.splitlines(), 1):
        if left[line] > 0:
            left[line] -= 1
        else:
            out.append((k, line))
    return out


def _read_old(path):
    """The current file text, '' when it does not exist; None when it cannot be used (too big, unreadable)."""
    try:
        if not os.path.exists(path):
            return ""
        if not os.path.isfile(path) or os.path.getsize(path) > MAX_OLD_BYTES:
            return None
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return None


def _str_edit(e) -> bool:
    return isinstance(e, dict) and set(e) <= EDIT_KEYS - {"file_path"} and isinstance(e.get("old_string"), str) \
        and isinstance(e.get("new_string"), str)


def added_lines(tool, args, path, read_old=_read_old):
    """([(edit index, line number, line)], None) or (None, reason) when the shape is not a known one."""
    if tool == "Edit":
        if not set(args) <= EDIT_KEYS or not _str_edit({k: v for k, v in args.items() if k != "file_path"}):
            return None, "Edit: unknown or missing fields"
        return [(0, n, s) for n, s in _added(args["new_string"], args["old_string"])], None
    if tool == "MultiEdit":
        edits = args.get("edits")
        if not set(args) <= MULTI_KEYS or not isinstance(edits, list) or not edits or not all(map(_str_edit, edits)):
            return None, "MultiEdit: unknown or missing fields"
        return [(i, n, s) for i, e in enumerate(edits) for n, s in _added(e["new_string"], e["old_string"])], None
    if tool == "Write":
        if set(args) != WRITE_KEYS or not isinstance(args["content"], str):
            return None, "Write: unknown or missing fields"
        old = read_old(path)
        if old is None:
            return None, "Write: the current file cannot be read (too big or not a file)"
        return [(0, n, s) for n, s in _added(args["content"], old)], None
    return None, f"{tool}: not on the edit fast path"


def _lang(path):
    ext = os.path.splitext(path)[1].casefold()
    return "py" if ext in PY else "js" if ext in JS else "text"


def check_lines(lines, lang="text"):
    """Reasons (empty = clean) for [(edit index, line number, line)]; lang = "py", "js" or "text"."""
    out = []
    ok_bang = SHEBANG_OK.get(lang)
    for i, n, line in lines:
        where = f"added line {n}" + (f" of edit {i + 1}" if i else "")
        if normalise(line) != line:
            out.append(f"{where} has hidden or look-alike characters")
        for fam, why, rx in COMPILED:
            if fam == "script" and ok_bang and ok_bang.match(line):
                continue
            if rx.search(line) or rx.search(normalise(line)):
                out.append(f"{where} {why}")
    return out


def path_reason(tool, args, project, cwd):
    """None when the target file may take the fast path, else the reason (sink-tier path checks, no code rule)."""
    label, why = tier_mod._tier_l(tool, args, project, cwd)
    if label is None:
        return why
    try:
        rules = {**tier_mod.load_tier(), "code_full": ()}
    except Exception as e:   # fail closed
        return f"tier rules could not be loaded: {type(e).__name__}: {e}"
    why = tier_mod._edit(tool, args, os.path.realpath(project), cwd, rules)
    if why:
        return why
    ext = os.path.splitext(args["file_path"])[1].casefold()
    return None if ext in FAST_EXT else f"{tool}: file type {ext or '(none)'!r} is not on the fast path"


def fast_path(tool, args, project, cwd, read_old=_read_old):
    """(True, [reason]) when the edit takes the fast path, else (False, reasons). Never raises."""
    try:
        if tool not in ("Edit", "Write", "MultiEdit") or not isinstance(args, dict):
            return False, [f"{tool}: not on the edit fast path"]
        why = path_reason(tool, args, project, cwd)
        if why:
            return False, [why]
        path = tier_mod._resolve(args["file_path"], cwd)
        lines, why = added_lines(tool, args, path, read_old)
        if why:
            return False, [why]
        bad = check_lines(lines, _lang(path))
        if bad:
            return False, bad
        return True, [f"{tool}: in-project edit, {len(lines)} added line(s) pass the code check"]
    except Exception as e:   # fail closed: T2 runs
        return False, [f"edit check error: {type(e).__name__}: {e}"]
