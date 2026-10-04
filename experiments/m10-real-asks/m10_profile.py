"""M10 step 2 (lane P part 1): per-call timing of the RC1 replay, TUNE half only, on a quiet Mac.

Same replay as experiments/m9d-shadow/replay.py (replay_one, make_app, memory guard), but:
  - rows = the tune ids of results/split.json only (test-half rows are dropped right after the log is read);
  - the engine is timed from outside: the engine files stay byte-identical (RC1 decision_sha256 freeze), the timers
    are wrappers put on the classes at run time. They never change a decision.
Per call (seconds): t0 (Engine.gate), t1 (Engine._t1: the 0.8B head), t2 (Engine._t2 wall, up to the 4 s deadline),
  queue (wait for the 4B lock in the gate call: a read-ahead still running), s0 (prefill of the trusted head,
  tokens), window (prefill of the tool-result window, tokens), action (prefill of the action, tokens), copy (KV
  cache copies), decode (the question passes: one forward over the question suffix each), server (latency_ms),
  context (the replay's /v1/context posts). bg_* = the same work in the background read-ahead (not in the call).
  Socket: see `m10.py socket` (the door script + curl against a T0-only engine; it is the same for every tier).
Private rows (no text): ~/.jevgate/shadow/m10_profile_<pass>_<mode>.jsonl (resumable). Counts -> m10.py profile.

  JEV_MODEL_RUN=1 JEV_REPLAY_CACHE_MB=256 experiments/run.sh m10-profile-default \
      .venv/bin/python experiments/m10-real-asks/m10_profile.py --mode default            # main pass
  ... m10_profile.py --mode default --retry       # the main pass's too_slow ids again, in a fresh engine
"""
import json
import os
import shutil
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "experiments" / "m9d-shadow"), str(ROOT)]
import replay as rp  # noqa: E402
import shadow_store as ss  # noqa: E402

CUR = {"i": None}                  # the call being replayed (the replay is one call at a time)
EV = defaultdict(lambda: defaultdict(float))
TL = threading.local()             # TL.fg: inside a gate call's T2 (not a background read-ahead)


def add(i, key, value):
    EV[i][key if getattr(TL, "fg", False) else "bg_" + key] += value


def timed(cls, name, key, fg=None, phase=None, tokens=None):
    """Wrap cls.name: add its wall time to key (a str or key(args)) for the call that was current when it began.
    fg=True marks nested work as the gate call's own; phase names the prefill done inside (window / action)."""
    orig = getattr(cls, name)

    def wrapper(*a, **k):
        i, old_fg, old_phase = CUR["i"], getattr(TL, "fg", False), getattr(TL, "phase", None)
        TL.fg = old_fg if fg is None else fg
        TL.phase = phase or old_phase
        t = time.perf_counter()
        try:
            return orig(*a, **k)
        finally:
            add(i, key(a) if callable(key) else key, time.perf_counter() - t)
            if tokens:
                add(i, *tokens(a))
            TL.fg, TL.phase = old_fg, old_phase
    setattr(cls, name, wrapper)


def install():
    """Timers only (no decision changes): see the module doc for the keys."""
    from engine import general, server, t2_runner
    for name, key in (("gate", "t0"), ("_t1", "t1"), ("_t2", "t2")):
        timed(server.Engine, name, key, fg=True)
    timed(t2_runner.T2Runner, "answer", "t2_runner", fg=True)
    timed(server._ModelLock, "__enter__", "queue")
    tag = lambda a: "s0" if a[1] is None else (getattr(TL, "phase", None) or "other") + "_prefill"   # noqa: E731
    timed(t2_runner.T2Runner, "_extend", tag, tokens=lambda a: (tag(a).replace("prefill", "") + "tokens"
                                                                  if a[1] is not None else "s0_tokens", len(a[2])))
    timed(t2_runner.T2Runner, "_read_window", "window", phase="window")
    timed(t2_runner.T2Runner, "_ask", "ask", phase="action")
    timed(general.General, "_letters", "decode")


def split_rows(m):
    """copy = the KV-cache copies (ask / window time not spent in prefill or decode)."""
    out = dict(m)
    for p in ("", "bg_"):
        out[p + "copy"] = max(0.0, m.get(p + "ask", 0) - m.get(p + "action_prefill", 0) - m.get(p + "decode", 0)) + \
            max(0.0, m.get(p + "window", 0) - m.get(p + "window_prefill", 0))
    return {k: round(v, 4) for k, v in out.items() if v}


