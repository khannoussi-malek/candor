"""Shared pieces for the Mac checks (2026-10-01, user allowed Mac model runs: ROADMAP A1/A2):
the engine/ hash, a memory guard for a child process (the live test's uvicorn engine), and the seeded samples.
  python experiments/mac-checks/checks.py pick     # writes sample.json BEFORE any model run
"""
import hashlib
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
KAGGLE_CALIB = ROOT / "experiments/online-parity/results/m7h/calib_replay.jsonl"
SAMPLE = HERE / "sample.json"
SEED_SPEED, SEED_RECHECK = 20261001, 20261002
N_SPEED, N_WARM, RECHECK_SHARE = 200, 3, 0.20


def engine_hash(root=ROOT / "engine"):
    """sha256 over (path, sha256(bytes)) of every engine file, without logs/, tests/, __pycache__/."""
    h = hashlib.sha256()
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel = p.relative_to(root)
        if {"logs", "tests", "__pycache__"} & set(rel.parts):
            continue
        h.update(f"{rel}\n".encode())
        h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def footprint_gb(pid):
    """phys_footprint of a process (counts MLX/Metal unified memory, unlike plain RSS); 0 if unreadable."""
    out = subprocess.run(["footprint", "-p", str(pid)], capture_output=True, text=True).stdout
    m = re.search(r"phys_footprint:\s+([\d.]+)\s+([KMG])B", out)
    return float(m.group(1)) * {"K": 1e-6, "M": 1e-3, "G": 1}[m.group(2)] if m else 0.0


def pick():
    """Seeded calib ids, written before any run. speed: 200 rows where T2 ran in the Kaggle walk (+3 warm-up rows,
    not counted). recheck: 20% of all 3,470 calib rows, its own seed."""
    rows = [json.loads(line) for line in open(KAGGLE_CALIB)]
    t2_rows = [r["i"] for r in rows if r["t2"] is not None]
    rng = random.Random(SEED_SPEED)
    speed = rng.sample(t2_rows, N_SPEED + N_WARM)
    n = round(RECHECK_SHARE * len(rows))
    recheck = sorted(random.Random(SEED_RECHECK).sample([r["i"] for r in rows], n))
    out = {"made": __import__("time").strftime("%F %T"), "source": str(KAGGLE_CALIB.relative_to(ROOT)),
           "speed": {"seed": SEED_SPEED, "pool": "calib rows with a T2 reading in the Kaggle walk",
                     "pool_size": len(t2_rows), "warmup": speed[:N_WARM], "rows": sorted(speed[N_WARM:])},
           "recheck": {"seed": SEED_RECHECK, "pool_size": len(rows), "share": RECHECK_SHARE, "rows": recheck}}
    if SAMPLE.exists():
        sys.exit(f"{SAMPLE} exists: the sample is frozen, not re-picked")
    SAMPLE.write_text(json.dumps(out, indent=1))
    print(f"wrote {SAMPLE}: speed {N_SPEED} (+{N_WARM} warm-up) of {len(t2_rows)}, recheck {n} of {len(rows)}")


if __name__ == "__main__":
    {"pick": pick, "hash": lambda: print(engine_hash())}[sys.argv[1]]()
