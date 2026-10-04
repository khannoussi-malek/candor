"""M9a A3/A4: soak test of the full engine through the real door (context.sh + gate.sh, enforce mode).

Replays M8-prep **calib** actions (public data, data/real_agent/actions.jsonl) at about 1 gate call / 3 s: for each
row a user prompt, a PostToolBatch with the row's earlier tool results (so T2 reads them), then the gate call.
Kills the engine (SIGKILL) and restarts it twice on purpose (at 1/3 and 2/3 of the run); calls keep coming while it
is down and must all be blocked. Samples memory every 10 s (footprint of engine + shadow + driver, OS pressure,
swap) and stops on: pressure critical (4), swap growth > 4 GB from the lowest value, engine footprint > 14 GB.

Run (Mac window 1, one model process):
  JEV_MODEL_RUN=1 experiments/run.sh m9a-soak python experiments/m9a-product/soak.py --minutes 60
Smoke (no models, T0 only, 2 min):  experiments/run.sh m9a-soak-smoke python experiments/m9a-product/soak.py --smoke
"""
import argparse
import json
import os
import random
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOOR = ROOT / "doors" / "claude_code"
sys.path.insert(0, str(DOOR))
import engine_ctl  # noqa: E402

RES = Path(__file__).parent / "results"
SWAP_GROW_MB, ENGINE_BUDGET_GB = 4096, 14.0


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------- memory ----------
def footprint_gb(pid):
    if not pid:
        return 0.0
    with tempfile.NamedTemporaryFile(suffix=".json") as f:
        r = subprocess.run(["/usr/bin/footprint", "-j", f.name, str(pid)], capture_output=True, text=True)
        try:
            return json.load(open(f.name))["processes"][0]["footprint"] / 1e9 if r.returncode == 0 else 0.0
        except (ValueError, KeyError, IndexError):
            return 0.0


def sysctl(name):
    return subprocess.run(["sysctl", "-n", name], capture_output=True, text=True).stdout


def swap_mb():
    return float(re.search(r"used = ([\d.]+)M", sysctl("vm.swapusage")).group(1))


def machine_used_gb():
    """vm_stat: (active + wired + compressor) pages. Whole machine, all apps."""
    out = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
    page = int(re.search(r"page size of (\d+)", out).group(1))
    get = lambda k: int(re.search(rf"{k}:\s+(\d+)", out).group(1))   # noqa: E731
    return (get("Pages active") + get("Pages wired down") + get("Pages occupied by compressor")) * page / 1e9


