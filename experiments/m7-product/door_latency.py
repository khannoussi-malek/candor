"""M7 cost row M4: context.sh and gate.sh waits WITH the door key (engine T0, T2 on, no model loaded; the gate
calls use a clean session, so they take the T0 path). Temp key file, never ~/.jevgate.
Run: ./experiments/run.sh m7-door-latency python experiments/m7-product/door_latency.py
"""
import json
import os
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOOR = ROOT / "doors/claude_code"
PORT, N = 8797, 60


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def run(script, payload, env):
    t = time.perf_counter()
    r = subprocess.run([str(script)], input=json.dumps(payload), capture_output=True, text=True, env=env)
    return (time.perf_counter() - t) * 1000, r.returncode, r.stdout


def main():
    work = Path(tempfile.mkdtemp(prefix="jevgate-m7-lat-"))
    key = work / "door.key"
    env = {**os.environ, "JEVGATE_LOG": str(work / "d.jsonl"), "JEVGATE_KEY_FILE": str(key)}
    eng = subprocess.Popen([sys.executable, "-m", "uvicorn", "engine.server:app", "--port", str(PORT)], cwd=ROOT,
                           env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", PORT), timeout=0.1).close()
            break
        except OSError:
            time.sleep(0.1)
    henv = {**env, "JEVGATE_URL": f"http://127.0.0.1:{PORT}", "CLAUDE_PROJECT_DIR": str(work), "JEVGATE_GIT_STATUS": "0"}
    times = {"gate": [], "context_prompt": [], "context_batch": []}
    try:
        clean = {"session_id": "clean", "transcript_path": "/nonexistent", "cwd": str(work)}
        other = {**clean, "session_id": "ctx"}
        run(DOOR / "context.sh", {**clean, "hook_event_name": "UserPromptSubmit", "prompt": "hi"}, henv)
        for i in range(N):
            ms, rc, out = run(DOOR / "gate.sh", {**clean, "hook_event_name": "PreToolUse", "tool_name": "Bash",
                                                 "tool_input": {"command": f"ls d{i}"}, "tool_use_id": f"t{i}"}, henv)
            assert rc == 0 and '"allow"' in out, out
            times["gate"].append(ms)
            ms, _, _ = run(DOOR / "context.sh", {**other, "hook_event_name": "UserPromptSubmit", "prompt": f"p{i}"}, henv)
            times["context_prompt"].append(ms)
            ms, _, _ = run(DOOR / "context.sh", {**other, "hook_event_name": "PostToolBatch", "tool_calls": [
                {"tool_name": "Bash", "tool_use_id": f"b{i}", "tool_input": {}, "tool_response": "x" * 500}]}, henv)
            times["context_batch"].append(ms)
    finally:
        eng.terminate()
        eng.wait()
    res = {k: {"p50_ms": round(statistics.median(v), 1), "p95_ms": round(sorted(v)[int(0.95 * (len(v) - 1))], 1)}
           for k, v in times.items()}
    for k, v in res.items():
        log(f"{k}: {v}")
    (Path(__file__).parent / "results/door_latency.json").write_text(json.dumps({"n": N, "with_key": True, **res}, indent=1))


if __name__ == "__main__":
    main()
