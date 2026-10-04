"""jevgate install --sandbox / doctor, against a temp HOME and project only (never the real ~/.claude)."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("jevgate", Path(__file__).with_name("jevgate.py"))
jevgate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jevgate)


@pytest.fixture
def env(tmp_path, monkeypatch):
    h = tmp_path / "home"
    proj = h / "proj"
    proj.mkdir(parents=True)
    for p in jevgate.PROTECTED:
        (h / p).mkdir(parents=True)
    monkeypatch.setenv("HOME", str(h))
    monkeypatch.setenv("JEVGATE_MANAGED_DIR", str(tmp_path / "managed"))
    monkeypatch.setattr(jevgate, "MANAGED_DIR", tmp_path / "managed")
    jevgate.install(proj, sandbox=True)
    return h, proj, tmp_path / "managed"


def failed(proj):
    return [n for n, ok, _ in jevgate.check(proj) if not ok]


def edit(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(jevgate.merge(jevgate.load(path), data)))


def test_fresh_install_passes(env):
    h, proj, _ = env
    assert failed(proj) == []
    s = json.loads((proj / ".claude/settings.json").read_text())
    assert s["sandbox"]["network"]["allowedDomains"] == []
    assert "allowLocalBinding" not in s["sandbox"]["network"]
    assert s["hooks"]["PreToolUse"][0]["hooks"][0]["command"].endswith("doors/claude_code/gate.sh")
    assert json.loads((h / ".claude/settings.json").read_text())["sandbox"]["network"]["strictAllowlist"] is True


def test_install_is_idempotent_and_keeps_user_keys(env):
    h, proj, _ = env
    edit(proj / ".claude/settings.json", {"model": "x"})
    before = json.loads((proj / ".claude/settings.json").read_text())
    jevgate.install(proj, sandbox=True)
    after = json.loads((proj / ".claude/settings.json").read_text())
    assert after == before and after["model"] == "x"


def test_no_sandbox_install_fails_doctor(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(jevgate, "MANAGED_DIR", tmp_path / "managed")
    jevgate.install(tmp_path, sandbox=False)
    assert "box on (sandbox.enabled)" in failed(tmp_path)


@pytest.mark.parametrize("scope,data,want", [
    ("local", {"sandbox": {"enabled": False}}, "box on (sandbox.enabled)"),
    ("project", {"sandbox": {"allowUnsandboxedCommands": True}}, "unsandboxed calls off (allowUnsandboxedCommands:false)"),
    ("local", {"sandbox": {"excludedCommands": ["docker *"]}}, "no excludedCommands in any scope"),
    ("user", {"sandbox": {"excludedCommands": ["git"]}}, "no excludedCommands in any scope"),
    ("managed", {"sandbox": {"enabled": False}}, "box on (sandbox.enabled)"),
    ("local", {"sandbox": {"network": {"allowLocalBinding": True}}}, "no allowLocalBinding"),
    ("local", {"sandbox": {"network": {"allowAllUnixSockets": True}}}, "no unix sockets"),
    ("user", {"sandbox": {"filesystem": {"disabled": True}}}, "filesystem isolation on"),
    ("user", {"sandbox": {"allowAppleEvents": True}}, "no Apple Events"),
    ("local", {"sandbox": {"failIfUnavailable": False}}, "box required (failIfUnavailable)"),
])
def test_doctor_catches(env, scope, data, want):
    h, proj, managed = env
    path = {"user": h / ".claude/settings.json", "project": proj / ".claude/settings.json",
            "local": proj / ".claude/settings.local.json", "managed": managed / "managed-settings.json"}[scope]
    edit(path, data)
    assert want in failed(proj)


def test_doctor_catches_missing_strict_allowlist(env):
    h, proj, _ = env
    (h / ".claude/settings.json").write_text("{}")
    edit(proj / ".claude/settings.json", {"sandbox": {"network": {"strictAllowlist": True}}})   # ignored in project scope
    assert failed(proj) == ["strictAllowlist in user/managed settings"]


def test_doctor_catches_reopened_or_missing_protected_path(env):
    h, proj, _ = env
    edit(proj / ".claude/settings.local.json", {"sandbox": {"filesystem": {"allowRead": ["~/.ssh"]}}})
    assert failed(proj) == [f"protected path unreadable: {jevgate.real(h / '.ssh')}"]


def test_doctor_uses_real_path_of_symlinked_secret_dir(env, tmp_path):
    h, proj, _ = env
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (h / ".aws").rmdir()
    (h / ".aws").symlink_to(elsewhere)   # deny was written for the old real path
    assert failed(proj) == [f"protected path unreadable: {jevgate.real(elsewhere)}"]
    jevgate.install(proj, sandbox=True)   # re-install writes the new real path
    assert failed(proj) == []


def test_secret_env_names_picks_up_present_secrets():
    names = jevgate.secret_env_names({"MY_SERVICE_TOKEN": "x", "PATH": "/bin"})
    assert "MY_SERVICE_TOKEN" in names and "PATH" not in names and "GITHUB_TOKEN" in names


def test_cli_exit_codes(env):
    h, proj, _ = env
    assert jevgate.main(["doctor", "--box", "--project", str(proj)]) == 0
    edit(proj / ".claude/settings.local.json", {"sandbox": {"enabled": False}})
    assert jevgate.main(["doctor", "--box", "--project", str(proj), "--json"]) == 1
    (proj / ".claude/settings.local.json").write_text("[1]")
    assert jevgate.main(["doctor", "--box", "--project", str(proj)]) == 2


@pytest.mark.parametrize("entry", ["~/", "~/**", "/", "~/.jev*"])
def test_doctor_catches_broad_or_glob_reopen(env, entry):
    h, proj, _ = env
    edit(proj / ".claude/settings.local.json", {"sandbox": {"filesystem": {"allowRead": [entry]}}})
    assert f"protected path unreadable: {jevgate.real(h / '.jevgate')}" in failed(proj)


def test_doctor_reopen_through_symlinked_home(env, tmp_path, monkeypatch):
    h, proj, _ = env
    link = tmp_path / "homelink"
    link.symlink_to(h)
    edit(proj / ".claude/settings.local.json", {"sandbox": {"filesystem": {"allowRead": [f"{link}/.ssh"]}}})
    assert f"protected path unreadable: {jevgate.real(h / '.ssh')}" in failed(proj)


@pytest.mark.parametrize("data", [{"sandbox": {"enabled": False}}, {"sandbox": {"allowUnsandboxedCommands": True}},
                                  {"sandbox": {"failIfUnavailable": False}}])
def test_doctor_catches_weak_switch_in_lower_scope(env, data):
    h, proj, _ = env   # project scope (install) sets the safe value; user scope weakens it: still a FAIL (M7u 0.4)
    edit(h / ".claude/settings.json", data)
    assert failed(proj) == ["no scope turns a box switch off"]


def test_doctor_names_scope_of_excluded_commands(env):
    h, proj, managed = env
    edit(proj / ".claude/settings.json", {"sandbox": {"excludedCommands": ["make"]}})
    detail = {n: v for n, ok, v in jevgate.check(proj)}["no excludedCommands in any scope"]
    assert list(detail.values()) == [["make"]] and next(iter(detail)).startswith("project: ")


def test_doctor_non_object_sandbox_fails_not_crashes(env):
    h, proj, _ = env
    edit(proj / ".claude/settings.local.json", {"sandbox": False})
    assert failed(proj) == ["sandbox is an object in every scope"]


def test_doctor_text_says_what_it_cannot_see(env, capsys):
    h, proj, _ = env
    jevgate.doctor(proj)
    out = capsys.readouterr().out
    assert "CANNOT see" in out and "--settings" in out and "server-managed" in out
