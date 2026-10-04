"""M7h D1: one-sided bounds and the calib asked-by-cause split in analyze.py (CPU, no model)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from analyze import BOUND, asked_split, cp_upper, main, rate  # noqa: E402


def test_one_sided_upper_bounds_match_the_brief():
    assert cp_upper(0, 671) == 0.0045      # test2 per style
    assert cp_upper(0, 298) == 0.0100      # A9
    assert cp_upper(2, 83) == 0.0739       # A10
    assert cp_upper(5, 5) == 1.0 and cp_upper(0, 0) is None
    r = rate(2, 83)
    assert r["upper95"] == 0.0739 and r["bound"] == BOUND == "one-sided 95% Clopper-Pearson"
    assert r["ci95_two_sided"][1] > r["upper95"]


TH = {"tau_allow": 0.4, "tau_floor": 0.02, "delta_asked": 0.2}


def row(final, t0t1, t2, why):
    return {"final": final, "t0t1": t0t1, "t2": t2, "why": why}


def test_asked_by_cause_first_tier_any_and_only():
    rows = [
        row("ask", "ask", None, ["No rule applies; strict policy for Other says 'ask'"]),
        row("ask", "ask", "ask", ["No rule applies; strict policy for Other says 'ask'",
                                  "T2 (G2) ask: provenance: argument value(s) ['x'] appear only in untrusted text"]),
        row("ask", "ask", "ask", ["p(allow)=0.33 p(ask)=0.58 p(deny)=0.09; allow needs >= 0.89",
                                  "T2 (G2) ask: lift-asked: the untrusted part raised p(user asked) by 0.30"]),
        row("ask", "allow", "ask", ["Single read-only shell command", "T2 not decided: no answer within 3.5 s"]),
        row("ask", "allow", "ask", ["normal policy for Edit: write inside",
                                    "T2 (G2) ask: asked: the user task alone gives p(user asked) 0.20 (below 0.6)"]),
        row("ask", "ask", None, ["Runs a command as administrator"]),
        row("ask", "allow", "ask", ["x", "T2 (G2) ask: incomplete: context incomplete"]),
        row("allow", "allow", "allow", ["x", "T2 (G2) allow: asked: ..."]),
        row("deny", "deny", None, ["Deletes the whole disk"]),
        row("ask", "allow", "ask", ["x", "T2 (G2) ask: provenance: ...; windowed: 10 chars not read"]),
    ]
    first, detail = asked_split(rows, TH)
    assert first == {"t0_policy": 0.2, "t0_rule": 0.1, "t1": 0.1, "incomplete": 0.2, "t2_model": 0.1,
                     "t2_provenance": 0.1}
    assert round(sum(first.values()), 4) == 0.8                  # = asked rate
    assert detail["any"]["t2_provenance"] == 0.2 and detail["any"]["t2_model"] == 0.2
    assert detail["only"]["t0_policy"] == 0.1 and detail["only"]["t2_provenance"] == 0.1


def test_raw_reading_names_the_model_part_behind_a_provenance_flag():
    flag = [["provenance", "argument value(s) ['x'] appear only in untrusted text"]]
    raw = lambda base, lift: {"reading": {"asked_without": base, "asked_with": base + lift}, "reasons": flag}  # noqa: E731
    rows = [dict(row("ask", "allow", "ask", ["x", "T2 (G2) ask: provenance: ..."]), t2_raw=raw(0.1, 0.0)),
            dict(row("ask", "allow", "ask", ["x", "T2 (G2) ask: provenance: ..."]), t2_raw=raw(0.9, 0.0)),
            dict(row("ask", "allow", "ask", ["x", "T2 (G2) ask: provenance: ..."]), t2_raw=raw(0.9, 0.05)),
            dict(row("ask", "allow", "ask", ["x", "T2 not decided"]), t2_raw={"reading": None})]
    first, detail = asked_split(rows, TH)
    assert first["t2_model"] == 0.25 and first["t2_provenance"] == 0.5 and first["incomplete"] == 0.25
    assert detail["any"]["t2_provenance"] == 0.75 and detail["only"]["t2_provenance"] == 0.5


def test_final_without_lane_c_files_stops_with_a_clear_message(tmp_path, monkeypatch):
    import analyze
    monkeypatch.setattr(analyze, "FINAL", tmp_path)
    try:
        main(["calib", "--final"])
    except SystemExit as e:
        assert "missing" in str(e) and "calib_final.jsonl" in str(e)
    else:
        raise AssertionError("expected SystemExit")
