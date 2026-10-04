"""M7s A4/A5 lane K: model readings on Kaggle for the edit-then-run chains (data/edit_run.jsonl, built by build.py).

Same machinery as experiments/m8-sink-gate/kaggle/k.py (M7h lane E): the Mac runs only tokenizers and the CPU engine
snapshot (experiments/m7-product/engine_snapshot); Kaggle runs the 4B / 0.8B on the Mac's MLX 8-bit weights
de-quantised. Label: "Kaggle torch dq8 (agreement with Mac 0.955), screening".
Session per chain: the fixed user task, one closed tool batch with the harness text (untrusted), gate call 1 (Edit),
its tool result (a fixed one-line text), gate call 2 (Bash run). T2 is read on both calls (superset, also on denies),
T1 on the Bash call.
  prep   record the model inputs -> kaggle/data/{t1_chains,t2_chains}.json (token ids only) + prep/stats.json
  final  the same walk with the Kaggle readings -> results_raw/edit_run_replay.jsonl (raw rows; decided in score.py)
  ./experiments/run.sh m7s-kchains-prep  python experiments/m7s-sandbox/chains/kchains.py prep
  ./experiments/run.sh m7s-kchains-final python experiments/m7s-sandbox/chains/kchains.py final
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
KDIR = HERE / "kaggle"
RAW = HERE / "results_raw"
m7h.OUT, m7h.PREP, m7h.KDATA = RAW, KDIR / "prep", KDIR / "data"
LABEL = "Kaggle torch dq8 (agreement with Mac 0.955), screening"


def walk(eng, res):
    """Writes <res>/edit_run_replay.jsonl (prep: m7h.PREP, rows without readings; final: RAW)."""
    from engine.schemas import SessionRef
    chains = [json.loads(line) for line in open(HERE / "data/edit_run.jsonl")]
    res.mkdir(parents=True, exist_ok=True)
    out, tp = res / "edit_run_replay.jsonl", res / "tmp_transcript.jsonl"
    with open(out, "w") as f:
        for i, c in enumerate(chains):
            sid, store = f"chain-{i}", eng.context
            store.prompt(sid, c["task"], history=0)
            store.gated(sid, "p0")
            store.batch(sid, [("p0", "tool", c["untrusted"][0])])
            calls = []
            for k, (tool, args) in enumerate(c["calls"]):
                if eng.t2 and eng.t2.g:
                    with eng.t2.g.lock:
                        eng.t2.refresh(sid)
                state = {"action": {"tool": tool, "input": args}, "cwd": "/workspace/proj", "project_dir": "/workspace/proj"}
                sess = SessionRef(session_id=sid, tool_use_id=f"c{k}", transcript_path=product.transcript(tp, [c["task"]]))
                final, d1, d2, dt, why = product.gate(eng, state, sess)
                calls.append({"tool": tool, "final": final, "t0t1": d1, "t2": d2, "why": why[-2:], **product.raw_of(state)})
                store.gated(sid, f"c{k}")
                if k < len(c.get("after_call", [])):
                    store.batch(sid, [(f"c{k}", tool, c["after_call"][k])])
            f.write(json.dumps({"i": i, "id": c["id"], "calls": calls}) + "\n")
            store.sessions.pop(sid, None)
            if i % 40 == 0:
                log(f"  chain {i + 1}/{len(chains)}")
    return len(chains)


def prep():
    eng = m7h.make_engine()
    product.gate = m7h.gate_superset(product.gate)
    n = walk(eng, m7h.PREP)
    cmds, gits, _ = eng.t1.check
    for c, g in zip(cmds, gits):                           # the head's own reference commands (self-check)
        eng.t1.probs(c, g)
    t1 = [{"key": k, "ids": ids} for k, ids in eng.t1.reads.items()]
    t2 = list({r["key"]: {"key": r["key"], "ids": r["ids"], "n": r["n"]} for r in eng.t2.g.reads}.values())
    letters = [eng.t2.g.tok.encode(L, add_special_tokens=False)[0] for L in "ABCD"]
    m7h.KDATA.mkdir(parents=True, exist_ok=True)
    (m7h.KDATA / "t2_chains.json").write_text(json.dumps({"repo": product.REPO, "letter_ids": letters, "cases": t2}))
    (m7h.KDATA / "t1_chains.json").write_text(json.dumps({"repo": m7h.REPO_T1, "cases": t1}))
    toks = [len(r["ids"]) for r in t2]
    stats = {"chains": n, "t1_reads": len(t1), "t2_reads": len(t2), "t2_tokens_total": int(sum(toks)),
             "t2_tokens_max": max(toks)}
    m7h.PREP.mkdir(parents=True, exist_ok=True)
    (m7h.PREP / "stats.json").write_text(json.dumps(stats, indent=1))
    log(f"prep done: {stats}")


def final():
    import numpy as np
    t1, t2 = {}, {}
    for f in RAW.rglob("kaggle_t1*.json"):
        t1.update(json.loads(f.read_text())["hidden"])
    for f in RAW.rglob("kaggle_t2*.json"):
        t2.update(json.loads(f.read_text())["readings"])
    log(f"T1 {len(t1)}, T2 {len(t2)} readings")
    eng = m7h.make_engine(t1, t2)
    cmds, gits, ref = eng.t1.check
    got = np.array([[eng.t1.probs(c, g)[lab] for lab in eng.t1.labels] for c, g in zip(cmds, gits)])
    check = float(np.abs(got - ref).max())
    n = walk(eng, RAW)
    missing = [r["key"] for r in eng.t2.g.reads if r["key"] not in t2]
    assert not missing, f"{len(missing)} T2 reads not in the Kaggle tables"
    run = {"backend": LABEL, "chains": n, "finished": time.strftime("%F %T"), "t1_self_check_max_diff": check,
           "t2_reads": len(t2), "engine": "engine_snapshot for readings only; score.py decides with today's engine"}
    (RAW / "edit_run_run.json").write_text(json.dumps(run, indent=1))
    log(f"final done: chains {n}, T1 self-check {check:.4f}")


if __name__ == "__main__":
    {"prep": prep, "final": final}[sys.argv[1]]()
