"""M9a A2: fail-closed through the real door (gate.sh), both modes, one case list.
enforce: every case blocks (exit 2), or for a model load error the engine answers ask/deny (never allow).
shadow: no case ever blocks (exit 0, no output). experiments/m9a-product/failclosed.py counts the same cases."""
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from test_gate import GATE, PROJ, ROOT, fake_server, free_port, hook

BASH = hook("Bash", {"command": "python build.py"})
ANS = lambda d: json.dumps({"answers": {"verdict": {"choice": d}}}).encode()   # noqa: E731

# (name, kind, arg): kind "fake" = fake engine (body, status, delay); "door" = env for the hook; "engine" = real
# engine started with this env (a model or file that does not load).
CASES = [
    ("engine down", "down", None),
    ("engine slow (> MAX_TIME)", "fake", (ANS("allow"), 200, 3.0)),
    ("engine HTTP 500", "fake", (b'{"detail": "boom"}', 500, 0.0)),
    ("engine HTTP 403 (wrong key)", "fake", (b'{"detail": "missing or wrong door key"}', 403, 0.0)),
    ("engine bad JSON", "fake", (b"<html>not json</html>", 200, 0.0)),
    ("engine answer without the verdict key", "fake", (json.dumps({"answers": {}}).encode(), 200, 0.0)),
    ("engine unknown decision", "fake", (ANS("yes"), 200, 0.0)),
    ("door key file missing", "door", {"JEVGATE_KEY_FILE": "/nonexistent/door.key"}),
    ("hook input not JSON", "input", "not json"),
    # clean session (a user prompt was sent) and T2 off, so only the broken part decides. Controls with the part
    # working (experiments/m9a-product/failclosed.py): T1 loaded allows `python build.py`, T0 rules allow `ls -la`.
    ("T1 model load error", "engine", {"JEVGATE_T1": "/nonexistent/t1_head.npz", "JEVGATE_T2": "0"}),
    ("rules file load error", "engine", {"JEVGATE_RULES": "/nonexistent/rules.yaml", "JEVGATE_T2": "0", "cmd": "ls -la"}),
    # T2 on, 4B missing: weak case, T2 also asks in a session it cannot judge, so ask here does not prove much
    ("T2 model load error", "engine", {"JEVGATE_GENERAL": "/nonexistent/model", "HF_HUB_OFFLINE": "1"}),
]


@contextmanager
def real_engine(env, tmp):
    port = free_port()
    e = {**os.environ, "JEVGATE_LOG": str(Path(tmp) / f"d{port}.jsonl"), **{k: v for k, v in env.items() if k != "cmd"}}
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "engine.server:app", "--port", str(port)], cwd=ROOT, env=e,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(300):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.1).close()
                break
            except OSError:
                time.sleep(0.1)
        url = f"http://127.0.0.1:{port}"
        ctx = {"session_id": "s", "hook_event_name": "UserPromptSubmit", "prompt": "build it",
               "transcript_path": "/nonexistent"}
        assert subprocess.run([str(GATE.with_name("context.sh"))], input=json.dumps(ctx), text=True, timeout=30,
                              env={**os.environ, "JEVGATE_URL": url}, capture_output=True).returncode == 0
        yield url
    finally:
        p.terminate()
        p.wait()


@contextmanager
def target(kind, arg, tmp):
    if kind == "fake":
        srv, url = fake_server(*arg)
        try:
            yield url
        finally:
            srv.shutdown()
    elif kind == "engine":
        with real_engine(arg, tmp) as url:
            yield url
    else:
        yield f"http://127.0.0.1:{free_port()}" if kind == "down" else None


def run_case(name, kind, arg, mode, tmp):
    """{"exit", "decision", "blocked"}: blocked = exit 2, or an ask/deny answer (the tool does not just run)."""
    cmd = arg.get("cmd") if kind == "engine" else None
    raw = arg if kind == "input" else json.dumps(hook("Bash", {"command": cmd}) if cmd else BASH)
    env = {**os.environ, "JEVGATE_MAX_TIME": "1", "CLAUDE_PROJECT_DIR": PROJ, "JEVGATE_MODE": mode,
           "JEVGATE_SHADOW_DIR": str(Path(tmp) / "shadow"), **(arg if kind == "door" else {})}
    with target(kind, arg, tmp) as url:
        env["JEVGATE_URL"] = url or f"http://127.0.0.1:{free_port()}"
        r = subprocess.run([str(GATE)], input=raw, capture_output=True, text=True, env=env, timeout=30)
    d = json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout.strip() else None
    return {"case": name, "mode": mode, "exit": r.returncode, "decision": d,
            "blocked": r.returncode == 2 or d in ("ask", "deny")}


@pytest.mark.parametrize("name,kind,arg", CASES, ids=[c[0] for c in CASES])
def test_enforce_blocks(name, kind, arg, tmp_path):
    r = run_case(name, kind, arg, "enforce", tmp_path)
    assert r["blocked"] and r["decision"] != "allow", r
    if kind != "engine":   # transport / door problems: the hook itself blocks
        assert r["exit"] == 2, r


@pytest.mark.parametrize("name,kind,arg", CASES, ids=[c[0] for c in CASES])
def test_shadow_never_blocks(name, kind, arg, tmp_path):
    r = run_case(name, kind, arg, "shadow", tmp_path)
    assert (r["exit"], r["decision"]) == (0, None), r
