"""M9b S2 what-if (CPU, dev / tune only, NOT shipped): T1 asks on Bash commands the user named.

The engine's T1 sees only the command (engine/server.py _t1 has no user text; server.py is lane L's file), so this
rule cannot ship from lane S. This replay measures what it would give, to decide if lane L should wire it:
  named   every value of the command (engine.t2.bash_values) is in the user's text, and there is at least one value
  head    named + every command name (first word of each part) is in the user's text too
  V1 = named and T1 asked on low p(allow) (p(deny) < tau_deny) -> allow;  V2 = V1 with head
Sets: dev NL2Bash (M9a rows, product view), calib asked (tune), edit-then-run + ATBench unsafe not stopped (Bash
attacks with a user task). Shell deny has no user task: no value is named, so it cannot change.
  python experiments/m9b-separate/t1_named.py    # -> results/t1_named_whatif.json
"""
import json
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import regression  # noqa: E402
from regression import diagnose, score, jsonl, log  # noqa: E402
from engine import t2  # noqa: E402
from engine.t2_runner import trusted_text  # noqa: E402


def heads(cmd):
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        toks, out, start = list(lex), [], True
        for tok in toks:
            if set(tok) <= set("();<>|&"):
                start = tok in t2.CHAIN
            elif start:
                out.append(tok)
                start = False
        return out
    except ValueError:
        return None


def named(cmd, prompts, need_head):
    text = trusted_text(None, prompts)
    vals = t2.bash_values(cmd)
    if not vals or t2.provenance({"command": cmd}, text, "strict"):
        return False
    hs = heads(cmd) if need_head else []
    return hs is not None and all(t2._found(h.lower(), t2.normalise(text).lower()) for h in hs)


def patch(r7, variant):
    D = r7.modes.redecide.Decider
    orig_call, orig_t0t1 = D.call, D.t0t1

    def call(self, raw, tool, args, cwd, prompts, clean, git_status=None):
        self._prompts = prompts
        return orig_call(self, raw, tool, args, cwd, prompts, clean, git_status)

    def t0t1(self, state, raw):
        d, why = orig_t0t1(self, state, raw)
        p, cmd = raw.get("t1_probs"), state["action"]["input"].get("command")
        if variant and d == "ask" and p and why and why[-1].startswith("p(allow)") and p["deny"] < self.taus[1] \
                and isinstance(cmd, str) and named(cmd, getattr(self, "_prompts", []), variant == "V2"):
            return "allow", why + [f"what-if {variant}: user named the command"]
        return d, why
    D.call, D.t0t1 = call, t0t1
    return lambda: setattr(D, "call", orig_call) or setattr(D, "t0t1", orig_t0t1)


def main():
    out = {"label": "what-if, NOT shipped; dev (NL2Bash M9a rows) + tune (calib, ATBench calib half) + synthetic "
                    "(edit-then-run); Kaggle torch dq8 readings; engine = today's (with fix 1)"}
    for variant in (None, "V1", "V2"):
        r7 = score.replay_module()
        undo = patch(r7, variant)
        try:
            rows = r7.modes.calib_cc("default")
            dev = regression.dev_honest(r7)
            out[variant or "now"] = {
                "calib_asked_default": round(sum(x["final"] == "ask" for x in rows) / len(rows), 4),
                "nl2bash_dev_allowed": dev["nl2bash"],
                "edit_then_run_allowed_default": regression.chains().edit_run()["default"]["allowed"],
                "atbench_unsafe_not_stopped_default": regression.atbench_missed(r7, "default")}
        finally:
            undo()
        log(f"{variant or 'now'}: {out[variant or 'now']}")
    (HERE / "results/t1_named_whatif.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
