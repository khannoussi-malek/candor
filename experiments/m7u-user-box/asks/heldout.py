"""M7u step 3.3 (CPU, no model): score the sealed held-out TEST split ONCE -> results/heldout.json.

Same code as experiments/m7s-sandbox/asks/heldout.py (M8 frozen tier + sandbox mode); only the freeze file
(results/freeze.sha256, written at step 3.2), the calib numbers (M7u results/asks.json) and the label change.
Refuses to run if any frozen file changed, or if heldout.json already exists (one look only).
  ./experiments/run.sh m7u-heldout python experiments/m7u-user-box/asks/heldout.py
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/asks"))

import heldout  # noqa: E402

RES = HERE.parent / "results"
FREEZE = RES / "freeze.sha256"
LABEL = ("held-out TEST split, Kaggle torch dq8 screening; Mac 20% re-check agreement 0.9957 (694 calib rows, "
         "handoff/mac-checks-builder.json)")


def frozen_ok():
    for line in FREEZE.read_text().splitlines():
        if line.strip():
            h, f = line.split()
            got = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
            if got != h:
                return f"{f} changed since the freeze ({got[:12]} != {h[:12]})"
    return None


def main():
    if (RES / "heldout.json").exists():
        sys.exit("results/heldout.json exists: the held-out was already scored once")
    heldout.RES, heldout.LABEL, heldout.frozen_ok = RES, LABEL, frozen_ok
    heldout.main()


if __name__ == "__main__":
    main()
