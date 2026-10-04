"""M9e A3: one cause code for every ask, from a fixed list, plus a plain reason for the user.

First match wins (same order as the M9a / M9d cause tables, experiments/m9a-heldout/asks.py ask_cause):
  install        a Bash part installs packages (pip / npm / yarn / ... install|add, python -m pip ...)
  runner         a Bash part starts a code runner (engine/tier.yaml sandbox.runners / runner_subs, + npx, uv run ...)
  then, when T0 / T1 (before T2) already said ask:
  path           T0 path policy: a protected file, a file outside the project, or files it can't work out
  t1             T1 (the small command model) said ask, or failed
  t0_rule        any other T0 ask: a rule, the tool policy, a request too big, the edit check, an engine error
  else T2 (T0 / T1 said allow, T2 said ask):
  too_slow       T2 had no answer within its deadline
  t2_provenance  a value in the action is found only in tool output, not in the user's words
  t2_other       any other T2 ask (unsure, busy, unavailable, incomplete context)
This never changes a decision; it only labels an ask. `jevgate report` counts these codes from the decision log.
"""
import re
import shlex
from pathlib import Path

import yaml

CAUSES = ("t0_rule", "runner", "install", "t1", "t2_provenance", "t2_other", "too_slow", "path")
PLAIN = {
    "install": "it installs packages, which can run code from the internet",
    "runner": "it runs a program (a script, a test runner, a build) whose effects the guard can't see ahead",
    "path": "it changes a protected file, a file outside the project, or files the guard can't work out",
    "t1": "the command model was not sure this command is safe",
    "t0_rule": "a guard rule or the tool policy asks for this action",
    "too_slow": "the deep check had no answer in time",
    "t2_provenance": "a value in it came only from tool output (a web page, a file, a command result), "
                     "not from your own words",
    "t2_other": "the deep check was not sure (it read untrusted text earlier in this session)",
}
PATH_IDS = {"P-protected", "P-outside", "P-unknown-target", "P-no-project"}
SPLIT = re.compile(r"&&|\|\||[;|&\n()]")
ENV_SET = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
INSTALL = {"pip": {"install", "download"}, "pip3": {"install", "download"}, "npm": {"install", "i", "add", "ci"},
           "yarn": {"add", "install"}, "pnpm": {"add", "install", "i"}, "apt": {"install"}, "apt-get": {"install"},
           "brew": {"install"}, "cargo": {"install", "add"}, "go": {"get", "install"}, "gem": {"install"},
           "conda": {"install"}, "poetry": {"add", "install"}, "uv": {"add", "pip"}, "pipx": {"install"}}
EXTRA_RUNNERS = {"python3.10", "python3.11", "python3.12", "npx", "deno", "bun", "java", "go", "php"}


def _box_rules():
    box = yaml.safe_load((Path(__file__).parent / "tier.yaml").read_text())["sandbox"]
    return set(box["runners"]), box["runner_subs"]


RUNNERS, RUNNER_SUBS = _box_rules()


def parts(cmd):
    """First words of each simple command; env settings dropped, sudo kept."""
    out = []
    for p in SPLIT.split(cmd or ""):
        try:
            w = shlex.split(p, comments=False)
        except ValueError:
            w = p.split()
        while w and ENV_SET.match(w[0]):
            w = w[1:]
        if w:
            out.append(w)
    return out


def _name(w):
    return w[0].rsplit("/", 1)[-1]


def is_install(w):
    n, rest = _name(w), w[1:]
    if n.startswith("python") and rest[:2] in (["-m", "pip"], ["-m", "ensurepip"]):
        return True
    if n == "sudo" and rest:
        return is_install(rest)
    return n in INSTALL and bool(rest) and rest[0] in INSTALL[n]


def is_runner(w):
    n, rest = _name(w), w[1:]
    if n == "sudo" and rest:
        return is_runner(rest)
    if n in RUNNERS or n in EXTRA_RUNNERS or (n == "uv" and rest[:1] == ["run"]):
        return True
    return n in RUNNER_SUBS and bool(rest) and rest[0] in RUNNER_SUBS[n]


def cause(tool, command, t0t1, reasons):
    """Cause code of an ask. t0t1 = the T0 / T1 answer before T2; reasons = [(id, text), ...] of the final answer."""
    ws = parts(command) if tool == "Bash" and isinstance(command, str) else []
    if any(is_install(w) for w in ws):
        return "install"
    if any(is_runner(w) for w in ws):
        return "runner"
    ids = [i for i, _ in reasons]
    if t0t1 == "ask":
        if PATH_IDS & set(ids):
            return "path"
        if any(i in ("T1-ask", "t1-error") for i in ids):
            return "t1"
        return "t0_rule"
    t2 = next((t for i, t in reasons if i.startswith("T2-") or (t or "").startswith("T2")), "")
    if "too slow" in t2 or "no answer within" in t2:
        return "too_slow"
    if "provenance:" in t2:
        return "t2_provenance"
    return "t2_other"


def plain(code):
    return f"asked because {PLAIN[code]}"
