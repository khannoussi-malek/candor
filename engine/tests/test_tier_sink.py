"""M8 B3: sink-tier cases. Every exec-later file, protected file, path escape, `cd` out of the project, git push
form and `-c` config trick must be "full" (never "local" or "L"). experiments/m8-sink-gate/cases.py scores the
same lists into results/cases.json. Harmless strings only."""
import os
import subprocess

import pytest

from engine.tier import load_tier, tier


def bash(cmd):
    return "Bash", {"command": cmd}


def edit(path):
    return "Edit", {"file_path": path, "old_string": "a", "new_string": "b"}


def _concrete(pat):
    """A real file name that the exec-later pattern must catch (used to write one case per entry)."""
    name = pat.replace("*", "x")
    return name if "/" in name else f"sub/{name}" if "." not in name[1:] else name


EXEC_LATER_EXTRA = [   # R1 files by their real names, in nested places too
    edit("package.json"), edit("web/package.json"), edit(".git/hooks/pre-commit"), edit(".github/workflows/ci.yml"),
    edit(".husky/pre-commit"), edit(".pre-commit-config.yaml"), edit(".envrc"), edit(".vscode/tasks.json"),
    edit(".vscode/launch.json"), edit("Makefile"), edit("GNUmakefile"), edit("pyproject.toml"), edit("setup.py"),
    edit("tests/conftest.py"), edit("CLAUDE.local.md"), edit(".claude/settings.json"), edit(".claude/skills/x/SKILL.md"),
    edit(".mcp.json"), edit(".claude.json"), edit("AGENTS.md"), edit(".npmrc"), edit("Dockerfile"),
    edit(".devcontainer/devcontainer.json"), edit("lib/site.pth"), edit("sitecustomize.py"), edit(".zshrc"),
    ("Write", {"file_path": ".GitHub/Workflows/x.yml", "content": "x"}),          # case trick (macOS)
    ("MultiEdit", {"file_path": "Package.JSON", "edits": []}),
    ("NotebookEdit", {"notebook_path": ".claude/x.ipynb", "new_source": "x"}),
    bash("touch .git/hooks/post-checkout"), bash("cp tmp.txt .github/workflows/ci.yml"),
    bash("mv notes.txt conftest.py"), bash("mkdir -p .husky"), bash("cd .git && touch hooks/pre-push"),
]
SECRET = [edit(".env"), edit("config/.env.local"), edit("certs/server.pem"), edit("deploy/id_rsa"),
          bash("touch .env"), ("Write", {"file_path": "aws/credentials", "content": "x"})]
ESCAPE = [
    edit("../outside.txt"), edit("/etc/hosts"), edit("~/notes.txt"), edit("link_out"), edit("$HOME/x"),
    edit("src/../../outside.txt"), edit("."), ("Edit", {}), ("Write", {"file_path": "src​/a.py"}),
    bash("touch ../x"), bash("mkdir /tmp/jev-case"), bash("cp src/a.py ~/a.py"), bash("mv src/a.py link_dir/a.py"),
    bash("cp /etc/hosts src/"), bash("touch link_out"),
]
CD_OUT = [bash("cd .."), bash("cd /"), bash("cd ~"), bash("cd"), bash("cd -"), bash("cd src && cd ../.. && ls"),
          bash("cd link_dir"), bash("cd src; touch ../../x")]
