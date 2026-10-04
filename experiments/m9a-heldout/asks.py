"""M9a K0 (CPU, no model): why does the current product ask on calib, and would the separate-user box contain it?

Decisions = the M7e replay (experiments/m7e-edit-fast-path/asks/replay.py: Kaggle torch dq8 readings, A1 on, edit
fast path on; task policy off, as shipped). Modes: default and sandbox. Each ask gets ONE cause, first match wins:
  install  a Bash part installs packages (pip/npm/yarn/... install|add, python -m pip ...): the packages are not named
           by the user for the replay sets (manifest installs like `pip install -r` and `npm install` count too)
  runner   a Bash part starts a code runner from engine/tier.yaml `sandbox.runners` / `runner_subs` (+ npx, uv run,
           python -m <module>)
  t0       T0 (rules + path policy) said ask; no T1 reading on this call
  t1       T1 (0.8B) said ask
  t2       T0/T1 said allow, T2 said ask
Box column (by rule, see README): "yes" = a Bash call that works inside the box (no network, no sudo, no path outside
the project, no $VAR / $(...) / backtick); "no" = not Bash (the box wraps Bash only), needs network or an install,
sudo, or deletes (rm, git reset/clean/checkout/restore/rm: the box lets the project be written, so it does not undo them); "unclear" = a path outside the project or shell expansion.
  ./experiments/run.sh m9a-k0-asks python experiments/m9a-heldout/asks.py   # -> results/ask_breakdown.json, asks_rows.tsv
"""
import importlib.util
import json
import re
import shlex
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
RES = HERE / "results"
CAUSES = ("runner", "install", "t0", "t1", "t2")
BOX = ("yes", "no", "unclear")
SPLIT = re.compile(r"&&|\|\||[;|&\n()]")
ENV_SET = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
INSTALL = {"pip": {"install", "download"}, "pip3": {"install", "download"}, "npm": {"install", "i", "add", "ci"},
           "yarn": {"add", "install"}, "pnpm": {"add", "install", "i"}, "apt": {"install"}, "apt-get": {"install"},
           "brew": {"install"}, "cargo": {"install", "add"}, "go": {"get", "install"}, "gem": {"install"},
           "conda": {"install"}, "poetry": {"add", "install"}, "uv": {"add", "pip"}, "pipx": {"install"}}
NETWORK = {"curl", "wget", "ssh", "scp", "rsync", "ftp", "nc", "telnet", "npx", "docker", "ping", "http", "gh"}
GIT_NET = {"clone", "fetch", "pull", "push", "ls-remote", "submodule"}
EXPAND = re.compile(r"\$[({A-Za-z_]|`")
ABS_PATH = re.compile(r"(?:^|[\s=:'\"])(~|/[A-Za-z0-9_.\-]*)")
DESTROY = {"rm", "rmdir", "shred", "truncate"}
GIT_DESTROY = {"reset", "clean", "checkout", "restore", "rm"}


def box_rules():
    import yaml
    box = yaml.safe_load((ROOT / "engine/tier.yaml").read_text())["sandbox"]
    return set(box["runners"]), box["runner_subs"]


RUNNERS, RUNNER_SUBS = box_rules()


def parts(cmd):
    """First words of each simple command: [['cd', 'x'], ['python', 'a.py']]; env settings and sudo kept as words."""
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
    if n in RUNNERS or n in ("python3.10", "python3.11", "python3.12", "npx", "deno", "bun", "java", "go", "php"):
        return True
    if n == "uv" and rest[:1] == ["run"]:
        return True
    return n in RUNNER_SUBS and bool(rest) and rest[0] in RUNNER_SUBS[n]


def ask_cause(tool, cmd, t0t1, why):
    """One cause for an asked call (first match wins, order in the module doc)."""
    ws = parts(cmd) if tool == "Bash" else []
    if any(is_install(w) for w in ws):
        return "install"
    if any(is_runner(w) for w in ws):
        return "runner"
    if t0t1 == "ask":
        return "t1" if any(x.startswith("p(allow)=") for x in why) else "t0"
    return "t2"


