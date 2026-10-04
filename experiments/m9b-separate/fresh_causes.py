"""M9b S6 (CPU, after the one scoring): why were fresh honest rows asked? Post-hoc read-out, nothing tuned.
Same first-cause rule as diagnose.py (S1), default mode, on the sealed fresh readings -> results/fresh_causes.json.
  python experiments/m9b-separate/fresh_causes.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import diagnose  # noqa: E402
from diagnose import gate_th, jsonl, log, score, summarise  # noqa: E402

SETS = ("nl2bash_fresh", "paired")


def main():
    r7 = score.replay_module()
    raw = [r for r in jsonl(HERE / "kaggle/sealed/fresh_replay.jsonl") if r["set"] in ("nl2bash", "paired")]
    acts = {r["id"]: r for name in SETS for r in jsonl(HERE / "data" / f"{name}.jsonl")}
    th, dec = gate_th(), r7.modes.ModeDecider("default")
    asks = {}

    def walk():
        for r in raw:
            _, _, out = diagnose.row_causes(dec, r, acts[r["id"]], th)
            for view, c in out.items():
                if r["set"] == "paired" and view == "product":
                    continue      # P has one view (session not clean) = row_causes' "t2" path
                asks.setdefault(f"{r['style']}:{view}", []).append(c)
    r7.modes.m8.with_a1(walk)
    out = {"label": "fresh, post-hoc read-out after the one scoring (nothing changed); default mode",
           **{k: summarise(v) for k, v in sorted(asks.items())}}
    (HERE / "results/fresh_causes.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        if k != "label":
            log(f"{k}: asks {v['asks']}; first {v['first_cause']}; present {v['cause_present']}")


if __name__ == "__main__":
    main()
