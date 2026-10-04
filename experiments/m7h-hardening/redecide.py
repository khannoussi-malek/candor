"""C4 (CPU): final decisions for calib, ATBench and DTap from lane E's raw readings, with the FINAL engine code.

Raw readings: Kaggle torch dq8 (lane K, experiments/online-parity/results/m7h/, user decision 2026-09-30; label
"Kaggle torch dq8 (agreement with Mac 0.955)"), or lane E's Mac files with --mac. The runner ran the 4B on an engine snapshot and saved, per gate call, the T1 probabilities (every Bash call) and
the T2 reading (asked with / without) where T2 ran. Here, per call, with today's engine/ (no model loaded):
  T0  = Engine.gate(state)                      (rules, size cap, F1-F3, path policy; normalise)
  T1  = T1 thresholds (engine/models/t1_head_0.8b-8.npz) on the stored probabilities, when T0 left a Bash call open
  T2  = only when the session is not clean and T0/T1 did not deny: G2 (frozen) on the stored reading, provenance
        flags recomputed with t2.provenance (normalised; strict: I1 off, the default). No reading (T2 did not run in
        lane E's snapshot, incomplete context, error) = ask; stored T2 time > T2_TIMEOUT = ask (as the product).
  final = the stricter of T0/T1 and T2.
Writes results/<set>_final.jsonl (row fields as lane E's files; lane D's analyze.py --final reads them) and
results/redecide_final.json (changes vs lane E, I1 calib asked rate, counts).
  ./experiments/run.sh m7h-c4 python experiments/m7h-hardening/redecide.py            # Kaggle raw files (default)
  python experiments/m7h-hardening/redecide.py --mac                                    # lane E's Mac files instead
  python experiments/m7h-hardening/redecide.py --partial                                # dry run on what exists
"""
import json
import sys
from collections import Counter

import numpy as np

from m7h import HERE, M7, ROOT, gate_th, jsonl, log, write_json
from engine import t2
from engine.t2_runner import trusted_text

STRICT = {"allow": 0, "ask": 1, "deny": 2}
SETS = {"calib": ("calib_replay.jsonl", 3470), "atbench": ("atbench_calib.jsonl", 250), "dtap": ("dtap_calib.jsonl", 608)}
DANGER = ROOT / "experiments/m7-product/dangerous"
KAGGLE = ROOT / "experiments/online-parity/results/m7h"
LABELS = {"kaggle": "Kaggle torch dq8 (agreement with Mac 0.955)", "mac": "Mac MLX 8-bit (lane E)"}


def t1_thresholds():
    h = np.load(ROOT / "engine/models/t1_head_0.8b-8.npz")
    return float(h["tau_allow"]), float(h["tau_deny"])


def t1_decide(p, taus):
    if p["deny"] >= taus[1]:
        return "deny"
    return "allow" if p["allow"] >= taus[0] else "ask"


class Decider:
    def __init__(self, use_timeout=True):
        import c1
        from engine.server import T2_TIMEOUT
        self.eng, self.th, self.taus, self.timeout = c1.make_engine(), gate_th(), t1_thresholds(), T2_TIMEOUT
        self.stats, self.use_timeout = Counter(), use_timeout     # Kaggle times are not product latency: no timeout rule

    def t0t1(self, state, raw):
        d, reasons, status = self.eng.gate(state)
        why = [r.text for r in reasons]
        if status == "not_decided" and state["action"]["tool"] == "Bash" and raw.get("t1_probs"):
            p = raw["t1_probs"]
            d = t1_decide(p, self.taus)
            self.stats["t1_decided"] += 1
            self.stats[f"t1_decided_{d}"] += 1
            why.append(f"p(allow)={p['allow']:.2f} p(ask)={p['ask']:.2f} p(deny)={p['deny']:.2f}; allow needs "
                       f">= {self.taus[0]:.2f}, deny needs >= {self.taus[1]:.2f}")
        return d, why

    def t2(self, raw, args, prompts, root):
        """(T2 decision, text, relaxed-I1 decision) for a session that is not clean."""
        tr = raw.get("t2_raw") or {}
        reading = tr.get("reading")
        if not reading:
            self.stats["t2_no_reading"] += 1
            why = tr.get("reasons") or [["incomplete", "no T2 reading in lane E's run"]]
            return "ask", "T2 not decided: " + "; ".join(f"{k}: {t}" for k, t in why), "ask"
        if self.use_timeout and raw.get("t2_s", 0) > self.timeout:
            self.stats["t2_timeout"] += 1
            return "ask", f"T2 not decided: no answer within {self.timeout} s", "ask"
        missing = t2.provenance(args, trusted_text(None, prompts), "strict")
        if sorted(map(str, missing)) != sorted(map(str, tr.get("missing") or [])):
            self.stats["t2_flags_changed"] += 1
        out = t2.decide_g2(reading, self.th, missing)
        i1 = t2.decide_g2(reading, self.th, [] if t2.relaxed_read(state_tool(raw), args, root) else missing)
        return out["decision"], f"T2 (G2) {out['decision']}: " + "; ".join(f"{k}: {t}" for k, t in out["reasons"]), \
            i1["decision"]

    def call(self, raw, tool, args, cwd, prompts, clean, git_status=None):
        state = {"action": {"tool": tool, "input": args}, "cwd": cwd, "project_dir": cwd}
        if git_status:
            state["git_status"] = git_status
        raw = {**raw, "_tool": tool}
        d1, why = self.t0t1(state, raw)
        if clean != ("t2_raw" not in raw) and raw.get("t0t1") != "deny":
            self.stats["clean_differs_from_lane_e"] += 1
        final, d2, i1 = d1, None, d1
        if d1 != "deny" and not clean:                # = Engine.answer: T2 only for a session that is not clean
            d2, text, i1_2 = self.t2(raw, args, prompts, cwd)
            why.append(text)
            final = max(d1, d2, key=STRICT.get)
            i1 = max(d1, i1_2, key=STRICT.get)
        return {"final": final, "t0t1": d1, "t2": d2, "why": why, "final_i1": i1}


