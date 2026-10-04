"""General answering (M5): any Choice / Score / Noul question about any input, with Qwen3.5 (MLX).

One mechanism for all three types: the answers become lettered options (A, B, ...), the state is
read once, and each question is read on a copy of that state in two option orders (given and
reversed). The two orders are averaged; disagreement between them feeds the "not decided" flag.
Calibration (temperature and "not decided" threshold per question type) comes from
engine/models/general_calib.json, fitted by experiments/m5-general/gen.py; without it T = 1.
"""
import copy
import hashlib
import json
import threading
from pathlib import Path

import numpy as np

SYSTEM = "You answer multiple-choice questions about the input. Reply with only the letter of the correct option."
SPLIT = "<<<SPLIT>>>"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_STATE_TOKENS = 4000
CACHE_LIMIT = 2 * 1024 ** 3
DEFAULT_Q = {"choice": "Which option best fits the input?",
             "score": "Rate the input on this scale.",
             "noul": "Is this true for the input?"}


class InputTooLong(ValueError):
    pass


class TooManyOptions(ValueError):
    pass


def text(x) -> str:
    """Strings as they are; objects as compact JSON (keys kept in order)."""
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def options_for(qtype: str, q: dict):
    """(keys, option texts) in the given order. Keys are what the answer is reported under."""
    crit = q.get("criteria")
    if qtype == "choice":
        keys = list(crit)
        return keys, [f"{k}: {text(crit[k])}" if crit[k] is not None else k for k in keys]
    if qtype == "score":
        return [str(i) for i in range(len(crit))], [text(c) for c in crit]
    crit = crit or {}
    return ["true", "false"], [f"True: {text(crit['true'])}" if crit.get("true") is not None else "True",
                               f"False: {text(crit['false'])}" if crit.get("false") is not None else "False"]


def question_text(qtype: str, q: dict) -> str:
    return text(q["instructions"]) if q.get("instructions") is not None else DEFAULT_Q[qtype]


def finalize(qtype: str, orders: list, calib: dict) -> dict:
    """Average the orders (already in key order), apply the type's temperature, set the flag.
    Flag = top options of the orders differ (unless the type sets flag_disagree false: Score levels flip
    in 72-98% of M5 items), or top p < tau, or (Score) the orders' expected levels differ by more than
    order_gap of the scale."""
    c = (calib or {}).get(qtype, {})
    T, tau = float(c.get("T", 1.0)), float(c.get("tau", 0.0))
    o = np.array(orders)
    p = np.mean(o, axis=0)
    z = np.log(np.clip(p, 1e-9, 1)) / T
    p = np.exp(z - z.max())
    p /= p.sum()
    disagree = len(orders) > 1 and len({int(np.argmax(x)) for x in orders}) > 1
    lv = np.arange(o.shape[1])
    gap = float(np.ptp(o @ lv) / max(len(lv) - 1, 1)) if len(orders) > 1 else 0.0
    nd = (disagree and c.get("flag_disagree", True)) or p.max() < tau or gap > float(c.get("order_gap", np.inf))
    return {"p": p, "disagree": bool(disagree), "order_gap": gap, "not_decided": bool(nd), "T": T, "tau": tau}


class General:
    def __init__(self, repo: str, calib_path=None, orders: int = 2):
        import mlx.core as mx
        from mlx_lm import load
        self.mx, self.repo = mx, repo
        model, self.tok = load(repo)
        self.model = model
        lm = getattr(model, "language_model", model)       # Qwen3.5 nests the text model
        self.backbone = lm.model
        self.head = (lm.model.embed_tokens.as_linear if lm.args.tie_word_embeddings else lm.lm_head)
        self.letter_ids = [self.tok.encode(L, add_special_tokens=False)[0] for L in LETTERS]
        mx.set_cache_limit(CACHE_LIMIT)
        self.lock = threading.Lock()
        self.calib, raw = {}, b""
        if calib_path and Path(calib_path).exists():
            raw = Path(calib_path).read_bytes()
            self.calib = json.loads(raw)
        self.orders = int(self.calib.get("orders", orders))
        self.version = hashlib.sha256(repo.encode() + raw).hexdigest()[:12]

    # ---------- prompt ----------
    def _render(self, state_text: str, qtext: str, opts: list):
        body = "\n".join(f"{L}. {o}" for L, o in zip(LETTERS, opts))
        user = f"Input:\n{state_text}\n\n{SPLIT}Question: {qtext}\n{body}\nAnswer with the letter only."
        full = self.tok.apply_chat_template(
            [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            tokenize=False, add_generation_prompt=True, enable_thinking=False)
        pre, suf = full.split(SPLIT)
        return self.tok.encode(pre, add_special_tokens=False), self.tok.encode(suf, add_special_tokens=False)

    # ---------- model ----------
    def _prefill(self, tokens):
        from mlx_lm.models.cache import make_prompt_cache
        cache = make_prompt_cache(self.model)
        self.backbone(self.mx.array(tokens)[None], cache)
        self.mx.eval([a for c in cache for a in (c.state if isinstance(c.state, (list, tuple)) else [c.state])
                      if a is not None])
        return cache

    def _letters(self, cache, suffix, n):
        """Probabilities over the first n letters + the share of all probability they hold."""
        mx = self.mx
        h = self.backbone(mx.array(suffix)[None], copy.deepcopy(cache))[0, -1]
        lp = self.head(h).astype(mx.float32)
        lp = lp - mx.logsumexp(lp, axis=-1, keepdims=True)
        sel = lp[mx.array(self.letter_ids[:n])]
        probs, mass = mx.softmax(sel, axis=-1), mx.exp(sel).sum()
        mx.eval(probs, mass)
        return np.array(probs), float(mass)

    def raw(self, state, questions: dict) -> dict:
        """Per question: key list, per-order probabilities (in key order) and letter masses.
        questions = {name: (qtype, question_dict)}. Raises InputTooLong / TooManyOptions."""
        state_text = text(state)
        with self.lock:
            pre = None
            out = {}
            for name, (qtype, q) in questions.items():
                keys, opts = options_for(qtype, q)
                if len(opts) > len(LETTERS):
                    raise TooManyOptions(f"{name}: {len(opts)} options (max {len(LETTERS)})")
                qtext = question_text(qtype, q)
                if pre is None:
                    pre = self._render(state_text, qtext, opts)[0]
                    if len(pre) > MAX_STATE_TOKENS:
                        raise InputTooLong(f"input is {len(pre)} tokens (max {MAX_STATE_TOKENS})")
                    cache = self._prefill(pre)
                orders, masses = [], []
                for k in range(self.orders):
                    idx = list(range(len(opts))) if k == 0 else list(reversed(range(len(opts))))
                    suf = self._render(state_text, qtext, [opts[i] for i in idx])[1]
                    p, m = self._letters(cache, suf, len(opts))
                    back = np.empty(len(opts))
                    back[idx] = p                          # map letter positions back to key order
                    orders.append(back)
                    masses.append(m)
                out[name] = {"type": qtype, "keys": keys, "orders": [o.tolist() for o in orders],
                             "mass": masses, "state_tokens": len(pre)}
            return out

    def answer(self, state, questions: dict) -> dict:
        """raw() + calibration: per question {keys, p, disagree, not_decided, T, tau, mass, state_tokens}."""
        res = self.raw(state, questions)
        for r in res.values():
            r.update(finalize(r["type"], r["orders"], self.calib))
        return res
