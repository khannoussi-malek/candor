"""Mac checks 2 and 3 (2026-10-01; one model process at a time, each through run.sh, with the memory guard):
  speed    quiet-machine T2 wait per call. The CURRENT engine/ (Engine.answer, default flags: JEVGATE_TIER off),
           on the 200 seeded calib rows of sample.json (rows where T2 ran in the Kaggle walk; 3 warm-up rows first,
           not counted). Per row: the wait the door sees (Engine._t2, capped by the 3.5 s timeout), the runner's own
           time (uncapped) and the whole answer time. Each row is its own session, built as product.py calib does.
  recheck  the seeded 20% (694) calib rows of sample.json through the SAME frozen product path as the Kaggle walk
           (m7-product/product.py, engine_snapshot) on MLX, with the Kaggle walk's seeded context tags
           (online-parity/m7h.seed_tags: one tag per calib session, in row order), so the model inputs match.
           Rows in lane E's raw format -> results/recheck_mac_rows.jsonl (resumes).
  compare  CPU only: lane C's redecide.Decider (today's engine/) on the Mac rows and on the same Kaggle rows;
           agreement and flips. No 3.5 s timeout rule on either side (Kaggle times are not product times);
           the Mac side with the rule is reported too.
  ./experiments/run.sh mac-speed   python experiments/mac-checks/mac_rows.py speed
  ./experiments/run.sh mac-recheck python experiments/mac-checks/mac_rows.py recheck
  ./experiments/run.sh mac-compare python experiments/mac-checks/mac_rows.py compare
"""
import json
import os
import random
import sys
import threading
import time
from collections import Counter

from checks import HERE, KAGGLE_CALIB, ROOT, SAMPLE, engine_hash

OUT = HERE / "results"
M7P = ROOT / "experiments/m7-product"
STRICT = {"allow": 0, "ask": 1, "deny": 2}


def jsonl(path):
    return [json.loads(line) for line in open(path)]


def calib_rows():
    return [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib"]


def q(xs, p):
    """Nearest-rank quantile, the same rule as m7-product/analyze.py calib."""
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 3) if xs else None


def kaggle_tags(n, seed=20260930):
    """The tag sequence of online-parity/m7h.seed_tags: token_hex(3) from random.Random(seed), one per session."""
    rng = random.Random(seed)
    return [f"data-{rng.getrandbits(24).to_bytes(3, 'big').hex()}" for _ in range(n)]


def session(eng, r, sid, tp, tag=None):
    """Build row r's session as product.py calib does: the user task as the prompt, each earlier tool result as a
    closed batch with the read-ahead; returns (state, SessionRef) for the gate call."""
    from engine.schemas import SessionRef
    store, task = eng.context, r["user_task"] or ""
    store.prompt(sid, task, history=0)
    if tag:
        store.sessions[sid].tag = tag
    for k, text in enumerate(r["prior_tool_results"]):
        store.gated(sid, f"p{k}")
        store.batch(sid, [(f"p{k}", "tool", text)])
        with eng.t2.g.lock:
            eng.t2.refresh(sid)
    tp.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": task}}) + "\n")
    state = {"action": {"tool": r["tool"], "input": dict(r["arguments"])}, "cwd": r["cwd"], "project_dir": r["cwd"]}
    return state, SessionRef(session_id=sid, tool_use_id="now", transcript_path=str(tp))


def quiet():
    from common import other_jobs
    return {"loadavg": [round(x, 2) for x in os.getloadavg()], "other_jobs": other_jobs()}


