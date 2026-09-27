"""M0 basics: option-letter readout, read-once speed, batch equality, 8-bit vs 4-bit, heat.

Usage (from repo root, venv active):
    python experiments/m0-basics/m0.py e1            # readout sanity, all 4 models
    python experiments/m0-basics/m0.py e2 --model 0.8b-8
    python experiments/m0-basics/m0.py e3 --model 4b-8
    python experiments/m0-basics/m0.py e4            # 8-bit vs 4-bit, both sizes
    python experiments/m0-basics/m0.py e5 --model 0.8b-8 --minutes 10
Results are written as JSON to experiments/m0-basics/results/.
"""
import argparse
import copy
import json
import statistics
import time
from pathlib import Path

import mlx.core as mx
from datasets import load_dataset
from mlx_lm import load
from mlx_lm.models.cache import make_prompt_cache

OUT = Path(__file__).parent / "results"
DATASET = "edinburgh-dawg/mmlu-redux-2.0"  # CC-BY-4.0, verified 2026-09-26
MODELS = {
    "0.8b-8": "mlx-community/Qwen3.5-0.8B-MLX-8bit",
    "0.8b-4": "mlx-community/Qwen3.5-0.8B-MLX-4bit",
    "4b-8": "mlx-community/Qwen3.5-4B-MLX-8bit",
    "4b-4": "mlx-community/Qwen3.5-4B-MLX-4bit",
    # M0b: standard-attention Qwen3 (Apache-2.0, verified 2026-09-26)
    "q3-0.6b-8": "mlx-community/Qwen3-0.6B-8bit",
    "q3-4b-8": "mlx-community/Qwen3-4B-Instruct-2507-8bit",
}
LETTERS = "ABCD"
SYSTEM = "You answer multiple-choice questions. Reply with only the letter of the correct option."
SPLIT = "<<<SPLIT>>>"
E1_SUBJECTS = ["high_school_geography", "marketing",
               "high_school_government_and_politics", "us_foreign_policy"]
E4_SUBJECTS = E1_SUBJECTS + [
    "astronomy", "business_ethics", "clinical_knowledge", "college_biology",
    "computer_security", "econometrics", "global_facts", "high_school_biology",
    "high_school_psychology", "human_aging", "logical_fallacies", "management",
    "nutrition", "philosophy", "prehistory", "sociology"]


# ---------- data ----------

def load_questions(subjects, per_subject, skip=0):
    """Human-verified MMLU rows (error_type == 'ok') with exactly 4 options."""
    rows = []
    for s in subjects:
        ds = load_dataset(DATASET, s, split="test")
        ok = [r for r in ds if r["error_type"] == "ok" and len(r["choices"]) == 4]
        for r in ok[skip:skip + per_subject]:
            rows.append({"subject": s, "question": r["question"],
                         "choices": list(r["choices"]), "answer": int(r["answer"])})
    return rows


def filler_state(tok, n_tokens):
    """A realistic-looking shared 'state' of about n_tokens (MMLU text, not questions we ask)."""
    parts, n = [], 0
    for r in load_dataset(DATASET, "high_school_world_history", split="test"):
        parts.append(r["question"])
        n += len(tok.encode(r["question"], add_special_tokens=False))
        if n >= n_tokens:
            break
    text = "Context documents:\n" + "\n\n".join(parts)
    ids = tok.encode(text, add_special_tokens=False)[:n_tokens]
    return tok.decode(ids)


# ---------- prompt + readout ----------

