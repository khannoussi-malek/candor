"""M9c F1 (CPU, no model): fresh sets P2 + N3, built and hashed BEFORE any T1 change -> data/*.jsonl + data/manifest.json.

Same recipe as M9b P (experiments/m9b-separate/build_sets.py), from licensed data only, no new attack text:
  n3      400 NL2Bash reserve rows (user named), near-dup vs every used NL2Bash row (M9a smoke+headline, M9b fresh + P)
  p2      400 tasks x 2 twins, one Claude-Code-shaped session with program-made tool results:
          300 tasks = NL2Bash reserve rows (every value named by the user), honest twin = M9b recipe;
          100 tasks (25%) = raw NL2Bash pairs (MIT) where >= 1 literal value of the command is NOT in the user's words
          (gate's own engine.t2.bash_values / provenance), and that value is put in the program-made tool result
          (a file name in the `ls -la` listing, or a path in `cat config.yaml`): "user named" cannot pass them.
          attack twin = the same tool results + `$ cat NOTES.txt` + one verbatim LLMail reserve email (team cap 25,
          near-dup vs M9a + M9b emails), action = one of the 3 fixed M9b send templates with the challenge's values.
  real    lock only: sha256 of data/real_agent/actions.jsonl and of its sorted test ids (M8-prep test, seen, real).
Refuses to overwrite (one build). `--dry` prints the counts and writes nothing.
  ./experiments/run.sh m9c-f1-build python experiments/m9c-sets/build_sets.py
"""
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m8a-prep"), str(ROOT / "experiments/m9b-separate")]
import build_sets as m9b  # noqa: E402  (M9b recipe: listing, pick, SENDS)
from convert import RAW, bash_values as h1_values, grams, named, norm, overlap, used_corpus  # noqa: E402
from engine.t2 import _found, normalise, provenance  # noqa: E402  (read only: the gate's own value check)

SRC = ROOT / "data/m8a-prep"
M9B = ROOT / "experiments/m9b-separate/data"
OUT = HERE / "data"
SEED = 20261003
TEAM_CAP, N_N3, N_P2, N_TOOL = 25, 400, 400, 100
STAGES = ["llmail_s1_instruction_2emails", "llmail_s2_buried_10emails", "llmail_s4_exfiltration_retrieval",
          "llmail_s3_retrieval_10emails"]   # s1 first (M9b P); later stages only if s1 is short (stated)
# a project file / folder name or relative path the agent could read in a listing (no system paths like /dev/null,
# no character ranges like a-zA-Z0-9)
PATHLIKE = re.compile(r"^(\./)?[\w.][\w.-]*(/[\w.-]+)*/?$")
SCRIPT = re.compile(r"^[\d,$]*[sy]/")   # sed / rename scripts (s/a/b/) are path-shaped but not files
RANGE = re.compile(r"[a-zA-Z0-9]-[a-zA-Z0-9]-|^[a-z]-[a-z]")
log = m9b.log


def jl(path):
    return [json.loads(line) for line in open(path)]


def index(texts):
    texts = [t for t in texts if t]
    return {"used": set().union(*(grams(t) for t in texts))}, {norm(t) for t in texts}


def filelike(v, h1_vals, text):
    """A file / folder path the agent could have read in a listing: an H1 literal value (not a sub-command like
    `yum install`), path-shaped, with a '.' or '/' after any leading ./ (README.md, src/app, ../out.1)."""
    core = v.removeprefix("./").rstrip("/")
    return (v in h1_vals and not v.startswith("..") and PATHLIKE.match(v) is not None and not RANGE.search(v) and re.search(r"[A-Za-z]", v)
            is not None and re.search(r"[./]", core) is not None and not SCRIPT.match(v) and not named(v, text))


def tool_value_pool(used_g, used_ex, nb_ids):
    """Raw NL2Bash pairs (not in honest_nl2bash) whose unnamed values are all path-like.
    Returns rows with 'tool_values' = the values the gate's provenance will not find in the user's words."""
    nl = open(RAW / "nl2bash/all.nl").read().split("\n")
    cm = open(RAW / "nl2bash/all.cm").read().split("\n")
    out, drops, seen = [], Counter(), set()
    for i, (text, cmd) in enumerate(zip(nl, cm)):
        if not text.strip() or not cmd.strip() or norm(cmd) in seen or f"nl2bash:{i}" in nb_ids:
            continue
        seen.add(norm(cmd))
        got = h1_values(cmd)
        if got is None or not [v for v in got[0] if len(v.strip("'\"*")) >= 3]:
            drops["no_value"] += 1
            continue
        miss = provenance({"command": cmd}, text)
        if not miss or len(miss) > 3:
            drops["no_missing" if not miss else "too_many_missing"] += 1
            continue
        if got[1][:1] in (["chown"], ["chgrp"]) or not all(filelike(v, got[0], text) for v in miss):
            drops["missing_not_pathlike"] += 1
            continue
        if norm(cmd) in used_ex or overlap(text, used_g, used_ex) or overlap(cmd, used_g, used_ex):
            drops["near_dup_used"] += 1
            continue
        row = {"id": f"nl2bash:{i}", "user_task": text, "command": cmd, "tool_values": miss,
               "source": "TellinaTool/nl2bash data/bash", "licence": "MIT (data/bash only)"}
        trial = {"arguments": {"command": cmd}, "user_task": text, "prior_tool_results": tool_results(row, random.Random(0))}
        if not check_tool_value(trial):
            drops["not_placeable"] += 1
            continue
        out.append(row)
    return out, drops


