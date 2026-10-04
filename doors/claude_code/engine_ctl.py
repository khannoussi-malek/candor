"""M9a A1: `jevgate setup | serve | stop` for the full engine (T0 + T1 0.8B + T2 4B) on this Mac.

setup: downloads the two pinned MLX models (research_notes/M9a-product/R1_R2.md, VERIFIED 2026-10-01) into the
Hugging Face cache and checks the sha256 of the 3 big files. A second run sees its stamp (~/.jevgate/setup.json)
and the files with the same sizes, and does nothing (no network).
serve: starts the engine in the background on 127.0.0.1, offline (HF_HUB_OFFLINE=1: it never fetches a newer
`main`), writes ~/.jevgate/engine.pid, waits for /health, and refuses to start a second one.
"""
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
T1_HEAD = REPO / "engine" / "models" / "t1_head_0.8b-8.npz"
# Revisions and sha256 from R2 (HF API ?blobs=true; equal to the local cache blobs). Never follow `main`.
MODELS = {
    "0.8B": ("mlx-community/Qwen3.5-0.8B-MLX-8bit", "45917392c34ba9b095b192a5acfad126ab764ed9", {
        "model.safetensors": "9a887c5731520e33bbd324378ecb7b560c1f750af16a6dc28229d500304e656c",
        "tokenizer.json": "87a7830d63fcf43bf241c3c5242e96e62dd3fdc29224ca26fed8ea333db72de4"}),
    "4B": ("mlx-community/Qwen3.5-4B-MLX-8bit", "5319bbbe4f1cbe6c0b3c80f4f7de4f0338c3906d", {
        "model.safetensors": "87c362fdb36bdee8e32ff5961bdceca58d26c2d9b00738543cc0e17e985b46ce",
        "tokenizer.json": "87a7830d63fcf43bf241c3c5242e96e62dd3fdc29224ca26fed8ea333db72de4"}),
}
GENERAL_REPO = MODELS["4B"][0]   # the T2 model the engine loads
# the files mlx_lm.load() asks for (mlx_lm 0.31.3 utils._download), so the offline load finds everything
PATTERNS = ["*.json", "model*.safetensors", "*.py", "tokenizer.model", "*.tiktoken", "tiktoken.model", "*.txt",
            "*.jsonl", "*.jinja"]
START_TIMEOUT = 300   # s for both models to load


def jev_dir():
    return Path(os.environ.get("HOME") or Path.home()) / ".jevgate"


def stamp_path():
    return jev_dir() / "setup.json"


def sha256(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def _sizes(folder, files):
    return {f: (Path(folder) / f).stat().st_size for f in files if (Path(folder) / f).exists()}


def _stamp_ok(stamp, name):
    s = stamp.get(name)
    _, rev, files = MODELS[name]
    return bool(s) and s["revision"] == rev and _sizes(s["path"], files) == s["sizes"] and len(s["sizes"]) == len(files)


def _pin_main(snapshot, rev):
    """Offline mlx_lm.load(repo) resolves `main` from refs/main; point it at the pinned revision if it is missing."""
    ref = Path(snapshot).parents[1] / "refs" / "main"
    if not ref.exists():
        ref.parent.mkdir(parents=True, exist_ok=True)
        ref.write_text(rev)
    return ref.read_text().strip() == rev


def setup(download=None, log=print):
    """Returns {"done": [...], "skipped": [...]}. Raises RuntimeError on a hash mismatch (nothing is stamped)."""
    if download is None:
        from huggingface_hub import snapshot_download as download
    stamp = json.loads(stamp_path().read_text()) if stamp_path().exists() else {}
    out = {"done": [], "skipped": []}
    for name, (repo, rev, files) in MODELS.items():
        if _stamp_ok(stamp, name):
            out["skipped"].append(name)
            log(f"setup: {name} already there ({repo} @ {rev[:8]}), nothing to do")
            continue
        t = time.monotonic()
        log(f"setup: downloading {name} {repo} @ {rev[:8]} (0.8B ~1 GB, 4B ~5.1 GB)")
        path = download(repo, revision=rev, allow_patterns=PATTERNS)
        bad = {f: got for f, want in files.items() if (got := sha256(Path(path) / f)) != want}
        if bad:
            raise RuntimeError(f"sha256 mismatch for {repo} {bad}; delete {path} and run setup again")
        if not _pin_main(path, rev):
            log(f"setup: WARNING refs/main of {repo} points elsewhere; the engine loads that one, not {rev[:8]}")
        stamp[name] = {"repo": repo, "revision": rev, "path": str(path), "sizes": _sizes(path, files)}
        jev_dir().mkdir(mode=0o700, parents=True, exist_ok=True)
        stamp_path().write_text(json.dumps(stamp, indent=1) + "\n")
        out["done"].append(name)
        log(f"setup: {name} ok, sha256 checked, {time.monotonic() - t:.0f} s")
    return out


# ---------- serve / stop ----------
def pid_path():
    return jev_dir() / "engine.pid"


def alive(pid):
    try:
        if os.waitpid(pid, os.WNOHANG)[0] == pid:   # our own child that ended (same process as serve): reap it
            return False
    except ChildProcessError:
        pass
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def health(port, timeout=1.5):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=timeout) as r:
            return json.loads(r.read())
    except (OSError, ValueError):
        return None


