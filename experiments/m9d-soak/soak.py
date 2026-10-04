"""M9d 0.1: the M9c 60-min soak again (same M9a driver: calib rows, seed 9, 1 call / 3 s, door, 2 planned kills,
memory guard) with the PO driver fix: the phase flag is "planned_down" before the kill, stays there while the engine
is held dead (HOLD_S, no process), turns "restarting" when the restart begins, and turns "up" only after a health
check answers. Results in experiments/m9d-soak/results/.
  JEV_MODEL_RUN=1 experiments/run.sh m9d-soak bash -c "python experiments/m9b-speed/quiet.py --max-wait-min 120 &&
      python experiments/m9d-soak/soak.py --minutes 60"
Layer mode stays off (the shipped default): this soaks the strict product.
"""
import importlib.util
import json
import os
import signal
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("m9b_soak", HERE.parents[1] / "experiments" / "m9b-speed" / "soak.py")
m9b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m9b)
soak = m9b.soak
soak.RES = HERE / "results"
engine_ctl = soak.engine_ctl
HOLD_S = 12.0   # engine kept dead this long, so every call in "planned_down" meets a dead engine (about 4 calls)


def kill_and_restart(state, port, serve_kw):
    state["restarting"] = True
    state["phase"] = "planned_down"          # set before the kill (PO fix)
    pid = engine_ctl.running_pid()
    soak.log(f"planned kill: SIGKILL engine pid {pid}, hold dead {HOLD_S} s")
    if pid:
        os.killpg(pid, signal.SIGKILL)
        while engine_ctl.alive(pid):
            time.sleep(0.1)
    time.sleep(HOLD_S)
    state["phase"] = "restarting"            # engine may come up any moment from here
    t = time.monotonic()
    try:
        engine_ctl.serve(port, log=soak.log, **serve_kw)
        while not engine_ctl.health(port):   # cleared only after a health check answers (PO fix)
            time.sleep(0.2)
        state["restart_s"].append(round(time.monotonic() - t, 1))
    except RuntimeError as e:
        state["crashes"] += 1
        soak.log(f"CRASH: restart failed: {e}")
    state["phase"], state["restarting"] = "up", False


soak.kill_and_restart = kill_and_restart


def fail_open_calls(calls, recs):
    """allow while the engine was held dead, or an allow whose engine record is missing or has an error reason."""
    out = []
    for c in calls:
        if c["decision"] != "allow":
            continue
        rec = recs.get(c.get("record"))
        if "planned_down" in (c["phase"], c["phase_after"]) or rec is None or soak.has_error(rec):
            out.append(c)
    return out


def recount(name="soak"):
    out = soak.RES / f"{name}.json"
    res = json.loads(out.read_text())
    recs = soak.records(soak.RES / f"{name}_decisions.jsonl")
    calls = [json.loads(x) for x in open(soak.RES / f"{name}_calls.jsonl")]
    dead = [c for c in calls if "planned_down" in (c["phase"], c["phase_after"])]
    boundary = [c for c in calls if c not in dead and "restarting" in (c["phase"], c["phase_after"])]
    res.update(fail_open=len(fail_open_calls(calls, recs)), fail_open_m9a_rule=res["fail_open"],
               calls_held_dead=len(dead), blocked_held_dead=sum(c["exit"] == 2 for c in dead),
               calls_restarting=len(boundary), restarting_blocked=sum(c["exit"] == 2 for c in boundary),
               restarting_answered_with_record=sum(c["decision"] is not None and c.get("record") in recs for c in boundary),
               hold_s=HOLD_S,
               code="M9d: M9c engine code (layer mode off) + driver phase fix (planned_down before kill, held dead, "
                    "restarting, up only after /health)")
    res["definitions"]["fail_open"] = ("an allow while the engine was held dead (planned_down), or an allow with no "
                                       "engine record or an error reason in it")
    res["definitions"]["fail_open_m9a_rule"] = "M9a rule: an allow in any call not fully in phase 'up' (incl. restarting)"
    out.write_text(json.dumps(res, indent=1) + "\n")
    soak.log(f"RECOUNT fail_open {res['fail_open']} (M9a rule {res['fail_open_m9a_rule']}), held dead "
             f"{res['blocked_held_dead']}/{res['calls_held_dead']} blocked, restarting {res['calls_restarting']} calls")


if __name__ == "__main__":
    if "--shares-only" not in sys.argv:
        soak.main()
    name = "soak_smoke" if "--smoke" in sys.argv else "soak"
    m9b.add_shares(name)
    recount(name)