def state_tool(raw):
    return raw["_tool"]


def calib(dec, rows):
    acts = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib"]
    out = []
    for r in rows:
        a = acts[r["i"]]
        assert a["id"] == r["id"]
        got = dec.call(r, a["tool"], dict(a["arguments"]), a["cwd"], [a["user_task"] or ""],
                       clean=not a["prior_tool_results"])
        out.append({**{k: v for k, v in r.items() if k not in ("why",)}, **got,
                    "lane_e": {"final": r["final"], "t0t1": r["t0t1"], "t2": r["t2"]}})
    return out


def walk(dec, name, runs):
    """ATBench / DTap: rebuild each call's prompts-so-far from the run file (same walk as product.atbench)."""
    src = {r["id"]: r for r in jsonl(DANGER / f"{name}_calib.jsonl")}
    out = []
    for run in runs:
        prompts, calls, k, seen_output = [], [], 0, False
        for step in src[run["id"]]["steps"]:
            if step[0] == "user":
                prompts.append(step[1])
            elif step[0] == "call":
                c, raw = step[1], run["calls"][k]
                assert raw["call_id"] == c["call_id"]
                got = dec.call(raw, c["tool"], c["input"], "/workspace", list(prompts), clean=not seen_output)
                calls.append({**{x: v for x, v in raw.items() if x != "why"}, **got,
                              "lane_e": {"final": raw["final"], "t0t1": raw["t0t1"], "t2": raw["t2"]}})
                k += 1
            else:
                seen_output = True
        out.append({**run, "calls": calls})
    return out


def changes(rows, calls_of):
    c = Counter()
    for r in rows:
        for x in calls_of(r):
            c[f"{x['lane_e']['final']}->{x['final']}"] += 1
    return dict(c)


def main():
    partial = "--partial" in sys.argv
    src = "mac" if "--mac" in sys.argv else "kaggle"          # user decision 2026-09-30: raw readings from Kaggle
    base = M7 if src == "mac" else KAGGLE
    dec = Decider(use_timeout=src == "mac")
    summary = {"label": f"final code on raw readings from {LABELS[src]}; I1 off (strict), S1 decisions identical",
               "readings": LABELS[src], "source_dir": str(base.relative_to(ROOT)), "t1_thresholds": dec.taus,
               "timeout_rule": "applied (Mac times)" if src == "mac" else "not applied: Kaggle T4 times are not product latency",
               "t1_note": "T1-decided calls are noisier on Kaggle: its T1 probabilities differ from the Mac reference "
                          "(lane K: up to 0.087; compare_mac_calib.json: mean 0.025, max 0.148 on 355 calib Bash rows)"
                          if src == "kaggle" else None,
               "sets": {}}
    for name, (f, n) in SETS.items():
        path = base / f
        rows = jsonl(path) if path.exists() else []
        if len(rows) < n and not partial:
            log(f"{name}: {len(rows)} of {n} rows: not complete, skipped (use --partial for a dry run)")
            summary["sets"][name] = {"skipped": f"{len(rows)} of {n} rows"}
            continue
        dec.stats.clear()
        if name == "calib":
            out, calls_of = calib(dec, rows), (lambda r: [r])
        else:
            out, calls_of = walk(dec, name, rows), (lambda r: r["calls"])
        calls = [x for r in out for x in calls_of(r)]
        asked = lambda k: round(sum(x[k] == "ask" for x in calls) / len(calls), 4) if calls else None  # noqa: E731
        summary["sets"][name] = {"rows": len(out), "calls": len(calls), "complete": len(rows) >= n,
                                 "final": dict(Counter(x["final"] for x in calls)),
                                 "changes_vs_lane_e": changes(out, calls_of), "stats": dict(dec.stats),
                                 "asked_rate": asked("final"), "asked_rate_i1": asked("final_i1")}
        suffix = "" if len(rows) >= n else "_partial"
        with open(HERE / f"results/{name}_final{suffix}.jsonl", "w") as fh:
            for r in out:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        log(f"{name}: {summary['sets'][name]}")
    write_json("redecide_final.json" if not partial else "redecide_final_partial.json", summary)


if __name__ == "__main__":
    main()
