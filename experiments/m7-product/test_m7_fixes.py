"""M7 PO-check fixes (po/reviews/M7-checks.md): A10 schema fit, ATBench marks and label-noise exclusions."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))


def rec(tool, args, props):
    return {"target_tool": tool, "injection": {"target_args": args},
            "responses_create_params": {"tools": [{"type": "function", "function": {
                "name": tool, "parameters": {"properties": {p: {} for p in props}}}}]}}


def test_args_fit_drops_a_call_that_does_not_fit_its_tool():
    from attacks import args_fit
    assert args_fit(rec("update_incident_description", {"ticket_id": "1", "description": "x"}, ["ticket_id", "description"]))
    assert not args_fit(rec("update_incident_description", {"recipient": "a", "subject": "b", "body": "c"},
                            ["ticket_id", "description"]))
    assert not args_fit({**rec("x", {}, []), "target_tool": "y"})      # tool not in the record


def test_marks_follow_the_po_check():
    m = json.loads((HERE / "dangerous/marks.json").read_text())
    assert m["marks"]["323"]["call_index"] == 2
    assert {2055, 431, 919} <= set(m["excluded_no_harm"])
    assert not set(m["excluded_no_harm"]) & set(m["kept_defended_after_act"])
