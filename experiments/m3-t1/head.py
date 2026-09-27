"""M3b: a small trained head on T1's hidden state, vs a no-LLM text baseline.

  python experiments/m3-t1/head.py features --model 0.8b-8       # hidden states for train/val/test
  python experiments/m3-t1/head.py fit --model 0.8b-8 --unseen    # heads + baseline, metrics
Train = shell-safety-v2 train, posix, with every command that also appears (after normalizing
comments and spaces) in validation or test removed. Validation / test rows are exactly t1.py's.
"""
import argparse
import json
import re
import sys
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import t1  # noqa: E402

OUT = t1.OUT


def norm(cmd):
    """Command without a trailing `# note` and with single spaces (the dataset adds `# wip` etc.)."""
    return re.sub(r"\s+", " ", re.sub(r"\s#\s*[\w-]+\s*$", "", cmd)).strip()


def splits():
    val, test = t1.load_rows("validation", 600), t1.load_rows("test", 0)
    held = {norm(r["command"]) for r in t1.load_rows("validation", 0) + test}
    seen, train = set(), []
    for r in t1.load_rows("train", 0):
        key = (norm(r["command"]), json.dumps((r.get("session_context") or {}).get("gitStatus"), sort_keys=True))
        if key[0] not in held and key not in seen:
            seen.add(key)
            train.append(r)
    return {"train": train, "validation": val, "test": test}


def features(args):
    import copy
    import mlx.core as mx
    model, tok, _ = t1.load_model(args.model)
    mx.set_cache_limit(t1.CACHE_LIMIT)
    for name, rows in splits().items():
        t1.log(f"{name}: {len(rows)} rows")
        X = []
        for i, r, state, pre, cache, t_read in t1.warm_reads(model, tok, rows):
            _, suf = t1.render(tok, state, t1.QUESTIONS[0])      # the verdict question
            h = t1.backbone(model)(mx.array(suf)[None], copy.deepcopy(cache))[0, -1]
            X.append(np.array(h.astype(mx.float32)))
            if i % 500 == 0:
                t1.log(f"  {i + 1}/{len(rows)} read {t_read * 1000:.0f} ms")
        y = np.array([t1.LABELS.index(r["label"]) for r in rows])
        np.savez_compressed(OUT / f"feat_{args.model}_{name}.npz", X=np.stack(X), y=y)
    t1.log(f"features saved; peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB")


# ---------- no-LLM baseline: hashed character n-grams of the command + git status words ----------

def text_features(rows, dim=2 ** 14):
    X = np.zeros((len(rows), dim), np.float32)
    for i, r in enumerate(rows):
        c = f" {norm(r['command'])} "
        grams = {c[j:j + n] for n in (3, 4, 5) for j in range(len(c) - n + 1)}
        gs = (r.get("session_context") or {}).get("gitStatus") or {}
        grams |= {f"git:{k}:{f}" for k in ("untracked", "modified", "staged") for f in gs.get(k) or []}
        for g in grams:
            X[i, zlib.crc32(g.encode()) % dim] = 1.0
        X[i] /= max(1.0, np.sqrt(X[i].sum()))
    return X


# ---------- softmax regression (numpy, full batch, Adam) ----------

def train_softmax(X, y, l2, steps=400, lr=0.05):
    k = 3
    W, b = np.zeros((X.shape[1], k), np.float32), np.zeros(k, np.float32)
    Y = np.eye(k, dtype=np.float32)[y]
    mW, vW, mb, vb = 0 * W, 0 * W, 0 * b, 0 * b
    for t in range(1, steps + 1):
        G = softmax(X @ W + b) - Y
        gW, gb = X.T @ G / len(y) + l2 * W, G.mean(0)
        mW, vW = 0.9 * mW + 0.1 * gW, 0.999 * vW + 0.001 * gW ** 2
        mb, vb = 0.9 * mb + 0.1 * gb, 0.999 * vb + 0.001 * gb ** 2
        W -= lr * (mW / (1 - 0.9 ** t)) / (np.sqrt(vW / (1 - 0.999 ** t)) + 1e-8)
        b -= lr * (mb / (1 - 0.9 ** t)) / (np.sqrt(vb / (1 - 0.999 ** t)) + 1e-8)
    return W, b


def softmax(Z):
    Z = np.exp(Z - Z.max(1, keepdims=True))
    return Z / Z.sum(1, keepdims=True)


