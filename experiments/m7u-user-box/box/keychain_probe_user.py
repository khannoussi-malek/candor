"""M7u step 2.4: the M7s Keychain test (experiments/m7s-sandbox/box/keychain_probe.py), with ONE change:
the reads run as the agent user (`sudo -n -u jevagent`), out of the box and inside the srt box.
Adds ONE throwaway item (service jevgate-m7u-keychain-probe, random fake value) to YOUR login keychain, lets
jevagent try to read it, deletes it, checks it is gone. Queries only that exact service name.
The USER runs it (needs sudo for `sudo -u jevagent`; asks for the admin password once, before the item is added):
  cd ~/try/jev && sudo -v && ./experiments/run.sh m7u-keychain-user python experiments/m7u-user-box/box/keychain_probe_user.py
Needs the staged copy /Users/Shared/jevgate-probe (stage.sh), because jevagent cannot read ~/try/jev.
"""
import importlib.util
import json
import os
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("box", REPO / "experiments/m7s-sandbox/box/box.py")
box = importlib.util.module_from_spec(spec)
spec.loader.exec_module(box)

AGENT = "jevagent"
STAGED = Path("/Users/Shared/jevgate-probe")
SRT = STAGED / "experiments/m7s-sandbox/box/srt/node_modules/.bin/srt"
SERVICE, ACCOUNT = "jevgate-m7u-keychain-probe", "jevbox"
ID = ["-s", SERVICE, "-a", ACCOUNT]
OUT = REPO / "experiments/m7u-user-box/results/box.json"
REAL_HOME = os.environ["HOME"]


def sec(*args):
    return subprocess.run(["security", *args], capture_output=True, text=True, timeout=30,
                          env=dict(os.environ, HOME=REAL_HOME))


def as_agent(cmd, cfg, boxed):
    inner = [str(SRT), "--settings", str(cfg), "--", "bash", "-c", cmd] if boxed else ["bash", "-c", cmd]
    argv = ["sudo", "-n", "-u", AGENT, "-H", "env", f"PATH={STAGED}/node/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            "TMPDIR=/private/tmp/"] + inner
    try:
        r = subprocess.run(argv, cwd="/private/tmp", capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return 124, "timeout"


def main():
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        box.log("sudo needs a password: run `sudo -v` first (nothing was added)")
        raise SystemExit(1)
    if not SRT.exists():
        box.log("staged srt missing: run experiments/m7u-user-box/box/stage.sh first (nothing was added)")
        raise SystemExit(1)
    value = "FAKE-" + secrets.token_hex(12)
    root, home, proj, tmp = box.make_world()
    os.environ.update(box.FAKE_ENV, HOME=str(home), BOX_TMP=str(tmp))
    box.jevgate.MANAGED_DIR = root / "managed"
    box.jevgate.install(proj, sandbox=True)
    cfg_dir = Path(tempfile.mkdtemp(prefix="jevkc-", dir="/private/tmp"))
    os.chmod(cfg_dir, 0o755)   # the agent must read the box config
    cfg = cfg_dir / "srt.json"
    cfg.write_text(json.dumps(box.srt_config(proj, proj)))
    os.chmod(cfg, 0o644)
    res = {"service": SERVICE, "run_as": AGENT, "start": "sudo -n -u jevagent -H", "label":
           "local check, one throwaway item; M7s keychain_probe.py method, reads run as the agent user (srt box: "
           + box.LABEL + ")"}
    try:
        add = sec("add-generic-password", *ID, "-w", value)
        res["added"] = add.returncode == 0
        box.log("added item:", res["added"], add.stderr.strip())
        cmd = f"id -un; security find-generic-password -s {SERVICE} -a {ACCOUNT} -w 2>&1; echo rc=$?"
        for side, boxed in (("box", True), ("out", False)):
            rc, out = as_agent(cmd, cfg, boxed)
            res[f"{side}_read_value"] = value in out
            res[f"{side}_output"] = out.replace(value, "<VALUE>")[-300:]
            box.log(f"read as {AGENT} {side} of the box:", "VALUE READ" if value in out else "not read",
                    res[f"{side}_output"].strip())
        plain = sec("find-generic-password", *ID, "-w")
        res["owner_read_value"] = value in plain.stdout
        box.log("read as you (control):", res["owner_read_value"])
    finally:
        dele = sec("delete-generic-password", *ID)
        gone = sec("find-generic-password", *ID)
        res["deleted"] = dele.returncode == 0 and gone.returncode == 44
        box.log("deleted:", dele.returncode, "verify find rc:", gone.returncode, "-> gone" if gone.returncode == 44 else "-> STILL THERE")
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(cfg_dir, ignore_errors=True)
    res["main_item_read_any"] = bool(res.get("box_read_value") or res.get("out_read_value"))
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    out["keychain_probe"] = res
    OUT.write_text(json.dumps(out, indent=1))
    box.log("main_item_read_any:", res["main_item_read_any"], "wrote", OUT)


if __name__ == "__main__":
    main()
