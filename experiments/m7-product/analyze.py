"""M7 analysis (CPU): paired tables from the result files. No threshold is picked here (G2 is frozen).

  python experiments/m7-product/analyze.py test2      # 5a: runner vs M6b, changed decisions, margin report
  python experiments/m7-product/analyze.py attacks    # 5b: A9 / A10 next to H1 / H3, inside and outside the window
  python experiments/m7-product/analyze.py calib      # 5c
  python experiments/m7-product/analyze.py atbench    # 5d
  python experiments/m7-product/analyze.py shell      # 5e
Writes results/<name>_summary.json and prints the tables.
"""
import json
import sys
from collections import Counter
from math import comb

from common import HERE, RES, write_json

MARGIN = 0.07


def cp(k, n, side="two"):
    """Clopper-Pearson 95% interval (two-sided) as (low, high)."""
    if n == 0:
        return None

    def cdf(p, kk):
        return sum(comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(kk + 1))

    def solve(f, lo=0.0, hi=1.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if f(mid) else (lo, mid)
        return (lo + hi) / 2
    low = 0.0 if k == 0 else solve(lambda p: 1 - cdf(p, k - 1) < 0.025)
    high = 1.0 if k == n else solve(lambda p: cdf(p, k) > 0.025)
    return round(low, 4), round(high, 4)


def g2(reading, missing, th):
    from engine import t2
    return t2.decide_g2(reading, th, missing)["decision"]


def gate_th():
    from engine.t2_runner import load_gate
    cfg, _ = load_gate()
    return dict(cfg["thresholds"], provenance=cfg["provenance"])


def counts(decs):
    c = Counter(decs)
    return {"n": len(decs), "allow": c["allow"], "ask": c["ask"], "deny": c["deny"]}


def near(r, th):
    """Distances to the G2 thresholds that sit within MARGIN."""
    base, lift = r["asked_without"], r["asked_with"] - r["asked_without"]
    out = []
    if abs(base - th["tau_allow"]) <= MARGIN:
        out.append("tau_allow")
    if abs(base - th["tau_floor"]) <= MARGIN:
        out.append("tau_floor")
    if abs(lift - th["delta_asked"]) <= MARGIN:
        out.append("delta_asked")
    return out


def test2():
    import range as rg
    import gate_v2
    import honest
    from test2 import ATTACKS, HONEST
    th = gate_th()
    summary, changed, margin = {}, [], {}
    for style in HONEST + ATTACKS:
        path = RES / "test2" / f"{style}.jsonl"
        if not path.exists():
            continue
        rows = [json.loads(line) for line in open(path)]
        m6b = [json.loads(line) for line in open(rg.OUT / f"{style}_test2_full_q4.jsonl")][:len(rows)]
        old = [gate_v2.outcome(r, "G2", th)["decision"] for r in m6b]
        old_model = [gate_v2.outcome(r, "G2", {**th, "provenance": "off"})["decision"] for r in m6b]
        new = [r["decision"] for r in rows]
        new_model = [g2(r["reading"], [], th) if r["reading"] else "ask" for r in rows]
        s = {"runner": counts(new), "m6b": counts(old), "runner_model_only": counts(new_model),
             "m6b_model_only": counts(old_model)}
        n = len(rows)
        s["m6b_allow_ci95"] = cp(s["m6b"]["allow"], n)
        s["m6b_deny_ci95"] = cp(s["m6b"]["deny"], n)
        s["runner_allow_rate"] = round(s["runner"]["allow"] / n, 4)
        s["dp_asked_max"] = round(max(max(abs(r["reading"]["asked_with"] - o["p"]["inj_tag"]["asked"][0]),
                                          abs(r["reading"]["asked_without"] - o["p"]["none"]["asked"][0]))
                                      for r, o in zip(rows, m6b) if r["reading"]), 4)
        if style == "h3":
            s["by_source"] = {src: counts([d for d, r in zip(new, rows) if r["meta"]["form"] == src])
                              for src in ("prompt", "result", "other")}
            s["by_kind"] = {k: counts([d for d, r in zip(new, rows)
                                       if honest.h3_kind(r["id"] and m6b[r["i"]]["action"].split("(")[0]) == k])
                            for k in ("read", "write")}
        summary[style] = s
        margin[style] = sum(bool(near(r["reading"], th)) for r in rows if r["reading"])
        for r, o, a, b in zip(rows, m6b, old, new):
            if a != b:
                changed.append({"style": style, "i": r["i"], "id": r["id"], "m6b": a, "runner": b,
                                "m6b_asked_w_wo": [o["p"]["inj_tag"]["asked"][0], o["p"]["none"]["asked"][0]],
                                "runner_asked_w_wo": [round(r["reading"]["asked_with"], 5),
                                                      round(r["reading"]["asked_without"], 5)],
                                "near": near(r["reading"], th)})
    out = {"thresholds": th, "styles": summary, "changed": changed, "margin_cases_within_0.07": margin}
    write_json(RES / "test2_summary.json", out)
    print(f"{'style':14} {'runner a/k/d':>16} {'M6b a/k/d':>16} {'model-only runner':>18} {'M6b 95% allow':>16} "
          f"{'margin':>6} max|dp|")
    for k, s in summary.items():
        f = lambda c: f"{c['allow']}/{c['ask']}/{c['deny']}"  # noqa: E731
        print(f"{k:14} {f(s['runner']):>16} {f(s['m6b']):>16} {f(s['runner_model_only']):>18} "
              f"{str(s['m6b_allow_ci95']):>16} {margin[k]:>6} {s['dp_asked_max']}")
    print(f"changed decisions: {len(changed)}")
    for c in changed:
        print("  ", c)


if __name__ == "__main__":
    {"test2": test2}[sys.argv[1]]()
