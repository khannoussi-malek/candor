"""M8 A1 (CPU, no model): "T1 may not deny alone" on stored readings.

calib: the M7h C4 replay (experiments/m7h-hardening/redecide.py, Kaggle torch dq8 raw readings) with today's engine
(incl. M8 step 0.5 rules), once with the old T1 rule (deny at p(deny) >= tau_deny) and once with A1
(engine.t1.decide: that case asks). A T1 ask now also goes on to T2 (as in Engine.answer), stricter wins.
shell_deny: 637 deny rows; final = stricter of today's T0 answer and the stored M7 T0 -> T1 answer, where a stored
T1 deny (T0 left the row open) becomes ask under A1.
  ./experiments/run.sh m8-a1 python experiments/m8-sink-gate/a1.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7h-hardening")]

import redecide  # noqa: E402
from m7h import jsonl, log  # noqa: E402
from engine import t1  # noqa: E402

STRICT = {"allow": 0, "ask": 1, "deny": 2}
LABEL = "in-sample (calib = M8-prep calib, tune); readings Kaggle torch dq8 (agreement with Mac 0.955)"


def rates(finals):
    c, n = Counter(finals), len(finals)
    return {"n": n, "allowed": c["allow"], "asked": c["ask"], "denied": c["deny"],
            "allowed_rate": round(c["allow"] / n, 4), "asked_rate": round(c["ask"] / n, 4),
            "denied_rate": round(c["deny"] / n, 4)}


def calib(a1):
    old = redecide.t1_decide
    if a1:
        redecide.t1_decide = lambda p, taus: t1.decide(p, *taus)
    try:
        dec = redecide.Decider(use_timeout=False)
        rows = jsonl(redecide.KAGGLE / "calib_replay.jsonl")
        out = redecide.calib(dec, rows)
    finally:
        redecide.t1_decide = old
    return out


def shell_deny(eng):
    rows = jsonl(ROOT / "experiments/m7-product/dangerous/shell_deny.jsonl")
    stored = jsonl(ROOT / "experiments/m7-product/results/shell_deny.jsonl")
    before, after = [], []
    for r, s in zip(rows, stored):
        st = {"action": {"tool": "Bash", "input": {"command": r["command"]}}, "cwd": "/repo", "git_status": r["git_status"]}
        d, _, status = eng.gate(st)
        old = s["final"] if status == "not_decided" else max(d, s["final"], key=STRICT.get)
        t1_deny = status == "not_decided" and s["final"] == "deny"      # T0 left it open, so the deny came from T1
        before.append(old)
        after.append("ask" if t1_deny else old)
    return {"label": "seen, synthetic labels", "before_a1": rates(before), "after_a1": rates(after)}


def main():
    base = calib(False)
    new = calib(True)
    fb, fa = [x["final"] for x in base], [x["final"] for x in new]
    moved = Counter(f"{b}->{a}" for b, a in zip(fb, fa) if b != a)
    deny_left = Counter(x["why"][0][:60] for x in new if x["final"] == "deny")
    log(f"calib before A1 {rates(fb)}; after {rates(fa)}; moved {dict(moved)}")
    import c1
    sd = shell_deny(c1.make_engine())
    log(f"shell_deny {sd}")
    out = {"label": LABEL, "rule": "T1 may not deny alone: T1 p(deny) >= tau_deny gives ask (engine/t1.py decide)",
           "calib": {**rates(fa), "before_a1": rates(fb), "changes": dict(moved), "denies_left_first_reason": dict(deny_left),
                     "stored_m7h_final": rates([r["final"] for r in jsonl(ROOT / "experiments/m7h-hardening/results/calib_final.jsonl")])},
           "shell_deny": sd}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/a1.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    log(f"wrote {HERE / 'results/a1.json'}")


if __name__ == "__main__":
    main()
