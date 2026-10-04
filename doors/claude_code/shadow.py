#!/usr/bin/env python3
"""SH shadow engine and status (log only).

  python doors/claude_code/shadow.py serve [--port 8765]   # T0 + T1 (0.8B), no T2; memory guard every 60 s
  python doors/claude_code/shadow.py status [--json]       # one line: engine up?, calls, asks, misses, installs
  python doors/claude_code/shadow.py agent install         # M9a G: start `serve` at login (launchd user agent)
  python doors/claude_code/shadow.py agent uninstall       # one command: stop it and remove the agent

The engine log and the hooks' miss count live in $JEVGATE_SHADOW_DIR (default ~/.jevgate/shadow, 0700),
never inside ~/try/jev. T2 is not live in shadow (one 4B at a time on this Mac); it is replayed offline later.
"""
import argparse
import importlib.util
import json
import os
import plistlib
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
T1_HEAD = ROOT / "engine" / "models" / "t1_head_0.8b-8.npz"
CACHE_LIMIT = 256 * 1024**2   # bytes of freed MLX buffers kept for reuse; the rest goes back to the OS
BUDGET_GB = 3.0     # own MLX memory; the 0.8B 8-bit is ~1 GB (estimate until measured)
PROJECTS = ["~/work/c4sam/c4sam_frontend", "~/work/ci-hub/CI-HUB",
            "~/try/research-note"]