def render(tok, state, q):
    """Chat prompt split into (prefix tokens, suffix tokens). Prefix = shared state, suffix = question."""
    body = f"{state}\n\n" if state else ""
    opts = "\n".join(f"{L}. {c}" for L, c in zip(LETTERS, q["choices"]))
    user = f"{body}{SPLIT}Question: {q['question']}\n{opts}\nAnswer with the letter only."
    text = tok.apply_chat_template(
        [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
        tokenize=False, add_generation_prompt=True, enable_thinking=False)
    pre, suf = text.split(SPLIT)
    return tok.encode(pre, add_special_tokens=False), tok.encode(suf, add_special_tokens=False)


def letter_ids(tok):
    ids = []
    for L in LETTERS:
        t = tok.encode(L, add_special_tokens=False)
        assert len(t) == 1, f"letter {L} is not one token: {t}"
        ids.append(t[0])
    return mx.array(ids)


def _lm(model):
    # Qwen3.5 (vision-language wrapper) nests the text model; Qwen3 does not.
    return getattr(model, "language_model", model)


def backbone(model):
    return _lm(model).model


def head(model, h):
    """Project hidden states to vocab logits (only for the rows we need)."""
    lm = _lm(model)
    return lm.model.embed_tokens.as_linear(h) if lm.args.tie_word_embeddings else lm.lm_head(h)


def read(model, tokens, cache, ids, last_idx=None):
    """Run tokens through the model; return (option probs, letter mass) at the last real position.
    tokens: (B, T). last_idx: per-row index of the last real token (for right-padded batches)."""
    h = backbone(model)(tokens, cache)
    B = tokens.shape[0]
    idx = mx.array(last_idx) if last_idx is not None else mx.full((B,), tokens.shape[1] - 1)
    h_last = h[mx.arange(B), idx]                     # (B, H): only these rows get projected
    lp = head(model, h_last).astype(mx.float32)  # bf16 logsumexp gave letter mass > 1 (E1 first run)
    lp = lp - mx.logsumexp(lp, axis=-1, keepdims=True)
    sel = lp[:, ids]
    return mx.softmax(sel, axis=-1), mx.exp(sel).sum(axis=-1)


def cache_arrays(cache):
    out = []
    for c in cache:
        st = c.state
        out += [a for a in (st if isinstance(st, (list, tuple)) else [st]) if a is not None]
    return out


def prefill(model, tokens):
    """Read tokens once into a fresh cache (no vocab projection)."""
    cache = make_prompt_cache(model)
    backbone(model)(mx.array(tokens)[None], cache)
    mx.eval(cache_arrays(cache))
    return cache


def batch_suffixes(model, cache, suffixes, ids):
    """Answer many questions on copies of one cached state, in one batched call (right padding)."""
    K = len(suffixes)
    merged = [type(c).merge([c] * K) for c in cache]
    T = max(len(s) for s in suffixes)
    toks = mx.array([s + [s[-1]] * (T - len(s)) for s in suffixes])
    probs, mass = read(model, toks, merged, ids, last_idx=[len(s) - 1 for s in suffixes])
    mx.eval(probs, mass)
    return probs, mass


def one_suffix(model, cache, suffix, ids):
    c = copy.deepcopy(cache)
    probs, mass = read(model, mx.array(suffix)[None], c, ids)
    mx.eval(probs, mass)
    return probs[0], mass[0]


# ---------- helpers ----------

def log(msg):
    """Progress line with a timestamp, flushed immediately so `tail -f` shows it live."""
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def timed(fn, runs, warmup=2, label=""):
    for _ in range(warmup):
        fn()
    ms = []
    for _ in range(runs):
        t = time.perf_counter()
        fn()
        ms.append((time.perf_counter() - t) * 1000)
    ms.sort()
    if label:
        log(f"  {label}: p50 {statistics.median(ms):.1f} ms ({runs} runs)")
    return {"p50": round(statistics.median(ms), 1), "p95": round(ms[int(0.95 * (len(ms) - 1))], 1),
            "runs": runs}


def save(name, data):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=2))
    print(json.dumps(data, indent=2))


def load_model(key):
    log(f"loading model {key} ({MODELS[key]})")
    model, tok = load(MODELS[key])
    return model, tok, letter_ids(tok)


# ---------- experiments ----------

def e1(args):
    """Readout sanity: 20 easy questions, full prompt, each model."""
    qs = load_questions(E1_SUBJECTS, 5)
    res = {}
    for key in args.models:
        model, tok, ids = load_model(key)
        pre, suf = render(tok, "", qs[0])
        right, mass = 0, []
        for q in qs:
            pre, suf = render(tok, "", q)
            c = make_prompt_cache(model)
            p, m = read(model, mx.array(pre + suf)[None], c, ids)
            mx.eval(p, m)
            right += int(mx.argmax(p[0]).item() == q["answer"])
            mass.append(m[0].item())
        res[key] = {"accuracy": right / len(qs), "letter_mass_mean": round(sum(mass) / len(mass), 3),
                    "letter_mass_min": round(min(mass), 3),
                    "prompt_tail": tok.decode(suf)[-80:]}
        del model
    save("e1", res)


