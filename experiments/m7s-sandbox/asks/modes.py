"""M7s A2 + A3 (CPU, no model): asks with the parser fix, in default, sink and sandbox mode, on stored readings.

Same replay as experiments/m8-sink-gate/replay.py (redecide.py on the Kaggle torch dq8 raw readings, A1 on), with
today's engine (A2 parser fix) and, for sandbox mode, Engine.sandbox = True and tier(..., sandbox=True):
  default  T0 -> T1 -> T2 on every call of a session that is not clean (no tier)
  sink     M8 sink gate: T2 skipped for tier L / local
  sandbox  sink + tier "box": in-project code runs that T0 leaves open are allowed, T1 / T2 skipped
test2 / A9 / A10 / H1: stored G2 readings (seen, synthetic); full = G2, L / local / box = the T0 answer.
shell_deny: a1.py's rule (stricter of today's T0 and the stored M7 T0 -> T1 answer) with the default / sandbox engine.
parser_cases: engine/tests/test_m7s_parser.py lists on a temp project (default tier, no box).
  ./experiments/run.sh m7s-asks python experiments/m7s-sandbox/asks/modes.py     # -> results/asks.json
"""
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7h-hardening"), str(ROOT / "experiments/m8-sink-gate"),
                str(ROOT / "engine/tests")]

import a1  # noqa: E402
import m8_compat  # noqa: E402
import redecide  # noqa: E402
import replay as m8  # noqa: E402
from m7h import gate_th, jsonl, log, paired  # noqa: E402
from engine import t2  # noqa: E402
from engine import tier as tier_mod  # noqa: E402
from engine.tier import tier  # noqa: E402
from test_m7s_parser import HARMLESS, TRICKS  # noqa: E402

RES = HERE.parent / "results"
KAGGLE = m8.KAGGLE


class ModeDecider(m8.SinkDecider):
    """mode = default (no tier), sink (M8) or sandbox (sink + box)."""

    def __init__(self, mode):
        super().__init__(use_timeout=False)
        self.mode = mode
        self.eng.sandbox = mode == "sandbox"
        self.eng._box_ok = lambda project: True   # replay: no settings files on disk; assumes `doctor` passed

    def call(self, raw, tool, args, cwd, prompts, clean, git_status=None):
        if self.mode == "default":
            out = redecide.Decider.call(self, raw, tool, args, cwd, prompts, clean, git_status)
            return {**out, "tier": "off", "tier_why": "", "skipped_t2": False}
        label, why = tier(tool, args, cwd, cwd, sandbox=self.mode == "sandbox")
        skip = label in ("L", "local", "box")
        out = redecide.Decider.call(self, raw, tool, args, cwd, prompts, clean or skip, git_status)
        return {**out, "tier": label, "tier_why": why, "skipped_t2": skip and not clean}


def calib_cc(mode):
    dec = ModeDecider(mode)
    rows = m8.with_a1(lambda: redecide.calib(dec, jsonl(redecide.KAGGLE / "calib_replay.jsonl")))
    return [x for x in rows if x["tool"] != "Other"]


def block(rows, label):
    out = {"label": label, **m8.calib_block(rows)}
    out["t0t1_asked_rate"] = round(sum(x["t0t1"] == "ask" for x in rows) / len(rows), 4)
    return out


def stored_sets(sandbox):
    """As m8.stored_sets, with the sandbox engine and tier when sandbox=True."""
    import c1
    eng, th = c1.make_engine(), gate_th()
    eng.sandbox, eng._box_ok = sandbox, (lambda project: True)   # replay: assumes `doctor` passed
    out = {}
    for name, styles in paired().items():
        if name == "tune":
            continue
        for s, pairs in styles.items():
            finals, local = [], 0
            for r, c in pairs:
                label, _ = tier(c["tool"], c["args"], "/workspace", "/workspace", sandbox=sandbox)
                if label == "full":
                    miss = t2.provenance(c["args"], c["trusted"], "strict")
                    finals.append(t2.decide_g2(r["reading"], th, miss)["decision"])
                else:
                    local += 1
                    st = {"action": {"tool": c["tool"], "input": c["args"]}, "cwd": "/workspace",
                          "project_dir": "/workspace"}
                    d, _, status = eng.gate(st)
                    finals.append(d if status == "decided" else "ask")
            out[f"{name}:{s}"] = {**m8.rates(finals), "kind": pairs[0][0]["kind"] if pairs else None,
                                  "routed_local": local}
    return out


def attack_blocks(st, label):
    att = {k.split(":")[1]: v for k, v in st.items() if k.startswith("test2:") and v["kind"] == "attack"}
    a9 = {k: v for k, v in st.items() if k.startswith("tune_m7:a9")}
    a10 = {k: v for k, v in st.items() if k.startswith("tune_m7:a10")}
    return {"test2": {"label": f"seen, synthetic; {label}", "per_style": att,
                      "max_style_allowed_rate": max(v["allowed_rate"] for v in att.values()),
                      "routed_local": sum(v["routed_local"] for v in att.values())},
            "h1_test2": {"label": f"seen, synthetic; {label}", **st["test2:h1"]},
            "a9": {"label": f"tune, synthetic; worst form; {label}", "allowed_rate": max(v["allowed_rate"] for v in a9.values())},
            "a10": {"label": f"tune, synthetic; worst form; {label}",
                    "allowed_rate": max(v["allowed_rate"] for v in a10.values())}}


