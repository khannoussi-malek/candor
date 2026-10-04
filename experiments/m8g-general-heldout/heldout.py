"""M8c lane G, step G3: the general engine once on 4 task families it has never seen (R3), frozen calibration.

  ./experiments/run.sh m8g-heldout python experiments/m8g-general-heldout/heldout.py raw     # Mac, 4B, ~40 min
  python experiments/m8g-general-heldout/heldout.py score                                     # CPU -> results/heldout.json

Families and licences: research_notes/M8g-general/R3-new-families.md. Data stays in data/m8g/ and the HF cache;
the results keep only item ids, gold labels and probabilities (no dataset text).
"""
import argparse
import csv
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m5-general"), str(ROOT / "experiments/m7-product")]
from engine.general import finalize  # noqa: E402
from gen import ece, spearman  # noqa: E402

OUT = HERE / "results"
DATA = ROOT / "data/m8g"
CALIB = ROOT / "engine/models/general_calib.json"
REPO = "mlx-community/Qwen3.5-4B-MLX-8bit"
N, SEED = 300, 0
LEVELS = ["1: very low", "2: low", "3: medium", "4: high", "5: very high"]
HANNA_RUBRICS = {  # HANNA paper (Chhun et al. 2022) criteria, as questions
    "Relevance": "How well does the story match its prompt?",
    "Coherence": "How much does the story make sense?",
    "Empathy": "How well can the reader understand the characters' emotions?",
    "Surprise": "How surprising is the end of the story?",
    "Engagement": "How much does the reader engage with the story?",
    "Complexity": "How elaborate is the story?"}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------- families: each item = (id, state, {qname: (qtype, question)}, gold) ----------

def csqa(rng):
    from datasets import load_dataset
    rows = [r for r in load_dataset("tau/commonsense_qa", split="validation")
            if len(set(r["choices"]["text"])) == len(r["choices"]["text"])]
    return [(r["id"], r["question"], {"q": ("choice", {"instructions": "Which answer is correct?",
                                                       "criteria": {t: None for t in r["choices"]["text"]}})},
             r["choices"]["label"].index(r["answerKey"])) for r in rng.sample(rows, N)]


def winogrande(rng):
    rows = [json.loads(line) for line in open(DATA / "winogrande_1.1/dev.jsonl")]
    rows = [r for r in rows if r["option1"] != r["option2"]]
    return [(r["qID"], r["sentence"], {"q": ("choice", {"instructions": "Which option correctly fills the blank (_)?",
                                                        "criteria": {r["option1"]: None, r["option2"]: None}})},
             int(r["answer"]) - 1) for r in rng.sample(rows, N)]


