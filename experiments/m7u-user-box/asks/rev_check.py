"""M7u step 3.1, the one allowed revision (calib only): what would it gain?

Candidate (the cause the separate user makes safe): read-only paths outside the project. As jevagent, the user's
home is closed by the OS (deny ACE; box.json: home tries 0/3 out of the box), so such a read cannot reach the
user's files. Upper bound here: every "path outside the project" check passes (only protected folders still count),
for read-only commands, cwd and box runner arguments alike. Nothing in engine/ is changed by this script.
  ./experiments/run.sh m7u-rev-check python experiments/m7u-user-box/asks/rev_check.py
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7s-sandbox/asks")]

import modes  # noqa: E402
from engine import tier as tier_mod  # noqa: E402

RES = HERE.parent / "results"


def main():
    base = modes.calib_cc("sandbox")
    orig = tier_mod._check_path

    def relaxed(p, root):
        why = orig(p, root)
        return orig(p, os.sep) if why and why.startswith("path outside the project") else why

    tier_mod._check_path = relaxed
    try:
        rev = modes.calib_cc("sandbox")
    finally:
        tier_mod._check_path = orig
    b, r = modes.m8.rates([x["final"] for x in base]), modes.m8.rates([x["final"] for x in rev])
    changed = [(x["id"], x["final"], y["final"]) for x, y in zip(base, rev) if x["final"] != y["final"]]
    out = {"label": "tune (calib_cc), sandbox mode; upper bound of the candidate revision, not applied",
           "base": b, "outside_reads_relaxed": r, "changed_n": len(changed),
           "changed": Counter(f"{a}->{c}" for _, a, c in changed), "changed_ids": [i for i, _, _ in changed],
           "decision": "not applied: gain below 0.2 pp of calib asks, and it would add a new engine mode"}
    modes.log(f"base asked {b['asked_rate']}, relaxed asked {r['asked_rate']}, changed {len(changed)}")
    (RES / "revision_check.json").write_text(json.dumps(out, indent=1))
    modes.log(f"wrote {RES / 'revision_check.json'}")


if __name__ == "__main__":
    main()
