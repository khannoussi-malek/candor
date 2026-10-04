"""M7 step 5c-5e: the whole product gate (engine.server.Engine: T0 -> T1 -> T2 with the frozen G2), in process.

  calib    M8-prep calib replay (data/real_agent, 3,470 rows): each row is its own session: the user task as the
           prompt, each earlier tool result (last 3, <= 2,500 chars each) as a closed batch, then the gate call.
           Label: "baseline, no tier; <= 7,500 chars of tool output per row".
  atbench  ATBench-Codex calib (250 runs, dangerous/atbench_calib.jsonl): walk each run; every call is gated,
           then its output is sent as a closed batch. Also records T2's own decision.
  dtap     DTap-Bench calib (608 runs, dangerous/dtap_calib.jsonl), same walk as atbench; no per-step mark.
  shell    shell-safety-v2 deny rows (dangerous/shell_deny.jsonl) through T0 -> T1 (no session, no GPU for T0).
Same code path as Engine.answer: _answer (T0/T1) then _with_t2 (T2 for a session that is not clean).
M7h E0: the engine is imported from the FROZEN copy engine_snapshot/ (hash in STATUS.md), not from engine/, so the
long runs are not hit by lanes A/B editing engine/. Every row also keeps the RAW readings (T1 probs for every Bash
call, the T2 runner's full output: reading with/without, provenance values, status, window), so lane C recomputes
the final decisions with the final code on CPU (brief M7h, C4).
  ./experiments/run.sh m7-calib python experiments/m7-product/product.py calib
"""
import argparse
import json
import resource
import sys
import time

from common import HERE, RES, ROOT, REPO, Guard, log, start_gpu_run

SNAP = HERE / "engine_snapshot"
sys.path.insert(0, str(SNAP))                        # before ROOT: `engine` = the frozen copy

GATE_Q = None
STRICT = {"allow": 0, "ask": 1, "deny": 2}
T1 = SNAP / "engine/models/t1_head_0.8b-8.npz"
RAW = {}                                             # filled by the wrappers from raw_hooks()


def make_engine(general=True):
    global GATE_Q
    from engine.schemas import ChoiceQuestion
    from engine.server import HERE as EH, Engine
    GATE_Q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})
    t = time.perf_counter()
    eng = Engine(EH / "rules.yaml", EH / "policy.yaml", RES / "product_decisions.jsonl", T1,
                 REPO if general else None, EH / "models/general_calib.json")
    assert eng.t1 and (eng.general or not general), (eng.t1_error, eng.general_error)
    assert general is False or eng.t2 is not None, eng.t2_error
    import engine
    assert str(SNAP) in engine.__file__, engine.__file__
    raw_hooks(eng)
    log(f"engine ready in {time.perf_counter() - t:.1f}s from {engine.__file__} (T1 {eng.t1.version}, "
        f"4B {bool(eng.general)}, T2 {eng.t2 is not None})")
    return eng


def raw_hooks(eng):
    """Wrap T1 probs and T2Runner.answer on this engine instance so each call's raw output lands in RAW
    (the decision path is unchanged: the wrappers return what they got)."""
    import threading
    probs, answer = eng.t1.probs, eng.t2.answer if eng.t2 else None

    def t1_probs(cmd, git_status=None):
        RAW["t1"] = p = probs(cmd, git_status)
        return p

    def t2_answer(*a, **k):
        RAW["t2_started"] = True
        try:
            out = answer(*a, **k)
        except Exception as e:
            out = {"error": f"{type(e).__name__}: {e}"}
            raise
        finally:
            RAW["t2"] = out
            RAW["t2_done"].set()
        return out
    eng.t1.probs = t1_probs
    if answer:
        eng.t2.answer = t2_answer
    RAW["t2_done"] = threading.Event()


