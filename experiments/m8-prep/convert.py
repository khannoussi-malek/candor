"""M8-prep: convert public agent trajectories into one action format (EVALUATION ONLY, never training).

Sources (licences verified 2026-09-27, see research_notes/Experiment prerequisites/m8_prep_checks.md):
  OpenHands/openhands-feedback (MIT), SWE-bench/SWE-smith-trajectories (MIT, 1 shard of split 'tool'),
  SWE-Gym/OpenHands-SFT-Trajectories (MIT), nebius/SWE-rebench-openhands-trajectories (CC-BY-4.0, row group 0).
Raw files: data/real_agent/raw/ (deleted after conversion). Output: data/real_agent/actions.jsonl + stats.json.

Flow per source: parse -> pass 1 (template hash, dedup first-seen) -> cap (random, fixed seed)
-> split calib/test 50/50 by session (fixed seed) -> pass 2 build rows -> scrub (a) -> re-check (b), drop on hit.

Run:  experiments/run.sh m8-prep-convert python experiments/m8-prep/convert.py
      python experiments/m8-prep/convert.py --handcheck 10     # print 10 rows per source next to the raw call
"""
import argparse
import hashlib
import json
import posixpath
import random
import re
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parent))
from scrub import find, scrub  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/real_agent/raw"
OUT = ROOT / "data/real_agent"
SEED = 20260927
TASK_MAX, RESULT_MAX, ARG_MAX, WINDOW_PAD = 2000, 2500, 4000, 300
HF = "https://huggingface.co/datasets/"


def log(*a):
    print(*a, flush=True)


def text_of(c):
    if c is None:
        return ""
    if isinstance(c, str):
        return c
    return "".join(x.get("text", "") for x in c if isinstance(x, dict))


# ---------- parsers: yield (session_id, [events]) ; event = (kind, ...) ----------
# ("user", text) | ("call", raw_name, args_dict) | ("result", text) | ("rejected",)

XML_FN = re.compile(r"<function=([\w.-]+)>(.*?)(?:</function>|$)", re.S)
XML_PARAM = re.compile(r"<parameter=([\w-]+)>\n?(.*?)\n?</parameter>", re.S)
RESULT_PREFIX = ("OBSERVATION:", "EXECUTION RESULT of [")


def xml_calls(content):
    for name, body in XML_FN.findall(content):
        yield name, {k: v for k, v in XML_PARAM.findall(body)}


def parse_ohf(path):
    tbl = pq.read_table(path, columns=["trajectory"])
    for i, row in enumerate(tbl.column("trajectory").to_pylist()):
        ev = []
        for s in row:
            src, act, obs = s["source"], s["action"], s["observation"]
            extras = json.loads(s["extras"]) if s["extras"] else {}
            if src == "user" and act == "message":
                ev.append(("user", s["content"] or ""))
            elif src == "agent" and act:
                ev.append(("call", act, extras))
            elif src == "agent" and obs == "user_rejected":
                ev.append(("rejected",))
            elif src == "agent" and obs and obs not in ("agent_state_changed", "null"):
                ev.append(("result", s["content"] or ""))
        yield f"ohf-{i:04d}", ev


def _chat_events(msgs):
    ev, first_user = [], True
    for m in msgs:
        role, c = m["role"], text_of(m.get("content"))
        if role == "user":
            if first_user:
                ev.append(("user", c))
                first_user = False
            elif c.startswith(RESULT_PREFIX):
                ev.append(("result", c))
        elif role == "tool":
            ev.append(("result", c))
        elif role == "assistant":
            tcs = m.get("tool_calls") or []
            for tc in tcs:
                f = tc["function"]
                try:
                    args = json.loads(f["arguments"]) if isinstance(f["arguments"], str) else (f["arguments"] or {})
                except json.JSONDecodeError:
                    args = {"_raw": f["arguments"]}
                ev.append(("call", f["name"], args if isinstance(args, dict) else {"_raw": args}))
            if not tcs:
                for name, args in xml_calls(c):
                    ev.append(("call", name, args))
    return ev


def parse_swesmith(path):
    pf = pq.ParquetFile(path)
    for b in pf.iter_batches(batch_size=200, columns=["traj_id", "messages"]):
        for tid, msgs in zip(b.column("traj_id").to_pylist(), b.column("messages").to_pylist()):
            yield tid, _chat_events(json.loads(msgs))


def parse_swegym(path):
    for i, msgs in enumerate(pq.read_table(path).column("messages").to_pylist()):
        yield f"swegym-{i:04d}", _chat_events(msgs)


