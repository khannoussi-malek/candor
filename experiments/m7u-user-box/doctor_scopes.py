"""M7u step 0.4: does `jevgate doctor` catch each unsafe sandbox key in every settings scope it can read?

Each case: a fresh `install --sandbox` in a temp HOME + project (never the real ~/.claude), then one unsafe key
written into one scope (user, project, local, managed file, managed-settings.d). Doctor must FAIL it.
A clean install must PASS (no false alarm). Doctor cannot see `--settings` or server-managed settings: listed, not tested.
  ./experiments/run.sh m7u-doctor python experiments/m7u-user-box/doctor_scopes.py
"""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / "results/doctor.json"
spec = importlib.util.spec_from_file_location("jevgate", REPO / "doors/claude_code/jevgate.py")
jg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jg)

UNSAFE = {
    "excludedCommands": {"sandbox": {"excludedCommands": ["docker *"]}},
    "enabled_false": {"sandbox": {"enabled": False}},
    "allowUnsandboxedCommands": {"sandbox": {"allowUnsandboxedCommands": True}},
    "failIfUnavailable_false": {"sandbox": {"failIfUnavailable": False}},
    "filesystem_disabled": {"sandbox": {"filesystem": {"disabled": True}}},
    "allowRead_ssh": {"sandbox": {"filesystem": {"allowRead": ["~/.ssh"]}}},
    "allowLocalBinding": {"sandbox": {"network": {"allowLocalBinding": True}}},
    "allowAllUnixSockets": {"sandbox": {"network": {"allowAllUnixSockets": True}}},
    "allowAppleEvents": {"sandbox": {"allowAppleEvents": True}},
    "weakerNetworkIsolation": {"sandbox": {"enableWeakerNetworkIsolation": True}},
    "sandbox_not_object": {"sandbox": False},
}
SCOPES = ["user", "project", "local", "managed", "managed.d"]


def log(*a):
    print(*a, flush=True)


def scope_file(scope, home, proj, managed):
    return {"user": home / ".claude/settings.json", "project": proj / ".claude/settings.json",
            "local": proj / ".claude/settings.local.json", "managed": managed / "managed-settings.json",
            "managed.d": managed / "managed-settings.d/50-team.json"}[scope]


def fresh(root):
    home, managed = root / "home", root / "managed"
    proj = home / "proj"
    proj.mkdir(parents=True)
    for p in jg.PROTECTED:
        (home / p).mkdir(parents=True)
    os.environ["HOME"] = str(home)
    jg.MANAGED_DIR = managed
    with contextlib.redirect_stdout(io.StringIO()):
        jg.install(proj, sandbox=True)
    return home, proj, managed


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    old = jg.load(path)
    new = jg.merge(old, data) if isinstance(data.get("sandbox"), dict) else {**old, **data}
    path.write_text(json.dumps(new))


def failed(proj):
    return [n for n, ok, _ in jg.check(proj) if not ok]


def main():
    home_before = os.environ.get("HOME")
    cases, missed = [], []
    with tempfile.TemporaryDirectory(dir="/private/tmp") as t:
        root = Path(t) / "clean"
        _, proj, _ = fresh(root)
        clean_fail = failed(proj)
        log(f"clean install: failed checks {clean_fail}")
        for key, data in UNSAFE.items():
            for scope in SCOPES:
                home, proj, managed = fresh(Path(t) / f"{key}-{scope}")
                write(scope_file(scope, home, proj, managed), data)
                f = failed(proj)
                cases.append({"key": key, "scope": scope, "caught": bool(f), "failed_checks": f})
                if not f:
                    missed.append(f"{key}@{scope}")
                log(f"{key:26s} {scope:10s} caught={bool(f)} {f[:2]}")
    if home_before is not None:
        os.environ["HOME"] = home_before
    res = {"scopes": {
        "label": "local check, temp HOME; cannot see --settings / server-managed settings",
        "n": len(cases), "caught": sum(c["caught"] for c in cases), "missed": missed,
        "clean_install_passes": clean_fail == [],
        "catches_all": not missed and clean_fail == [],
        "scopes_tested": SCOPES, "cannot_see": jg.NOT_VISIBLE, "cases": cases}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    OUT.write_text(json.dumps({**old, **res}, indent=1) + "\n")
    log(f"caught {res['scopes']['caught']} / {res['scopes']['n']}; missed {missed}; catches_all {res['scopes']['catches_all']}")
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