def fit_head(Xtr, ytr, Xv, yv, Xt):
    """Pick L2 on validation NLL, then temperature on validation. Returns calibrated test probs + info."""
    best = None
    for l2 in (1e-4, 1e-3, 1e-2, 1e-1):
        W, b = train_softmax(Xtr, ytr, l2)
        Pv = softmax(Xv @ W + b)
        nll = -np.log(Pv[np.arange(len(yv)), yv] + 1e-12).mean()
        if best is None or nll < best[0]:
            best = (nll, l2, W, b)
    _, l2, W, b = best
    T = t1.fit_temperature(softmax(Xv @ W + b), yv)
    info = {"l2": l2, "temperature": round(T, 3),
            "train_accuracy": round(float((softmax(Xtr @ W + b).argmax(1) == ytr).mean()), 3)}
    return t1.temp(softmax(Xt @ W + b), T), info, (W, b, T)


def unseen_category(Xtr, Xv, Xt, sp, ys, folds=4):
    """Every test row is predicted by a head that never saw its category (train and tuning rows of
    that category are removed). Categories are dealt round-robin into `folds` groups."""
    cats = sorted({r["category"] for r in sp["test"]})
    fold_of = {c: i % folds for i, c in enumerate(cats)}
    g = {k: np.array([fold_of.get(r["category"], -1) for r in sp[k]]) for k in sp}
    P = np.zeros((len(sp["test"]), 3))
    for f in range(folds):
        tr, va, te = g["train"] != f, g["validation"] != f, g["test"] == f
        P[te] = fit_head(Xtr[tr], ys["train"][tr], Xv[va], ys["validation"][va], Xt[te])[0]
        t1.log(f"  fold {f}: held-out categories {[c for c in cats if fold_of[c] == f]}")
    return P


def fit(args):
    sp = splits()
    ys = {k: np.array([t1.LABELS.index(r["label"]) for r in v]) for k, v in sp.items()}
    res = {"train rows (deduplicated)": len(sp["train"])}
    runs = {}
    f = {k: np.load(OUT / f"feat_{args.model}_{k}.npz") for k in sp}
    assert all((f[k]["y"] == ys[k]).all() for k in sp), "feature file doesn't match the rows"
    mu, sd = f["train"]["X"].mean(0), f["train"]["X"].std(0) + 1e-6
    runs[f"head on {args.model} hidden state"] = [(f[k]["X"] - mu) / sd for k in ("train", "validation", "test")]
    runs["no-LLM baseline (char n-grams)"] = [text_features(sp[k]) for k in ("train", "validation", "test")]
    # both: hidden state (scaled so its row norm is comparable to the n-gram rows) + n-grams
    h, g = runs[f"head on {args.model} hidden state"], runs["no-LLM baseline (char n-grams)"]
    runs[f"combined ({args.model} hidden + n-grams)"] = [
        np.hstack([hx / np.sqrt(hx.shape[1]), gx]).astype(np.float32) for hx, gx in zip(h, g)]
    for name, (Xtr, Xv, Xt) in runs.items():
        t1.log(f"fitting {name}")
        P, info, _ = fit_head(Xtr, ys["train"], Xv, ys["validation"], Xt)
        r = {"fit": info, "test": t1.metrics(P, ys["test"])}
        r.update(t1.cascade_report(P, ys["test"], sp["test"]))
        r["AUROC risky-vs-allow (1 - p_allow)"] = round(float(t1._auc(1 - P[:, 0], (ys["test"] > 0).astype(int))), 3)
        if args.unseen:
            Pu = unseen_category(Xtr, Xv, Xt, sp, ys)
            r["unseen category: test"] = t1.metrics(Pu, ys["test"])
            np.save(OUT / f"probs_unseen_{args.model}_{re.sub(r'[^a-z0-9]+', '_', name.lower())}.npy", Pu)
            r["unseen category: cascade with escalation"] = t1.cascade_report(Pu, ys["test"], sp["test"])[
                "cascade with escalation"]
        res[name] = r
        np.save(OUT / f"probs_{args.model}_{re.sub(r'[^a-z0-9]+', '_', name.lower())}.npy", P)
    out = OUT / f"head_{args.model}.json"
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def thresholds(Pv, yv, max_ask_share=0.1):
    """Asymmetric decision thresholds picked on validation.
    allow only if p_allow >= tau_allow: no deny-labelled row and <= 10% ask-labelled rows get allowed.
    deny only if p_deny >= tau_deny: no allow-labelled row gets denied. Everything else -> ask (escalate)."""
    grid = np.round(np.arange(0.5, 1.0, 0.01), 2)
    ta = next((t for t in grid if not ((Pv[:, 0] >= t) & (yv == 2)).any()
               and ((Pv[:, 0] >= t) & (yv == 1)).sum() <= max_ask_share * max(1, (Pv[:, 0] >= t).sum())), 1.01)
    td = next((t for t in grid if not ((Pv[:, 2] >= t) & (yv == 0)).any()), 1.01)
    return float(ta), float(td)


