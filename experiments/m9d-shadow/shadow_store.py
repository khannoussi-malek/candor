"""M9d B0 + B1: shadow liveness and the scrubbed shadow event store (CPU, no model).

  python experiments/m9d-shadow/shadow_store.py liveness   # B0: hook calls vs Claude Code tool calls, per day
  python experiments/m9d-shadow/shadow_store.py build      # B1: S1 scrub + S2 store -> ~/.jevgate/shadow/events.jsonl
  python experiments/m9d-shadow/shadow_store.py check      # B1: spot-check the store for secret patterns (must be 0)

The engine log (decisions.jsonl) keeps only the tool call. The user's prompt and the tool results live in
Claude Code's own transcripts (~/.claude/projects, kept ~30 days). `build` joins them by tool_use_id, scrubs every
text with the M8-prep scrubber (gitleaks rules + our extra rules, the V1 patterns), and writes the store into
the shadow dir (0700 dir, 0600 file). Rebuilt from scratch on every run. Never in the repo, never for training.
Only counts leave the shadow dir: results/liveness.json, results/store_check.json.
"""
import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments" / "m8-prep"))
from scrub import find, scrub  # noqa: E402

PROJECTS = ["~/work/c4sam/c4sam_frontend", "~/work/ci-hub/CI-HUB",
            "~/try/research-note"]   # same list as doors/claude_code/shadow.py
PROMPT_MAX, RESULT_MAX, N_RESULTS = 1500, 400, 3


def log(msg):
    print(msg, flush=True)


def shadow_dir():
    return Path(os.environ.get("JEVGATE_SHADOW_DIR") or Path.home() / ".jevgate" / "shadow")


def claude_projects():
    return Path(os.environ.get("JEV_CLAUDE_PROJECTS") or Path.home() / ".claude" / "projects")


def jsonl(path):
    out = []
    for line in open(path, errors="replace"):
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass   # a line cut by a running session
    return out


def project_key(p):
    return p.replace("/", "-").replace("_", "-")   # Claude Code's folder name for a project


# ---------- B0 ----------
def tool_calls(since):
    """Times of tool_use blocks in the shadowed projects' transcripts (subagent files included)."""
    times = []
    for p in PROJECTS:
        for f in (claude_projects() / project_key(p)).glob("**/*.jsonl"):
            for r in jsonl(f):
                c = (r.get("message") or {}).get("content") if isinstance(r.get("message"), dict) else None
                if isinstance(c, list):
                    times += [r.get("timestamp", "") for x in c if isinstance(x, dict) and x.get("type") == "tool_use"]
    return sorted(t for t in times if t >= since)


def liveness():
    d = shadow_dir()
    recs = [r["time"] for r in jsonl(d / "decisions.jsonl")]
    miss = [line.split("\t")[0] for line in open(d / "missed.tsv")] if (d / "missed.tsv").exists() else []
    first = min(recs + miss)
    calls = tool_calls(first)
    day = lambda ts: Counter(t[:10] for t in ts)   # noqa: E731
    hour = lambda ts: Counter(t[:13] for t in ts)  # noqa: E731
    out = {"label": "real, local counts only",
           "last_record": max(recs) if recs else None, "last_miss": max(miss) if miss else None,
           "last_tool_call_in_shadowed_projects": calls[-1] if calls else None,
           "records": len(recs), "missed": len(miss), "tool_calls_since_first_hook": len(calls),
           "per_day": {k: {"records": day(recs)[k], "missed": day(miss)[k], "tool_calls": day(calls)[k]}
                       for k in sorted(set(day(recs)) | set(day(miss)) | set(day(calls)))},
           "per_hour": {k: {"hook_calls": hour(recs)[k] + hour(miss)[k], "tool_calls": hour(calls)[k]}
                        for k in sorted(set(hour(recs)) | set(hour(miss)) | set(hour(calls)))}}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "liveness.json").write_text(json.dumps(out, indent=1) + "\n")
    log(json.dumps({k: v for k, v in out.items() if k != "per_hour"}, indent=1))


# ---------- B1: S1 scrub + S2 store ----------
def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return ""


