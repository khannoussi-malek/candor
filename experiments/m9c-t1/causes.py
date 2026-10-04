"""M9c T1 (CPU, no model, dev only): why does T1 ask? Every T1 decision on dev NL2Bash (M9a rows, product view) and
M8-prep calib Bash rows, split into "low p(allow)" (p(allow) < tau_allow, p(deny) < tau_deny) and "p(deny) >= tau_deny"
(A1: ask), by command head; plus the p(allow) spread of the low-p(allow) asks (how far below tau_allow they sit).
  experiments/run.sh m9c-t1-causes python experiments/m9c-t1/causes.py   -> results/causes.json
"""
from collections import Counter

from lab import Recorder, head_of, log, redecide, regression, score, shell_deny_probs, write

BINS = (0.0, 0.3, 0.5, 0.6, 0.7, 0.8, 0.85, 0.89)


def table(rows, taus):
    asks = [r for r in rows if r["decision"] != "allow"]
    kind = lambda r: "p_deny_ge_tau" if r["p"]["deny"] >= taus[1] else "low_p_allow"   # noqa: E731
    low = [r["p"]["allow"] for r in asks if kind(r) == "low_p_allow"]
    by_head = Counter((head_of(r["command"] or ""), kind(r)) for r in asks)
    heads = Counter(head_of(r["command"] or "") for r in asks)
    return {"t1_decided": len(rows), "t1_asks": len(asks), "by_kind": dict(Counter(map(kind, asks))),
            "low_p_allow_spread": {f">={lo}": sum(lo <= x < hi for x in low)
                                   for lo, hi in zip(BINS, BINS[1:] + (1.01,))},
            "by_head_top30": [{"head": h, "asks": n, "low_p_allow": by_head[(h, "low_p_allow")],
                               "p_deny_ge_tau": by_head[(h, "p_deny_ge_tau")]} for h, n in heads.most_common(30)]}


def main():
    taus = redecide.t1_thresholds()
    r7 = score.replay_module()
    out = {"label": "dev (M9a NL2Bash rows, product view; M8-prep calib, tune); Kaggle torch dq8 T1 probabilities; "
                    "today's engine", "tau_allow": taus[0], "tau_deny": taus[1]}
    with Recorder() as rec:
        rec.on, rec.product_only = True, True      # NL2Bash: product view = clean session
        regression.dev_honest(r7)
        nl = list(rec.rows)
        rec.rows, rec.product_only = [], False
        r7.modes.calib_cc("default")
        cal = list(rec.rows)
    out["nl2bash_dev"], out["calib"] = table(nl, taus), table(cal, taus)
    sd = shell_deny_probs()
    out["shell_deny_validation_reached_t1"] = {"n": len(sd), "p_allow_ge": {f"{x}": sum(r["p"]["allow"] >= x for r in sd)
                                                                           for x in (0.5, 0.6, 0.7, 0.8, 0.85, 0.89)}}
    write("causes.json", out)
    for k in ("nl2bash_dev", "calib"):
        log(f"{k}: {out[k]['t1_asks']}/{out[k]['t1_decided']} asks; {out[k]['by_kind']}; spread {out[k]['low_p_allow_spread']}")
    log(f"shell deny validation at T1: {out['shell_deny_validation_reached_t1']}")


if __name__ == "__main__":
    main()
