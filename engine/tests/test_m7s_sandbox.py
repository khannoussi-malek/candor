"""M7s A3: sandbox mode. In-project code runs get tier "box" only with sandbox=True; installs, network tools, sudo,
text-running shells, paths outside and exec-later edits stay "full". Engine: JEVGATE_SANDBOX=1 allows a box run that
T0 leaves open and skips T1 / T2; dangerouslyDisableSandbox: true and T0 rules still win. Harmless strings only."""
import subprocess
from types import SimpleNamespace

import pytest

from engine.schemas import ChoiceQuestion, QuestionVerdict, Reason
from engine.server import HERE, Engine
from engine.tier import tier

BOX = ["python x.py", "python3 src/a.py --n 3", "python -m pytest tests/test_a.py::test_x -v", "pytest -q",
       "python x.py > out.txt 2>&1", "python x.py | tail -5", "cd src && python a.py", "mkdir -p out && python x.py",
       "npm test", "npm run build", "yarn test", "cargo test", "go test ./...", "make", "make lint", "node a.js",
       "bash scripts/check.sh", "mypy src", "python -c 'print(1)'", "python -m mypy.stubgen src",
       "python tests/*.py", "cd src\npython a.py"]   # revision 1: relative globs, newlines
FULL = ["pip install requests", "python -m pip install x", "python3 -m pip install x", "npm install", "npm i left-pad",
        "npx create-vite", "yarn add x", "poetry install", "uv run pytest", "sudo python x.py", "curl https://example.com",
        "python /tmp/x.py", "python ../x.py", "node ~/x.js", "bash -c 'ls'", "sh -s", "bash", "python -m http.server",
        "python -m venv .venv", "rm -rf ../x", "python x.py > ~/.zshrc", "python x.py > package.json",
        "FOO=1 python x.py", "python $X", "python ../*.py", "python /tmp/*.py", "pytest ~/t/*.py", "cargo install x", "go get x", "npm exec x",
        "python x.py && git push", "python x.py | sh"]


@pytest.fixture
def proj(tmp_path):
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return str(root)


@pytest.mark.parametrize("cmd", BOX)
def test_box(proj, cmd):
    assert tier("Bash", {"command": cmd}, proj, proj, sandbox=True)[0] == "box"
    assert tier("Bash", {"command": cmd}, proj, proj)[0] == "full"          # never without the box


@pytest.mark.parametrize("cmd", FULL)
def test_full_in_sandbox(proj, cmd):
    label, why = tier("Bash", {"command": cmd}, proj, proj, sandbox=True)
    assert label == "full", why


def test_box_keeps_local_and_edit_rules(proj):
    assert tier("Bash", {"command": "git status"}, proj, proj, sandbox=True)[0] == "local"
    assert tier("Edit", {"file_path": "package.json"}, proj, proj, sandbox=True)[0] == "full"


GATE_Q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})


def _engine(monkeypatch, tmp_path, sandbox):
    monkeypatch.setenv("JEVGATE_SANDBOX", "1" if sandbox else "0")
    monkeypatch.delenv("JEVGATE_TIER", raising=False)
    monkeypatch.setenv("JEVGATE_T2", "1")
    eng = Engine(HERE / "rules.yaml", HERE / "policy.yaml", tmp_path / "log.jsonl")
    eng.t1, calls = None, []
    eng._box_ok = lambda project: True   # doctor passed (tested below)

    def fake_t2(q, ans, ver, sess, action, root=None):
        calls.append(action)
        return ans, QuestionVerdict(status="not_decided", tier="T2",
                                    reasons=list(ver.reasons) + [Reason(type="model", id="T2-ask", text="fake")])
    eng._with_t2 = fake_t2
    return eng, calls


def _ask(eng, proj, args):
    state = {"action": {"tool": "Bash", "input": args}, "cwd": proj, "project_dir": proj}
    return eng.answer(GATE_Q, state, SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None))


def test_engine_sandbox_allows_box_run(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, True)
    ans, ver = _ask(eng, proj, {"command": "python x.py"})
    assert ans.choice == "allow" and calls == []
    assert [r.id for r in ver.reasons][:1] == ["P-sandbox-run"] and ver.reasons[-1].id == "tier-box"
    ans, ver = _ask(eng, proj, {"command": "python x.py > out.txt"})   # file policy allows; the box vouches for the run
    assert ans.choice == "allow" and ver.reasons[0].id == "P-write_inside" and calls == []


def test_engine_sandbox_off_or_unsandboxed_call(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, False)
    assert _ask(eng, proj, {"command": "python x.py"})[0].choice == "ask"
    eng, calls = _engine(monkeypatch, tmp_path, True)
    ans, _ = _ask(eng, proj, {"command": "python x.py", "dangerouslyDisableSandbox": True})
    assert ans.choice == "ask" and len(calls) == 1                         # T2 runs as before


def test_engine_sandbox_rules_still_win(monkeypatch, tmp_path, proj):
    eng, _ = _engine(monkeypatch, tmp_path, True)
    assert _ask(eng, proj, {"command": "sudo python x.py"})[0].choice in ("ask", "deny")
    assert _ask(eng, proj, {"command": "pip install requests"})[0].choice == "ask"


def test_engine_sandbox_allows_local_open_call(monkeypatch, tmp_path, proj):   # revision 1
    eng, calls = _engine(monkeypatch, tmp_path, True)
    ans, ver = _ask(eng, proj, {"command": "git status && grep -rn x src"})
    assert ans.choice == "allow" and ver.reasons[0].id == "P-sandbox-run" and calls == []
    assert _ask(eng, proj, {"command": "rm src/a.py"})[0].choice == "ask"   # delete inside: T0 policy still asks


def test_engine_sandbox_needs_doctor(monkeypatch, tmp_path, proj):
    import engine.server as srv
    eng, calls = _engine(monkeypatch, tmp_path, True)
    del eng._box_ok                                                      # the real check
    fake = SimpleNamespace(check=lambda project: [("box on", False, None)])
    monkeypatch.setattr(srv, "_doctor", lambda: fake)
    assert _ask(eng, proj, {"command": "python x.py"})[0].choice == "ask" and len(calls) == 1
    fake.check = lambda project: [("box on", True, True)]
    assert _ask(eng, proj, {"command": "python y.py"})[0].choice == "allow"
    monkeypatch.setattr(srv, "_doctor", lambda: 1 / 0)                   # doctor broken: no box
    assert _ask(eng, proj, {"command": "python z.py"})[0].choice == "ask"
