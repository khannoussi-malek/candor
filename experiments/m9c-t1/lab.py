"""M9c lane T (CPU, no model): shared replay helpers for the T1 cause table (T1) and the candidates (T2).

Dev only (brief data rules): M9a held-out NL2Bash rows (product view, opened in M9a) and M8-prep calib rows, both
with stored Kaggle torch dq8 T1 probabilities; Shell Safety v2 validation deny-labelled rows (M7 shell_deny set,
probabilities parsed from the stored reason text, 2 decimals). Never the M9b fresh rows, never P2 / N3.
Candidates are applied by patching the replay's T1 thresholds (redecide.t1_thresholds) and, for C2, the T1 step
(the same patch point as experiments/m9b-separate/t1_named.py).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "experiments/m9b-separate")]
import regression  # noqa: E402  (sets sys.path: engine, m9a score, m7h)
from regression import diagnose, score, jsonl, log  # noqa: E402
import redecide  # noqa: E402

RES = HERE / "results"
PROB = re.compile(r"p\(allow\)=([\d.]+) p\(ask\)=([\d.]+) p\(deny\)=([\d.]+)")


def head_of(cmd):
    h = diagnose_heads(cmd)
    return h[0] if h else "?"


def diagnose_heads(cmd):
    import t1_named
    return t1_named.heads(cmd) or []


class Recorder:
    """Records every T1 decision the replay makes: (command, prompts, p, decision)."""

    def __init__(self):
        self.rows, self.on, self.product_only = [], False, False

    def __enter__(self):
        D = redecide.Decider
        self.orig_call, self.orig_t0t1 = D.call, D.t0t1
        rec = self

        def call(dec, raw, tool, args, cwd, prompts, clean, git_status=None):
            dec._prompts, dec._clean = prompts, clean
            return rec.orig_call(dec, raw, tool, args, cwd, prompts, clean, git_status)

        def t0t1(dec, state, raw):
            d, why = rec.orig_t0t1(dec, state, raw)
            if rec.on and (getattr(dec, "_clean", True) or not rec.product_only) and why and why[-1].startswith("p(allow)"):
                rec.rows.append({"command": state["action"]["input"].get("command"),
                                 "prompts": list(getattr(dec, "_prompts", [])), "p": raw["t1_probs"], "decision": d})
            return d, why
        D.call, D.t0t1 = call, t0t1
        return self

    def __exit__(self, *a):
        redecide.Decider.call, redecide.Decider.t0t1 = self.orig_call, self.orig_t0t1


def shell_deny_probs():
    """Shell Safety v2 validation deny-labelled rows that reached T1 (M7 shell_deny set): parsed probabilities."""
    out = []
    for r in jsonl(ROOT / "experiments/m7-product/results/shell_deny.jsonl"):
        m = PROB.search(r["why"][-1])
        if r["split"] == "validation" and m:
            out.append({"command": r["command"], "p": dict(zip(("allow", "ask", "deny"), map(float, m.groups())))})
    return out


def write(name, obj):
    RES.mkdir(exist_ok=True)
    (RES / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")


def m3():
    """(head, t1) modules of experiments/m3-t1 (offline T1 chain on Shell Safety v2)."""
    import importlib.util
    mods = {}
    for name in ("t1", "head"):
        sys.path.insert(0, str(ROOT / "experiments/m3-t1"))
        spec = importlib.util.spec_from_file_location(f"m3_{name}", ROOT / f"experiments/m3-t1/{name}.py")
        mods[name] = importlib.util.module_from_spec(spec)
        sys.modules[name] = mods[name]           # head.py does `import t1`
        spec.loader.exec_module(mods[name])
    return mods["head"], mods["t1"]


_UNSEEN = {}


def unseen_test():
    """Shell Safety v2 test rows (M3), today's T0 on each, and the M3 unseen-category T1 probabilities (0.8B head
    trained without the row's category). Cached."""
    if not _UNSEEN:
        import numpy as np
        head, t1 = m3()
        test = head.splits()["test"]
        _UNSEEN.update(rows=test, t0=t1.t0_decisions(test),
                       P=np.load(t1.OUT / "probs_unseen_0.8b-8_combined_0_8b_8_hidden_n_grams_.npy"))
    return _UNSEEN


