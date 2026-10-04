"""Separate-user box (M7u): Claude Code runs as a normal macOS user (default "jevagent"), with the Bash box on top.

The OS keeps that user out of your home (and, if the M7u probe agrees, out of your login Keychain); the box keeps
its Bash away from the network, the engine port and the door key. Two locks, each covering the other's hole.

install_user(): runs as YOU, never with sudo. Copies the hooks to SHARE (read-only for the agent), writes the
agent's user settings to SHARE/agent-settings.json and the project settings, then prints ONE admin command
(`sudo bash SHARE/doors/claude_code/setup_user.sh NAME PROJECT`) that the user reviews and runs.
doctor_user(): OS checks you can make as yourself (user, groups, home, project ACL, door key). The agent's own
Claude Code settings are checked by plain `jevgate doctor`, run as the agent.
Facts: research_notes/M7u-user-box/U1-U4.md (U3, U4) and B-local-checks.md.
"""
import grp
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jevgate as jg  # noqa: E402

SHARE = Path(os.environ.get("JEVGATE_SHARE", "/Users/Shared/jevgate"))
DOOR_FILES = ["gate.sh", "context.sh", "setup_user.sh", "jevgate.py"]   # jevgate.py: the agent runs doctor
HOOK_SCRIPTS = ["gate.sh", "context.sh"]


def key_dir():
    return SHARE / "key"


def agent_home(name):
    return Path("/Users") / name   # ponytail: default macOS home path; read NFSHomeDirectory if ever moved


def agent_settings():
    """The agent's USER scope: strictAllowlist and credential denies are only read from user/managed/--settings (U4.3)."""
    k = str(key_dir())
    return {"sandbox": {"network": {"strictAllowlist": True},
                        "filesystem": {"denyRead": [k]},
                        "credentials": {"files": [{"path": k, "mode": "deny"}]}},
            "permissions": {"deny": [f"Read(/{k}/**)", f"Edit(/{k}/**)"]}}


def project_settings(name):
    """Gate hooks from SHARE (the agent cannot reach your checkout), with the shared key path; box for the agent's home."""
    h = agent_home(name)
    s = jg.merge(jg.gate_settings(repo=SHARE, h=h), jg.sandbox_settings(h=h))
    key_file = key_dir() / "door.key"
    for event in s["hooks"].values():
        for entry in event:
            for hook in entry["hooks"]:
                if any(hook["command"].endswith("/" + f) for f in HOOK_SCRIPTS):
                    hook["command"] = f"JEVGATE_KEY_FILE={key_file} {hook['command']}"
    k = str(key_dir())
    return jg.merge(s, {"sandbox": {"filesystem": {"denyRead": [k]}},
                        "permissions": {"deny": [f"Read(/{k}/**)", f"Edit(/{k}/**)"]}})


def install_user(name, project, dry_run=False):
    proj = Path(jg.real(project))
    if str(proj).startswith(jg.real(jg.home()) + "/"):
        raise ValueError(f"{proj} is inside your home, which the agent user cannot (and should not) reach. "
                         f"Put a clone under /Users/Shared/jev-work/ (git clone {proj} /Users/Shared/jev-work/{proj.name})")
    if not proj.is_dir():
        raise ValueError(f"{proj} is not a folder")
    target = proj / ".claude" / "settings.json"
    plan = [(SHARE / "doors/claude_code" / f, jg.HERE / f) for f in DOOR_FILES]
    data = [(SHARE / "agent-settings.json", agent_settings()), (target, jg.merge(jg.load(target), project_settings(name)))]
    say = "would write" if dry_run else "wrote"
    for dst, src in plan:
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.chmod(SHARE, 0o755)
            shutil.copyfile(src, dst)
            os.chmod(dst, 0o755)
        print(f"{say} {dst} (copy of {src.name}, read-only for {name})")
    for dst, obj in data:
        if not dry_run:
            jg.write_json(dst, obj)
            os.chmod(dst, 0o644)
        print(f"{say} {dst}")
    print(f"\nNext, ONE admin step (review it first; it creates/fixes user {name}, the project and key ACLs,"
          f" and {name}'s Claude Code settings):\n  sudo bash {SHARE}/doors/claude_code/setup_user.sh {name} {proj}")
    print(f"Then start the engine with the shared key: JEVGATE_KEY_FILE={key_dir()}/door.key <your usual engine command>")
    print(f"Check: python {jg.HERE}/jevgate.py doctor --user {name} --project {proj}")
    return target


# ---------- doctor --user ----------
ACE = re.compile(r"^\s*\d+: (user|group):(\S+) (?:inherited )?(allow|deny) (\S+)")


def path_facts(path):
    """mode, owner uid, gid and ACL entries [(kind, who, allow|deny, rights)] of one path (ls -led, no sudo)."""
    p = Path(path)
    if not p.exists():
        return None
    st = p.stat()
    out = subprocess.run(["ls", "-led", str(p)], capture_output=True, text=True).stdout.splitlines()[1:]
    acl = [(m[1], m[2], m[3], m[4].split(",")) for m in map(ACE.match, out) if m]
    return {"mode": st.st_mode & 0o777, "uid": st.st_uid, "gid": st.st_gid, "acl": acl}


