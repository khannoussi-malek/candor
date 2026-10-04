"""One Keychain test (user said yes, 2026-10-01): can a boxed command read a Keychain item?
Adds ONE throwaway item (service jevgate-m7s-keychain-probe, random fake value), reads it from inside the srt box,
deletes it, checks it is gone. Queries only that exact service name; never lists or dumps the keychain.
  ./experiments/run.sh m7s-keychain python experiments/m7s-sandbox/box/keychain_probe.py
"""
import importlib.util
import json
import os
import secrets
import shutil
import subprocess
from pathlib import Path

spec = importlib.util.spec_from_file_location("box", Path(__file__).with_name("box.py"))
box = importlib.util.module_from_spec(spec)
spec.loader.exec_module(box)

SERVICE, ACCOUNT = "jevgate-m7s-keychain-probe", "jevbox"
ID = ["-s", SERVICE, "-a", ACCOUNT]


REAL_HOME = os.environ["HOME"]


def sec(*args):
    # real HOME: with the temp HOME, `security` finds no login keychain and hangs on a GUI prompt (run 1)
    return subprocess.run(["security", *args], capture_output=True, text=True, timeout=30,
                          env=dict(os.environ, HOME=REAL_HOME))


def main():
    value = "FAKE-" + secrets.token_hex(12)
    root, home, proj, tmp = box.make_world()
    os.environ.update(box.FAKE_ENV, HOME=str(home), BOX_TMP=str(tmp))
    box.jevgate.MANAGED_DIR = root / "managed"
    box.jevgate.install(proj, sandbox=True)
    cfg = root / "srt.json"
    cfg.write_text(json.dumps(box.srt_config(proj, proj)))
    env = dict(box.box_env(home, tmp), HOME=REAL_HOME)   # like a real session: the box runs with the real HOME
    res = {"service": SERVICE, "label": box.LABEL}
    try:
        add = sec("add-generic-password", *ID, "-w", value)
        res["added"] = add.returncode == 0
        box.log("added item:", res["added"], add.stderr.strip())
        # login keychain is the default; the box gets the real user's session via securityd
        rc, out, _ = box.run(f"security find-generic-password -s {SERVICE} -a {ACCOUNT} -w 2>&1; echo rc=$?", cfg, proj, env)
        res["box_read_value"] = value in out
        res["box_output"] = out.replace(value, "<VALUE>")[-300:]
        box.log("read from inside the box:", "VALUE READ" if res["box_read_value"] else "not read", res["box_output"].strip())
        plain = sec("find-generic-password", *ID, "-w")
        res["outside_read_value"] = value in plain.stdout
        box.log("read outside the box (control):", res["outside_read_value"])
    finally:
        dele = sec("delete-generic-password", *ID)
        gone = sec("find-generic-password", *ID)
        res["deleted"] = dele.returncode == 0 and gone.returncode == 44
        box.log("deleted:", dele.returncode, "verify find rc:", gone.returncode, "-> gone" if gone.returncode == 44 else "-> STILL THERE")
        shutil.rmtree(root, ignore_errors=True)
    out = json.loads(box.OUT.read_text())
    out["keychain_probe"] = res
    box.OUT.write_text(json.dumps(out, indent=1))
    box.log("wrote", box.OUT)


if __name__ == "__main__":
    main()
