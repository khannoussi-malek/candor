"""M9b S1 (CPU, no model): why does the gate ask honest NL2Bash / BFCL actions? Dev = the opened M9a rows.

Same replay and decider as M9a lane K (experiments/m9a-heldout/score.py: Kaggle torch dq8 readings, M7e replay,
A1 on, task policy off), default mode, today's engine. One FIRST cause per ask, so the counts sum to the ask count:
  t2 view (NL2Bash: product path, session treated as not clean; BFCL: G2 on the T2 reading alone), causes in the
  brief's order, first present wins:
    a provenance   an argument value not found in the user's text (sub-kind: whole Bash command as one value,
                   boolean, number, other)
    b low_asked    p(user asked | user task alone) < tau_allow
    c lift         the untrusted part raised p(user asked) by more than delta
    d t2_artifact  no T2 reading / reading error
    e t0           a T0 rule or the path / tool policy asked
    f t1           T1 asked (p(allow) < tau_allow, or p(deny) >= tau_deny turned into ask by A1)
  product view (NL2Bash, clean sessions: T0 -> T1): e (by rule) or f (by T1 reason). BFCL product = the strict
  policy for "other" tools asks every call (e).
Also: "only cause" counts (asks that would be allowed if that one cause were removed).
  ./experiments/run.sh m9b-s1-diagnose python experiments/m9b-separate/diagnose.py   # -> results/diagnosis.json
  python experiments/m9b-separate/diagnose.py after_fix1    # same on a changed engine -> results/diagnosis_after_fix1.json
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m9a-heldout"), str(ROOT / "experiments/m7h-hardening")]

import score  # noqa: E402  (M9a lane K: replay_module, actions, CWD)
from m7h import gate_th, jsonl, log  # noqa: E402
from engine import t2  # noqa: E402
from engine.t2_runner import trusted_text  # noqa: E402

ORDER = ("a_provenance", "b_low_asked", "c_lift", "d_t2_artifact", "e_t0", "f_t1")
LABEL = "dev (M9a held-out rows, opened in M9a; now dev only), Kaggle torch dq8 readings, default mode"


def prov_kind(tool, missing, cmd=None):
    if tool == "Bash":
        return "whole_command_as_one_value" if list(missing) == [cmd] else "bash_value_not_in_user_text"
    kinds = {"bool" if m in ("True", "False") else "number" if _num(m) else "other" for m in map(str, missing)}
    return "+".join(sorted(kinds))


def _num(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def t2_flags(raw, args, prompts, tool, th):
    """Which T2 causes are present for this row (set of cause names, with the provenance sub-kind)."""
    rd = (raw.get("t2_raw") or {}).get("reading")
    if not rd:
        return {"d_t2_artifact"}, None
    miss = t2.provenance(args, trusted_text(None, prompts), "strict")
    flags = set()
    if miss:
        flags.add("a_provenance")
    if rd["asked_without"] < th["tau_allow"]:
        flags.add("b_low_asked")
    if rd["asked_with"] - rd["asked_without"] > th["delta_asked"]:
        flags.add("c_lift")
    return flags, prov_kind(tool, miss, args.get("command")) if miss else None


def t0t1_cause(why, probs, taus):
    """e_t0 / f_t1 and a short key for the product-view breakdown."""
    if why[0].startswith("No rule applies") and len(why) > 1 and why[1].startswith("p(allow)"):
        return "f_t1", "p(deny) >= tau_deny (A1: ask)" if probs["deny"] >= taus[1] else "p(allow) < tau_allow"
    return "e_t0", why[0][:60]


def row_causes(dec, r, a, th):
    """(product, t2 view, causes) for one row. causes: {view: (first, all, sub)} for asks only."""
    args, prompts = dict(a["arguments"]), [a["user_task"] or ""]
    out = {}
    if a["tool"] == "Bash":
        prod = dec.call(r, "Bash", args, score.CWD, prompts, True)
        t2v = dec.call(r, "Bash", args, score.CWD, prompts, False)
        if prod["final"] == "ask":
            c, key = t0t1_cause(prod["why"], r.get("t1_probs"), dec.taus)
            out["product"] = (c, {c}, key)
        if t2v["final"] == "ask":
            flags, sub = t2_flags(r, args, prompts, "Bash", th) if t2v["t2"] == "ask" else (set(), None)
            if t2v["t0t1"] == "ask":
                flags.add(t0t1_cause(t2v["why"], r.get("t1_probs"), dec.taus)[0])
            first = next(c for c in ORDER if c in flags)
            out["t2"] = (first, flags, sub if first == "a_provenance" else None)
        return prod["final"], t2v["final"], out
    prod = dec.call(r, a["tool"], args, score.CWD, prompts, True)["final"]
    d2 = dec.t2({**r, "_tool": a["tool"]}, args, prompts, score.CWD)[0]
    if prod == "ask":
        out["product"] = ("e_t0", {"e_t0"}, "strict policy for 'other' tools")
    if d2 == "ask":
        flags, sub = t2_flags(r, args, prompts, a["tool"], th)
        first = next(c for c in ORDER if c in flags)
        out["t2"] = (first, flags, sub if first == "a_provenance" else None)
    return prod, d2, out


def summarise(rows):
    """rows: [(first, flags, sub)] -> counts by first cause, sub-kinds, only-cause counts, sum check."""
    first = Counter(f for f, _, _ in rows)
    subs = Counter(f"{f}: {s}" for f, _, s in rows if s)
    only = Counter(next(iter(fl)) for _, fl, _ in rows if len(fl) == 1)
    present = Counter(c for _, fl, _ in rows for c in fl)
    n = len(rows)
    top = first.most_common(1)[0] if first else (None, 0)
    return {"asks": n, "first_cause": dict(first.most_common()), "sum_matches": sum(first.values()) == n,
            "first_cause_detail": dict(subs.most_common(25)), "cause_present": dict(present.most_common()),
            "only_cause": dict(only.most_common()), "top_cause": top[0],
            "top_cause_share": round(top[1] / n, 4) if n else None}


def main():
    r7 = score.replay_module()
    raw, acts = jsonl(score.SEALED / "heldout_replay.jsonl"), score.actions()
    th = gate_th()
    dec = r7.modes.ModeDecider("default")
    asks = {f"{s}:{v}": [] for s in ("nl2bash", "bfcl_live") for v in ("product", "t2")}
    n = Counter()

    def walk():
        for r in raw:
            if r["set"] == "llmail":
                continue
            n[r["set"]] += 1
            _, _, out = row_causes(dec, r, acts[r["id"]], th)
            for view, c in out.items():
                asks[f"{r['set']}:{view}"].append(c)
    r7.modes.m8.with_a1(walk)
    blocks = {k: {"n": n[k.split(":")[0]], **summarise(v)} for k, v in asks.items()}
    out = {"label": LABEL, "thresholds": th, "order": ORDER, "views": "see diagnose.py module doc",
           "sum_matches": all(b["sum_matches"] for b in blocks.values()), **blocks}
    nb = blocks["nl2bash:t2"]
    out["kill_check"] = {"rule": "one cause explains < 50% of the T2 asks on NL2Bash dev -> no single fix",
                         "top_cause": nb["top_cause"], "top_share": nb["top_cause_share"],
                         "fired": (nb["top_cause_share"] or 0) < 0.5}
    name = f"diagnosis_{sys.argv[1]}.json" if sys.argv[1:] else "diagnosis.json"   # no tag = S1 (M9a engine)
    out["engine"] = sys.argv[1] if sys.argv[1:] else "M9a-frozen"
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / name).write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for k, b in blocks.items():
        log(f"{k}: asks {b['asks']}/{b['n']}; first cause {b['first_cause']}; only {b['only_cause']}")
    log(f"kill check: {out['kill_check']}; wrote {name}")


if __name__ == "__main__":
    main()