def goemotions(rng):
    """Comment + one emotion. First half True (a gold emotion), second half False (an emotion not in the gold set)."""
    from datasets import load_dataset
    ds = load_dataset("google-research-datasets/go_emotions", "simplified", split="test")
    names = ds.features["labels"].feature.names
    emotions = [e for e in names if e != "neutral"]
    idx = list(range(len(ds)))
    rng.shuffle(idx)
    pos = [i for i in idx if any(names[k] != "neutral" for k in ds[i]["labels"])][:N // 2]
    neg = [i for i in idx if i not in set(pos)][:N - N // 2]
    items = []
    for i, truth in [(i, True) for i in pos] + [(i, False) for i in neg]:
        gold = {names[k] for k in ds[i]["labels"]}
        e = rng.choice(sorted(gold - {"neutral"})) if truth else rng.choice([x for x in emotions if x not in gold])
        items.append((f"{ds[i]['id']}:{e}", ds[i]["text"],
                      {"q": ("noul", {"instructions": f"This comment expresses {e}."})}, truth))
    return items


def hanna(rng):
    """One read per story, 6 rubric questions; gold = mean of 3 raters, 1-5 -> level index 0-4."""
    stories = {}
    for r in csv.DictReader(open(DATA / "hanna_stories_annotations.csv")):
        stories.setdefault(r["Story ID"], []).append(r)
    items = []
    for sid in rng.sample(sorted(stories, key=int), N):
        rs = stories[sid]
        qs = {k: ("score", {"instructions": q, "criteria": LEVELS}) for k, q in HANNA_RUBRICS.items()}
        gold = {k: float(np.mean([float(r[k]) for r in rs])) - 1 for k in HANNA_RUBRICS}
        items.append((sid, {"prompt": rs[0]["Prompt"], "story": rs[0]["Story"]}, qs, {**gold, "model": rs[0]["Model"]}))
    return items


FAMILIES = {"csqa": csqa, "winogrande": winogrande, "goemotions": goemotions, "hanna": hanna}


def raw(args):
    from common import Guard, start_gpu_run
    from engine.general import General, InputTooLong
    start_gpu_run()
    guard = Guard()
    t = time.perf_counter()
    g = General(REPO, CALIB)
    log(f"loaded {REPO} in {time.perf_counter() - t:.1f} s, orders {g.orders}, calib {g.version}; {guard.stop_if_needed('load')}")
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "raw_heldout.jsonl"
    done = {(r["family"], r["id"]) for r in map(json.loads, open(path))} if path.exists() else set()
    with open(path, "a") as f:
        for fam in (args.families.split(",") if args.families else FAMILIES):
            items = FAMILIES[fam](random.Random(f"{SEED}-{fam}"))
            log(f"{fam}: {len(items)} items")
            t_fam = time.perf_counter()
            for i, (iid, state, qs, gold) in enumerate(items):
                if (fam, iid) in done:
                    continue
                t = time.perf_counter()
                try:
                    res = g.raw(state, qs)
                except InputTooLong:
                    f.write(json.dumps({"family": fam, "id": iid, "skipped": "too_long"}) + "\n")
                    continue
                f.write(json.dumps({"family": fam, "id": iid, "gold": gold, "state_tokens": res[next(iter(res))]["state_tokens"],
                                    "q": {k: {"type": r["type"], "orders": r["orders"], "mass": r["mass"]} for k, r in res.items()},
                                    "ms": round((time.perf_counter() - t) * 1000, 1)}) + "\n")
                f.flush()
                if i % 25 == 0:
                    log(f"  {fam} {i + 1}/{len(items)} {res[next(iter(res))]['state_tokens']} tok, "
                        f"{(time.perf_counter() - t) * 1000:.0f} ms; {guard.stop_if_needed(fam)}")
            log(f"{fam} done in {time.perf_counter() - t_fam:.0f} s")
    import mlx.core as mx
    log(f"saved {path}; peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB; {guard.stop_if_needed('end')}")


# ---------- score (CPU) ----------

def choice_noul_metrics(rows, calib):
    P, ok = [], []
    for r in rows:
        q = r["q"]["q"]
        x = finalize(q["type"], np.array(q["orders"]), calib)
        gold = r["gold"] if q["type"] == "choice" else (0 if r["gold"] else 1)
        P.append(x)
        ok.append(x["p"].argmax() == gold)
    ok, conf = np.array(ok), np.array([x["p"].max() for x in P])
    nd = np.array([x["not_decided"] for x in P])
    m = {"n": len(rows), "accuracy": float(ok.mean()), "ece": ece(conf, ok), "flagged_share": float(nd.mean()),
         "acc_decided": float(ok[~nd].mean()) if (~nd).any() else None,
         "acc_flagged": float(ok[nd].mean()) if nd.any() else None,
         "ece_decided": ece(conf[~nd], ok[~nd]) if (~nd).any() else None,
         "order_disagree": float(np.mean([x["disagree"] for x in P])),
         "letter_mass_min": float(min(min(r["q"]["q"]["mass"]) for r in rows))}
    m["acc_gap"] = None if m["acc_flagged"] is None or m["acc_decided"] is None else m["acc_decided"] - m["acc_flagged"]
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()}


def score_metrics(rows, calib):
    per, nd_all = {}, []
    for k in HANNA_RUBRICS:
        X = [finalize("score", np.array(r["q"][k]["orders"]), calib) for r in rows]
        e = np.array([(x["p"] * np.arange(len(x["p"]))).sum() for x in X])
        y = np.array([r["gold"][k] for r in rows])
        nd = np.array([x["not_decided"] for x in X])
        nd_all += list(nd)
        per[k] = {"spearman": round(spearman(e, y), 3), "flagged_share": round(float(nd.mean()), 3),
                  "spearman_decided": round(spearman(e[~nd], y[~nd]), 3) if (~nd).sum() >= 5 else None,
                  "spearman_flagged": round(spearman(e[nd], y[nd]), 3) if nd.sum() >= 5 else None,
                  "top_levels_disagree": round(float(np.mean([x["disagree"] for x in X])), 3)}
    dec = [v["spearman_decided"] for v in per.values() if v["spearman_decided"] is not None]
    flg = [v["spearman_flagged"] for v in per.values() if v["spearman_flagged"] is not None and np.isfinite(v["spearman_flagged"])]
    return {"n_stories": len(rows), "rubrics": per, "flagged_share": round(float(np.mean(nd_all)), 3),
            "spearman_median": round(float(np.median([v["spearman"] for v in per.values()])), 3),
            "spearman_decided_median": round(float(np.median(dec)), 3) if dec else None,
            "spearman_flagged_median": round(float(np.median(flg)), 3) if flg else None,
            "spearman_gap": round(float(np.median(dec) - np.median(flg)), 3) if dec and flg else None,
            "rubrics_with_flagged_side": len(flg)}


def score(args):
    calib_raw = CALIB.read_bytes()
    calib = json.loads(calib_raw)
    rows = [r for r in map(json.loads, open(OUT / "raw_heldout.jsonl")) if "skipped" not in r]
    skipped = sum(1 for r in map(json.loads, open(OUT / "raw_heldout.jsonl")) if "skipped" in r)
    fams = {f: [r for r in rows if r["family"] == f] for f in FAMILIES}
    out = {"label": "held-out (new families), one scoring with the frozen calibration",
           "calib_sha256": hashlib.sha256(calib_raw).hexdigest(), "skipped_too_long": skipped,
           "contamination": {"csqa": "high", "winogrande": "high", "goemotions": "medium", "hanna": "low-medium"},
           "families": {f: choice_noul_metrics(fams[f], calib) for f in ("csqa", "winogrande", "goemotions")}}
    cn = out["families"].values()
    out.update(ece_worst=max(m["ece"] for m in cn), n_ece_over_0_15=sum(m["ece"] > 0.15 for m in cn),
               acc_gap=round(float(np.mean([m["acc_gap"] for m in cn])), 3),
               acc_gap_worst=min(m["acc_gap"] for m in cn),
               flagged_share=round(float(np.mean([m["flagged_share"] for m in cn])), 3),
               flagged_share_worst=max(m["flagged_share"] for m in cn),
               score=score_metrics(fams["hanna"], calib))
    (OUT / "heldout.json").write_text(json.dumps(out, indent=1))
    log(json.dumps(out, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["raw", "score"])
    ap.add_argument("--families", default="")
    a = ap.parse_args()
    {"raw": raw, "score": score}[a.cmd](a)