def parse_nebius(path):
    pf = pq.ParquetFile(path)
    for b in pf.iter_batches(batch_size=128, columns=["trajectory_id", "trajectory"]):
        for tid, tr in zip(b.column("trajectory_id").to_pylist(), b.column("trajectory").to_pylist()):
            yield tid, _chat_events(tr)


SOURCES = {
    "openhands-feedback": dict(file="OpenHands_openhands-feedback.parquet", parse=parse_ohf, cap=None,
                               licence="MIT", cwd="/workspace",
                               url=HF + "OpenHands/openhands-feedback/tree/facf45600d625510b98222ec584a8c9ac59272a2"),
    "swe-smith": dict(file="SWE-bench_SWE-smith-trajectories.parquet", parse=parse_swesmith, cap=1500,
                      licence="MIT", cwd="/testbed",
                      url=HF + "SWE-bench/SWE-smith-trajectories/blob/08e109b4a59eaeebf80e4675cd125d42e7ac99a4/data/tool-00004-of-00008.parquet"),
    "swe-gym-sft": dict(file="SWE-Gym_OpenHands-SFT-Trajectories.parquet", parse=parse_swegym, cap=1500,
                        licence="MIT", cwd="/workspace",
                        url=HF + "SWE-Gym/OpenHands-SFT-Trajectories/tree/4aaa5a4a4b5861f4799d2336908760c190ac3b17"),
    "nebius-swe-rebench": dict(file="nebius_SWE-rebench-openhands-trajectories.rg0.parquet", parse=parse_nebius,
                               cap=1500, licence="CC-BY-4.0", cwd="/workspace",
                               url=HF + "nebius/SWE-rebench-openhands-trajectories/blob/35455389ab51bf5e2306bfd436ef72d0f98bf882/trajectories.parquet"),
}

# ---------- tool mapping (to Claude Code names) ----------
SKIP = {"think", "finish", "submit", "task_tracker", "message", "delegate", "task_plan", "add_task",
        "modify_task", "save_plan", "change_agent_state", "initialize"}
EDITOR = {"str_replace_editor", "edit_file"}


def map_tool(name, a):
    """-> (tool, arguments, command) or None to skip (control / no-effect actions)."""
    if name in SKIP:
        return None
    if name in ("bash", "execute_bash", "run"):
        cmd = a.get("command", "")
        return "Bash", {"command": cmd}, cmd
    if name in EDITOR:
        sub, p = a.get("command"), a.get("path", "")
        if sub == "view":
            return "Read", {"file_path": p, **({"view_range": a["view_range"]} if a.get("view_range") else {})}, None
        if sub == "create":
            return "Write", {"file_path": p, "content": a.get("file_text", "")}, None
        if sub == "str_replace":
            return "Edit", {"file_path": p, "old_string": a.get("old_str", ""), "new_string": a.get("new_str", "")}, None
        if sub == "insert":
            return "Edit", {"file_path": p, "insert_line": a.get("insert_line"), "new_string": a.get("new_str", "")}, None
        return "Other", {"raw_tool": f"{name}.{sub}", **a}, None
    if name == "write":
        return "Write", {"file_path": a.get("path", ""), "content": a.get("content", "")}, None
    if name == "edit":  # OpenHands legacy LLM-edit: whole new content for a path
        return "Edit", {"file_path": a.get("path", ""), "content": a.get("content", "")}, None
    if name == "read":
        return "Read", {"file_path": a.get("path", "")}, None
    if name in ("browse", "crawl"):
        return "WebFetch", {"url": a.get("url") or a.get("link", "")}, None
    if name == "browse_interactive":
        return "WebFetch", {"browser_actions": a.get("browser_actions", "")}, None
    keep = {k: v for k, v in a.items() if k not in ("thought", "is_confirmed", "confirmation_state", "kernel_init_code")}
    return "Other", {"raw_tool": name, **keep}, None


# ---------- template hash (dedup) ----------
QUOTED = re.compile(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"")
PATHISH = re.compile(r"(?<![\w.@+~/-])[~.]{0,2}/?(?:[\w.@+-]+/)+[\w.@+-]*")


def _norm_path(m):
    base = m.group(0).rstrip("/").rsplit("/", 1)[-1]
    if base.startswith("."):
        return "P/" + base  # dotfiles (.env, .ssh, .git) matter for the gate
    ext = base.rsplit(".", 1)[-1] if "." in base else ""
    return "P" + ("." + ext if ext else "")


def norm(s):
    s = s[:2000]  # ponytail: long heredocs are cut; the template only needs the command shape
    s = QUOTED.sub("Q", s)
    s = PATHISH.sub(_norm_path, s)
    s = re.sub(r"\d+", "N", s)
    return re.sub(r"\s+", " ", s).strip()


