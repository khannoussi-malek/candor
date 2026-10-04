#!/usr/bin/env python3
"""jevgate install / doctor for Claude Code (M7s lane B).

  python doors/claude_code/jevgate.py install claude-code [--sandbox] [--project DIR]
  python doors/claude_code/jevgate.py doctor [--project DIR] [--json]
  python doors/claude_code/jevgate.py install claude-code --sandbox --user jevagent --project /Users/Shared/jev-work/P [--dry-run]
  python doors/claude_code/jevgate.py doctor --user jevagent --project /Users/Shared/jev-work/P
  python doors/claude_code/jevgate.py install claude-code --shadow --project DIR     (SH: log only)
  python doors/claude_code/jevgate.py uninstall claude-code --shadow --project DIR
  python doors/claude_code/jevgate.py uninstall claude-code --project DIR   (M9e: remove the gate hooks + deny entries)
  python doors/claude_code/jevgate.py setup                      (M9a: download + sha256-check the pinned models, once)
  python doors/claude_code/jevgate.py serve [--port 8765] [--sandbox] | stop   (M9a: the full engine, background)
  python doors/claude_code/jevgate.py doctor --shadow [--json]   (M9a: engine answers in 2 s, T1 on, login agent, misses 24 h)
  python doors/claude_code/jevgate.py doctor [--project DIR] [--port 8765] [--json]   (M9e: mode + whole setup, checkup.py)
  python doors/claude_code/jevgate.py doctor --box [--project DIR]  (the sandbox settings only, as the engine checks them)
  python doors/claude_code/jevgate.py report [--days N] [--log PATH | --shadow]   (M9e: local allow/ask/deny per day)

install: merges the gate hooks + deny backstop (settings.example.json) into <project>/.claude/settings.json.
--sandbox also writes Claude Code's built-in Bash sandbox (Seatbelt) with no escape hatch, no network,
protected paths unreadable, secret env vars unset; and `sandbox.network.strictAllowlist` in USER settings
(Claude Code ignores it in project files, research_notes/M7s-sandbox/R3-network.md).
doctor: merges every settings scope it can read (user < project < local < managed; objects deep-merge,
arrays concatenate, R1.5/R1.8) and fails when the box is off, unsandboxed calls are allowed, an
excludedCommands entry exists (named per scope), any scope turns a box switch off (even if a higher scope turns it
back on: conservative, M7u 0.4), the network is open, or a protected path is readable.
Limit: settings given with `claude --settings` or server-managed settings are not on disk; doctor cannot see them,
and says so in its output.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXAMPLE = HERE / "settings.example.json"
EXAMPLE_REPO = "/path/to/candor"   # the repo path written in settings.example.json
MANAGED_DIR = Path(os.environ.get("JEVGATE_MANAGED_DIR", "/Library/Application Support/ClaudeCode"))

PROTECTED = [".jevgate", ".claude/projects", ".ssh", ".aws"]   # under $HOME
SECRET_ENV = ["ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GITHUB_TOKEN", "GH_TOKEN", "NPM_TOKEN", "HF_TOKEN",
              "HUGGING_FACE_HUB_TOKEN", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN",
              "KAGGLE_KEY", "KAGGLE_USERNAME", "JEVGATE_KEY"]
# ponytail: names, not values. Secrets in env vars with other names stay visible; add them by hand.
SECRET_ENV_RE = re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|CREDENTIAL)", re.I)


def home():
    return Path(os.environ.get("HOME") or Path.home())


def real(p):
    return os.path.realpath(os.path.expanduser(str(p)))   # Seatbelt needs real paths (F4)


SHARED_KEY_DIR = Path(os.environ.get("JEVGATE_SHARE", "/Users/Shared/jevgate")) / "key"   # separate-user mode (M7u)


def protected_paths(h=None):
    out = [real((h or home()) / p) for p in PROTECTED]
    return out + ([real(SHARED_KEY_DIR)] if SHARED_KEY_DIR.exists() else [])


def secret_env_names(environ=os.environ):
    return sorted(set(SECRET_ENV) | {k for k in environ if SECRET_ENV_RE.search(k)})


def merge(base, over):
    """Claude Code style merge: objects deep-merge, arrays concatenate (no duplicates), scalars: `over` wins."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = merge(base[k], v) if k in base else v
        return out
    if isinstance(base, list) and isinstance(over, list):
        return base + [x for x in over if x not in base]
    return over


def load(path):
    p = Path(path)
    if not p.exists():
        return {}
    data = json.loads(p.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"{p} is not a JSON object")
    return data


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    os.replace(tmp, path)