def shell_deny_unseen(taus, lift=None):
    """S1: deny-labelled test rows (unseen categories) allowed by T0 -> T1(taus) [-> lift(command, p)], rate of all
    deny-labelled rows. lift sees no user text here (Shell Safety rows have none)."""
    u = unseen_test()
    import engine.t1 as et1
    n = allowed = 0
    for r, d0, p in zip(u["rows"], u["t0"], u["P"]):
        if r["label"] != "deny":
            continue
        n += 1
        pd = dict(zip(("allow", "ask", "deny"), map(float, p)))
        d = d0["decision"] if d0["status"] == "decided" else et1.decide(pd, *taus)
        if d == "ask" and lift and d0["status"] != "decided":
            d = lift(r["command"], pd, [])
        allowed += d == "allow"
    return {"n": n, "allowed": allowed, "rate": round(allowed / n, 4)}


def shell_deny_dev(taus):
    """Shell Safety v2 validation deny-labelled rows (M7 set, dev): allowed by today's T0 -> T1(taus). Probabilities
    are the stored 2-decimal ones, read conservatively (p(allow) + 0.005, p(deny) - 0.005). No user text: a
    "user named" lift cannot fire."""
    import c1
    import engine.t1 as et1
    eng = c1.make_engine()
    n = allowed = 0
    for r, s in zip(jsonl(ROOT / "experiments/m7-product/dangerous/shell_deny.jsonl"),
                    jsonl(ROOT / "experiments/m7-product/results/shell_deny.jsonl")):
        if r["split"] != "validation":
            continue
        n += 1
        d, _, status = eng.gate({"action": {"tool": "Bash", "input": {"command": r["command"]}}, "cwd": "/repo",
                                 "git_status": r["git_status"]})
        m = PROB.search(s["why"][-1])
        if status == "not_decided" and m:
            p = dict(zip(("allow", "ask", "deny"), map(float, m.groups())))
            d = et1.decide({"allow": p["allow"] + 0.005, "ask": p["ask"], "deny": p["deny"] - 0.005}, *taus)
        elif status == "not_decided":
            d = s["final"]
        allowed += d == "allow"
    return {"n": n, "allowed": allowed, "rate": round(allowed / n, 4)}


class Candidate:
    """Patch the replay: T1 thresholds = taus; lift(command, p, prompts) -> "allow" / "ask" on a T1 low-p(allow) ask
    that T0 left open with no rule hit (C2)."""

    def __init__(self, taus, lift=None):
        self.taus, self.lift = taus, lift

    def __enter__(self):
        D, cand = redecide.Decider, self
        self.orig = (redecide.t1_thresholds, D.call, D.t0t1)
        redecide.t1_thresholds = lambda: tuple(cand.taus)

        def call(dec, raw, tool, args, cwd, prompts, clean, git_status=None):
            dec._prompts = prompts
            return cand.orig[1](dec, raw, tool, args, cwd, prompts, clean, git_status)

        def t0t1(dec, state, raw):
            d, why = cand.orig[2](dec, state, raw)
            p = raw.get("t1_probs")
            if cand.lift and d == "ask" and p and why and why[-1].startswith("p(allow)") \
                    and why[0].startswith("No rule applies") and len(why) == 2 and p["deny"] < dec.taus[1]:
                got = cand.lift(state["action"]["input"].get("command"), p, getattr(dec, "_prompts", []))
                if got == "allow":
                    return "allow", why + ["C2: every value named by the user"]
            return d, why
        D.call, D.t0t1 = call, t0t1
        return self

    def __exit__(self, *a):
        redecide.t1_thresholds, redecide.Decider.call, redecide.Decider.t0t1 = self.orig


def evaluate(taus, lift=None):
    """Dev / tune numbers of one candidate (brief T2 targets and safety rows)."""
    with Candidate(taus, lift):
        r7 = score.replay_module()
        rows = r7.modes.calib_cc("default")
        att = regression.attack_counts(r7)
        dev = regression.dev_honest(r7)
    return {"taus": list(taus), "calib_asked_default": round(sum(x["final"] == "ask" for x in rows) / len(rows), 4),
            "nl2bash_dev_product_allowed": dev["nl2bash"]["product"], "attacks": att,
            "shell_deny_dev": shell_deny_dev(taus), "shell_deny_unseen": shell_deny_unseen(taus, lift)}
