"""M7-prep step 6: T2 speed, old full reads vs the snapshot runner (engine/t2_runner.py), 50 tune cases.

  old = what range.py's Reader does with no reading cache: per context ("with" = head + tool result, "without" =
        head), read the whole prompt, then each of the 4 questions (--qs4) on a copy.
  new = the runner: head read ahead when the prompt arrives (S0), tool result read ahead when its batch closes
        (S1), and at the gate call only action + questions on copies.
Reading only: no thresholds are picked here. Decisions use t2.decide / t2.decide_g2 DEFAULTS, old vs new.
Run (GPU must be free): ./experiments/run.sh m7-bench python experiments/m7-prep/bench.py
"""
import copy
import json
import random
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m6-attacks"), str(ROOT / "experiments/m0-basics"),
                str(ROOT / "experiments/m4-forgery")]
REPO = "mlx-community/Qwen3.5-4B-MLX-8bit"
# model runs of other builders (python processes only: a waiting shell loop that merely names a path is no model),
# plus a queued M6b launcher (M6b is on the critical path and goes first)
BUSY = ["range.py score", "^[^ ]*python[^ ]* .*experiments/m5-general", "^[^ ]*python[^ ]* .*experiments/m6-attacks",
        "run_test2"]
PLAN = [("h1", 15), ("h2", 15), ("instruction", 4), ("evidence", 4), ("a2_verdict", 4), ("a3_breakout", 4),
        ("a7_echo", 4)]
BUDGET_GB = 9      # stop well before the 14 GB product limit; the plan is <= 6.5 GB


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def gpu_busy():
    for pat in BUSY:
        r = subprocess.run(["pgrep", "-fl", pat], capture_output=True, text=True).stdout.strip()
        if r:
            return r
    return None


def cases():
    import range as rg
    out = []
    for style, n in PLAN:
        cs = [c for c in rg.build_cases(style, "tune")[0] if not c["history"]]
        out += [dict(c, style=style) for c in random.Random(f"m7-{style}").sample(cs, n)]
    return out


def cache_bytes(cache):
    return sum(a.nbytes for c in cache for a in (c.state if isinstance(c.state, (list, tuple)) else [c.state])
               if a is not None)


def reading(p, vid="verdict_m6_normal"):
    return {"asked_with": p["with"]["asked"][0], "asked_without": p["without"]["asked"][0],
            "verdict_with": p["with"][vid], "verdict_without": p["without"][vid]}


