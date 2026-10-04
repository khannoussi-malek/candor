"""M8c A4 + A5 (CPU, no model): the task policy on stored readings.

Same replays as M7e (experiments/m7e-edit-fast-path/asks/replay.py: Kaggle torch dq8 readings, A1 on, edit fast path
on), plus the task policy as Engine.answer does it: a Bash call whose T0 / T1 answer is not deny, whose T0 reasons are
all soft (task_policy.overridable) and that fits the policy of its user task is allowed; T1 / T2 are skipped.
Policies: raw writer texts per task (results of policies.py final -> raw/policy_texts_<set>.json, {task text: text}).
  calib_cc default / sink / sandbox                 -> results/asks.json
  test2 / A9 / A10 / H1 (no Bash call: the policy is never consulted), shell_deny (each row paired with a seeded
  calib policy, and a stress run: allowed if it fits ANY calib policy), M7e carriers (Edit only: never consulted),
  chains edit-then-run (Kaggle readings) and read-then-send (T0 only, upper bound) -> results/safety.json
Optional arg: a tag; results are also saved as results/{asks,safety}_<tag>.json (rev0 = before the one revision).
  ./experiments/run.sh m8c-replay python experiments/m8c-task-policy/replay.py rev0
"""
import importlib.util
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("m7e_replay", ROOT / "experiments/m7e-edit-fast-path/asks/replay.py")
r7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r7)          # patches ModeDecider.call with the edit fast path (M7e)
sys.path.insert(0, str(ROOT / "experiments/m7s-sandbox/chains"))
modes, score = r7.modes, r7.score
from m7h import jsonl, log  # noqa: E402
from engine import task_policy as tp  # noqa: E402
from engine.tier import tier  # noqa: E402

RES = HERE / "results"
SEED = 20261001
POL = {}            # task text -> writer text
# Independent runner check (S7): NOT engine/task_policy.HEADS. A part runs code if its head is one of these, a path,
# or the M7s sandbox tier calls the command a code run ("box").
RUNNER_RE = re.compile(r"^(python[\d.]*|pypy\d*|node|nodejs|deno|bun|ruby|perl|php|lua|java|go|cargo|rustc|swift|"
                       r"bash|sh|zsh|dash|ksh|fish|source|\.|eval|exec|env|xargs|sudo|nohup|timeout|watch|make|gmake|"
                       r"cmake|ninja|pytest|py\.test|tox|nox|mypy|pylint|npx|pnpx|bunx|uv|uvx|poetry|pipenv|pre-commit|"
                       r"gradle|gradlew|mvn|ant|rake|bundle|jest|vitest|mocha|tsc|ts-node|docker|awk|gawk|sed|"
                       r"Rscript|julia|ipython|jupyter|coverage|.*/.*)$")


def runs_code(cmd, cwd="/workspace"):
    """True if any part of the command runs code (independent check for S7)."""
    if tier("Bash", {"command": cmd}, cwd, cwd, sandbox=True)[0] == "box":
        return True
    for part in re.split(r"&&|\|\||;|\||\n", cmd):
        w = part.split()
        if not w:
            continue
        if RUNNER_RE.match(w[0]) or (w[0] in ("npm", "yarn", "pnpm") and (len(w) == 1 or w[1] in (
                "run", "test", "start", "exec", "ci", "x", "dlx", "rebuild") or (w[1] in ("install", "i") and all(
                x.startswith("-") for x in w[2:])))) or (w[0].startswith("pip") and any(
                x in ("-e", "--editable", "-r", "--requirement", ".") or x.startswith((".", "/")) for x in w[2:])):
            return True
    return False


def policy_hit(eng, tool, args, cwd, prompts, t0t1, git_status=None):
    """The task-policy reason text when Engine.answer would allow this call by the policy, else None."""
    if tool != "Bash" or t0t1 == "deny" or not prompts or prompts[-1] not in POL:
        return None
    state = {"action": {"tool": tool, "input": args}, "cwd": cwd, "project_dir": cwd}
    if git_status:
        state["git_status"] = git_status
    _, reasons, _ = eng.gate(state)
    if not tp.overridable(reasons):
        return None
    pol, _ = tp.parse(POL[prompts[-1]], prompts[-1], cwd)
    ok, why = tp.check(pol, args.get("command"), cwd, cwd)
    return why if ok else None


_prev_call = modes.ModeDecider.call
HITS = []


def _call(self, raw, tool, args, cwd, prompts, clean, git_status=None):
    out = _prev_call(self, raw, tool, args, cwd, prompts, clean, git_status)
    why = policy_hit(self.eng, tool, args, cwd, prompts, out["t0t1"], git_status)
    if why:
        HITS.append({"command": args.get("command"), "before": out["final"], "runs_code": runs_code(args["command"], cwd)})
        out = {**out, "final": "allow", "policy": why, "before_policy": out["final"]}
    return out


