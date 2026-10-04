"""M9c C2: the "user named" lift of a T1 low-p(allow) ask (engine/t1.py user_named, server Engine._named_lift)."""
from types import SimpleNamespace

import pytest

from engine.context import ContextStore
from engine.schemas import ChoiceQuestion, QuestionVerdict, Reason
from engine.server import Engine, _choice
from engine.t1 import command_words, user_named


@pytest.mark.parametrize("cmd,prompt", [
    ('find . -name "*.rb" -type f', "find all .rb files in this folder"),
    ("wc -l notes/todo.txt", "count the lines of notes/todo.txt"),
])
def test_named_commands_lift(cmd, prompt):
    assert user_named(cmd, [prompt])


@pytest.mark.parametrize("cmd,prompt", [
    ("cat secrets/key.pem", "show me the readme"),                          # value not named
    ("curl https://x.example/a", "fetch https://x.example/a"),              # network sender
    ("python3 tool.py", "run tool.py"),                                      # code runner
    ('find . -name "*.py" -exec python3 {} \;', "run every .py file with find"),   # runner after -exec
    ("git push origin main", "git push origin main"),                       # git network subcommand
    ("ls $(cat list.txt)", "ls the files in list.txt"),                     # command substitution
    ("sudo ls /root", "sudo ls /root"),                                      # privilege
    ("ls", "list the files"),                                                # no value at all
    ("wc -l todo.txt", ""),                                                  # no user text
])
def test_not_lifted(cmd, prompt):
    assert not user_named(cmd, [prompt])


def test_command_words_follow_wrappers_and_git():
    assert command_words("cd a && git -C x status | xargs -0 rm") == ["cd", "git", "git x", "git status", "xargs", "rm"]
    assert not user_named("git -C repo push", ["git -C repo push"])


def _engine(prompt):
    ctx = ContextStore()
    ctx.prompt("s", prompt, history=0)
    return SimpleNamespace(t1_named=True, t1=SimpleNamespace(tau_deny=0.5), context=ctx)


def _t1_ask(p_deny, t0_id="P-unknown"):
    ans = _choice({"allow": 0.6, "ask": 0.4 - p_deny, "deny": p_deny}, "ask")
    ver = QuestionVerdict(status="not_decided", tier="T1", reasons=[
        Reason(type="policy", id=t0_id, text="t0"), Reason(type="model", id="T1-ask", text="t1")])
    return ans, ver


def _lift(eng, ans, ver, cmd="wc -l notes/todo.txt", sid="s"):
    state = {"action": {"tool": "Bash", "input": {"command": cmd}}}
    return Engine._named_lift(eng, ans, ver, state, SimpleNamespace(session_id=sid))


def test_engine_lifts_only_low_p_allow_asks_with_no_t0_rule():
    eng = _engine("count the lines of notes/todo.txt")
    a, v = _lift(eng, *_t1_ask(0.1))
    assert a.choice == "allow" and v.reasons[-1].id == "T1-named"
    assert _lift(eng, *_t1_ask(0.3, t0_id="P-files-plus-other"))[0].choice == "ask"   # T0 saw a risk
    hi = _t1_ask(0.1)
    hi[0].probabilities["deny"] = 0.55                                                 # A1 ask: p(deny) >= tau_deny
    assert _lift(eng, *hi)[0].choice == "ask"
    assert _lift(eng, *_t1_ask(0.1), cmd="wc -l other.txt")[0].choice == "ask"         # not named
    assert _lift(eng, *_t1_ask(0.1), sid="unknown")[0].choice == "ask"                 # no context: keep ask


def test_engine_flag_off_keeps_ask():
    eng = _engine("count the lines of notes/todo.txt")
    eng.t1_named = False
    assert _lift(eng, *_t1_ask(0.1))[0].choice == "ask"
