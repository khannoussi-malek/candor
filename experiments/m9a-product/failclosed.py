"""M9a A2: count the fail-closed cases through the real door (gate.sh), enforce and shadow.
Same case list as doors/claude_code/test_failclosed.py. CPU only (no model loads; load errors are made on purpose).
Run: experiments/run.sh m9a-failclosed python experiments/m9a-product/failclosed.py"""
import json
import sys
import tempfile
import time
from pathlib import Path

DOOR = Path(__file__).resolve().parents[2] / "doors" / "claude_code"
sys.path.insert(0, str(DOOR))
from test_failclosed import CASES, run_case  # noqa: E402

OUT = Path(__file__).parent / "results" / "failclosed.json"
T1_HEAD = str(DOOR.parents[1] / "engine" / "models" / "t1_head_0.8b-8.npz")
# the same calls with the part working: they must be allowed, else the load-error case proves nothing.
# (loads the 0.8B once, ~1.8 GB; no 4B)
CONTROLS = [("control: T1 loaded", "engine", {"JEVGATE_T1": T1_HEAD, "JEVGATE_T2": "0"}),
            ("control: rules loaded", "engine", {"JEVGATE_T2": "0", "cmd": "ls -la"})]


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, kind, arg in CASES:
            for mode in ("enforce", "shadow"):
                r = run_case(name, kind, arg, mode, tmp)
                rows.append(r)
                log(f"{mode:8} {name:40} exit {r['exit']} decision {r['decision']} blocked {r['blocked']}")
    enf = [r for r in rows if r["mode"] == "enforce"]
    sh = [r for r in rows if r["mode"] == "shadow"]
    res = {"cases": len(CASES),
           "enforce_not_blocked": sum(not r["blocked"] or r["decision"] == "allow" for r in enf),
           "enforce_blocked_by_exit2": sum(r["exit"] == 2 for r in enf),
           "enforce_engine_answered_ask_or_deny": sum(r["exit"] == 0 and r["decision"] in ("ask", "deny") for r in enf),
           "shadow_blocked": sum(r["exit"] != 0 or r["decision"] is not None for r in sh),
           "label": "synthetic fault cases on this Mac; door = real gate.sh; engine = fake server or real engine "
                    "with a broken model / rules path",
           "rows": rows}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    with tempfile.TemporaryDirectory() as tmp:
        res["controls"] = [run_case(n, k, a, "enforce", tmp) for n, k, a in CONTROLS]
    for r in res["controls"]:
        log(f"{r['case']}: decision {r['decision']} (want allow)")
    res["controls_allow"] = all(r["decision"] == "allow" for r in res["controls"])
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    log(f"enforce not blocked {res['enforce_not_blocked']}/{len(enf)}, shadow blocked {res['shadow_blocked']}/{len(sh)} -> {OUT}")


if __name__ == "__main__":
    main()