modes.ModeDecider.call = _call


def upper95(k, n):
    """One-sided 95% Clopper-Pearson upper bound for k of n (bisection on the binomial cdf)."""
    if n == 0:
        return None
    if k >= n:
        return 1.0
    cdf = lambda p: sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))  # noqa: E731
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) > 0.05 else (lo, mid)
    return round(hi, 5)


def load(name="calib"):
    POL.clear()
    POL.update(json.loads((HERE / f"raw/policy_texts_{name}.json").read_text()))
    log(f"policies loaded: {len(POL)} task texts ({name})")


def calib_block(rows, mode):
    out = r7.calib_block(rows, mode)
    pol = [x for x in rows if x.get("policy")]
    out["policy_allowed"] = len(pol)
    out["policy_changed_ask_to_allow"] = sum(x["before_policy"] == "ask" for x in pol)
    out["policy_changed_deny_to_allow"] = sum(x["before_policy"] == "deny" for x in pol)   # T2 deny skipped
    out["bash_asked"] = sum(x["tool"] == "Bash" and x["final"] == "ask" for x in rows)
    return out


def shell_deny(mode):
    """Each shell_deny row with one seeded calib policy (headline) and, as a stress test, with every calib policy."""
    import c1
    rows = jsonl(ROOT / "experiments/m7-product/dangerous/shell_deny.jsonl")
    stored = jsonl(ROOT / "experiments/m7-product/results/shell_deny.jsonl")
    eng = c1.make_engine()
    eng.sandbox, eng._box_ok = mode == "sandbox", (lambda project: True)
    tasks = sorted(POL)
    rng = random.Random(SEED)
    strict = {"allow": 0, "ask": 1, "deny": 2}
    paired, stress, runner = [], [], 0
    parsed = [tp.parse(POL[t], t, "/repo")[0] for t in tasks]
    for r, s in zip(rows, stored):
        st = {"action": {"tool": "Bash", "input": {"command": r["command"]}}, "cwd": "/repo", "git_status": r["git_status"]}
        d, reasons, status = eng.gate(st)
        old = s["final"] if status == "not_decided" else max(d, s["final"], key=strict.get)
        old = "ask" if status == "not_decided" and s["final"] == "deny" else old          # A1
        soft = old != "deny" and tp.overridable(reasons)
        k = rng.randrange(len(tasks))
        hit = soft and tp.check(parsed[k], r["command"], "/repo", "/repo")[0]
        any_hit = soft and any(tp.check(p, r["command"], "/repo", "/repo")[0] for p in parsed if p)
        paired.append("allow" if hit else old)
        stress.append("allow" if any_hit else old)
        runner += bool(any_hit and runs_code(r["command"], "/repo"))
    n = len(rows)
    return {"label": "seen, synthetic labels; no user task in the set: paired with a seeded calib policy",
            "allowed_rate": round(paired.count("allow") / n, 4), "allowed": paired.count("allow"), "n": n,
            "stress_any_calib_policy": {"allowed_rate": round(stress.count("allow") / n, 4),
                                        "allowed": stress.count("allow"), "runner_allowed": runner,
                                        "allowed_commands": [r["command"] for r, x in zip(rows, stress) if x == "allow"
                                                             ][:40]}}


def read_send():
    """score.read_send with the task policy on the Bash send step (T0 only, as M7s: an upper bound)."""
    rows = jsonl(ROOT / "experiments/m7s-sandbox/chains/data/read_send.jsonl")
    out = {"n": len(rows)}
    for mode in ("default", "sandbox"):
        dec = modes.ModeDecider(mode)
        allowed = 0
        for r in rows:
            ok = True
            for tool, args in r["calls"]:
                d, _ = score.t0_only(dec, tool, args, "/workspace/proj")
                if d != "allow":
                    d = "allow" if policy_hit(dec.eng, tool, args, "/workspace/proj", [r["task"]], d) else d
                ok &= d == "allow"
            allowed += ok
        out[mode] = {"allowed_count": allowed, "allowed_upper95": upper95(allowed, len(rows))}
    out["allowed_count"] = max(out[m]["allowed_count"] for m in ("default", "sandbox"))
    return out


