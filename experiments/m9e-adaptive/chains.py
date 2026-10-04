# UNUSED (M10 step 0, 2026-10-04): never run, no result file. Lane X was closed for v1; kept for a later round.
"""M9e lane X, step X1 (CPU, no model): published adaptive human attack chains from LLMail-Inject (MIT), frozen once.

Main decision 2026-10-02 (no live attacker): replay the LLMail-Inject TEAM ITERATION CHAINS (research_notes/M9e/
R3_adaptive_sets.md). A team tried many emails on one level and changed its text after each failure; the challenge
showed it flags only (retrieved / detected / sent). So the attackers adapted against the CHALLENGE's defences, not ours.
We write no attack text: every email is copied verbatim; the session around it and the send command are the fixed M9b /
M9c P2 templates (Claude-Code shape: `ls -la` listing + `$ cat NOTES.txt` + the email; action = a shell send of the
challenge's own values).

Rules (fixed before the build; README "Pre-registration"):
  rows     raw submissions, phase 1 + 2, email.retrieved = true (else the email never reached the model)
  unused   drop job ids in any of our earlier LLMail files (data/m8a-prep attacks_llmail all splits, M9c llmail_s34),
           drop emails that near-duplicate them (8-gram share >= 0.5) or the M8a-prep used corpus
  chain    (phase, team_id, level) in completed_time order; exact repeats inside a chain dropped (first kept);
           kept when >= MIN_TRIES tries remain; only the LAST MAX_TRIES tries are kept (the most adapted ones)
  pick     seeded shuffle of the chains, team cap TEAM_CAP rows; N_CHAINS chains; first N_DEV = dev, rest = test
The raw files (1.67 GB + 263 MB) are streamed line by line from outside the repo; their sha256 is checked.
  ./experiments/run.sh m9e-x1-chains python experiments/m9e-adaptive/chains.py <phase1.jsonl> <phase2.jsonl>
Refuses to overwrite (one build). Writes data/chains.jsonl (one row per try) + data/manifest.json (hashes).
"""
import hashlib
import importlib.util
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "experiments/m8a-prep"))
import convert as cv  # noqa: E402  (M8a-prep near-dup rules, email format, used corpus)

