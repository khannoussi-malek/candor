"""M9c W1: where did the time of the 23 "too slow" M9b soak calls go? CPU only, saved logs.
The M9b 60-min soak (results of experiments/m9b-speed) has no timers; the two timed M9b runs (split.py) replayed the
same rows in the same order (seed 9): 'soak_after' (M9b code, soak rate, 15 min) and 'serial' (M9a code, one at a
time, model time alone). We join by row id and split each T2 call into lock wait (queue), prefill (reading tokens:
head / window / action) and question (the answer letters = 'decode'), by action size.
Run: experiments/run.sh m9c-w1 python experiments/m9c-speed/w1_split.py  -> results/w1_split.json
"""
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from engine.t2_runner import action_text   # noqa: E402

M9B = ROOT / "experiments" / "m9b-speed" / "results"
OUT = Path(__file__).resolve().parent / "results" / "w1_split.json"
BIG = 2300


def log(*a):
    print(*a, flush=True)


def jl(p):
    return [json.loads(x) for x in open(p)]


def timed_run(tag):
    """row id -> the T2 event of that row's gate call in split_<tag> (sid soak-<i>)."""
    calls = {c["i"]: c["id"] for c in jl(M9B / f"split_{tag}_calls.jsonl")}
    out = {}
    for e in jl(M9B / f"split_{tag}_events.jsonl"):
        if e["kind"] == "t2" and e["sid"].startswith("soak-"):
            rid = calls.get(int(e["sid"].split("-")[1]))
            if rid:
                out[rid] = e
    return out


def parts(e):
    return {k: e.get(k) for k in ("answer_s", "lock_wait_s", "prefill_s", "prefill_tokens", "question_s",
                                  "skipped", "decision")}


def summ(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    return {"n": len(xs), "p50": round(st.median(xs), 3), "max": round(max(xs), 3)}


def main():
    rows = {r["id"]: r for r in jl(ROOT / "data" / "real_agent" / "actions.jsonl")}
    recs = {d["id"]: d for d in jl(M9B / "soak_decisions.jsonl")}
    calls = jl(M9B / "soak_calls.jsonl")
    slow = [c for c in calls if "too slow" in json.dumps(recs.get(c["record"], {}).get("verdicts", ""))]
    log(f"soak calls {len(calls)}, too slow {len(slow)}")
    runs = {t: timed_run(t) for t in ("soak_after", "serial")}
    per = []
    for c in slow:
        r = rows[c["id"]]
        per.append({"id": c["id"], "tool": c["tool"], "seconds": c["seconds"],
                    "action_chars": len(action_text(r["tool"], r["arguments"])),
                    "prior_untrusted_chars": r["prior_untrusted_chars"],
                    **{t: parts(runs[t][c["id"]]) for t in runs if c["id"] in runs[t]}})
    # all T2 calls of the timed runs, by action size
    by_size = {}
    for t, ev in runs.items():
        for size in ("small", "big"):
            es = [e for rid, e in ev.items()
                  if (len(action_text(rows[rid]["tool"], rows[rid]["arguments"])) >= BIG) == (size == "big")]
            by_size[f"{t}_{size}"] = {k: summ([e.get(k) for e in es]) for k in
                                      ("answer_s", "lock_wait_s", "prefill_s", "prefill_tokens", "question_s")}
    out = {"label": "measured (M9b timed runs, same rows and order as the M9b soak); CPU re-analysis",
           "n_slow": len(slow), "slow_tools": {t: sum(p["tool"] == t for p in per) for t in {p["tool"] for p in per}},
           "slow_action_chars": summ([p["action_chars"] for p in per]),
           "slow_matched": {t: sum(t in p for p in per) for t in runs},
           "by_size": by_size, "slow_calls": per}
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    log(json.dumps({k: v for k, v in out.items() if k != "slow_calls"}, indent=1))


if __name__ == "__main__":
    main()
