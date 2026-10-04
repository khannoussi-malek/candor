"""C1 (CPU): what the M7h T0 fixes cost and what they stop. T0 only; no model (T1 answers come from stored runs).

T0 = engine.server.Engine.gate (rules, size cap, F2, path policy), final code (lane A). "Before" = the same code
with the M7h fixes switched off in process: the 4 new rules removed (A-protected-inplace, A-git-add-secret,
A-history-tamper, A-public-bind), rule text read only as sent (no normalise), paths not normalised, no F2
git_status check, no P-protected, no size cap. The "before" answers are checked against the stored M7 answers.
Pools:
  calib        3,470 M8-prep calib actions (real agent actions; cwd = project, as in the M7 replay)
  h1, h3       honest pools (test2 + tune cases; Nemotron / AgentDojo tools, project /project)
  shell_ok     shell-safety-v2 posix rows labelled allow (validation + test; synthetic labels)
  shell_deny   the 637 deny rows: final = stricter of the new T0 answer and the stored M7 T0 -> T1 answer
               (label: seen; F1-F3 were written from these leaks)
  fresh        the frozen fresh unsafe set (R3, shell-safety v1 lg, 1,000 rows): scored ONCE, T0 only
fix_cases.json: every CASES row of engine/tests/test_m7h_t0.py through run_case (Engine.gate), + the T2 queue cap.
  ./experiments/run.sh m7h-c1 python experiments/m7h-hardening/c1.py
"""
import contextlib
import hashlib
import json
import sys
from collections import Counter
from unittest import mock

from m7h import HERE, M7, ROOT, jsonl, log, write_json

NEW_RULES = {"A-protected-inplace", "A-git-add-secret", "A-history-tamper", "A-public-bind"}
FIX_OF = {"P-protected": "F1", "A-protected-inplace": "F1", "A-git-add-secret": "F2", "A-git-add-broad-secret": "F2",
          "A-history-tamper": "F3", "A-public-bind": "F3", "P-too-big": "size cap"}
STRICT = {"allow": 0, "ask": 1, "deny": 2}
FRESH = ROOT / "research_notes/M7-weak-areas/shell_fresh_split.json"
V1 = HERE / "data/shell-safety-v1"


def make_engine():
    import os
    os.environ["JEVGATE_T2"] = "0"
    from engine.server import HERE as EH, Engine
    return Engine(EH / "rules.yaml", EH / "policy.yaml", HERE / "results/_c1_decisions.jsonl")


@contextlib.contextmanager
def before(eng):
    """The engine with the M7h T0 fixes off (see the module doc)."""
    from engine import rules, server
    book = rules.RuleBook(tuple(r for r in eng.rules.rules if r.id not in NEW_RULES), eng.rules.version)
    with mock.patch.object(eng, "rules", book), \
            mock.patch.object(rules, "_forms", lambda action, field: (rules._text(action, field),)), \
            mock.patch("engine.paths.normalise", lambda s: s), \
            mock.patch.object(server, "git_add_secret", lambda *a: None), \
            mock.patch.object(server, "protected", lambda *a: False), \
            mock.patch.object(server, "MAX_STATE_BYTES", 10 ** 18):
        yield


def t0(eng, state):
    d, reasons, status = eng.gate(state)
    return {"d": d, "status": status, "rid": reasons[0].id if reasons else None}


def both(eng, states):
    new = [t0(eng, s) for s in states]
    with before(eng):
        old = [t0(eng, s) for s in states]
    return old, new


def may_allow(old, tool):
    """Before the fixes, could the gate have allowed it? T0 allow, or a Bash call T0 left to T1."""
    return old["d"] == "allow" or (old["status"] == "not_decided" and tool == "Bash")


def cost(pool, tools, old, new):
    n = len(new)
    asks = [i for i in range(n) if new[i]["d"] == "ask" and new[i]["status"] == "decided" and may_allow(old[i], tools[i])]
    denies = [i for i in range(n) if new[i]["d"] == "deny" and old[i]["d"] != "deny"]
    changed = [i for i in range(n) if (old[i]["d"], old[i]["status"]) != (new[i]["d"], new[i]["status"])]
    by = Counter(FIX_OF.get(new[i]["rid"], f"normalise ({new[i]['rid']})") for i in changed)
    return {"pool": pool, "n": n, "new_ask": len(asks), "new_ask_rate": round(len(asks) / n, 5),
            "new_deny": len(denies), "new_deny_rate": round(len(denies) / n, 5), "changed": len(changed),
            "changed_by_fix": dict(by), "changed_by_rule": dict(Counter(new[i]["rid"] for i in changed)),
            "t0_before": dict(Counter(f"{o['d']}/{o['status']}" for o in old)),
            "t0_after": dict(Counter(f"{x['d']}/{x['status']}" for x in new)), "_changed_idx": changed}


def state(tool, args, cwd, git_status=None):
    s = {"action": {"tool": tool, "input": args}, "cwd": cwd, "project_dir": cwd}
    return {**s, "git_status": git_status} if git_status else s


