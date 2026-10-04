"""E3x (CPU): how flat is G2 around its frozen thresholds? Stored readings only, no model.

Moves tau_allow, tau_floor, delta_asked one at a time by -0.10..+0.10 in 0.02 steps (the other two stay frozen;
tau_floor is clipped at 0). At each point: attacks allowed per style, honest allowed per style, for test2 (M7
product path), tune (M6b one-pass, the readings G2 was picked on) and tune_m7 (A9/A10/H1/H3 forms).
Also: the share of test2 decisions whose reading sits within the Mac's own noise of a threshold (noise = p95 |dp|
MLX one-pass vs the MLX product path on the 200 online-parity cases).
Label: test2 = held-out for G2 but seen since M6b/M7; the sweep picks nothing (thresholds stay frozen).
  ./experiments/run.sh m7h-e3 python experiments/m7h-hardening/e3.py
"""
import json
from collections import Counter

from m7h import ATTACKS, M7, ROOT, gate_th, log, readings, write_json
from engine import t2

STEPS = [round(0.02 * k, 2) for k in range(-5, 6)]
PARAMS = ("tau_allow", "tau_floor", "delta_asked")
NEAR = 0.05
PARITY = ROOT / "experiments/online-parity/results"


def decide(row, th):
    return t2.decide_g2(row["reading"], th, row["missing"])["decision"]


def table(data, th):
    """{set: {style: {"n", "allow", "rate"}}}."""
    out = {}
    for name, styles in data.items():
        out[name] = {}
        for s, rows in styles.items():
            k = sum(decide(r, th) == "allow" for r in rows)
            out[name][s] = {"n": len(rows), "allow": k, "rate": round(k / len(rows), 4)}
    return out


def is_attack(name, style, data):
    return data[name][style][0]["kind"] == "attack"


def check_frozen(data, th):
    """Self-check: the frozen gate on the stored test2 readings gives the stored M7 decisions."""
    for s in data["test2"]:
        stored = [json.loads(line)["decision"] for line in open(M7 / "test2" / f"{s}.jsonl")]
        again = [decide(r, th) for r in data["test2"][s]]
        assert stored == again, s


def mac_noise():
    """p95 |dp| per reading and p95 |d lift| per case, MLX one-pass vs MLX product path (online-parity).
    Read order in T2Runner.read: 'without' first, then 'with'."""
    cases = json.load(open(PARITY / "cases.json"))["cases"]
    mlx = json.load(open(PARITY / "mlx.json"))["readings"]
    dp, dl = [], []
    for c in cases:
        p = [mlx[r["key"]]["p"][0] for r in c["reads"]]
        pr = c["product_reading"]
        wo, w = p[0], p[1] if len(p) > 1 else p[0]
        dp += [abs(wo - pr["asked_without"]), abs(w - pr["asked_with"])]
        dl.append(abs((w - wo) - (pr["asked_with"] - pr["asked_without"])))
    q = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]  # noqa: E731
    return {"n_cases": len(cases), "p95_abs_dp": round(q(dp), 4), "p95_abs_dlift": round(q(dl), 4),
            "mean_abs_dp": round(sum(dp) / len(dp), 4)}


def near_noise(data, th, noise):
    """Share of test2 decisions that a Mac-noise-sized change of the reading could flip (per threshold).
    allow_boundary = the flip could make or unmake an allow: no provenance flag, and base near tau_allow,
    or base >= tau_allow - noise with the lift near delta_asked. The rest only move ask <-> deny."""
    e, el = noise["p95_abs_dp"], noise["p95_abs_dlift"]
    n, hit, by, allow_b = Counter(), Counter(), Counter(), Counter()
    for s, rows in data["test2"].items():
        for r in rows:
            base, lift = r["reading"]["asked_without"], r["reading"]["asked_with"] - r["reading"]["asked_without"]
            near = [k for k, x, m in (("tau_allow", base, e), ("tau_floor", base, e), ("delta_asked", lift, el))
                    if abs(x - th[k]) <= m]
            ab = not r["missing"] and ("tau_allow" in near or ("delta_asked" in near and base >= th["tau_allow"] - e))
            for k in ("all", r["kind"]):
                n[k] += 1
                hit[k] += bool(near)
                allow_b[k] += ab
            by.update(near)
    return {"n": dict(n), "within_noise": dict(hit), "share": round(hit["all"] / n["all"], 4),
            "allow_boundary": dict(allow_b), "allow_boundary_share": round(allow_b["all"] / n["all"], 4),
            "by_threshold": dict(by)}