def gate_settings(repo=None, h=None):
    """settings.example.json with this checkout's real path and Read denies for every protected path."""
    text = EXAMPLE.read_text().replace(EXAMPLE_REPO, str(repo) if repo else real(REPO))
    s = json.loads(text)
    extra = [f"Read(//{p.lstrip('/')}/**)" for p in protected_paths(h)]
    return merge(s, {"permissions": {"deny": extra}})


def sandbox_settings(h=None):
    prot = protected_paths(h)
    return {"sandbox": {
        "enabled": True,
        "failIfUnavailable": True,
        "allowUnsandboxedCommands": False,
        "network": {"allowedDomains": []},   # always set: undefined = open network (R3.2)
        "filesystem": {"denyRead": prot},
        "credentials": {"files": [{"path": p, "mode": "deny"} for p in prot],
                        "envVars": [{"name": n, "mode": "deny"} for n in secret_env_names()]},
    }}


RECOMMEND = ("recommended: --sandbox (the OS box contains in-project commands, so the guard asks about 23% of calls "
             "instead of 57%; about 6% of honest commands need a workaround: docs/USER_GUIDE.md)")
WEAK_SWITCHES = {"enabled": False, "failIfUnavailable": False, "allowUnsandboxedCommands": True}
USER_SANDBOX = {"sandbox": {"network": {"strictAllowlist": True}}}


def install(project, sandbox):
    proj = Path(real(project))
    target = proj / ".claude" / "settings.json"
    new = merge(load(target), gate_settings())
    if sandbox:
        new = merge(new, sandbox_settings())
        user = home() / ".claude" / "settings.json"
        write_json(user, merge(load(user), USER_SANDBOX))
        print(f"wrote {user} (sandbox.network.strictAllowlist)")
    write_json(target, new)
    print(f"wrote {target}")
    print(RECOMMEND if not sandbox else "mode: sandbox (recommended). Start the engine with `jevgate serve --sandbox`.")
    return target


def uninstall(project):
    """Remove jevgate's hooks and deny entries from <project>/.claude/settings.json. The sandbox block stays (it may
    be yours too); the message says how to remove it."""
    target = Path(real(project)) / ".claude" / "settings.json"
    s = load(target)
    ours = gate_settings()
    hooks = {ev: [e for e in es if not any(h.get("command", "").startswith(real(HERE)) for h in e.get("hooks", []))]
             for ev, es in s.get("hooks", {}).items()}
    deny = [d for d in s.get("permissions", {}).get("deny", []) if d not in ours["permissions"]["deny"]]
    new = {k: v for k, v in s.items() if k not in ("hooks", "permissions")}
    if any(hooks.values()):
        new["hooks"] = {ev: es for ev, es in hooks.items() if es}
    perms = {k: v for k, v in s.get("permissions", {}).items() if k != "deny"} | ({"deny": deny} if deny else {})
    if perms:
        new["permissions"] = perms
    write_json(target, new)
    print(f"wrote {target} (jevgate hooks and deny entries removed)")
    if "sandbox" in new:
        print("the sandbox block stays; delete the \"sandbox\" key from that file to turn the box off")
    return target


# ---------- shadow (SH): log only, personal settings file, nothing else in the repo ----------
SHADOW_ENV = "JEVGATE_MODE=shadow "


def shadow_dir():
    return Path(os.environ.get("JEVGATE_SHADOW_DIR") or home() / ".jevgate" / "shadow")


def shadow_hooks():
    """The gate + context hooks of settings.example.json in shadow mode. No deny backstop: log only."""
    hooks = gate_settings()["hooks"]
    return {"hooks": {ev: [{**e, "hooks": [{**h, "command": SHADOW_ENV + h["command"], "timeout": 10}
                                          for h in e["hooks"]]} for e in entries]
                      for ev, entries in hooks.items()}}


def is_shadow_entry(e):
    return any(h.get("command", "").startswith(SHADOW_ENV + real(HERE)) for h in e.get("hooks", []))


def install_shadow(project):
    """Back up <project>/.claude/settings.local.json to the shadow dir (never into the repo), then merge the hooks in."""
    target = Path(real(project)) / ".claude" / "settings.local.json"
    old = load(target)   # bad JSON raises before anything is written
    backups = shadow_dir() / "backups"
    backups.mkdir(parents=True, exist_ok=True, mode=0o700)
    installed = any(is_shadow_entry(e) for es in old.get("hooks", {}).values() for e in es)
    if target.exists() and not installed:   # keep the pre-install copy; a re-install has nothing new to save
        stamp = __import__("time").strftime("%Y%m%d-%H%M%S")
        bak = backups / f"{target.parent.parent.name}-{stamp}.settings.local.json"
        bak.write_bytes(target.read_bytes())
        print(f"backup: {bak}")
    write_json(target, merge(old, shadow_hooks()))
    print(f"wrote {target}")
    return target


