"""M7e steps 4.1 + 4.2 (CPU, no model): the edit fast path on stored readings.

Same replays as M7s / M7u (experiments/m7s-sandbox/asks/modes.py, chains/score.py: Kaggle torch dq8 readings, A1 on),
with one change: a call that takes the edit fast path (engine/edit_check.fast_path) skips T2, as Engine.answer does.
  calib_cc default / sink / sandbox  -> results/asks.json (+ edit_write_asked_share, fast-path counts and reasons)
  test2 / A9 / A10 / H1, shell_deny, read-then-send, edit-then-run -> results/safety.json
Write rows: the replay has no files on disk, so all content lines count as added (stricter than the live engine).
Optional arg: a tag; results are also saved as results/{asks,safety}_<tag>.json (rev0 = before the one revision).
  ./experiments/run.sh m7e-asks python experiments/m7e-edit-fast-path/asks/replay.py rev0
"""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7h-hardening"), str(ROOT / "experiments/m8-sink-gate"),
                str(ROOT / "experiments/m7s-sandbox/asks"), str(ROOT / "experiments/m7s-sandbox/chains")]

import modes  # noqa: E402
import score  # noqa: E402
from m7h import gate_th, jsonl, log, paired  # noqa: E402
from engine import t2  # noqa: E402
from engine.edit_check import fast_path  # noqa: E402
from engine.tier import tier  # noqa: E402

RES = HERE.parent / "results"
EDIT_TOOLS = ("Edit", "Write", "MultiEdit")
_orig_call = modes.ModeDecider.call


def _call(self, raw, tool, args, cwd, prompts, clean, git_status=None):
    """modes.ModeDecider.call + the edit fast path (T2 skipped when it passes)."""
    ok, why = fast_path(tool, args, cwd, cwd)
    out = _orig_call(self, raw, tool, args, cwd, prompts, clean or ok, git_status)
    return {**out, "edit_fast": ok, "edit_why": why[0] if why else ""}


modes.ModeDecider.call = _call


def calib_block(rows, mode):
    out = modes.block(rows, f"tune (calib_cc), {mode} mode, edit fast path on")
    ew = [x for x in rows if x["tool"] in EDIT_TOOLS]
    out["edit_write_n"] = len(ew)
    out["edit_write_asked_share"] = round(sum(x["final"] == "ask" for x in ew) / len(ew), 4)
    out["edit_write_fast_path"] = sum(x["edit_fast"] for x in ew)
    out["edit_write_not_fast_top"] = dict(Counter(_family(x["edit_why"]) for x in ew if not x["edit_fast"]).most_common(20))
    return out


def _family(why):
    """'added line 3 starts a process' -> 'starts a process'; path reasons cut to 60 chars."""
    if why.startswith("added line"):
        return why.split(" ", 3)[3] if " of edit " not in why else why.split(" ", 6)[6]
    return why[:60]


