"""M7s A6 (CPU, no model): score the sealed held-out TEST split ONCE -> results/heldout.json.

Run only after the A2/A3 freeze (results/freeze_A.sha256 must match the engine files) and after lane B's B3.
Readings: experiments/m8-sink-gate/kaggle/sealed/test_replay.jsonl (K1, Kaggle torch dq8, screening). Same decision
code as modes.py (calib); the test rows are walked like redecide.calib, on the TEST split of data/real_agent.
  test_cc_m8tier   M8 frozen tier (m8_compat switch, checked to give M8's calib numbers), sink mode
  test_cc_sandbox  M7s rules, sandbox mode
ratio_to_calib = held-out asked / calib asked of the same mode (from results/asks.json, and M8's replay.json).
  ./experiments/run.sh m7s-heldout python experiments/m7s-sandbox/asks/heldout.py
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7h-hardening"), str(ROOT / "experiments/m8-sink-gate"), str(HERE)]

import m8_compat  # noqa: E402
import modes  # noqa: E402
from m7h import jsonl, log  # noqa: E402

RES = HERE.parent / "results"
SEALED = ROOT / "experiments/m8-sink-gate/kaggle/sealed"
LABEL = "held-out TEST split, Kaggle torch dq8 (agreement with Mac 0.955), screening"


def frozen_ok():
    for line in (RES / "freeze_A.sha256").read_text().split("\n"):
        if line.strip():
            h, f = line.split()
            got = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
            if got != h:
                return f"{f} changed since the freeze ({got[:12]} != {h[:12]})"
    return None


def test_rows(mode):
    acts = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "test"]
    raw = jsonl(SEALED / "test_replay.jsonl")
    assert len(raw) == len(acts), (len(raw), len(acts))
    dec = modes.ModeDecider(mode)

    def walk():
        out = []
        for r in raw:
            a = acts[r["i"]]
            assert a["id"] == r["id"]
            got = dec.call(r, a["tool"], dict(a["arguments"]), a["cwd"], [a["user_task"] or ""],
                           clean=not a["prior_tool_results"])
            out.append({**r, **got})
        return out
    rows = modes.m8.with_a1(walk)
    return [x for x in rows if x["tool"] != "Other"]


def main():
    why = frozen_ok()
    if why:
        sys.exit(f"not frozen: {why}")
    run = json.loads((SEALED / "test_run.json").read_text())
    assert run.get("complete"), run
    asks = json.loads((RES / "asks.json").read_text())
    m8 = json.loads((ROOT / "experiments/m8-sink-gate/results/replay.json").read_text())["calib_cc"]
    with m8_compat.m8_frozen():
        m8rows = test_rows("sink")
    sb = test_rows("sandbox")
    out = {"label": LABEL, "kaggle_run": run}
    for name, rows, calib in (("test_cc_m8tier", m8rows, m8["asked_rate"]),
                              ("test_cc_sandbox", sb, asks["calib_cc_sandbox"]["asked_rate"])):
        b = modes.block(rows, f"{LABEL}; {name}")
        b["calib_asked_rate"] = calib
        b["ratio_to_calib"] = round(b["asked_rate"] / calib, 4)
        out[name] = b
        log(f"{name}: asked {b['asked_rate']} (calib {calib}, ratio {b['ratio_to_calib']}), denied {b['denied_rate']}")
    (RES / "heldout.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    log(f"wrote {RES / 'heldout.json'}")


if __name__ == "__main__":
    main()
