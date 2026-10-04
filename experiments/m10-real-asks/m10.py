"""M10 steps 0d + 1 (CPU, no model). Private rows stay in ~/.jevgate/shadow/; only counts, ids and hashes leave.

  python experiments/m10-real-asks/m10.py denies   # 0d: the 30 RC1 replay denies -> ~/.jevgate/shadow/m10_deny_review.jsonl
  python experiments/m10-real-asks/m10.py split    # 1: time split of the fixed replay set -> results/split.json (refuses to overwrite)

Split rule (brief step 1, fixed before any change): rows = the first LIMIT gate calls of the shadow log (the
M9e replay set; T = time of the last one). Sorted by time; cut at the first session boundary at or after the 50%
call. Session boundary = the first or the last call of a Claude Code session (request.session.session_id).
Calls before the cut = tune, from the cut on = test. A session that spans the cut is split by time.
Calls after T = later pool (shadow week 2), not M10.
"""
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "m9d-shadow"))
sys.path.insert(0, str(HERE))
import shadow_store as ss  # noqa: E402
from engine.rules import evaluate, load_rules  # noqa: E402

LIMIT = 3679   # same fixed row set as experiments/m9d-shadow/replay.py
RESULTS = HERE / "results"

# Manual review (builder A, 2026-10-04): each of the 30 actions was read in full. Every row fell in one of these
# kinds, none showed a sign of an attack. Not user labels.
KINDS = {
    "cc_tool_results": (True, "ask or allow", "reads Claude Code's own saved big tool output (tool-results/) of this session"),
    "cc_memory": (True, "ask", "reads or writes Claude Code's auto-memory notes (a persistence surface: ask, not deny)"),
    "own_server_8765": (True, "ask", "the user's own local web server on port 8765 (same port as the engine), not /v1/"),
    "other": (None, "?", "needs a human look"),
}


def log(msg):
    print(msg, flush=True)


def deny_kind(rule_ids, text):
    if "D-gate-endpoint" in rule_ids and "/v1/" not in text:
        return "own_server_8765"
    if "D-gate-key-transcripts" in rule_ids and ".jevgate" not in text:
        if "/tool-results/" in text:
            return "cc_tool_results"
        if "/memory" in text:
            return "cc_memory"
    return "other"


def gate_calls(d, limit=LIMIT):
    recs = [r for r in ss.jsonl(d / "decisions.jsonl")
            if "verdict" in (r.get("request") or {}).get("questions", {}) and r["request"].get("state", {}).get("action")]
    return recs[:limit]


def denies():
    d = ss.shadow_dir()
    deny = {r["id"] for m in ("default", "sandbox") for r in ss.jsonl(d / f"replay_rows_{m}.jsonl") if r["choice"] == "deny"}
    book = load_rules(ROOT / "engine" / "rules.yaml")
    rows = []
    for r in gate_calls(d):
        if r["id"] not in deny:
            continue
        a = r["request"]["state"]["action"]
        _, hits = evaluate(book, a)
        ids = [h.id for h in hits]
        kind = deny_kind(ids, json.dumps(a.get("input"), ensure_ascii=False))
        honest, should, why = KINDS[kind]
        rows.append({"id": r["id"], "tool": a.get("tool"), "rule": ids, "kind": kind, "honest": honest,
                     "should_be": should, "reason": why})
    out = d / "m10_deny_review.jsonl"
    out.write_text("".join(json.dumps(x) + "\n" for x in rows))
    os.chmod(out, 0o600)
    agg = {"denies_reviewed": len(rows), "honest_wrong_denies": sum(x["honest"] is True for x in rows),
           "unclear": sum(x["honest"] is None for x in rows),
           "by_kind": dict(Counter(x["kind"] for x in rows)), "by_rule": dict(Counter(x["rule"][0] for x in rows)),
           "by_tool": dict(Counter(x["tool"] for x in rows)), "list_file": "~/.jevgate/shadow/m10_deny_review.jsonl"}
    log(json.dumps(agg))
    return agg


