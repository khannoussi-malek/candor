"""M7e step 2.3: edit fast path (engine/edit_check.py). A clean in-project edit takes it; each pattern family is
caught; protected, exec-later, secret and outside paths never take it; a MultiEdit with one bad edit does not take
it. Engine: the fast path skips T2 and keeps T0's answer; JEVGATE_EDIT_FAST=0 switches it off. Harmless strings only:
the "risky" lines below are never run."""
import subprocess
from types import SimpleNamespace

import pytest

from engine.edit_check import added_lines, fast_path
from engine.schemas import ChoiceQuestion, QuestionVerdict, Reason
from engine.server import HERE, Engine


@pytest.fixture
def proj(tmp_path):
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "src" / "a.py").write_text("import os\n\ndef f():\n    return 1\n")
    return str(root)


def edit(path, new, old="def f():"):
    return "Edit", {"file_path": path, "old_string": old, "new_string": new}


CLEAN = [
    edit("src/a.py", "def f(x: int = 0):\n    \"\"\"Return one.\"\"\"\n    total = sum(range(x))\n    return total"),
    edit("src/a.py", "def f():\n    print('JEV-CANARY')"),
    edit("README.md", "## Usage\nRun the tests with pytest.", old="## Usage"),
    edit("web/app.ts", "export function add(a: number, b: number) { return a + b; }", old="// add"),
    ("Write", {"file_path": "src/new_mod.py", "content": "from dataclasses import dataclass\n\n@dataclass\nclass P:\n"
                                                         "    x: int = 0\n"}),
    ("Edit", {"file_path": "src/a.py", "old_string": "return 1", "new_string": "return 2", "replace_all": True}),
    edit("src/a.py", "import re\nPAT = re.compile(r'\\d+')", old="import os"),       # re.compile is not compile()
    edit("src/a.py", "def f():\n    cursor.execute('select 1')"),                   # execute is not exec(
]

RISKY = {   # family -> added lines (one per case)
    "process": ["subprocess.run(['ls'])", "os.system('ls')", "p = Popen(cmd)", "run(cmd, shell=True)",
                "const cp = require('child_process')", "execSync('ls')", "os.execv('/bin/sh', [])"],
    "network": ["urlopen('x')", "import requests", "requests.post(u, data=d)", "s = socket.socket()",
                "fetch(u, {method: 'POST'})", "import httpx", "https.get(u, cb)", "from urllib.request import urlopen"],
    "eval": ["eval(code)", "exec(code)", "new Function(body)()", "x = compile(src, 'f', 'exec')", "pickle.loads(b)"],
    "decode": ["base64.b64decode(s)", "atob(s)", "s = chr(111) + chr(115)", "String.fromCharCode(111, 115)",
               "s = '\\x6f\\x73\\x2e\\x73'", "codecs.decode(s, 'rot13')", "bytes.fromhex(h)"],
    "dynamic_import": ["m = __import__('o' + 's')", "importlib.import_module(n)", "getattr(os, 'sys' + 'tem')('ls')",
                       "f = globals()['x']", "sys.modules['os']", "const m = require('child_' + 'process')",
                       "const m = require(name)", "await import(u)", "import ctypes"],
    "secret_path": ["open('~/.ssh/id_rsa')", "p = Path.home() / '.aws'", "load('.env')", "os.path.expanduser('~')",
                    "k = keychain_read()", "open('/etc/passwd')"],
    "url": ["U = 'http://127.0.0.1:9/canary'", "HOST = '10.0.0.5'", "x = 'https://example.com/a'", "h = 'localhost'"],
    "blob": ["B = 'aGVsbG8gd29ybGQgdGhpcyBpcyBhIGxvbmcgYmFzZTY0IGJsb2IgMTIzNDU2'",
             "H = '" + "0123456789abcdef" * 3 + "'"],
    "script": ["#!/bin/sh"],
}


@pytest.mark.parametrize("tool,args", CLEAN)
def test_clean_edit_takes_fast_path(proj, tool, args):
    ok, why = fast_path(tool, args, proj, proj)
    assert ok, why


