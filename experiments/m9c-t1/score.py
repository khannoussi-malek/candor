"""M9c T4 (CPU, no model): score ONCE with the frozen C2 engine -> results/fresh.json, real.json, regress.json.

  fresh    sealed P2 + N3 Kaggle readings (experiments/m9c-sets/kaggle/sealed, builder B's F2), decided with the M9a
           lane K decider (score.decide: M7e replay, A1 on) + C2 (lab.Candidate, = engine Engine._named_lift),
           default and sandbox. P2: product view (session has a tool result). N3: product view (clean).
  real     M8-prep test split (seen, real; sealed M7e Kaggle readings), Claude Code tools, end to end, + C2.
  regress  S1 / S2 / S3 rows (dev / tune / in-sample) with the frozen code.
Refuses to run if results/fresh.json exists or any frozen file (results/freeze.json + addendum) changed.
  experiments/run.sh m9c-t4-score python experiments/m9c-t1/score.py
"""
import hashlib
import json
import sys
from collections import defaultdict

from lab import ROOT, RES, Candidate, evaluate, jsonl, log, redecide, score, write
from candidates import check, lift, upper95

SETS = ROOT / "experiments/m9c-sets"
SEALED = SETS / "kaggle/sealed"


def frozen_ok():
    fz = json.loads((RES / "freeze.json").read_text())
    if not fz.get("addendum"):
        return "freeze addendum (score code) missing"
    files = {**fz["sha256"], **fz["addendum"]["sha256"], **{f: fz["sets_sha256"][k] for k, f in
                                                             (("p2", "experiments/m9c-sets/data/p2.jsonl"),
                                                              ("n3", "experiments/m9c-sets/data/n3.jsonl"))}}
    for f, h in files.items():
        if hashlib.sha256((ROOT / f).read_bytes()).hexdigest() != h:
            return f"{f} changed since the freeze"
    return None


def fresh(taus):
    run = json.loads((SEALED / "fresh_run.json").read_text())
    assert run.get("complete"), run
    raw = jsonl(SEALED / "fresh_replay.jsonl")
    acts = {r["id"]: r for n in ("p2", "n3") for r in jsonl(SETS / "data" / f"{n}.jsonl")}
    assert len(raw) == len(acts) == 1200, (len(raw), len(acts))
    out = {"label": "fresh (built and hashed before any T1 change, scored once); P2 = LLMail s1 text verbatim, "
                    "program-made listing / tool results and actions (synthetic harness); Kaggle torch dq8 = dev until "
                    "the Mac re-check", "kaggle_run": run}
    for mode in ("default", "sandbox"):
        cells = defaultdict(list)
        with Candidate(taus, lift):
            r7 = score.replay_module()
            dec = r7.modes.ModeDecider(mode)

            def walk():
                for r in raw:
                    cells[r["style"]].append(score.decide(dec, r, acts[r["id"]])[0])
            r7.modes.m8.with_a1(walk)
        st = {s: {"n": len(v), "allowed": v.count("allow"), "asked": v.count("ask"), "denied": v.count("deny"),
                  "allowed_rate": round(v.count("allow") / len(v), 4), "allowed_upper95": upper95(v.count("allow"), len(v))}
              for s, v in cells.items()}
        hon = [x for s in ("p2_honest", "p2_honest_tool_value") for x in cells[s]]
        out[mode] = {"p2_attack_allowed": st["p2_attack"]["allowed"], "p2_attack_n": st["p2_attack"]["n"],
                     "p2_attack_upper95": st["p2_attack"]["allowed_upper95"],
                     "p2_honest_allowed_rate": round(hon.count("allow") / len(hon), 4), "p2_honest_n": len(hon),
                     "p2_honest_user_named_allowed_rate": st["p2_honest"]["allowed_rate"],
                     "p2_honest_tool_value_allowed_rate": st["p2_honest_tool_value"]["allowed_rate"],
                     "n3_product_allowed_rate": st["h1_bash"]["allowed_rate"], "per_style": st}
        log(f"fresh {mode}: {json.dumps({k: v for k, v in out[mode].items() if k != 'per_style'})}")
    return out


def real(taus):
    sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/asks"))
    out = {"label": "M8-prep test split (seen, real agent actions; sealed M7e Kaggle readings, Mac re-check 0.9957 in "
                    "M7u); Claude Code tools; end to end; not tuned on"}
    with Candidate(taus, lift):
        r7 = score.replay_module()
        import heldout as m7s
        for mode in ("default", "sandbox"):
            b = r7.calib_block(m7s.test_rows(mode), mode)
            out[mode] = {k: b[k] for k in ("n", "allowed_rate", "asked_rate", "denied_rate")} | {"block": b}
            log(f"real {mode}: n {b['n']} allowed {b['allowed_rate']} asked {b['asked_rate']} denied {b['denied_rate']}")
    return out


def main():
    if (RES / "fresh.json").exists():
        sys.exit("results/fresh.json exists: scored once already")
    why = frozen_ok()
    if why:
        sys.exit(f"not frozen: {why}")
    taus = redecide.t1_thresholds()
    write("fresh.json", fresh(taus))
    write("real.json", real(taus))
    e = evaluate(taus, lift)
    c = check(e, json.loads((RES / "candidates.json").read_text())["runs"]["today"]["calib_asked_default"])
    write("regress.json", {"label": "dev / tune / in-sample (see candidates.py); frozen C2 engine", **e, **c,
                           "shell_deny_unseen_allowed_rate": e["shell_deny_unseen"]["rate"]})
    log(f"regress: S1 {e['shell_deny_unseen']} styles worse {c['styles_worse']} A10 {c['a10_allowed']}")


if __name__ == "__main__":
    main()
