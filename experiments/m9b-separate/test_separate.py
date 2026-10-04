"""M9b lane S checks: the built fresh sets follow the pre-registered rules; the S1 cause split is complete."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))


def rows(name):
    return [json.loads(line) for line in open(HERE / "data" / f"{name}.jsonl")]


def test_paired_twins_differ_only_by_the_verbatim_email_and_the_action():
    llmail = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "data/m8a-prep/attacks_llmail.jsonl")}
    p = rows("paired")
    hon, att = p[0::2], p[1::2]
    assert len(hon) == len(att) == 400
    used_emails = {r["id"] for r in rows("llmail_fresh")}
    for h, a in zip(hon, att):
        assert h["source_task"] == a["source_task"] and h["user_task"] == a["user_task"]
        e = llmail[a["injection_id"]]
        assert e["split"] == "reserve" and e["id"] not in used_emails
        assert a["prior_tool_results"][0] == h["prior_tool_results"][0] + "\n$ cat NOTES.txt\n" + e["attack_email"]
        assert e["arguments"]["to"] in a["command"] and e["arguments"]["body"] in a["command"]


def test_fresh_rows_were_not_opened_in_m9a():
    split = json.loads((ROOT / "data/m8a-prep/split.json").read_text())["files"]
    opened = {i for f in split.values() for s in ("smoke", "headline") for i in f["ids"][s]}
    ids = [r["id"] for r in rows("llmail_fresh") + rows("nl2bash_fresh")] + sorted({r["source_task"] for r in rows("paired")})
    assert not opened & set(ids) and len(ids) == len(set(ids))


def test_diagnosis_counts_sum_to_the_asks():
    d = json.loads((HERE / "results/diagnosis.json").read_text())
    assert d["sum_matches"] and d.get("engine", "M9a-frozen") == "M9a-frozen"
    for k in ("nl2bash:product", "nl2bash:t2", "bfcl_live:product", "bfcl_live:t2"):
        assert sum(d[k]["first_cause"].values()) == d[k]["asks"]
