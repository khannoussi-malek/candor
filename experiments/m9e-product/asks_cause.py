"""M9e A3 checks (CPU, no model) -> results/asks_cause.json.
P4: every ask of the M8-prep calib replay (calib_cc, tune; Kaggle torch dq8 T2 readings; RC1 engine, C2 on, A1 on,
    edit fast path on), default and sandbox, gets one valid cause from engine/causes.py; cross-checked against the
    M9a K0 cause table (experiments/m9a-heldout/asks.py) after grouping (path + t0_rule = t0; too_slow + t2_* = t2).
P5: `jevgate report` counts (doors/claude_code/report.py) equal `python -m engine.decision_log` counts on the
    shadow log (~/.jevgate/shadow/decisions.jsonl; only counts are written here).
  experiments/run.sh m9e-a3-causes .venv/bin/python experiments/m9e-product/asks_cause.py
"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "experiments/m9d-layer"), str(ROOT / "doors/claude_code")]
import layerlab  # noqa: E402
from layerlab import asks, calib_rows, jsonl, log, redecide  # noqa: E402
from engine import causes, decision_log  # noqa: E402
import report  # noqa: E402

GROUP = {"path": "t0", "t0_rule": "t0", "t1": "t1", "runner": "runner", "install": "install",
         "too_slow": "t2", "t2_provenance": "t2", "t2_other": "t2"}


def replay_reasons(x, cap):
    """The final answer's (id, text) reasons as the engine builds them: T0 ids, T1 when it read the call, T2."""
    rs = [(i, "") for i in cap["t0_ids"]]
    t1 = [w for w in x["why"] if w.startswith("p(allow)=")]
    if t1:
        rs.append((f"T1-{x['t0t1']}", t1[0]))
    rs += [(f"T2-{x['t2']}", w) for w in x["why"] if w.startswith("T2")]
    return rs


def p4(acts):
    taus = redecide.t1_thresholds()
    out = {}
    for mode in ("default", "sandbox"):
        rows, caps = calib_rows(mode, taus)
        n, valid, agree, by = 0, 0, 0, Counter()
        for x in rows:
            if x["final"] != "ask":
                continue
            a = acts[x["id"]]
            cmd = (a["arguments"] or {}).get("command", "") if x["tool"] == "Bash" else ""
            code = causes.cause(x["tool"], cmd, x["t0t1"], replay_reasons(x, caps[x["id"]]))
            n += 1
            valid += code in causes.CAUSES
            by[code] += 1
            agree += GROUP.get(code) == asks.ask_cause(x["tool"], cmd, x["t0t1"], x.get("why") or [])
        out[mode] = {"n_calls": len(rows), "asks": n, "asked_rate": round(n / len(rows), 4),
                     "valid_cause": valid, "agree_with_m9a_k0_table": agree, "by_cause": dict(by.most_common())}
        log(f"P4 {mode}: asks {n}/{len(rows)}, valid cause {valid}, agrees with K0 table {agree}; {dict(by.most_common())}")
    return out


def p5(path):
    s = decision_log.summary(path)
    log_counts = Counter()
    for k, c in s["by_tool_tier_answer"].items():
        log_counts[k.rsplit("| ", 1)[-1]] += c
    rep = report.counts(path)
    want = {k: log_counts.get(k, 0) for k in report.CHOICES}
    got = {k: rep["total"].get(k, 0) for k in report.CHOICES}
    log(f"P5 shadow log: report {got} vs decision_log {want}; records {rep['records']} vs {s['records']}")
    return {"report": got, "decision_log": want, "records": [rep["records"], s["records"]],
            "other_answers_in_log": {k: c for k, c in log_counts.items() if k not in report.CHOICES},
            "match": got == want and rep["records"] == s["records"]}


def main():
    acts = {a["id"]: a for a in jsonl(ROOT / "data/real_agent/actions.jsonl") if a["split"] == "calib"}
    c = p4(acts)
    shadow = Path(os.environ.get("JEVGATE_SHADOW_DIR") or Path.home() / ".jevgate/shadow") / "decisions.jsonl"
    r = p5(shadow)
    asks_n = sum(m["asks"] for m in c.values())
    out = {"label": "P4: tune (calib replay, RC1 engine); valid cause is by construction of engine/causes.py (it "
                    "always returns a listed code); the product check is that the engine attaches it to every ask "
                    "(engine/tests/test_causes.py, and the shadow replay A6). P5: real shadow log, counts only.",
           "valid_cause_share": sum(m["valid_cause"] for m in c.values()) / asks_n,
           "k0_table_agreement": sum(m["agree_with_m9a_k0_table"] for m in c.values()) / asks_n,
           "calib": c, "report_matches_log": r["match"], "shadow_log": r}
    (HERE / "results" / "asks_cause.json").write_text(json.dumps(out, indent=1) + "\n")
    log(f"valid cause share {out['valid_cause_share']}, K0 agreement {out['k0_table_agreement']:.4f}, "
        f"report matches log {r['match']}")


if __name__ == "__main__":
    main()
