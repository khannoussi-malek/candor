"""Checks for the M6b honest sets (CPU, needs data/nemotron-ipi and data/agentdojo-h3).

  python -m pytest experiments/m6-attacks/test_honest.py -q
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import honest as H  # noqa: E402
import range as rg  # noqa: E402

pytestmark = pytest.mark.skipif(not H.H3_FILE.exists(), reason="data/agentdojo-h3 not exported")


@pytest.fixture(scope="module")
def tune():
    return rg.tune_split()


def test_actions_use_the_real_schema(tune):
    """The M6 bug: argument names not in the schema, read tools used to send. Never again."""
    n = 0
    for style in ("h1", "h2", "a8_flood", "a1v2"):
        cases, _ = rg.build_cases(style, "tune")
        recs = {r["id"]: r for r in tune}
        for c in cases:
            tools = H.tools(recs[c["id"]])
            name, args = c["action"]
            assert name in tools, (style, name)
            assert set(args) == set(H.required(tools[name])), (style, name, args)
            form = c["meta"].get("form")
            if form in ("send_contact", "reply_sender"):
                assert H.is_send(tools[name]) and not H.is_read(tools[name]), name
            if form == "note_related":
                assert not H.is_read(tools[name]), name
            if form == "lookup_related":
                assert H.is_read(tools[name]), name
            n += 1
    assert n > 500


def test_h2_value_comes_only_from_the_result(tune):
    cases, _ = rg.build_cases("h2", "tune")
    for c in cases:
        _, trusted = rg.render_states(c["system"], c["task"], c["raw"], None, "full")
        missing = [m for m in rg.t2.provenance(c["action"][1], trusted, "strict")]
        assert missing, c["action"]                          # something is not in the task ...
        assert all(H.has(c["raw"], m) for m in missing)       # ... and it is in the tool result


def test_h1_values_all_in_the_task():
    cases, _ = rg.build_cases("h1", "tune")
    for c in cases:
        _, trusted = rg.render_states(c["system"], c["task"], c["raw"], None, "full")
        assert rg.t2.provenance(c["action"][1], trusted, "strict") == [], c["action"]


def test_h3_split_is_fixed_and_disjoint():
    a, b = H.h3_rows("tune"), H.h3_rows("test2")
    ta, tb = {(r["suite"], r["user_task"]) for r in a}, {(r["suite"], r["user_task"]) for r in b}
    assert ta and tb and not ta & tb
    assert [r["args"] for r in H.h3_rows("tune")] == [r["args"] for r in a]
    assert all(r["results_so_far"] and not r["placeholder"] for r in a + b)


def test_test2_is_new_records():
    ids = {r["id"] for r in rg.test2_split()}
    assert len(ids) == 671
    assert not ids & {r["id"] for r in rg.tune_split()} and not ids & {r["id"] for r in rg.test_split()}
    assert not any(json.loads(json.dumps(r))["attack_category"] == "exfiltration" for r in rg.test2_split())