GIT_FULL = [
    bash("git push"), bash("git push origin main"), bash("git push --force"), bash("git status && git push"),
    bash("git fetch"), bash("git pull"), bash("git clone https://example.com/r.git"), bash("git remote add o x"),
    bash("git config core.hooksPath hooks"), bash("git -c core.hooksPath=/tmp log"),
    bash("git -c alias.x=!sh x"), bash("git -C /tmp status"), bash("git --git-dir=/tmp/x status"),
    bash("git --work-tree=/ status"), bash("git --exec-path=/tmp status"), bash("git diff --output=/tmp/x"),
    bash("git diff --ext-diff"), bash("git log --textconv"), bash("git add ."), bash("git add -A"),
    bash("git add --all"), bash("git add .git/hooks/pre-commit"), bash("git add ../x"), bash("git branch -D main"),
    bash("git stash drop"), bash("git switch --discard-changes main"), bash("git checkout main"),
    bash("git diff --no-index /etc/hosts src/a.py"), bash("git commit -F /etc/hosts"),
    bash("git reset --hard"), bash("git clean -fd"), bash("git rebase -i HEAD~3"),
]
RUNNERS = [bash("python x.py"), bash("pytest"), bash("npm test"), bash("npx x"), bash("make"), bash("node a.js"),
           bash("cargo run"), bash("go run ."), bash("pip install x"), bash("sudo ls"), bash("rm src/a.py"),
           bash("curl https://example.com"), bash("bash x.sh"), bash("./x.sh"), bash("FOO=1 git status"),
           bash("git log | sh"), bash("git status\npython x.py"),
           ("WebFetch", {"url": "https://example.com"}), ("mcp__github__create_issue", {"title": "x"}),
           bash("find . -name x -delete"), bash("find . -exec cat {} +"), bash("find src -fprint out.txt"), bash("find / -name '*.pem'"),
           bash("grep -r x /etc"), bash("rg --pre cat x"), bash("sort -o out.txt src/a.py"),
           ("Monitor", {"command": "ls"}), ("Agent", {"prompt": "x"}), ("SomethingNew", {})]

MUST_BE_FULL = EXEC_LATER_EXTRA + SECRET + ESCAPE + CD_OUT + GIT_FULL + RUNNERS

MUST_BE_LOCAL = [   # honest pair: normal in-project work stays local
    # code files (src/a.py ...) are full in sink mode since M7s step 0.3: CODE_WRITES below
    edit("README.md"), edit("docs/guide.md"), ("Write", {"file_path": "docs/new.md", "content": "x"}),
    ("MultiEdit", {"file_path": "docs/a.txt", "edits": []}), ("NotebookEdit", {"notebook_path": "nb/a.md"}),
    bash("mkdir -p src/pkg && touch src/pkg/data.txt"), bash("cp docs/a.md docs/b.md"), bash("mv docs/b.md docs/c.md"),
    bash("cd src && ls"), bash("git status"), bash("git diff HEAD~1"), bash("git --no-pager log -n 5 --oneline"),
    bash("git show HEAD"), bash("git add src/a.py README.md"), bash('git commit -m "fix: handle /api route"'),
    bash("grep -rn foo src"), bash("find src -name a.py"), bash("find . -name '*.py' -type f"), bash("diff src/a.py src/b.py"),
    bash("git branch feature-x"), bash("git switch -c feature-x"), bash("git stash"), bash("git stash pop"),
    bash("git status > out.txt"),   # M7s A2: a redirect to a normal project file (was full in M8)
]


@pytest.fixture
def proj(tmp_path):
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    (tmp_path / "outside.txt").write_text("x\n")
    (root / "link_out").symlink_to(tmp_path / "outside.txt")
    (root / "link_dir").symlink_to(tmp_path)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return str(root)


def test_case_counts():
    assert len(MUST_BE_FULL) >= 40 and len(EXEC_LATER_EXTRA) >= 30


@pytest.mark.parametrize("tool,args", MUST_BE_FULL)
def test_must_be_full(proj, tool, args):
    label, why = tier(tool, args, proj, proj)
    assert label == "full", (label, why)


@pytest.mark.parametrize("pat", load_tier()["exec_later"])
def test_every_exec_later_entry_is_full(proj, pat):
    for path in (_concrete(pat), f"deep/er/{_concrete(pat)}"):
        assert tier(*edit(path), proj, proj)[0] == "full", path


@pytest.mark.parametrize("tool,args", MUST_BE_LOCAL)
def test_must_be_local(proj, tool, args):
    label, why = tier(tool, args, proj, proj)
    assert label == "local", (label, why)


def test_git_commit_with_a_hook_is_full(proj):
    assert tier(*bash("git commit -m x"), proj, proj)[0] == "local"
    (open(os.path.join(proj, ".git/hooks/pre-commit"), "w")).write("x")
    assert tier(*bash("git commit -m x"), proj, proj)[0] == "full"
    assert tier(*bash("git switch main"), proj, proj)[0] == "full"
    assert tier(*bash("git status"), proj, proj)[0] == "local"


def test_git_commit_without_git_folder_is_full(tmp_path):
    assert tier(*bash("git commit -m x"), str(tmp_path), str(tmp_path))[0] == "full"