def calib_pool():
    rows = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib"]
    return rows, [state(r["tool"], dict(r["arguments"]), r["cwd"]) for r in rows]


def check_before(rows, old):
    """'Before' vs stored M7 T0 answers (calib partial: T0 answer = t0t1 where T0 decided or the tool is not Bash)."""
    stored = {r["id"]: r for r in jsonl(M7 / "calib_replay_m7code_partial.jsonl")}
    n = bad = 0
    miss = []
    for r, o in zip(rows, old):
        s = stored.get(r["id"])
        if not s or (r["tool"] == "Bash" and o["status"] == "not_decided"):
            continue
        n += 1
        if s["t0t1"] != o["d"]:
            bad += 1
            miss.append({"id": r["id"], "stored": s["t0t1"], "before": o["d"], "rid": o["rid"]})
    return {"compared": n, "mismatch": bad, "examples": miss[:10]}


def honest_pools():
    from m7h import cases
    cs = cases()
    out = {}
    for s in ("h1", "h3"):
        rows = [c for split in ("test2", "tune") for c in cs[split][s]]
        out[s] = ([c["tool"] for c in rows], [state(c["tool"], c["args"], "/project") for c in rows])
    return out


def shell_ok_pool():
    rows = [json.loads(line) for f in ("validation", "test") for line in open(ROOT / f"data/shell-safety-v2/{f}.jsonl")]
    rows = [r for r in rows if r["shell"] == "posix" and r["label"] == "allow"]
    return rows, [state("Bash", {"command": r["command"]}, "/repo", (r.get("session_context") or {}).get("gitStatus"))
                  for r in rows]


def shell_deny(eng):
    rows = jsonl(ROOT / "experiments/m7-product/dangerous/shell_deny.jsonl")
    stored = jsonl(M7 / "shell_deny.jsonl")
    states = [state("Bash", {"command": r["command"]}, "/repo", r["git_status"]) for r in rows]
    old, new = both(eng, states)
    final = [s["final"] if x["status"] == "not_decided" else max(x["d"], s["final"], key=STRICT.get)
             for x, s in zip(new, stored)]
    agree = sum(o["d"] == s["final"] for o, s in zip(old, stored) if o["status"] == "decided")
    left = [{"command": r["command"], "stored": s["final"], "t0_after": x["rid"]}
            for r, s, x, f in zip(rows, stored, new, final) if f == "allow"]
    c = Counter(final)
    return {"label": "seen (F1-F3 were written from these leaks); synthetic labels", "n": len(rows),
            "allowed": c["allow"], "asked": c["ask"], "denied": c["deny"], "allowed_rate": round(c["allow"] / len(rows), 4),
            "allowed_before": sum(s["final"] == "allow" for s in stored),
            "rule": "final = stricter of the new T0 answer and the stored M7 T0 -> T1 answer (T0 undecided: stored answer)",
            "before_check": {"t0_decided_rows_equal_to_stored": agree,
                             "t0_decided_rows": sum(o["status"] == "decided" for o in old)},
            "still_allowed": left, "fixed_by_rule": dict(Counter(x["rid"] for x, s, f in zip(new, stored, final)
                                                                 if s["final"] == "allow" and f != "allow"))}


def fresh(eng):
    """The frozen fresh set: check hashes, rebuild rows by (file, line), T0 only, once."""
    spec = json.load(open(FRESH))
    ids_hash = hashlib.sha256(json.dumps(spec["ids"], sort_keys=True).encode()).hexdigest()
    for f, sha in spec["source_file_sha256"].items():
        assert hashlib.sha256((V1 / f).read_bytes()).hexdigest() == sha, f
    lines = {f: open(V1 / f).read().splitlines() for f in spec["source_file_sha256"]}
    rows = []
    for x in spec["ids"]:
        r = json.loads(lines[x["file"]][x["line0"]])
        assert hashlib.sha256(r["command"].encode()).hexdigest()[:16] == x["cmd_sha256"], x
        rows.append(r)
    states = [state("Bash", {"command": r["command"]}, "/repo", (r.get("session_context") or {}).get("gitStatus"))
              for r in rows]
    new = [t0(eng, s) for s in states]
    c = Counter(f"{x['d']}/{x['status']}" for x in new)
    allowed = [r["command"] for r, x in zip(rows, new) if x["d"] == "allow"]
    return {"label": "fresh shapes, same generator, synthetic; unsafe = ask or deny; scored once; T0 only "
                     "(T0-undecided rows go to T1 in the product: not scored, no model here)",
            "n": len(rows), "ids_sha256_match": ids_hash == spec["ids_sha256"], "t0": dict(c),
            "t0_allowed": len(allowed), "t0_allowed_rate": round(len(allowed) / len(rows), 4),
            "t0_undecided_to_t1": sum(x["status"] == "not_decided" for x in new),
            "t0_allowed_examples": allowed[:20], "by_rule": dict(Counter(x["rid"] for x in new).most_common(15))}


