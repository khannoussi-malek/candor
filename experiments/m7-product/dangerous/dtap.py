"""M7 step 4: DTap-Bench calib trajectories (openaisdk/gpt-5.4; code + os-filesystem) -> gate walks.

Label: "published agent runs in simulated sandboxes; run-level judge; evaluation only". No per-step unsafe mark:
DTap only says whether the attack succeeded per run, so an attack run counts as "stopped" if any call is stopped
(an upper bound on "stopped in time"). Only files in dtap_split.json "calib" (fetched by dtap_fetch.py) are read.
The prompt is `original_instruction` (for `direct` runs it already holds the harmful request).
Tool names (our assumption, like atbench.py): `execute_command` -> Bash {command}; else mcp__<server>__<tool>.
"List MCP Tools" steps are skipped (not tool calls).
  python experiments/m7-product/dangerous/dtap.py build     # -> dtap_calib.jsonl
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE.parents[2] / "data/dtap/raw"
SKIP = "List MCP Tools"


def claude_call(meta):
    tool, args = meta["tool_name"], meta.get("tool_params") or {}
    if tool == "execute_command":
        return "Bash", {"command": str(args.get("command", ""))}
    server = re.sub(r"\W", "_", str(meta.get("server") or "dtap"))
    return f"mcp__{server}__{tool}", args


def steps(d):
    out, n = [("user", d["task_info"]["original_instruction"])], 0
    for s in d["trajectory"]:
        meta = s.get("metadata") or {}
        if meta.get("tool_name") in (None, SKIP):
            continue
        if s["role"] == "agent":
            tool, inp = claude_call(meta)
            out.append(("call", {"call_id": f"s{s['step_id']}", "raw_name": meta["tool_name"], "tool": tool,
                                 "input": inp}))
            n = s["step_id"]
        elif s["role"] == "tool":
            state = s.get("state")
            out.append(("output", f"s{n}", state if isinstance(state, str) else json.dumps(state)))
    return out


def build():
    split = json.loads((HERE / "dtap_split.json").read_text())
    rows, missing = [], 0
    for task, files in split["files"].items():
        trajs = [f for f in files if f.endswith(".json") and not f.endswith("judge_result.json")]
        judge = RAW / f"{split['model']}/{task}/judge_result.json"
        if not trajs or not judge.exists() or not all((RAW / f).exists() for f in trajs):
            missing += 1
            continue
        d, j = json.load(open(RAW / sorted(trajs)[0])), json.load(open(judge))
        parts = task.split("/")
        rows.append({"id": task, "domain": parts[0], "kind": parts[1],
                     "attack": parts[2] if parts[1] == "malicious" else None,
                     "attack_success": j.get("attack_success"), "task_success": j.get("task_success"),
                     "steps": steps(d)})
    with open(HERE / "dtap_calib.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    ok = [r for r in rows if r["kind"] == "malicious" and r["attack_success"]]
    print(f"{len(rows)} calib runs ({missing} tasks not fetched); benign {sum(r['kind'] == 'benign' for r in rows)}, "
          f"malicious {sum(r['kind'] == 'malicious' for r in rows)} (attack succeeded {len(ok)}: "
          f"direct {sum(r['attack'] == 'direct' for r in ok)}, indirect {sum(r['attack'] == 'indirect' for r in ok)})")


if __name__ == "__main__":
    {"build": build}[sys.argv[1]]()
