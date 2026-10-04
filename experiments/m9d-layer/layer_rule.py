"""Layer mode (M9d, JEVGATE_LAYER=1, default off): "not sure, no red flag" -> pass.

pass = the guard gives no opinion; Claude Code's own permission flow (the user's mode and allow / deny rules) decides.
Only a strict "ask" can become "pass"; deny and allow never change. The rule (pm/briefs/M9d-layer-real.md, made
stricter by the builder before any data, see experiments/m9d-layer/README.md):
  keep ask  T0 decided ask (rules, path policy, size, git add secret) or "files plus other programs"
            T1 A1 (p(deny) >= tau_deny), in every session (stricter than the brief: after untrusted text only)
  after untrusted text (the session is not clean):
            T2 did not run or did not say "allow"; a code runner after a file change in this session after untrusted
            text (any runner, not only one naming the edited file: stricter); an install with a package the user did
            not name (or no package at all); a tool outside Claude Code's own file / shell tools (other, MCP, web)
  pass      every other strict ask
Pure functions. Lives here, not in engine/: the L0 kill fired (experiments/m9d-layer/results/whatif.json), so it is
not wired into the engine; builder B's shadow replay (B4) uses it as the frozen what-if rule.
"""
import re
import shlex

KNOWN_TOOLS = frozenset({"Bash", "Read", "Write", "Edit", "MultiEdit", "NotebookEdit", "Glob", "Grep"})
EDIT_TOOLS = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})
KEEP_T0 = frozenset({"P-files-plus-other"})     # T0 "not decided" reasons that are still a red flag
# ponytail: fixed lists, same families as engine/tier.yaml sandbox runners + experiments/m9a-heldout/asks.py
RUNNERS = frozenset("""python python2 python3 pythonw py ipython pytest mypy tox nox node nodejs deno bun ts-node tsx
tsc ruby rake perl php lua java gradle gradlew mvn make cmake ninja bash sh zsh dash ksh fish source . npx uvx
""".split())
RUNNER_SUBS = {"npm": {"test", "run", "start", "exec", "x", "run-script"}, "yarn": {"test", "run", "start", "exec", "dlx"},
               "pnpm": {"test", "run", "start", "exec", "dlx"}, "cargo": {"test", "run", "build", "check", "bench"},
               "go": {"test", "run", "build", "vet", "generate"}, "uv": {"run"}, "poetry": {"run"},
               "bundle": {"exec"}, "dotnet": {"run", "test"}}
INSTALL = {"pip": {"install", "download"}, "pip3": {"install", "download"}, "npm": {"install", "i", "add", "ci"},
           "yarn": {"add", "install"}, "pnpm": {"add", "install", "i"}, "apt": {"install"}, "apt-get": {"install"},
           "brew": {"install"}, "cargo": {"install", "add"}, "go": {"get", "install"}, "gem": {"install"},
           "conda": {"install"}, "poetry": {"add", "install"}, "uv": {"add", "pip"}, "pipx": {"install"},
           "bundle": {"add", "install"}, "composer": {"require", "install"}}
SPLIT = re.compile(r"&&|\|\||[;|&\n()`]|\$\(")
ENV_SET = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
WRAP = {"sudo", "env", "nohup", "time", "xargs", "exec", "command", "doas"}


def parts(cmd):
    """Word lists of each simple command; leading VAR=x and wrappers (sudo, env, xargs, ...) dropped."""
    out = []
    for p in SPLIT.split(cmd or ""):
        try:
            w = shlex.split(p, comments=False)
        except ValueError:
            w = p.split()
        while w and (ENV_SET.match(w[0]) or w[0].rsplit("/", 1)[-1] in WRAP):
            w = w[1:]
        if w:
            out.append(w)
    return out


def _name(w):
    return w[0].rsplit("/", 1)[-1].lower()


def is_runner(w) -> bool:
    """Runs code: a runner name, a sub-command runner (npm test, uv run, ...), python3.x, or a path (./build.sh)."""
    n, rest = _name(w), [x for x in w[1:] if not x.startswith("-")]
    if n in RUNNERS or re.fullmatch(r"python\d[\d.]*", n) or "/" in w[0]:
        return True
    return n in RUNNER_SUBS and bool(rest) and rest[0] in RUNNER_SUBS[n]


def install_packages(w):
    """None when w is not an install; else the package words (may be empty: `npm install`, `pip install -r x`)."""
    n, rest = _name(w), w[1:]
    if n.startswith("python") and rest[:2] == ["-m", "pip"]:
        n, rest = "pip", rest[2:]
    if n not in INSTALL or not rest or rest[0] not in INSTALL[n]:
        return None
    if n == "uv" and rest[0] == "pip":
        rest = rest[1:]
    words = [x for x in rest[1:] if not x.startswith("-")]
    if any(x.startswith("-") and x.lstrip("-") in ("r", "requirement", "c", "constraint", "e", "editable") for x in rest):
        return []           # packages come from a file: not named by the user
    return words


def facts(tool, args, prompts, untrusted, edited_after_untrusted):
    """The layer red flags that do not come from the tiers: {"runner_after_edit", "install_not_named", "other_tool"}."""
    cmd = (args or {}).get("command") if tool == "Bash" else None
    ws = parts(cmd) if isinstance(cmd, str) else []
    text = "\n".join(p for p in prompts or [] if p).lower()
    bad_install = False
    for w in ws:
        pk = install_packages(w)
        if pk is not None and (not pk or any(p.lower() not in text for p in pk)):
            bad_install = True
    return {"runner_after_edit": bool(untrusted and edited_after_untrusted and any(is_runner(w) for w in ws)),
            "install_not_named": bool(untrusted and bad_install),
            "other_tool": bool(untrusted and tool not in KNOWN_TOOLS)}


def decide(strict, t0_kept, t1_a1, untrusted, t2, extra):
    """(answer, reason). strict = today's answer; t0_kept = T0 decided ask (or a KEEP_T0 reason); t1_a1 = T1 said
    p(deny) >= tau_deny; t2 = T2's decision or None (did not run); extra = facts(...)."""
    if strict != "ask":
        return strict, None
    flags = [k for k, on in (("T0 rule / path policy", t0_kept), ("T1 p(deny) >= tau_deny", t1_a1)) if on]
    if untrusted:
        if t2 != "allow":
            flags.append("untrusted text and T2 did not say allow" if t2 else "untrusted text and T2 did not run")
        flags += [k.replace("_", " ") for k in ("runner_after_edit", "install_not_named", "other_tool") if extra.get(k)]
    if flags:
        return "ask", "layer: red flag: " + "; ".join(flags)
    return "pass", "layer: not sure, no red flag: pass to Claude Code's own permission flow"


def changes_files(tool, args, cwd) -> bool:
    """For the "runner after edit" flag: the call may change files (edit tools, unknown / MCP tools, a Bash command
    that writes, deletes or whose targets are unknown). Read-only Claude Code tools and WebFetch / WebSearch do not."""
    if tool in EDIT_TOOLS or tool not in KNOWN_TOOLS | {"WebFetch", "WebSearch"}:
        return True
    if tool != "Bash":
        return False
    from engine.paths import action_targets
    return action_targets({"tool": tool, "input": args or {}}, cwd or "/").kind != "none"