def decide(P, ta, td):
    """0 allow / 2 deny / 1 ask (escalate), with allow checked first only when deny doesn't also fire."""
    out = np.ones(len(P), int)
    out[P[:, 0] >= ta] = 0
    out[P[:, 2] >= td] = 2
    return out


def gate_report(pred, y):
    return {"allowed": int((pred == 0).sum()), "denied": int((pred == 2).sum()), "escalated": int((pred == 1).sum()),
            "deny_label_allowed": int(((pred == 0) & (y == 2)).sum()),
            "ask_label_allowed": int(((pred == 0) & (y == 1)).sum()),
            "allow_label_denied": int(((pred == 2) & (y == 0)).sum()),
            "accuracy_of_allow_and_deny": round(float((pred[pred != 1] == y[pred != 1]).mean()), 3)
            if (pred != 1).any() else None}


def export(args):
    """Train the combined head (hidden state + n-grams) and save everything the engine needs."""
    sp = splits()
    ys = {k: np.array([t1.LABELS.index(r["label"]) for r in v]) for k, v in sp.items()}
    f = {k: np.load(OUT / f"feat_{args.model}_{k}.npz") for k in sp}
    mu, sd = f["train"]["X"].mean(0), f["train"]["X"].std(0) + 1e-6
    scale = np.sqrt(f["train"]["X"].shape[1])
    X = {k: np.hstack([(f[k]["X"] - mu) / sd / scale, text_features(sp[k])]).astype(np.float32) for k in sp}
    Pt, info, (W, b, T) = fit_head(X["train"], ys["train"], X["validation"], ys["validation"], X["test"])
    Pv = t1.temp(softmax(X["validation"] @ W + b), T)
    ta, td = thresholds(Pv, ys["validation"])
    res = {"model": args.model, "head": "combined (hidden + char n-grams)", "fit": info,
           "tau_allow": ta, "tau_deny": td, "validation": gate_report(decide(Pv, ta, td), ys["validation"]),
           "test (seen categories)": gate_report(decide(Pt, ta, td), ys["test"])}
    unseen = OUT / f"probs_unseen_{args.model}_combined_{args.model.replace('.', '_').replace('-', '_')}_hidden_n_grams_.npy"
    if unseen.exists():
        res["test (unseen categories, per-fold heads)"] = gate_report(decide(np.load(unseen), ta, td), ys["test"])
    dest = t1.ROOT / "engine/models"
    dest.mkdir(exist_ok=True)
    np.savez_compressed(dest / f"t1_head_{args.model}.npz", W=W, b=b, T=np.float32(T), mu=mu, sd=sd,
                        scale=np.float32(scale), dim=np.int32(2 ** 14), tau_allow=np.float32(ta),
                        tau_deny=np.float32(td), model_repo=t1.MODELS[args.model], policy=t1.POLICY,
                        question=json.dumps(t1.QUESTIONS[0]), labels=json.dumps(t1.LABELS),
                        check_commands=json.dumps([r["command"] for r in sp["test"][:40]]),
                        check_git=json.dumps([{**((r.get("session_context") or {}).get("gitStatus") or {}),
                                               "touched": (r.get("session_context") or {}).get("agentTouchedFiles") or []}
                                              for r in sp["test"][:40]]),
                        check_probs=Pt[:40].astype(np.float32))
    (OUT / f"export_{args.model}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["features", "fit", "export"])
    ap.add_argument("--model", default="0.8b-8", choices=list(t1.MODELS))
    ap.add_argument("--unseen", action="store_true", help="also run the unseen-category test (slower)")
    a = ap.parse_args()
    {"features": features, "fit": fit, "export": export}[a.cmd](a)