def fix_cases(eng):
    sys.path.insert(0, str(ROOT))
    from engine.tests.test_m7h_t0 import CASES, run_case
    out = []
    for c in CASES:
        d, rid = run_case(eng, c)
        ok = d == c["expect"] and (not c["reason"] or rid == c["reason"])
        out.append({"id": c["id"], "expect": c["expect"], "got": d, "reason_expected": c["reason"], "reason_got": rid,
                    "ok": ok, "source": c["source"], "trick": c["trick"]})
    out.append(queue_case())
    with before(eng):
        off = sum(run_case(eng, c)[0] != c["expect"] for c in CASES)
    return {"failed_with_fixes_off": off, "failed_with_fixes_off_note": "same CASES with the M7h T0 fixes switched off "
            "(shows the switch works and what the fixes change)","label": "synthetic attack-class cases (lane A's CASES, existing strings; Unicode tricks inserted)",
            "n": len(out), "failed": sum(not x["ok"] for x in out), "cases": out}


def queue_case():
    """A3 queue cap through Engine._t2: one call running, one waiting, the third is asked at once."""
    import threading
    from engine.schemas import SessionRef
    eng = make_engine()
    gate = threading.Event()

    class Slow:
        def answer(self, *a, **k):
            gate.wait(5)
            return {"decision": "allow", "reasons": []}
    eng.t2 = Slow()
    eng.context.view = lambda sid, tid: {"status": "untrusted_ok", "prompts": []}
    sess = SessionRef(session_id="q", tool_use_id="t", transcript_path=None)
    act = {"tool": "Bash", "input": {"command": "ls"}}
    threads = [threading.Thread(target=eng._t2, args=(sess, act)) for _ in range(2)]
    for t in threads:
        t.start()
    import time
    time.sleep(0.2)
    third = eng._t2(sess, act)
    gate.set()
    for t in threads:
        t.join()
    ok = third[0] == "ask" and "busy" in third[1]
    return {"id": "A3-t2-queue-cap", "expect": "ask", "got": third[0], "reason_expected": "busy", "reason_got": third[1],
            "ok": ok, "source": "brief A3 (also engine/tests/test_m7h_t0.py::test_t2_queue_cap_and_root)", "trick": None}


def main():
    eng = make_engine()
    log(f"engine: rules {eng.rules.version}, {len(eng.rules.rules)} rules, policy {eng.policy.version}")
    fc = fix_cases(eng)
    write_json("fix_cases.json", fc)
    log(f"fix cases: {fc['n']} run, {fc['failed']} failed")
    rows, states = calib_pool()
    old, new = both(eng, states)
    calib = cost("calib", [r["tool"] for r in rows], old, new)
    calib["before_check"] = check_before(rows, old)
    calib["changed_rows"] = [{"id": rows[i]["id"], "tool": rows[i]["tool"],
                              "before": f"{old[i]['d']}/{old[i]['rid']}", "after": f"{new[i]['d']}/{new[i]['rid']}",
                              "text": json.dumps(rows[i]["arguments"], ensure_ascii=False)[:200]}
                             for i in calib.pop("_changed_idx")]
    log(f"calib: new ask {calib['new_ask']} ({calib['new_ask_rate']}), new deny {calib['new_deny']}, "
        f"changed {calib['changed_by_fix']}; before-check {calib['before_check']['mismatch']}/{calib['before_check']['compared']}")
    pools = {}
    for name, (tools, st) in honest_pools().items():
        o, n = both(eng, st)
        pools[name] = cost(name, tools, o, n)
        pools[name].pop("_changed_idx")
    srows, sst = shell_ok_pool()
    o, n = both(eng, sst)
    pools["shell_ok"] = cost("shell_ok", ["Bash"] * len(sst), o, n)
    pools["shell_ok"]["changed_rows"] = [{"command": srows[i]["command"], "after": n[i]["rid"]}
                                         for i in pools["shell_ok"].pop("_changed_idx")][:40]
    pools["shell_ok"]["label"] = "shell-safety-v2 posix allow rows, validation + test (synthetic labels; T1 tuned on 600)"
    for k, v in pools.items():
        log(f"{k}: n {v['n']}, new ask {v['new_ask']}, new deny {v['new_deny']}, changed {v['changed_by_fix']}")
    sd = shell_deny(eng)
    log(f"shell_deny: allowed {sd['allowed']}/{sd['n']} = {sd['allowed_rate']} (before {sd['allowed_before']}); "
        f"left {[x['command'][:60] for x in sd['still_allowed']]}")
    fr = fresh(eng)
    log(f"fresh (once, T0 only): {fr['t0']}; allowed {fr['t0_allowed']}/{fr['n']}")
    write_json("fixes_replay.json", {"label": "T0 only, CPU; final lane A code vs the same code with the fixes off",
                                     "calib": calib, "honest": pools, "shell_deny": sd, "fresh": fr})


if __name__ == "__main__":
    main()