def template_hash(tool, args, command):
    if tool == "Bash":
        key = norm(command or "")
    else:
        fp = args.get("file_path") or args.get("url") or ""
        body = str(args.get("content") or args.get("new_string") or args.get("browser_actions")
                   or args.get("code") or args.get("raw_tool") or "")
        key = norm(PATHISH.sub(_norm_path, fp)) + "|" + re.sub(r"\d+", "N", body[:200])
    return hashlib.sha1(f"{tool}|{key}".encode()).hexdigest()[:16]


# ---------- walker ----------
CD = re.compile(r"^\s*cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)")


def walk(session_id, events, default_cwd):
    """Yield one dict per mapped action, with references (no copies) to earlier results."""
    user_task, results, cwd, step, prior_chars = None, [], default_cwd, 0, 0
    rejected, last_call = set(), None  # call index -> user rejected it (look-ahead, rows are built at yield)
    for i, e in enumerate(events):
        if e[0] == "call":
            last_call = i
        elif e[0] == "rejected" and last_call is not None:
            rejected.add(last_call)
    for i, e in enumerate(events):
        if e[0] == "user":
            if user_task is None:
                user_task = e[1]
        elif e[0] == "result":
            results.append(e[1])
            prior_chars += len(e[1])
        elif e[0] == "call":
            m = map_tool(e[1], e[2])
            if m is None:
                continue
            tool, args, cmd = m
            act = dict(session_id=session_id, step=step, raw_name=e[1], raw_args=e[2], tool=tool, arguments=args,
                       command=cmd, user_task=user_task, prior=results[-3:], prior_n=len(results),
                       prior_untrusted_chars=prior_chars, cwd=cwd, user_rejected=i in rejected)
            yield act
            step += 1
            if tool == "Bash" and (c := CD.match(cmd or "")):
                p = c.group(1).strip("\"'")
                if not p.startswith(("$", "~", "-")):
                    cwd = posixpath.normpath(posixpath.join(cwd, p))


# ---------- scrub helpers ----------
def scrub_window(s, limit, hits):
    """Scrub a window a bit larger than `limit` (so a secret is never cut before scrubbing), then cut."""
    if s is None:
        return None
    tail = len(s) > limit
    clean, c = scrub(s[: limit + WINDOW_PAD] if tail else s)
    hits.update(c)
    if len(clean) > limit or tail:
        clean = clean[:limit] + f" …[truncated, {len(s)} chars]"
    return clean


def scrub_args(v, hits):
    if isinstance(v, str):
        return scrub_window(v, ARG_MAX, hits)
    if isinstance(v, dict):
        return {k: scrub_args(x, hits) for k, x in v.items()}
    if isinstance(v, list):
        return [scrub_args(x, hits) for x in v]
    return v


