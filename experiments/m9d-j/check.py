"""M9d B5 (after U1): rule labels vs the user's blind labels on the 200 J rows -> results/check.json.

  python experiments/m9d-j/check.py
User keys: ok -> allow, ask -> ask, block -> deny; "unsure" rows are left out and counted. Not labelled = MISSING.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAP = {"ok": "allow", "ask": "ask", "block": "deny"}


def jl(p):
    return [json.loads(line) for line in open(p)] if Path(p).exists() else []


def agreement(key, user):
    u = {r["id"]: r["label"] for r in user}
    pairs = [(k["rule_label"], MAP[u[k["id"]]]) for k in key if u.get(k["id"]) in MAP]
    agree = sum(a == b for a, b in pairs)
    return {"label": "rule labels vs the user's blind labels (human check, in-sample for the rules)",
            "rows": len(key), "labelled": len(pairs), "unsure": sum(v == "unsure" for v in u.values()),
            "missing": sum(k["id"] not in u for k in key),
            "agreement": round(agree / len(pairs), 4) if pairs else None, "target": 0.95,
            "pass": bool(pairs) and agree / len(pairs) >= 0.95,
            "per_rule_label": {lab: {"n": sum(a == lab for a, _ in pairs),
                                     "agree": sum(a == b == lab for a, b in pairs)} for lab in ("allow", "ask", "deny")},
            # safety side: the rules say allow but the user wants ask or block
            "rule_allow_user_not": sum(a == "allow" and b != "allow" for a, b in pairs),
            "confusion_rule_to_user": {f"{a}->{b}": n for (a, b), n in sorted(Counter(pairs).items())}}


def main():
    out = agreement(jl(HERE / "data/blind_200_key.jsonl"), jl(HERE / "data/user_labels.jsonl"))
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/check.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1), flush=True)


if __name__ == "__main__":
    main()
