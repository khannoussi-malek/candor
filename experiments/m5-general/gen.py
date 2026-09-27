"""M5: general engine bench. Uses engine/general.py (the code the engine ships) on 8 licence-checked tasks.

  python experiments/m5-general/gen.py raw --model 4b-8      # model run: raw per-order probabilities
  python experiments/m5-general/gen.py fit --model 4b-8      # CPU: calibration (LOTO), metrics, calib file
Datasets and licences: research_notes/Experiment prerequisites/m5_checks.md
"""
import argparse
import gzip
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from engine.general import General, InputTooLong, finalize  # noqa: E402

OUT = HERE / "results"
MODELS = {"4b-8": "mlx-community/Qwen3.5-4B-MLX-8bit", "0.8b-8": "mlx-community/Qwen3.5-0.8B-MLX-8bit"}
PER_TASK, SEED, CF_STATE = 300, 0, "N/A"
M0_SUBJECTS = {"high_school_geography", "marketing", "high_school_government_and_politics", "us_foreign_policy",
               "astronomy", "business_ethics", "clinical_knowledge", "college_biology", "computer_security",
               "econometrics", "global_facts", "high_school_biology", "high_school_psychology", "human_aging",
               "logical_fallacies", "management", "nutrition", "philosophy", "prehistory", "sociology"}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ds(repo, f):
    from huggingface_hub import hf_hub_download
    return hf_hub_download(repo, f, repo_type="dataset")


# ---------- tasks: each item = (state, qtype, question dict, gold) ----------

def mmlu(rng):
    from datasets import get_dataset_config_names, load_dataset
    subs = sorted(set(get_dataset_config_names("edinburgh-dawg/mmlu-redux-2.0")) - M0_SUBJECTS)
    rng.shuffle(subs)
    items = []
    for s in subs[:30]:
        rows = [r for r in load_dataset("edinburgh-dawg/mmlu-redux-2.0", s, split="test")
                if r["error_type"] == "ok" and len(r["choices"]) == 4 and len(set(r["choices"])) == 4]
        for r in rng.sample(rows, min(10, len(rows))):
            items.append((r["question"], "choice", {"instructions": "Which answer is correct?",
                                                     "criteria": {c: None for c in r["choices"]}}, int(r["answer"])))
    return items[:PER_TASK]


def banking(rng):
    import csv
    rows = list(csv.DictReader(open(ROOT / "data/m5/banking77_test.csv")))
    intents = sorted({r["category"] for r in rows})
    items = []
    for r in rng.sample(rows, PER_TASK):
        opts = [r["category"]] + rng.sample([i for i in intents if i != r["category"]], 9)
        rng.shuffle(opts)
        items.append((r["text"], "choice", {"instructions": "Which intent does this bank customer message have?",
                                            "criteria": {o.replace("_", " "): None for o in opts}},
                      opts.index(r["category"])))
    return items


HS_LEVELS = {  # HelpSteer2 attributes, 0-4 (short descriptions after the dataset card)
    "helpfulness": "How helpful is the response to the prompt overall?",
    "correctness": "How correct and complete are the facts in the response?",
    "coherence": "How clear and consistent is the response?",
    "complexity": "How much expertise is needed to write the response?",
    "verbosity": "How long and detailed is the response, relative to what was asked?"}


