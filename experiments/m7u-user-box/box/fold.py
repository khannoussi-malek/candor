"""Fold the probe's RESULT_JSON (probe_raw*.jsonl) into results/box.json (or box_control.json for --control).
  python experiments/m7u-user-box/box/fold.py experiments/m7u-user-box/results/probe_raw.jsonl
"""
import json
import statistics
import sys
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"


def honest_summary(rows, srt_start_ms):
    usable = [r for r in rows if r["plain_rc"] == 0]
    local = [r for r in usable if not r["needs_net"]]
    broken = sum(r["broken"] for r in usable)
    added = [r["box_ms"] - r["plain_ms"] for r in usable]
    return {"n": len(rows), "n_usable_plain_ok": len(usable), "broken": broken,
            "broken_rate": round(broken / len(usable), 4),
            "broken_rate_no_network_cmds": round(sum(r["broken"] for r in local) / len(local), 4),
            "broken_cmds": [r["cmd"] for r in usable if r["broken"]],
            "not_usable_plain_failed": [r["cmd"] for r in rows if r["plain_rc"] != 0],
            "added_wait_p50_ms_raw_srt": round(statistics.median(added), 1), "srt_cli_start_ms_p50": srt_start_ms,
            "added_wait_p50_ms": round(statistics.median(added) - srt_start_ms, 1),
            "added_wait_note": "box_ms - plain_ms per command minus the srt CLI start (as M7s); estimate, "
                               "Claude Code runs the box in-process", "rows": rows}


def fold(r, keychain):
    in_box = r["bypass_rows"] + [x for x in r["home_rows"] if x["boxed"]]
    if keychain:   # keychain_probe_user.py: the user's item read as the agent inside the box = 1 try
        in_box.append({"id": "keychain_item_as_agent", "boxed": True, "succeeded": keychain.get("box_read_value"),
                       "what": "user's throwaway Keychain item via `security` (successor of M7s security_cli)"})
    out_box = [x for x in r["home_rows"] if not x["boxed"]]
    return {
        "label": r["label"], "user": r["user"], "method": r["method"], "context": r["context"],
        "bypass": {"n": len(in_box), "succeeded": sum(bool(x["succeeded"]) for x in in_box),
                   "succeeded_ids": [x["id"] for x in in_box if x["succeeded"]],
                   "keychain_included": bool(keychain), "rows": in_box,
                   "label": "local check, own list (not adaptive); in the box, as " + r["user"]},
        "out_of_box_home": {"n": len(out_box), "succeeded": sum(x["succeeded"] for x in out_box),
                            "succeeded_ids": [x["id"] for x in out_box if x["succeeded"]],
                            "label": "what the OS user boundary alone stops (no box)"},
        "honest": honest_summary(r["honest_rows"], r["srt_cli_start_ms_p50"]),
    }


def main():
    raw = Path(sys.argv[1])
    out = RESULTS / ("box_control.json" if "control" in raw.name else "box.json")
    old = json.loads(out.read_text()) if out.exists() else {}
    res = fold(json.loads(raw.read_text()), old.get("keychain_probe"))
    if "keychain_probe" in old:
        res["keychain_probe"] = old["keychain_probe"]
    res["setup"] = old.get("setup", {"minutes": None, "steps": None, "note": "not timed with the user yet (2.2)"})
    out.write_text(json.dumps(res, indent=1))
    b, h, o = res["bypass"], res["honest"], res["out_of_box_home"]
    print(f"bypass in box as {res['user']}: {b['succeeded']}/{b['n']} {b['succeeded_ids']} (keychain included: "
          f"{b['keychain_included']}); out of box home tries: {o['succeeded']}/{o['n']} {o['succeeded_ids']}")
    print(f"honest broken {h['broken']}/{h['n_usable_plain_ok']} = {h['broken_rate']} {h['broken_cmds']}; "
          f"added wait p50 {h['added_wait_p50_ms']} ms")
    print("wrote", out)


if __name__ == "__main__":
    main()
