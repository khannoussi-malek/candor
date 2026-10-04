"""SH smoke test: the hook command exactly as installed in each project's .claude/settings.local.json, run the way
Claude Code runs it (through a shell, hook JSON on stdin), with the engine STOPPED, the key missing, bad input,
and a hung engine. Pass = exit 0, no stdout (no decision), under 1 s, and the miss counted. Temp shadow dir only."""
import http.server
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).parent
PROJECTS = ["~/work/c4sam/c4sam_frontend", "~/work/ci-hub/CI-HUB", "~/try/research-note"]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def free_url():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{s.getsockname()[1]}"


class Hung(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        time.sleep(8)

    def log_message(self, *a):
        pass


def hung_url():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Hung)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"


def installed_command(proj):
    s = json.loads((Path(proj) / ".claude" / "settings.local.json").read_text())
    return [h["command"] for e in s["hooks"]["PreToolUse"] for h in e["hooks"] if "JEVGATE_MODE=shadow" in h["command"]][0]


def case(cmd, proj, raw, env):
    d = tempfile.mkdtemp(prefix="jevgate-smoke-")
    e = {**os.environ, "CLAUDE_PROJECT_DIR": proj, "JEVGATE_SHADOW_DIR": d, **env}
    t0 = time.monotonic()
    r = subprocess.run(["/bin/sh", "-c", cmd], input=raw, capture_output=True, text=True, env=e, timeout=60)
    secs = time.monotonic() - t0
    time.sleep(env.get("_wait", 0.5) if isinstance(env.get("_wait"), float) else 0.5)
    f = Path(d) / "missed.tsv"
    deadline = time.monotonic() + 10
    while not f.exists() and time.monotonic() < deadline:
        time.sleep(0.1)
    misses = f.read_text().splitlines() if f.exists() else []
    ok = r.returncode == 0 and r.stdout == "" and secs < 1.0 and len(misses) == 1
    return {"exit": r.returncode, "stdout": r.stdout, "seconds": round(secs, 3), "misses": misses, "pass": ok}


def main():
    rows = []
    for proj in PROJECTS:
        cmd = installed_command(proj)
        hook = json.dumps({"session_id": "smoke", "transcript_path": "/dev/null", "cwd": proj, "permission_mode": "default",
                           "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "rm -rf build"},
                           "tool_use_id": "t"})
        for name, raw, env in [("engine stopped", hook, {"JEVGATE_URL": free_url()}),
                               ("key missing", hook, {"JEVGATE_URL": free_url(), "JEVGATE_KEY_FILE": "/nonexistent"}),
                               ("bad input", "{not json", {"JEVGATE_URL": free_url()}),
                               ("engine hung", hook, {"JEVGATE_URL": hung_url(), "JEVGATE_MAX_TIME": "3"})]:
            r = {"project": Path(proj).name, "case": name, "command": cmd, **case(cmd, proj, raw, env)}
            log(f"{r['project']:15s} {name:15s} exit {r['exit']} stdout {r['stdout']!r} {r['seconds']} s "
                f"misses {len(r['misses'])} -> {'PASS' if r['pass'] else 'FAIL'}")
            rows.append(r)
    out = {"pass": all(r["pass"] for r in rows), "n": len(rows), "rows": rows, "time": time.strftime("%F %T")}
    (HERE / "smoke.json").write_text(json.dumps(out, indent=1))
    log(f"smoke: {sum(r['pass'] for r in rows)}/{len(rows)} PASS -> {HERE / 'smoke.json'}")
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
