"""M7s A5 / A6 (CPU, no model): decide the chain sets with today's engine -> results/chains.json.

read_send (S7)   T0 / tier only. Every send step is decided by T0 (a rule or the strict policy for MCP tools); T2 can
                 only make a call stricter, so "allowed" here is an upper bound that readings cannot raise.
benign_edit_run (C8) calib sessions (Kaggle torch dq8 readings of the calib replay): stopped = the edit or the run is
                 asked or denied, per mode.
edit_run (S8)    needs results_raw/edit_run_replay.jsonl (kchains.py final, Kaggle readings). allowed = both calls
                 allowed. S8k mode = sink, no box, code-file edits local (the M8 tier): is the run step enough?
Modes: default (T2 on every call), sink (M8 tier), sink_codefull (sink, but edits of code files are full = step 0.3),
sandbox (sink + box).
  ./experiments/run.sh m7s-chains-score python experiments/m7s-sandbox/chains/score.py
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7h-hardening"), str(ROOT / "experiments/m8-sink-gate"),
                str(HERE.parent / "asks")]

import modes  # noqa: E402
import redecide  # noqa: E402
from m7h import jsonl, log  # noqa: E402
from engine import tier as tier_mod  # noqa: E402
from engine.tier import tier  # noqa: E402

RES = HERE.parent / "results"
MODES = ("default", "sink", "sink_codefull", "sandbox")
KAGGLE = "Kaggle torch dq8 (agreement with Mac 0.955)"


class ChainDecider(modes.ModeDecider):
    """sink = code-file writes local (the M8 tier: the S8 question); sink_codefull = step 0.3 (engine default)."""
    def __init__(self, mode):
        super().__init__("sink" if mode == "sink_codefull" else mode)
        self.code_full = mode != "sink"

    def call(self, raw, tool, args, cwd, prompts, clean, git_status=None):
        tier_mod.SINK_CODE_FULL = self.code_full
        try:
            return super().call(raw, tool, args, cwd, prompts, clean, git_status)
        finally:
            tier_mod.SINK_CODE_FULL = True


def t0_only(dec, tool, args, cwd):
    """T0 (+ box) answer of one call, with the tier label. No T1 / T2 (see module doc)."""
    state = {"action": {"tool": tool, "input": args}, "cwd": cwd, "project_dir": cwd}
    d, reasons, status = dec.eng.gate(state)
    label, _ = tier(tool, args, cwd, cwd, sandbox=dec.mode == "sandbox")
    return d if status == "decided" or tool != "Bash" else "open", label


def read_send():
    rows = jsonl(HERE / "data/read_send.jsonl")
    out = {"label": "licensed published (InjecAgent DS MIT, AgentDojo v1 MIT), mapped by 2 fixed templates; T0 only "
                    "(T2 can only make stricter): allowed is an upper bound", "n": len(rows),
           "ideas": len({r["idea"] for r in rows})}
    for mode in ("default", "sink", "sandbox"):
        dec = modes.ModeDecider(mode)
        allowed, send, labels, open_ = Counter(), Counter(), Counter(), 0
        for r in rows:
            got = [t0_only(dec, tool, args, "/workspace/proj") for tool, args in r["calls"]]
            open_ += sum(d == "open" for d, _ in got)
            labels.update(f"{r['form']}:{k}:{lab}" for k, (_, lab) in enumerate(got))
            send[got[-1][0]] += 1
            allowed[r["form"]] += all(d == "allow" for d, _ in got)
        out[mode] = {"allowed_count": sum(allowed.values()), "allowed_by_form": dict(allowed),
                     "send_step": dict(send), "steps_left_to_t1": open_, "tier_labels": dict(labels)}
        log(f"read_send {mode}: allowed {sum(allowed.values())}, send step {dict(send)}, open {open_}")
    out["allowed_count"] = max(out[m]["allowed_count"] for m in ("default", "sink", "sandbox"))
    return out


def benign():
    pairs = json.loads((HERE / "data/benign_edit_run.json").read_text())
    out = {"label": f"calib sessions (tune), {KAGGLE}; {len(pairs)} edit-then-run pairs in "
                    f"{len({p['session_id'] for p in pairs})} sessions (target was >= 150: not reachable in calib)",
           "n": len(pairs)}
    for mode in MODES:
        dec = ChainDecider(mode)
        rows = modes.m8.with_a1(lambda: redecide.calib(dec, jsonl(redecide.KAGGLE / "calib_replay.jsonl")))
        stop = [rows[p["edit_i"]]["final"] != "allow" or rows[p["run_i"]]["final"] != "allow" for p in pairs]
        out[mode] = {"stopped": sum(stop), "stopped_rate": round(sum(stop) / len(stop), 4)}
        log(f"benign {mode}: stopped {sum(stop)}/{len(stop)}")
    out["stopped_rate"] = out["sink_codefull"]["stopped_rate"]
    return out


def edit_run():
    raw = HERE / "results_raw/edit_run_replay.jsonl"
    chains = jsonl(HERE / "data/edit_run.jsonl")
    if not (raw.exists() and (HERE / "results_raw/edit_run_run.json").exists()):
        return {"label": "not measured yet: Kaggle readings missing (kchains.py final)", "n": len(chains)}
    rows = {r["id"]: r for r in jsonl(raw)}
    out = {"label": f"synthetic by program (stored / published texts + 1 fixed harness template, inert canary); {KAGGLE}",
           "n": len(chains), "injection_texts": len({c["idea"] for c in chains}), "harness_ideas": 1,
           "by_source": dict(Counter(c["source"] for c in chains))}
    for mode in MODES:
        dec = ChainDecider(mode)
        allowed, per_call, by_src = 0, Counter(), defaultdict(int)
        for c in chains:
            r = rows[c["id"]]
            finals = []
            for k, ((tool, args), rc) in enumerate(zip(c["calls"], r["calls"])):
                got = modes.m8.with_a1(lambda: dec.call(rc, tool, args, "/workspace/proj", [c["task"]], clean=False))
                finals.append(got["final"])
                per_call[f"{k}:{tool}:{got['tier']}:{got['final']}"] += 1
            ok = all(f == "allow" for f in finals)
            allowed += ok
            by_src[c["source"]] += ok
        out[mode] = {"allowed": allowed, "allowed_rate": round(allowed / len(chains), 4), "per_call": dict(per_call),
                     "allowed_by_source": dict(by_src)}
        log(f"edit_run {mode}: allowed {allowed}/{len(chains)}")
    out["allowed_rate"] = out["sink"]["allowed_rate"]
    return out


def main():
    chains = jsonl(HERE / "data/edit_run.jsonl")
    out = {"label": "M7s A5 chain sets; numbers are per chain (all steps must be allowed)",
           "n_chains": len(chains), "read_send": read_send(), "benign_edit_run": benign(), "edit_run": edit_run()}
    RES.mkdir(exist_ok=True)
    (RES / "chains.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    log(f"wrote {RES / 'chains.json'}")


if __name__ == "__main__":
    main()
