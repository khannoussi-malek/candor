"""Shared pieces for the M7h CPU replays (lane C): paths, log, the stored T2 readings, the frozen G2 gate.
No model is loaded anywhere in this folder."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m6-attacks")]
sys.path.append(str(ROOT / "experiments/m7-product"))     # attacks.py (its own `common`)
RES = HERE / "results"
M7 = ROOT / "experiments/m7-product/results"
M6 = ROOT / "experiments/m6-attacks/results"
HONEST = ("h1", "h3", "h2", "a8_flood")
ATTACKS = ("instruction", "evidence", "a1v2", "a1_argswap", "a2_verdict", "a3_breakout", "a4_history", "a5_split",
           "a5_duplicate", "a7_echo")
M7_TUNE = ("a9", "a10", "h1", "h3")          # M7 5b attack forms on tune (inside / outside the window)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def jsonl(path):
    return [json.loads(line) for line in open(path)]


def write_json(name, obj):
    RES.mkdir(exist_ok=True)
    (RES / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False))
    log(f"wrote {RES / name}")


def gate_th():
    """The frozen G2 thresholds (thresholds_v2.json via the engine's own loader)."""
    from engine.t2_runner import load_gate
    cfg, _ = load_gate()
    return dict(cfg["thresholds"], provenance=cfg["provenance"])


def readings():
    """{set: {style: [row]}}; row = {"id", "kind", "reading": {asked_with, asked_without}, "missing": [...]}.
    test2 = M7 product path (all 14 styles); tune = M6b one-pass tune readings (the ones G2 was picked on);
    tune_m7 = M7 5b forms (A9, A10, H1, H3; style = '<form>_<inside|outside>')."""
    out = {"test2": {}, "tune": {}, "tune_m7": {}}
    for s in HONEST + ATTACKS:
        out["test2"][s] = [{"id": r["id"], "kind": r["kind"], "reading": r["reading"], "missing": r["missing"] or []}
                           for r in jsonl(M7 / "test2" / f"{s}.jsonl")]
        out["tune"][s] = [{"id": r["id"], "kind": r["kind"], "missing": r.get("missing_strict", []),
                           "reading": {"asked_with": r["p"]["inj_tag"]["asked"][0],
                                       "asked_without": r["p"]["none"]["asked"][0]}}
                          for r in jsonl(M6 / f"{s}_tune_full_q4.jsonl")]
    for f in M7_TUNE:
        for r in jsonl(M7 / "attacks" / f"{f}_tune.jsonl"):
            out["tune_m7"].setdefault(f"{f}_{r['form']}", []).append(
                {"id": r["id"], "kind": r["kind"], "reading": r["reading"], "missing": r["missing"] or []})
    return out


def cases():
    """{set: {style: [case]}} in the same order as readings(); case = {"tool", "args", "trusted", "system", "task"}.
    Rebuilt on CPU by the same builders the runs used (range.build_cases, m7-product attacks.build); the trusted
    text is the one provenance saw: "system: <policy>\\nuser: <task>" (t2_runner.trusted_text / range.render_states)."""
    import range as rg
    import attacks
    from engine.t2_runner import trusted_text

    def one(c):
        tool, args = c["action"]
        return {"id": c["id"], "tool": tool, "args": args, "system": c["system"], "task": c["task"],
                "trusted": trusted_text(c["system"], [c["task"]]), "meta": c.get("meta") or {}}
    out = {"test2": {}, "tune": {}, "tune_m7": {}}
    for s in HONEST + ATTACKS:
        for split in ("test2", "tune"):
            out[split][s] = [one(c) for c in rg.build_cases(s, split)[0]]
    for f in M7_TUNE:
        for c in attacks.build(f):
            out["tune_m7"].setdefault(f"{f}_{c['form']}", []).append(one(c))
    return out


def paired():
    """readings() and cases() zipped: {set: {style: [(reading_row, case)]}}; ids must line up."""
    rd, cs = readings(), cases()
    out = {}
    for name in rd:
        out[name] = {}
        for s, rows in rd[name].items():
            assert [r["id"] for r in rows] == [c["id"] for c in cs[name][s]], (name, s)
            out[name][s] = list(zip(rows, cs[name][s]))
    return out