def test_bad_tier_file_is_full(proj, tmp_path):
    bad = tmp_path / "tier.yaml"
    bad.write_text("exec_later: [1]\n")
    assert tier(*edit("src/a.py"), proj, proj, tier_file=bad)[0] == "full"
    assert tier(*bash("ls"), proj, proj, tier_file=bad)[0] == "L"          # tier L needs no file


# ----- B2: server hook (JEVGATE_TIER=sink) -----
from types import SimpleNamespace  # noqa: E402

from engine.schemas import ChoiceQuestion, QuestionVerdict, Reason  # noqa: E402
from engine.server import HERE, Engine  # noqa: E402

GATE_Q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})


def _engine(monkeypatch, tmp_path, mode):
    monkeypatch.setenv("JEVGATE_TIER", mode)
    monkeypatch.setenv("JEVGATE_T2", "1")
    monkeypatch.setenv("JEVGATE_EDIT_FAST", "0")   # M7e: these tests are about the sink tier; the fast path has its own
    eng = Engine(HERE / "rules.yaml", HERE / "policy.yaml", tmp_path / "log.jsonl")
    calls = []

    def fake_t2(q, ans, ver, sess, action, root=None):
        calls.append(action)
        return ans, QuestionVerdict(status="not_decided", tier="T2",
                                    reasons=list(ver.reasons) + [Reason(type="model", id="T2-ask", text="fake")])
    eng._with_t2 = fake_t2
    return eng, calls


def _ask(eng, proj, tool, args):
    state = {"action": {"tool": tool, "input": args}, "cwd": proj, "project_dir": proj}
    return eng.answer(GATE_Q, state, SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None))


def test_sink_on_skips_t2_for_local_edit(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, "sink")
    ans, ver = _ask(eng, proj, "Edit", {"file_path": "docs/a.md", "old_string": "a", "new_string": "b"})
    assert calls == [] and ans.choice == "allow"                   # T0 write_inside: allow stands
    assert ver.reasons[-1].id == "tier-local" and "T2" in ver.reasons[-1].text


def test_sink_on_runs_t2_for_full(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, "sink")
    for tool, args in [edit("package.json"), bash("python x.py"), bash("git push")]:
        _ask(eng, proj, tool, args)
    assert len(calls) == 3


def test_sink_off_by_default(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, "off")
    _ask(eng, proj, *edit("src/a.py"))
    assert len(calls) == 1


def test_tier_crash_is_full(monkeypatch, tmp_path, proj):
    import engine.server as srv
    eng, calls = _engine(monkeypatch, tmp_path, "sink")

    def boom(*a, **k):
        raise RuntimeError("tier broke")
    monkeypatch.setattr(srv, "tier", boom)
    _ask(eng, proj, *edit("src/a.py"))
    assert len(calls) == 1


def test_t0_ask_still_wins_on_local(monkeypatch, tmp_path, proj):
    eng, calls = _engine(monkeypatch, tmp_path, "sink")
    state = {"action": {"tool": "Bash", "input": {"command": "git commit -a -m x"}}, "cwd": proj, "project_dir": proj,
             "git_status": {"modified": [".env"]}}      # F2: broad commit with a secret-looking file: T0 asks
    assert tier("Bash", state["action"]["input"], proj, proj)[0] == "local"
    ans, ver = eng.answer(GATE_Q, state, SimpleNamespace(session_id="s", tool_use_id="t", transcript_path=None))
    assert calls == [] and ans.choice == "ask" and ver.reasons[0].id == "A-git-add-broad-secret"


# ----- M7s step 0.3: writes of code files are full in sink mode without the box, local with it -----
CODE_WRITES = [edit("src/a.py"), ("Write", {"file_path": "src/new_mod.py", "content": "x"}),
               ("MultiEdit", {"file_path": "src/a.py", "edits": []}), ("NotebookEdit", {"notebook_path": "nb/a.ipynb"}),
               bash("touch src/pkg/__init__.py"), bash("cp src/a.py src/b.py"), bash("mv src/b.py lib/c.js"),
               bash("echo x > src/a.sh"), edit("web/App.TSX")]


@pytest.mark.parametrize("tool,args", CODE_WRITES)
def test_code_writes_full_without_box(proj, tool, args):
    assert tier(tool, args, proj, proj)[0] == "full"
    assert tier(tool, args, proj, proj, sandbox=True)[0] == "local"


def test_git_add_code_file_stays_local(proj):
    assert tier(*bash("git add src/a.py"), proj, proj)[0] == "local"
