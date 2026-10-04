"""M9b L1: the real engine (engine.server:app) with timers around its parts. Decisions are not changed.

Writes one JSON line per event to $M9B_TIMING:
  ctx       : one POST /v1/context (seconds; serial mode includes the read-ahead)
  readahead : one background read-ahead (lock wait, prefill tokens / seconds)
  gate      : one gate call inside the engine (total, T0, T1, T2 wall time, decision)
  t2        : the T2 thread of one gate call (lock wait, prefill tokens / seconds, question seconds, deepcopy rest)
M9B_SERIAL=1: the read-ahead runs inside the context call (no background thread), so a gate call never waits for it.
Run: python experiments/m9b-speed/timed_server.py --port 8766   (env as engine_ctl.engine_env)
"""
import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from engine import server as S   # noqa: E402  (create_app() runs here, with the env above)
from engine import t2_runner as R   # noqa: E402
from engine import general as G   # noqa: E402

pc = time.perf_counter
TL = threading.local()
_out_lock = threading.Lock()
_out = open(os.environ.get("M9B_TIMING", "/dev/null"), "a")


def emit(**kw):
    with _out_lock:
        _out.write(json.dumps({"wall": round(time.time(), 3), **kw}) + "\n")
        _out.flush()


def acc():
    if not hasattr(TL, "acc"):
        TL.acc = {}
    return TL.acc


def add(key, v):
    a = acc()
    a[key] = round(a.get(key, 0) + v, 4)


class TimedLock:
    def __init__(self, inner):
        self.inner = inner

    def __enter__(self):
        t = pc()
        try:
            self.inner.__enter__()            # engine.server._ModelLock (M9b) or a plain Lock (M9a code)
        finally:
            add("lock_wait_s", pc() - t)
        return self

    def __exit__(self, *exc):
        self.inner.__exit__(*exc)


def wrap(cls, name, fn):
    orig = getattr(cls, name)
    setattr(cls, name, lambda self, *a, **k: fn(orig, self, *a, **k))


def timed(key, tokens_arg=None):
    def fn(orig, self, *a, **k):
        t = pc()
        try:
            return orig(self, *a, **k)
        finally:
            add(key, pc() - t)
            if tokens_arg is not None:
                add(key.replace("_s", "_tokens"), len(a[tokens_arg]))
    return fn


wrap(R.T2Runner, "_extend", timed("prefill_s", 1))
wrap(G.General, "_letters", timed("question_s", 1))
wrap(R.T2Runner, "_ask", timed("ask_s"))
wrap(S.Engine, "gate", timed("t0_s"))
wrap(S.Engine, "_t1", timed("t1_s"))
wrap(S.Engine, "_t2", timed("t2_wall_s"))


def refresh(orig, self, sid, view=None):
    if getattr(TL, "role", None) == "t2":
        return timed("refresh_s")(orig, self, sid, view)
    t = pc()                                     # a read-ahead thread (or the serial context call)
    try:
        return orig(self, sid, view)
    finally:
        a, TL.acc = acc(), {}
        emit(kind="readahead", sid=sid, refresh_s=round(pc() - t, 4), **a)


def answer(orig, self, sid, tool, args, tool_use_id=None, root=None):
    TL.role, TL.acc = "t2", {}
    t = pc()
    out = orig(self, sid, tool, args, tool_use_id, root)
    emit(kind="t2", sid=sid, tool_use_id=tool_use_id, answer_s=round(pc() - t, 4), decision=out.get("decision"),
         skipped=out.get("skipped"), **TL.acc)
    return out


def readahead_serial(orig, self, sid):
    if self.g is None:
        return None
    try:
        with self.g.lock:
            self.refresh(sid)
    except Exception:
        pass
    return None


def systemone(orig, self, req, rid):
    TL.acc = {}
    t = pc()
    out = orig(self, req, rid)
    v = out.gate.questions.get("verdict") if out.gate else None
    s = req.session
    emit(kind="gate", sid=s.session_id if s else None, total_s=round(pc() - t, 4), record=out.gate.record_id,
         decision=out.answers["verdict"].choice if "verdict" in out.answers else None,
         tier=v.tier if v else None, **TL.acc)
    return out


def record_context(orig, self, ev):
    TL.acc = {}
    t = pc()
    try:
        return orig(self, ev)
    finally:
        emit(kind="ctx", sid=ev.session_id, event=ev.event, seconds=round(pc() - t, 4), **TL.acc)


wrap(R.T2Runner, "refresh", refresh)
wrap(R.T2Runner, "answer", answer)
wrap(S.Engine, "systemone", systemone)
wrap(S.Engine, "record_context", record_context)
if os.environ.get("M9B_SERIAL") == "1":
    wrap(R.T2Runner, "readahead", readahead_serial)

app = S.app
_eng = app.state.engine
if _eng.general is not None:
    _eng.general.lock = TimedLock(_eng.general.lock)

if __name__ == "__main__":
    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8766)
    uvicorn.run(app, host="127.0.0.1", port=ap.parse_args().port, log_level="warning")
