"""M9a A5: timed fresh install in a new temp HOME: setup -> serve -> install claude-code -> doctor -> first answer.

Disk rule: a full fresh download of both models (6.17 GB) needs >= MIN_FREE_GB free, else --force.
(An earlier --clone-4b option, an APFS clone of the 4B, was removed: huggingface_hub downloaded the 4B again anyway,
2026-10-01 run; install.json was corrected by hand from the step times.)

Run (Mac window 2, after the soak; the engine is a model process):
  JEV_MODEL_RUN=1 experiments/run.sh m9a-install python experiments/m9a-product/install_time.py [--force]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOOR = ROOT / "doors" / "claude_code"
sys.path.insert(0, str(DOOR))
import engine_ctl  # noqa: E402

OUT = Path(__file__).parent / "results" / "install.json"
PORT = 8767   # 8765 = shadow, 8766 = soak
MIN_FREE_GB = 6.17 + 8.0
REAL_HUB = Path.home() / ".cache" / "huggingface" / "hub"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def free_gb(path):
    return shutil.disk_usage(path).free / 1e9


def step(name, cmd, env, steps):
    log(f"$ {' '.join(map(str, cmd))}")
    t = time.monotonic()
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=ROOT)
    secs = time.monotonic() - t
    for line in (r.stdout + r.stderr).strip().splitlines()[-8:]:
        log(f"  {line}")
    steps.append({"step": name, "cmd": " ".join(map(str, cmd[1:])), "exit": r.returncode, "seconds": round(secs, 1)})
    log(f"  -> exit {r.returncode}, {secs:.1f} s")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="start even with less free disk than MIN_FREE_GB")
    a = ap.parse_args()
    free = free_gb(tempfile.gettempdir())
    log(f"free disk {free:.1f} GB (full download needs >= {MIN_FREE_GB:.1f})")
    if not a.force and free < MIN_FREE_GB:
        log("NOT started: not enough free disk for a full fresh download; free space or use --force")
        return 2
    home = Path(tempfile.mkdtemp(prefix="jev-fresh-home-"))
    proj = home / "proj"
    proj.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith(("JEVGATE_", "HF_"))}
    env.update({"HOME": str(home), "JEVGATE_URL": f"http://127.0.0.1:{PORT}"})
    py, jg = sys.executable, str(DOOR / "jevgate.py")
    steps = []
    try:
        t0 = time.monotonic()
        step("setup", [py, jg, "setup"], env, steps)
        step("serve", [py, jg, "serve", "--port", str(PORT), "--sandbox"], env, steps)
        step("install", [py, jg, "install", "claude-code", "--sandbox", "--project", str(proj)], env, steps)
        doc = step("doctor", [py, jg, "doctor", "--project", str(proj)], env, steps)
        hook = {"session_id": "fresh", "transcript_path": "/dev/null", "cwd": str(proj), "permission_mode": "default",
                "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"},
                "tool_use_id": "t"}
        t = time.monotonic()
        g = subprocess.run([str(DOOR / "gate.sh")], input=json.dumps(hook), env={**env, "CLAUDE_PROJECT_DIR": str(proj)},
                           capture_output=True, text=True)
        steps.append({"step": "first answer (gate.sh, Bash ls)", "exit": g.returncode,
                      "seconds": round(time.monotonic() - t, 2), "answer": g.stdout.strip()[:300] or g.stderr.strip()[:300]})
        total_measured = time.monotonic() - t0
        log(f"first answer: exit {g.returncode} {g.stdout.strip()[:200]}")
    finally:
        r = subprocess.run([py, jg, "stop"], env=env, capture_output=True, text=True)
        log(f"stop: {r.stdout.strip()}")
        shutil.rmtree(home, ignore_errors=True)
        log(f"removed {home}")
    res = {
        "total_min": round(total_measured / 60, 2),
        "download_min": round(steps[0]["seconds"] / 60, 2),
        "commands": 4, "command_list": ["jevgate setup", "jevgate serve", "jevgate install claude-code --sandbox",
                                         "jevgate doctor"],
        "first_answer_ok": g.returncode == 0 and '"permissionDecision"' in g.stdout,
        "doctor_ok": doc.returncode == 0,
        "steps": steps, "free_disk_gb_at_start": round(free, 1),
        "label": "1 Mac, 1 network; all measured",
        "not_timed": "repo clone and Python venv (`uv`/pip) are not part of this run",
    }
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    log(f"RESULT total {res['total_min']} min (download {res['download_min']}), commands 4, "
        f"first answer ok {res['first_answer_ok']}, doctor ok {res['doctor_ok']} -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