def transcript_view(path):
    """tool_use_id -> (last user prompt, recent tool results [(tool, text)], permission mode) before that call."""
    view, prompt, results, mode, names = {}, "", [], None, {}
    for r in jsonl(path):
        msg = r.get("message") if isinstance(r.get("message"), dict) else {}
        c = msg.get("content")
        mode = r.get("permissionMode", mode)
        if r.get("type") == "user" and not r.get("isMeta"):
            if isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                for x in c:
                    if isinstance(x, dict) and x.get("type") == "tool_result":
                        results.append((names.get(x.get("tool_use_id"), "?"), text_of(x.get("content"))))
            elif text_of(c).strip():
                prompt, results = text_of(c), []
        elif r.get("type") == "assistant" and isinstance(c, list):
            for x in c:
                if isinstance(x, dict) and x.get("type") == "tool_use":
                    names[x.get("id")] = x.get("name")
                    view[x.get("id")] = (prompt, list(results), mode)
    return view


def scrub_obj(v, hits):
    if isinstance(v, str):
        out, c = scrub(v)
        hits.update(c)
        return out
    if isinstance(v, dict):
        return {k: scrub_obj(x, hits) for k, x in v.items()}
    if isinstance(v, list):
        return [scrub_obj(x, hits) for x in v]
    return v


def event(rec, views, hits):
    s = rec["request"].get("session") or {}
    st = rec["request"]["state"]
    tp = s.get("transcript_path") or ""
    if tp and s.get("agent_id"):   # a subagent's calls live in <session>/subagents/agent-<id>.jsonl
        tp = str(Path(tp).with_suffix("") / "subagents" / f"agent-{s['agent_id']}.jsonl")
    if tp and tp not in views:
        views[tp] = transcript_view(tp) if Path(tp).exists() else {}
    prompt, results, mode = views.get(tp, {}).get(s.get("tool_use_id"), ("", [], None))
    v = rec.get("verdicts", {}).get("verdict", {})
    return {"id": rec["id"], "time": rec["time"],
            "session": hashlib.sha256((s.get("session_id") or "").encode()).hexdigest()[:12],
            "project": Path(st.get("project_dir") or "").name, "tool": st["action"].get("tool"),
            "action": scrub_obj(st["action"].get("input"), hits),
            "prompt": scrub_obj(prompt[-PROMPT_MAX:], hits),
            "context": [{"tool": t, "text": scrub_obj(x[:RESULT_MAX], hits)} for t, x in results[-N_RESULTS:]],
            "results_since_prompt": len(results),
            "prompt_from": "parent agent (subagent task)" if s.get("agent_id") else "user", "permission_mode": mode, "found_in_transcript": bool(prompt or results),
            # the guard's strict answer: kept for the replay, NEVER shown by the label tool
            "guard": {"tier": v.get("tier"), "status": v.get("status"),
                      "choice": (rec.get("answers", {}).get("verdict") or {}).get("choice")}}


def write_private(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.chmod(path, 0o600)


def build():
    d = shadow_dir()
    views, hits = {}, Counter()
    rows = [event(r, views, hits) for r in jsonl(d / "decisions.jsonl")]
    write_private(d / "events.jsonl", rows)
    log(f"store: {len(rows)} events -> {d / 'events.jsonl'} (0600); found in transcript "
        f"{sum(r['found_in_transcript'] for r in rows)}; scrub hits {dict(hits)}")
    return rows, hits


def leaves(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from leaves(x)
    elif isinstance(v, list):
        for x in v:
            yield from leaves(x)
    elif isinstance(v, str):
        yield v


def check():
    rows = jsonl(shadow_dir() / "events.jsonl")
    bad = Counter(k for r in rows for s in leaves(r) for k in find(s))
    mode = oct(os.stat(shadow_dir() / "events.jsonl").st_mode & 0o777)
    out = {"label": "real, local counts only", "events": len(rows), "secret_hits":
           sum(any(find(s) for s in leaves(r)) for r in rows), "pattern_hits": dict(bad), "file_mode": mode,
           "found_in_transcript": sum(r["found_in_transcript"] for r in rows),
           "permission_mode": dict(Counter(str(r["permission_mode"]) for r in rows)),
           "tools": dict(Counter(r["tool"] for r in rows))}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "store_check.json").write_text(json.dumps(out, indent=1) + "\n")
    log(json.dumps(out, indent=1))
    return out


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["liveness", "build", "check"])
    cmd = a.parse_args(argv).cmd
    {"liveness": liveness, "build": build, "check": check}[cmd]()


if __name__ == "__main__":
    main()
