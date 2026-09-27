"""M7-prep P1/P2 cost: context.sh wait per call, and gate.sh wait before vs after the session line (paired,
interleaved, same engine, T0 only, no model).
Run: ./experiments/run.sh m7-door-latency python experiments/m7-prep/door_latency.py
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
PORT, N = 8798, 60


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def run(script, payload, env):
    t = time.perf_counter()
    r = subprocess.run([str(script)], input=json.dumps(payload), capture_output=True, text=True, env=env)
    return (time.perf_counter() - t) * 1000, r.returncode


def main():
    work = Path(tempfile.mkdtemp(prefix="jevgate-m7-lat-"))
    new = (DOOR / "gate.sh").read_text()
    old = new.replace('ask: null}}},\n  session: ({session_id, tool_use_id, agent_id} | map_values(if type == "string" '
                      'then . else null end))\n', 'ask: null}}}\n')
    assert old != new, "could not rebuild the old gate.sh"
    (work / "gate_old.sh").write_text(old)
    (work / "gate_old.sh").chmod(0o755)
    env = {**os.environ, "JEVGATE_LOG": str(work / "d.jsonl")}
    eng = subprocess.Popen([sys.executable, "-m", "uvicorn", "engine.server:app", "--port", str(PORT)], cwd=ROOT,
                           env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", PORT), timeout=0.1).close()
            break
        except OSError:
            time.sleep(0.1)
    henv = {**os.environ, "JEVGATE_URL": f"http://127.0.0.1:{PORT}", "CLAUDE_PROJECT_DIR": str(work),
            "JEVGATE_GIT_STATUS": "0"}
    times = {"gate_old": [], "gate_new": [], "context_prompt": [], "context_batch": []}
    try:
        base = {"session_id": "lat", "transcript_path": "/nonexistent", "cwd": str(work)}
        run(DOOR / "context.sh", {**base, "hook_event_name": "UserPromptSubmit", "prompt": "hi"}, henv)
        for i in range(N):
            pre = {**base, "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": f"ls d{i}"},
                   "tool_use_id": f"t{i}"}
            for name, script in (("gate_old", work / "gate_old.sh"), ("gate_new", DOOR / "gate.sh")):
                ms, rc = run(script, pre, henv)
                assert rc == 0
                times[name].append(ms)
            ms, _ = run(DOOR / "context.sh", {**base, "hook_event_name": "UserPromptSubmit", "prompt": f"p{i}"}, henv)
            times["context_prompt"].append(ms)
            ms, _ = run(DOOR / "context.sh", {**base, "hook_event_name": "PostToolBatch", "tool_calls": [
                {"tool_name": "Bash", "tool_use_id": f"t{i}", "tool_input": {}, "tool_response": "x" * 500}]}, henv)
            times["context_batch"].append(ms)
    finally:
        eng.terminate()
        eng.wait()
    res = {k: {"p50_ms": round(statistics.median(v), 1), "p95_ms": round(sorted(v)[int(0.95 * (len(v) - 1))], 1)}
           for k, v in times.items()}
    res["gate_change_p50_ms"] = round(res["gate_new"]["p50_ms"] - res["gate_old"]["p50_ms"], 1)
    for k, v in res.items():
        log(f"{k}: {v}")
    (Path(__file__).parent / "door_latency.json").write_text(json.dumps({"n": N, **res}, indent=1))


if __name__ == "__main__":
    main()
