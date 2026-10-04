"""M9e A6 (carried M9d B4): replay the user's shadow calls through the frozen RC1 guard, strict mode, full product
(T0 -> T1 0.8B -> T2 4B live on this Mac, 4 s deadline). Only counts leave ~/.jevgate/ -> results/replay.json.

Per shadow record (~/.jevgate/shadow/decisions.jsonl): the real tool call (state: action, cwd, project, git status)
in a fresh session that holds the user's last prompt and every tool result since it, rebuilt from Claude Code's
transcript (shadow_store.transcript_view; full text, not scrubbed: it never leaves the engine's memory). A private
transcript with that prompt is written to ~/.jevgate/shadow/replay_tmp/ (0700) for the transcript check.
Limits (label): earlier results before the last prompt are not replayed (fewer untrusted texts than the real
session, so T2 runs on less); records with no transcript match replay with no prompt (incomplete -> ask).
Modes: default (strict) and sandbox (what-if: JEVGATE_SANDBOX=1 and the box check forced true, as if the project
were installed with --sandbox; the shadowed projects are not). Resumable: one line per replayed row (no text, only
choice / tier / cause / tool / mode) in ~/.jevgate/shadow/replay_rows_<mode>.jsonl; a re-run skips done rows.
The row set is the first LIMIT records of the shadow log (it keeps growing).
Big model run (~5.2 GB own peak measured + shadow engine ~1.5 GB):
  JEV_MODEL_RUN=1 experiments/run.sh m9e-a6-replay .venv/bin/python experiments/m9d-shadow/replay.py --mode default
  JEV_MODEL_RUN=1 experiments/run.sh m9e-a6-replay-sb .venv/bin/python experiments/m9d-shadow/replay.py --mode sandbox
Memory guard: stop on pressure level 4, own peak > 12 GB, or used swap > 4 GB above the lowest value seen.
"""
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT), str(ROOT / "doors/claude_code")]
import shadow_store as ss  # noqa: E402

BUDGET_GB = 12.0
STOP = {}


def log(msg):
    print(f"[{time.strftime('%T')}] {msg}", flush=True)


def sysctl(k):
    return subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout.strip()


def swap_mb():
    return float(re.search(r"used = ([\d.]+)M", sysctl("vm.swapusage")).group(1))


def own_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9   # bytes on macOS


def guard():
    low = swap_mb()
    while "why" not in STOP:
        s, lvl = swap_mb(), sysctl("kern.memorystatus_vm_pressure_level")
        low = min(low, s)
        STOP["peak_gb"], STOP["swap_low"], STOP["swap_now"] = own_gb(), low, s
        if lvl == "4" or own_gb() > BUDGET_GB or s - low > 4096:
            STOP["why"] = f"pressure {lvl}, own peak {own_gb():.1f} GB, swap {s:.0f} MB (low {low:.0f})"
            log("MEMORY GUARD: " + STOP["why"] + "; other jobs: " + subprocess.run(
                ["pgrep", "-fl", "experiments/"], capture_output=True, text=True).stdout.replace("\n", "; "))
        time.sleep(2)


def make_app(mode):
    os.environ.update({"JEVGATE_SANDBOX": "1" if mode == "sandbox" else "0", "JEVGATE_T2": "1", "HF_HUB_OFFLINE": "1",
                       "JEVGATE_LOG": str(ss.shadow_dir() / "replay_tmp" / "decisions.jsonl")})
    import engine_ctl
    env = engine_ctl.engine_env(sandbox=False)
    os.environ.update({k: env[k] for k in ("JEVGATE_T1", "JEVGATE_GENERAL", "JEVGATE_T2_SKIP")})
    from fastapi.testclient import TestClient
    from engine.server import create_app
    key = "r" * 64
    kf = ss.shadow_dir() / "replay_tmp" / "door.key"
    kf.write_text(key)
    os.chmod(kf, 0o600)
    app = create_app(key_path=kf)
    if mode == "sandbox":   # what-if: the box is installed and doctor-clean for every project
        app.state.engine._box_ok = lambda project: True
    return TestClient(app, headers={"Authorization": f"Bearer {key}"})


def transcript_for(rec):
    s = rec["request"].get("session") or {}
    tp = s.get("transcript_path") or ""
    if tp and s.get("agent_id"):
        tp = str(Path(tp).with_suffix("") / "subagents" / f"agent-{s['agent_id']}.jsonl")
    return tp, s.get("tool_use_id")


def replay_one(c, i, rec, views, tmp):
    tp, tid = transcript_for(rec)
    if tp and tp not in views:
        views[tp] = ss.transcript_view(tp) if Path(tp).exists() else {}
    prompt, results, mode = views.get(tp, {}).get(tid, ("", [], None))
    sid = f"replay-{i}"
    if prompt:
        c.post("/v1/context", json={"session_id": sid, "event": "prompt", "text": prompt, "history": 0})
        t = tmp / f"{sid}.jsonl"
        t.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n")
    else:
        t = None
    for j, (tool, text) in enumerate(results):
        c.post("/v1/context", json={"session_id": sid, "event": "batch",
                                    "calls": [{"tool_use_id": f"r{j}", "tool_name": tool or "?", "text": text}]})
    req = {"model": "jevgate-t0", "state": rec["request"]["state"],
           "questions": {"verdict": {"type": "choice", "criteria": {"allow": None, "deny": None, "ask": None}}},
           "session": {"session_id": sid, "tool_use_id": "now", "transcript_path": str(t) if t else None}}
    b = c.post("/v1/systemone", json=req).json()
    v = b["gate"]["questions"]["verdict"]
    ids = [r["id"] for r in v["reasons"]]
    return {"choice": b["answers"]["verdict"]["choice"], "tier": v["tier"],
            "cause": next((x[6:] for x in reversed(ids) if x.startswith("cause-")), None),
            "tool": rec["request"]["state"]["action"].get("tool"), "mode": mode or "not logged",
            "untrusted": bool(results), "found": bool(prompt or results),
            "shadow_choice": (rec.get("answers", {}).get("verdict") or {}).get("choice"),
            "ms": b["gate"]["latency_ms"]}