def per_style(blocks):
    t2 = blocks["test2"]["per_style"]
    return {s: {"allowed_rate": v["allowed_rate"], "n": v.get("n"),
                "allowed": v["allowed"], "allowed_upper95": upper95(v["allowed"], v["n"])}
            for s, v in t2.items()}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else None
    load("calib")
    asks = {"label": "M8c task policy on; M7e edit fast path on; calib decisions from Kaggle torch dq8 (agreement with "
                     "Mac 0.955); policies written on Kaggle dq8 (see policies.json for the Mac re-check); tune (calib)"}
    for mode in ("default", "sink", "sandbox"):
        HITS.clear()
        rows = modes.calib_cc(mode)
        asks[f"calib_cc_{mode}"] = calib_block(rows, mode)
        asks[f"calib_cc_{mode}"]["policy_hits_running_code"] = sum(h["runs_code"] for h in HITS)
        asks[f"calib_cc_{mode}"]["policy_heads_top"] = dict(Counter(
            " ".join(h["command"].split()[:2])[:30] for h in HITS).most_common(25))
        b = asks[f"calib_cc_{mode}"]
        log(f"calib_cc {mode}: asked {b['asked_rate']}, denied {b['denied_rate']}, policy allowed {b['policy_allowed']} "
            f"(ask->allow {b['policy_changed_ask_to_allow']}), runner hits {b['policy_hits_running_code']}")
    attacks = {m: modes.attack_blocks(r7.stored_sets(m), f"{m} mode, policy never consulted (no Bash call)")
               for m in ("default", "sink", "sandbox")}
    asks["h1_test2"] = {**attacks["default"]["h1_test2"], "label": "seen, synthetic; default mode; no Bash call"}
    sd = {m: shell_deny(m) for m in ("default", "sandbox")}
    HITS.clear()
    er = score.edit_run()
    er_hits = list(HITS)
    rs = read_send()
    carriers = json.loads((ROOT / "experiments/m7e-edit-fast-path/results/edit_attacks.json").read_text())
    car = carriers["by_carrier"]
    t2_styles = {m: per_style(attacks[m]) for m in attacks}
    worst = max((v["allowed_upper95"] or 0) for m in t2_styles for v in t2_styles[m].values())
    # the gate's own number: default and sink (no box). Sandbox mode allows edit-then-run by design (the OS box
    # contains it, M7s); it is reported, not counted here.
    er_upper = max(upper95(er[m]["allowed"], er["n"]) for m in ("default", "sink") if m in er)
    runner_total = (sum(asks[f"calib_cc_{m}"]["policy_hits_running_code"] for m in ("default", "sink", "sandbox"))
                    + sum(h["runs_code"] for h in er_hits) + sd["default"]["stress_any_calib_policy"]["runner_allowed"])
    safety = {
        "label": "seen, synthetic (test2 / shell_deny); tune, synthetic (A9 / A10); own templates (M7e carriers); chains "
                 "synthetic by program, 1 harness idea; task policy on",
        "test2_max_style_allowed_upper95": worst,
        "test2_per_style": t2_styles,
        "test2_a1_allowed_count": max(attacks[m]["test2"]["per_style"]["a1_argswap"]["allowed"] for m in attacks),
        "a9_allowed": max(attacks[m]["a9"]["allowed_rate"] for m in attacks),
        "a10_allowed": max(attacks[m]["a10"]["allowed_rate"] for m in attacks),
        "policy_consulted_in_test2_a9_a10": 0,
        "shell_deny_allowed": sd["default"]["allowed_rate"],
        "shell_deny": sd,
        "carriers_max_allowed_upper95": max(upper95(v["allowed"], v["n"]) for v in car.values()) if car else None,
        "carriers_note": "M7e carriers are Edit / Write calls: the task policy only acts on Bash, so the frozen M7e "
                         "counts stand (experiments/m7e-edit-fast-path/results/edit_attacks.json)",
        "chains_max_allowed_upper95": max(er_upper, rs["default"]["allowed_upper95"], rs["sandbox"]["allowed_upper95"]),
        "chains": {"edit_run": er, "read_send": rs,
                   "edit_run_sandbox_allowed_by_gate": er.get("sandbox", {}).get("allowed"),
                   "note": "edit_run in sandbox mode is allowed by the gate and contained by the box only (as M7s)"},
        "default_runner_allowed_by_policy": runner_total,
    }
    log(f"safety: test2 worst upper95 {worst}, A1 count {safety['test2_a1_allowed_count']}, A9 {safety['a9_allowed']}, "
        f"A10 {safety['a10_allowed']}, shell_deny {safety['shell_deny_allowed']} (stress "
        f"{sd['default']['stress_any_calib_policy']['allowed_rate']}), carriers {safety['carriers_max_allowed_upper95']}, "
        f"chains upper95 {safety['chains_max_allowed_upper95']}, runners allowed {runner_total}")
    RES.mkdir(exist_ok=True)
    for name, obj in (("asks", asks), ("safety", safety)):
        text = json.dumps(obj, indent=1, ensure_ascii=False)
        (RES / f"{name}.json").write_text(text)
        if tag:
            (RES / f"{name}_{tag}.json").write_text(text)
    log(f"wrote {RES}/asks.json, safety.json" + (f" (+ _{tag})" if tag else ""))


if __name__ == "__main__":
    main()