def shadow_dir():
    return Path(os.environ.get("JEVGATE_SHADOW_DIR") or Path.home() / ".jevgate" / "shadow")


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def m7_common():
    spec = importlib.util.spec_from_file_location("m7common", ROOT / "experiments" / "m7-product" / "common.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def serve(port):
    if engine_up(f"http://127.0.0.1:{port}"):   # exit 0: launchd (KeepAlive on failure only) must not loop
        log(f"another engine already answers on :{port}; not starting a second one")
        return 0
    common = m7_common()
    busy = common.model_busy()
    if busy:   # ponytail: user allowed the small always-on shadow model next to one run (2026-10-01, question E)
        log(f"note: other experiment processes seen, starting anyway (shadow exception): {busy}")
    d = shadow_dir()
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.environ.update({"JEVGATE_T2": "0", "JEVGATE_T1": os.environ.get("JEVGATE_T1", str(T1_HEAD)),
                       "JEVGATE_LOG": str(d / "decisions.jsonl")})
    os.environ.pop("JEVGATE_GENERAL", None)   # no 4B in shadow
    sys.path.insert(0, str(ROOT))
    import uvicorn
    from engine.server import app   # create_app() reads the env above at import
    eng = app.state.engine
    log(f"shadow engine: T1 {'on' if eng.t1 else 'OFF: ' + str(eng.t1_error)}, T2 off, log {d / 'decisions.jsonl'}")
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(100):   # uvicorn fails inside its thread (e.g. port taken): do not idle as a fake "up"
        if engine_up(f"http://127.0.0.1:{port}"):
            break
        time.sleep(0.3)
    else:
        log(f"STOP: the engine did not start answering on :{port} within 30 s")
        return 1
    import mlx.core as mx
    # M9a: the free MLX cache grew 1.8 -> 3.1 GB over 126 calls and the 3 GB guard stopped serve (2026-10-01 15:32).
    mx.set_cache_limit(CACHE_LIMIT)
    guard = common.Guard()
    guard.BUDGET_GB = BUDGET_GB
    guard.SWAP_GROW_MB = 10**9   # ponytail: swap growth comes from the big runs, not this 1.8 GB process; stop only on critical pressure or own budget
    while not server.should_exit:
        text, stop = guard.check()
        log(f"up on :{port}; {text}; {one_line(status(f'http://127.0.0.1:{port}'))}")
        if stop:
            log(f"STOP: memory guard; other jobs: {common.other_jobs() or 'none'}. Hooks keep allowing (log only).")
            server.should_exit = True
            return 3
        time.sleep(60)
    return 0


# ---------- login agent (M9a, user answer G 2026-10-01). Keys checked in `man launchd.plist` on this Mac. ----------
LABEL = "local.jevgate.shadow"


def agent_plist():
    return Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def agent_spec():
    d = shadow_dir()
    return {
        "Label": LABEL,
        "ProgramArguments": [str(ROOT / ".venv" / "bin" / "python"), str(HERE / "shadow.py"), "serve"],
        "WorkingDirectory": str(ROOT),
        "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False},   # restart after a crash or a memory-guard stop (exit 3), not after exit 0
        "ThrottleInterval": 300,   # ponytail: at most one start per 5 min, so a memory-guard stop cannot loop model loads
        "ProcessType": "Interactive",   # no CPU / IO throttling: hook latency stays as in the SH test week
        "EnvironmentVariables": {"HOME": str(Path.home()), "JEVGATE_SHADOW_DIR": str(d), "PYTHONUNBUFFERED": "1",
                                 "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1",
                                 "TOKENIZERS_PARALLELISM": "false"},
        "StandardOutPath": str(d / "engine.log"),
        "StandardErrorPath": str(d / "engine.log"),
    }


def _launchctl(*args):
    return subprocess.run(["launchctl", *args], capture_output=True, text=True)


def agent_install():
    shadow_dir().mkdir(parents=True, exist_ok=True, mode=0o700)
    p = agent_plist()
    p.parent.mkdir(parents=True, exist_ok=True)
    _launchctl("bootout", f"gui/{os.getuid()}/{LABEL}")   # re-install = reload; "not loaded" is fine
    p.write_bytes(plistlib.dumps(agent_spec()))
    r = _launchctl("bootstrap", f"gui/{os.getuid()}", str(p))
    if r.returncode:
        raise RuntimeError(f"launchctl bootstrap failed ({r.returncode}): {r.stderr.strip()}")
    log(f"login agent installed: {p}; log {shadow_dir() / 'engine.log'}")


def agent_uninstall():
    _launchctl("bootout", f"gui/{os.getuid()}/{LABEL}")   # stops the engine; the hooks keep allowing (log only)
    agent_plist().unlink(missing_ok=True)
    log(f"login agent removed ({LABEL}); hooks stay installed, calls are counted as missed until you start serve")


def agent_status():
    return {"plist": agent_plist().exists(),
            "loaded": _launchctl("print", f"gui/{os.getuid()}/{LABEL}").returncode == 0}


def engine_up(url):
    try:
        with urllib.request.urlopen(url + "/v1/models", timeout=1):
            return True
    except OSError:
        return False


def status(url=None):
    sys.path.insert(0, str(ROOT))
    from engine.decision_log import summary
    d = shadow_dir()
    url = url or os.environ.get("JEVGATE_URL", "http://127.0.0.1:8765")
    logf, missf = d / "decisions.jsonl", d / "missed.tsv"
    s = summary(logf) if logf.exists() and logf.stat().st_size else {"records": 0, "by_tool_tier_answer": {}}
    missed = len(missf.read_text().splitlines()) if missf.exists() else 0
    n = s["records"] + missed
    by = s["by_tool_tier_answer"]
    marker = f"JEVGATE_MODE=shadow {HERE}/gate.sh"
    installed = [p for p in PROJECTS if marker in _read(Path(p) / ".claude" / "settings.local.json")]
    return {"engine_up": engine_up(url), "calls": n, "answered": s["records"], "missed": missed,
            "missed_share": round(missed / n, 4) if n else None, "ask_share": s.get("ask_share"),
            "deny": sum(c for k, c in by.items() if k.endswith("| deny")),
            "latency_ms_p50": s.get("latency_ms_p50"), "chain_ok": s.get("chain_ok"),
            "installed": [Path(p).name for p in installed], "dir": str(d)}


def _read(p):
    try:
        return p.read_text()
    except OSError:
        return ""


def one_line(st=None):
    st = st or status()
    return (f"shadow: engine {'UP' if st['engine_up'] else 'DOWN'} | {st['calls']} calls, ask {st['ask_share']}, "
            f"deny {st['deny']}, missed {st['missed']} ({st['missed_share']}) | p50 {st['latency_ms_p50']} ms | "
            f"installed {len(st['installed'])}/{len(PROJECTS)} {st['installed']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="shadow")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve").add_argument("--port", type=int, default=8765)
    sub.add_parser("status").add_argument("--json", action="store_true")
    sub.add_parser("agent").add_argument("action", choices=["install", "uninstall", "status"])
    a = ap.parse_args(argv)
    if a.cmd == "serve":
        return serve(a.port)
    if a.cmd == "agent":
        if a.action == "status":
            print(json.dumps(agent_status()))
            return 0
        agent_install() if a.action == "install" else agent_uninstall()
        return 0
    st = status()
    print(json.dumps(st, indent=1) if a.json else one_line(st))
    return 0


if __name__ == "__main__":
    sys.exit(main())