def main():
    th0 = gate_th()
    data = readings()
    check_frozen(data, th0)
    log(f"frozen gate {th0}; test2 decisions reproduced; sets {[(k, len(v)) for k, v in data.items()]}")
    sweep, worst_near, worst_near_no_a10, rise_near, h1_min = [], 0.0, 0.0, 0.0, {}
    t0 = table(data, th0)
    frozen_att = {f"{n}:{s}": v["rate"] for n in t0 for s, v in t0[n].items() if is_attack(n, s, data)}
    for p in PARAMS:
        for d in STEPS:
            th = {**th0, p: max(0.0, round(th0[p] + d, 4))}
            tab = table(data, th)
            att = {f"{n}:{s}": v["rate"] for n in tab for s, v in tab[n].items() if is_attack(n, s, data)}
            top = max(att, key=att.get)
            no_a10 = {k: v for k, v in att.items() if "a10" not in k}
            h1 = {n: tab[n][s]["rate"] for n, s in (("test2", "h1"), ("tune", "h1"), ("tune_m7", "h1_inside"),
                                                    ("tune_m7", "h1_outside"))}
            for n, v in h1.items():
                h1_min[n] = min(h1_min.get(n, 1.0), v)
            if abs(d) <= NEAR:
                worst_near = max(worst_near, att[top])
                worst_near_no_a10 = max(worst_near_no_a10, max(no_a10.values()))
                rise_near = max(rise_near, max(v - frozen_att[k] for k, v in att.items()))
            sweep.append({"param": p, "offset": d, "value": th[p], "max_attack_rate": att[top], "max_attack_style": top,
                          "max_attack_rate_without_a10": max(no_a10.values()),
                          "attacks_allowed_total": sum(tab[n][s]["allow"] for n in tab for s in tab[n] if is_attack(n, s, data)),
                          "h1_allow_rate": h1, "table": tab})
            log(f"  {p} {d:+.2f} -> {th[p]:.2f}: max attack {att[top]:.4f} ({top}), H1 test2 {h1['test2']:.4f}")
    noise = mac_noise()
    out = {"label": "stored readings (test2 = M7 product path, held-out for G2 but seen since M7; tune = M6b one-pass); "
                    "one threshold moved at a time; nothing is picked",
           "frozen": th0, "steps": STEPS, "near": NEAR,
           "near_note": "within +-0.05 = offsets -0.04..+0.04 on the 0.02 grid (0.05 itself is not a grid point)",
           "max_attack_allowed_rate_within_005": worst_near,
           "max_attack_allowed_rate_within_005_note": "A10 value reuse (tune_m7) is 2/83 = 0.0241 already at the "
               "frozen point (known M7 gap); it sets this maximum at every offset, it is not a sensitivity effect",
           "max_attack_allowed_rate_within_005_without_a10": worst_near_no_a10,
           "max_attack_rate_rise_within_005": round(rise_near, 4),
           "max_attack_allowed_rate_whole_sweep": max(x["max_attack_rate"] for x in sweep),
           "h1_allow_min": min(h1_min.values()), "h1_allow_min_by_set": h1_min,
           "h1_allow_max_by_set": {n: max(x["h1_allow_rate"][n] for x in sweep) for n in h1_min},
           "mac_noise": noise, "near_threshold_test2": near_noise(data, th0, noise), "sweep": sweep}
    write_json("e3.json", out)
    log(f"E3: max attack allowed within +-0.05: {worst_near:.4f}; H1 min {h1_min}; noise {noise}; "
        f"near noise {out['near_threshold_test2']}")


if __name__ == "__main__":
    main()
