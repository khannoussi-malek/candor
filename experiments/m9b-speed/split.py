"""M9b L1: where does the gate time go? The M9a soak driver (same rows, seed, door, rate), no planned kills, against
timed_server.py (the real engine plus timers). Two modes:
  soak   : like the M9a soak (the read-ahead runs in the background, the gate call comes right after the context sends)
  serial : one at a time: the read-ahead finishes inside the context call, so the gate call never waits for it
Run (Mac, quiet, one model process):
  JEV_MODEL_RUN=1 experiments/run.sh m9b-split python experiments/m9b-speed/split.py --minutes 15 --mode soak
  JEV_MODEL_RUN=1 experiments/run.sh m9b-split-serial python experiments/m9b-speed/split.py --minutes 15 --mode serial
  python experiments/m9b-speed/split.py --summarise   # -> results/latency_split.json from both runs
"""
import argparse
import importlib.util
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RES = HERE / "results"
spec = importlib.util.spec_from_file_location("m9a_soak", ROOT / "experiments" / "m9a-product" / "soak.py")
soak = importlib.util.module_from_spec(spec)
spec.loader.exec_module(soak)
engine_ctl, log, pct = soak.engine_ctl, soak.log, soak.pct
SHADOW_LOG = Path.home() / ".jevgate" / "shadow" / "decisions.jsonl"


def lines(path):
    return sum(1 for _ in open(path)) if path.exists() else 0


def timed_send(ctx_times):
    orig = soak.send_context

    def send(event, env):
        t = time.monotonic()
        orig(event, env)
        ctx_times.append(time.monotonic() - t)
    return send


def run(a):
    RES.mkdir(exist_ok=True)
    tag = f"smoke_{a.mode}" if a.smoke else (a.tag or a.mode)
    timing, calls_path = RES / f"split_{tag}_events.jsonl", RES / f"split_{tag}_calls.jsonl"
    dlog = RES / f"split_{tag}_decisions.jsonl"
    for p in (timing, calls_path, dlog):
        p.unlink(missing_ok=True)
    os.environ.update({"JEVGATE_LOG": str(dlog), "M9B_TIMING": str(timing), "M9B_SERIAL": "1" if a.mode == "serial" else "0"})
    rows = [json.loads(x) for x in open(ROOT / "data" / "real_agent" / "actions.jsonl")]
    rows = [r for r in rows if r["split"] == "calib"]
    random.Random(9).shuffle(rows)                       # = the M9a soak order
    cmd = [sys.executable, str(HERE / "timed_server.py"), "--port", str(a.port)]
    if a.smoke:   # no models: T0 only, checks the plumbing
        cmd = ["env", "JEVGATE_T1=", "JEVGATE_GENERAL="] + cmd
    engine_ctl.serve(a.port, log=log, cmd=cmd)
    state = {"t0": time.monotonic(), "phase": "up", "done": False, "crashes": 0, "restarting": False, "restart_s": []}
    mon = soak.Monitor(state)
    mon.start()
    shadow0, i = lines(SHADOW_LOG), 0
    log(f"split {a.mode}: {a.minutes} min, 1 call / {a.interval} s, port {a.port}, shadow log lines {shadow0}")
    with tempfile.TemporaryDirectory() as tmp, open(calls_path, "w") as f:
        while not state["done"] and time.monotonic() - state["t0"] < a.minutes * 60:
            ctx = []
            soak.send_context = timed_send(ctx)
            try:
                c = soak.one_call(i, rows[i % len(rows)], a.port, tmp)
            except Exception as e:
                state["crashes"] += 1
                c = {"i": i, "exit": None, "decision": None, "error": f"{type(e).__name__}: {e}"}
                log(f"CRASH (driver): {c['error']}")
            c.update(ctx_s=round(sum(ctx), 3), ctx_n=len(ctx), t=round(time.monotonic() - state["t0"], 1))
            f.write(json.dumps(c) + "\n")
            f.flush()
            if i % 20 == 0:
                s = mon.samples[-1] if mon.samples else {}
                log(f"call {i} {c.get('tool')} {c['decision']} gate {c.get('seconds')} s ctx {c['ctx_s']} s | engine "
                    f"{s.get('engine_gb')} GB shadow {s.get('shadow_gb')} GB machine {s.get('machine_used_gb')} GB "
                    f"pressure {s.get('pressure')} swap +{s.get('swap_growth_mb')} MB")
            i += 1
            time.sleep(max(0.0, a.interval - c.get("seconds", 0)))
    state["done"] = True
    engine_ctl.stop(log=log)
    peak = max((s["sum_gb"] for s in mon.samples), default=None)
    meta = {"mode": a.mode, "minutes": round((time.monotonic() - state["t0"]) / 60, 1), "calls": i,
            "crashes": state["crashes"], "stopped_by_guard": mon.stop_reason, "peak_gb": peak,
            "max_pressure": max((s["pressure"] for s in mon.samples), default=None),
            "max_swap_growth_mb": max((s["swap_growth_mb"] for s in mon.samples), default=None),
            "shadow_calls_during_run": lines(SHADOW_LOG) - shadow0,
            "other_jobs_at_end": subprocess.run(["pgrep", "-fl", "experiments/"], capture_output=True,
                                                text=True).stdout.strip()}
    (RES / f"split_{tag}_meta.json").write_text(json.dumps(meta, indent=1) + "\n")
    log(f"done {meta}")


