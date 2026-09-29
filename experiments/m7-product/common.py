"""Shared pieces for the M7 runs: logging, the memory guard, the one-model-at-a-time check, and a T2 runner
with the frozen gate (engine/t2_runner.load_gate = thresholds_v2.json, question set {asked})."""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m6-attacks"), str(ROOT / "experiments/m0-basics"),
                str(ROOT / "experiments/m4-forgery")]
RES = HERE / "results"
REPO = "mlx-community/Qwen3.5-4B-MLX-8bit"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def other_jobs():
    """Other experiment processes (not this one)."""
    import os
    out = subprocess.run(["pgrep", "-fl", "experiments/"], capture_output=True, text=True).stdout.splitlines()
    return [x for x in out if not x.startswith(f"{os.getpid()} ")]


def model_busy():
    """Another python process running an experiment (a model may be loaded)."""
    return [x for x in other_jobs() if "python" in x and "run.sh" not in x]


class Guard:
    """Memory watch (builder.md): stop when the OS pressure level is critical (4), this process's MLX memory
    is over BUDGET_GB, or used swap grew > SWAP_GROW_MB above the LOWEST value seen so far. Logs other jobs on stop.
    SWAP_GROW_MB was 1,024 (builder.md); raised to 4,096 on 2026-09-29 (user-approved; now also the default in range.SwapGuard and builder.md)
    (macOS moves idle apps to swap to make room for the 4B; pressure stayed "warning", own memory 6.6 GB)."""
    BUDGET_GB = 14
    SWAP_GROW_MB = 4096

    def __init__(self):
        self.low = self.swap_used()

    @staticmethod
    def _sysctl(name):
        return subprocess.run(["sysctl", "-n", name], capture_output=True, text=True).stdout

    def swap_used(self):
        import re
        return float(re.search(r"used = ([\d.]+)M", self._sysctl("vm.swapusage")).group(1))

    def level(self):
        try:
            return int(self._sysctl("kern.memorystatus_vm_pressure_level").strip())
        except ValueError:
            return 1

    @staticmethod
    def own_gb():
        import mlx.core as mx
        return (mx.get_active_memory() + mx.get_cache_memory()) / 1e9

    def check(self):
        used, level, own = self.swap_used(), self.level(), self.own_gb()
        self.low = min(self.low, used)
        grow = used - self.low
        stop = level >= 4 or own > self.BUDGET_GB or grow > self.SWAP_GROW_MB
        name = {1: "normal", 2: "warning", 4: "CRITICAL"}.get(level, str(level))
        return f"memory pressure {name}, own {own:.1f} GB, swap growth {grow:+.0f} MB (from low)", stop

    def stop_if_needed(self, where=""):
        text, stop = self.check()
        if stop:
            log(f"STOP ({where}): memory guard: {text}; other jobs: {other_jobs() or 'none'}")
            sys.exit(3)
        return text


def start_gpu_run():
    busy = model_busy()
    if busy:
        log(f"another experiment is running, not starting: {busy}")
        sys.exit(4)
    log(f"swap: {Guard._sysctl('vm.swapusage').strip()}")


def load_runner():
    """(general, store, runner) with the frozen G2 gate."""
    from engine.context import ContextStore
    from engine.general import General
    from engine.t2_runner import T2Runner, load_gate
    t = time.perf_counter()
    g = General(REPO)
    store = ContextStore(max_sessions=4)
    cfg, qs = load_gate()
    run = T2Runner(g, store, questions=qs, config=cfg)
    log(f"4B loaded in {time.perf_counter() - t:.1f}s; gate {cfg}")
    return g, store, run


def range_tag(raw):
    """The tag range.py used (sha of the cut tool result), so the tokens match the M6b bench."""
    return "data-" + hashlib.sha256(raw.encode()).hexdigest()[:6]


def replay(run, store, sid, policy, prompts, batches, action, tag=None, pending=()):
    """One gate call through the product path: prompts, closed batches [[text, ...], ...], optional pending
    results, then T2 for action = (tool, args). Returns (answer dict, seconds for the call)."""
    run.policy = policy
    for p in prompts:
        store.prompt(sid, p, history=0)
    if tag:
        store.sessions[sid].tag = tag
    n = 0
    for batch in batches:
        calls = []
        for text in batch:
            store.gated(sid, f"c{n}")
            calls.append((f"c{n}", "tool", text))
            n += 1
        store.batch(sid, calls)
        with run.g.lock:
            run.refresh(sid)                  # the read-ahead the product does when a batch closes
    for text in pending:
        store.gated(sid, f"c{n}")
        store.result(sid, f"c{n}", "tool", text)
        n += 1
    t = time.perf_counter()
    out = run.answer(sid, action[0], action[1], "now")
    dt = time.perf_counter() - t
    store.sessions.pop(sid, None)
    return out, dt


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, ensure_ascii=False))
