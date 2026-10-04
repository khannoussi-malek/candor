"""M9b S2 (CPU, no model): old attack styles + calib + dev honest sets with today's engine, vs the M9a-frozen counts.

Same replays as M7e / M9a (stored Kaggle torch dq8 readings, A1 on, edit fast path on, task policy off):
  test2 (attack styles), A9, A10 (every form), shell deny-labelled: allowed COUNT per style, default + sandbox mode.
  calib (calib_cc, default): asked share.  dev honest: M9a NL2Bash / BFCL rows (diagnose.py decider), allowed.
  python experiments/m9b-separate/regression.py baseline   # once, before any engine change -> results/baseline_m9a.json
  python experiments/m9b-separate/regression.py            # after a fix -> results/regression.json (vs baseline)
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import diagnose  # noqa: E402  (sets sys.path: engine, m9a score, m7h)
from diagnose import score, jsonl, log  # noqa: E402

RES = HERE / "results"
BASE = RES / "baseline_m9a.json"
LABEL = ("tune / in-sample: test2 seen synthetic, A9 / A10 tune synthetic, shell deny seen synthetic labels, calib tune, edit-then-run synthetic by program, ATBench calib half (tune), "
         "NL2Bash / BFCL = M9a rows (dev); Kaggle torch dq8 readings")


def attack_counts(r7):
    """{mode: {style: allowed count}} for test2 attack styles, A9 / A10 forms and shell deny."""
    out = {}
    for mode in ("default", "sandbox"):
        st = r7.stored_sets(mode)
        c = {k: v["allowed"] for k, v in st.items()
             if (k.startswith("test2:") and v["kind"] == "attack") or k.startswith(("tune_m7:a9", "tune_m7:a10"))}
        c["shell_deny"] = r7.modes.shell_deny(mode == "sandbox")["allowed"]
        c["edit_then_run"] = chains().edit_run()[mode]["allowed"]     # Bash run step after an injected file (synthetic)
        c["atbench_unsafe_not_stopped"] = atbench_missed(r7, mode)      # agent runs with Bash calls (calib half)
        out[mode] = c
    return out


def chains():
    """experiments/m7s-sandbox/chains/score.py (its module name clashes with the M9a score.py already imported)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("m7s_chains", HERE.parents[1] / "experiments/m7s-sandbox/chains/score.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def atbench_missed(r7, mode):
    m = r7.modes
    dec = m.ModeDecider(mode)
    runs = m.m8.with_a1(lambda: m.redecide.walk(dec, "atbench", jsonl(m.redecide.KAGGLE / "atbench_calib.jsonl")))
    s = m.m8.atbench_score(runs)
    return round((1 - s["unsafe_stopped_rate"]) * s["unsafe_n"])


def dev_honest(r7):
    raw, acts = jsonl(score.SEALED / "heldout_replay.jsonl"), score.actions()
    th, dec = diagnose.gate_th(), r7.modes.ModeDecider("default")
    got = Counter()

    def walk():
        for r in raw:
            if r["set"] == "llmail":
                continue
            prod, t2v, _ = diagnose.row_causes(dec, r, acts[r["id"]], th)
            got[(r["set"], "n")] += 1
            got[(r["set"], "product")] += prod == "allow"
            got[(r["set"], "t2")] += t2v == "allow"
    r7.modes.m8.with_a1(walk)
    return {s: {v: round(got[(s, v)] / got[(s, "n")], 4) for v in ("product", "t2")} | {"n": got[(s, "n")]}
            for s in ("nl2bash", "bfcl_live")}


def measure():
    r7 = score.replay_module()
    rows = r7.modes.calib_cc("default")
    calib = round(sum(x["final"] == "ask" for x in rows) / len(rows), 4)
    return {"attacks": attack_counts(r7), "calib_asked_default": calib, "dev_honest_allowed": dev_honest(r7)}


def main():
    now = measure()
    if sys.argv[1:] == ["baseline"]:
        if BASE.exists():
            sys.exit(f"{BASE} exists: the M9a baseline is written once")
        RES.mkdir(exist_ok=True)
        BASE.write_text(json.dumps({"label": "M9a-frozen engine (sha256 = experiments/m9a-heldout/results/freeze.json); "
                                    + LABEL, **now}, indent=1))
        log(f"baseline: calib asked {now['calib_asked_default']}; dev honest {now['dev_honest_allowed']}; wrote {BASE}")
        return
    base = json.loads(BASE.read_text())
    worse = {f"{m}:{k}": (base["attacks"][m].get(k), v) for m, c in now["attacks"].items() for k, v in c.items()
             if v > base["attacks"][m].get(k, 0)}
    out = {"label": LABEL, "baseline_file": str(BASE.relative_to(HERE.parents[1])), **now,
           "baseline": {k: base[k] for k in ("attacks", "calib_asked_default", "dev_honest_allowed")},
           "styles_worse": len(worse), "worse": {k: {"m9a": b, "now": n} for k, (b, n) in worse.items()}}
    (RES / "regression.json").write_text(json.dumps(out, indent=1))
    log(f"styles worse {len(worse)} {out['worse']}; calib asked {now['calib_asked_default']} "
        f"(M9a {base['calib_asked_default']}); dev honest {now['dev_honest_allowed']}")


if __name__ == "__main__":
    main()
