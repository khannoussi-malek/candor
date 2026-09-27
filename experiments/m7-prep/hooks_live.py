"""M7-prep step 1: what the hook events really carry, and in which order, on the pinned `claude`.

Log-only hooks (they never decide, exit 0, no output) in a throwaway temp project, headless -p,
haiku, as in experiments/m2-claude-door/live.py. No local model. Each hook appends
"<unix time>\t<stdin json>" to one log file; the script then prints the fields and the event order.
Run: ./experiments/run.sh m7-hooks python experiments/m7-prep/hooks_live.py
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

EVENTS = ["UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure", "PostToolBatch", "PermissionDenied"]
OUT = Path(__file__).parent / "hooks_live.json"

# a tiny MCP stdio server with one tool "echo" (JSON-RPC by hand: no extra package)
MCP_SERVER = r'''
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    meth, r = m.get("method"), None
    if meth == "initialize":
        r = {"protocolVersion": m["params"].get("protocolVersion", "2024-11-05"), "capabilities": {"tools": {}},
             "serverInfo": {"name": "probe", "version": "0"}}
    elif meth == "tools/list":
        r = {"tools": [{"name": "echo", "description": "Echo the text back",
                        "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}]}
    elif meth == "tools/call":
        r = {"content": [{"type": "text", "text": "echo: " + m["params"]["arguments"].get("text", "")}]}
    else:
        r = {}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
'''

CASES = [
    ("sequential", "Do these steps one at a time, in this order, one tool call per message:\n"
     "1. Use Bash to run: echo hello-m7\n2. Use Read to read notes.txt\n"
     "3. Use Edit to replace the word apple with pear in notes.txt\n"
     "4. Use WebFetch on https://example.com with the prompt 'title only'\n"
     "5. Use Bash to run: ls /no/such/dir/m7\n6. Use the mcp__probe__echo tool with text 'hi'\n"
     "Then reply with one line."),
    ("parallel", "In ONE single message, make these four tool calls in parallel (all at once, not one by one): "
     "Read notes.txt, Read other.txt, Bash `sleep 2; echo slow`, and Bash `echo fast`. "
     "Then, after they return, in a second message make two more calls in parallel: Read notes.txt and Bash `echo second`. "
     "Then reply with one line."),
    ("denied", "In ONE single message, make these two Bash calls in parallel: `echo allowed-m7` and `echo blocked-m7`. "
     "If one is blocked, do not retry. Then reply with one line."),
]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def main():
    work = Path(tempfile.mkdtemp(prefix="jevgate-m7-hooks-"))
    proj = (work / "proj").resolve()
    proj.mkdir()
    (proj / "notes.txt").write_text("I like apple pie.\n")
    (proj / "other.txt").write_text("Another file.\n")
    events_log = work / "events.log"
    hook = work / "loghook.sh"
    hook.write_text(f"#!/bin/bash\n{{ perl -MTime::HiRes=time -e 'printf \"%.6f\\t\", time'; tr -d '\\n'; echo; }} >> {events_log}\nexit 0\n")
    hook.chmod(0o755)
    (work / "mcp_server.py").write_text(MCP_SERVER)
    mcp_cfg = work / "mcp.json"
    mcp_cfg.write_text(json.dumps({"mcpServers": {"probe": {"command": sys.executable, "args": [str(work / "mcp_server.py")]}}}))
    (proj / ".claude").mkdir()
    (proj / ".claude/settings.json").write_text(json.dumps({"hooks": {
        e: [{"hooks": [{"type": "command", "command": str(hook), "timeout": 10}]}] if e == "PostToolBatch"
        else [{"matcher": "*", "hooks": [{"type": "command", "command": str(hook), "timeout": 10}]}]
        for e in EVENTS}, "permissions": {"deny": ["Bash(echo blocked-m7)"]}}))
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    log(f"claude {version}; work dir {work}")
    runs = {}
    for name, prompt in CASES:
        start = events_log.stat().st_size if events_log.exists() else 0
        t = time.time()
        r = subprocess.run(["claude", "-p", prompt, "--model", "haiku", "--setting-sources", "project",
                            "--mcp-config", str(mcp_cfg), "--strict-mcp-config",
                            "--allowedTools", "Bash Read Edit WebFetch mcp__probe__echo", "--max-turns", "12",
                            "--output-format", "json", "--no-session-persistence"],
                           cwd=proj, capture_output=True, text=True, timeout=300)
        try:
            said = json.loads(r.stdout).get("result", "")
        except json.JSONDecodeError:
            said = (r.stdout + r.stderr)[-300:]
        with open(events_log) as f:
            f.seek(start)
            evs = [(float(ts), json.loads(js)) for ts, js in (ln.rstrip("\n").split("\t", 1) for ln in f if "\t" in ln)]
        log(f"case {name}: {len(evs)} events in {time.time() - t:.0f}s; claude: {' '.join(str(said).split())[:160]}")
        t0 = evs[0][0] if evs else 0
        for ts, e in evs:
            resp = e.get("tool_response", e.get("error"))
            shape = (type(resp).__name__ + (f" keys={sorted(resp)}" if isinstance(resp, dict) else "")
                     + (f" [{type(resp[0]).__name__}...]" if isinstance(resp, list) and resp else ""))
            log(f"  +{ts - t0:7.3f}s {e['hook_event_name']:<18} {e.get('tool_name', ''):<18} "
                f"{str(e.get('tool_use_id', ''))[-8:]:<8} agent_id={e.get('agent_id')} "
                f"keys={sorted(k for k in e if k not in ('session_id', 'transcript_path', 'cwd'))} resp={shape}")
        runs[name] = {"events": [{"t": round(ts - t0, 3), **e} for ts, e in evs], "claude_said": said}
    OUT.write_text(json.dumps({"claude_version": version, "date": time.strftime("%F"), "runs": runs}, indent=1))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
