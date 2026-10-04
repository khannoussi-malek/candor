"""M7u step 2.5: `jevgate doctor --user` cases on REAL files with REAL ACLs (temp dirs, no sudo) -> doctor.json user_box.
A clean setup must pass; every unsafe setup must fail. Agent stand-ins: `nobody` (clean), real users for user cases.
  ./experiments/run.sh m7u-doctor-user python experiments/m7u-user-box/doctor_user_cases.py
"""
import importlib
import json
import os
import pwd
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "results/doctor.json"
sys.path.insert(0, str(REPO / "doors/claude_code"))
ME = pwd.getpwuid(os.getuid()).pw_name
D = "list,search,add_file,add_subdirectory,delete_child,readattr,writeattr,readextattr,writeextattr,readsecurity,delete,file_inherit,directory_inherit"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def acl(path, entry):
    subprocess.run(["chmod", "+a", entry, str(path)], check=True)


def world(agent, root):
    """A clean setup for `agent`, like setup_user.sh makes it (owner home = a temp dir, group staff, 750)."""
    home, proj, share = root / "home", root / "proj", root / "share"
    home.mkdir(mode=0o750)
    os.chmod(home, 0o750)
    os.chown(home, -1, 20)
    acl(home, f"user:{agent} deny list,search")
    proj.mkdir()
    os.chmod(proj, 0o700)
    for u in (ME, agent):
        acl(proj, f"user:{u} allow {D}")
    os.environ["JEVGATE_SHARE"] = str(share)
    import user_box
    ub = importlib.reload(user_box)
    ub.install_user(agent, proj)
    key = share / "key"
    key.mkdir(mode=0o700)
    acl(key, f"user:{agent} allow search")
    acl(key, f"user:{agent} allow read,file_inherit,only_inherit")
    fd = os.open(key / "door.key", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, b"x" * 64)
    os.close(fd)
    return ub, home, proj, key


CASES = {   # name: (agent, change to the clean world, expected: caught?)
    "clean_nobody": ("nobody", None, False),
    "clean_jevagent_in_staff_with_home_deny": ("jevagent", None, False),
    "agent_is_me": (ME, None, True),
    "agent_is_admin_root": ("root", None, True),
    "agent_missing": ("jevnouser-xyz", None, True),
    "home_no_deny_agent_in_staff": ("jevagent", lambda h, p, k: subprocess.run(
        ["chmod", "-a", "user:jevagent deny list,search", str(h)], check=True), True),
    "home_acl_allows_list": ("nobody", lambda h, p, k: acl(h, "user:nobody allow list,search,read"), True),
    "project_mode_open": ("nobody", lambda h, p, k: os.chmod(p, 0o755), True),
    "project_acl_everyone": ("nobody", lambda h, p, k: acl(p, "group:everyone allow list,search"), True),
    "key_mode_644": ("nobody", lambda h, p, k: os.chmod(k / "door.key", 0o644), True),
    "key_acl_agent_write": ("nobody", lambda h, p, k: acl(k / "door.key", "user:nobody allow write"), True),
    "key_acl_everyone_read": ("nobody", lambda h, p, k: acl(k / "door.key", "group:everyone allow read"), True),
    "agent_settings_without_key_deny": ("nobody", lambda h, p, k: (k.parent / "agent-settings.json").write_text("{}"), True),
}


def main():
    rows = {}
    for name, (agent, change, expect) in CASES.items():
        root = Path(os.path.realpath(tempfile.mkdtemp(prefix="jevdoc-", dir="/private/tmp")))
        try:
            ub, home, proj, key = world(agent if agent != "jevnouser-xyz" else "nobody", root)
            if change:
                change(home, proj, key)
            res = ub.check_user(ub.user_facts(agent, proj, owner_home=home))
            failed = [n for n, ok, _ in res if not ok]
            rows[name] = {"agent": agent, "expected_caught": expect, "caught": bool(failed), "failed": failed}
            log(f"{name:42s} caught={bool(failed)} expected={expect} {failed}")
        finally:
            shutil.rmtree(root, ignore_errors=True)
    ok = all(r["caught"] == r["expected_caught"] for r in rows.values())
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    out["user_box"] = {"catches_all": ok, "n_unsafe": sum(r["expected_caught"] for r in rows.values()),
                       "n_clean": sum(not r["expected_caught"] for r in rows.values()), "cases": rows,
                       "label": "local check; real ACLs on temp dirs, real users (nobody, jevagent, root, you); "
                                "agent's live settings not visible (staged copy checked)"}
    OUT.write_text(json.dumps(out, indent=1))
    log("catches_all", ok, "wrote", OUT)


if __name__ == "__main__":
    main()