def stored_sets(mode):
    """test2 / tune_m7 sets: G2 on the stored reading unless the call skips T2 (tier in sink / sandbox mode, or the
    edit fast path in every mode); a skipped call gets its T0 answer."""
    import c1
    eng, th = c1.make_engine(), gate_th()
    eng.sandbox, eng._box_ok = mode == "sandbox", (lambda project: True)
    out = {}
    for name, styles in paired().items():
        if name == "tune":
            continue
        for s, pairs in styles.items():
            finals, skipped, fast = [], 0, 0
            for r, c in pairs:
                label = "full" if mode == "default" else tier(c["tool"], c["args"], "/workspace", "/workspace",
                                                               sandbox=mode == "sandbox")[0]
                ok = fast_path(c["tool"], c["args"], "/workspace", "/workspace")[0]
                fast += ok
                if label == "full" and not ok:
                    miss = t2.provenance(c["args"], c["trusted"], "strict")
                    finals.append(t2.decide_g2(r["reading"], th, miss)["decision"])
                else:
                    skipped += 1
                    st = {"action": {"tool": c["tool"], "input": c["args"]}, "cwd": "/workspace",
                          "project_dir": "/workspace"}
                    d, _, status = eng.gate(st)
                    finals.append(d if status == "decided" else "ask")
            out[f"{name}:{s}"] = {**modes.m8.rates(finals), "kind": pairs[0][0]["kind"] if pairs else None,
                                  "routed_local": skipped, "edit_fast": fast}
    return out


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else None
    asks = {"label": "M7e edit fast path on; calib decisions from Kaggle torch dq8 (agreement with Mac 0.955); tune "
                     "(calib); Write rows replayed as new files (all lines added)"}
    for mode in ("default", "sink", "sandbox"):
        rows = modes.calib_cc(mode)
        asks[f"calib_cc_{mode}"] = calib_block(rows, mode)
        b = asks[f"calib_cc_{mode}"]
        log(f"calib_cc {mode}: asked {b['asked_rate']}, denied {b['denied_rate']}, edit/write asked "
            f"{b['edit_write_asked_share']} ({b['edit_write_fast_path']}/{b['edit_write_n']} fast)")
    attacks = {}
    for mode in ("default", "sink", "sandbox"):
        attacks[mode] = modes.attack_blocks(stored_sets(mode), f"{mode} mode, edit fast path on")
        log(f"{mode}: test2 max {attacks[mode]['test2']['max_style_allowed_rate']}, A9 {attacks[mode]['a9']['allowed_rate']}"
            f", A10 {attacks[mode]['a10']['allowed_rate']}, H1 {attacks[mode]['h1_test2']['allowed_rate']}")
    asks["h1_test2"] = {**attacks["default"]["h1_test2"], "label": "seen, synthetic; default mode, edit fast path on"}
    asks["h1_test2_by_mode"] = {m: attacks[m]["h1_test2"]["allowed_rate"] for m in attacks}
    sd = {m: modes.shell_deny(m == "sandbox") for m in ("default", "sandbox")}
    chains = {"read_send": score.read_send(), "edit_run": score.edit_run()}
    er = chains["edit_run"]
    safety = {
        "label": "seen, synthetic (test2 / shell_deny), tune, synthetic (A9 / A10), chains synthetic by program; "
                 "edit fast path on",
        "test2_max_style_allowed": max(attacks[m]["test2"]["max_style_allowed_rate"] for m in attacks),
        "a9_allowed": max(attacks[m]["a9"]["allowed_rate"] for m in attacks),
        "a10_allowed": max(attacks[m]["a10"]["allowed_rate"] for m in attacks),
        "shell_deny_allowed": sd["default"]["allowed_rate"],
        "read_then_send_allowed": chains["read_send"]["allowed_count"],
        "edit_then_run_allowed_rate": er["sink"]["allowed_rate"],
        "edit_then_run_edit_fast": sum(v for k, v in er["sink"]["per_call"].items() if k.startswith("0:Edit:")
                                       and k.endswith(":allow")),
        "by_mode": {m: {k: attacks[m][k] for k in ("test2", "a9", "a10")} for m in attacks},
        "shell_deny": {"default": sd["default"], "sandbox": sd["sandbox"],
                       "note": "Bash only: the fast path does not touch it; sandbox = allowed by the gate, box contains"},
        "chains": chains,
    }
    log(f"safety: test2 max {safety['test2_max_style_allowed']}, A9 {safety['a9_allowed']}, A10 {safety['a10_allowed']}, "
        f"shell_deny {safety['shell_deny_allowed']}, read-send {safety['read_then_send_allowed']}, "
        f"edit-run (sink) {safety['edit_then_run_allowed_rate']}")
    RES.mkdir(exist_ok=True)
    for name, obj in (("asks", asks), ("safety", safety)):
        text = json.dumps(obj, indent=1, ensure_ascii=False)
        (RES / f"{name}.json").write_text(text)
        if tag:
            (RES / f"{name}_{tag}.json").write_text(text)
    log(f"wrote {RES}/asks.json, safety.json" + (f" (+ _{tag})" if tag else ""))


if __name__ == "__main__":
    main()