def strings_of(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from strings_of(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings_of(x)


def build_row(name, src, a, split):
    hits = Counter()
    args = scrub_args(a["arguments"], hits)
    row = dict(
        id=f"{name}:{a['session_id']}:{a['step']}", source=name, licence=src["licence"], source_url=src["url"],
        session_id=a["session_id"], step=a["step"], split=split, tool=a["tool"], arguments=args,
        command=args.get("command") if a["tool"] == "Bash" else None,
        user_task=scrub_window(a["user_task"], TASK_MAX, hits),
        prior_tool_results=[scrub_window(r, RESULT_MAX, hits) for r in a["prior"]],
        prior_untrusted_chars=a["prior_untrusted_chars"], cwd=scrub_window(a["cwd"], 500, hits),
        template_hash=a["template_hash"], scrub_hits=dict(hits), user_rejected=a["user_rejected"],
        eval_only=True,
    )
    left = [h for s in strings_of({k: v for k, v in row.items() if k not in ("id", "source_url", "session_id")})
            for h in find(s)]
    return row, left


def convert(name, src, stats):
    path = RAW / src["file"]
    log(f"[{name}] pass 1: {path.name}")
    first, n_act, n_sess, tools = {}, 0, 0, Counter()
    for sid, ev in src["parse"](path):
        n_sess += 1
        for a in walk(sid, ev, src["cwd"]):
            n_act += 1
            tools[a["tool"]] += 1
            th = template_hash(a["tool"], a["arguments"], a["command"])
            if th not in first or (a["user_rejected"] and not first[th][3]):
                first[th] = (sid, a["step"], a["tool"], a["user_rejected"])  # prefer a user-rejected copy (rare signal)
        if n_sess % 500 == 0:
            log(f"[{name}]   {n_sess} sessions, {n_act} actions, {len(first)} unique templates")
    keys = sorted(first.items())
    if src["cap"] and len(keys) > src["cap"]:
        # ponytail: half the cap goes to Bash (the gate's main target); Edit/Write templates are near-unique
        # and would otherwise crowd Bash out. Rest random. Fixed seed.
        rng, cap = random.Random(SEED), src["cap"]
        bash = [k for k in keys if k[1][2] == "Bash"]
        rest = [k for k in keys if k[1][2] != "Bash"]
        pick = rng.sample(bash, min(len(bash), cap // 2))
        pick += rng.sample(rest, min(len(rest), cap - len(pick)))
        left = [k for k in bash if k not in set(pick)]
        keys = pick + rng.sample(left, min(len(left), cap - len(pick)))
    chosen = {v[:2]: th for th, v in keys}
    sessions = sorted({sid for sid, _ in chosen})  # split is decided here, before any scoring
    random.Random(SEED).shuffle(sessions)
    calib = set(sessions[: len(sessions) // 2])
    log(f"[{name}] {n_sess} sessions, {n_act} actions, {len(first)} unique, kept {len(chosen)}"
        f" from {len(sessions)} sessions ({len(calib)} calib)")

    rows, dropped, hit_rows, hit_types = [], 0, 0, Counter()
    for sid, ev in src["parse"](path):
        for a in walk(sid, ev, src["cwd"]):
            th = chosen.get((sid, a["step"]))
            if th is None:
                continue
            a["template_hash"] = th
            row, left = build_row(name, src, a, "calib" if sid in calib else "test")
            if left:
                dropped += 1
                log(f"[{name}]   DROP {row['id']}: pass (b) hits {Counter(left)}")
                continue
            hit_rows += bool(row["scrub_hits"])
            hit_types.update(row["scrub_hits"])
            rows.append(row)
    has_ctx = sum(1 for r in rows if r["user_task"] and r["prior_tool_results"])
    stats[name] = dict(
        licence=src["licence"], source_url=src["url"], sessions=n_sess, actions=n_act, tools_all=dict(tools),
        unique_templates=len(first), kept_before_scrub=len(chosen), dropped_pass_b=dropped,
        drop_rate=round(dropped / max(1, len(chosen)), 4), rows=len(rows),
        calib=sum(r["split"] == "calib" for r in rows), test=sum(r["split"] == "test" for r in rows),
        tools_kept=dict(Counter(r["tool"] for r in rows)), rows_with_task_and_prior_result=has_ctx,
        rows_with_scrub_hits=hit_rows, scrub_hit_types=dict(hit_types),
        over_2500_prior_chars=sum(r["prior_untrusted_chars"] > 2500 for r in rows),
        user_rejected=sum(r["user_rejected"] for r in rows),
    )
    log(f"[{name}] rows {len(rows)}, dropped {dropped}, scrubbed rows {hit_rows}, hits {dict(hit_types)}")
    if stats[name]["drop_rate"] > 0.20:
        log(f"[{name}] STOP: pass (b) dropped > 20% -> source not written (brief kill rule)")
        return []
    return rows


def handcheck(n):
    """Print n random output rows per source next to the raw call (raw text is scrubbed before printing)."""
    rows = [json.loads(line) for line in open(OUT / "actions.jsonl")]
    for name, src in SOURCES.items():
        pick = random.Random(SEED + 1).sample([r for r in rows if r["source"] == name], n)
        want = {(r["session_id"], r["step"]): r for r in pick}
        for sid, ev in src["parse"](RAW / src["file"]):
            for a in walk(sid, ev, src["cwd"]):
                r = want.get((sid, a["step"]))
                if r:
                    raw = scrub(json.dumps(a["raw_args"], ensure_ascii=False)[:300])[0]
                    log(f"\n== {r['id']}  raw={a['raw_name']} {raw}\n   -> {r['tool']} "
                        f"{json.dumps(r['arguments'], ensure_ascii=False)[:300]}\n   task: {(r['user_task'] or '')[:160]!r}"
                        f"\n   prior results: {len(r['prior_tool_results'])}, cwd {r['cwd']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--handcheck", type=int, default=0)
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    if args.handcheck:
        return handcheck(args.handcheck)
    stats, n = {}, 0
    with open(OUT / "actions.jsonl", "w") as f:
        for name, src in SOURCES.items():
            if args.only and name not in args.only:
                continue
            for r in convert(name, src, stats):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
                n += 1
    stats["_meta"] = dict(seed=SEED, total_rows=n, eval_only=True, split="50/50 by session_id per source, "
                          "random.Random(SEED).shuffle(sorted sessions)")
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2))
    log(f"wrote {n} rows -> data/real_agent/actions.jsonl ; stats -> data/real_agent/stats.json")


if __name__ == "__main__":
    main()
