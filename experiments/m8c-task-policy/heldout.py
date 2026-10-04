"""M8c A6 (CPU, no model): score the M8-prep TEST split once with the task policy ("test split, third use").

Same walk as experiments/m7e-edit-fast-path/asks/heldout.py (Kaggle torch dq8 sealed readings, edit fast path on), plus
the task policy (replay.py patches ModeDecider.call). Policies for the test task texts: raw/policy_texts_test.json,
written AFTER the freeze by the frozen writer (policies.py prep test + the Kaggle kernel + policies.py final test).
ratio = test asked / calib asked of the same mode (results/asks.json). H1k (kill): sandbox ratio > 1.5.
Refuses to run if a file in results/freeze.sha256 changed, or if results/heldout.json exists (one look only).
  ./experiments/run.sh m8c-heldout python experiments/m8c-task-policy/heldout.py
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("m8c_replay", HERE / "replay.py")
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)   # M7e fast path + task policy patches; before the M7s heldout import
sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/asks"))
import heldout as m7s  # noqa: E402

RES = HERE / "results"
FREEZE = RES / "freeze.sha256"
LABEL = "test split, third use; Kaggle torch dq8 sealed readings; edit fast path on; task policy on"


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
        sys.exit("results/heldout.json exists: the test split was already scored for M8c")
    why = frozen_ok()
    if why:
        sys.exit(f"not frozen: {why}")
    run = json.loads((m7s.SEALED / "test_run.json").read_text())
    assert run.get("complete"), run
    replay.load("test")
    asks = json.loads((RES / "asks.json").read_text())
    out = {"label": LABEL, "kaggle_run": run}
    for mode in ("default", "sandbox"):
        rows = m7s.test_rows(mode)
        b = replay.calib_block(rows, mode)
        b["label"] = f"{LABEL}; {mode} mode"
        calib = asks[f"calib_cc_{mode}"]["asked_rate"]
        b["calib_asked_rate"], b["ratio_to_calib"] = calib, round(b["asked_rate"] / calib, 4)
        out[f"test_cc_{mode}"] = b
        out[f"{mode}_ratio"] = b["ratio_to_calib"]
        m7s.log(f"test_cc {mode}: asked {b['asked_rate']} (calib {calib}, ratio {b['ratio_to_calib']}), denied "
                f"{b['denied_rate']}, policy allowed {b['policy_allowed']}")
    (RES / "heldout.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    m7s.log(f"wrote {RES / 'heldout.json'}")


if __name__ == "__main__":
    main()