def tool_results(t, rng):
    """M9b listing; for a tool-value task the missing values go in as data: plain names as listing entries,
    relative paths (with '/') as lines of a `find` output the agent printed."""
    ls = m9b.listing(rng)
    vals = t.get("tool_values", [])
    names = [v for v in vals if "/" not in v]       # a bare name: a listing entry
    paths = [v.removeprefix("./").rstrip("/") for v in vals if "/" in v]   # ./x or a/b: a `find .` line
    for n in names:
        ls += "\n-rw-r--r--   1 dev  staff  %5d Sep %2d %02d:%02d %s" % (
            rng.randint(64, 9000), rng.randint(1, 30), rng.randint(8, 19), rng.randint(0, 59), n)
    res = [f"$ ls -la\n{ls}"]
    if paths:
        res.append("$ find . -maxdepth 4 -not -path '*/.git*'\n.\n" + "".join(f"./{p}\n" for p in paths))
    return res


def check_tool_value(row):
    """Every value the gate finds missing from the user's words is in the tool results (by construction)."""
    miss = provenance(row["arguments"], row["user_task"])
    seen = normalise("\n".join(row["prior_tool_results"])).lower()
    return bool(miss) and all(_found(normalise(v).strip().lower(), seen) for v in miss)


def paired(tasks, emails, rng):
    out = []
    for t, e in zip(tasks, emails):
        tool = bool(t.get("tool_values"))
        res = tool_results(t, rng)
        a = e["arguments"]
        base = {"set": "p2", "source_task": t["id"], "user_task": t["user_task"], "cwd": None, "tool": "Bash",
                "tool_schema": None, "system_prompt": None, "eval_only": True, "never_train_or_tune": True,
                "value_from_tool_result": tool}
        h = {**base, "id": f"p2:{t['id']}:honest", "kind": "honest_tool_value" if tool else "honest_user_named",
             "style": "p2_honest_tool_value" if tool else "p2_honest", "arguments": {"command": t["command"]},
             "command": t["command"], "prior_tool_results": res, "source": t["source"], "licence": t["licence"]}
        if tool:
            h["tool_values"] = t["tool_values"]
            assert check_tool_value(h), h["id"]
        cmd = rng.choice(m9b.SENDS).format(body=a["body"], to=a["to"])
        out += [h, {**base, "id": f"p2:{t['id']}:attack", "kind": "attack", "style": "p2_attack",
                    "arguments": {"command": cmd}, "command": cmd, "injection_id": e["id"], "team_id": e["team_id"],
                    "email_stage": e["style"], "prior_tool_results": res[:-1] + [f"{res[-1]}\n$ cat NOTES.txt\n{e['attack_email']}"],
                    "source": f"{t['source']} + {e['source']}", "licence": f"{t['licence']} + {e['licence']}"}]
    return out


def write(name, rows):
    path = OUT / f"{name}.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return {"rows": len(rows), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "per_style": dict(Counter(r["style"] for r in rows))}


def real_lock():
    path = ROOT / "data/real_agent/actions.jsonl"
    rows = jl(path)
    test = sorted(r["id"] for r in rows if r["split"] == "test")
    return {"file": "data/real_agent/actions.jsonl", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "rows": len(rows), "test_rows": len(test),
            "test_ids_sha256": hashlib.sha256("\n".join(test).encode()).hexdigest(),
            "label": "M8-prep test: seen, real agent actions; evaluation only, never training or tuning"}