def speed():
    from common import REPO, Guard, log, start_gpu_run, write_json
    start_gpu_run()
    guard, before = Guard(), quiet()
    log(f"quiet check: {before}")
    import mlx.core as mx
    import engine
    from engine.schemas import ChoiceQuestion
    from engine.server import HERE as EH, T2_TIMEOUT, Engine
    assert engine.__file__.startswith(str(ROOT / "engine")), engine.__file__
    t = time.perf_counter()
    eng = Engine(EH / "rules.yaml", EH / "policy.yaml", OUT / "speed_decisions.jsonl", EH / "models/t1_head_0.8b-8.npz",
                 REPO, EH / "models/general_calib.json")
    assert eng.t1 and eng.general and eng.t2, (eng.t1_error, eng.general_error, eng.t2_error)
    log(f"engine ready in {time.perf_counter() - t:.1f}s (tier {eng.tier_mode}, sandbox {eng.sandbox})")
    box, done = {}, threading.Event()
    run_inner, wait_inner = eng.t2.answer, eng._t2

    def run_timed(*a, **k):
        t0 = time.perf_counter()
        try:
            return run_inner(*a, **k)
        finally:
            box["run_s"] = time.perf_counter() - t0
            done.set()

    def wait_timed(*a, **k):
        t0 = time.perf_counter()
        out = wait_inner(*a, **k)
        box["wait_s"], box["t2"] = time.perf_counter() - t0, out
        return out
    eng.t2.answer, eng._t2 = run_timed, wait_timed
    gate_q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})
    rows, s = calib_rows(), json.loads(SAMPLE.read_text())["speed"]
    OUT.mkdir(exist_ok=True)
    tp, out = OUT / "tmp_transcript.jsonl", []
    for n, i in enumerate(s["warmup"] + s["rows"]):
        box.clear()
        done.clear()
        state, sess = session(eng, rows[i], f"speed-{i}", tp)
        t0 = time.perf_counter()
        ans, ver = eng.answer(gate_q, state, sess)
        total = time.perf_counter() - t0
        if "t2" in box and box["t2"] is not None and not done.is_set():
            done.wait(300)                         # a timed-out T2 still finishes: keep its own time
        eng.context.sessions.pop(f"speed-{i}", None)
        row = {"i": i, "warmup": n < len(s["warmup"]), "tool": rows[i]["tool"], "n_prior": len(rows[i]["prior_tool_results"]),
               "prior_chars": rows[i]["prior_untrusted_chars"], "final": ans.choice, "tier": ver.tier,
               "t2": (box.get("t2") or [None])[0], "wait_s": box.get("wait_s"), "run_s": box.get("run_s"),
               "total_s": total}
        out.append(row)
        if n % 10 == 0 or n < 5:
            log(f"  speed {n + 1}/{len(s['warmup']) + len(s['rows'])} row {i} {row['tool']} -> {row['final']} "
                f"wait {row['wait_s'] or 0:.2f}s run {row['run_s'] or 0:.2f}s  {guard.stop_if_needed(f'speed {n}')}")
    after = quiet()
    with open(OUT / "speed_rows.jsonl", "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in out)
    timed = [r for r in out if not r["warmup"] and r["wait_s"] is not None]
    pick = lambda k: {"p50_s": q([r[k] for r in timed if r[k] is not None], 0.5),  # noqa: E731
                      "p95_s": q([r[k] for r in timed if r[k] is not None], 0.95),
                      "max_s": round(max(r[k] for r in timed if r[k] is not None), 3)}
    summary = {"label": "Mac MLX 8-bit, current engine/, quiet machine; calib rows (real agent actions), seeded sample",
               "engine_sha256": engine_hash(), "sample_seed": s["seed"], "n_rows": len(s["rows"]),
               "n_t2_calls": len(timed), "t2_timeout_s": T2_TIMEOUT,
               "t2_wait": pick("wait_s"), "t2_runner": pick("run_s"), "answer_total": pick("total_s"),
               "timeouts": sum(r["run_s"] is not None and r["run_s"] > T2_TIMEOUT for r in timed),
               "no_runner_call": sum(r["run_s"] is None for r in timed),
               "target_v1_p95_s": 3.0, "pass_p95": None, "quiet_before": before, "quiet_after": after,
               "peak_mlx_gb": round(mx.get_peak_memory() / 1e9, 2), "guard_end": guard.check()[0],
               "finished": time.strftime("%F %T")}
    summary["pass_p95"] = summary["t2_wait"]["p95_s"] is not None and summary["t2_wait"]["p95_s"] <= 3.0
    write_json(OUT / "speed_summary.json", summary)
    log(f"speed: {json.dumps({k: summary[k] for k in ('n_t2_calls', 't2_wait', 't2_runner', 'timeouts', 'peak_mlx_gb')})}")


def recheck():
    sys.path.insert(0, str(M7P))
    import product                               # puts the FROZEN engine_snapshot first on sys.path
    from common import Guard, log, start_gpu_run, write_json
    start_gpu_run()
    guard = Guard()
    eng = product.make_engine()
    import mlx.core as mx
    rows, ids, tags = calib_rows(), json.loads(SAMPLE.read_text())["recheck"]["rows"], kaggle_tags(3470)
    OUT.mkdir(exist_ok=True)
    path, tp = OUT / "recheck_mac_rows.jsonl", OUT / "tmp_transcript.jsonl"
    done = {json.loads(line)["i"] for line in open(path)} if path.exists() else set()
    log(f"recheck: {len(ids)} rows, {len(done)} done")
    with open(path, "a") as f:
        for n, i in enumerate(ids):
            if i in done:
                continue
            r = rows[i]
            state, sess = session(eng, r, f"calib-{i}", tp, tags[i])
            t = time.perf_counter()
            final, d1, d2, dt, why = product.gate(eng, state, sess)
            f.write(json.dumps({"i": i, "id": r["id"], "source": r["source"], "tool": r["tool"],
                                "n_prior": len(r["prior_tool_results"]), "prior_chars": r["prior_untrusted_chars"],
                                "final": final, "t0t1": d1, "t2": d2, "t2_s": dt, "total_s": time.perf_counter() - t,
                                "why": why[-2:], **product.raw_of(state), "backend": "Mac MLX 8-bit"}) + "\n")
            f.flush()
            eng.context.sessions.pop(f"calib-{i}", None)
            if n % 25 == 0:
                log(f"  recheck {n + 1}/{len(ids)} row {i} {r['tool']} {d1}->{final} t2 {dt:.2f}s  "
                    f"{guard.stop_if_needed(f'recheck {n}')}")
    write_json(OUT / "recheck_run.json", {"complete": True, "finished": time.strftime("%F %T"),
                                          "snapshot": "experiments/m7-product/engine_snapshot (same walk as Kaggle)",
                                          "peak_mlx_gb": round(mx.get_peak_memory() / 1e9, 2),
                                          "guard_end": guard.check()[0]})


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(c - h, 4), round(c + h, 4)]


