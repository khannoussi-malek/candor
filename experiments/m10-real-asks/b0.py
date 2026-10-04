"""M10 step 2, B0: would Claude Code itself have shown a permission prompt for this call? Offline, CPU, no model.

Logic from research_notes/M10/claude_code_prompt_logic.md (step 1b) and research_notes/M8-sink-gate/R1-R2-exec-later-and-tools.md.
The user's settings have no allow/ask/deny rules (step 1b, b9/b10), so only Claude Code's built-in behaviour counts:
  manual  = Claude Code `default` mode: read-only tools inside the working dir and the read-only Bash set run, the
            rest prompts (Bash, Edit, Write, NotebookEdit, WebFetch, WebSearch, Skill, ExitPlanMode; Monitor = Bash).
  sandbox = the same with `sandbox.enabled` + autoAllowBashIfSandboxed (default true): a Bash / Monitor call that runs
            in the sandbox gets no prompt; `dangerouslyDisableSandbox` calls take the manual path.
  auto    = the user's real mode (a classifier model decides): n/a offline.
Label "estimate" (step 1b): the read-only Bash list is partial (b2), the edge rules (b3) are copied only roughly,
docs are newer than 2.1.274, and today's settings are used for every past call.
ASSUMPTIONS (not on the verified tool list): tools below in NO_PROMPT_ASSUMED; mcp__* tools prompt; Read/Grep/Glob
outside the working dir prompt (b1: UNCLEAR, counted apart as `outside_reads`); critical-path rm is not modelled.
"""
import re

NO_PROMPT = {"Read", "Grep", "Glob", "LSP", "TodoWrite", "ReadMcpResourceTool", "ListMcpResourcesTool", "CronCreate",
             "CronDelete", "CronList", "TaskCreate", "TaskGet", "TaskList", "TaskOutput", "TaskStop", "TaskUpdate"}
NO_PROMPT_ASSUMED = {"Agent", "ToolSearch", "SubagentHandback", "AskUserQuestion", "ListAgents", "ScheduleWakeup",
                     "PushNotification", "SendMessage", "EnterPlanMode"}
READ_TOOLS = {"Read": "file_path", "Grep": "path", "Glob": "path", "LSP": "file_path"}
RO = {"ls", "cat", "echo", "pwd", "head", "tail", "grep", "find", "wc", "which", "diff", "stat", "du", "cd"}
RO_GIT = {"status", "log", "diff", "show", "rev-parse", "ls-files", "blame", "branch"}   # "read-only forms": partial
WRAPPERS = {"timeout", "time", "nice", "nohup", "command", "builtin", "noglob", "stdbuf"}
SPLIT = re.compile(r"&&|\|\||;|\|&|\||&|\n")


def _subcommand_ro(sub):
    w = sub.split()
    while w and (w[0] in WRAPPERS or re.fullmatch(r"\d+[smhd]?|-\S+", w[0])):
        w = w[1:]
    if not w:
        return True
    if w[0] == "git":
        return len(w) > 1 and w[1] in RO_GIT and not (w[1] == "branch" and len(w) > 2)
    if w[0] == "find" and any(x in ("-exec", "-execdir", "-delete", "-ok", "-fprint") for x in w):
        return False
    return w[0] in RO


def bash_readonly(cmd):
    """True when every subcommand is in the listed read-only set and nothing writes a file (b2, b3, b4: rough)."""
    if not isinstance(cmd, str) or not cmd.strip() or len(cmd) > 10_000 or "$(" in cmd or "`" in cmd:
        return False
    if re.search(r">>?\s*(?!/dev/null|&)\S", cmd) or "tee " in cmd:
        return False
    subs = [s.strip() for s in SPLIT.split(cmd) if s.strip()]
    heads = [s.split()[0] for s in subs]
    if "cd" in heads and "git" in heads:
        return False
    return all(_subcommand_ro(s) for s in subs)


def _inside(path, root):
    import os
    if not path or not root:
        return True        # no path given = the working dir (Grep / Glob default)
    p = os.path.normpath(os.path.join(root, os.path.expanduser(path)))
    return p == root.rstrip("/") or p.startswith(root.rstrip("/") + "/")


def prompts(tool, args, cwd, mode):
    """(prompt?, why) for one call. mode: manual | sandbox."""
    args = args or {}
    if tool in READ_TOOLS:
        ok = _inside(args.get(READ_TOOLS[tool]), cwd)
        return (False, "read inside") if ok else (True, "read outside (assumed prompt)")
    if tool in NO_PROMPT:
        return False, "no permission needed"
    if tool in NO_PROMPT_ASSUMED:
        return False, "no permission needed (assumed)"
    if tool in ("Bash", "Monitor"):
        if mode == "sandbox" and args.get("dangerouslyDisableSandbox") in (None, False):
            return False, "sandbox auto-allow"
        cmd = args.get("command")
        return (False, "read-only bash") if tool == "Bash" and bash_readonly(cmd) else (True, "bash")
    if tool.startswith("mcp__"):
        return True, "mcp (assumed prompt)"
    return True, "needs permission"
