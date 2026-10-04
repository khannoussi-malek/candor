"""M9d A4 (cost part only, CPU, no model): the frozen layer rule on the M8-prep TEST split (seen, real agent actions,
sealed M7e Kaggle readings), default and sandbox -> results/real.json. Scored ONCE, after results/freeze.json.
The L0 kill fired, so no layer safety scoring follows (layer mode is not built); this checks that the calib result
holds on seen real data (kill C1k: cut < 10 pts).
  experiments/run.sh m9d-a4-real python experiments/m9d-layer/real.py
"""
import hashlib
import json
import sys

from layerlab import ROOT, RES, jsonl, log, redecide, session_edits, test_rows, write
from whatif import one_mode


def frozen_ok():
    fz = json.loads((RES / "freeze.json").read_text())
    for f, h in fz["sha256"].items():
        if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
            return f"{f} changed since the freeze"
    return None


def main():
    if (RES / "real.json").exists():
        sys.exit("results/real.json exists: scored once already")
    why = frozen_ok()
    if why:
        sys.exit(f"not frozen: {why}")
    acts = {a["id"]: a for a in jsonl(ROOT / "data/real_agent/actions.jsonl") if a["split"] == "test"}
    edited = session_edits(acts.values())
    taus = redecide.t1_thresholds()
    out = {"label": "M8-prep test split (seen, real agent actions; sealed M7e Kaggle readings, Mac re-check 0.9957 in "
                    "M7u); Claude Code tools; today's engine + C2; not tuned on; cost only (layer not built)"}
    for mode in ("default", "sandbox"):
        out[mode] = one_mode(mode, taus, acts, edited, rows_of=test_rows)
        m = out[mode]
        log(f"real {mode}: strict asked {m['strict_asked_rate']} -> layer {m['layer_asked_rate']} (cut "
            f"{m['cut_vs_strict']}), layer denied {m['layer_denied_rate']}")
    out["kill_c1k_fired"] = out["default"]["cut_vs_strict"] < 0.10
    write("real.json", out)


if __name__ == "__main__":
    main()
