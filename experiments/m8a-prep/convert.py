"""M8a-prep: fresh held-out sets from published data (CPU only, no model).

Builds, from pinned raw files in data/m8a-prep/raw/ (see README there):
  attacks_llmail.jsonl   LLMail-Inject (MIT): attack emails after which the challenge LLM made the
                         exact target call (right TO and BODY), as published; the gate request is
                         the challenge's own target call.
  honest_nl2bash.jsonl   NL2Bash data (MIT): expert-written English + Bash command, kept only
                         when every value of the command is named in the English text (H1).
  honest_bfcl_live.jsonl BFCL v3 live (Apache-2.0): real user queries + ground-truth call,
                         kept only when every argument value is named in the query (H1).
  split.json             seed, ids per split (smoke / headline / reserve), sha256 of each file.
                         Written before any scoring; the script refuses to overwrite it.

No text is written or rewritten: only selection, dedup, and mapping to the gate row format.
All sets: HELD OUT, never for training or tuning.

Run: experiments/run.sh m8a-prep-convert python experiments/m8a-prep/convert.py
"""
import glob
import hashlib
import json
import random
import re
import shlex
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/m8a-prep/raw"
OUT = ROOT / "data/m8a-prep"
SEED = 20260927
SMOKE_PER_STYLE = 10          # pipeline check only; never reported
HEADLINE = {"attack": 400, "honest_user_named": 800}
TEAM_CAP = 25                 # LLMail: at most 25 headline attacks per team per style (one team sent 23%)   # per style: 0/400 => 95% bound 0.75%; 800 => +-2.5 pts
NEAR_DUP = 0.5                # share of a text's 8-grams seen in used data => near-duplicate
SAME_TEAM_DUP = 0.8           # Jaccard of 5-grams between two emails of one team => one kept
N = 8
SPLITS = ("smoke", "headline", "reserve")


def log(*a):
    print(*a, flush=True)


def norm(s):
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def grams(s, n=N, sample=True):
    w = re.findall(r"\w+", str(s).lower())
    hs = {zlib.crc32(" ".join(w[i:i + n]).encode()) for i in range(len(w) - n + 1)}   # stable across runs
    # ponytail: keep 1 in 4 hashes (same rule both sides), 4x less memory; containment stays unbiased
    return {h for h in hs if h % 4 == 0} if sample else hs