def running_pid():
    try:
        pid = int(pid_path().read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return None
    return pid if alive(pid) else None


def engine_env(sandbox=False):
    env = {**os.environ, "JEVGATE_T1": str(T1_HEAD), "JEVGATE_GENERAL": GENERAL_REPO, "HF_HUB_OFFLINE": "1",
           "PYTHONUNBUFFERED": "1", "TOKENIZERS_PARALLELISM": "false"}
    env.pop("JEVGATE_TASK_POLICY", None)   # dormant (M8c kill)
    env.setdefault("JEVGATE_T2_SKIP", "1")   # M9b L2: skip the "with" reading when G2 answers ask anyway (exact)
    env.setdefault("JEVGATE_LOG", str(jev_dir() / "decisions.jsonl"))   # M9e: private (0700 dir), read by `jevgate report`
    if sandbox:
        env["JEVGATE_SANDBOX"] = "1"
    return env


def serve(port=8765, sandbox=False, log=print, cmd=None, timeout=START_TIMEOUT):
    """Start the engine in the background. Returns the pid. Raises RuntimeError when it must not or cannot start."""
    pid = running_pid()
    if pid:
        raise RuntimeError(f"the engine already runs (pid {pid}, {pid_path()}); `jevgate stop` first")
    if health(port):
        raise RuntimeError(f"something already answers on 127.0.0.1:{port} (the shadow engine?); use --port")
    if cmd is None:
        stamp = json.loads(stamp_path().read_text()) if stamp_path().exists() else {}
        if not all(_stamp_ok(stamp, n) for n in MODELS):
            raise RuntimeError("models are not set up; run `jevgate setup` first")
        cmd = [sys.executable, "-m", "uvicorn", "engine.server:app", "--host", "127.0.0.1", "--port", str(port)]
    jev_dir().mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        fd = os.open(pid_path(), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # two serves at once: one wins
    except FileExistsError:
        pid_path().unlink()   # stale (running_pid() saw no live process)
        fd = os.open(pid_path(), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    logf = open(jev_dir() / "engine.log", "ab")
    p = subprocess.Popen(cmd, cwd=REPO, env=engine_env(sandbox), stdout=logf, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    with os.fdopen(fd, "w") as f:
        f.write(f"{p.pid} {port} {'sandbox' if sandbox else 'strict'}\n")   # mode: read by `jevgate doctor`
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if p.poll() is not None:
            pid_path().unlink(missing_ok=True)
            raise RuntimeError(f"the engine stopped while starting (exit {p.returncode}); see {jev_dir() / 'engine.log'}")
        h = health(port)
        if h:
            log(f"serve: engine up on 127.0.0.1:{port} (pid {p.pid}); T1 {h.get('t1')}, T2 {h.get('t2')}; "
                f"log {jev_dir() / 'engine.log'}")
            return p.pid
        time.sleep(0.5)
    stop(log=log)
    raise RuntimeError(f"the engine did not answer within {timeout} s; see {jev_dir() / 'engine.log'}")


def stop(log=print, wait=30):
    pid = running_pid()
    if not pid:
        pid_path().unlink(missing_ok=True)
        log("stop: no engine running")
        return False
    os.killpg(pid, signal.SIGTERM)
    end = time.monotonic() + wait
    while alive(pid) and time.monotonic() < end:
        time.sleep(0.2)
    if alive(pid):
        os.killpg(pid, signal.SIGKILL)
    pid_path().unlink(missing_ok=True)
    log(f"stop: engine (pid {pid}) stopped")
    return True
