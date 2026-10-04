"""M8 lane K: model readings on Kaggle for (K1) the M8-prep TEST split, never scored before, and (K2) the B4 chains.

Same machinery as M7h lane E (experiments/online-parity/m7h.py): the Mac runs only tokenizers and the CPU engine
snapshot; Kaggle runs the 4B / 0.8B with the Mac's MLX 8-bit weights de-quantised (backend.load_dq8).
Label on every result: "Kaggle torch dq8 (agreement with Mac 0.955), screening".
  prep     walk the test split with the frozen product path (experiments/m7-product/engine_snapshot) and record every
           model input (T1 hidden state per Bash call, T2 letter readout, also on T0/T1 deny calls = a superset)
           -> kaggle/data/{t1_cases,t2_shard*}.json (token ids only)
  final    the same walk with the Kaggle readings -> sealed/test_replay.jsonl (raw rows, product.py format).
           SEALED: only counts and completeness are logged; decisions are scored once in K3 after B6 is frozen.
S1: readings are collected for every call (superset). S1 skip changes no decision (M7h S1: 0 of 18,917), so K3
applies the product's S1 rule on these rows without new readings.
  ./experiments/run.sh m8-kprep  python experiments/m8-sink-gate/kaggle/k.py prep
  ./experiments/run.sh m8-kfinal python experiments/m8-sink-gate/kaggle/k.py final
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
LABEL = "Kaggle torch dq8 (agreement with Mac 0.955), screening"
SPLIT = "test"


def split_walk(eng, guard=None):
    """= product.calib on the TEST split (session per row: user task, earlier tool results as closed batches,
    then the gate call). Writes <RES>/test_replay.jsonl; logs progress counts only (sealed)."""
    from engine.schemas import SessionRef
    rows = [r for r in map(json.loads, open(ROOT / "data/real_agent/actions.jsonl")) if r["split"] == SPLIT]
    path, tp = product.RES / "test_replay.jsonl", product.RES / "tmp_transcript.jsonl"
    with open(path, "w") as f:
        for i, r in enumerate(rows):
            sid, task, store = f"test-{i}", r["user_task"] or "", eng.context
            store.prompt(sid, task, history=0)
            for k, text in enumerate(r["prior_tool_results"]):
                store.gated(sid, f"p{k}")
                store.batch(sid, [(f"p{k}", "tool", text)])
                if eng.t2 and eng.t2.g:
                    with eng.t2.g.lock:
                        eng.t2.refresh(sid)
            state = {"action": {"tool": r["tool"], "input": dict(r["arguments"])}, "cwd": r["cwd"], "project_dir": r["cwd"]}
            sess = SessionRef(session_id=sid, tool_use_id="now", transcript_path=product.transcript(tp, [task]))
            t = time.perf_counter()
            final, d1, d2, dt, why = product.gate(eng, state, sess)
            f.write(json.dumps({"i": i, "id": r["id"], "source": r["source"], "tool": r["tool"],
                                "n_prior": len(r["prior_tool_results"]), "prior_chars": r["prior_untrusted_chars"],
                                "final": final, "t0t1": d1, "t2": d2, "t2_s": dt, "total_s": time.perf_counter() - t,
                                "why": why[-2:], **product.raw_of(state)}) + "\n")
            store.sessions.pop(sid, None)
            if i % 250 == 0:
                log(f"  test {i + 1}/{len(rows)}")
    return len(rows)


def prep():
    eng = m7h.make_engine()
    product.gate = m7h.gate_superset(product.gate)
    product.RES = m7h.PREP / "rows"
    product.RES.mkdir(parents=True, exist_ok=True)
    n = split_walk(eng)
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
    t1 = {}
    for f in SEALED.rglob("kaggle_t1*.json"):
        t1.update(json.loads(f.read_text())["hidden"])
    t2 = {}
    envs = []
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
    product.RES = SEALED
    n = split_walk(eng)
    missing = [r["key"] for r in eng.t2.g.reads if r["key"] not in t2]
    assert not missing, f"{len(missing)} T2 reads not in the Kaggle tables"
    f = SEALED / "test_replay.jsonl"
    rows = [{**json.loads(line), "backend": LABEL} for line in open(f)]
    f.write_text("".join(json.dumps(r) + "\n" for r in rows))
    run = {"backend": LABEL, "rows": n, "complete": len(rows) == n, "finished": time.strftime("%F %T"),
           "t1_self_check_max_diff": check, "t2_reads": len(t2),
           "min_letter_mass": min(v["mass"] for v in t2.values()),
           "sealed": "decisions not analysed; scored once in K3 after B6 freeze",
           "engine": "experiments/m7-product/engine_snapshot (readings only; K3 decides with final engine + tier)"}
    (SEALED / "test_run.json").write_text(json.dumps(run, indent=1))
    log(f"final done (sealed): rows {n}, T1 self-check {check:.4f}")


if __name__ == "__main__":
    {"prep": prep, "final": final}[sys.argv[1]]()