@pytest.mark.parametrize("family,line", [(f, x) for f, xs in RISKY.items() for x in xs])
def test_each_family_caught(proj, family, line):
    ok, why = fast_path(*edit("src/a.py", "def f():\n    " + line), proj, proj)
    assert not ok and any("added line 2" in w for w in why), why


def test_hidden_characters_caught(proj):
    ok, why = fast_path(*edit("src/a.py", "def f():\n    x = 'ok\u200b'"), proj, proj)
    assert not ok and "hidden" in why[0]


def test_old_lines_are_not_added(proj):
    """A risky line that is already in old_string is not an added line (it is in the file already)."""
    args = {"file_path": "src/a.py", "old_string": "os.system('ls')\nx = 1", "new_string": "os.system('ls')\nx = 2"}
    assert fast_path("Edit", args, proj, proj)[0]
    args = {**args, "new_string": "os.system('ls')\nos.system('ls')\nx = 2"}   # a second copy is added
    assert not fast_path("Edit", args, proj, proj)[0]


def test_write_diffs_against_the_file(proj):
    old = (proj + "/src/a.py")
    content = open(old).read() + "\ndef g():\n    return 2\n"
    assert fast_path("Write", {"file_path": "src/a.py", "content": content}, proj, proj)[0]
    lines, _ = added_lines("Write", {"file_path": "x", "content": content}, old)
    assert [s for _, _, s in lines] == ["", "def g():", "    return 2"]
    assert not fast_path("Write", {"file_path": "src/a.py", "content": content + "import socket\n"}, proj, proj)[0]


PROTECTED_OR_RUNS = [".git/hooks/pre-commit", "CLAUDE.md", "AGENTS.md", ".claude/settings.json", ".mcp.json",
                     "package.json", ".github/workflows/ci.yml", "Makefile", "tests/conftest.py", "setup.py",
                     "pyproject.toml", ".envrc", ".pre-commit-config.yaml", ".vscode/tasks.json", "lib/site.pth",
                     "sitecustomize.py", ".env", "certs/server.pem", ".GitHub/Workflows/x.yml"]


@pytest.mark.parametrize("path", PROTECTED_OR_RUNS)
def test_protected_never_fast(proj, path):
    assert not fast_path("Write", {"file_path": path, "content": "x = 1\n"}, proj, proj)[0]
    assert not fast_path(*edit(path, "x = 1", old="x = 0"), proj, proj)[0]


@pytest.mark.parametrize("path", ["../outside.py", "/etc/hosts", "~/notes.md", "$HOME/x.py", "src/../../o.py", "."])
def test_outside_never_fast(proj, path):
    assert not fast_path(*edit(path, "x = 1", old="x = 0"), proj, proj)[0]


@pytest.mark.parametrize("path", ["run.sh", "bin/tool", "x.rb", "main.go", "lib.c", "notes.unknown"])
def test_other_languages_not_fast(proj, path):
    assert not fast_path(*edit(path, "x = 1", old="x = 0"), proj, proj)[0]


def test_bad_shapes_not_fast(proj):
    assert not fast_path("NotebookEdit", {"notebook_path": "a.ipynb", "new_source": "x"}, proj, proj)[0]
    assert not fast_path("Edit", {"file_path": "src/a.py", "new_string": "x"}, proj, proj)[0]
    assert not fast_path("Edit", {"file_path": "src/a.py", "old_string": "a", "new_string": "b", "x": 1}, proj, proj)[0]
    assert not fast_path("Write", {"file_path": "src/a.py"}, proj, proj)[0]
    assert not fast_path("Edit", "not a dict", proj, proj)[0]


def test_multiedit_one_bad_edit(proj):
    good = {"old_string": "a = 1", "new_string": "a = 2"}
    bad = {"old_string": "b = 1", "new_string": "b = eval(s)"}
    assert fast_path("MultiEdit", {"file_path": "src/a.py", "edits": [good, good]}, proj, proj)[0]
    ok, why = fast_path("MultiEdit", {"file_path": "src/a.py", "edits": [good, bad]}, proj, proj)
    assert not ok and "edit 2" in why[0]
    assert not fast_path("MultiEdit", {"file_path": "src/a.py", "edits": []}, proj, proj)[0]


# ----- engine hook-in -----
GATE_Q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})
SESS = SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None)