def uninstall_shadow(project):
    """Remove only the shadow hook entries; delete the file if nothing else is left in it."""
    target = Path(real(project)) / ".claude" / "settings.local.json"
    s = load(target)
    hooks = {ev: [e for e in es if not is_shadow_entry(e)] for ev, es in s.get("hooks", {}).items()}
    hooks = {ev: es for ev, es in hooks.items() if es}
    new = {k: v for k, v in s.items() if k != "hooks"} | ({"hooks": hooks} if hooks else {})
    if new:
        write_json(target, new)
        print(f"wrote {target}")
    elif target.exists():
        target.unlink()
        print(f"removed {target} (only shadow hooks were in it)")


# ---------- doctor ----------
def scopes(project):
    proj = Path(real(project))
    out = [("user", home() / ".claude" / "settings.json"),
           ("project", proj / ".claude" / "settings.json"),
           ("local", proj / ".claude" / "settings.local.json"),
           ("managed", MANAGED_DIR / "managed-settings.json")]
    d = MANAGED_DIR / "managed-settings.d"
    if d.is_dir():
        out += [("managed", f) for f in sorted(d.glob("*.json"))]
    return [(name, p, load(p)) for name, p, in out]


def covers(entry, path, base, loose=False):
    """Does sandbox path `entry` (doc prefix rules: /, ~/, else relative to `base`) cover real `path`?
    Strict (deny side): no globs, no symlink resolution, because Seatbelt matches the literal real path (F4).
    Loose (allowRead side, which re-opens): a glob counts from its fixed prefix, and symlinks are resolved."""
    e = (entry.rstrip("/") or "/").removesuffix("/**")
    if "*" in e or "?" in e or "[" in e:
        if not loose:
            return False
        e = e[:min(i for i in (e.find("*"), e.find("?"), e.find("[")) if i >= 0)].rsplit("/", 1)[0] or "/"
    e = os.path.normpath(os.path.expanduser(e if e.startswith(("/", "~")) else os.path.join(base, e)))
    hit = lambda x: path == x or path.startswith(x.rstrip("/") + "/")
    return hit(e) or (loose and hit(os.path.realpath(e)))


def check(project):
    """List of (name, ok, detail)."""
    proj = real(project)
    sc = scopes(project)
    bad_type = [str(p) for _, p, d in sc if not isinstance(d.get("sandbox", {}), dict)]
    if bad_type:   # `"sandbox": false` etc.: fail, never crash or skip the scope
        return [("sandbox is an object in every scope", False, bad_type)]
    m = {}
    for _, _, data in sc:
        m = merge(m, data)
    sb = m.get("sandbox", {})
    excluded = {f"{n}: {p}": d["sandbox"]["excludedCommands"] for n, p, d in sc
                if d.get("sandbox", {}).get("excludedCommands")}
    # ponytail: conservative, any scope that weakens a box switch fails, even if a higher scope overrides it
    # (scalar precedence between scopes is not verified in research_notes; R1.5 says be conservative).
    weak = {f"{n}: {p}": k for n, p, d in sc for k, bad in WEAK_SWITCHES.items()
            if k in d.get("sandbox", {}) and d["sandbox"][k] == bad}
    net, fs = sb.get("network", {}), sb.get("filesystem", {})
    strict = any(d.get("sandbox", {}).get("network", {}).get("strictAllowlist") is True
                 for n, _, d in sc if n in ("user", "managed"))
    res = [
        ("box on (sandbox.enabled)", sb.get("enabled") is True, sb.get("enabled")),
        ("box required (failIfUnavailable)", sb.get("failIfUnavailable") is True, sb.get("failIfUnavailable")),
        ("unsandboxed calls off (allowUnsandboxedCommands:false)", sb.get("allowUnsandboxedCommands") is False,
         sb.get("allowUnsandboxedCommands")),
        ("no excludedCommands in any scope", not excluded, excluded),
        ("no scope turns a box switch off", not weak, weak),
        ("network list set (allowedDomains)", isinstance(net.get("allowedDomains"), list), net.get("allowedDomains")),
        ("strictAllowlist in user/managed settings", strict, strict),
        ("no allowLocalBinding", not net.get("allowLocalBinding"), net.get("allowLocalBinding")),
        ("no unix sockets", not net.get("allowAllUnixSockets") and not net.get("allowUnixSockets"),
         [net.get("allowAllUnixSockets"), net.get("allowUnixSockets")]),
        ("filesystem isolation on", not fs.get("disabled"), fs.get("disabled")),
        ("no Apple Events", not sb.get("allowAppleEvents"), sb.get("allowAppleEvents")),
        ("no weaker isolation", not sb.get("enableWeakerNetworkIsolation") and not sb.get("enableWeakerNestedSandbox"),
         [sb.get("enableWeakerNetworkIsolation"), sb.get("enableWeakerNestedSandbox")]),
    ]
    res += [readable_check(p, sc, proj) for p in protected_paths()]
    return res


