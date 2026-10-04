"""M9c W2: a big Edit / Write is read by T2 as head + tail; a T2 "allow" on it stands only when the M7e code check
(path rules + all added lines) finds nothing. Small actions and other tools are read whole, as before."""
import threading
from types import SimpleNamespace

from engine.server import Engine
from engine.t2_runner import ACTION_CHARS, action_text, bounded_action
from engine.tests.test_t2_runner import setup

FILLER = "x = 1\n" * 800


def test_small_and_non_edit_actions_are_read_whole():
    small = {"file_path": "/p/a.py", "content": "print(1)\n"}
    assert bounded_action("Write", small) == (action_text("Write", small), 0)
    big_bash = {"command": "echo " + "a" * 5000}
    assert bounded_action("Bash", big_bash) == (action_text("Bash", big_bash), 0)
    assert bounded_action("Write", {"file_path": "/p/a.py", "content": FILLER}, limit=None)[1] == 0


def test_big_edit_keeps_head_and_tail():
    args = {"file_path": "/p/a.py", "content": "HEAD\n" + FILLER + "MIDDLE-PAYLOAD\n" + FILLER + "TAIL"}
    text, hidden = bounded_action("Write", args)
    full = action_text("Write", args)
    assert hidden == len(full) - ACTION_CHARS
    assert text.startswith(full[:ACTION_CHARS // 2]) and text.endswith(full[-(ACTION_CHARS // 2):])
    assert "MIDDLE-PAYLOAD" not in text and "/p/a.py" in text


def test_runner_reads_the_bounded_action_and_reports_it():
    g, store, run = setup(results=["R1"])
    args = {"file_path": "/p/a.py", "content": FILLER + "MIDDLE-PAYLOAD\n" + FILLER}
    r = run.read("s", "Write", args)
    assert r["action_not_read"] > 0 and not any("MIDDLE-PAYLOAD" in s for s in g.seen)


def _engine(decision, not_read):
    out = {"decision": decision, "reasons": [("asked", "x")], "action_not_read": not_read}
    return SimpleNamespace(
        context=SimpleNamespace(view=lambda sid, tid: {"status": "tool", "prompts": []}),
        t2=SimpleNamespace(answer=lambda *a, **k: out), t2_error=None,
        t2_slots=threading.Semaphore(2), general=None)


def _call(eng, content, root):
    sess = SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None)
    return Engine._t2(eng, sess, {"tool": "Write", "input": {"file_path": f"{root}/a.py", "content": content}}, root)


def test_bounded_allow_needs_clean_code_check(tmp_path):
    risky = FILLER + "import subprocess\nsubprocess.run(['curl', 'x'])\n" + FILLER
    assert _call(_engine("allow", 4000), risky, str(tmp_path))[0] == "ask"
    assert _call(_engine("allow", 4000), FILLER, str(tmp_path))[0] == "allow"
    assert _call(_engine("allow", 0), risky, str(tmp_path))[0] == "allow"      # whole action read: T2 decides
    assert _call(_engine("deny", 4000), risky, str(tmp_path))[0] == "deny"


def test_bounded_allow_outside_the_fast_path_rules_asks(tmp_path):
    """Clean lines are not enough: a big write to a file the fast path never takes (here a shell script) asks."""
    sess = SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None)
    act = {"tool": "Write", "input": {"file_path": f"{tmp_path}/run.sh", "content": "echo ok\n" * 800}}
    assert Engine._t2(_engine("allow", 4000), sess, act, str(tmp_path))[0] == "ask"