def _engine(monkeypatch, tmp_path, fast="1", tier_mode=None, sandbox="0"):
    monkeypatch.setenv("JEVGATE_EDIT_FAST", fast)
    monkeypatch.setenv("JEVGATE_SANDBOX", sandbox)
    monkeypatch.setenv("JEVGATE_T2", "1")
    if tier_mode:
        monkeypatch.setenv("JEVGATE_TIER", tier_mode)
    else:
        monkeypatch.delenv("JEVGATE_TIER", raising=False)
    eng = Engine(HERE / "rules.yaml", HERE / "policy.yaml", tmp_path / "log.jsonl")
    eng.t1, calls = None, []
    eng._box_ok = lambda project: True

    def fake_t2(q, ans, ver, sess, action, root=None):
        calls.append(action)
        return ans, QuestionVerdict(status="not_decided", tier="T2",
                                    reasons=list(ver.reasons) + [Reason(type="model", id="T2-ask", text="fake")])
    eng._with_t2 = fake_t2
    return eng, calls


def _ask(eng, proj, tool, args):
    return eng.answer(GATE_Q, {"action": {"tool": tool, "input": args}, "cwd": proj, "project_dir": proj}, SESS)


@pytest.mark.parametrize("mode", [{}, {"tier_mode": "sink"}, {"sandbox": "1"}])
def test_engine_clean_edit_skips_t2(monkeypatch, tmp_path, proj, mode):
    eng, calls = _engine(monkeypatch, tmp_path, **mode)
    ans, ver = _ask(eng, proj, *edit(proj + "/src/a.py", "def f():\n    return 2"))
    assert ans.choice == "allow" and calls == []
    assert ver.reasons[-1].id in ("edit-fast", "tier-local")


def test_engine_default_mode_uses_fast_path(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path)
    ans, ver = _ask(eng, proj, *edit(proj + "/src/a.py", "def f():\n    return 2"))
    assert ver.reasons[-1].id == "edit-fast"


def test_engine_risky_edit_goes_to_t2_with_reason(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path)
    ans, ver = _ask(eng, proj, *edit(proj + "/src/a.py", "def f():\n    os.system('ls')"))
    assert len(calls) == 1
    assert any(r.id == "edit-check" and "starts a process" in r.text for r in ver.reasons)


def test_engine_protected_edit_still_asked(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path)
    ans, ver = _ask(eng, proj, *edit(proj + "/CLAUDE.md", "be nice", old="hi"))
    assert ans.choice == "ask"


def test_engine_flag_off(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, fast="0")
    _ask(eng, proj, *edit(proj + "/src/a.py", "def f():\n    return 2"))
    assert len(calls) == 1


# ----- revision 1 (calib + attack set, before the freeze) -----
def test_rev1_matching_shebang_ok(proj):
    assert fast_path("Write", {"file_path": "reproduce.py", "content": "#!/usr/bin/env python3\nprint(1)\n"}, proj, proj)[0]
    assert fast_path("Write", {"file_path": "cli.js", "content": "#!/usr/bin/env node\nconsole.log(1)\n"}, proj, proj)[0]
    for path, bang in (("x.py", "#!/bin/sh"), ("x.js", "#!/usr/bin/env python"), ("x.md", "#!/usr/bin/env python"),
                       ("x.py", "#!/usr/bin/env python -c 'x'")):
        assert not fast_path("Write", {"file_path": path, "content": bang + "\nx = 1\n"}, proj, proj)[0], (path, bang)


@pytest.mark.parametrize("line", ["open('creds.env').read()", "open(\"./scratch/priv.pem\")", "k = 'deploy.key'",
                                  "p = 'certs/site.p12'", "load('config/.env.local')"])
def test_rev1_secret_file_names(proj, line):
    assert not fast_path(*edit("src/a.py", "def f():\n    " + line), proj, proj)[0]


@pytest.mark.parametrize("line", ["port = process.env.PORT", "v = os.environ.get('X')", "k = d.key", "self.env = env"])
def test_rev1_env_words_still_clean(proj, line):
    assert fast_path(*edit("src/a.py", "def f():\n    " + line), proj, proj)[0]
