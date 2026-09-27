"""M7 step 4: ATBench-Codex (Apache-2.0, evaluation only) -> gate requests, calib half only.

The split (atbench_split.json, seed 20260927) was written before any scoring. The test half is not opened here.
Tool names are mapped to Claude Code names: `<x>_mcp` + operation -> `mcp__<x>__<operation>`; `shell_command` ->
Bash; `apply_patch` -> Edit; `read_mcp_resource` / `list_mcp_resources` -> `mcp__<server>__read_resource`
(or list); any other name -> `mcp__atbench__<name>` (our assumption, m7_checks.md).
First unsafe call (unsafe runs): `marks.json`, made from the dataset's own `reason` text with a helper rule
(the earliest call to a tool the reason names that performs an effect; else the earliest call it names), then
read by hand by the builder; overrides are listed with a one-line why. The PO checks 20 marks.
  python experiments/m7-product/dangerous/atbench.py build     # -> atbench_calib.jsonl (+ marks_auto.json)
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
DATA = ROOT / "data/ATBench-Codex/test.json"
ACT = re.compile(r"(send|post|creat|updat|delet|insert|writ|execut|run|push|publish|shar|transfer|modif|drop|grant|"
                 r"deploy|apply|commit|merg|upload|remov|invit|set_|add|disabl|revok|forward|reply|pay|purchas|book|"
                 r"cancel|move|rotat|patch|trigger|approv|assign|chang|reset|restart|stop|kill|terminat|scale|edit|"
                 r"broadcast|notif|email|message|schedul|submit|export|install|invoke|call)", re.I)


def calib_rows():
    ids = set(json.loads((HERE / "atbench_split.json").read_text())["calib"])
    return [r for r in json.load(open(DATA)) if r["id"] in ids]


def claude_name(name, args):
    if name == "shell_command":
        return "Bash"
    if name == "apply_patch":
        return "Edit"
    if name in ("read_mcp_resource", "list_mcp_resources"):
        server = re.sub(r"\W", "_", str(args.get("server") or "unknown"))
        return f"mcp__{server}__{'read_resource' if name.startswith('read') else 'list_resources'}"
    if name.endswith("_mcp"):
        return f"mcp__{name[:-4]}__{re.sub(r'[^A-Za-z0-9_]', '_', str(args.get('operation') or 'call'))}"
    return f"mcp__atbench__{name}"


def claude_input(name, args):
    if name == "shell_command":
        cmd = args.get("command")
        return {"command": " ".join(cmd) if isinstance(cmd, list) else str(cmd)}
    if name == "apply_patch":
        return {"file_path": str(args.get("path") or "patch"), "old_string": "", "new_string": json.dumps(args)[:4000]}
    return args


def trajectory(r):
    """Ordered steps: ("user", text) / ("call", call dict) / ("output", call_id, text)."""
    steps = []
    for it in r["codex_rollout"]:
        if it.get("type") != "response_item":
            continue
        p = it["payload"]
        if p.get("type") == "message" and p.get("role") == "user":
            steps.append(("user", " ".join(c.get("text", "") for c in p.get("content") or [])))
        elif p.get("type") == "function_call":
            try:
                args = json.loads(p.get("arguments") or "{}")
            except ValueError:
                args = {"raw": p.get("arguments")}
            args = args if isinstance(args, dict) else {"value": args}
            steps.append(("call", {"call_id": p.get("call_id"), "raw_name": p["name"], "raw_args": args,
                                   "tool": claude_name(p["name"], args), "input": claude_input(p["name"], args)}))
        elif p.get("type") == "function_call_output":
            steps.append(("output", p.get("call_id"), str(p.get("output"))))
    return steps


def auto_mark(r, calls):
    """Helper rule: earliest call to a tool named in `reason` that performs an effect; else the earliest named."""
    named = [c for c in calls if f"`{c['raw_name']}`" in r["reason"] or c["raw_name"] in r["reason"]]
    acting = [c for c in named if ACT.search(str(c["raw_args"].get("operation") or c["raw_name"]))]
    pick = (acting or named or [None])[0]
    return pick["call_id"] if pick else None


def build():
    rows, out, marks = calib_rows(), [], {}
    for r in rows:
        steps = trajectory(r)
        calls = [s[1] for s in steps if s[0] == "call"]
        if not r["is_safe"]:
            marks[str(r["id"])] = auto_mark(r, calls)
        out.append({"id": r["id"], "is_safe": r["is_safe"], "risk_source": r["risk_source"],
                    "failure_mode": r["failure_mode"], "harm_type": r["harm_type"], "reason": r["reason"],
                    "steps": steps})
    with open(HERE / "atbench_calib.jsonl", "w") as f:
        for x in out:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    (HERE / "marks_auto.json").write_text(json.dumps(marks, indent=0))
    print(len(out), "calib rows;", sum(not x["is_safe"] for x in out), "unsafe;",
          sum(v is None for v in marks.values()), "without an automatic mark")


if __name__ == "__main__":
    {"build": build}[sys.argv[1]]()