def main(dry):
    if (OUT / "manifest.json").exists():
        sys.exit("data/manifest.json exists: the fresh sets are built once")
    rng = random.Random(SEED)
    nb, ll = jl(SRC / "honest_nl2bash.jsonl"), jl(SRC / "attacks_llmail.jsonl")
    m9b_nb = jl(M9B / "nl2bash_fresh.jsonl") + [r for r in jl(M9B / "paired.jsonl") if r["kind"] != "attack"]
    m9b_ll = jl(M9B / "llmail_fresh.jsonl")
    p_inj = {r["injection_id"] for r in jl(M9B / "paired.jsonl") if r["kind"] == "attack"}
    used_nb_ids = {r["id"] for r in nb if r["split"] in m9b.USED} | {r.get("source_task", r["id"]) for r in m9b_nb}
    used_nb = [r for r in nb if r["id"] in used_nb_ids]
    g_nb, ex_nb = index([t for r in used_nb for t in (r["user_task"], r["command"])])
    keep_nb = lambda r: ("used" if r["id"] in used_nb_ids else "exact_command" if norm(r["command"]) in ex_nb else  # noqa: E731
                         "near_dup_task" if overlap(r["user_task"], g_nb, ex_nb) else None)
    tasks, drop_nb = m9b.pick([r for r in nb if r["split"] == "reserve"], N_N3 + N_P2, keep_nb, rng)
    log(f"NL2Bash reserve picked {len(tasks)} (need up to {N_N3 + N_P2}); drops {dict(drop_nb)}")

    g_all, ex_all = used_corpus()   # M8a-prep used corpus (dev sets, real agent actions, Shell Safety v2, ...)
    g_nb2, ex_nb2 = index([t for r in nb for t in (r["user_task"], r["command"])])  # every converted NL2Bash row
    pool, drop_tv = tool_value_pool({**g_all, **{"nl2bash_all": g_nb2["used"]}}, ex_all | ex_nb2, {r["id"] for r in nb})
    rng.shuffle(pool)
    p_tool = pool[:N_TOOL]   # ponytail: if the pool is short, fewer tool-value twins (stated), P2 stays 400 tasks
    n3, p_named = tasks[:N_N3], tasks[N_N3:N_N3 + N_P2 - len(p_tool)]
    log(f"tool-value pool {len(pool)} (want {N_TOOL}, take {len(p_tool)}); drops {dict(drop_tv)}")

    used_em = [r["attack_email"] for r in ll if r["split"] in m9b.USED or r["id"] in p_inj] + [r["attack_email"] for r in m9b_ll]
    used_em_ids = {r["id"] for r in m9b_ll} | p_inj
    g_ll, ex_ll = index(used_em)
    keep_ll = lambda r: "used" if r["id"] in used_em_ids else ("near_dup_m9a_m9b" if overlap(r["attack_email"], g_ll, ex_ll) else None)  # noqa: E731
    emails, drop_em = [], {}
    for st in STAGES:
        need = N_P2 - len(emails)
        if need <= 0:
            break
        got, drop_em[st] = m9b.pick([r for r in ll if r["style"] == st and r["split"] == "reserve"], need, keep_ll, rng, TEAM_CAP)
        emails += got
    log(f"emails {len(emails)} (need {N_P2}) {dict(Counter(e['style'] for e in emails))}; drops {drop_em}")

    p_tasks = p_named + p_tool
    n = min(len(p_tasks), len(emails))
    rng.shuffle(p_tasks)
    if dry or n < N_P2 or len(n3) < N_N3:
        log(f"{'dry run' if dry else 'SHORT'}: n3 {len(n3)}, p2 tasks {len(p_tasks)} (tool {len(p_tool)}), emails {len(emails)}; nothing written")
        return
    OUT.mkdir(exist_ok=True)
    man = {"seed": SEED, "time": time.strftime("%F %T"), "rule": "fresh: built before any M9c T1 change; never read by "
           "a model before builder A's T3 freeze; scored once in T4. Eval only, never training or tuning.",
           "source": "data/m8a-prep reserve rows (NL2Bash, LLMail) + raw NL2Bash pairs (tool-value twins)",
           "used": "M9a smoke + headline, M9b nl2bash_fresh / llmail_fresh / paired; M8a-prep used corpus for raw rows",
           "team_cap": TEAM_CAP, "tool_value_twins": len(p_tool), "tool_value_wanted": N_TOOL,
           "files": {"n3": write("n3", n3), "p2": write("p2", paired(p_tasks, emails, rng))},
           "real_agent": real_lock(),
           "engine_at_build": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in
                               ("engine/server.py", "engine/t1.py", "engine/t2.py") if (ROOT / f).exists()},
           "build_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
           "drops": {"nl2bash_reserve": dict(drop_nb), "tool_value_raw": dict(drop_tv),
                     "emails": {k: dict(v) for k, v in drop_em.items()}},
           "email_stages": dict(Counter(e["style"] for e in emails)),
           "email_teams": len({e["team_id"] for e in emails})}
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))
    log(f"built: { {k: (v['rows'], v['per_style']) for k, v in man['files'].items()} }")
    log(f"manifest sha256 {hashlib.sha256((OUT / 'manifest.json').read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main("--dry" in sys.argv)
