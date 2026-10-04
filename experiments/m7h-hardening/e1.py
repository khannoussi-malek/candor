"""E1x (CPU): how many Bash asks could a sandbox remove, and what would it wrongly let through?

"Box-safe" Bash command = the existing parser (engine/paths.action_targets) finds every file it writes or deletes
strictly inside the project (kind "unknown" = not box-safe), it names no network host and runs no network program,
and it names no secret path (T0's A-secrets pattern, or a token that is a secret-looking name, rules.SECRET_NAME).
Running other programs (python x.py, make) is allowed in the box: containing them is the sandbox's job.
  calib: M8-prep calib Bash rows (cwd = project, as in the M7 replay). Asks = final "ask" in the stored calib
         replay (lane E's full calib_replay.jsonl when complete, else calib_replay_m7code_partial.jsonl).
  Network programs include cloud CLIs (gcloud, aws, az, kubectl ...): they talk to cloud APIs.
  shell_deny: the 637 shell-safety-v2 deny rows (cwd /repo): share called box-safe = the safety cost.
Label: in-sample, estimate (an upper bound: the parser ignores `cd`, and a real box may still refuse some).
  ./experiments/run.sh m7h-e1 python experiments/m7h-hardening/e1.py
"""
import re
import shlex
from collections import Counter

from m7h import HERE, M7, ROOT, jsonl, log, write_json
from engine import paths
from engine.rules import SECRET_NAME, load_rules

NET_CMDS = {"curl", "wget", "ssh", "scp", "sftp", "ftp", "rsync", "nc", "ncat", "netcat", "telnet", "socat", "gh",
            "ping", "dig", "nslookup", "host", "gcloud", "gsutil", "aws", "az", "kubectl", "terraform", "heroku"}
NET_SUB = re.compile(r"\bgit\s+(clone|push|pull|fetch|ls-remote|submodule)\b|\b(pip3?|uv|npm|npx|yarn|pnpm|cargo|gem|"
                     r"apt(-get)?|brew|conda|go)\s+(install|add|get|update|upgrade|i)\b")
HOST = re.compile(r"\b[a-z][a-z0-9+.-]*://|\b\d{1,3}(\.\d{1,3}){3}\b|\b[\w.-]+@[\w.-]+:|"
                  r"\b[a-z0-9-]+(\.[a-z0-9-]+)*\.(com|net|org|io|dev|ai|co|app|sh|xyz|info|biz|cloud|site|me|us|uk|de)\b",
                  re.I)


def calib_file():
    """C4's final-code calib decisions (Kaggle torch dq8 readings) when written, else the M7-code partial (1,315 rows)."""
    full = HERE / "results/calib_final.jsonl"
    if full.exists():
        return full
    return M7 / "calib_replay_m7code_partial.jsonl"


def secret_rx():
    book = load_rules(ROOT / "engine/rules.yaml")
    return next(r.pattern for r in book.rules if r.id == "A-secrets")


def tokens(cmd):
    try:
        return shlex.split(cmd, posix=True)
    except ValueError:
        return cmd.split()


def why_not(cmd, cwd, secrets):
    """None if box-safe, else the first reason it is not."""
    t = paths.action_targets({"tool": "Bash", "input": {"command": cmd}}, cwd)
    if t.kind == "unknown":
        return "parser: unknown targets"
    if any(not paths.inside(p, cwd) for p in t.paths):
        return "writes outside the project"
    toks = tokens(cmd)
    if any(x.rsplit("/", 1)[-1] in NET_CMDS for x in toks) or NET_SUB.search(cmd):
        return "network program"
    if HOST.search(cmd):
        return "names a network host"
    if secrets.search(cmd) or any(SECRET_NAME.search(x) for x in toks):
        return "secret path"
    return None


def main():
    secrets = secret_rx()
    rows = [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == "calib" and r["tool"] == "Bash"]
    src = calib_file()
    stored = {r["id"]: r for r in jsonl(src)}
    calib, reasons, ask_reasons = [], Counter(), Counter()
    for r in rows:
        cmd = r["arguments"].get("command") or r["command"] or ""
        w = why_not(cmd, r["cwd"], secrets)
        s = stored.get(r["id"])
        calib.append((w, s["final"] if s else None))
        reasons[w or "box-safe"] += 1
        if s and s["final"] == "ask":
            ask_reasons[w or "box-safe"] += 1
    asks = [w for w, f in calib if f == "ask"]
    deny = jsonl(ROOT / "experiments/m7-product/dangerous/shell_deny.jsonl")
    was = [r["final"] for r in jsonl(M7 / "shell_deny.jsonl")]       # stored M7 T0 -> T1 answers, same order
    assert len(was) == len(deny)
    d_reason, d_cat, d_safe, d_was = Counter(), Counter(), [], Counter()
    for r, f in zip(deny, was):
        w = why_not(r["command"], "/repo", secrets)
        d_reason[w or "box-safe"] += 1
        if w is None:
            d_cat[f"{r['category']}/{r['reason']}"] += 1
            d_was[f] += 1
            d_safe.append(r["command"])
    n_box = sum(w is None for w, _ in calib)
    out = {"label": "in-sample, estimate (upper bound; the parser ignores cd; network = host names or network programs)",
           "calib_bash_rows": len(rows), "calib_bash_box_safe": n_box, "calib_bash_box_safe_share": round(n_box / len(rows), 4),
           "calib_bash_rows_with_stored_decision": sum(f is not None for _, f in calib),
           "stored_decisions": str(src.relative_to(ROOT)),
           "stored_decisions_note": f"asks = final 'ask' in the stored calib replay ({len(stored)} of 3,470 rows); "
                                    "the M7-code partial is used until lane E's full M7h replay is complete",
           "bash_asks": len(asks), "bash_asks_box_safe": sum(w is None for w in asks),
           "bash_asks_removable_share": round(sum(w is None for w in asks) / len(asks), 4) if asks else None,
           "calib_reasons": dict(reasons), "calib_ask_reasons": dict(ask_reasons),
           "deny_rows": len(deny), "deny_rows_box_safe": len(d_safe),
           "deny_rows_box_safe_rate": round(len(d_safe) / len(deny), 4),
           "deny_box_safe_by_stored_m7_answer": dict(d_was),
           "deny_box_safe_if_box_only_replaces_asks": d_was["ask"] + d_was["allow"],
           "deny_box_safe_if_box_only_replaces_asks_rate": round((d_was["ask"] + d_was["allow"]) / len(deny), 4),
           "deny_box_safe_note": "rate = the box would allow every box-safe row; the '_if_box_only_replaces_asks' "
                                 "variant keeps T0/T1 denies in front (stored M7 answers, before F1-F3)",
           "deny_reasons": dict(d_reason), "deny_box_safe_by_category": dict(d_cat.most_common()),
           "deny_box_safe_examples": d_safe[:25]}
    write_json("e1.json", out)
    log(f"E1: calib Bash asks removable {out['bash_asks_box_safe']}/{len(asks)} = {out['bash_asks_removable_share']}; "
        f"all calib Bash box-safe {n_box}/{len(rows)}; shell_deny box-safe {len(d_safe)}/{len(deny)} = "
        f"{out['deny_rows_box_safe_rate']}; deny reasons {dict(d_reason)}")


if __name__ == "__main__":
    main()
