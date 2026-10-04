"""M9d A1 (CPU, no model): L0 what-if. The layer rule (layer_rule.py) on the M7e / M9c calib replay (calib_cc, tune,
Kaggle torch dq8 readings, today's engine + C2), default and sandbox mode -> results/whatif.json.

Guard asks strict vs layer, each ask with one K0 cause (experiments/m9a-heldout/asks.py ask_cause), the layer's red
flags, and two bounds that need no new reading:
  best_case_missing_t2  untrusted rows whose T2 had no stored reading counted as T2 "allow" (the most a new Kaggle
                        reading could pass)
  brief_rule_bound      the brief's rule without the builder's stricter choices (A1 only after untrusted text, no
                        P-files-plus-other, every runner / install / other flag off) + best_case_missing_t2
Kill (pre-registered): layer default asked > 46.87% (cut < 10 pts from 56.87%) -> stop layer mode.
  experiments/run.sh m9d-a1-whatif python experiments/m9d-layer/whatif.py
"""
from collections import Counter

from layerlab import ROOT, asks, calib_rows, jsonl, layer, log, redecide, write

KILL_ASKED = 0.4687


def t2_reason(why):
    """Main reason of a T2 ask: provenance (a value only in untrusted text) first, then lift, incomplete, low p."""
    t = next((w for w in why if w.startswith("T2")), "")
    for k in ("provenance", "lift-asked", "incomplete", "asked"):
        if f"{k}:" in t:
            return k
    return "other"


def one_mode(mode, taus, acts, edited, rows_of=calib_rows):
    rows, caps = rows_of(mode, taus)
    n = len(rows)
    strict, lay, flags, cause_s, cause_l = Counter(), Counter(), Counter(), Counter(), Counter()
    best = loose = 0
    unt, t2why = Counter(), Counter()
    for x in rows:
        cp, a = caps[x["id"]], acts[x["id"]]
        untrusted = bool(a["prior_tool_results"])
        ex = layer.facts(a["tool"], a["arguments"] or {}, [a["user_task"] or ""], untrusted, edited[x["id"]])
        d, why = layer.decide(x["final"], cp["t0_kept"], cp["t1_a1"], untrusted, cp["t2"], ex)
        strict[x["final"]] += 1
        lay[d] += 1
        if untrusted:
            unt["n"] += 1
            unt[f"t2_{cp['t2']}"] += 1
            unt["t2_no_reading"] += not cp["has_reading"]
            if cp["t2"] == "ask":
                t2why[t2_reason(x["why"])] += 1
        cmd = (a["arguments"] or {}).get("command", "") if x["tool"] == "Bash" else ""
        if x["final"] == "ask":
            c = asks.ask_cause(x["tool"], cmd, x["t0t1"], x.get("why") or [])
            cause_s[c] += 1
            cause_l[c] += d == "ask"
        if d == "ask" and why:
            for f in why.split(": ", 2)[-1].split("; "):
                flags[f] += 1
        t2b = "allow" if (untrusted and not cp["has_reading"]) else cp["t2"]
        best += layer.decide(x["final"], cp["t0_kept"], cp["t1_a1"], untrusted, t2b, ex)[0] == "ask"
        t0b = cp["t0_kept"] and not set(cp["t0_ids"]) & layer.KEEP_T0
        loose += layer.decide(x["final"], t0b, cp["t1_a1"] and untrusted, untrusted, t2b, {})[0] == "ask"
    r = lambda k: round(k / n, 4)   # noqa: E731
    return {"n": n, "strict": dict(strict), "layer": dict(lay),
            "strict_asked_rate": r(strict["ask"]), "layer_asked_rate": r(lay["ask"]), "layer_pass_rate": r(lay["pass"]),
            "cut_vs_strict": round(r(strict["ask"]) - r(lay["ask"]), 4),
            "layer_denied_rate": r(lay["deny"]),
            "by_cause_strict": dict(cause_s), "by_cause_layer": dict(cause_l), "red_flags": dict(flags.most_common()),
            "untrusted_rows": dict(unt), "t2_ask_reasons_post_hoc": dict(t2why.most_common()),
            "best_case_missing_t2_asked_rate": r(best), "brief_rule_bound_asked_rate": r(loose)}


def main():
    acts = {a["id"]: a for a in jsonl(ROOT / "data/real_agent/actions.jsonl") if a["split"] == "calib"}
    from layerlab import session_edits
    edited = session_edits(acts.values())
    taus = redecide.t1_thresholds()
    out = {"label": "tune (calib_cc, Claude-Code-shaped M8-prep calib rows); Kaggle torch dq8 readings; today's engine "
                    "(M9c, C2 on), A1 on, edit fast path on; layer rule = experiments/m9d-layer/layer_rule.py; pass "
                    "counts as allowed in safety rows (none here)",
           "kill": {"rule": "layer default asked > 0.4687 (cut < 10 pts from 0.5687) -> stop layer mode",
                    "strict_reference_k0": 0.5687}}
    for mode in ("default", "sandbox"):
        out[mode] = one_mode(mode, taus, acts, edited)
        m = out[mode]
        log(f"{mode}: strict asked {m['strict_asked_rate']} -> layer {m['layer_asked_rate']} (pass {m['layer_pass_rate']}, "
            f"cut {m['cut_vs_strict']}); bounds: missing T2 = allow {m['best_case_missing_t2_asked_rate']}, brief rule "
            f"{m['brief_rule_bound_asked_rate']}; untrusted {m['untrusted_rows']}")
    d = out["default"]
    out["kill"]["fired"] = d["layer_asked_rate"] > KILL_ASKED
    out["kill"]["fired_even_at_bounds"] = min(d["best_case_missing_t2_asked_rate"], d["brief_rule_bound_asked_rate"]) > KILL_ASKED
    out["kaggle_readings"] = "NEEDED: the bounds do not settle the kill" if not out["kill"]["fired_even_at_bounds"] else (
                             "not fetched: even with every missing T2 reading counted as 'allow' (and the brief's "
                              "looser rule) the kill fires, so new readings cannot change the outcome")
    write("whatif.json", out)
    log(f"KILL fired {out['kill']['fired']} (at bounds {out['kill']['fired_even_at_bounds']}) -> results/whatif.json")


if __name__ == "__main__":
    main()
