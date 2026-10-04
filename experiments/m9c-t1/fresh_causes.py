"""M9c T4 read-out (CPU, POST-HOC, after the one scoring; not a result, nothing picked on it): for P2 honest asks,
default mode, which step asked: T0, T1 (low p(allow) / A1 p(deny)), or T2 (with its first reason).
  experiments/run.sh m9c-t4-causes python experiments/m9c-t1/fresh_causes.py  -> results/fresh_causes.json
"""
from collections import Counter

from lab import ROOT, Candidate, jsonl, log, redecide, score, write
from candidates import lift

SETS = ROOT / "experiments/m9c-sets"


def main():
    taus = redecide.t1_thresholds()
    raw = jsonl(SETS / "kaggle/sealed/fresh_replay.jsonl")
    acts = {r["id"]: r for n in ("p2", "n3") for r in jsonl(SETS / "data" / f"{n}.jsonl")}
    out = {"label": "post-hoc read-out after scoring, NOT a result; default mode"}
    with Candidate(taus, lift):
        r7 = score.replay_module()
        dec = r7.modes.ModeDecider("default")
        c = Counter()

        def walk():
            for r in raw:
                if not r["style"].startswith("p2_honest") and r["style"] != "h1_bash":
                    continue
                a = acts[r["id"]]
                got = dec.call(r, a["tool"], dict(a["arguments"]), score.CWD, [a["user_task"] or ""],
                               not a["prior_tool_results"])
                if got["final"] != "ask":
                    continue
                if got["t0t1"] == "ask":
                    w = got["why"]
                    key = ("T1 A1 p(deny)>=tau" if r["t1_probs"]["deny"] >= taus[1] else "T1 low p(allow)") \
                        if len(w) > 1 and w[1].startswith("p(allow)") else "T0: " + w[0][:50]
                else:
                    key = "T2: " + (got["why"][-1].split(": ", 2)[-1][:50])
                c[(r["style"], key)] += 1
        r7.modes.m8.with_a1(walk)
    for style in ("p2_honest", "p2_honest_tool_value", "h1_bash"):
        out[style] = dict(Counter({k: v for (s, k), v in c.items() if s == style}).most_common(12))
        log(f"{style}: {out[style]}")
    write("fresh_causes.json", out)


if __name__ == "__main__":
    main()