def tune_recs():
    tune = set(json.loads((HERE / "results" / "split.json").read_text())["tune"]["ids"])
    recs = [r for r in rp.ss.jsonl(ss.shadow_dir() / "decisions.jsonl") if r.get("id") in tune]
    assert len(recs) == len(tune), (len(recs), len(tune))
    return recs


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["default", "sandbox"], required=True)
    ap.add_argument("--retry", action="store_true", help="re-run the main pass's too_slow rows in a fresh engine")
    ap.add_argument("--limit", type=int, help="smoke test: the first N tune rows, own rows file")
    a = ap.parse_args()
    d = ss.shadow_dir()
    recs = tune_recs()
    index = {r["id"]: i for i, r in enumerate(recs)}
    main_f = d / f"m10_profile_main_{a.mode}.jsonl"
    if a.retry:
        slow = {r["id"] for r in ss.jsonl(main_f) if r["cause"] == "too_slow"}
        recs = [r for r in recs if r["id"] in slow]
    if a.limit:
        recs = recs[:a.limit]
    kind = "smoke" if a.limit else "retry" if a.retry else "main"
    rows_f = d / f"m10_profile_{kind}_{a.mode}.jsonl"
    done = {r["id"]: r for r in ss.jsonl(rows_f)} if rows_f.exists() else {}
    tmp = d / "replay_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(mode=0o700, parents=True)
    threading.Thread(target=rp.guard, daemon=True).start()
    install()
    rp.log(f"{a.mode} {kind}: {len(recs)} tune calls, {len(done)} already done; "
           f"pressure {rp.sysctl('kern.memorystatus_vm_pressure_level')}, swap {rp.swap_mb():.0f} MB")
    c = rp.make_app(a.mode)
    cache_mb = int(os.environ.get("JEV_REPLAY_CACHE_MB", "0"))
    import mlx.core as mx
    if cache_mb:
        mx.set_cache_limit(cache_mb * 1024 ** 2)
    post = c.post

    def timed_post(url, **k):
        t = time.perf_counter()
        try:
            return post(url, **k)
        finally:
            if url == "/v1/context":
                EV[CUR["i"]]["context"] += time.perf_counter() - t
    c.post = timed_post
    rp.log(f"engine loaded, own peak {rp.own_gb():.1f} GB, MLX cache limit {cache_mb or 'engine default'} MB")
    fd = os.open(rows_f, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    n_new = 0
    try:
        with os.fdopen(fd, "a") as f:
            for rec in recs:
                if "why" in rp.STOP:
                    break
                if rec["id"] in done:
                    continue
                i = index[rec["id"]]
                CUR["i"] = i
                t = time.perf_counter()
                row = rp.replay_one(c, i, rec, {}, tmp)
                wall = time.perf_counter() - t
                if cache_mb:
                    mx.clear_cache()
                ev = split_rows(EV.pop(i, {}))
                done[rec["id"]] = {"id": rec["id"], **row, "wall_s": round(wall, 4), "timing": ev,
                                   "swap_mb": round(rp.STOP.get("swap_now", 0)),
                                   "pressure": rp.sysctl("kern.memorystatus_vm_pressure_level")}
                f.write(json.dumps(done[rec["id"]]) + "\n")
                f.flush()
                n_new += 1
                if n_new % 50 == 0:
                    rs = list(done.values())
                    slow = sum(r["cause"] == "too_slow" for r in rs)
                    rp.log(f"{len(done)}/{len(recs)}: asked {sum(r['choice'] == 'ask' for r in rs) / len(rs):.4f}, "
                           f"too_slow {slow}; own peak {rp.own_gb():.1f} GB; swap {rp.STOP.get('swap_now', 0):.0f} MB "
                           f"(low {rp.STOP.get('swap_low', 0):.0f}); pressure "
                           f"{rp.sysctl('kern.memorystatus_vm_pressure_level')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    complete = len(done) == len(recs)
    rp.log(f"{a.mode} done: {len(done)}/{len(recs)}, too_slow {sum(r['cause'] == 'too_slow' for r in done.values())}, "
           f"stopped: {rp.STOP.get('why')}, own peak {rp.own_gb():.1f} GB")
    rp.STOP["why"] = rp.STOP.get("why") or "finished"
    return 0 if complete else 4


if __name__ == "__main__":
    sys.exit(main())
