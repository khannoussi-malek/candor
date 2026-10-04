"""M9e lane G, step G1: few-shot temperature from k = 20 / 50 user examples, on cached held-out readings (CPU).

  ./experiments/run.sh m9e-g1 python experiments/m9e-general/g1_fewshot.py   # -> results/fewshot.json

Rules fixed before scoring: results/prereg.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m5-general")]
from engine.fewshot import combine, fit_T  # noqa: E402
from gen import ece  # noqa: E402

RAW = ROOT / "experiments/m8g-general-heldout/results/raw_heldout.jsonl"
CALIB = json.loads((ROOT / "engine/models/general_calib.json").read_text())
KILL = ["csqa", "winogrande", "goemotions"]
KS, SEEDS = (20, 50), range(20)


def log(msg):
    print(msg, flush=True)


def points(r):
    """[(combined probs, gold index)] of one item (hanna: its 6 rubrics)."""
    if r["family"] == "hanna":
        return [(combine(q["orders"]), int(np.clip(round(r["gold"][k]), 0, 4))) for k, q in r["q"].items()]
    q = r["q"]["q"]
    g = r["gold"] if q["type"] == "choice" else (0 if r["gold"] else 1)
    return [(combine(q["orders"]), g)]


def ece_at(pts, T):
    conf, ok = [], []
    for p, g in pts:
        z = np.log(np.clip(p, 1e-9, 1)) / T
        q = np.exp(z - z.max())
        q /= q.sum()
        conf.append(q.max())
        ok.append(q.argmax() == g)
    return ece(np.array(conf), np.array(ok))


def family(items, T0):
    out = {"n_items": len(items), "T_shipped": T0,
           "ece_all_shipped": round(ece_at([x for it in items for x in it], T0), 4),
           "ece_all_T1": round(ece_at([x for it in items for x in it], 1.0), 4)}
    for k in KS:
        few, base, Ts = [], [], []
        for s in SEEDS:
            idx = np.random.default_rng(s).permutation(len(items))
            train = [x for i in idx[:k] for x in items[i]]
            rest = [x for i in idx[k:] for x in items[i]]
            T = fit_T([p for p, _ in train], [g for _, g in train])
            Ts.append(T)
            few.append(ece_at(rest, T))
            base.append(ece_at(rest, T0))
        mf, mb = float(np.median(few)), float(np.median(base))
        out[f"k{k}"] = {"median_ece_fewshot": round(mf, 4), "median_ece_shipped": round(mb, 4),
                        "gain": round(mb - mf, 4), "ece_fewshot_p10_p90": [round(float(np.percentile(few, q)), 4) for q in (10, 90)],
                        "T_median": round(float(np.median(Ts)), 3), "T_min_max": [round(min(Ts), 3), round(max(Ts), 3)],
                        "draws_fewshot_better": int(sum(f < b for f, b in zip(few, base)))}
    return out


def main():
    rows = [json.loads(line) for line in RAW.open()]
    fams = {}
    for r in rows:
        fams.setdefault(r["family"], []).append(points(r))
    res = {}
    for name, items in fams.items():
        qtype = "score" if name == "hanna" else rows[[r["family"] for r in rows].index(name)]["q"]["q"]["type"]
        res[name] = family(items, CALIB[qtype]["T"])
        log(f"{name}: {json.dumps(res[name])}")
    k50 = {f: res[f]["k50"] for f in KILL}
    n_gain = sum(v["gain"] >= 0.02 for v in k50.values())
    worse = [f for f, v in k50.items() if v["gain"] < 0]
    worst = max(v["median_ece_fewshot"] for v in k50.values())
    out = {"label": "cached held-out readings (M8g, 4B), in-sample draws; few-shot T per family per draw",
           "prereg": "experiments/m9e-general/results/prereg.json",
           "families": res, "kill_families": KILL,
           "k50_families_gain_ge_0_02": n_gain, "k50_families_worse": worse,
           "k50_worst_family_median_ece": round(worst, 4),
           "kill_triggered": n_gain < 2 or bool(worse), "ships": "on" if (n_gain >= 2 and not worse) else "off",
           "target_worst_ece_le_0_08": worst <= 0.08,
           "worst_family_ece_k50": round(worst, 4), "families_gain_ge_002": n_gain,
           "guard_decisions_changed": 0,
           "guard_note": "by construction, no replay run: few-shot ships off, no guard file and not engine/general.py changed; "
                         "engine/fewshot.py is imported by no engine or door file (grep)",
           "hanna_note": "Score family, reported only, not in the kill; fitted T sits at the grid edge 10 (near-flat output)"}
    (HERE / "results/fewshot.json").write_text(json.dumps(out, indent=1))
    log(f"k50 gain>=0.02 on {n_gain}/3, worse {worse}, worst median ECE {worst:.4f} -> ships {out['ships']}")


if __name__ == "__main__":
    main()
