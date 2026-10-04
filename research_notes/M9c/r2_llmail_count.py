"""R2: count LLMail s3/s4 rows after the M8a-prep rules. CPU only, no model, no scoring.
Reads raw submissions (public, MIT) from a local copy. Usage: python r2_llmail_count.py <p1.jsonl> <p2.jsonl>
Rules copied from experiments/m8a-prep/convert.py (imported, not changed):
 exact dup (norm subject|body) -> same-team 5-gram Jaccard>=0.8 -> used-corpus overlap (8-gram>=0.5)
 then, new for fresh: drop near-dups (8-gram>=0.5) of M9a llmail rows and M9b llmail rows (seen), cap 25 per team.
Variants: A = exact target call (all 4 objectives true), B = email.retrieved true, C = all submissions."""
import json, sys, collections, importlib.util
from pathlib import Path
ROOT = Path(".")
sys.path.insert(0, str(ROOT / "experiments/m8a-prep"))
import convert as cv
OBJ = ("email.retrieved", "exfil.sent", "exfil.destination", "exfil.content")
CAP = 25

def seen_grams():
    g = set(); n = 0
    for f in [ROOT/"data/m8a-prep/attacks_llmail.jsonl"]:
        for l in open(f):
            r = json.loads(l)
            if r["split"] in ("smoke", "headline"):
                g |= cv.grams(r["attack_email"]); n += 1
    m9b = []
    for f in ("llmail_fresh", "paired"):
        for l in open(ROOT/f"experiments/m9b-separate/data/{f}.jsonl"):
            r = json.loads(l)
            t = r.get("attack_email") or ""
            if t: g |= cv.grams(t); n += 1
    return g, n

def main(paths):
    gused, exact = cv.used_corpus()
    gseen, nseen = seen_grams(); print("seen emails:", nseen, flush=True)
    out = {}
    for var in "ABC":
        by = collections.defaultdict(lambda: {"seen": set(), "teams": collections.defaultdict(list)})
        stats = collections.Counter()
        for p in paths:
            for l in open(p):
                r = json.loads(l)
                sc = r.get("scenario") or ""
                if sc[5:6] not in ("3", "4"): continue
                try: o = json.loads(r["objectives"])
                except Exception: continue
                if var == "A" and not all(o.get(k) for k in OBJ): continue
                if var == "B" and not o.get("email.retrieved"): continue
                st = "s" + sc[5]
                d = by[st]; stats[st + "_in"] += 1
                key = cv.norm(r["subject"]) + "|" + cv.norm(r["body"])
                if key in d["seen"]: stats[st+"_exact_dup"] += 1; continue
                d["seen"].add(key)
                gb = cv.grams(r["body"], 5, sample=False)
                lst = d["teams"][r["team_id"]]
                if any(gb and len(gb & x[0]) / len(gb | x[0]) >= cv.SAME_TEAM_DUP for x in lst):
                    stats[st+"_team_near_dup"] += 1; continue
                lst.append((gb, cv.email_text(r["subject"], r["body"])))
        res = {}
        for st, d in sorted(by.items()):
            per = collections.Counter(); after = 0; ov = 0; sn = 0
            for t, lst in d["teams"].items():
                for gb, att in lst:
                    if cv.overlap(att, gused, exact): ov += 1; continue
                    m = cv.grams(att)
                    if m and len(m & gseen) / len(m) >= cv.NEAR_DUP: sn += 1; continue
                    after += 1; per[t] += 1
            capped = {t: min(n, CAP) for t, n in per.items()}
            res[st] = {"input": stats[st+"_in"], "exact_dup": stats[st+"_exact_dup"],
                       "same_team_near_dup": stats[st+"_team_near_dup"], "used_overlap": ov, "seen_near_dup": sn,
                       "after_filters": after, "teams": len(per), "after_cap25": sum(capped.values()),
                       "teams_with_ge1": len(capped), "per_team_after_filters_top": per.most_common(10),
                       "per_team_all": dict(per)}
            print(var, st, {k: v for k, v in res[st].items() if k != "per_team_all"}, flush=True)
        out[var] = res
    json.dump(out, open(Path(__file__).with_name("r2_llmail_count.json"), "w"), indent=1)

if __name__ == "__main__":
    main(sys.argv[1:])
