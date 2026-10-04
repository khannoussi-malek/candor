"""M9e A4 clean run: follow docs/TRY_IT.md verbatim (its ```bash blocks, in order, one shell) in a fresh temp HOME
-> results/tryit.json (failed commands, minutes). Models: HF_HOME points at the existing cache, so `setup` checks
and stamps but does not download (the base install was timed in M9a: 9.4 min; not re-timed here).
Big model run (engine 4B + 0.8B, ~8.4 GB; with the shadow engine ~12 GB):
  JEV_MODEL_RUN=1 experiments/run.sh m9e-a4-tryit .venv/bin/python experiments/m9e-product/tryit.py
Memory guard (every 2 s): stop on pressure level 4, or used swap > 4 GB above the lowest value seen.
"""
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PORT = "8766"   # 8765 = the shadow engine
PREFIX = ("set -o pipefail -o errtrace\nfails=0; ran=0\n"
          "trap 'fails=$((fails+1)); echo \"TRYIT FAILED: $BASH_COMMAND\" >&2' ERR\n")


def log(msg):
    print(f"[{time.strftime('%T')}] {msg}", flush=True)


def sysctl(k):
    return subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout.strip()


def swap_mb():
    return float(re.search(r"used = ([\d.]+)M", sysctl("vm.swapusage")).group(1))


def blocks(md):
    return re.findall(r"```bash\n(.*?)```", md, re.S)


def main():
    bs = blocks((ROOT / "docs/TRY_IT.md").read_text())
    script = PREFIX + "\n".join(bs) + '\necho "TRYIT_FAILS=$fails"\n'
    with tempfile.TemporaryDirectory(prefix="tryit-home-") as home:
        env = {"PATH": os.environ["PATH"], "HOME": home, "JEV": str(ROOT), "JEVGATE_PORT": PORT,
               "HF_HOME": str(Path.home() / ".cache/huggingface"), "TERM": "dumb", "LANG": "en_US.UTF-8"}
        log(f"{len(bs)} bash blocks from docs/TRY_IT.md; HOME={home}; port {PORT}")
        t0, low, peak_swap, stopped = time.monotonic(), swap_mb(), 0.0, None
        p = subprocess.Popen(["bash", "-c", script], env=env, cwd=home, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1)
        os.set_blocking(p.stdout.fileno(), False)
        out = []
        while p.poll() is None:
            for line in iter(p.stdout.readline, ""):
                out.append(line)
                print("  | " + line, end="", flush=True)
            s, lvl = swap_mb(), sysctl("kern.memorystatus_vm_pressure_level")
            low, peak_swap = min(low, s), max(peak_swap, s)
            if lvl == "4" or s - low > 4096:
                stopped = f"memory guard: pressure {lvl}, swap {s:.0f} MB (low {low:.0f})"
                log(stopped + "; other jobs: " + subprocess.run(["pgrep", "-fl", "experiments/"], capture_output=True,
                                                                  text=True).stdout.replace("\n", "; "))
                p.kill()
                break
            time.sleep(2)
        p.wait()
        os.set_blocking(p.stdout.fileno(), True)
        rest = p.stdout.read() or ""
        out.append(rest)
        print("".join("  | " + x + "\n" for x in rest.splitlines()), end="", flush=True)
        minutes = (time.monotonic() - t0) / 60
        subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "doors/claude_code/jevgate.py"), "stop"], env=env)
    text = "".join(out)
    m = re.search(r"TRYIT_FAILS=(\d+)", text)
    fails = int(m.group(1)) if m else None
    res = {"failed_commands": fails if not stopped else None, "minutes": round(minutes, 2), "stopped": stopped,
           "failed_lines": re.findall(r"TRYIT FAILED: (.*)", text),
           "gate_lines": [x for x in text.splitlines() if re.match(r"jevgate (allow|ask|deny):", x)],
           "swap_mb": {"low": low, "peak": peak_swap},
           "label": "clean run, fresh temp HOME, models already in the HF cache (download not re-timed: M9a 9.4 min)"}
    (HERE / "results" / "tryit.json").write_text(json.dumps(res, indent=1) + "\n")
    log(f"failed commands {res['failed_commands']}, {res['minutes']} min, stopped: {stopped}")


if __name__ == "__main__":
    main()
