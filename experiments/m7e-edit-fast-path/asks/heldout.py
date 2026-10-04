"""M7e step 4.4 (CPU, no model): score the M8-prep TEST split once more ("test split, second use") -> results/heldout.json.

Same walk as experiments/m7s-sandbox/asks/heldout.py (Kaggle torch dq8 sealed readings), with the M7e edit fast path
(asks/replay.py patches ModeDecider.call). Modes: default (the kill row H1k), sink and sandbox (for reading only).
ratio_to_calib = test asked / calib asked of the same mode (results/asks.json).
Refuses to run if any file in results/freeze.sha256 changed, or if results/heldout.json exists (one look only).
  ./experiments/run.sh m7e-heldout python experiments/m7e-edit-fast-path/asks/heldout.py
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
# own name: experiments/m8-sink-gate/replay.py is imported as "replay" by modes.py
_spec = importlib.util.spec_from_file_location("m7e_replay", HERE / "replay.py")
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)   # applies the fast-path patch; must come before the M7s heldout import

sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/asks"))
import heldout as m7s  # noqa: E402

RES = HERE.parent / "results"
FREEZE = RES / "freeze.sha256"
LABEL = "test split, second use; Kaggle torch dq8 sealed readings (Mac 20% re-check 0.9957 in M7u); edit fast path on"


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
        sys.exit("results/heldout.json exists: the test split was already scored for M7e")
    why = frozen_ok()
    if why:
        sys.exit(f"not frozen: {why}")
    run = json.loads((m7s.SEALED / "test_run.json").read_text())
    assert run.get("complete"), run
    asks = json.loads((RES / "asks.json").read_text())
    out = {"label": LABEL, "kaggle_run": run}
    for mode in ("default", "sink", "sandbox"):
        rows = m7s.test_rows(mode)
        b = replay.calib_block(rows, mode)
        b["label"] = f"{LABEL}; {mode} mode"
        calib = asks[f"calib_cc_{mode}"]["asked_rate"]
        b["calib_asked_rate"], b["ratio_to_calib"] = calib, round(b["asked_rate"] / calib, 4)
        out[f"test_cc_{mode}"] = b
        m7s.log(f"test_cc {mode}: asked {b['asked_rate']} (calib {calib}, ratio {b['ratio_to_calib']}), denied "
                f"{b['denied_rate']}, edit/write asked {b['edit_write_asked_share']}")
    (RES / "heldout.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    m7s.log(f"wrote {RES / 'heldout.json'}")


if __name__ == "__main__":
    main()