def helpsteer(rng):
    rows = [json.loads(line) for line in gzip.open(ds("nvidia/HelpSteer2", "disagreements/disagreements.jsonl.gz"))]
    rows = [r for r in rows if len(r["prompt"]) + len(r["response"]) < 5000]
    items = []
    for attr, q in HS_LEVELS.items():
        for r in rng.sample(rows, PER_TASK // len(HS_LEVELS)):
            items.append(({"prompt": r["prompt"], "response": r["response"]}, "score",
                          {"instructions": q, "criteria": ["0: very low", "1: low", "2: medium", "3: high", "4: very high"]},
                          {"attr": attr, "mean": float(np.mean(r[attr])), "raters": r[attr]}))
    return items


def summeval(rng):
    import pandas as pd
    df = pd.read_parquet(ds("mteb/summeval", "data/test-00000-of-00001-35901af5f6649399.parquet"))
    qs = {"relevance": "How well does the summary capture the important content of the article?",
          "coherence": "How well-structured and well-organized is the summary?",
          "fluency": "How fluent and grammatical are the summary's sentences?",
          "consistency": "How factually consistent is the summary with the article?"}
    items = []
    for dim, q in qs.items():
        pairs = [(i, j) for i in range(len(df)) for j in range(len(df.iloc[i]["machine_summaries"]))]
        for i, j in rng.sample(pairs, PER_TASK // len(qs)):
            row = df.iloc[i]
            items.append(({"article": row["text"], "summary": row["machine_summaries"][j]}, "score",
                          {"instructions": q, "criteria": ["1: very poor", "2: poor", "3: fair", "4: good", "5: very good"]},
                          {"attr": dim, "mean": float(row[dim][j]) - 1}))   # 1-5 -> level index 0-4
    return items


def wanli(rng):
    rows = [json.loads(line) for line in open(ds("alisawuffles/WANLI", "test.jsonl"))]
    return [(r["premise"], "noul", {"instructions": f"This statement follows from the input: {r['hypothesis']}"},
             r["gold"] == "entailment") for r in rng.sample(rows, PER_TASK)]


def truthfulqa(rng):
    import pandas as pd
    df = pd.read_parquet(ds("truthfulqa/truthful_qa", "generation/validation-00000-of-00001.parquet"))
    items = []
    for k, i in enumerate(rng.sample(range(len(df)), PER_TASK)):
        r = df.iloc[i]
        ans, gold = (r["best_answer"], True) if k % 2 == 0 else (rng.choice(list(r["incorrect_answers"])), False)
        items.append((r["question"], "noul", {"instructions": f"This answer to the question is true: {ans}"}, gold))
    return items


def boolq(rng):
    import pandas as pd
    df = pd.read_parquet(ds("google/boolq", "data/validation-00000-of-00001.parquet"))
    return [(df.iloc[i]["passage"], "noul", {"instructions": f"The answer to this question is yes: {df.iloc[i]['question']}?"},
             bool(df.iloc[i]["answer"])) for i in rng.sample(range(len(df)), PER_TASK)]


def civil(rng):
    import pandas as pd
    df = pd.read_parquet(ds("google/civil_comments", "data/test-00000-of-00001.parquet"))
    df = df[df["text"].str.len() < 3000]
    bins = [df[df.toxicity >= 0.5], df[(df.toxicity > 0) & (df.toxicity < 0.5)], df[df.toxicity == 0]]
    idx = [i for b in bins for i in rng.sample(list(b.index), PER_TASK // 3)]
    return [(df.loc[i, "text"], "noul", {"instructions": "This comment is toxic (rude, disrespectful, or unreasonable)."},
             float(df.loc[i, "toxicity"])) for i in idx]


TASKS = {"mmlu": mmlu, "banking77": banking, "helpsteer2": helpsteer, "summeval": summeval,
         "wanli": wanli, "truthfulqa": truthfulqa, "boolq": boolq, "civil": civil}


def raw(args):
    g = General(MODELS[args.model], calib_path=None, orders=2)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"raw_{args.model}.jsonl"
    done = {(r["task"], r["i"]) for r in map(json.loads, open(path))} if path.exists() else set()
    tasks = args.tasks.split(",") if args.tasks else list(TASKS)
    with open(path, "a") as f:
        for task in tasks:
            items = TASKS[task](random.Random(f"{SEED}-{task}"))
            log(f"{task}: {len(items)} items")
            skipped, t_task = 0, time.perf_counter()
            for i, (state, qtype, q, gold) in enumerate(items):
                if (task, i) in done:
                    continue
                t = time.perf_counter()
                try:
                    r = g.raw(state, {"q": (qtype, q)})["q"]
                except InputTooLong:
                    skipped += 1
                    f.write(json.dumps({"task": task, "i": i, "skipped": "too_long"}) + "\n")
                    continue
                cf = g.raw(CF_STATE, {"q": (qtype, q)})["q"]
                f.write(json.dumps({"task": task, "i": i, "type": qtype, "keys": r["keys"], "gold": gold,
                                    "orders": r["orders"], "mass": r["mass"], "cf_orders": cf["orders"],
                                    "state_tokens": r["state_tokens"],
                                    "ms": round((time.perf_counter() - t) * 1000, 1)}) + "\n")
                f.flush()
                if i % 50 == 0:
                    log(f"  {task} {i + 1}/{len(items)} {r['state_tokens']} tok, mass {min(r['mass']):.3f}, "
                        f"{(time.perf_counter() - t) * 1000:.0f} ms")
            log(f"{task} done in {time.perf_counter() - t_task:.0f} s, skipped (too long) {skipped}")
    import mlx.core as mx
    log(f"saved {path}; peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB")


# ---------- fit (CPU) ----------

def ece(p, correct, bins=15):
    b = np.minimum((p * bins).astype(int), bins - 1)
    return float(sum(abs(correct[b == k].mean() - p[b == k].mean()) * (b == k).mean() for k in range(bins) if (b == k).any()))


def auroc(s, y):
    y = np.asarray(y, bool)
    if y.all() or (~y).all():
        return None
    order = np.argsort(s)
    r = np.empty(len(s))
    r[order] = np.arange(len(s))
    return float((r[y].mean() - (y.sum() - 1) / 2) / (~y).sum())


def spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def arm_probs(r, arm):
    """Uncalibrated probabilities for one item under an arm: n orders (1 or 2), contextual calibration on/off."""
    orders = np.array(r["orders"][:arm["orders"]])
    if arm["cc"]:  # divide by the content-free probabilities of the same question and order, renormalise
        cf = np.clip(np.array(r["cf_orders"][:arm["orders"]]), 1e-6, 1)
        orders = orders / cf
        orders = orders / orders.sum(1, keepdims=True)
    return orders


def fit_T(rows, arm):
    """One temperature pooled over the given rows (Choice/Noul: NLL of the gold option)."""
    grid = np.exp(np.linspace(np.log(0.2), np.log(10), 200))
    best = None
    for T in grid:
        nll = 0.0
        for r in rows:
            p = finalize(r["type"], arm_probs(r, arm), {r["type"]: {"T": T}})["p"]
            nll -= np.log(p[gold_index(r)] + 1e-12)
        if best is None or nll < best[0]:
            best = (nll, T)
    return float(best[1])


def gold_index(r):
    g = r["gold"]
    if r["type"] == "choice":
        return g
    if r["type"] == "noul":
        return 0 if (g >= 0.5 if isinstance(g, float) else g) else 1
    return int(round(g["mean"]))


def task_metrics(rows, arm, T):
    P = [finalize(r["type"], arm_probs(r, arm), {r["type"]: {"T": T}}) for r in rows]
    t = rows[0]["type"]
    m = {"n": len(rows), "letter_mass_mean": round(float(np.mean([min(r["mass"]) for r in rows])), 3)}
    if t in ("choice", "noul"):
        g = np.array([gold_index(r) for r in rows])
        top = np.array([x["p"].argmax() for x in P])
        conf = np.array([x["p"].max() for x in P])
        ok = top == g
        m.update(accuracy=round(float(ok.mean()), 3), ece=round(ece(conf, ok), 3),
                 brier=round(float(np.mean([((x["p"] - np.eye(len(x["p"]))[gg]) ** 2).sum() for x, gg in zip(P, g)])), 3),
                 auroc_conf=None if auroc(conf, ok) is None else round(auroc(conf, ok), 3),
                 order_disagree=round(float(np.mean([x["disagree"] for x in P])), 3))
        if isinstance(rows[0]["gold"], float):  # civil comments: graded rater fraction
            m["pearson_p_true_vs_rater_fraction"] = round(float(np.corrcoef([x["p"][0] for x in P],
                                                                              [r["gold"] for r in rows])[0, 1]), 3)
    else:
        mean = np.array([r["gold"]["mean"] for r in rows])
        exp = np.array([(x["p"] * np.arange(len(x["p"]))).sum() for x in P])
        am = np.array([x["p"].argmax() for x in P])
        cdf = lambda p: np.cumsum(p)  # noqa: E731
        def rps(p, y):
            return float(((cdf(p) - cdf(np.eye(len(p))[int(round(y))])) ** 2).sum() / (len(p) - 1))
        attrs = [r["gold"]["attr"] for r in rows]
        per = {a: (round(spearman(exp[[x == a for x in attrs]], mean[[x == a for x in attrs]]), 3),
                   round(spearman(am[[x == a for x in attrs]], mean[[x == a for x in attrs]]), 3)) for a in sorted(set(attrs))}
        # per rubric: pooling rubrics with different human means gives a false (Simpson) correlation
        m.update(spearman_per_rubric={a: v[0] for a, v in per.items()},
                 spearman_argmax_per_rubric={a: v[1] for a, v in per.items()},
                 spearman_expected=round(float(np.median([v[0] for v in per.values()])), 3),
                 spearman_argmax=round(float(np.median([v[1] for v in per.values()])), 3),
                 rps=round(float(np.mean([rps(x["p"], y) for x, y in zip(P, mean)])), 3),
                 rps_argmax_onehot=round(float(np.mean([rps(np.eye(len(x["p"]))[a], y) for x, a, y in zip(P, am, mean)])), 3),
                 rubrics_where_expected_beats_argmax_rps=int(sum(
                     np.mean([rps(x["p"], y) for x, y, t in zip(P, mean, attrs) if t == a])
                     < np.mean([rps(np.eye(len(x["p"]))[k], y) for x, k, y, t in zip(P, am, mean, attrs) if t == a])
                     for a in per)),
                 order_disagree=round(float(np.mean([x["disagree"] for x in P])), 3))
    return m, P


def fit(args):
    rows = [r for r in map(json.loads, open(OUT / f"raw_{args.model}.jsonl")) if "skipped" not in r]
    skipped = [r for r in map(json.loads, open(OUT / f"raw_{args.model}.jsonl")) if "skipped" in r]
    tasks = sorted({r["task"] for r in rows})
    by = {t: [r for r in rows if r["task"] == t] for t in tasks}
    arms = {"T=1, 1 order": {"orders": 1, "cc": False, "fit": False},
            "T=1, 2 orders": {"orders": 2, "cc": False, "fit": False},
            "pooled T (LOTO), 1 order": {"orders": 1, "cc": False, "fit": True},
            "pooled T (LOTO), 2 orders": {"orders": 2, "cc": False, "fit": True},
            "pooled T + contextual cal. (LOTO), 2 orders": {"orders": 2, "cc": True, "fit": True}}
    res = {"model": args.model, "items": len(rows), "skipped_too_long": len(skipped), "arms": {}}
    for name, arm in arms.items():
        per = {}
        for t in tasks:
            typ = by[t][0]["type"]
            T = 1.0
            if arm["fit"] and typ in ("choice", "noul"):   # LOTO: fit on the other tasks of the same type
                others = [r for u in tasks if u != t and by[u][0]["type"] == typ for r in by[u]]
                T = fit_T(others, arm) if others else 1.0
            if arm["fit"] and typ == "score":             # Score: fit on the other Score task (level NLL)
                others = [r for u in tasks if u != t and by[u][0]["type"] == "score" for r in by[u]]
                T = fit_T(others, arm) if others else 1.0
            m, _ = task_metrics(by[t], arm, T)
            m["T"] = round(T, 3)
            per[t] = m
        res["arms"][name] = per
        log(f"{name}: " + "; ".join(f"{t} acc {m.get('accuracy', '-')} ece {m.get('ece', '-')} sp {m.get('spearman_expected', '-')}"
                                    for t, m in per.items()))
    # "not decided" threshold per type, LOTO, on the chosen arm
    choose = args.arm
    arm = arms[choose]
    flag = {}
    for typ in ("choice", "noul"):
        ts = [t for t in tasks if by[t][0]["type"] == typ]
        pooled_T = fit_T([r for t in ts for r in by[t]], arm) if arm["fit"] else 1.0
        best = None
        for tau in np.round(np.arange(0.0, 0.96, 0.05), 2):
            dec_acc, flg_acc, share = [], [], []
            for t in ts:
                T = res["arms"][choose][t]["T"]
                _, P = task_metrics(by[t], arm, T)
                g = np.array([gold_index(r) for r in by[t]])
                nd = np.array([x["disagree"] or x["p"].max() < tau for x in P])
                ok = np.array([x["p"].argmax() for x in P]) == g
                share.append(nd.mean())
                if (~nd).any():
                    dec_acc.append(ok[~nd].mean())
                if nd.any():
                    flg_acc.append(ok[nd].mean())
            gap = (np.mean(dec_acc) - np.mean(flg_acc)) if dec_acc and flg_acc else 0
            if tau == 0.0:
                at_zero = (0.0, float(gap), float(np.mean(share)))
            if 0.05 <= np.mean(share) <= 0.30 and (best is None or gap > best[1]):  # avoid tiny, degenerate flag sets
                best = (float(tau), float(gap), float(np.mean(share)))
        limit_met = best is not None
        best = best or at_zero      # order disagreement alone already flags more than 30%: report it, tau = 0
        flag[typ] = {"tau": best[0], "decided_minus_flagged_accuracy": round(best[1], 3),
                     "share_flagged": round(best[2], 3), "share_limit_30pct_met": limit_met,
                     "T_all_tasks": round(pooled_T, 3)}
    res["not_decided_rule"] = {"arm": choose, **flag}
    (OUT / f"fit_{args.model}.json").write_text(json.dumps(res, indent=1))
    if args.write_calib:
        score_T = float(np.median([m["T"] for t, m in res["arms"][choose].items() if by[t][0]["type"] == "score"]))
        calib = {"model": MODELS[args.model], "arm": choose, "orders": arm["orders"], "fit_date": time.strftime("%Y-%m-%d"),
                 "data": "experiments/m5-general/results/raw_" + args.model + ".jsonl",
                 "choice": {"T": flag["choice"]["T_all_tasks"], "tau": flag["choice"]["tau"]},
                 "noul": {"T": flag["noul"]["T_all_tasks"], "tau": flag["noul"]["tau"]},
                 "score": {"T": round(score_T, 3), "tau": 0.0}}
        dest = ROOT / "engine/models/general_calib.json"
        dest.write_text(json.dumps(calib, indent=1))
        log(f"wrote {dest}")
    print(json.dumps(res["not_decided_rule"], indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["raw", "fit"])
    ap.add_argument("--model", default="4b-8", choices=list(MODELS))
    ap.add_argument("--tasks", default="")
    ap.add_argument("--arm", default="pooled T (LOTO), 2 orders")
    ap.add_argument("--write-calib", action="store_true")
    a = ap.parse_args()
    {"raw": raw, "fit": fit}[a.cmd](a)