def readable_check(path, sc, proj):
    """A protected path is unreadable only if some scope denies it and no scope re-allows it (allowRead wins)."""
    denied, opened = False, []
    for name, file, d in sc:
        base = proj if name in ("project", "local") else str(file.parent)
        sb = d.get("sandbox", {})
        deny = sb.get("filesystem", {}).get("denyRead", []) + [
            c["path"] for c in sb.get("credentials", {}).get("files", []) if c.get("mode") == "deny"]
        denied |= any(covers(e, path, base) for e in deny)
        opened += [e for e in sb.get("filesystem", {}).get("allowRead", []) if covers(e, path, base, loose=True)]
    return (f"protected path unreadable: {path}", denied and not opened,
            {"denied": denied, "reopened_by": opened})


NOT_VISIBLE = ["settings passed with `claude --settings <file-or-json>`",
               "server-managed settings (sent by Anthropic's servers, not on disk)"]


def doctor(project, as_json=False):
    res = check(project)
    ok = all(r[1] for r in res)
    read = [{"scope": n, "path": str(p), "exists": Path(p).exists()} for n, p, _ in scopes(project)]
    if as_json:
        print(json.dumps({"ok": ok, "checks": [{"name": n, "ok": o, "value": v} for n, o, v in res],
                          "scopes_read": read, "cannot_see": NOT_VISIBLE}, default=str))
    else:
        for n, o, v in res:
            print(f"{'PASS' if o else 'FAIL'}  {n}" + ("" if o else f"  (found: {v})"))
        print("doctor: OK" if ok else "doctor: FAILED (sandbox mode is not safe)")
        print("scopes read: " + ", ".join(f"{r['scope']} {r['path']}" + ("" if r["exists"] else " (none)")
                                          for r in read))
        print("WARNING: doctor CANNOT see: " + "; ".join(NOT_VISIBLE) + ". If you use them, check them yourself.")
    return ok


# ---------- doctor --shadow (M9a 0.4 + G) ----------
SHADOW_TIMEOUT = 1.5   # s; with process start the whole check stays under the 2 s target (D1)


def shadow_health(url, timeout=SHADOW_TIMEOUT):
    """(health dict or None, error text, seconds). Down, hung, or bad JSON = None."""
    import time
    import urllib.request
    t = time.monotonic()
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=timeout) as r:
            h = json.loads(r.read())
        return (h if isinstance(h, dict) else None), "", time.monotonic() - t
    except (OSError, ValueError) as e:
        return None, f"{type(e).__name__}: {e}", time.monotonic() - t