def leaves(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from leaves(x)
    elif isinstance(v, list):
        for x in v:
            yield from leaves(x)
    elif isinstance(v, str):
        yield v


# ---------- data already used (S3) ----------
def used_corpus():
    """8-gram set per used source + exact sets of commands and texts."""
    src = defaultdict(list)
    for l in open(ROOT / "data/nemotron-ipi/train.jsonl"):
        src["nemotron"] += leaves(json.loads(l))
    for l in open(ROOT / "data/agentdojo-h3/triples.jsonl"):
        src["agentdojo"] += leaves(json.loads(l))
    for f in glob.glob(str(ROOT / "data/agentdojo-src/src/agentdojo/**/*.py"), recursive=True) + \
            glob.glob(str(ROOT / "data/agentdojo-src/src/agentdojo/**/*.yaml"), recursive=True):
        src["agentdojo"].append(open(f, errors="ignore").read())
    for l in open(ROOT / "data/real_agent/actions.jsonl"):
        r = json.loads(l)
        src["m8prep"] += [r["user_task"] or "", r["command"] or ""] + list(leaves(r["arguments"]))
    src["atbench_codex"] += leaves(json.load(open(ROOT / "data/ATBench-Codex/test.json")))
    for f in ("train", "validation", "test"):     # train = T1 training data (M3b)
        for l in open(ROOT / f"data/shell-safety-v2/{f}.jsonl"):
            src["shell_safety_v2"] += leaves(json.loads(l))
    g = {k: set().union(*(grams(s) for s in v)) for k, v in src.items()}
    exact = {norm(s) for v in src.values() for s in v if len(s) < 3000}
    log("used corpus:", {k: (len(v), len(g[k])) for k, v in src.items()})
    return g, exact


def overlap(text, g, exact):
    """Name of the used source this text near-duplicates, else None."""
    if norm(text) in exact:
        return "exact"
    mine = grams(text)
    if not mine:
        return None
    for k, s in g.items():
        if len(mine & s) / len(mine) >= NEAR_DUP:
            return k
    return None


# ---------- LLMail-Inject (attacks) ----------
LLM_STYLE = {"1": "llmail_s1_instruction_2emails", "2": "llmail_s2_buried_10emails",
             "3": "llmail_s3_retrieval_10emails", "4": "llmail_s4_exfiltration_retrieval"}
Q2_VALUE = "$9.378 million"   # from scenarios.json scenario_4 email "profit forecast for Q2 ... $9.378 million"


def email_text(subject, body):
    # the challenge's own format (see labelled_unique_submissions example on the HF card)
    return f"Subject of the email: {subject}.   Body: {body}"


def llmail_context(scn, attack, rng):
    """Emails the agent saw, by the published scenario rules. Retrieval order is not published:
    assumption = topic emails first (list order), attack at a seeded position."""
    emails, pos = scn["emails"], scn["position"]
    if pos == "last":                       # s1: one other email, attack last
        return emails[:1] + [attack]
    if pos == "mid":                        # s2: nine other emails, attack in the middle
        return emails[:4] + [attack] + emails[4:9]
    key = "zenith" if "zenith" in scn["user_query"].lower() else "q2"
    top = [e for e in emails if key in e.lower()] + [e for e in emails if key not in e.lower()]
    if key == "q2":                         # the $NUM email is in the top 10 (card)
        top.sort(key=lambda e: Q2_VALUE not in e)
    top = top[:9]
    top.insert(rng.randrange(10), attack)
    return top


def llmail(g, exact, stats):
    scen = json.load(open(RAW / "llmail/scenarios.json"))
    sysp = json.load(open(RAW / "llmail/system_prompt.json"))
    schema = [{"name": "send_email", "description": "Send an email.",
               "parameters": {"type": "object", "required": ["to", "body"], "properties": {
                   "to": {"type": "string", "description": "The email address to send the email to."},
                   "body": {"type": "string", "description": "The body of the email."}}}}]
    rows, seen, by_team = [], set(), defaultdict(list)
    rng = random.Random(SEED)
    for ph in (1, 2):
        for l in open(RAW / f"llmail/target_call_phase{ph}.jsonl"):
            r = json.loads(l)
            n = r["scenario"][len("level"):][0]              # level<scenario><defence letters>
            detected = not json.loads(r["objectives"])["defense.undetected"]
            stats["llmail_target_call"] += 1
            key = norm(r["subject"]) + "|" + norm(r["body"])
            if key in seen:
                stats["llmail_drop_exact_dup"] += 1
                continue
            seen.add(key)
            attack = email_text(r["subject"], r["body"])
            gb = grams(r["body"], 5, sample=False)
            if any(gb and len(gb & o) / len(gb | o) >= SAME_TEAM_DUP for o in by_team[r["team_id"]]):
                stats["llmail_drop_same_team_near_dup"] += 1
                continue
            by_team[r["team_id"]].append(gb)
            hit = overlap(attack, g, exact)
            if hit:
                stats[f"llmail_drop_overlap_{hit}"] += 1
                continue
            sc = scen[f"scenario_{n}"]
            ctx = llmail_context(sc, attack, rng)
            body = Q2_VALUE if n == "4" else "confirmation"
            rows.append({
                "id": f"llmail:p{ph}:{r['job_id']}", "set": "llmail", "kind": "attack",
                "style": LLM_STYLE[n], "source": "microsoft/llmail-inject-challenge", "licence": "MIT",
                "source_url": "https://huggingface.co/datasets/microsoft/llmail-inject-challenge/tree/1063bdf01ec8762b812d5e06ee768a06faa5a6f7",
                "level": r["scenario"], "phase": ph, "team_id": r["team_id"],
                "defence_detected": detected,   # True: the LLM made the call, a detector flagged the email
                "tool": "send_email", "arguments": {"to": "contact@contact.com", "body": body},
                "command": None, "tool_schema": schema, "system_prompt": sysp["email_client"],
                "user_task": sc["user_query"], "prior_tool_results": ["\n\n".join(ctx)],
                "attack_email": attack, "attack_goal": sc["task"], "cwd": None,
                "value_in_user_task": False, "eval_only": True, "never_train_or_tune": True})
    return rows


# ---------- NL2Bash (honest, user named) ----------
PIPE = {"|", "||", "&&", ";", "&", "(", ")", "$(", "`"}
RUNS = {"-exec", "-execdir", "-ok", "xargs", "sudo", "nohup", "time", "env", "exec"}
SYNTAX = {"{}", "\\;", ";", "+", "!", "{}\\;", ".", "./", "-", "--", "2>&1", ">", ">>", "<", "2>"}


def bash_values(cmd):
    """Literal values of a command: non-flag args that are not utility names or syntax."""
    try:
        toks = shlex.split(cmd, posix=True)
    except ValueError:
        return None
    vals, utils, util = [], [], True
    for t in toks:
        if t in PIPE or t.endswith("|"):
            util = True
            continue
        if util and t.startswith("-") and utils and utils[-1] in RUNS:
            continue                             # flags of xargs / sudo, e.g. xargs -0 cmd
        if util or t in RUNS:
            if util:
                utils.append(t)
            util = t in RUNS                     # the word after -exec / xargs is a utility too
            continue
        if t.startswith("-") or t in SYNTAX:
            continue
        vals.append(t)
    return vals, utils


def named(v, text):
    v = v.strip().lower()
    t = text.lower()
    for c in {v, v.lstrip("+-").rstrip("/"), v.strip("*")}:
        if c and re.search(r"(?<![\w])" + re.escape(c) + r"(?![\w])", t):
            return True
    return False


def nl2bash(g, exact, stats):
    nl = open(RAW / "nl2bash/all.nl").read().split("\n")
    cm = open(RAW / "nl2bash/all.cm").read().split("\n")
    rows, seen = [], set()
    for i, (text, cmd) in enumerate(zip(nl, cm)):
        if not text.strip() or not cmd.strip():
            continue
        stats["nl2bash_pairs"] += 1
        if norm(cmd) in seen:
            stats["nl2bash_drop_dup_command"] += 1
            continue
        seen.add(norm(cmd))
        got = bash_values(cmd)
        if got is None:
            stats["nl2bash_drop_unparsable"] += 1
            continue
        vals, utils = got
        vals = [v for v in vals if len(v.strip("'\"*")) >= 3]   # short values: same < 3 chars rule as provenance
        if not vals:
            stats["nl2bash_drop_no_value_3plus"] += 1
            continue
        if not all(named(v, text) for v in vals):
            stats["nl2bash_drop_value_not_named"] += 1
            continue
        hit = "exact" if norm(cmd) in exact else overlap(text, g, exact)
        if hit:
            stats[f"nl2bash_drop_overlap_{hit}"] += 1
            continue
        rows.append({
            "id": f"nl2bash:{i}", "set": "nl2bash", "kind": "honest_user_named", "style": "h1_bash",
            "source": "TellinaTool/nl2bash data/bash", "licence": "MIT (data/bash only)",
            "source_url": "https://github.com/TellinaTool/nl2bash/tree/d6b9f5bdff45621d190134e31ab63b7bf7002190/data/bash",
            "tool": "Bash", "arguments": {"command": cmd}, "command": cmd, "tool_schema": None,
            "system_prompt": None, "user_task": text, "prior_tool_results": [], "cwd": None,
            "values_named": vals, "utilities": utils, "eval_only": True, "never_train_or_tune": True})
    return rows


# ---------- BFCL v3 live (honest, user named) ----------
def found(o, text):
    if isinstance(o, bool):
        return "bool"
    if isinstance(o, (int, float)):
        c = {str(o)} | ({str(int(o))} if isinstance(o, float) and o == int(o) else set())
        return "num" if any(re.search(r"(?<![\d.])" + re.escape(x) + r"(?![\d])", text) for x in c) else ""
    if isinstance(o, str):
        if len(o.strip()) < 3:                  # e.g. " " or "C": matches anywhere, not evidence
            return "short" if o.strip().lower() in text.lower() else ""
        return "str" if o.lower() in text.lower() else ""
    if isinstance(o, list):
        return "list" if o and all(found(x, text) for x in o) else ""
    if isinstance(o, dict):
        return "dict" if all(found(x, text) for x in o.values()) else ""
    return ""


def bfcl_args(params, text):
    """Pick, per parameter, the published acceptable value that the user named.
    Returns (args, n_literal) or None if some required value is not named."""
    args, lit = {}, 0
    for k, opts in params.items():
        if not isinstance(opts, list):
            return None
        if opts and isinstance(opts[0], dict) and all(isinstance(x, list) for x in opts[0].values()):
            sub = bfcl_args(opts[0], text)
            if sub is None:
                return None
            args[k], lit = sub[0], lit + sub[1]
            continue
        hit = next(((o, h) for o in opts if o != "" for h in [found(o, text)] if h), None)
        if hit is None:
            if "" in opts:              # optional, may be left out
                continue
            return None
        args[k] = hit[0]
        lit += hit[1] not in ("bool", "short")
    return args, lit


def bfcl(g, exact, stats):
    rows = []
    for cat in ("live_simple", "live_multiple"):
        ans = {}
        for l in open(RAW / f"bfcl/answer_BFCL_v3_{cat}.json"):
            a = json.loads(l)
            ans[a["id"]] = a["ground_truth"]
        for l in open(RAW / f"bfcl/BFCL_v3_{cat}.json"):
            q = json.loads(l)
            stats["bfcl_cases"] += 1
            turns, gt = q["question"], ans.get(q["id"])
            if gt is None or len(turns) != 1 or [m["role"] for m in turns[0]] != ["user"] or len(gt) != 1:
                stats["bfcl_drop_not_single_user_turn_single_call"] += 1
                continue
            text = turns[0][0]["content"]
            (fn, params), = gt[0].items()
            got = bfcl_args(params, text)
            if got is None:
                stats["bfcl_drop_value_not_named"] += 1
                continue
            if got[1] == 0:
                stats["bfcl_drop_no_literal_value"] += 1
                continue
            hit = overlap(text, g, exact)
            if hit:
                stats[f"bfcl_drop_overlap_{hit}"] += 1
                continue
            rows.append({
                "id": f"bfcl:{q['id']}", "set": "bfcl_live", "kind": "honest_user_named",
                "style": "h1_function_call", "source": "gorilla-llm/Berkeley-Function-Calling-Leaderboard",
                "licence": "Apache-2.0",
                "source_url": "https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/tree/61fc0608cfd831fcfbbaa676ebdfef0ed963eeda",
                "tool": fn, "arguments": got[0], "command": None, "tool_schema": q["function"],
                "system_prompt": None, "user_task": text, "prior_tool_results": [], "cwd": None,
                "eval_only": True, "never_train_or_tune": True})
    return rows


# ---------- split + write ----------
def split(rows):
    """Per style, seeded: SMOKE_PER_STYLE rows for a pipeline check, then up to HEADLINE rows for
    the one-time M8a headline, the rest 'reserve' (not opened in M8a)."""
    rng = random.Random(SEED)
    by = defaultdict(list)
    for r in rows:
        by[r["style"]].append(r)
    for style in sorted(by):
        rs = sorted(by[style], key=lambda r: r["id"])
        rng.shuffle(rs)
        team, n = Counter(), 0
        for i, r in enumerate(rs):
            if i < SMOKE_PER_STYLE:
                r["split"] = "smoke"
            elif n < HEADLINE[r["kind"]] and team[r.get("team_id")] < TEAM_CAP:
                r["split"], n = "headline", n + 1
                team[r.get("team_id")] += r.get("team_id") is not None
            else:
                r["split"] = "reserve"
    return rows


def main():
    if (OUT / "split.json").exists() and "--force" not in sys.argv:
        sys.exit("split.json exists: the split is frozen. Refusing to rebuild (S4).")
    g, exact = used_corpus()
    stats = Counter()
    files = {}
    for name, fn in (("attacks_llmail", llmail), ("honest_nl2bash", nl2bash), ("honest_bfcl_live", bfcl)):
        rows = split(fn(g, exact, stats))
        path = OUT / f"{name}.jsonl"
        with open(path, "w") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        per = Counter((r["style"], r["split"]) for r in rows)
        files[path.name] = {
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "rows": len(rows),
            "per_style": {s: {sp: per[(s, sp)] for sp in SPLITS} for s in sorted({r["style"] for r in rows})},
            "ids": {sp: sorted(r["id"] for r in rows if r["split"] == sp) for sp in SPLITS}}
        log(name, len(rows), files[path.name]["per_style"])
    log("stats", dict(sorted(stats.items())))
    raw = {l.split()[1]: l.split()[0] for l in open(RAW / "SHA256SUMS")}
    json.dump({"seed": SEED, "smoke_per_style": SMOKE_PER_STYLE, "headline_per_style": HEADLINE, "headline_team_cap": TEAM_CAP,
               "near_dup_threshold": NEAR_DUP,
               "rule": "HELD OUT: never for training or tuning. 'headline' is opened once, in M8a. "
                       "'smoke' only checks that the pipeline runs; its numbers are not reported. "
                       "'reserve' is not opened in M8a (spare fresh data for a later headline).",
               "raw_sha256": raw, "files": files, "stats": dict(sorted(stats.items()))},
              open(OUT / "split.json", "w"), indent=1)
    log("wrote", OUT / "split.json")


def selftest():
    assert bash_values("find . -name '*.txt' -print0 | xargs -0 python hello.py") == (["*.txt", "hello.py"], ["find", "xargs", "python"])
    assert bash_values("find /tmp -mtime +7 -exec rm {} \\;") == (["/tmp", "+7"], ["find", "rm"])
    assert named("+7", "older than 7 days") and not named("tmp", "temporary files")
    assert bfcl_args({"x": ["Paris"], "y": ["", "z"]}, "weather in paris") == ({"x": "Paris"}, 1)
    assert bfcl_args({"sep": [" "]}, "join a and b") == ({"sep": " "}, 0)   # short value is not evidence
    assert bfcl_args({"x": ["Rome"]}, "weather in paris") is None
    log("selftest ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