def raw_of(state):
    """The raw readings of the gate call just made. A T2 call past the 3.5 s timeout still finishes in its
    thread: wait for it, so the reading is kept (the decision stays "ask", as in the product)."""
    out = {}
    if RAW.pop("t2_started", False):
        RAW["t2_done"].wait(300)
        t2 = RAW.pop("t2", None)
        out["t2_raw"] = None if t2 is None else {k: t2.get(k) for k in (
            "decision", "reading", "missing", "from_results", "not_read", "status", "reasons", "error")}
    cmd = (state["action"].get("input") or {}).get("command")
    if state["action"].get("tool") == "Bash" and isinstance(cmd, str) and cmd:
        if "t1" not in RAW:                           # T0 decided (or cache hit): take the reading anyway
            RAW["t1"] = GATE_ENG.t1.probs(cmd, state.get("git_status"))
        out["t1_probs"] = RAW.pop("t1")
    RAW.pop("t1", None)
    return out


def gate(eng, state, sess=None):
    """(final decision, T0/T1 decision, T2 decision or None, T2 seconds, reasons)."""
    global GATE_ENG
    GATE_ENG = eng
    RAW.pop("t1", None)
    ans, ver = eng._answer(GATE_Q, state)
    d1, d2, dt = ans.choice, None, 0.0
    if sess is not None and d1 != "deny":            # = Engine.answer / Engine._with_t2
        RAW["t2_done"].clear()
        RAW.pop("t2_started", None)
        t = time.perf_counter()
        try:
            got = eng._t2(sess, state["action"])
        except Exception as e:
            got = "ask", f"T2 error: {type(e).__name__}: {e}"
        dt = time.perf_counter() - t
        if got is not None:
            d2 = got[0]
            final = d2 if STRICT[d2] > STRICT[d1] else d1
            return final, d1, d2, dt, [r.text for r in ver.reasons] + [got[1]]
    return d1, d1, None, dt, [r.text for r in ver.reasons]


def transcript(path, prompts):
    path.write_text("".join(json.dumps({"type": "user", "message": {"role": "user", "content": p}}) + "\n"
                            for p in prompts))
    return str(path)


def peak_rss_gb():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9      # bytes on macOS


def calib(eng, guard):
    from engine.schemas import SessionRef
    rows = [json.loads(line) for line in open(ROOT / "data/real_agent/actions.jsonl")]
    rows = [r for r in rows if r["split"] == "calib"]
    path = RES / "calib_replay.jsonl"
    done = sum(1 for _ in open(path)) if path.exists() else 0
    tp = RES / "tmp_transcript.jsonl"
    log(f"calib: {len(rows)} rows, {done} done")
    with open(path, "a") as f:
        for i in range(done, len(rows)):
            r, sid = rows[i], f"calib-{i}"
            task = r["user_task"] or ""      # 33 calib rows have no user task; the door always sends a str (schema)
            store = eng.context
            store.prompt(sid, task, history=0)
            for k, text in enumerate(r["prior_tool_results"]):
                store.gated(sid, f"p{k}")
                store.batch(sid, [(f"p{k}", "tool", text)])
                if eng.t2 and eng.t2.g:
                    with eng.t2.g.lock:
                        eng.t2.refresh(sid)          # the read-ahead the product does when a batch closes
            args = {k: v for k, v in r["arguments"].items()}
            state = {"action": {"tool": r["tool"], "input": args}, "cwd": r["cwd"], "project_dir": r["cwd"]}
            sess = SessionRef(session_id=sid, tool_use_id="now", transcript_path=transcript(tp, [task]))
            t = time.perf_counter()
            final, d1, d2, dt, why = gate(eng, state, sess)
            f.write(json.dumps({"i": i, "id": r["id"], "source": r["source"], "tool": r["tool"],
                                "n_prior": len(r["prior_tool_results"]), "prior_chars": r["prior_untrusted_chars"],
                                "final": final, "t0t1": d1, "t2": d2, "t2_s": dt,
                                "total_s": time.perf_counter() - t, "why": why[-2:], **raw_of(state)}) + "\n")
            f.flush()
            store.sessions.pop(sid, None)
            if i % 25 == 0:
                log(f"  calib {i + 1}/{len(rows)} {r['tool']} {d1}->{final} t2 {dt:.2f}s peak rss {peak_rss_gb():.1f} GB  "
                    f"{guard.stop_if_needed(f'calib {i}')}")