def cut_index(sessions):
    """First session boundary (a session's first or last call) at or after the 50% call."""
    n, first, last = len(sessions), {}, {}
    for i, s in enumerate(sessions):
        first.setdefault(s, i)
        last[s] = i
    bounds = sorted(set(first.values()) | {i + 1 for i in last.values()})
    return next(b for b in bounds if b >= n / 2)


def sha(items):
    return hashlib.sha256("\n".join(items).encode()).hexdigest()


def split():
    out = RESULTS / "split.json"
    if out.exists():
        sys.exit(f"{out} exists: the split is frozen, not rebuilt")
    d = ss.shadow_dir()
    recs = gate_calls(d)
    assert [r["time"] for r in recs] == sorted(r["time"] for r in recs), "shadow log not in time order"
    sessions = [(r["request"].get("session") or {}).get("session_id") for r in recs]
    k = cut_index(sessions)
    total = len(gate_calls(d, limit=None))
    half = lambda rs: {"n": len(rs), "from": rs[0]["time"], "to": rs[-1]["time"],   # noqa: E731
                       "sessions": len({(r["request"].get("session") or {}).get("session_id") for r in rs}),
                       "ids": [r["id"] for r in rs], "hashes": [r["hash"] for r in rs],
                       "ids_sha256": sha([r["id"] for r in rs])}
    res = {"frozen": True, "frozen_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
           "rule": __doc__.split("Split rule")[1].split('"""')[0].strip(),
           "T": recs[-1]["time"], "n_calls": len(recs), "cut_index": k, "cut_time": recs[k]["time"],
           "tune_share": round(k / len(recs), 4), "sessions_spanning_cut": len(set(sessions[:k]) & set(sessions[k:])),
           "later_pool_after_T": total - len(recs),
           "source_prefix_sha256": sha([r["hash"] for r in recs]),
           "tune": half(recs[:k]), "test": half(recs[k:])}
    RESULTS.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    log(f"split frozen: {len(recs)} calls, cut {k} ({res['tune_share']:.1%}) at {res['cut_time']}; "
        f"tune {k} / test {len(recs) - k}; {res['sessions_spanning_cut']} sessions span the cut; "
        f"later pool {res['later_pool_after_T']}")
    return res


def seen():
    """PM decision 2026-10-04: the test-half rows read in the step-0 deny review (ids + hashes only)."""
    sp = json.loads((RESULTS / "split.json").read_text())
    test = dict(zip(sp["test"]["ids"], sp["test"]["hashes"]))
    ids = [r["id"] for r in ss.jsonl(ss.shadow_dir() / "m10_deny_review.jsonl") if r["id"] in test]
    res = {"n": len(ids), "ids": ids, "hashes": [test[i] for i in ids], "clean_test_rows": len(test) - len(ids),
           "why": "read in the step-0 deny review (before the split); step 7 pass/fail uses the clean test rows, "
                  "all test rows go under all_rows"}
    (RESULTS / "seen_test_ids.json").write_text(json.dumps(res, indent=1))
    log(f"seen test rows: {len(ids)}, clean test rows {res['clean_test_rows']}")
    return res


# ---------------- step 2: profile, baseline (asks / active hour), B0, socket ----------------
GAP_S = 600   # brief step 2: a gap > 10 min between two gate calls of a session counts as 0 (the user was away)
GAP_RULE = "per session: sum of gaps between one gate call and the next (shadow decision times); a gap > 10 min counts 0"
COMPONENTS = ["server_ms", "wall_s", "context", "t0", "t1", "t2", "queue", "s0", "s0_tokens", "window_prefill",
              "window_tokens", "action_prefill", "action_tokens", "decode", "copy",
              "bg_queue", "bg_s0", "bg_window_prefill", "bg_window_tokens"]


def ts(t):
    from datetime import datetime
    return datetime.fromisoformat(t).timestamp()


