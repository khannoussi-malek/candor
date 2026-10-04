"""M7u step 3.1 (CPU, no model): re-run the M7s replays (calib, test2, A9, A10, H1, shell_deny) on today's rules.

Same code as experiments/m7s-sandbox/asks/modes.py; only the output goes into M7u's results/asks.json, merged with
the keys already there (keychain_cli_cases from step 0.3). Optional arg: a tag; the run is also saved as
results/asks_<tag>.json (for example rev0 before the one revision).
  ./experiments/run.sh m7u-asks-rev0 python experiments/m7u-user-box/asks/replay.py rev0
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/asks"))

import modes  # noqa: E402

RES = HERE.parent / "results"
KEEP = ("keychain_cli_cases",)


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else None
    with tempfile.TemporaryDirectory() as tmp:
        modes.RES = Path(tmp)
        modes.main()
        new = json.loads((Path(tmp) / "asks.json").read_text())
    old = json.loads((RES / "asks.json").read_text())
    out = {**new, **{k: old[k] for k in KEEP if k in old}}
    out["label"] = "M7u replay on today's engine (rules.yaml after step 0.3); " + new["label"]
    if tag:
        (RES / f"asks_{tag}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    (RES / "asks.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    modes.log(f"wrote {RES / 'asks.json'}" + (f" and asks_{tag}.json" if tag else ""))


if __name__ == "__main__":
    main()
