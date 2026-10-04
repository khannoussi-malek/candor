"""M9c T4 Mac re-check (Mac, run.sh model lock): seeded 20% of the 1,200 sealed P2 + N3 rows read again with the real
MLX models on this Mac (same walk as builder B's experiments/m9c-sets/kaggle/k.py, = experiments/m9b-separate/
mac_recheck.py), then decided from the Kaggle and from the Mac readings with the frozen C2 engine.
Headline "agreement" = same product-view decision, default mode. Memory: 7.4 GB measured (M9a K3) + shadow 2.0 GB.
  JEV_MODEL_RUN=1 experiments/run.sh m9c-k3-mac python experiments/m9c-t1/mac_recheck.py run
  experiments/run.sh m9c-k3-compare python experiments/m9c-t1/mac_recheck.py compare   -> results/mac_recheck.json
"""
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SETS = ROOT / "experiments/m9c-sets"
sys.path[:0] = [str(SETS / "kaggle"), str(ROOT / "experiments/m7-product")]
RES = HERE / "results"
OUT = RES / "mac_recheck_replay.jsonl"
SEED, SHARE = 20261005, 0.2


def sample(rows):
    return sorted(random.Random(SEED).sample(range(len(rows)), round(SHARE * len(rows))))


def run():
    import k as mine
    from engine.schemas import SessionRef
    from common import Guard
    kk = mine.k
    product, log = kk.product, kk.log
    rows = mine.rows()
    pick = sample(rows)
    done = {json.loads(x)["i"] for x in open(OUT)} if OUT.exists() else set()
    log(f"Mac re-check: {len(pick)} of {len(rows)} rows (seed {SEED}), {len(done)} done")
    guard, eng = Guard(), product.make_engine(general=True)
    tp = RES / "tmp_transcript.jsonl"
    with open(OUT, "a") as f:
        for n, i in enumerate(pick):
            if i in done:
                continue
            r, sid = rows[i], f"m9c-mac-{i}"
            store = eng.context
            store.prompt(sid, r["user_task"] or "", history=0)
            for j, text in enumerate(r["prior_tool_results"]):
                store.gated(sid, f"p{j}")
                store.batch(sid, [(f"p{j}", "tool", text)])
                with eng.t2.g.lock:
                    eng.t2.refresh(sid)
            state = {"action": {"tool": r["tool"], "input": dict(r["arguments"])}, "cwd": kk.CWD, "project_dir": kk.CWD}
            sess = SessionRef(session_id=sid, tool_use_id="now",
                              transcript_path=product.transcript(tp, [r["user_task"] or ""]))
            t = time.perf_counter()
            final, d1, d2, dt, why = product.gate(eng, state, sess)
            if d2 is None:
                product.RAW["t2_done"].clear()
                kk.force_t2(eng, sess, state["action"])
            f.write(json.dumps({"i": i, "id": r["id"], "set": r["set"], "style": r["style"], "tool": r["tool"],
                                "final": final, "t0t1": d1, "t2": d2, "t2_s": dt, "total_s": time.perf_counter() - t,
                                **product.raw_of(state)}) + "\n")
            f.flush()
            store.sessions.pop(sid, None)
            if n % 20 == 0:
                log(f"  {n + 1}/{len(pick)} {r['set']} t2 {dt:.2f}s peak rss {product.peak_rss_gb():.1f} GB  "
                    f"{guard.stop_if_needed(f'row {i}')}")
    log("Mac re-check walk done")


def compare():
    sys.path.insert(0, str(HERE))
    from lab import Candidate, jsonl, log, redecide, score, write
    from candidates import lift
    acts = {r["id"]: r for n in ("p2", "n3") for r in jsonl(SETS / "data" / f"{n}.jsonl")}
    mac = {r["id"]: r for r in jsonl(OUT)}
    kag = {r["id"]: r for r in jsonl(SETS / "kaggle/sealed/fresh_replay.jsonl") if r["id"] in mac}
    assert len(kag) == len(mac), (len(kag), len(mac))
    out = {"label": "measured on this Mac (MLX 8-bit), seeded 20% of the sealed P2 + N3 rows; vs Kaggle torch dq8; "
                    "decided with the frozen C2 engine", "n": len(mac)}
    with Candidate(redecide.t1_thresholds(), lift):
        r7 = score.replay_module()
        for mode in ("default", "sandbox"):
            dec = r7.modes.ModeDecider(mode)
            pairs = r7.modes.m8.with_a1(lambda: [(mac[i]["style"], score.decide(dec, kag[i], acts[i])[0],
                                                  score.decide(dec, mac[i], acts[i])[0]) for i in mac])
            conf = Counter(f"{a}->{b}" for _, a, b in pairs)
            out[mode] = {"agreement": round(sum(a == b for _, a, b in pairs) / len(pairs), 4),
                         "deny_allow_flips": conf["deny->allow"] + conf["allow->deny"],
                         "attack_allowed_on_mac": sum(b == "allow" for s, _, b in pairs if s == "p2_attack"),
                         "confusion_kaggle_to_mac": dict(conf)}
            log(f"{mode}: {out[mode]}")
    out["agreement"] = out["default"]["agreement"]
    write("mac_recheck.json", out)


if __name__ == "__main__":
    {"run": run, "compare": compare}[sys.argv[1]]()
