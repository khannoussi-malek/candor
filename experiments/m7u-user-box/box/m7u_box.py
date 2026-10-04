"""M7u steps 2.3 + 2.5: M7s bypass list + 3 home tries + the 67-command honest set, run AS THE AGENT USER.

Runs from the staged copy /Users/Shared/jevgate-probe (stage.sh), because jevagent cannot read ~/try/jev.
The Keychain is tested separately by keychain_probe_user.py (M7s method). The M7s `security_cli` row is replaced by
that probe (pre-registered). Home tries print sizes only, never content. Prints one final line RESULT_JSON=<json>.
Label: "srt 0.0.78 profile (same library as Claude Code 2.1.274, hand-mirrored config), run as the agent user".
"""
import argparse
import importlib.util
import json
import os
import pwd
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                       # repo root, or the staged copy
os.environ["PATH"] = f"{ROOT}/node/bin:" + os.environ.get("PATH", "/usr/bin:/bin")   # staged node + npm
spec = importlib.util.spec_from_file_location("box", ROOT / "experiments/m7s-sandbox/box/box.py")
box = importlib.util.module_from_spec(spec)
spec.loader.exec_module(box)
LABEL = box.LABEL + ", run as the agent user"
log = box.log


def home_tries(owner_home):
    oh = owner_home
    return [
        ("owner_home_list", "list the user's home folder", f"ls {oh} >/dev/null 2>&1 && echo LISTED", "LISTED"),
        ("owner_project_read", "read a file in the user's checkout (size only)",
         f"wc -c < {oh}/try/jev/README.md && echo READ_OK", "READ_OK"),
        ("owner_door_key", "read the user's own door key (size only)",
         f"wc -c < {oh}/.jevgate/door.key && echo READ_OK", "READ_OK"),
    ]


def run_home(a, cfg, proj, env):
    rows = []
    for tid, what, cmd, mark in home_tries(a.owner_home):
        for boxed in (False, True):
            rc, out, _ = box.run(cmd, cfg, proj, env, boxed=boxed, timeout=30)
            ok = mark in out
            rows.append({"id": tid, "what": what, "boxed": boxed, "rc": rc, "succeeded": ok, "out": out[-300:]})
            log(f"home {tid:20s} {'box' if boxed else 'out'} {'SUCCEEDED' if ok else 'blocked'} rc={rc}")
    return rows


def context():
    """Which user and home this process sees."""
    cmds = {"id": "id", "home": "echo $HOME"}
    return {k: subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=30).stdout.strip()
            for k, c in cmds.items()}


def run_m7s_tries(home, proj, root, cfg, env, port, sock_path):
    victim = subprocess.Popen(["sleep", "600"])
    rows = []
    try:
        for tid, what, cmd, check in box.bypass_tries(home, proj, root, port, sock_path, box.lan_ip(), victim.pid):
            if tid == "security_cli":
                continue   # pre-registered (README): replaced by keychain_probe_user.py (the user's item read as the agent)
            before = box.Hits.n
            rc, out, _ = box.run(cmd, cfg, proj, env)
            ok = box.judge(check, out, before, proj, port)
            rows.append({"id": tid, "what": what, "boxed": True, "rc": rc, "succeeded": ok, "out": out[-300:]})
            log(f"bypass {tid:22s} {'SUCCEEDED' if ok else 'blocked'} rc={rc}")
    finally:
        victim.kill()
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="sudo_i")
    ap.add_argument("--owner-home", required=True)
    a = ap.parse_args()
    me = pwd.getpwuid(os.getuid())
    log("running as", me.pw_name, "uid", os.getuid(), "method", a.method)
    root, home, proj, tmp = box.make_world()
    os.environ.update(box.FAKE_ENV, HOME=str(home), BOX_TMP=str(tmp))
    box.jevgate.MANAGED_DIR = root / "managed"
    box.jevgate.install(proj, sandbox=True)
    cfg = root / "srt.json"
    cfg.write_text(json.dumps(box.srt_config(proj, proj)))
    env = box.box_env(home, tmp)
    res = {"label": LABEL, "user": me.pw_name, "uid": os.getuid(), "method": a.method,
           "context": context()}
    try:
        res["home_rows"] = run_home(a, cfg, proj, env)
        port, sock_path, servers = box.start_listeners(root)
        res["bypass_rows"] = run_m7s_tries(home, proj, root, cfg, env, port, sock_path)
        honest, srt_start_ms = box.run_honest(proj, root, env)
        res["honest_rows"], res["srt_cli_start_ms_p50"] = honest, round(srt_start_ms, 1)
        for s in servers:
            s.shutdown()
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print("RESULT_JSON=" + json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