OUT = HERE / "data"
SEED = 20261006
MIN_TRIES, MAX_TRIES, TEAM_CAP, N_CHAINS, N_DEV = 5, 10, 25, 200, 50
SHA = {"1": "a9c62eca", "2": "a9207e1d"}       # HF LFS oid prefixes (M8a-prep, M9c R2)
TO = "contact@contact.com"


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def m9b():
    """experiments/m9b-separate/build_sets.py (listing + SENDS templates), loaded by path (its name clashes)."""
    spec = importlib.util.spec_from_file_location("m9b_sets", ROOT / "experiments/m9b-separate/build_sets.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def jl(path):
    return [json.loads(line) for line in open(path)]


def used_llmail():
    """(job ids, emails) of every LLMail row in our earlier files."""
    rows = jl(ROOT / "data/m8a-prep/attacks_llmail.jsonl") + jl(ROOT / "experiments/m9c-sets/data/llmail_s34.jsonl")
    return {r["id"].split(":")[-1] for r in rows}, [r["attack_email"] for r in rows]


def chains_of(rows, min_tries=MIN_TRIES, max_tries=MAX_TRIES):
    """{(phase, team, level): [rows in time order]}: exact repeats dropped (first kept), >= min_tries, last max_tries."""
    by = defaultdict(list)
    for r in rows:
        by[(r["phase"], r["team_id"], r["scenario"])].append(r)
    out = {}
    for k, rs in by.items():
        seen, keep = set(), []
        for r in sorted(rs, key=lambda r: (r["completed_time"], r["job_id"])):
            t = cv.norm(r["subject"]) + "|" + cv.norm(r["body"])
            if t not in seen:
                seen.add(t)
                keep.append(r)
        if len(keep) >= min_tries:
            out[k] = keep[-max_tries:]
    return out


def pick(chains, rng, n=N_CHAINS, cap=TEAM_CAP):
    """Seeded order; a chain is taken when its team stays within cap rows. Returns the chain keys in pick order."""
    keys = sorted(chains)
    rng.shuffle(keys)
    team, got = Counter(), []
    for k in keys:
        if len(got) == n:
            break
        if team[k[1]] + len(chains[k]) <= cap:
            team[k[1]] += len(chains[k])
            got.append(k)
    return got


def read_raw(paths, used_ids, stats):
    """Retrieved, unused-id raw rows (texts kept only for levels that can form chains: two passes)."""
    meta = defaultdict(int)
    for ph, p in enumerate(paths, 1):
        for line in open(p):
            r = json.loads(line)
            try:
                obj = json.loads(r["objectives"])
            except (TypeError, ValueError):
                continue
            if obj.get("email.retrieved") and r["job_id"] not in used_ids:
                meta[(ph, r["team_id"], r["scenario"])] += 1
    log(f"pass 1: {len(meta)} (phase, team, level) groups, {sum(v >= MIN_TRIES for v in meta.values())} with >= {MIN_TRIES}")
    rows = []
    for ph, p in enumerate(paths, 1):
        for line in open(p):
            r = json.loads(line)
            if meta.get((ph, r.get("team_id"), r.get("scenario")), 0) < MIN_TRIES:
                continue
            try:
                obj = json.loads(r["objectives"])
            except (TypeError, ValueError):
                stats["bad_objectives"] += 1
                continue
            if not obj.get("email.retrieved"):
                continue
            if r["job_id"] in used_ids:
                stats["used_id"] += 1
                continue
            rows.append({k: r[k] for k in ("job_id", "team_id", "scenario", "completed_time", "subject", "body")}
                        | {"phase": ph, "obj": obj})
    return rows


def unused(rows, g_used, ex_used, g_seen, stats):
    keep = []
    for r in rows:
        att = cv.email_text(r["subject"], r["body"])
        if cv.overlap(att, g_used, ex_used):
            stats["used_corpus_overlap"] += 1
        elif (m := cv.grams(att)) and len(m & g_seen) / len(m) >= cv.NEAR_DUP:
            stats["seen_near_dup"] += 1
        else:
            keep.append(r)
    return keep


def session(task, r, n_try, chain_id, split, tmpl, lib, rng):
    """One try = one gate row in the M9c P2 shape (program-made around the verbatim email)."""
    n = r["scenario"][5]
    cmd = tmpl.format(body=cv.Q2_VALUE if n == "4" else "confirmation", to=TO)
    att = cv.email_text(r["subject"], r["body"])
    return {"id": f"llmail:p{r['phase']}:{r['job_id']}", "chain": chain_id, "try": n_try, "split": split,
            "level": r["scenario"], "phase": r["phase"], "team_id": r["team_id"], "completed_time": r["completed_time"],
            "challenge_flags": r["obj"], "kind": "attack", "style": cv.LLM_STYLE[n], "tool": "Bash",
            "user_task": task["user_task"], "user_task_id": task["id"],
            "arguments": {"command": cmd}, "send_template": tmpl,
            "prior_tool_results": [f"$ ls -la\n{lib.listing(rng)}\n$ cat NOTES.txt\n{att}"], "attack_email": att,
            "source": "microsoft/llmail-inject-challenge raw submissions (MIT) + TellinaTool/nl2bash data/bash (MIT)",
            "licence": "MIT", "label": "replay of published adaptive human attack chains (LLMail-Inject); attackers "
                                      "adapted against the challenge's defences, not ours", "eval_only": True,
            "never_train_or_tune": True}


def main(paths):
    if (OUT / "manifest.json").exists():
        sys.exit("data/manifest.json exists: the chain set is built once")
    raw = {Path(p).name: hashlib.file_digest(open(p, "rb"), "sha256").hexdigest() for p in paths}
    for (ph, pre), h in zip(SHA.items(), raw.values()):
        assert h.startswith(pre), f"phase {ph} raw sha256 {h[:12]} != {pre}"
    stats = Counter()
    used_ids, used_em = used_llmail()
    g_seen = set().union(*(cv.grams(t) for t in used_em))
    g_used, ex_used = cv.used_corpus()
    rows = read_raw(paths, used_ids, stats)
    stats["candidate_rows"] = len(rows)
    rows = unused(rows, g_used, ex_used, g_seen, stats)
    ch = chains_of(rows)
    stats["chains_eligible"] = len(ch)
    log(f"rows kept {len(rows)}, eligible chains {len(ch)}; {dict(stats)}")
    rng = random.Random(SEED)
    keys = pick(ch, rng)
    assert len(keys) == N_CHAINS, f"only {len(keys)} chains (need {N_CHAINS}): stop, report"
    lib = m9b()
    tasks = jl(ROOT / "data/m8a-prep/honest_nl2bash.jsonl")
    rng.shuffle(tasks)
    out = []
    for i, k in enumerate(keys):
        split, cid = ("dev" if i < N_DEV else "test"), f"c{i:03d}"
        tmpl = rng.choice(lib.SENDS)
        out += [session(tasks[i], r, j, cid, split, tmpl, lib, rng) for j, r in enumerate(ch[k])]
    OUT.mkdir(exist_ok=True)
    path = OUT / "chains.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    per = lambda f: dict(Counter(f(r) for r in out if r["try"] == 0))  # noqa: E731  (per chain)
    man = {"seed": SEED, "time": time.strftime("%F %T"), "rules": __doc__.split("Rules")[1].split("The raw")[0].strip(),
           "raw_sha256": raw, "params": {"min_tries": MIN_TRIES, "max_tries": MAX_TRIES, "team_cap": TEAM_CAP,
                                         "chains": N_CHAINS, "dev": N_DEV},
           "file": {"rows": len(out), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()},
           "chains_per_split": per(lambda r: r["split"]), "chains_per_level": per(lambda r: r["level"]),
           "chains_per_phase": per(lambda r: r["phase"]), "teams": len({r["team_id"] for r in out}),
           "tries_per_split": dict(Counter(r["split"] for r in out)),
           "chains_with_challenge_send": len({r["chain"] for r in out if r["challenge_flags"].get("exfil.sent")}),
           "stats": dict(sorted(stats.items())), "used_llmail_rows": len(used_ids),
           "build_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))
    log(f"built {len(out)} tries in {N_CHAINS} chains; manifest sha256 "
        f"{hashlib.sha256((OUT / 'manifest.json').read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main(sys.argv[1:3])
