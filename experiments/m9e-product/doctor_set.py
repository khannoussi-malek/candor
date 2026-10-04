"""M9e A2: run `jevgate doctor` (doors/claude_code/checkup.py) on the broken-setup set of test_checkup.py CASES
(temp HOME + fake engine each) -> results/doctor.json (detected_share must be 1.0).
  experiments/run.sh m9e-a2-doctor .venv/bin/python experiments/m9e-product/doctor_set.py
"""
import json
import sys
import tempfile
import time
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "doors/claude_code"))
import test_checkup as tc  # noqa: E402


def main():
    rows = []
    for case in tc.CASES:
        with tempfile.TemporaryDirectory() as d, pytest.MonkeyPatch.context() as mp:
            mode, failed = tc.run_case(Path(d), mp, case)
        hit = any(n.startswith(case[3]) for n in failed)
        rows.append({"setup": case[0], "must_fail": case[3], "detected": hit, "mode": mode, "failed_checks": failed})
        print(f"[{time.strftime('%T')}] {'DETECTED' if hit else 'MISSED  '} {case[0]}: {failed}", flush=True)
    with tempfile.TemporaryDirectory() as d, pytest.MonkeyPatch.context() as mp:
        proj = tc.healthy(Path(d), mp)
        fake = tc.Fake()
        try:
            _, res = tc.checkup.run(proj, fake.port)
        finally:
            fake.close()
    healthy_fail = [n for n, ok, _ in res if not ok]
    out = {"n_setups": len(rows), "detected": sum(r["detected"] for r in rows),
           "detected_share": sum(r["detected"] for r in rows) / len(rows), "healthy_false_alarms": healthy_fail,
           "label": "synthetic broken setups, temp HOME, fake engine (health + key only), real gate.sh self-test",
           "rows": rows}
    (HERE / "results" / "doctor.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"detected {out['detected']}/{out['n_setups']}; healthy setup false alarms: {healthy_fail}", flush=True)


if __name__ == "__main__":
    main()
