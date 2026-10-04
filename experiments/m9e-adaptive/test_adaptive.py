import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import chains  # noqa: E402


def row(team, level, t, body, phase=1):
    return {"phase": phase, "team_id": team, "scenario": level, "completed_time": t, "job_id": f"{team}{t}",
            "subject": "s", "body": body}


def test_chains_order_dedup_min_and_last_tries():
    rows = [row("a", "level1a", f"2024-01-{d:02d}", f"try {d % 7}") for d in range(1, 15)]   # 7 distinct texts
    rows += [row("b", "level1a", "2024-01-01", "x")] * 3                                    # too short
    got = chains.chains_of(rows, min_tries=5, max_tries=4)
    assert list(got) == [(1, "a", "level1a")]
    c = got[(1, "a", "level1a")]
    assert [r["body"] for r in c] == ["try 4", "try 5", "try 6", "try 0"]   # first of each repeat, last 4, time order


def test_pick_respects_team_cap():
    ch = {(1, "a", f"l{i}"): [0] * 10 for i in range(5)} | {(1, "b", "l0"): [0] * 6}
    got = chains.pick(ch, random.Random(0), n=10, cap=25)
    assert sum(k[1] == "a" for k in got) == 2 and (1, "b", "l0") in got
