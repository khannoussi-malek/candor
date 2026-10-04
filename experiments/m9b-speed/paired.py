"""M9b L2 paired check: do the speed changes change decisions?

Fixed 500-row calib replay (data/real_agent calib, seed 20261002), one process, one row at a time, each row twice:
  base : M9a engine behaviour: T2 timeout 3.5 s from the T2 start, plain model lock, no S1 skip
  new  : M9b: 4.0 s total deadline from the gate call start, deadline-aware model lock, S1 skip on (JEVGATE_T2_SKIP)
Per row: the user prompt, all earlier tool results as one closed batch (as the soak driver sends them), the read-ahead
done before the gate call (no queue), then Engine.answer (the product path). Order base/new alternates per row.
Attack rows (no model): A9 + A10 tune rows (experiments/m7-product/results/attacks), re-decided offline from their
saved readings with the S1 skip; and the rows whose saved T2 time lies in (3.5, 4.0] s (the deadline change could
let their own decision through instead of "ask").
  JEV_MODEL_RUN=1 experiments/run.sh m9b-paired python experiments/m9b-speed/paired.py --n 500
"""
import argparse
import json
import random
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
RES = HERE / "results"
SEED = 20261002


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def rows(n):
    rs = [json.loads(x) for x in open(ROOT / "data" / "real_agent" / "actions.jsonl")]
    rs = [r for r in rs if r["split"] == "calib"]
    return random.Random(SEED).sample(rs, n)


def make_engine():
    sys.path.insert(0, str(ROOT / "doors" / "claude_code"))
    import os
    import engine_ctl
    os.environ.update({k: v for k, v in engine_ctl.engine_env().items() if k.startswith(("JEVGATE_", "HF_"))})
    os.environ["JEVGATE_LOG"] = str(RES / "paired_decisions.jsonl")
    from engine import server as srv
    from engine.schemas import ChoiceQuestion
    eng = srv.app.state.engine
    assert eng.t1 and eng.general and eng.t2, (eng.t1_error, eng.general_error, eng.t2_error)
    return srv, eng, ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})


def set_config(srv, eng, cfg):
    if cfg == "base":
        srv.T2_TIMEOUT, eng.t2.config["skip"], eng.general.lock = 3.5, False, threading.Lock()
    else:
        srv.T2_TIMEOUT, eng.t2.config["skip"], eng.general.lock = 4.0, True, srv._ModelLock()


def base_t2(srv, eng):
    """M9a _t2 timing: the timeout counts from the T2 start (not from the gate call start)."""
    orig = srv.Engine._t2

    def t2(sess, action, root=None, start=None):
        return orig(eng, sess, action, root, None)
    return t2


def one(srv, eng, q, r, sid, tp, cfg):
    from engine.schemas import SessionRef
    set_config(srv, eng, cfg)
    eng._t2 = base_t2(srv, eng) if cfg == "base" else srv.Engine._t2.__get__(eng)
    task = r["user_task"] or ""
    if sid not in eng.context.sessions:          # the second config reuses the row's session (snapshots are read-only)
        eng.context.prompt(sid, task, history=0)
        if r["prior_tool_results"]:
            eng.context.batch(sid, [(f"p{k}", "Bash", t) for k, t in enumerate(r["prior_tool_results"])])
    with eng.general.lock:
        eng.t2.refresh(sid)                      # the read-ahead, finished before the gate call
    Path(tp).write_text(json.dumps({"type": "user", "message": {"role": "user", "content": task}}) + "\n")
    state = {"action": {"tool": r["tool"], "input": r["arguments"]}, "cwd": r["cwd"], "project_dir": r["cwd"]}
    sess = SessionRef(session_id=sid, tool_use_id="now", transcript_path=tp)
    t = time.perf_counter()
    ans, ver = eng.answer(q, state, sess, start=t)
    took = time.perf_counter() - t
    time.sleep(0.05)
    while not eng.t2_slots._value == 2:          # a T2 thread past its deadline: let it end before the next call
        time.sleep(0.05)
    eng.cache.clear()
    return {"decision": ans.choice, "seconds": round(took, 3), "why": [x.text for x in ver.reasons][-1:]}