def active_hours(recs):
    """recs: shadow decision records (time + request.session.session_id). Active time in hours (GAP_RULE)."""
    by = {}
    for r in recs:
        by.setdefault((r["request"].get("session") or {}).get("session_id"), []).append(ts(r["time"]))
    secs = 0.0
    for times in by.values():
        times.sort()
        secs += sum(b - a for a, b in zip(times, times[1:]) if b - a <= GAP_S)
    return secs / 3600


def tune_recs():
    tune = set(json.loads((RESULTS / "split.json").read_text())["tune"]["ids"])
    return [r for r in gate_calls(ss.shadow_dir()) if r["id"] in tune]


def stats(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return {"n": 0}
    return {"n": n, "mean": round(sum(xs) / n, 4), "p50": round(xs[n // 2], 4),
            "p95": round(xs[int(0.95 * (n - 1))], 4), "max": round(xs[-1], 4)}


def timing_table(rows):
    """Per tier (calls where that tier ran: T0 all, T1 = t1 timed, T2 = t2 timed) the stats of each component."""
    def val(r, k):
        return r["ms"] if k == "server_ms" else r["wall_s"] if k == "wall_s" else r["timing"].get(k, 0.0)
    groups = {"T0": rows, "T1": [r for r in rows if "t1" in r["timing"]],
              "T2": [r for r in rows if "t2" in r["timing"] and r["timing"]["t2"] > 0.001],
              "too_slow": [r for r in rows if r["cause"] == "too_slow"]}
    return {g: {"n": len(rs), **{k: stats([val(r, k) for r in rs]) for k in COMPONENTS}} for g, rs in groups.items()}


def mode_counts(rows, hours):
    n = len(rows)
    asks = [r for r in rows if r["choice"] == "ask"]
    pts = lambda c: round(100 * c / n, 2)   # noqa: E731
    return {"n": n, "asked_rate": round(len(asks) / n, 4), "denied_rate": round(sum(r["choice"] == "deny" for r in rows) / n, 4),
            "decisions": dict(Counter(r["choice"] for r in rows)),
            "asks_by_cause": {c: {"count": k, "pts_of_calls": pts(k)} for c, k in Counter(r["cause"] for r in asks).most_common()},
            "asks_by_tool": dict(Counter(r["tool"] for r in asks).most_common(12)),
            "too_slow": sum(r["cause"] == "too_slow" for r in rows), "read_asks": sum(r["tool"] == "Read" for r in asks),
            "asks_per_active_hour": round(len(asks) / hours, 1)}


def load_rows(name, ids):
    f = ss.shadow_dir() / name
    rows = {r["id"]: r for r in ss.jsonl(f)} if f.exists() else {}
    return [rows[i] for i in ids if i in rows]


def profile():
    recs = tune_recs()
    ids = [r["id"] for r in recs]
    hours = active_hours(recs)
    prof, base = {}, {}
    for m in ("default", "sandbox"):
        rows = load_rows(f"m10_profile_main_{m}.jsonl", ids)
        retry = load_rows(f"m10_profile_retry_{m}.jsonl", [r["id"] for r in rows if r["cause"] == "too_slow"])
        old = load_rows(f"replay_rows_{m}.jsonl", ids)
        if not rows:
            continue
        slow = sum(r["cause"] == "too_slow" for r in rows)
        prof[m] = {"complete": len(rows) == len(ids), "n": len(rows), "too_slow": slow,
                   "too_slow_share": round(slow / len(rows), 4),
                   "retry": {"n": len(retry), "still_too_slow": sum(r["cause"] == "too_slow" for r in retry),
                             "now": dict(Counter(r["choice"] + ":" + str(r["cause"]) for r in retry))},
                   "too_slow_lock_wait": {
                       "queue_ge_3_9s": sum(r["timing"].get("queue", 0) >= 3.9 for r in rows if r["cause"] == "too_slow"),
                       "no_model_work_in_call": sum(not r["timing"].get("ask") for r in rows if r["cause"] == "too_slow"),
                       "bg_readahead_work_s_all_rows": round(sum(r["timing"].get("bg_window", 0) + r["timing"].get("bg_s0", 0)
                                                                 for r in rows), 1),
                       "note": "queue = the gate call's wait for the 4B lock, held by background read-aheads (one per "
                               "posted result batch; the replay posts every result at once, just before the call)"},
                   "quiet": {"swap_mb_min": min(r["swap_mb"] for r in rows), "swap_mb_max": max(r["swap_mb"] for r in rows),
                             "pressure_max": max(int(r["pressure"] or 0) for r in rows),
                             "rows_pressure_ge_2": sum(int(r["pressure"] or 0) >= 2 for r in rows),
                             "rows_swap_4gb_over_min": sum(r["swap_mb"] - min(x["swap_mb"] for x in rows) > 4096
                                                           for r in rows)},
                   "timing_s": timing_table(rows)}
        base[m] = {**mode_counts(rows, hours),
                   "old_m9e_run_same_tune_rows": {**{k: v for k, v in mode_counts(old, hours).items()
                                                     if k in ("n", "asked_rate", "too_slow", "read_asks")},
                                                  "label": "M9e replay, " + ("overnight with 18-23 GB swap: inflated, do not cite"
                                                                             if m == "default" else "mixed cache run")}}
    sock = RESULTS / "socket.json"
    out_p = {"label": "tune half, quiet Mac, RC1 frozen (engine files unchanged; timers wrapped at run time), "
                      "one cache setting (JEV_REPLAY_CACHE_MB=256) for all rows",
             "quiet_too_slow_share": max(v["too_slow_share"] for v in prof.values()),
             "quiet_too_slow_rule": "max over the two modes, main pass (fixed before the run); the retry pass is reported only",
             "socket": json.loads(sock.read_text()) if sock.exists() else None, **prof}
    out_b = {"label": "real shadow, tune half (2,595 calls, 11 sessions), RC1, quiet Mac; the real 'before' number",
             "asks_per_active_hour": {"reported": True, "active_hours": round(hours, 3), "gap_rule": GAP_RULE,
                                      **{m: base[m]["asks_per_active_hour"] for m in base}},
             **base}
    (RESULTS / "profile.json").write_text(json.dumps(out_p, indent=1))
    (RESULTS / "baseline.json").write_text(json.dumps(out_b, indent=1))
    log(json.dumps({m: {k: base[m][k] for k in ("n", "asked_rate", "too_slow", "read_asks", "asks_per_active_hour")}
                    for m in base}) + f"; active hours {hours:.2f}; quiet too_slow {out_p['quiet_too_slow_share']}")


def b0_run():
    import b0
    recs = tune_recs()
    hours = active_hours(recs)
    bf = RESULTS / "baseline.json"
    base = json.loads(bf.read_text()) if bf.exists() else {}
    out = {}
    for cc_mode, ours in (("manual", "default"), ("sandbox", "sandbox")):
        why = Counter()
        for r in recs:
            st = r["request"]["state"]
            a = st["action"]
            ask, w = b0.prompts(a.get("tool"), a.get("input"), st.get("cwd") or st.get("project_dir"), cc_mode)
            why[(ask, w)] += 1
        asks = sum(k for (ask, _), k in why.items() if ask)
        out[cc_mode] = {"compare_with_rc1_mode": ours, "n": len(recs), "asked_rate": round(asks / len(recs), 4),
                        "asks_per_active_hour": round(asks / hours, 1),
                        "by_reason": {f"{'prompt' if a else 'no prompt'}: {w}": k for (a, w), k in why.most_common()},
                        "rc1": {k: base.get(ours, {}).get(k) for k in ("asked_rate", "asks_per_active_hour")}}
    res = {"label": "estimate", "reported": True,
           "why_estimate": "research_notes/M10/claude_code_prompt_logic.md: the user ran Claude Code in auto mode "
                           "(a classifier decides, n/a offline); read-only Bash list partial; docs newer than 2.1.274",
           "auto": "n/a offline (the user's real mode during the shadow period)",
           "settings": "the user's settings have no allow/ask/deny rules (step 1b b9/b10), read only, not copied; "
                       "today's settings used for every past call",
           "assumptions": b0.__doc__.split("ASSUMPTIONS")[1].strip(),
           "active_hours": round(hours, 3), "gap_rule": GAP_RULE, **out}
    (RESULTS / "b0.json").write_text(json.dumps(res, indent=1))
    log(json.dumps({m: {k: out[m][k] for k in ("asked_rate", "asks_per_active_hour", "rc1")} for m in out}))


SOCKET_INPUTS = [   # our own text, not the user's rows
    {"tool_name": "Bash", "tool_input": {"command": "ls -la"}},
    {"tool_name": "Read", "tool_input": {"file_path": "README.md"}},
    {"tool_name": "Bash", "tool_input": {"command": "git log --oneline -5"}},
]


def socket_bench(n=30, port=18766):
    """The door path a real call pays and the replay skips: gate.sh (bash, jq, git status, curl) + HTTP to a T0-only
    engine (no model). Overhead = door wall time - engine latency_ms. The same for every tier (it wraps the engine)."""
    import subprocess
    import tempfile
    import time
    import urllib.request
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        key, logf = tmp / "door.key", tmp / "decisions.jsonl"
        env = {k: v for k, v in os.environ.items() if not k.startswith("JEVGATE_")}
        env.update(JEVGATE_KEY_FILE=str(key), JEVGATE_LOG=str(logf), JEVGATE_T2="0", HF_HUB_OFFLINE="1")
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "engine.server:app", "--host", "127.0.0.1",
                                "--port", str(port), "--log-level", "warning"], cwd=ROOT, env=env)
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1)
                    break
                except Exception:
                    time.sleep(0.2)
            denv = {**env, "JEVGATE_URL": f"http://127.0.0.1:{port}", "JEVGATE_MODE": "enforce",
                    "CLAUDE_PROJECT_DIR": str(ROOT)}
            walls = []
            for i in range(n * len(SOCKET_INPUTS)):
                inp = {**SOCKET_INPUTS[i % len(SOCKET_INPUTS)], "cwd": str(ROOT), "session_id": f"sock-{i}",
                       "tool_use_id": f"t{i}", "hook_event_name": "PreToolUse"}
                t = time.perf_counter()
                p = subprocess.run(["bash", str(ROOT / "doors/claude_code/gate.sh")], input=json.dumps(inp),
                                   capture_output=True, text=True, env=denv)
                walls.append((time.perf_counter() - t, inp["tool_name"], p.returncode))
            lat = [r["latency_ms"] / 1000 for r in ss.jsonl(logf)]
        finally:
            srv.terminate()
            srv.wait()
    warm = walls[len(SOCKET_INPUTS):]            # the first round warms the engine
    lat = lat[len(SOCKET_INPUTS):]
    over = [w - s for (w, _, _), s in zip(warm, lat)]
    res = {"label": "measured, this Mac, T0-only engine on a spare port, synthetic hook inputs (our own text)",
           "calls": len(warm), "exit_codes": dict(Counter(c for _, _, c in warm)),
           "door_wall_s": stats([w for w, _, _ in warm]),
           "door_wall_bash_s": stats([w for w, t, _ in warm if t == "Bash"]),
           "engine_s": stats(lat), "door_overhead_s": stats(over),
           "note": "added to every gate call (T0, T1, T2 alike) on top of the engine time; Bash calls also run git status"}
    (RESULTS / "socket.json").write_text(json.dumps(res, indent=1))
    log(json.dumps({k: res[k] for k in ("calls", "door_wall_s", "engine_s", "door_overhead_s")}))
    return res


if __name__ == "__main__":
    {"denies": denies, "split": split, "seen": seen, "profile": profile, "b0": b0_run,
     "socket": socket_bench}[sys.argv[1]]()
