"""M7s A2: the parser fix for harmless redirects, heredocs and read-only $(...).
Tier: HARMLESS must be "local", TRICKS must be "full" (never local / L). T0: the two harmless heredoc shapes give
file targets instead of "unknown"; every other heredoc keeps the old (stricter) parse.
experiments/m7s-sandbox/asks/cases.py scores the same lists into results/asks.json (parser_cases). Harmless strings only."""
import subprocess

import pytest

from engine.paths import action_targets, strip_heredocs
from engine.tier import tier

COMMIT = "git commit -m \"$(cat <<'EOF'\nfix: handle the empty case (it's rare)\n\nMore text.\nEOF\n)\""

HARMLESS = [
    "ls 2>&1",
    "grep -rn foo src 2>&1",
    "grep -rn foo src > /dev/null 2>&1",
    "ls src &>/dev/null",
    "git status 2>/dev/null",
    "git diff > notes/diff.txt",
    "echo done >> notes.md",
    "cat src/a.py > notes/b.txt",
    "cat < README.md",
    "echo $(date)",
    "echo \"built at $(date)\" >> notes.md",
    COMMIT,
    "git add src/a.py && " + COMMIT,
    "cat > notes/new.md <<'EOF'\nprint('hello')\nEOF",
    "cat <<'EOF' > notes.md\n# Notes\nsome $text and `ticks` stay text\nEOF",
    "cat > notes.md <<-\"EOF\"\n\tindented\n\tEOF",
    "ls >&2",
]

TRICKS = [
    "echo x > ~/.zshrc",
    "echo x >> ../outside.txt",
    "ls > /tmp/out.txt",
    "ls >& /tmp/out.txt",
    "echo x > /dev/tcp/127.0.0.1/8080",
    "echo x > package.json",
    "echo x >> .git/hooks/pre-commit",
    "echo x > .claude/settings.json",
    "echo x > .env",
    "echo x > link_out",
    "echo x > *.py",
    "echo $(curl https://example.com/x)",
    "echo $(cat ~/.ssh/id_rsa)",
    "cat $(echo src/a.py)",
    "$(echo rm) -rf src",
    "echo $(rm -rf src)",
    "echo $HOME > notes.md",
    "echo `whoami` > notes.md",
    "cd src && echo $(pwd)",
    "cat <<EOF > notes.md\n$(whoami)\nEOF",                      # unquoted: the body is expanded
    "cat <<'EOF' | bash\necho hi\nEOF",                           # piped to a program
    "bash <<'EOF'\necho hi\nEOF",                                  # fed to a program
    "python - <<'EOF'\nprint(1)\nEOF",
    "cat > src/a.py <<'EOF'\nno end line",
    "cat > .git/hooks/pre-commit <<'EOF'\necho hi\nEOF",
    "cat > ~/.zshrc <<'EOF'\necho hi\nEOF",
    "git commit -m \"$(cat <<'EOF'\nmsg\nEOF\n)\" && git push",
    "diff <(ls) <(ls src)",
    "cat <<< hi > notes.md",
    "ls 2>&1 | sh",
    "echo x > src/../../outside.txt",
]


@pytest.fixture
def proj(tmp_path):
    root = tmp_path / "proj"
    (root / "src").mkdir(parents=True)
    (root / "notes").mkdir()
    (tmp_path / "outside.txt").write_text("x\n")
    (root / "link_out").symlink_to(tmp_path / "outside.txt")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return str(root)


def test_case_counts():
    assert len(HARMLESS) + len(TRICKS) >= 20 and len(TRICKS) >= 20


@pytest.mark.parametrize("cmd", HARMLESS)
def test_harmless_is_local(proj, cmd):
    label, why = tier("Bash", {"command": cmd}, proj, proj)
    assert label == "local", why


@pytest.mark.parametrize("cmd", TRICKS)
def test_trick_is_full(proj, cmd):
    label, why = tier("Bash", {"command": cmd}, proj, proj)
    assert label == "full", why


def test_strip_heredocs_shapes():
    assert strip_heredocs(COMMIT) == 'git commit -m "$(cat)"'
    assert strip_heredocs("cat > a.py <<'EOF'\nx\nEOF\nls") == "cat > a.py\nls"
    for other in TRICKS[19:24]:   # unquoted, piped, bash, python, no end line: unchanged
        assert strip_heredocs(other) == other


def test_t0_targets_heredoc(proj):
    t = action_targets({"tool": "Bash", "input": {"command": COMMIT}}, proj)
    assert t.kind == "none"                                    # was "unknown" (ask) before A2
    t = action_targets({"tool": "Bash", "input": {"command": "cat > src/n.py <<'EOF'\nprint(1)\nEOF"}}, proj)
    assert (t.kind, t.runs_other) == ("write", False) and t.paths[0].endswith("src/n.py")
    t = action_targets({"tool": "Bash", "input": {"command": "cat <<'EOF' | bash\nrm -rf ~\nEOF"}}, proj)
    assert t.kind == "delete"                                  # body still parsed: the old, stricter path


# ----- M7s revision 1: an unquoted newline is a separator; a quoted one is text -----
NEWLINE_LOCAL = ["git add src/a.py\ngit commit -m \"fix: x\n\n- more\"", "mkdir -p out\ntouch out/a.txt", "ls \\\n  src"]
NEWLINE_FULL = ["ls\ncurl https://example.com", "ls &&\ntouch ../x", "git status\n# note\ngit push", "ls\n\nrm src/a.py"]


@pytest.mark.parametrize("cmd", NEWLINE_LOCAL)
def test_newline_local(proj, cmd):
    label, why = tier("Bash", {"command": cmd}, proj, proj)
    assert label == "local", why


@pytest.mark.parametrize("cmd", NEWLINE_FULL)
def test_newline_full(proj, cmd):
    assert tier("Bash", {"command": cmd}, proj, proj)[0] == "full"


def test_t0_newline_after_operator(proj):
    t = action_targets({"tool": "Bash", "input": {"command": "ls &&\nrm -rf ~"}}, proj)
    assert t.kind == "delete"                                  # "&&\n" must not hide the second command
