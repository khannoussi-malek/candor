"""M8c lane G, step G2 (CPU): pick the "not decided" rules on M5's 8 tasks only, leave-one-task-out (LOTO),
then freeze engine/models/general_calib.json (2 option orders). No model run: M5's raw file already holds
both option orders for every item (experiments/m5-general/results/raw_4b-8.jsonl).

  python experiments/m8g-general-heldout/fit.py            # writes results/g2_fit.json (+ calib with --write-calib)

Rules fixed before any held-out data (README "Pre-registered"):
- Choice/Noul: T pooled per type; flag = orders disagree or top p < tau. tau = the grid value with the biggest
  mean (decided - flagged) accuracy whose mean flagged share is 5-30% (same rule as M5, now 2 orders).
- Score: candidates "top" (top levels of the two orders differ), "spread" (top p < tau), "order_gap"
  (|expected level, given - reversed| / (levels - 1) > d). Pick the candidate and threshold with the biggest
  median-per-rubric Spearman gap (decided - flagged) whose flagged share is 5-30%.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m5-general")]
from engine.general import finalize  # noqa: E402
from gen import fit_T, gold_index, spearman  # noqa: E402

RAW = ROOT / "experiments/m5-general/results/raw_4b-8.jsonl"
OUT = HERE / "results"
CALIB = ROOT / "engine/models/general_calib.json"
ARM = {"orders": 2, "cc": False}
SHARE = (0.05, 0.30)
MIN_FLAGGED = 5          # a rubric's flagged-side Spearman needs at least this many items
TAU_GRID = np.round(np.arange(0.0, 0.96, 0.05), 2)
SCORE_GRID = {"top": [None], "spread": np.round(np.arange(0.20, 0.61, 0.01), 2),
              "order_gap": np.round(np.arange(0.02, 0.41, 0.01), 2)}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------- Choice / Noul ----------

def flag_stats(rows, T, tau):
    """(decided accuracy, flagged accuracy, flagged share) for one task."""
    P = [finalize(r["type"], np.array(r["orders"]), {r["type"]: {"T": T, "tau": tau}}) for r in rows]
    nd = np.array([x["not_decided"] for x in P])
    ok = np.array([x["p"].argmax() == gold_index(r) for x, r in zip(P, rows)])
    return (ok[~nd].mean() if (~nd).any() else None, ok[nd].mean() if nd.any() else None, nd.mean())


def pick_tau(by, tasks, T):
    """M5 rule: biggest mean (decided - flagged) accuracy with mean flagged share in 5-30%."""
    best = None
    for tau in TAU_GRID:
        st = [flag_stats(by[t], T, tau) for t in tasks]
        dec, flg = [s[0] for s in st if s[0] is not None], [s[1] for s in st if s[1] is not None]
        gap, share = (np.mean(dec) - np.mean(flg)) if dec and flg else 0.0, np.mean([s[2] for s in st])
        if SHARE[0] <= share <= SHARE[1] and (best is None or gap > best[1]):
            best = (float(tau), float(gap), float(share))
    return best


def choice_noul(by, typ):
    tasks = [t for t in by if by[t][0]["type"] == typ]
    loto = {}
    for t in tasks:
        train = [u for u in tasks if u != t]
        T = fit_T([r for u in train for r in by[u]], ARM)
        tau = (pick_tau(by, train, T) or (0.0,))[0]
        dec, flg, share = flag_stats(by[t], T, tau)
        loto[t] = {"T": round(T, 3), "tau": tau, "flagged_share": round(float(share), 3),
                   "acc_decided": None if dec is None else round(float(dec), 3),
                   "acc_flagged": None if flg is None else round(float(flg), 3)}
    T = fit_T([r for t in tasks for r in by[t]], ARM)
    best = pick_tau(by, tasks, T)
    return {"T": round(T, 3), "tau": best[0], "in_sample_gap": round(best[1], 3),
            "in_sample_share": round(best[2], 3), "loto": loto}


# ---------- Score ----------

def score_signals(r, T):
    o = np.array(r["orders"])
    lv = np.arange(o.shape[1])
    p = finalize("score", o, {"score": {"T": T}})["p"]
    e = (o * lv).sum(1)
    return {"expected": float((p * lv).sum()), "top": float(o[0].argmax() != o[1].argmax()),
            "spread": float(-p.max()), "order_gap": float(abs(e[0] - e[1]) / (len(lv) - 1))}


def score_flags(sig, cand, th):
    v = np.array([s[cand] for s in sig])
    return v > 0.5 if cand == "top" else (v > -th if cand == "spread" else v > th)


def spearman_split(rows, sig, flags):
    """Per rubric Spearman(expected level, human mean) on decided and on flagged items; medians and gap."""
    y = np.array([r["gold"]["mean"] for r in rows])
    e = np.array([s["expected"] for s in sig])
    rub = np.array([f'{r["task"]}/{r["gold"]["attr"]}' for r in rows])
    dec, flg = {}, {}
    for a in sorted(set(rub)):
        m = rub == a
        if (m & ~flags).sum() >= MIN_FLAGGED:
            dec[a] = spearman(e[m & ~flags], y[m & ~flags])
        if (m & flags).sum() >= MIN_FLAGGED:
            flg[a] = spearman(e[m & flags], y[m & flags])
    dec = {a: v for a, v in dec.items() if np.isfinite(v)}
    flg = {a: v for a, v in flg.items() if np.isfinite(v)}
    gap = float(np.median(list(dec.values())) - np.median(list(flg.values()))) if dec and flg else None
    return {"flagged_share": round(float(flags.mean()), 3), "spearman_gap": None if gap is None else round(gap, 3),
            "spearman_decided_median": round(float(np.median(list(dec.values()))), 3) if dec else None,
            "spearman_flagged_median": round(float(np.median(list(flg.values()))), 3) if flg else None,
            "rubrics_with_flagged_side": len(flg)}


def pick_score(rows, T):
    sig = [score_signals(r, T) for r in rows]
    best, table = None, {}
    for cand, grid in SCORE_GRID.items():
        for th in grid:
            s = spearman_split(rows, sig, score_flags(sig, cand, th))
            table[f"{cand}@{th}"] = s
            ok = SHARE[0] <= s["flagged_share"] <= SHARE[1] and s["spearman_gap"] is not None
            if ok and (best is None or s["spearman_gap"] > best[2]["spearman_gap"]):
                best = (cand, None if th is None else float(th), s)
    return best, table


def score(by):
    tasks = [t for t in by if by[t][0]["type"] == "score"]
    loto = {}
    for t in tasks:
        train = [r for u in tasks if u != t for r in by[u]]
        T = fit_T(train, ARM)
        best, _ = pick_score(train, T)
        if best is None:
            loto[t] = {"T": round(T, 3), "rule": None}
            continue
        sig = [score_signals(r, T) for r in by[t]]
        loto[t] = {"T": round(T, 3), "rule": [best[0], best[1]],
                   **spearman_split(by[t], sig, score_flags(sig, best[0], best[1]))}
    rows = [r for t in tasks for r in by[t]]
    T = fit_T(rows, ARM)
    best, table = pick_score(rows, T)
    top_share = table["top@None"]["flagged_share"]
    return {"T": round(T, 3), "rule": None if best is None else [best[0], best[1]],
            "in_sample": None if best is None else best[2], "top_levels_disagree_share": top_share,
            "loto": loto}, table


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-calib", action="store_true")
    a = ap.parse_args()
    rows = [r for r in map(json.loads, open(RAW)) if "skipped" not in r]
    by = {}
    for r in rows:
        by.setdefault(r["task"], []).append(r)
    log(f"M5 raw: {len(rows)} items, tasks {sorted(by)}, sha256 {hashlib.sha256(RAW.read_bytes()).hexdigest()[:16]}")
    res = {"data": str(RAW.relative_to(ROOT)), "label": "M5 tasks only (tune); LOTO = honest estimate"}
    for typ in ("choice", "noul"):
        res[typ] = choice_noul(by, typ)
        log(f"{typ}: {json.dumps({k: v for k, v in res[typ].items() if k != 'loto'})}")
        for t, m in res[typ]["loto"].items():
            log(f"  LOTO {t}: {m}")
    res["score"], table = score(by)
    log(f"score: {json.dumps({k: v for k, v in res['score'].items() if k != 'loto'})}")
    for t, m in res["score"]["loto"].items():
        log(f"  LOTO {t}: {m}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "g2_fit.json").write_text(json.dumps(res, indent=1))
    (OUT / "g2_score_grid.json").write_text(json.dumps(table, indent=1))
    if a.write_calib:
        s = res["score"]
        calib = {"model": "mlx-community/Qwen3.5-4B-MLX-8bit", "orders": 2, "fit_date": time.strftime("%Y-%m-%d"),
                 "arm": "pooled T per type, 2 orders; tau / Score rule picked on M5 tasks only (M8c G2)",
                 "data": res["data"],
                 "choice": {"T": res["choice"]["T"], "tau": res["choice"]["tau"]},
                 "noul": {"T": res["noul"]["T"], "tau": res["noul"]["tau"]},
                 "score": {"T": s["T"], "flag_disagree": bool(s["rule"] and s["rule"][0] == "top"),
                           **({"tau": s["rule"][1]} if s["rule"] and s["rule"][0] == "spread" else {}),
                           **({"order_gap": s["rule"][1]} if s["rule"] and s["rule"][0] == "order_gap" else {})}}
        CALIB.write_text(json.dumps(calib, indent=1) + "\n")
        log(f"wrote {CALIB}: {json.dumps(calib)}")


if __name__ == "__main__":
    main()