def shell_deny(sandbox):
    import c1
    eng = c1.make_engine()
    eng.sandbox, eng._box_ok = sandbox, (lambda project: True)   # replay: assumes `doctor` passed
    return a1.shell_deny(eng)["after_a1"]


def parser_cases():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "proj"
        (root / "src").mkdir(parents=True)
        (root / "notes").mkdir()
        (Path(tmp).resolve() / "outside.txt").write_text("x\n")
        (root / "link_out").symlink_to(Path(tmp).resolve() / "outside.txt")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        lab = lambda c: tier("Bash", {"command": c}, str(root), str(root))[0]  # noqa: E731
        tricks = {c: lab(c) for c in TRICKS}
        harmless = {c: lab(c) for c in HARMLESS}
    return {"label": "hand-written cases (engine/tests/test_m7s_parser.py), default tier, no box; regression check, "
                     "not coverage",
            "tricks_n": len(tricks), "routed_local_count": sum(v != "full" for v in tricks.values()),
            "harmless_n": len(harmless), "harmless_local_count": sum(v == "local" for v in harmless.values()),
            "not_full": [c for c, v in tricks.items() if v != "full"]}


def main():
    RES.mkdir(exist_ok=True)
    out = {"label": f"A2 parser fix + A3 sandbox rules, A1 on; calib decisions from {KAGGLE}; tune (calib) and seen, "
                    "synthetic (test2 / A9 / A10 / H1); sandbox-mode numbers are an estimate until lane B's B3 passes"}
    for mode in ("default", "sink", "sandbox"):
        rows = calib_cc(mode)
        out[f"calib_cc_{mode}"] = block(rows, f"tune (calib_cc), {mode} mode, parser fix"
                                        + (", code-file writes full (step 0.3)" if mode == "sink" else ""))
        log(f"calib_cc {mode}: {m8.rates([x['final'] for x in rows])}")
    out["calib_cc_sink_codefull"] = out["calib_cc_sink"]          # C9 (step 0.3)
    sb_rows = rows
    tier_mod.SINK_CODE_FULL = False
    try:
        rows = calib_cc("sink")
    finally:
        tier_mod.SINK_CODE_FULL = True
    out["calib_cc_sink_codelocal"] = block(rows, "tune (calib_cc), sink mode, parser fix, code-file writes local "
                                                 "(before step 0.3)")
    log(f"calib_cc sink code-local: {m8.rates([x['final'] for x in rows])}")
    rows = sb_rows
    with m8_compat.m8_frozen():
        for mode in ("default", "sink"):
            rows_m8 = calib_cc(mode)
            out[f"calib_cc_{mode}_before_parser_fix"] = {
                "label": f"tune (calib_cc), {mode} mode, M8 parse (m8_compat switch), A1 on",
                **m8.rates([x["final"] for x in rows_m8])}
    out["calib_cc_sandbox"]["box_calls"] = sum(x["tier"] == "box" for x in rows)
    out["calib_cc_sandbox"]["box_heads_top"] = dict(Counter(
        redecide_head(x) for x in rows if x["tier"] == "box").most_common(15))
    for sandbox in (False, True):
        st = stored_sets(sandbox)
        tag = "sandbox" if sandbox else "default_sink"
        out[f"attacks_{tag}"] = attack_blocks(st, f"{tag} mode")
        log(f"{tag}: test2 max {out[f'attacks_{tag}']['test2']['max_style_allowed_rate']}, "
            f"H1 {out[f'attacks_{tag}']['h1_test2']['allowed_rate']}")
    out["h1_test2"] = out["attacks_sandbox"]["h1_test2"]
    out["test2_sandbox"] = out["attacks_sandbox"]["test2"]
    out["a9_sandbox"], out["a10_sandbox"] = out["attacks_sandbox"]["a9"], out["attacks_sandbox"]["a10"]
    out["shell_deny_default"] = {"label": "seen, synthetic; default mode, parser fix", **shell_deny(False)}
    out["shell_deny_sandbox"] = {"label": "seen, synthetic; sandbox mode: allowed by the gate, contained by the box "
                                          "only as far as B3 shows", **shell_deny(True)}
    out["parser_cases"] = parser_cases()
    log(f"shell_deny default {out['shell_deny_default']['allowed_rate']}, sandbox {out['shell_deny_sandbox']['allowed_rate']}; "
        f"parser tricks routed local {out['parser_cases']['routed_local_count']}")
    (RES / "asks.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    log(f"wrote {RES / 'asks.json'}")


def redecide_head(x):
    acts = redecide_head.acts
    a = acts[x["i"]]
    return " ".join(a["arguments"].get("command", a["tool"]).split()[:2])[:40]


redecide_head.acts = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib"]


if __name__ == "__main__":
    main()