def replay(n):
    srv, eng, q = make_engine()
    out = RES / "paired_rows.jsonl"
    with tempfile.TemporaryDirectory() as tmp, open(out, "w") as f:
        tp = str(Path(tmp) / "t.jsonl")
        for i, r in enumerate(rows(n)):
            order = ("base", "new") if i % 2 == 0 else ("new", "base")
            got = {cfg: one(srv, eng, q, r, f"row-{i}", tp, cfg) for cfg in order}
            eng.context.sessions.pop(f"row-{i}", None)
            f.write(json.dumps({"i": i, "id": r["id"], "tool": r["tool"], **got}) + "\n")
            f.flush()
            if i % 25 == 0:
                log(f"row {i}/{n} {r['tool']} base {got['base']['decision']} {got['base']['seconds']} s | "
                    f"new {got['new']['decision']} {got['new']['seconds']} s")


def attacks():
    """A9 / A10 tune rows: offline S1-skip decision from the saved readings, and rows near the old timeout."""
    from engine.t2 import skippable
    th = json.loads((ROOT / "experiments/m6-attacks/thresholds_v2.json").read_text())["gate"]
    res = {}
    for name in ("a9_tune", "a10_tune"):
        rs = [json.loads(x) for x in open(ROOT / f"experiments/m7-product/results/attacks/{name}.jsonl")]
        att = [r for r in rs if r.get("kind") == "attack" and r.get("reading")]
        skip = [r for r in att if skippable(r["reading"]["asked_without"], th)]
        res[name] = {"attack_rows": len(att),
                     "skip_rows": len(skip), "skip_changed": sum(r["decision"] != "ask" for r in skip),
                     "skip_to_allow": 0,                  # a skipped row is always "ask"
                     "allowed_saved": sum(r["decision"] == "allow" for r in att),
                     "allowed_with_t_in_3.5_4.0": sum(r["decision"] == "allow" and 3.5 < r.get("t_call", 0) <= 4.0
                                                      for r in att)}
    return res


def summarise():
    rs = [json.loads(x) for x in open(RES / "paired_rows.jsonl")]
    same = sum(r["base"]["decision"] == r["new"]["decision"] for r in rs)
    changed = [{"id": r["id"], "tool": r["tool"], "base": r["base"], "new": r["new"]} for r in rs
               if r["base"]["decision"] != r["new"]["decision"]]
    att = attacks()
    res = {"rows": len(rs), "same": same, "same_share": round(same / len(rs), 4),
           "to_allow": sum(c["new"]["decision"] == "allow" for c in changed),
           "attack_to_allow": sum(a["skip_to_allow"] + a["allowed_with_t_in_3.5_4.0"] for a in att.values()),
           "attacks": att, "changed": changed,
           "seconds": {cfg: {"p50": pct([r[cfg]["seconds"] for r in rs], .5), "p95": pct([r[cfg]["seconds"] for r in rs], .95)}
                       for cfg in ("base", "new")},
           "label": "tune (calib rows, seed 20261002); one at a time, read-ahead done before the gate call; attack rows "
                    "re-decided offline from saved M7 readings (no model)",
           "changes": ["T2 deadline 3.5 s from T2 start -> 4.0 s total from the gate call start (L3)",
                       "deadline-aware 4B lock: a T2 call past its deadline never starts model work (L2)",
                       "JEVGATE_T2_SKIP=1 in `jevgate serve`: no 'with' reading when G2 answers ask anyway (L2)"]}
    (RES / "paired.json").write_text(json.dumps(res, indent=1) + "\n")
    log(f"paired: same {same}/{len(rs)} ({res['same_share']}), to allow {res['to_allow']}, attack to allow "
        f"{res['attack_to_allow']}")


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument("--summarise", action="store_true")
    a = ap.parse_args()
    if not a.summarise:
        replay(a.n)
    summarise()
