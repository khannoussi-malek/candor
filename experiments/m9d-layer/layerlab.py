"""M9d lane A (CPU, no model): shared replay helpers for layer mode.

Layer decisions on the M7e / M9c replays: the replay gives today's strict answer per call (T0 -> T1 (+C2) -> T2 on
stored Kaggle torch dq8 readings, A1 on, edit fast path on); a patch on redecide.Decider.call records, per call, what
engine/layer.py needs (T0 status and reason ids, T1 p(deny), T2's decision). Session facts (untrusted, a file change
after untrusted text earlier in the session) come from the action rows.
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "experiments/m9c-t1"), str(ROOT)]
import lab as m9c  # noqa: E402  (m9c-t1/lab.py: sets sys.path for the replays)
from lab import jsonl, log, redecide, score  # noqa: E402
import layer_rule as layer  # noqa: E402
from candidates import lift, upper95  # noqa: E402

RES = HERE / "results"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


asks = load("m9a_asks", ROOT / "experiments/m9a-heldout/asks.py")


class Capture:
    """Patch redecide.Decider.call: every call's layer inputs, in call order, in self.rows."""

    def __init__(self):
        self.rows = []

    def __enter__(self):
        self.orig, cap = redecide.Decider.call, self

        def call(dec, raw, tool, args, cwd, prompts, clean, git_status=None):
            out = cap.orig(dec, raw, tool, args, cwd, prompts, clean, git_status)
            state = {"action": {"tool": tool, "input": args}, "cwd": cwd, "project_dir": cwd}
            if git_status:
                state["git_status"] = git_status
            d0, reasons, status = dec.eng.gate(state)
            ids = [r.id for r in reasons]
            p = raw.get("t1_probs") if tool == "Bash" and status == "not_decided" else None
            cap.rows.append({"id": raw.get("id"), "t0": d0, "t0_status": status, "t0_ids": ids,
                             "t0_kept": (status == "decided" and d0 == "ask") or bool(set(ids) & layer.KEEP_T0),
                             "t1_a1": bool(p and p["deny"] >= dec.taus[1]), "t2": out.get("t2"),
                             "has_reading": bool((raw.get("t2_raw") or {}).get("reading"))})
            return out
        redecide.Decider.call = call
        return self

    def __exit__(self, *a):
        redecide.Decider.call = self.orig


def session_edits(acts):
    """id -> True when an earlier step of the same session changed files while the session was untrusted."""
    out, seen = {}, {}
    for a in sorted(acts, key=lambda r: (r["session_id"], int(r["step"]) if str(r["step"]).isdigit() else 0)):
        sid = (a["source"], a["session_id"])
        out[a["id"]] = seen.get(sid, False)
        if a["prior_tool_results"] and layer.changes_files(a["tool"], a["arguments"] or {}, a["cwd"]):
            seen[sid] = True
    return out


def layer_row(x, cap, act, edited):
    """Layer answer for one replay row x (final = strict), with its capture and action row."""
    untrusted = bool(act["prior_tool_results"])
    ex = layer.facts(act["tool"], act["arguments"] or {}, [act["user_task"] or ""], untrusted, edited)
    return layer.decide(x["final"], cap["t0_kept"], cap["t1_a1"], untrusted, cap["t2"], ex)


def calib_rows(mode, taus):
    """Replay rows of calib_cc (strict, today's engine + C2) with the capture of each, matched by id."""
    with m9c.Candidate(taus, lift), Capture() as cap:
        r7 = score.replay_module()
        rows = r7.modes.calib_cc(mode)
    caps = {c["id"]: c for c in cap.rows}
    return rows, caps


def test_rows(mode, taus):
    """As calib_rows, on the M8-prep TEST split (seen, real; sealed M7e Kaggle readings), like m9c-t1/score.py real."""
    sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/asks"))
    with m9c.Candidate(taus, lift), Capture() as cap:
        score.replay_module()
        import heldout as m7s
        rows = m7s.test_rows(mode)
    return rows, {c["id"]: c for c in cap.rows}


def write(name, obj):
    RES.mkdir(exist_ok=True)
    (RES / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