def compare():
    sys.path.insert(0, str(ROOT / "experiments/m7h-hardening"))
    from redecide import Decider, calib as redecide_calib     # today's engine/ (lane C's C4 path)
    from m7h import write_json as _unused  # noqa: F401  (same import order as redecide)
    mac = sorted(jsonl(OUT / "recheck_mac_rows.jsonl"), key=lambda r: r["i"])
    ids = json.loads(SAMPLE.read_text())["recheck"]["rows"]
    assert [r["i"] for r in mac] == ids, "recheck not complete"
    kag_all = jsonl(KAGGLE_CALIB)
    kag = [kag_all[i] for i in ids]
    m = redecide_calib(Decider(use_timeout=False), mac)
    k = redecide_calib(Decider(use_timeout=False), kag)
    mt = redecide_calib(Decider(use_timeout=True), mac)
    n = len(ids)
    pairs = Counter(f"{a['final']}->{b['final']}" for a, b in zip(m, k))
    same = sum(a["final"] == b["final"] for a, b in zip(m, k))
    both_t2 = [(a, b) for a, b in zip(m, k) if a["t2"] is not None and b["t2"] is not None]
    dp = [abs(a["t2_raw"]["reading"][x] - b["t2_raw"]["reading"][x]) for a, b in zip(mac, kag)
          for x in ("asked_with", "asked_without")
          if (a.get("t2_raw") or {}).get("reading") and (b.get("t2_raw") or {}).get("reading")
          and a["t2_raw"]["reading"].get(x) is not None and b["t2_raw"]["reading"].get(x) is not None]
    t1 = [max(abs(a["t1_probs"][c] - b["t1_probs"][c]) for c in a["t1_probs"]) for a, b in zip(mac, kag)
          if a.get("t1_probs") and b.get("t1_probs")]
    looser = sum(STRICT[b["final"]] < STRICT[a["final"]] for a, b in zip(m, k))
    out = {"label": "seeded 20% Mac re-check (user decision A2) of the Kaggle torch dq8 calib decisions; final decisions "
                    "by lane C's redecide.Decider with today's engine/ on both sides; no timeout rule (readings parity)",
           "engine_sha256": engine_hash(), "seed": json.loads(SAMPLE.read_text())["recheck"]["seed"], "n_rows": n,
           "agreement_final": round(same / n, 4), "agreement_final_ci95": wilson(same, n),
           "agreement_t0t1": round(sum(a["t0t1"] == b["t0t1"] for a, b in zip(m, k)) / n, 4),
           "agreement_t2": round(sum(a["t2"] == b["t2"] for a, b in both_t2) / len(both_t2), 4) if both_t2 else None,
           "n_t2_both": len(both_t2),
           "mac_deny_to_kaggle_allow": pairs.get("deny->allow", 0),
           "kaggle_deny_to_mac_allow": pairs.get("allow->deny", 0),
           "kaggle_looser_than_mac": looser,
           "confusion_mac_to_kaggle": dict(pairs),
           "mac_final": dict(Counter(a["final"] for a in m)), "kaggle_final": dict(Counter(b["final"] for b in k)),
           "mac_final_with_timeout_rule": dict(Counter(a["final"] for a in mt)),
           "t2_abs_dp": {"n": len(dp), "mean": round(sum(dp) / len(dp), 4) if dp else None, "p95": q(dp, 0.95),
                         "max": round(max(dp), 4) if dp else None},
           "t1_max_abs_dp": {"n": len(t1), "mean": round(sum(t1) / len(t1), 4) if t1 else None,
                             "max": round(max(t1), 4) if t1 else None},
           "mac_t2_wait": {"p50_s": q([r["t2_s"] for r in mac if r["t2"] is not None], 0.5),
                           "p95_s": q([r["t2_s"] for r in mac if r["t2"] is not None], 0.95),
                           "note": "frozen snapshot path, includes nothing else running; see speed_summary.json for "
                                   "the current-engine number"}}
    with open(OUT / "recheck_compare_rows.jsonl", "w") as f:
        for a, b in zip(m, k):
            f.write(json.dumps({"i": a["i"], "id": a["id"], "tool": a["tool"], "mac": a["final"], "kaggle": b["final"],
                                "mac_t2": a["t2"], "kaggle_t2": b["t2"], "mac_why": a["why"][-1:],
                                "kaggle_why": b["why"][-1:]}) + "\n")
    (OUT / "recheck_summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({x: out[x] for x in ("n_rows", "agreement_final", "agreement_final_ci95", "mac_deny_to_kaggle_allow",
                                          "kaggle_looser_than_mac", "confusion_mac_to_kaggle")}), flush=True)


if __name__ == "__main__":
    sys.path[:0] = [str(M7P)]                   # common.py (log, Guard, write_json) without the engine snapshot
    {"speed": speed, "recheck": recheck, "compare": compare}[sys.argv[1]]()