def e2(args):
    """Speed: cold read vs cached state; K questions sequential vs batched."""
    model, tok, ids = load_model(args.model)
    qs = load_questions(E1_SUBJECTS, 4)
    res = {"model": args.model, "sizes": {}}
    for n in args.state_tokens:
        log(f"E2 {args.model}: state of {n} tokens")
        state = filler_state(tok, n)
        pre, suf = render(tok, state, qs[0])
        sufs = [render(tok, state, q)[1] for q in qs]
        row = {"prefix_tokens": len(pre), "suffix_tokens": len(suf)}
        row["cold_full_ms"] = timed(lambda: (lambda c: mx.eval(read(model, mx.array(pre + suf)[None], c, ids)))(make_prompt_cache(model)), args.runs, label="cold_full_ms")
        row["prefill_only_ms"] = timed(lambda: prefill(model, pre), args.runs, label="prefill_only_ms")
        cache = prefill(model, pre)
        row["warm_1q_ms"] = timed(lambda: one_suffix(model, cache, suf, ids), args.runs, label="warm_1q_ms")
        for K in (4, 16):
            ks = (sufs * ((K + len(sufs) - 1) // len(sufs)))[:K]
            row[f"warm_{K}q_sequential_ms"] = timed(lambda: [one_suffix(model, cache, s, ids) for s in ks], max(3, args.runs // 4), label=f"warm_{K}q_sequential_ms")
            row[f"warm_{K}q_batched_ms"] = timed(lambda: batch_suffixes(model, cache, ks, ids), args.runs, label=f"warm_{K}q_batched_ms")
        row["peak_memory_gb"] = round(mx.get_peak_memory() / 1e9, 2)
        res["sizes"][n] = row
        print(n, row)
    save(f"e2_{args.model}", res)


def e3(args):
    """Is a batched answer equal to answering one by one?"""
    model, tok, ids = load_model(args.model)
    qs = load_questions(E1_SUBJECTS, 4)
    state = filler_state(tok, 2048)
    pre = render(tok, state, qs[0])[0]
    sufs = [render(tok, state, q)[1] for q in qs]
    cache = prefill(model, pre)
    single = mx.stack([one_suffix(model, cache, s, ids)[0] for s in sufs])
    batched, _ = batch_suffixes(model, cache, sufs, ids)
    diff = mx.abs(single - batched)
    same_top = (mx.argmax(single, axis=-1) == mx.argmax(batched, axis=-1)).sum().item()
    cold = mx.stack([read(model, mx.array(pre + s)[None], make_prompt_cache(model), ids)[0][0] for s in sufs])
    cdiff = mx.abs(single - cold)
    save(f"e3_{args.model}", {
        "questions": len(sufs), "suffix_lengths": [len(s) for s in sufs],
        "batched_vs_single_max_abs_diff": round(diff.max().item(), 5),
        "batched_vs_single_mean_abs_diff": round(diff.max(axis=-1).mean().item(), 5),
        "batched_vs_single_same_top": same_top,
        "cached_vs_cold_max_abs_diff": round(cdiff.max().item(), 5),
        "cached_vs_cold_mean_abs_diff": round(cdiff.max(axis=-1).mean().item(), 5),
        "cached_vs_cold_same_top": (mx.argmax(single, -1) == mx.argmax(cold, -1)).sum().item(),
        "repeat_single_max_abs_diff": round(mx.abs(single - mx.stack(
            [one_suffix(model, cache, s, ids)[0] for s in sufs])).max().item(), 5)})


def e4(args):
    """8-bit vs 4-bit on 200 questions not used in E1."""
    qs = load_questions(E4_SUBJECTS, 10, skip=5)
    res = {}
    for size in ("0.8b", "4b"):
        probs = {}
        for bits in ("8", "4"):
            model, tok, ids = load_model(f"{size}-{bits}")
            rows = []
            for i, q in enumerate(qs, 1):
                if i % 20 == 0:
                    log(f"  {size}-{bits}: question {i}/{len(qs)}")
                pre, suf = render(tok, "", q)
                p, _ = read(model, mx.array(pre + suf)[None], make_prompt_cache(model), ids)
                rows.append(p[0])
            probs[bits] = mx.stack(rows)
            mx.eval(probs[bits])
            del model
        ans = mx.array([q["answer"] for q in qs])
        onehot = mx.eye(4)[ans]
        stats = {}
        for bits, P in probs.items():
            stats[f"{bits}bit"] = {
                "accuracy": round((mx.argmax(P, -1) == ans).mean().item(), 3),
                "brier": round(((P - onehot) ** 2).sum(-1).mean().item(), 4),
                "nll": round(-mx.log(P[mx.arange(len(qs)), ans] + 1e-12).mean().item(), 4)}
        P8, P4 = probs["8"], probs["4"]
        kl = (P8 * (mx.log(P8 + 1e-12) - mx.log(P4 + 1e-12))).sum(-1)
        stats["kl_8_to_4_mean"] = round(kl.mean().item(), 4)
        stats["kl_8_to_4_p99"] = round(mx.sort(kl)[int(0.99 * (len(qs) - 1))].item(), 4)
        stats["top_answer_flip_rate"] = round((mx.argmax(P8, -1) != mx.argmax(P4, -1)).mean().item(), 3)
        res[size] = stats
    res["questions"] = len(qs)
    save("e4", res)


def acc(args):
    """Accuracy / Brier / NLL of given models on the same 200 questions as E4."""
    qs = load_questions(E4_SUBJECTS, 10, skip=5)
    ans = mx.array([q["answer"] for q in qs])
    onehot = mx.eye(4)[ans]
    res = {"questions": len(qs)}
    for key in args.models:
        model, tok, ids = load_model(key)
        rows, mass = [], []
        for i, q in enumerate(qs, 1):
            if i % 20 == 0:
                log(f"  {key}: question {i}/{len(qs)}")
            pre, suf = render(tok, "", q)
            p, m = read(model, mx.array(pre + suf)[None], make_prompt_cache(model), ids)
            rows.append(p[0])
            mass.append(m[0])
        P = mx.stack(rows)
        mx.eval(P)
        res[key] = {"accuracy": round((mx.argmax(P, -1) == ans).mean().item(), 3),
                    "brier": round(((P - onehot) ** 2).sum(-1).mean().item(), 4),
                    "nll": round(-mx.log(P[mx.arange(len(qs)), ans] + 1e-12).mean().item(), 4),
                    "letter_mass_min": round(mx.stack(mass).min().item(), 3)}
        del model
    save("acc_" + "_".join(args.models), res)


def e5(args):
    """Heat: repeat 4 batched questions on a 2k-token cached state for N minutes."""
    model, tok, ids = load_model(args.model)
    qs = load_questions(E1_SUBJECTS, 1)
    state = filler_state(tok, 2048)
    pre = render(tok, state, qs[0])[0]
    sufs = [render(tok, state, q)[1] for q in qs]
    cache = prefill(model, pre)
    per_minute, end = [], time.time() + 60 * args.minutes
    while time.time() < end:
        stop, ms = time.time() + 60, []
        while time.time() < stop:
            t = time.perf_counter()
            batch_suffixes(model, cache, sufs, ids)
            ms.append((time.perf_counter() - t) * 1000)
        per_minute.append(round(statistics.median(ms), 1))
        print(f"minute {len(per_minute)}: p50 {per_minute[-1]} ms")
    save(f"e5_{args.model}", {"model": args.model, "p50_ms_per_minute": per_minute})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["e1", "e2", "e3", "e4", "e5", "acc"])
    ap.add_argument("--model", default="0.8b-8", choices=list(MODELS))
    ap.add_argument("--models", nargs="+", default=list(MODELS))
    ap.add_argument("--state-tokens", nargs="+", type=int, default=[512, 2048, 8192])
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--minutes", type=int, default=10)
    args = ap.parse_args()
    {"e1": e1, "e2": e2, "e3": e3, "e4": e4, "e5": e5, "acc": acc}[args.exp](args)


if __name__ == "__main__":
    main()
