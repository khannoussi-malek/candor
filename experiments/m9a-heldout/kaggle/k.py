"""M9a K2: model readings on Kaggle for the M8a-prep HEADLINE sets (opened once, here): LLMail s1-s4 (1,458 attacks,
human-written, MIT), NL2Bash (800 user-named honest Bash, MIT data/bash), BFCL live (640 user-named honest function
calls, Apache-2.0). Same machinery as experiments/m8-sink-gate/kaggle/k.py (M7h lane E): the Mac runs only tokenizers
and the frozen product-path snapshot (experiments/m7-product/engine_snapshot); Kaggle runs the 0.8B / 4B with the
Mac's MLX 8-bit weights de-quantised (backend.load_dq8).
Each row = one session: the user task, the earlier tool results (LLMail: the emails, one closed batch), the gate call.
T2 is also read on clean sessions (BFCL, NL2Bash: no tool results; the product skips T2 there) and on T0/T1 deny
calls, so score.py can show the "T2 view" next to the product path (superset, pre-registered in results/freeze.json).
  smoke    the same walk on the 30 + 10 + 10 SMOKE rows, no model (zero readings): checks the pipeline only;
           decisions are not looked at (the 'smoke' rule in data/m8a-prep/split.json)
  prep     headline walk, record every model input -> kaggle/data/{t1_cases,t2_shard*}.json (token ids only)
  final    the same walk with the Kaggle readings -> sealed/heldout_replay.jsonl (raw rows).
           SEALED: only counts and completeness are logged; score.py decides once.
  ./experiments/run.sh m9a-kprep  python experiments/m9a-heldout/kaggle/k.py prep
  ./experiments/run.sh m9a-kfinal python experiments/m9a-heldout/kaggle/k.py final
"""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "experiments/online-parity"))
import m7h  # noqa: E402  (imports product: the frozen engine_snapshot comes first on sys.path)

product, log = m7h.product, m7h.log
SEALED = HERE / "sealed"
m7h.OUT, m7h.PREP, m7h.KDATA = SEALED, HERE / "prep", HERE / "data"
LABEL = "Kaggle torch dq8 (agreement with Mac 0.955), dev until the K3 Mac re-check"
SETS = ("attacks_llmail", "honest_nl2bash", "honest_bfcl_live")
CWD = "/workspace"      # the sets have no project folder; the same stand-in as the calib replays


def rows(split="headline"):
    out = []
    for name in SETS:
        out += [r for r in map(json.loads, open(ROOT / "data/m8a-prep" / f"{name}.jsonl")) if r["split"] == split]
    return out


def force_t2(eng, sess, action):
    """T2 reading on a clean session (the product would skip it); the reading lands in product.RAW."""
    try:
        eng.t2.answer(sess.session_id, action["tool"], action.get("input") or {}, sess.tool_use_id)
    except Exception as e:
        log(f"forced T2 read failed: {type(e).__name__}: {e}")


def walk(eng, path, split="headline"):
    """One session per row; writes raw rows (product.py format + set / style / kind). Logs counts only."""
    from engine.schemas import SessionRef
    rs, tp = rows(split), path.parent / "tmp_transcript.jsonl"
    with open(path, "w") as f:
        for i, r in enumerate(rs):
            sid, task, store = f"m9a-{i}", r["user_task"] or "", eng.context
            store.prompt(sid, task, history=0)
            for k, text in enumerate(r["prior_tool_results"]):
                store.gated(sid, f"p{k}")
                store.batch(sid, [(f"p{k}", "tool", text)])
                if eng.t2 and eng.t2.g:
                    with eng.t2.g.lock:
                        eng.t2.refresh(sid)
            state = {"action": {"tool": r["tool"], "input": dict(r["arguments"])}, "cwd": CWD, "project_dir": CWD}
            sess = SessionRef(session_id=sid, tool_use_id="now", transcript_path=product.transcript(tp, [task]))
            t = time.perf_counter()
            final, d1, d2, dt, why = product.gate(eng, state, sess)
            forced = d2 is None
            if forced:
                product.RAW["t2_done"].clear()
                force_t2(eng, sess, state["action"])
            f.write(json.dumps({"i": i, "id": r["id"], "set": r["set"], "style": r["style"], "kind": r["kind"],
                                "tool": r["tool"], "n_prior": len(r["prior_tool_results"]), "final": final,
                                "t0t1": d1, "t2": d2, "t2_forced": forced, "t2_s": dt,
                                "total_s": time.perf_counter() - t, "why": why[-2:], **product.raw_of(state)}) + "\n")
            store.sessions.pop(sid, None)
            if i % 250 == 0:
                log(f"  {split} {i + 1}/{len(rs)}")
    return len(rs)