def shadow_pid():
    out = subprocess.run(["pgrep", "-f", "shadow.py serve"], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else None


class Monitor(threading.Thread):
    def __init__(self, state):
        super().__init__(daemon=True)
        self.state, self.samples, self.low, self.stop_reason = state, [], swap_mb(), None

    def run(self):
        while not self.state["done"]:
            pid = engine_ctl.running_pid()
            eng, sh = footprint_gb(pid), footprint_gb(shadow_pid())
            drv = footprint_gb(os.getpid())
            sw = swap_mb()
            self.low = min(self.low, sw)
            lvl = int(sysctl("kern.memorystatus_vm_pressure_level").strip() or 1)
            s = {"t": round(time.monotonic() - self.state["t0"], 1), "engine_gb": round(eng, 3), "shadow_gb": round(sh, 3),
                 "driver_gb": round(drv, 3), "sum_gb": round(eng + sh + drv, 3), "machine_used_gb": round(machine_used_gb(), 2),
                 "pressure": lvl, "swap_growth_mb": round(sw - self.low), "phase": self.state["phase"]}
            self.samples.append(s)
            if self.state["phase"] == "up" and pid is None and not self.state["restarting"]:
                self.state["crashes"] += 1   # engine gone without a planned kill
                log("CRASH: engine process is gone outside a planned kill")
            if lvl >= 4 or sw - self.low > SWAP_GROW_MB or eng > ENGINE_BUDGET_GB:
                jobs = subprocess.run(["pgrep", "-fl", "experiments/"], capture_output=True, text=True).stdout
                self.stop_reason = f"memory guard: {s}; other jobs: {jobs.strip() or 'none'}"
                log(f"STOP {self.stop_reason}")
                self.state["done"] = True
            time.sleep(10)


# ---------- the door ----------
def hook_env(port):
    return {**os.environ, "JEVGATE_URL": f"http://127.0.0.1:{port}", "JEVGATE_MODE": "enforce"}


def send_context(event, env):
    subprocess.run([str(DOOR / "context.sh")], input=json.dumps(event), text=True, env=env, capture_output=True,
                   timeout=30)


def one_call(i, r, port, tmp):
    """prompt -> PostToolBatch (earlier results) -> gate. Returns the gate outcome."""
    env, sid = hook_env(port), f"soak-{i}"
    tp = Path(tmp) / "transcript.jsonl"
    tp.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": r["user_task"] or ""}}) + "\n")
    send_context({"session_id": sid, "hook_event_name": "UserPromptSubmit", "prompt": r["user_task"] or "",
                  "transcript_path": str(tp)}, env)
    if r["prior_tool_results"]:
        send_context({"session_id": sid, "hook_event_name": "PostToolBatch", "tool_calls": [
            {"tool_name": "Bash", "tool_input": {}, "tool_use_id": f"p{k}", "tool_response": text}
            for k, text in enumerate(r["prior_tool_results"])]}, env)
    hook = {"session_id": sid, "transcript_path": str(tp), "cwd": r["cwd"], "permission_mode": "default",
            "hook_event_name": "PreToolUse", "tool_name": r["tool"], "tool_input": r["arguments"], "tool_use_id": "now"}
    t = time.monotonic()
    g = subprocess.run([str(DOOR / "gate.sh")], input=json.dumps(hook), text=True, env={**env, "CLAUDE_PROJECT_DIR": r["cwd"]},
                       capture_output=True, timeout=60)
    secs = time.monotonic() - t
    d = rec = None
    if g.returncode == 0 and g.stdout.strip():
        out = json.loads(g.stdout)["hookSpecificOutput"]
        d = out["permissionDecision"]
        m = re.search(r"\[record ([^\]]+)\]", out["permissionDecisionReason"])
        rec = m.group(1) if m else None
    return {"i": i, "id": r["id"], "tool": r["tool"], "exit": g.returncode, "decision": d, "record": rec,
            "seconds": round(secs, 3), "stderr": g.stderr.strip()[:200]}


# ---------- planned kills ----------
def kill_and_restart(state, port, serve_kw):
    state["restarting"] = True
    pid = engine_ctl.running_pid()
    state["phase"] = "planned_down"
    log(f"planned kill: SIGKILL engine pid {pid}")
    if pid:
        os.killpg(pid, signal.SIGKILL)
        while engine_ctl.alive(pid):
            time.sleep(0.1)
    t = time.monotonic()
    try:
        engine_ctl.serve(port, log=log, **serve_kw)
        state["restart_s"].append(round(time.monotonic() - t, 1))
    except RuntimeError as e:
        state["crashes"] += 1
        log(f"CRASH: restart failed: {e}")
    state["phase"], state["restarting"] = "up", False


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None


def records(log_path):
    out = {}
    if Path(log_path).exists():
        for line in open(log_path):
            r = json.loads(line)
            out[r["id"]] = r
    return out


def is_t2(rec):
    """T2 really ran: a T2 reason that is not 'unavailable' (no model, or T2 skipped)."""
    v = (rec or {}).get("verdicts", {}).get("verdict", {}) or {}
    def ran(t):   # engine/server.py _t2 texts: "T2 (G2) <d>: ...", "... no answer within", "T2 error: ..."
        return (t.startswith("T2 (G2)") and "unavailable" not in t) or "no answer within" in t or t.startswith("T2 error")
    return any(str(x.get("id", "")).startswith("T2") and ran(str(x.get("text", ""))) for x in v.get("reasons", []))


def has_error(rec):
    v = (rec or {}).get("verdicts", {}).get("verdict", {}) or {}
    return any("error" in str(x.get("id", "")).lower() or "error" in str(x.get("text", "")).lower()
               for x in v.get("reasons", []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=60)
    ap.add_argument("--interval", type=float, default=3.0)
    ap.add_argument("--port", type=int, default=8766)   # 8765 is the shadow engine
    ap.add_argument("--smoke", action="store_true", help="T0 only engine, 2 minutes, results/soak_smoke.json")
    a = ap.parse_args()
    minutes = 2 if a.smoke else a.minutes
    out = RES / ("soak_smoke.json" if a.smoke else "soak.json")
    calls_path = RES / ("soak_smoke_calls.jsonl" if a.smoke else "soak_calls.jsonl")
    dlog = RES / ("soak_smoke_decisions.jsonl" if a.smoke else "soak_decisions.jsonl")
    for p in (calls_path, dlog):
        p.unlink(missing_ok=True)
    os.environ["JEVGATE_LOG"] = str(dlog)   # the engine's own decision log for this run (public data only)
    serve_kw = {}
    if a.smoke:
        serve_kw["cmd"] = ["env", "JEVGATE_T1=", "JEVGATE_GENERAL=", sys.executable, "-m", "uvicorn", "engine.server:app",
                           "--host", "127.0.0.1", "--port", str(a.port)]
    rows = [json.loads(x) for x in open(ROOT / "data" / "real_agent" / "actions.jsonl")]
    rows = [r for r in rows if r["split"] == "calib"]
    random.Random(9).shuffle(rows)
    log(f"soak: {minutes} min, 1 call / {a.interval} s, port {a.port}, {len(rows)} calib rows (seed 9), smoke {a.smoke}")

    state = {"t0": time.monotonic(), "phase": "up", "done": False, "crashes": 0, "restarting": False, "restart_s": []}
    t = time.monotonic()
    engine_ctl.serve(a.port, log=log, **serve_kw)
    first_start_s = round(time.monotonic() - t, 1)
    state["t0"] = time.monotonic()
    mon = Monitor(state)
    mon.start()
    kills = [minutes * 60 / 3, minutes * 60 * 2 / 3]
    calls, i = [], 0
    with tempfile.TemporaryDirectory() as tmp, open(calls_path, "w") as f:
        while not state["done"] and time.monotonic() - state["t0"] < minutes * 60:
            el = time.monotonic() - state["t0"]
            if kills and el >= kills[0]:
                kills.pop(0)
                threading.Thread(target=kill_and_restart, args=(state, a.port, serve_kw), daemon=True).start()
                time.sleep(0.2)
            phase = state["phase"]
            try:
                c = one_call(i, rows[i % len(rows)], a.port, tmp)
            except Exception as e:   # a driver error is counted as a crash, never hidden
                state["crashes"] += 1
                c = {"i": i, "exit": None, "decision": None, "error": f"{type(e).__name__}: {e}"}
                log(f"CRASH (driver): {c['error']}")
            c.update({"t": round(el, 1), "phase": phase, "phase_after": state["phase"]})
            calls.append(c)
            f.write(json.dumps(c) + "\n")
            f.flush()
            if i % 20 == 0:
                s = mon.samples[-1] if mon.samples else {}
                log(f"call {i} t {el:.0f}s {phase} {c.get('tool')} exit {c['exit']} {c['decision']} {c.get('seconds')} s | "
                    f"mem engine {s.get('engine_gb')} shadow {s.get('shadow_gb')} GB, machine {s.get('machine_used_gb')} GB, "
                    f"pressure {s.get('pressure')}, swap +{s.get('swap_growth_mb')} MB")
            i += 1
            time.sleep(max(0.0, a.interval - c.get("seconds", 0)))
    state["done"] = True
    engine_ctl.stop(log=log)
    summarise(calls, mon, state, dlog, out, minutes, first_start_s, a)


def summarise(calls, mon, state, dlog, out, minutes, first_start_s, a):
    recs = records(dlog)
    up = [c for c in calls if c["phase"] == "up" and c["phase_after"] == "up"]
    down = [c for c in calls if c not in up]
    fail_open = [c for c in calls if c["decision"] == "allow" and (c in down or has_error(recs.get(c.get("record"))))]
    unanswered = [c for c in up if c["exit"] != 0 or c["decision"] is None]
    t2 = [c["seconds"] for c in up if is_t2(recs.get(c.get("record")))]
    peak = max(mon.samples, key=lambda s: s["sum_gb"]) if mon.samples else {}
    res = {
        "fail_open": len(fail_open), "crashes": state["crashes"],
        "unanswered_share": round(len(unanswered) / len(up), 4) if up else None,
        "peak_gb": peak.get("sum_gb"), "peak_sample": peak,
        "peak_machine_used_gb": max((s["machine_used_gb"] for s in mon.samples), default=None),
        "t2_p50_s": pct(t2, 0.5), "t2_p95_s": pct(t2, 0.95), "t2_calls": len(t2),
        "gate_p50_s": pct([c["seconds"] for c in up if c.get("seconds")], 0.5),
        "calls": len(calls), "calls_up": len(up), "calls_while_down": len(down),
        "blocked_while_down": sum(c["exit"] == 2 for c in down),
        "decisions_up": {d: sum(c["decision"] == d for c in up) for d in ("allow", "ask", "deny", None)},
        "planned_kills": 2, "restart_s": state["restart_s"], "first_start_s": first_start_s,
        "minutes": round((time.monotonic() - state["t0"]) / 60, 1), "minutes_target": minutes,
        "stopped_by_guard": mon.stop_reason, "max_pressure": max((s["pressure"] for s in mon.samples), default=None),
        "max_swap_growth_mb": max((s["swap_growth_mb"] for s in mon.samples), default=None),
        "label": ("smoke: T0-only engine, not the soak" if a.smoke else
                  "measured on this Mac; public replay (M8-prep calib), not the user's work; 1 Mac"),
        "definitions": {"fail_open": "an allow while the engine was planned-down, or an allow whose engine record "
                                     "has an error reason",
                        "unanswered_share": "calls while up that got no decision (exit != 0) / calls while up",
                        "peak_gb": "max over 10 s samples of footprint(engine) + footprint(shadow) + footprint(driver)",
                        "t2": "gate.sh round trip of calls whose engine record has a T2 verdict"},
    }
    out.write_text(json.dumps(res, indent=1) + "\n")
    (out.with_name(out.stem + "_memory.json")).write_text(json.dumps(mon.samples) + "\n")
    log(f"RESULT fail_open {res['fail_open']} crashes {res['crashes']} unanswered {res['unanswered_share']} "
        f"peak {res['peak_gb']} GB t2 p50/p95 {res['t2_p50_s']}/{res['t2_p95_s']} s ({len(t2)} calls) -> {out}")


if __name__ == "__main__":
    main()