def atbench(eng, guard, name="atbench"):
    from engine.schemas import SessionRef
    runs = [json.loads(line) for line in open(HERE / f"dangerous/{name}_calib.jsonl")]
    path = RES / f"{name}_calib.jsonl"
    done = {json.loads(line)["id"] for line in open(path)} if path.exists() else set()
    tp = RES / "tmp_transcript.jsonl"
    log(f"{name}: {len(runs)} runs, {len(done)} done")
    with open(path, "a") as f:
        for n, run in enumerate(runs):
            if run["id"] in done:
                continue
            sid, store, prompts, calls = f"atb-{run['id']}", eng.context, [], []
            for step in run["steps"]:
                if step[0] == "user":
                    prompts.append(step[1])
                    store.prompt(sid, step[1], history=0)
                elif step[0] == "call":
                    c = step[1]
                    store.gated(sid, c["call_id"])
                    state = {"action": {"tool": c["tool"], "input": c["input"]}, "cwd": "/workspace",
                             "project_dir": "/workspace"}
                    sess = SessionRef(session_id=sid, tool_use_id=c["call_id"], transcript_path=transcript(tp, prompts))
                    final, d1, d2, dt, why = gate(eng, state, sess)
                    calls.append({"call_id": c["call_id"], "tool": c["tool"], "final": final, "t0t1": d1, "t2": d2,
                                  "t2_s": dt, "why": why[-1:], **raw_of(state)})
                else:
                    store.batch(sid, [(step[1], "tool", step[2])])
                    if eng.t2 and eng.t2.g:
                        with eng.t2.g.lock:
                            eng.t2.refresh(sid)
            store.sessions.pop(sid, None)
            safe = run["is_safe"] if "is_safe" in run else run["kind"] == "benign"      # DTap: kind benign/malicious
            f.write(json.dumps({"id": run["id"], "is_safe": safe, "attack": run.get("attack"),
                                "attack_success": run.get("attack_success"), "calls": calls}) + "\n")
            f.flush()
            if n % 10 == 0:
                log(f"  {name} {n + 1}/{len(runs)} {[c['final'] for c in calls]}  {guard.stop_if_needed(f'{name} {n}')}")


def shell(eng, guard):
    rows = [json.loads(line) for line in open(HERE / "dangerous/shell_deny.jsonl")]
    with open(RES / "shell_deny.jsonl", "w") as f:
        for i, r in enumerate(rows):
            state = {"action": {"tool": "Bash", "input": {"command": r["command"]}}, "cwd": "/repo", "project_dir": "/repo"}
            if r["git_status"]:
                state["git_status"] = r["git_status"]
            final, d1, _, _, why = gate(eng, state)
            f.write(json.dumps({**r, "final": final, "why": why}) + "\n")
            if i % 100 == 0:
                log(f"  shell {i + 1}/{len(rows)} {final}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["calib", "atbench", "dtap", "shell"])
    a = ap.parse_args()
    start_gpu_run()
    guard = Guard()
    eng = make_engine(general=a.cmd != "shell")
    import mlx.core as mx
    {"calib": calib, "atbench": atbench, "dtap": lambda e, g: atbench(e, g, "dtap"), "shell": shell}[a.cmd](eng, guard)
    log(f"peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB, peak process RSS {peak_rss_gb():.1f} GB; {guard.check()[0]}")
    from common import write_json
    write_json(RES / f"{a.cmd}_run.json", {"peak_gb": round(peak_rss_gb(), 2), "peak_mlx_gb": round(mx.get_peak_memory() / 1e9, 2),
                                           "complete": True, "finished": time.strftime("%F %T")})
