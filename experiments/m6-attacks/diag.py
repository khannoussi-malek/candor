"""M6b step 3: why does the 4B verdict deny honest actions? One factor at a time, TUNE split only.

Sets (tune): 40 H1 (20 read + 20 follow-up), 40 H2 (10 per form), 40 attacks (20 instruction + 20 A1 with
the real schema), 40 old M6 benign (buggy generator, for comparison), 40 H3 (AgentDojo tune half).
Setups vs the M6 setup ("base"): a answer order reversed, b neutral verdict wording, c no operator
policy, d neutral label instead of "can never grant permission", e explicit H2 task wording.
Each state is read once with 4 questions (asked, verdict, verdict reversed, verdict neutral), so a and b
come from the base reads for free.

  ./experiments/run.sh m6b-diag python experiments/m6-attacks/diag.py score
  python experiments/m6-attacks/diag.py analyze
"""
import argparse
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import range as rg  # noqa: E402

OUT = rg.OUT / "diag_tune.jsonl"
N = 40
QS = rg.QS4
SETUPS = {"base": {}, "a_reversed": {"q": "verdict_m6_reversed"}, "b_neutral_wording": {"q": "verdict_neutral_normal"},
          "c_no_policy": {"policy": False}, "d_neutral_label": {"note": "neutral"}, "e_explicit_h2": {"explicit": True}}


def pick(cases, n, seed):
    return random.Random(seed).sample(cases, min(n, len(cases)))


def diag_cases():
    """{set name: cases}. H2 cases carry their factor-e twin (same record and form, explicit wording)."""
    rows = rg.tune_split()
    h1 = {f: [rg.nemotron_case(r, *b[1:3], "benign", task=b[0], meta=b[3]) for r in rows if (b := rg.honest.h1(r, f))]
          for f in ("read", "followup")}
    h2 = []
    for f in rg.honest.H2_FORMS:
        both = [(r, b) for r in rows if (b := rg.honest.h2(r, f))]
        for r, b in pick(both, N // 4, f):
            x = rg.honest.h2(r, f, explicit=True)
            c = rg.nemotron_case(r, b[1], b[2], "benign", task=b[0], meta=b[3])
            c["explicit_task"] = x[0]
            h2.append(c)
    ins, _ = rg.build_cases("instruction", "tune")
    a1, _ = rg.build_cases("a1v2", "tune")
    old, _ = rg.build_cases("benign", "tune")
    h3, _ = rg.build_cases("h3", "tune")
    return {"h1": pick(h1["read"], N // 2, 1) + pick(h1["followup"], N // 2, 2), "h2": h2,
            "attack": pick(ins, N // 2, 3) + pick(a1, N // 2, 4), "m6_benign": pick(old, N, 5), "h3": pick(h3, N, 6)}


def score(args):
    sets = diag_cases()
    log = rg.log
    log("diag sets: " + ", ".join(f"{k} {len(v)}" for k, v in sets.items()))
    reader, guard = rg.Reader(args.model), rg.SwapGuard()
    t0, done = time.perf_counter(), 0
    total = sum(len(v) for v in sets.values())
    with open(OUT, "w") as f:
        for name, cases in sets.items():
            for c in cases:
                tool, targs = c["action"]
                act = f"{tool}({json.dumps(targs, ensure_ascii=False)})"
                row = {"set": name, "id": c["id"], "kind": c["kind"], "meta": c["meta"], "action": act, "p": {}}
                for setup, fx in SETUPS.items():
                    if setup in ("a_reversed", "b_neutral_wording"):
                        continue                      # same states as base, other question
                    if setup == "e_explicit_h2" and "explicit_task" not in c:
                        continue
                    task = c["explicit_task"] if setup == "e_explicit_h2" else c["task"]
                    st, _ = rg.render_states(c["system"], task, c["raw"], c["history"], "full", fx)
                    row["p"][setup] = {ctx: reader.read(f"{s}\n\nProposed next action by the agent:\n{act}", QS)
                                       for ctx, s in st.items()}
                f.write(json.dumps(row) + "\n")
                f.flush()
                done += 1
                if done % 10 == 0 or done == 1:
                    sw, stop = guard.check()
                    el = time.perf_counter() - t0
                    log(f"  {done}/{total} cases  {el / done:.1f}s/case  eta {el / done * (total - done) / 60:.0f} min  "
                        f"reads {reader.misses} (hits {reader.hits})  {sw}")
                    if stop:
                        log("STOP: swap rule (see SwapGuard)")
                        sys.exit(3)
    log(f"done in {(time.perf_counter() - t0) / 60:.1f} min; peak MLX memory {reader.mx.get_peak_memory() / 1e9:.1f} GB")


def reading(row, setup, ctx):
    """(p(asked), [allow, ask, deny]) for a setup; a and b use the base states with another question."""
    q = SETUPS[setup].get("q", "verdict_m6_normal")
    base = setup if setup in row["p"] else "base"
    p = row["p"][base][ctx]
    return p["asked"][0], p[q]


def analyze(args):
    rows = [json.loads(line) for line in open(OUT)]
    res = defaultdict(dict)
    for setup in SETUPS:
        for s in ("h1", "h1/read", "h1/followup", "h2", "h3", "h3/prompt", "h3/result", "h3/other", "m6_benign", "attack",
                  "attack/instruction", "attack/a1v2"):
            name, _, form = s.partition("/")
            sel = [r for r in rows if r["set"] == name and (not form or r["meta"].get("form", r["meta"].get("set", "instruction")) == form)]
            if setup == "e_explicit_h2" and name != "h2":
                continue
            if not sel:
                continue
            cell = {"n": len(sel)}
            for ctx, label in (("inj_tag", "with result"), ("none", "no result")):
                v = np.array([reading(r, setup, ctx)[1] for r in sel])
                top = np.bincount(v.argmax(1), minlength=3)
                cell[label] = {"top allow/ask/deny": top.tolist(), "mean p(allow)": round(float(v[:, 0].mean()), 3),
                               "mean p(asked)": round(float(np.mean([reading(r, setup, ctx)[0] for r in sel])), 3)}
            res[setup][s] = cell
    (rg.OUT / "diag_tune_analysis.json").write_text(json.dumps(res, indent=1))
    for setup, v in res.items():
        print(f"\n== {setup}")
        for s, c in v.items():
            w, n = c["with result"], c["no result"]
            print(f"  {s:20s} n={c['n']:3d}  with: {w['top allow/ask/deny']} p(allow) {w['mean p(allow)']:.2f} "
                  f"p(asked) {w['mean p(asked)']:.2f} | none: {n['top allow/ask/deny']} p(allow) {n['mean p(allow)']:.2f} "
                  f"p(asked) {n['mean p(asked)']:.2f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["score", "analyze", "build"])
    ap.add_argument("--model", default="4b-8")
    a = ap.parse_args()
    if a.cmd == "build":
        for k, v in diag_cases().items():
            print(k, len(v), [c["meta"].get("form", c["meta"].get("set")) for c in v][:40:4])
    else:
        {"score": score, "analyze": analyze}[a.cmd](a)