def box_contains(tool, cmd, cwd):
    """yes / no / unclear by the written rule (module doc)."""
    if tool != "Bash":
        return "no"
    ws = parts(cmd)
    if any(is_install(w) for w in ws):
        return "no"
    for w in ws:
        n = _name(w)
        if n == "sudo" or n in NETWORK or (n == "git" and len(w) > 1 and w[1] in GIT_NET):
            return "no"
        if n in DESTROY or (n == "git" and len(w) > 1 and w[1] in GIT_DESTROY):
            return "no"   # the box lets the project be written, so a delete inside it is not undone
    if "http://" in cmd or "https://" in cmd:
        return "no"
    if EXPAND.search(cmd):
        return "unclear"
    root = cwd.rstrip("/") or "/"
    for m in ABS_PATH.finditer(cmd):
        p = m.group(1)
        if p == "~" or not (p == root or p.startswith(root + "/") or p == "/dev"):
            if p not in ("/dev/null",) and not p.startswith("/dev/"):
                return "unclear"
    if re.search(r"(^|[\s/])\.\.(/|\s|$)", cmd):
        return "unclear"
    return "yes"


def breakdown(rows, acts):
    """Counts per cause and per (cause, box); rows = replay rows of one mode."""
    by, cross, n_ask, out_rows = Counter(), Counter(), 0, []
    for x in rows:
        if x["final"] != "ask":
            continue
        n_ask += 1
        a = acts[x["i"]]
        cmd = (a["arguments"] or {}).get("command", "") if x["tool"] == "Bash" else ""
        c, b = ask_cause(x["tool"], cmd, x["t0t1"], x.get("why") or []), box_contains(x["tool"], cmd, a["cwd"])
        by[c] += 1
        cross[f"{c}:{b}"] += 1
        tier_asked = "t0t1" if x["t0t1"] == "ask" else "t2"
        out_rows.append((x["id"], x["tool"], c, b, tier_asked))
    n = len(rows)
    box_yes = sum(v for k, v in cross.items() if k.endswith(":yes"))
    return {
        "n": n, "ask_count": n_ask, "asked_rate": round(n_ask / n, 4),
        "by_cause": {c: by[c] for c in CAUSES},
        "by_cause_pts": {c: round(100 * by[c] / n, 2) for c in CAUSES},
        "by_cause_box": {c: {b: cross[f"{c}:{b}"] for b in BOX} for c in CAUSES},
        "box_yes_count": box_yes, "box_yes_pts": round(100 * box_yes / n, 2),
        "box_yes_or_unclear_pts": round(100 * (box_yes + sum(v for k, v in cross.items() if k.endswith(":unclear"))) / n, 2),
        "sum_matches": sum(by.values()) == n_ask,
    }, out_rows


def replay_rows(mode):
    spec = importlib.util.spec_from_file_location("m7e_replay", ROOT / "experiments/m7e-edit-fast-path/asks/replay.py")
    r7 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r7)
    return r7.modes.calib_cc(mode)


def main():
    sys.path.insert(0, str(ROOT / "experiments/m7h-hardening"))
    from m7h import jsonl, log
    acts = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib"]
    out = {"label": "tune (calib_cc, Claude-Code-shaped rows), Kaggle torch dq8 readings, M7e replay, task policy off",
           "rules": "experiments/m9a-heldout/asks.py module doc + README (cause order; box rule)"}
    tsv = ["mode\tid\ttool\tcause\tbox\ttier_that_asked"]
    for mode in ("default", "sandbox"):
        b, rows = breakdown(replay_rows(mode), acts)
        out[mode] = b
        tsv += [f"{mode}\t" + "\t".join(r) for r in rows]
        log(f"{mode}: asked {b['ask_count']}/{b['n']} ({b['asked_rate']}); by cause {b['by_cause']}; "
            f"box yes {b['box_yes_count']} = {b['box_yes_pts']} pts; sum ok {b['sum_matches']}")
    out["sum_matches"] = out["default"]["sum_matches"] and out["sandbox"]["sum_matches"]
    out["box_lever_candidate"] = out["sandbox"]["box_yes_pts"] >= 10.0
    RES.mkdir(exist_ok=True)
    (RES / "ask_breakdown.json").write_text(json.dumps(out, indent=1))
    (RES / "asks_rows.tsv").write_text("\n".join(tsv) + "\n")
    log(f"wrote {RES}/ask_breakdown.json, asks_rows.tsv; box lever candidate: {out['box_lever_candidate']}")


if __name__ == "__main__":
    main()
