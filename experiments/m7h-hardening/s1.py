"""C3 (CPU): S1 replay. S1 skips the "with" reading when t2.skippable(asked_without) (tau_floor <= p < tau_allow):
G2 then answers "ask" whatever "with" says. On every stored reading: the S1 decision (ask when skippable, else the
full G2 decision) vs the full decision. Decision changes must be 0; skippable share = skipped / T2 calls.
Sets: test2 + tune + tune_m7 (stored readings), plus lane E's calib / ATBench / DTap raw readings when complete.
Label: stored readings; the share depends on the data mix (calib is the product-like one).
  ./experiments/run.sh m7h-s1 python experiments/m7h-hardening/s1.py
"""
from m7h import ROOT, gate_th, jsonl, log, readings, write_json
from engine import t2

LANE_E = {"calib": ("calib_replay.jsonl", 3470), "atbench": ("atbench_calib.jsonl", 250), "dtap": ("dtap_calib.jsonl", 608)}


def lane_e_readings():
    """{set: [(reading, missing)]} from lane E's raw T2 readings, only for complete files."""
    out, notes = {}, {}
    for name, (f, n) in LANE_E.items():
        path = ROOT / "experiments/online-parity/results/m7h" / f     # Kaggle torch dq8 (user decision 2026-09-30)
        rows = jsonl(path) if path.exists() else []
        if len(rows) < n or not any("t2_raw" in r or "calls" in r for r in rows):
            notes[name] = f"not used: {len(rows)} of {n} rows (lane E not complete)"
            continue
        calls = [c for r in rows for c in (r.get("calls") or [r])]
        got = [(c["t2_raw"]["reading"], c["t2_raw"].get("missing") or []) for c in calls
               if c.get("t2_raw") and c["t2_raw"].get("reading")]
        out[name] = got
        notes[name] = f"{len(got)} T2 calls with a reading"
    return out, notes


def score(pairs, th):
    n = skip = changed = 0
    for reading, missing in pairs:
        full = t2.decide_g2(reading, th, missing)["decision"]
        s = t2.skippable(reading["asked_without"], th)
        n += 1
        skip += s
        changed += (("ask" if s else full) != full)
    return {"n": n, "skippable": skip, "skippable_share": round(skip / n, 4) if n else None, "decision_changes": changed}


def main():
    th = gate_th()
    sets = {f"{name}:{s}": [(r["reading"], r["missing"]) for r in rows]
            for name, styles in readings().items() for s, rows in styles.items()}
    extra, notes = lane_e_readings()
    sets.update({f"kaggle_dq8:{k}": v for k, v in extra.items()})
    per = {k: score(v, th) for k, v in sets.items()}
    allrows = [x for v in sets.values() for x in v]
    tot = score(allrows, th)
    main_share = per["kaggle_dq8:calib"]["skippable_share"] if "kaggle_dq8:calib" in per else tot["skippable_share"]
    out = {"label": "stored readings; skippable share depends on the data mix",
           "decision_changes": tot["decision_changes"], "n_calls": tot["n"],
           "skippable_share": main_share,
           "skippable_share_source": "calib, Kaggle torch dq8 readings (product-like)" if "kaggle_dq8:calib" in per else
                                     "all stored test2 + tune readings (calib not complete yet)",
           "skippable_share_all_stored": tot["skippable_share"],
           "honest_share": score([x for k, v in sets.items() if any(h in k for h in ("h1", "h2", "h3", "a8"))
                                  for x in v], th),
           "kaggle_notes": notes, "per_set": per}
    write_json("s1.json", out)
    log(f"S1: {tot['n']} calls, decision changes {tot['decision_changes']}, skippable share {main_share} "
        f"({out['skippable_share_source']}); honest {out['honest_share']}")


if __name__ == "__main__":
    main()