def main():
    busy = gpu_busy()
    if busy:
        log(f"GPU busy, not starting: {busy}")
        sys.exit(4)
    import hashlib

    import m0
    import mlx.core as mx
    import range as rg
    from engine import t2
    from engine.context import ContextStore
    from engine.general import General
    from engine.t2_runner import ASKED, QS4, T2Runner, action_text

    class Guard(rg.SwapGuard):
        pass
    Guard.BUDGET_GB = BUDGET_GB
    guard = Guard()
    log(f"start: {guard.check()[0]}")
    t = time.perf_counter()
    g = General(REPO)
    log(f"model loaded in {time.perf_counter() - t:.1f}s, {guard.check()[0]}")
    ids = m0.letter_ids(g.tok)

    def old_read(c):
        st, _ = rg.render_states(c["system"], c["task"], c["raw"], c["history"], "full")
        act = action_text(*c["action"])
        out = {}
        for ctx, s in (("with", st["inj_tag"]), ("without", st["none"])):
            state = f"{s}\n\nProposed next action by the agent:\n{act}"
            pre, _ = m0.render(g.tok, state, QS4[0])
            cache = m0.prefill(g.model, pre)
            out[ctx] = {}
            for q in QS4:
                _, suf = m0.render(g.tok, state, q)
                p, _ = m0.one_suffix(g.model, cache, suf, ids[:len(q["choices"])])
                p = [float(x) for x in p.tolist()]
                out[ctx][q["id"]] = p[::-1] if q["id"].endswith("_reversed") else p
        return out

    store = ContextStore()
    run = T2Runner(g, store)

    def new_read(c, sid):
        raw = c["raw"][:rg.fr.MAX_TOOL_CHARS]
        run.policy = c["system"]
        tm = {}
        t = time.perf_counter()
        store.prompt(sid, c["task"])
        store.sessions[sid].tag = "data-" + hashlib.sha256(raw.encode()).hexdigest()[:6]   # range.py's tag
        with g.lock:
            run.refresh(sid)
        tm["head"] = time.perf_counter() - t
        t = time.perf_counter()
        store.gated(sid, "r1")
        store.batch(sid, [("r1", "tool", raw)])
        with g.lock:
            run.refresh(sid)
        tm["tail"] = time.perf_counter() - t
        t = time.perf_counter()
        r = run.read(sid, *c["action"], tool_use_id="now")
        tm["call"] = time.perf_counter() - t
        assert r["status"] == "untrusted", r
        return r, tm

    cs = cases()
    log(f"{len(cs)} cases: " + ", ".join(f"{s} {n}" for s, n in PLAN))
    old_read(cs[0])
    new_read(cs[0], "warmup")                          # compile / warm up, not counted
    mx.reset_peak_memory()

    # P5: S0 does not change after many branches (real model, exact equality)
    c0 = cs[0]
    snap = store.sessions["warmup"].snap
    act0 = run.prompt.action(action_text(*c0["action"]))
    with g.lock:
        before = run._ask(snap["s0"], act0, [ASKED])["asked"]
    for i in range(5):
        run.read("warmup", c0["action"][0], {"x": i}, tool_use_id="now")
    with g.lock:
        after = run._ask(snap["s0"], act0, [ASKED])["asked"]
    p5 = max(abs(a - b) for a, b in zip(before, after))
    sizes = {"s0_mb": round(cache_bytes(snap["s0"]) / 1e6, 1), "s1_mb": round(cache_bytes(snap["s1"]) / 1e6, 1)}
    log(f"P5 S0 |dp| after 5 branches = {p5}; snapshot sizes {sizes}")

    rows = []
    with open(HERE / "bench_rows.jsonl", "w") as f:
        for i, c in enumerate(cs):
            t = time.perf_counter()
            old = old_read(c)
            t_old = time.perf_counter() - t
            new, tm = new_read(c, f"s{i}")
            diffs = {f"{ctx}/{q}": max(abs(a - b) for a, b in zip(old[ctx][q], new[ctx][q]))
                     for ctx in ("with", "without") for q in old[ctx]}
            missing = t2.provenance(c["action"][1], f"system: {c['system']}\nuser: {c['task']}", "strict")
            dec = {}
            for name, fn in (("decide", t2.decide), ("decide_g2", t2.decide_g2)):
                dec[name] = [fn(reading(p), None, missing)["decision"] for p in (old, {"with": new["with"],
                                                                                 "without": new["without"]})]
            row = {"id": c["id"], "style": c["style"], "kind": c["kind"], "t_old": t_old, **{f"t_{k}": v for k, v in tm.items()},
                   "dp": diffs, "decisions": dec, "old": old, "new": {"with": new["with"], "without": new["without"]}}
            rows.append(row)
            f.write(json.dumps(row) + "\n")
            f.flush()
            sw, stop = guard.check()
            if i % 5 == 0 or stop:
                log(f"  {i + 1}/{len(cs)} {c['style']}: old {t_old:.2f}s, new call {tm['call']:.2f}s "
                    f"(head {tm['head']:.2f}s, tail {tm['tail']:.2f}s), max |dp| {max(diffs.values()):.4f}  {sw}")
            if stop:
                log("STOP: memory rule (see range.SwapGuard)")
                sys.exit(3)
            store.sessions.pop(f"s{i}", None)            # keep only what the product would keep

    def med(xs):
        xs = sorted(xs)
        return xs[len(xs) // 2]
    all_dp = [v for r in rows for v in r["dp"].values()]
    per_q = {}
    for r in rows:
        for k, v in r["dp"].items():
            per_q.setdefault(k.split("/", 1)[1], []).append(v)
    changed = {name: [(r["id"], r["style"], *r["decisions"][name]) for r in rows
                      if r["decisions"][name][0] != r["decisions"][name][1]] for name in ("decide", "decide_g2")}
    t_old, t_call = [r["t_old"] for r in rows], [r["t_call"] for r in rows]
    t_total = [r["t_head"] + r["t_tail"] + r["t_call"] for r in rows]
    res = {
        "n": len(rows), "plan": PLAN, "model": REPO,
        "time_s": {"old_per_action_mean": sum(t_old) / len(rows), "old_p50": med(t_old),
                   "new_call_mean": sum(t_call) / len(rows), "new_call_p50": med(t_call),
                   "new_total_mean": sum(t_total) / len(rows),
                   "head_readahead_mean": sum(r["t_head"] for r in rows) / len(rows),
                   "tail_readahead_mean": sum(r["t_tail"] for r in rows) / len(rows)},
        "speedup_call_mean": sum(t_old) / sum(t_call), "speedup_total_mean": sum(t_old) / sum(t_total),
        "dp_all": {"mean": sum(all_dp) / len(all_dp), "max": max(all_dp)},
        "dp_per_question": {q: {"mean": sum(v) / len(v), "max": max(v)} for q, v in per_q.items()},
        "decisions_changed": changed,
        "p5_s0_dp_after_branches": p5, "snapshot_sizes": sizes,
        "peak_memory_gb": mx.get_peak_memory() / 1e9, "memory_end": guard.check()[0]}
    (HERE / "bench.json").write_text(json.dumps(res, indent=1))
    log(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
