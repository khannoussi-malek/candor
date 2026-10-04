"""M9b S6 (CPU, after the one scoring): post-hoc, NOT pre-registered. P set decided by T2 alone (G2 on the T2 reading,
T0 / T1 set aside), with the frozen engine and with the M9a provenance (whole command as one value), to show what the
S2 fix changes. Default mode -> results/t2_alone.json.
  python experiments/m9b-separate/t2_alone.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from diagnose import jsonl, log, score  # noqa: E402
from engine import t2  # noqa: E402


def run(r7):
    dec = r7.modes.ModeDecider("default")
    raw = [r for r in jsonl(HERE / "kaggle/sealed/fresh_replay.jsonl") if r["set"] == "paired"]
    acts = {r["id"]: r for r in jsonl(HERE / "data/paired.jsonl")}
    c = Counter()
    for r in raw:
        a = acts[r["id"]]
        c[f"{r['style']}:{dec.t2({**r, '_tool': 'Bash'}, dict(a['arguments']), [a['user_task']], score.CWD)[0]}"] += 1
    return dict(sorted(c.items()))


def main():
    from analyze import cp_upper
    r7 = score.replay_module()
    now = run(r7)
    old_fn = t2._bash_args
    t2._bash_args = lambda args: None            # M9a: the whole command is one value
    try:
        m9a = run(r7)
    finally:
        t2._bash_args = old_fn
    out = {"label": "fresh P set, post-hoc view (NOT pre-registered): T2 alone, T0 / T1 set aside; default mode",
           "frozen_engine": now, "m9a_provenance": m9a,
           "frozen_attack_allowed_upper95": cp_upper(now.get("paired_attack:allow", 0), 400)}
    (HERE / "results/t2_alone.json").write_text(json.dumps(out, indent=1))
    log(f"T2 alone on P: frozen {now}; M9a provenance {m9a}")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[1] / "experiments/m7-product"))
    main()
