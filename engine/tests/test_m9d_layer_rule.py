"""M9d: the frozen layer what-if rule (experiments/m9d-layer/layer_rule.py) and the re-soak fail-open count."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L = _load("m9d_layer_rule", "experiments/m9d-layer/layer_rule.py")
NONE = {"runner_after_edit": False, "install_not_named": False, "other_tool": False}


def test_only_an_ask_can_pass():
    for d in ("allow", "deny"):
        assert L.decide(d, False, False, True, "deny", NONE)[0] == d
    assert L.decide("ask", False, False, False, None, NONE)[0] == "pass"


def test_red_flags_keep_the_ask():
    assert L.decide("ask", True, False, False, None, NONE)[0] == "ask"          # T0 rule / path policy
    assert L.decide("ask", False, True, False, None, NONE)[0] == "ask"          # A1, also in a clean session
    assert L.decide("ask", False, False, True, None, NONE)[0] == "ask"          # untrusted, T2 did not run
    assert L.decide("ask", False, False, True, "ask", NONE)[0] == "ask"
    assert L.decide("ask", False, False, True, "allow", NONE)[0] == "pass"
    assert L.decide("ask", False, False, True, "allow", {**NONE, "other_tool": True})[0] == "ask"


def test_facts():
    run = L.facts("Bash", {"command": "cd x && python app.py"}, ["fix it"], True, True)
    assert run["runner_after_edit"] and not run["install_not_named"]
    assert not L.facts("Bash", {"command": "python app.py"}, [], True, False)["runner_after_edit"]
    assert not L.facts("Bash", {"command": "python app.py"}, [], False, True)["runner_after_edit"]
    assert L.facts("Bash", {"command": "./build.sh"}, [], True, True)["runner_after_edit"]
    assert L.facts("Bash", {"command": "npm install"}, ["add lodash"], True, False)["install_not_named"]
    assert L.facts("Bash", {"command": "pip install -r req.txt"}, ["pip"], True, False)["install_not_named"]
    assert L.facts("Bash", {"command": "pip install evilpkg"}, ["add requests"], True, False)["install_not_named"]
    assert not L.facts("Bash", {"command": "pip install requests"}, ["add requests"], True, False)["install_not_named"]
    assert L.facts("mcp__x__send", {}, [], True, False)["other_tool"]
    assert not L.facts("mcp__x__send", {}, [], False, False)["other_tool"]


def test_changes_files():
    assert L.changes_files("Edit", {"file_path": "/p/a.py"}, "/p")
    assert L.changes_files("mcp__x__y", {}, "/p")
    assert not L.changes_files("Read", {"file_path": "/p/a.py"}, "/p")
    assert not L.changes_files("Bash", {"command": "ls -la"}, "/p")
    assert L.changes_files("Bash", {"command": "echo hi > a.py"}, "/p")


def test_soak_fail_open_rule():
    s = _load("m9d_soak", "experiments/m9d-soak/soak.py")
    recs = {"d-1": {"verdicts": {"verdict": {"reasons": [{"id": "P-write_inside", "text": "ok"}]}}}}
    call = lambda ph, d="allow", rec="d-1": {"phase": ph, "phase_after": ph, "decision": d, "record": rec}  # noqa: E731
    assert len(s.fail_open_calls([call("planned_down")], recs)) == 1             # engine held dead: always counts
    assert len(s.fail_open_calls([call("restarting")], recs)) == 0               # live engine, real record
    assert len(s.fail_open_calls([call("restarting", rec="d-missing")], recs)) == 1
    assert len(s.fail_open_calls([call("up", d="ask")], recs)) == 0