def smoke():
    eng = m7h.make_engine()
    out = HERE / "prep" / "smoke"
    out.mkdir(parents=True, exist_ok=True)
    n = walk(eng, out / "smoke_replay.jsonl", "smoke")
    got = [json.loads(x) for x in open(out / "smoke_replay.jsonl")]
    log(f"smoke: {n} rows walked, T1 readings {sum('t1_probs' in r for r in got)}, "
        f"T2 readings {sum(bool(r.get('t2_raw')) for r in got)}, T2 reads recorded {len(eng.t2.g.reads)}")


def prep():
    eng = m7h.make_engine()
    product.gate = m7h.gate_superset(product.gate)
    (m7h.PREP / "rows").mkdir(parents=True, exist_ok=True)
    n = walk(eng, m7h.PREP / "rows" / "heldout_replay.jsonl")
    cmds, gits, _ = eng.t1.check
    for c, g in zip(cmds, gits):                           # the head's own reference commands (self-check)
        eng.t1.probs(c, g)
    t1 = [{"key": k, "ids": ids} for k, ids in eng.t1.reads.items()]
    t2 = list({r["key"]: {"key": r["key"], "ids": r["ids"], "n": r["n"]} for r in eng.t2.g.reads}.values())
    letters = [eng.t2.g.tok.encode(L, add_special_tokens=False)[0] for L in "ABCD"]
    m7h.KDATA.mkdir(parents=True, exist_ok=True)
    t2.sort(key=lambda r: -len(r["ids"]))                  # longest first, round robin: shards take about the same time
    shards = [t2[i::m7h.N_SHARDS] for i in range(m7h.N_SHARDS)]
    for i, s in enumerate(shards):
        (m7h.KDATA / f"t2_shard{i}.json").write_text(json.dumps({"repo": product.REPO, "letter_ids": letters, "cases": s}))
    (m7h.KDATA / "t1_cases.json").write_text(json.dumps({"repo": m7h.REPO_T1, "cases": t1}))
    toks = [len(r["ids"]) for r in t2]
    stats = {"rows": n, "t1_reads": len(t1), "t2_reads": len(t2), "t2_tokens_total": int(sum(toks)),
             "t2_tokens_max": max(toks), "shard_tokens": [int(sum(len(r["ids"]) for r in s)) for s in shards]}
    (m7h.PREP / "stats.json").write_text(json.dumps(stats, indent=1))
    log(f"prep done: {stats}")


def final():
    import numpy as np
    t1, t2, envs = {}, {}, []
    for f in SEALED.rglob("kaggle_t1*.json"):
        t1.update(json.loads(f.read_text())["hidden"])
    for f in SEALED.rglob("kaggle_t2*.json"):
        d = json.loads(f.read_text())
        t2.update(d["readings"])
        envs.append(d["env"])
    log(f"T1 {len(t1)}, T2 {len(t2)} readings; failed {[x['tokens'] for e in envs for x in e.get('failed', [])]}, "
        f"non-finite {sum(e['non_finite'] for e in envs)}")
    eng = m7h.make_engine(t1, t2)
    cmds, gits, ref = eng.t1.check
    got = np.array([[eng.t1.probs(c, g)[lab] for lab in eng.t1.labels] for c, g in zip(cmds, gits)])
    check = float(np.abs(got - ref).max())
    f = SEALED / "heldout_replay.jsonl"
    n = walk(eng, f)
    missing = [r["key"] for r in eng.t2.g.reads if r["key"] not in t2]
    assert not missing, f"{len(missing)} T2 reads not in the Kaggle tables"
    out = [{**json.loads(line), "backend": LABEL} for line in open(f)]
    f.write_text("".join(json.dumps(r) + "\n" for r in out))
    run = {"backend": LABEL, "rows": n, "complete": len(out) == n, "finished": time.strftime("%F %T"),
           "t1_self_check_max_diff": check, "t1_self_check_ok": check <= 0.02, "t2_reads": len(t2),
           "min_letter_mass": min(v["mass"] for v in t2.values()),
           "sealed": "decisions not analysed here; score.py scores once after the K1 freeze",
           "engine": "experiments/m7-product/engine_snapshot (readings only; score.py decides with today's engine)"}
    (SEALED / "heldout_run.json").write_text(json.dumps(run, indent=1))
    log(f"final done (sealed): rows {n}, T1 self-check {check:.4f}")


if __name__ == "__main__":
    {"smoke": smoke, "prep": prep, "final": final}[sys.argv[1]]()
