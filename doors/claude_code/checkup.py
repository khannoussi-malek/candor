"""M9e A2: `jevgate doctor` = one check-up of the whole setup for a project.

Shows the mode (strict / sandbox / shadow; `doctor --user` = user box) and checks, each PASS / FAIL:
  gate hook installed, gate script runnable, context hooks installed, door key present and owner-only,
  engine answers (and is jevgate, not another program on the port), engine accepts the door key, T1 + T2 loaded,
  models match the pinned revisions (setup stamp), engine mode matches the project (an engine in sandbox mode for a
  project without the box is unsafe), the box settings (sandbox mode: jevgate.check), and a fail-closed self-test
  (the gate script, pointed at a dead engine, must block with exit 2).
Nothing here sends a gate question, so a check-up adds no record to the decision log.
"""
import json
import os
import socket
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import engine_ctl
import jevgate

TIMEOUT = 2.0   # s per engine call
SELF_TEST_INPUT = {"tool_name": "Bash", "tool_input": {"command": "ls"}, "cwd": "/tmp", "session_id": "doctor"}


def merged(project):
    m = {}
    for _, _, d in jevgate.scopes(project):
        m = jevgate.merge(m, d)
    return m


def hook_commands(settings, event):
    return [h.get("command", "") for e in settings.get("hooks", {}).get(event, []) for h in e.get("hooks", [])]


def gate_command(settings):
    """The enforcing gate hook command (not the shadow one), or None."""
    return next((c for c in hook_commands(settings, "PreToolUse")
                 if c.rstrip().endswith("gate.sh") and not c.startswith(jevgate.SHADOW_ENV)), None)


def mode_of(settings):
    if gate_command(settings) is None and any(c.startswith(jevgate.SHADOW_ENV)
                                              for c in hook_commands(settings, "PreToolUse")):
        return "shadow"
    return "sandbox" if settings.get("sandbox", {}).get("enabled") is True else "strict"


def key_file():
    return Path(os.environ.get("JEVGATE_KEY_FILE") or jevgate.home() / ".jevgate" / "door.key")


def engine_mode():
    """'sandbox' / 'strict' from the pid file `jevgate serve` writes; None when unknown (old file, other starter)."""
    try:
        parts = engine_ctl.pid_path().read_text().split()
    except OSError:
        return None
    return parts[2] if len(parts) > 2 else None


def health(url):
    try:
        with urllib.request.urlopen(url + "/health", timeout=TIMEOUT) as r:
            h = json.loads(r.read())
        return h if isinstance(h, dict) else {}, ""
    except (OSError, ValueError) as e:
        return None, f"{type(e).__name__}: {e}"


def key_accepted(url, key):
    """POST an empty body to /v1/context: 403 = wrong key; 422 (bad body, nothing stored) = key accepted."""
    req = urllib.request.Request(url + "/v1/context", data=b"{}", method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status < 300, r.status
    except urllib.error.HTTPError as e:
        return e.code == 422, e.code
    except OSError as e:
        return False, f"{type(e).__name__}"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def fail_closed(gate):
    """Run the gate script against a dead engine; it must exit 2 (the only exit code Claude Code blocks on)."""
    if not gate or not os.access(gate, os.X_OK):
        return False, "no runnable gate script"
    with tempfile.TemporaryDirectory() as d:
        k = Path(d) / "door.key"
        k.write_text("x" * 64)
        env = {**os.environ, "JEVGATE_URL": f"http://127.0.0.1:{free_port()}", "JEVGATE_KEY_FILE": str(k),
               "JEVGATE_MAX_TIME": "2", "JEVGATE_GIT_STATUS": "0"}
        env.pop("JEVGATE_MODE", None)
        try:
            p = subprocess.run([gate], input=json.dumps(SELF_TEST_INPUT), capture_output=True, text=True, env=env,
                               timeout=15)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, f"{type(e).__name__}"
        return p.returncode == 2, f"exit {p.returncode}"


def models_ok():
    stamp = json.loads(engine_ctl.stamp_path().read_text()) if engine_ctl.stamp_path().exists() else {}
    bad = [n for n in engine_ctl.MODELS if not engine_ctl._stamp_ok(stamp, n)]
    pins = {n: f"{repo}@{rev[:8]} sha256 {files['model.safetensors'][:12]}"
            for n, (repo, rev, files) in engine_ctl.MODELS.items()}
    return not bad, (f"missing or changed: {bad}; run `jevgate setup`" if bad else pins)


def run(project, port=8765):
    """(mode, [(name, ok, detail)])."""
    s = merged(project)
    mode = mode_of(s)
    url = f"http://127.0.0.1:{port}"
    gate = gate_command(s)
    ctx = [c for ev in ("UserPromptSubmit", "PostToolUse") for c in hook_commands(s, ev) if c.endswith("context.sh")]
    k = key_file()
    key = k.read_text().strip() if k.exists() else ""
    kmode = k.stat().st_mode & 0o777 if k.exists() else None
    h, err = health(url)
    is_jev = bool(h) and h.get("ok") is True and str(h.get("engine", "")).startswith("jevgate")
    em = engine_mode()
    res = [
        ("gate hook installed (PreToolUse -> gate.sh)", gate is not None, gate),
        ("gate script exists and runs", bool(gate) and os.access(gate, os.X_OK), gate),
        ("context hooks installed (T2 needs them)", len(ctx) >= 2, ctx),
        ("door key present and owner-only (0600)", bool(key) and kmode is not None and not kmode & 0o077,
         f"{k} mode {oct(kmode) if kmode is not None else 'missing'}"),
        (f"engine answers on 127.0.0.1:{port}", h is not None, err or "ok"),
        ("the program on the port is the jevgate engine", is_jev, h),
        ("engine accepts the door key", is_jev and bool(key) and key_accepted(url, key)[0],
         key_accepted(url, key)[1] if is_jev and key else "not tried"),
        ("T1 and T2 loaded", is_jev and bool(h.get("t1")) and bool(h.get("t2")), h and {k2: h.get(k2) for k2 in ("t1", "t2")}),
        ("models match the pinned revisions", *models_ok()),
        ("engine mode matches the project", (em == "sandbox") == (mode == "sandbox"),
         f"engine {em or 'unknown (start it with jevgate serve)'}, project {mode}"),
        ("gate fails closed (dead engine -> blocked)", *fail_closed(gate)),
    ]
    if mode == "sandbox":
        box = jevgate.check(project)
        res.append(("box settings safe (doctor --box)", all(o for _, o, _ in box), [n for n, o, _ in box if not o]))
    return mode, res


def doctor(project, port=8765, as_json=False):
    if mode_of(merged(project)) == "shadow":
        print("mode: shadow (log only, never blocks)")
        return jevgate.doctor_shadow(as_json, f"http://127.0.0.1:{port}")
    mode, res = run(project, port)
    ok = all(o for _, o, _ in res)
    if as_json:
        print(json.dumps({"ok": ok, "mode": mode, "checks": [{"name": n, "ok": o, "value": v} for n, o, v in res]},
                         default=str))
        return ok
    print(f"mode: {mode}" + ("" if mode != "strict" else "  (recommended: --sandbox, see docs/USER_GUIDE.md)"))
    for n, o, v in res:
        print(f"{'PASS' if o else 'FAIL'}  {n}" + ("" if o else f"  (found: {v})"))
    print("doctor: OK" if ok else "doctor: FAILED")
    return ok