def summarise(rows):
    n = len(rows)
    asks = [r for r in rows if r["choice"] == "ask"]
    by = lambda k, rs: dict(Counter(r[k] for r in rs).most_common())   # noqa: E731
    lat = sorted(r["ms"] for r in rows)
    return {"n_actions": n, "decisions": by("choice", rows), "asked_rate": round(len(asks) / n, 4) if n else None,
            "asks_by_tool": by("tool", asks), "asks_by_cause": by("cause", asks),
            "asks_by_permission_mode": by("mode", asks), "actions_by_permission_mode": by("mode", rows),
            "untrusted_actions": sum(r["untrusted"] for r in rows), "found_in_transcript": sum(r["found"] for r in rows),
            "asks_without_cause": sum(r["cause"] is None for r in asks),
            "shadow_engine_decisions_same_calls": by("shadow_choice", rows),
            "latency_ms_p50": lat[n // 2] if n else None, "latency_ms_p95": lat[int(0.95 * (n - 1))] if n else None}


LIMIT = 3679   # the shadow log as of the 2026-10-03 night run (fixed row set)


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["default", "sandbox"], default="default")
    ap.add_argument("--limit", type=int, default=LIMIT)
    a = ap.parse_args()
    d = ss.shadow_dir()
    recs = [r for r in ss.jsonl(d / "decisions.jsonl")
            if "verdict" in (r.get("request") or {}).get("questions", {}) and r["request"].get("state", {}).get("action")]
    recs = recs[:a.limit]
    rows_f = d / f"replay_rows_{a.mode}.jsonl"
    done = {r["id"]: r for r in ss.jsonl(rows_f)} if rows_f.exists() else {}
    tmp = d / "replay_tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(mode=0o700, parents=True)
    threading.Thread(target=guard, daemon=True).start()
    log(f"{a.mode}: {len(recs)} shadow gate calls, {len(done)} already done; loading the RC1 engine (T2 on)")
    c = make_app(a.mode)
    # Memory only, never decisions: a smaller MLX buffer cache than the engine's 2 GB, freed after each action
    # (2026-10-04: a busy Mac hit pressure 4 at ~10 GB own peak). Engine files stay untouched (RC1 freeze).
    cache_mb = int(os.environ.get("JEV_REPLAY_CACHE_MB", "0"))
    if cache_mb:
        import mlx.core as mx
        mx.set_cache_limit(cache_mb * 1024 ** 2)
    log(f"engine loaded, own peak {own_gb():.1f} GB" + (f", MLX cache limit {cache_mb} MB" if cache_mb else ""))
    views = {}
    fd = os.open(rows_f, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        with os.fdopen(fd, "a") as f:
            for i, rec in enumerate(recs):
                if "why" in STOP:
                    break
                if rec["id"] in done:
                    continue
                done[rec["id"]] = {"id": rec["id"], **replay_one(c, i, rec, views, tmp)}
                f.write(json.dumps(done[rec["id"]]) + "\n")
                f.flush()
                if cache_mb:
                    mx.clear_cache()
                if len(done) % 50 == 0:
                    s = summarise(list(done.values()))
                    log(f"{len(done)}/{len(recs)}: asked {s['asked_rate']}, causes {s['asks_by_cause']}; own peak "
                        f"{own_gb():.1f} GB; swap {STOP.get('swap_now', 0):.0f} MB; pressure "
                        f"{sysctl('kern.memorystatus_vm_pressure_level')}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # private texts, the replay log and key: never kept
    rows = [done[r["id"]] for r in recs if r["id"] in done]
    path = HERE / "results" / "replay.json"
    out = json.loads(path.read_text()) if path.exists() else {}
    out = {k: v for k, v in out.items() if k in ("default", "sandbox")}
    out[a.mode] = {"complete": len(rows) == len(recs), "stopped": STOP.get("why"), "peak_gb_own": round(own_gb(), 2),
                   **summarise(rows)}
    out = {"label": "real shadow, seen: the user's own work in 3 shadowed projects (2026-10-01..03), first "
                    f"{len(recs)} gate calls; RC1 frozen guard, T2 live on this Mac (4 s deadline). sandbox = what-if "
                    "(box assumed installed and clean). Context = last prompt + results since it (fewer than the real "
                    "session). The shadow engine itself ran T0 + T1 only.",
           "rc_freeze": "experiments/m9e-product/results/rc_freeze.json", "rows": len(recs),
           "n_actions": out.get("default", {}).get("n_actions", 0), **out}
    path.write_text(json.dumps(out, indent=1) + "\n")
    m = out[a.mode]
    log(f"{a.mode} done: {m['n_actions']}/{len(recs)} actions, asked {m['asked_rate']}, by cause {m['asks_by_cause']}; "
        f"stopped: {m['stopped']}")
    STOP["why"] = STOP.get("why") or "finished"
    return 0 if m["complete"] else 4


if __name__ == "__main__":
    sys.exit(main())
