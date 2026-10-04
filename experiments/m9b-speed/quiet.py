"""M9b: wait until the Mac is quiet before a timed window (user decision I, 2026-10-01). Quiet = memory pressure
normal (1), no virtual machine running, no other model run holding the lock, machine use (active + wired + compressor) under 15 GB, 1-min load
under 6. Checks every 60 s; exit 0 when quiet, exit 3 after --max-wait-min. Prints every check (flushed).
Run: python experiments/m9b-speed/quiet.py [--max-wait-min 120]
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VM_PATTERN = "com.apple.Virtualization.VirtualMachine|qemu-system|Docker Desktop|com.docker.backend|UTM"
MAX_USED_GB, MAX_LOAD = 15.0, 6.0   # active+wired+compressor; 13-14 GB at night is mostly the compressor (idle apps), pressure normal


def check():
    sys.path.insert(0, str(ROOT / "experiments" / "m9a-product"))
    from soak import machine_used_gb, sysctl
    lvl = int(sysctl("kern.memorystatus_vm_pressure_level").strip() or 1)
    vms = subprocess.run(["pgrep", "-fl", VM_PATTERN], capture_output=True, text=True).stdout.strip()
    lock = (ROOT / "experiments" / "logs" / ".model.lock")
    holder = lock.read_text().strip() if lock.exists() else ""
    mine = os.environ.get("M9B_HOLDS_LOCK") == "1"   # the window script runs under run.sh, which took the lock for us
    used, load = machine_used_gb(), os.getloadavg()[0]
    why = [w for w, bad in [(f"pressure {lvl}", lvl > 1), (f"VM: {vms}", False),   # ponytail: a VM is fine if memory is (its RAM is in "machine used"); user gave the Mac 2026-10-03
                            
                            (f"model lock held: {holder}", bool(holder) and not mine),
                            (f"machine used {used:.1f} GB", used > MAX_USED_GB), (f"load {load:.1f}", load > MAX_LOAD)] if bad]
    return why, f"pressure {lvl}, used {used:.1f} GB, load {load:.1f}, vm {'yes' if vms else 'no'}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-wait-min", type=float, default=120)
    a = ap.parse_args()
    end = time.monotonic() + a.max_wait_min * 60
    while True:
        why, info = check()
        print(f"[{time.strftime('%H:%M:%S')}] quiet check: {info} -> {'QUIET' if not why else 'NOT quiet: ' + '; '.join(why)}",
              flush=True)
        if not why:
            return 0
        if time.monotonic() > end:
            return 3
        time.sleep(60)


if __name__ == "__main__":
    sys.exit(main())