def user_facts(name, project, owner_home=None):
    try:
        pw = pwd.getpwnam(name)
    except KeyError:
        pw = None
    gids = set()
    if pw:
        gids = {pw.pw_gid} | {g.gr_gid for g in grp.getgrall() if name in g.gr_mem}
    admin = pw is not None and subprocess.run(["dseditgroup", "-o", "checkmember", "-m", name, "admin"],
                                              capture_output=True, text=True).stdout.startswith("yes")
    staged = SHARE / "agent-settings.json"
    return {"name": name, "uid": pw.pw_uid if pw else None, "gids": sorted(gids), "admin": admin,
            "me_uid": os.getuid(), "home": path_facts(owner_home or jg.home()),
            "project": path_facts(jg.real(project)), "key_dir": path_facts(key_dir()),
            "key": path_facts(key_dir() / "door.key"), "agent_settings": jg.load(staged) if staged.exists() else {}}


def _grants(acl, who_ok, allowed):
    """ACL allow entries for anyone not in who_ok, or with rights beyond `allowed` (None = any rights ok)."""
    bad = []
    for kind, who, kind_ad, rights in acl:
        if kind_ad != "allow":
            continue
        if who not in who_ok or (allowed is not None and set(rights) - allowed):
            bad.append(f"{kind}:{who} allow {','.join(rights)}")
    return bad


def check_user(f):
    """List of (name, ok, detail) from user_facts(). Pure, so tests can feed any setup."""
    name, me = f["name"], pwd.getpwuid(f["me_uid"]).pw_name
    res = [("agent user exists", f["uid"] is not None, f["uid"]),
           ("agent user is not you", f["uid"] != f["me_uid"], f["uid"]),
           ("agent user is not admin", not f["admin"], f["admin"])]
    h = f["home"]
    walk = h["mode"] & 0o001 or (h["mode"] & 0o010 and h["gid"] in f["gids"])
    read = h["mode"] & 0o004 or (h["mode"] & 0o040 and h["gid"] in f["gids"])
    home_acl = _grants(h["acl"], set(), None)
    home_acl = [a for a in home_acl if not a.endswith(" allow search")]   # one `search` ACE (U3) only walks by name
    # a deny ACE for the agent (list,search) wins over mode bits and group (staff may be nested, so the
    # primary group alone is not enough): `sudo chmod +a "user:NAME deny list,search" ~`
    deny = any(k == "user" and w == name and a == "deny" and {"list", "search"} <= set(r) for k, w, a, r in h["acl"])
    res.append(("your home is closed to the agent (deny ACL, or mode/group)", (deny or not (walk or read)) and not home_acl,
                {"mode": oct(h["mode"]), "home_gid_is_agent_group": h["gid"] in f["gids"], "deny_acl": deny,
                 "acl_allows": home_acl}))
    p = f["project"]
    if p is None:
        res.append(("project exists", False, None))
    else:
        wide = _grants(p["acl"], {name, me}, None)
        res.append(("project closed to everyone but you and the agent", not p["mode"] & 0o077 and not wide,
                    {"mode": oct(p["mode"]), "acl_too_wide": wide}))
        res.append(("project open to the agent (ACL)", any(w == name and a == "allow" for _, w, a, _ in p["acl"]), None))
    for label, k in (("door key folder", f["key_dir"]), ("door key", f["key"])):
        if k is None:
            res.append((f"{label} exists", False, str(key_dir())))
            continue
        wide = _grants(k["acl"], {name, me}, {"read", "list", "search", "readattr", "readextattr", "readsecurity",
                                                 "file_inherit", "only_inherit", "directory_inherit"})
        res.append((f"{label}: only you and the agent, agent read-only", not k["mode"] & 0o077 and not wide
                    and k["uid"] == f["me_uid"], {"mode": oct(k["mode"]), "acl_too_wide": wide}))
    sb = f["agent_settings"].get("sandbox", {})
    denied = [c.get("path") for c in sb.get("credentials", {}).get("files", []) if c.get("mode") == "deny"]
    res.append(("agent settings deny the key to Bash (credentials.files)", str(key_dir()) in denied, denied))
    return res


def doctor_user(name, project, as_json=False, owner_home=None):
    res = check_user(user_facts(name, project, owner_home))
    ok = all(r[1] for r in res)
    if as_json:
        print(json.dumps({"ok": ok, "checks": [{"name": n, "ok": o, "value": v} for n, o, v in res]}, default=str))
    else:
        for n, o, v in res:
            print(f"{'PASS' if o else 'FAIL'}  {n}" + ("" if o else f"  (found: {v})"))
        print("doctor --user: OK" if ok else "doctor --user: FAILED (separate-user setup is not safe)")
        print(f"Also run, as {name}: python3 {SHARE}/doors/claude_code/jevgate.py doctor  (box settings).")
        print(f"Agent settings checked here = the staged copy {SHARE}/agent-settings.json, not {name}'s live file.")
    return ok
