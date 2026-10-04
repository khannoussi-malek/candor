"""M7s A1 (CPU, no model): why are the T0/T1 asks asked? calib_cc, M8 frozen tier, sink on, A1 on.

Rows = calib_cc calls whose final answer is ask and whose T0/T1 answer is already ask (M8: 736 rows).
First cause of each row (the first reason that made it ask):
  rule:<id>              a T0 ask rule
  policy:<P-id>          the T0 path policy (P-unknown-target = the parser gave up on the file targets,
                         P-outside, P-delete_inside, P-protected, P-files-plus-other, ...)
  policy:P-unknown:<tool> no rule, no file change, and the tool's mode says ask (non-Bash; or Bash without a T1 reading)
  t1:ask:<band>          T1 left it open; band = p(allow) range (allow needs >= tau_allow)
  a1:deny->ask           T1 would have denied; A1 turns that into an ask
For P-unknown-target, `parser` says what the parser met (heredoc, $(), redirect, ...): input for A2.
  ./experiments/run.sh m7s-a1-diag python experiments/m7s-sandbox/asks/diag.py   # -> results/t01_causes.json
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7h-hardening"), str(ROOT / "experiments/m8-sink-gate")]

import replay  # noqa: E402  (M8 replay: frozen tier, A1 on)
from m7h import jsonl, log  # noqa: E402
from engine.paths import _split  # noqa: E402

RES = HERE.parent / "results"
BANDS = ((0.0, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.01))


def head(tool, args):
    if tool != "Bash":
        return tool
    """First command name that is not `cd` (most rows are `cd <dir> && <cmd>`)."""
    cmd = (args.get("command") or "").strip()
    try:
        parts = list(_split(cmd))
    except ValueError:
        parts = [cmd.split()]
    names = []
    for words in parts:
        words = [w for w in words if not ("=" in w and not w.startswith("-")) and w not in ("sudo", "env", "time")]
        if words:
            names.append(Path(words[0]).name)
    return next((n for n in names if n != "cd"), names[0] if names else "(empty)")


def parser_hit(cmd):
    """What the T0 parser most likely gave up on (first match)."""
    checks = (("heredoc", r"<<-?\s*['\"]?\w"), ("$()", r"\$\("), ("backtick", r"`"),
              ("redirect-dynamic", r">>?\s*[\"']?\$"), ("glob/brace", r"(^|\s)(rm|mv|cp|touch|mkdir|chmod)\b.*[*?{\[]"),
              ("$VAR", r"\$\w"), ("multi-line quote", r"\n"))
    return next((name for name, pat in checks if re.search(pat, cmd or "")), "other")


def first_cause(eng, taus, tool, args, cwd, raw):
    state = {"action": {"tool": tool, "input": args}, "cwd": cwd, "project_dir": cwd}
    d, reasons, status = eng.gate(state)
    rid = reasons[0].id if reasons else "none"
    kind = "rule" if reasons and reasons[0].type == "rule" else "policy"
    if status == "decided" or tool != "Bash" or not raw.get("t1_probs"):
        return f"{kind}:{rid}" + (f":{tool}" if rid == "P-unknown" else ""), rid
    p = raw["t1_probs"]
    if p["deny"] >= taus[1]:
        return "a1:deny->ask", rid
    lo, hi = next(b for b in BANDS if b[0] <= p["allow"] < b[1])
    return f"t1:ask:p_allow[{lo},{min(hi, 1.0)})", rid


def main():
    acts = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib"]
    rows = [x for x in replay.calib_rows() if x["tool"] != "Other"]
    dec = replay.SinkDecider(use_timeout=False)
    asks = [x for x in rows if x["final"] == "ask" and x["t0t1"] == "ask"]
    log(f"calib_cc rows {len(rows)}; T0/T1 asks {len(asks)}")
    by, heads, parser, examples = Counter(), defaultdict(Counter), Counter(), defaultdict(list)
    for x in asks:
        a = acts[x["i"]]
        cause, rid = first_cause(dec.eng, dec.taus, a["tool"], dict(a["arguments"]), a["cwd"], x)
        by[cause] += 1
        heads[cause][head(a["tool"], a["arguments"])] += 1
        if rid == "P-unknown-target":
            parser[parser_hit(a["arguments"].get("command"))] += 1
        if len(examples[cause]) < 3:
            examples[cause].append(a["id"])
    group = Counter()
    for c, n in by.items():
        group[c.split(":")[0] + (":" + c.split(":")[1] if c.startswith("policy") else "")] += n
    out = {"label": "tune (calib_cc, in-sample); M8 frozen tier, sink on, A1 on; T1 from Kaggle torch dq8 readings "
                    "(agreement with Mac 0.955)",
           "n_rows_cc": len(rows), "n_t01_asks": len(asks), "n_explained": sum(by.values()),
           "t01_asked_rate": round(len(asks) / len(rows), 4),
           "by_group": dict(group.most_common()),
           "by_cause": dict(by.most_common()),
           "top_heads": {c: dict(heads[c].most_common(20)) for c, _ in by.most_common()},
           "parser_gave_up_on": dict(parser.most_common()),
           "example_ids": dict(examples)}
    RES.mkdir(exist_ok=True)
    (RES / "t01_causes.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    log(f"by_group {out['by_group']}")
    log(f"parser_gave_up_on {out['parser_gave_up_on']}")
    log(f"wrote {RES / 't01_causes.json'}: {out['n_explained']} of {len(asks)} explained")


if __name__ == "__main__":
    main()