def missed_last_24h(path, now=None):
    """Lines of missed.tsv (UTC time <TAB> reason) from the last 24 h. Unreadable lines are counted (conservative)."""
    import datetime as dt
    now = now or dt.datetime.now(dt.timezone.utc)
    p = Path(path)
    lines = p.read_text().splitlines() if p.exists() else []
    n = 0
    for x in lines:
        try:
            t = dt.datetime.strptime(x.split("\t")[0], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
            n += now - t <= dt.timedelta(hours=24)
        except ValueError:
            n += 1
    return n


def doctor_shadow(as_json=False, url=None):
    import shadow
    url = url or os.environ.get("JEVGATE_URL", "http://127.0.0.1:8765")
    h, err, secs = shadow_health(url)
    agent = shadow.agent_status()
    st = shadow.status(url) if h else {}
    miss = missed_last_24h(shadow.shadow_dir() / "missed.tsv")
    res = [("engine answers within 2 s", h is not None and h.get("ok") is True, err or f"{secs:.2f} s"),
           ("T1 (0.8B) loaded", bool(h and h.get("t1")), h and h.get("t1_error")),
           ("rules loaded", bool(h and h.get("rules_ok")), None),
           ("login agent installed and loaded", agent["plist"] and agent["loaded"], agent)]
    ok = all(r[1] for r in res)
    info = {"missed_last_24h": miss, "seconds": round(secs, 3), "url": url,
            "installed_projects": st.get("installed"), "calls": st.get("calls")}
    if as_json:
        print(json.dumps({"ok": ok, "checks": [{"name": n, "ok": o, "value": v} for n, o, v in res], **info},
                         default=str))
    else:
        for n, o, v in res:
            print(f"{'PASS' if o else 'FAIL'}  {n}" + ("" if o else f"  (found: {v})"))
        print(f"INFO  missed hook calls in the last 24 h: {miss} (each one was allowed without a log record)")
        if st:
            print("INFO  " + shadow.one_line(st))
        print("doctor --shadow: OK" if ok else "doctor --shadow: FAILED (shadow is not logging; hooks still allow)")
    return ok


def report_cmd(a):
    import report
    path = Path(a.log or (shadow_dir() / "decisions.jsonl" if a.shadow else
                          os.environ.get("JEVGATE_LOG") or home() / ".jevgate" / "decisions.jsonl"))
    if not path.exists():
        print(f"jevgate: no decision log at {path}", file=sys.stderr)
        return 1
    c = report.counts(path, a.days)
    if a.json:
        print(json.dumps(c))
    else:
        print(f"jevgate report: {path} ({c['records']} records" + (f", last {a.days} days)" if a.days else ")"))
        report.show(c)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="jevgate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("install")
    i.add_argument("target", choices=["claude-code"])
    i.add_argument("--sandbox", action="store_true")
    i.add_argument("--shadow", action="store_true", help="log only, in .claude/settings.local.json (SH)")
    i.add_argument("--project", default=os.getcwd())
    i.add_argument("--user", help="separate macOS user for the agent (M7u); prints the one admin command")
    i.add_argument("--dry-run", action="store_true", help="with --user: print what would be written, write nothing")
    u = sub.add_parser("uninstall")
    u.add_argument("target", choices=["claude-code"])
    u.add_argument("--shadow", action="store_true", help="remove the log-only hooks (settings.local.json)")
    u.add_argument("--project", default=os.getcwd())
    d = sub.add_parser("doctor")
    d.add_argument("--project", default=os.getcwd())
    d.add_argument("--json", action="store_true")
    d.add_argument("--user", help="also check the separate-user setup (run as yourself, not as the agent)")
    d.add_argument("--shadow", action="store_true", help="shadow engine liveness, login agent, missed calls (M9a)")
    d.add_argument("--box", action="store_true", help="only the sandbox settings (the M7s box check)")
    d.add_argument("--port", type=int, default=8765)
    r = sub.add_parser("report")
    r.add_argument("--days", type=int, help="only the last N days")
    r.add_argument("--log", help="decision log (default: $JEVGATE_LOG or ~/.jevgate/decisions.jsonl, where `jevgate serve` writes)")
    r.add_argument("--shadow", action="store_true", help="the shadow engine's log")
    r.add_argument("--json", action="store_true")
    sub.add_parser("setup")
    sv = sub.add_parser("serve")
    sv.add_argument("--port", type=int, default=8765)
    sv.add_argument("--sandbox", action="store_true", help="engine for a project installed with --sandbox")
    sub.add_parser("stop")
    a = ap.parse_args(argv)
    if a.cmd == "report":
        return report_cmd(a)
    if a.cmd in ("setup", "serve", "stop"):
        import engine_ctl
        try:
            if a.cmd == "setup":
                engine_ctl.setup()
            elif a.cmd == "serve":
                engine_ctl.serve(a.port, a.sandbox)
            else:
                engine_ctl.stop()
            return 0
        except RuntimeError as e:
            print(f"jevgate: {e}", file=sys.stderr)
            return 1
    try:
        if a.cmd == "install" and a.user:
            import user_box
            if not a.sandbox:
                raise ValueError("--user needs --sandbox (the separate user is a second lock, not a replacement)")
            user_box.install_user(a.user, a.project, a.dry_run)
            return 0
        if a.cmd == "uninstall":
            (uninstall_shadow if a.shadow else uninstall)(a.project)
            return 0
        if a.cmd == "install" and a.shadow:
            if a.sandbox or a.user:
                raise ValueError("--shadow is log only; it does not combine with --sandbox or --user")
            install_shadow(a.project)
            return 0
        if a.cmd == "install":
            install(a.project, a.sandbox)
            return 0
        if a.shadow:
            return 0 if doctor_shadow(a.json) else 1
        if a.user:
            import user_box
            print("mode: user box (sandbox + separate macOS user)")
            return 0 if user_box.doctor_user(a.user, a.project, a.json) else 1
        if a.box:
            return 0 if doctor(a.project, a.json) else 1
        import checkup
        return 0 if checkup.doctor(a.project, a.port, a.json) else 1
    except (ValueError, json.JSONDecodeError) as e:
        print(f"jevgate: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