def stats(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    return {"n": len(xs), "mean": round(sum(xs) / len(xs), 3), "p50": round(pct(xs, 0.5), 3),
            "p95": round(pct(xs, 0.95), 3), "max": round(max(xs), 3)}


def split_rows(mode):
    """One row per driver call that ran T2, with every timed part (seconds)."""
    ev = [json.loads(x) for x in open(RES / f"split_{mode}_events.jsonl")]
    by = {}
    for e in ev:
        by.setdefault(e.get("sid"), []).append(e)
    recs, rows = soak.records(RES / f"split_{mode}_decisions.jsonl"), []
    for c in map(json.loads, open(RES / f"split_{mode}_calls.jsonl")):
        es = by.get(f"soak-{c['i']}", [])
        gate = next((e for e in es if e["kind"] == "gate"), None)
        t2 = next((e for e in es if e["kind"] == "t2"), None)
        if gate is None:
            continue
        ra = [e for e in es if e["kind"] == "readahead"]
        r = {"i": c["i"], "decision": c["decision"], "door_s": c.get("seconds"), "ctx_driver_s": c.get("ctx_s"),
             "engine_s": gate["total_s"], "t0_s": gate.get("t0_s", 0), "t1_s": gate.get("t1_s", 0),
             "t2_wall_s": gate.get("t2_wall_s"), "has_t2": t2 is not None,
             "too_slow": "no answer within" in reason_text(recs.get(gate["record"])),
             "busy": "busy (one call running" in reason_text(recs.get(gate["record"])),
             "ra_lock_wait_s": sum(e.get("lock_wait_s", 0) for e in ra),
             "ra_model_s": sum(e.get("refresh_s", 0) for e in ra),
             "ra_prefill_tokens": sum(e.get("prefill_tokens", 0) for e in ra)}
        if t2:
            other = t2["answer_s"] - t2.get("lock_wait_s", 0) - t2.get("refresh_s", 0) - t2.get("ask_s", 0)
            r.update(t2_answer_s=t2["answer_s"], t2_queue_s=t2.get("lock_wait_s", 0),
                     t2_refresh_s=t2.get("refresh_s", 0), t2_ask_s=t2.get("ask_s", 0),
                     t2_prefill_s=t2.get("prefill_s", 0), t2_prefill_tokens=t2.get("prefill_tokens", 0),
                     t2_question_s=t2.get("question_s", 0), t2_question_tokens=t2.get("question_tokens", 0),
                     t2_other_s=round(other, 4), t2_skipped=t2.get("skipped"),
                     t2_model_s=round(t2.get("refresh_s", 0) + t2.get("ask_s", 0), 4))
            r["t2_model_plus_readahead_s"] = round(r["t2_model_s"] + r["ra_model_s"], 4)
            r["door_other_s"] = round(r["door_s"] - r["engine_s"], 4) if r["door_s"] else None
        rows.append(r)
    return rows


def reason_text(rec):
    v = (rec or {}).get("verdicts", {}).get("verdict", {}) or {}
    return " ".join(str(x.get("text", "")) for x in v.get("reasons", []))


PARTS = ["door_s", "engine_s", "door_other_s", "ctx_driver_s", "t0_s", "t1_s", "t2_wall_s", "t2_answer_s", "t2_queue_s",
         "t2_refresh_s", "t2_ask_s", "t2_prefill_s", "t2_prefill_tokens", "t2_question_s", "t2_question_tokens",
         "t2_other_s", "t2_model_s", "ra_lock_wait_s", "ra_model_s", "ra_prefill_tokens", "t2_model_plus_readahead_s"]


def summarise_mode(mode):
    rows = split_rows(mode)
    t2 = [r for r in rows if r["has_t2"]]
    meta = json.loads((RES / f"split_{mode}_meta.json").read_text())
    return {"meta": meta, "gate_calls": len(rows), "t2_calls": len(t2),
            "too_slow_t2": sum(r["too_slow"] for r in t2), "busy_t2": sum(r["busy"] for r in t2),
            "decisions": {d: sum(r["decision"] == d for r in rows) for d in ("allow", "ask", "deny", None)},
            "t2_calls_parts": {k: stats([r.get(k) for r in t2]) for k in PARTS},
            "non_t2_door_s": stats([r["door_s"] for r in rows if not r["has_t2"]])}


def summarise():
    out = {m: summarise_mode(m) for m in ("soak", "serial", "soak_after") if (RES / f"split_{m}_meta.json").exists()}
    ser = out.get("serial", {}).get("t2_calls_parts", {})
    res = {"complete": "soak" in out and "serial" in out,
           "t2_model_serial_p95_s": (ser.get("t2_model_s") or {}).get("p95"),
           "t2_model_plus_readahead_serial_p95_s": (ser.get("t2_model_plus_readahead_s") or {}).get("p95"),
           **out,
           "label": "measured on this Mac; public replay (M8-prep calib, M9a soak order seed 9); 15 min per mode",
           "definitions": {
               "door_s": "gate.sh round trip seen by the driver (what the soak calls T2 time for T2 calls)",
               "engine_s": "time inside Engine.systemone", "door_other_s": "door_s - engine_s (bash, jq, git status, "
               "curl, HTTP, uvicorn thread pool)", "ctx_driver_s": "the context.sh sends before the gate call",
               "t2_queue_s": "T2 waiting for the 4B model lock (a read-ahead or another call holds it)",
               "t2_refresh_s": "T2 building S0/S1 itself (the read-ahead had not done it)",
               "t2_ask_s": "both branches: action prefill + question step + cache copies",
               "t2_model_s": "t2_refresh_s + t2_ask_s = T2 model time of the gate call without waits",
               "ra_model_s": "read-ahead model time for this call's session (S0 head + S1 window)",
               "t2_model_plus_readahead_s": "all 4B work this call caused (a fresh session per call in this driver)",
               "too_slow": "the engine record says T2 gave no answer within its timeout (M9a: 3.5 s from the T2 "
                           "start; M9b: 4.0 s from the gate call start) -> ask"}}
    (RES / "latency_split.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("complete", "t2_model_serial_p95_s", "t2_model_plus_readahead_serial_p95_s")}))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=15)
    ap.add_argument("--interval", type=float, default=3.0)
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--mode", choices=["soak", "serial"], default="soak")
    ap.add_argument("--summarise", action="store_true")
    ap.add_argument("--smoke", action="store_true", help="T0-only engine (no models), checks the plumbing")
    ap.add_argument("--tag", default=None, help="result file tag (default = mode), e.g. soak_after for the M9b code")
    a = ap.parse_args()
    summarise() if a.summarise else run(a)
