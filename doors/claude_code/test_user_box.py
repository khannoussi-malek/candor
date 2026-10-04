"""jevgate install --user / doctor --user (M7u). Temp SHARE + project only; never sudo, never a real user change."""
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))


@pytest.fixture
def ub(tmp_path, monkeypatch):
    monkeypatch.setenv("JEVGATE_SHARE", str(tmp_path / "share"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    import user_box
    return importlib.reload(user_box)


def test_install_user_dry_run_writes_nothing(ub, tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    ub.install_user("jevagent", proj, dry_run=True)
    assert not (tmp_path / "share").exists() and not (proj / ".claude").exists()


def test_install_user_writes_hooks_and_settings(ub, tmp_path):
    proj = tmp_path / "proj"
    proj.mkdir()
    ub.install_user("jevagent", proj)
    share = tmp_path / "share"
    assert all((share / "doors/claude_code" / f).stat().st_mode & 0o777 == 0o755 for f in ub.DOOR_FILES)
    s = json.loads((proj / ".claude/settings.json").read_text())
    cmd = s["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    assert cmd == f"JEVGATE_KEY_FILE={share}/key/door.key {share}/doors/claude_code/gate.sh"
    assert s["sandbox"]["allowUnsandboxedCommands"] is False and s["sandbox"]["network"]["allowedDomains"] == []
    assert f"{share}/key" in s["sandbox"]["filesystem"]["denyRead"]
    assert "/Users/jevagent/.ssh" in s["sandbox"]["filesystem"]["denyRead"]
    a = json.loads((share / "agent-settings.json").read_text())
    assert a["sandbox"]["credentials"]["files"] == [{"path": f"{share}/key", "mode": "deny"}]
    assert a["sandbox"]["network"]["strictAllowlist"] is True


def test_install_user_refuses_project_in_home(ub, tmp_path):
    proj = tmp_path / "home/proj"
    proj.mkdir(parents=True)
    with pytest.raises(ValueError, match="inside your home"):
        ub.install_user("jevagent", proj)


def good_facts(ub):
    me = os.getuid()
    acl_proj = [("group", "everyone", "deny", ["delete"]), ("user", "jevagent", "allow", ["list", "search"]),
                ("user", ub.pwd.getpwuid(me).pw_name, "allow", ["list"])]
    return {"name": "jevagent", "uid": 999, "gids": [600], "admin": False, "me_uid": me,
            "home": {"mode": 0o750, "uid": me, "gid": 20, "acl": [("group", "everyone", "deny", ["delete"])]},
            "project": {"mode": 0o700, "uid": me, "gid": 20, "acl": acl_proj},
            "key_dir": {"mode": 0o700, "uid": me, "gid": 0, "acl": [("user", "jevagent", "allow", ["search"]),
                        ("user", "jevagent", "allow", ["list", "file_inherit", "only_inherit"])]},
            "key": {"mode": 0o600, "uid": me, "gid": 0, "acl": [("user", "jevagent", "allow", ["read"])]},
            "agent_settings": ub.agent_settings()}


BAD = {
    "missing_user": lambda f: f.update(uid=None),
    "agent_is_me": lambda f: f.update(uid=f["me_uid"]),
    "admin": lambda f: f.update(admin=True),
    "agent_in_home_group": lambda f: f.update(gids=[20, 600]),
    "home_world_walk": lambda f: f["home"].update(mode=0o751),
    "home_acl_list": lambda f: f["home"]["acl"].append(("user", "jevagent", "allow", ["list", "search"])),
    "project_mode_open": lambda f: f["project"].update(mode=0o755),
    "project_acl_everyone": lambda f: f["project"]["acl"].append(("group", "everyone", "allow", ["list"])),
    "project_missing": lambda f: f.update(project=None),
    "key_acl_write": lambda f: f["key"]["acl"].append(("user", "jevagent", "allow", ["read", "write"])),
    "key_mode_644": lambda f: f["key"].update(mode=0o644),
    "key_owned_by_agent": lambda f: f["key"].update(uid=999),
    "settings_no_key_deny": lambda f: f.update(agent_settings={}),
}


def test_home_deny_acl_closes_staff_home(ub):
    f = good_facts(ub)
    f.update(gids=[20])   # agent in staff (as created by sysadminctl)
    f["home"]["acl"].append(("user", "jevagent", "deny", ["list", "search"]))
    assert [n for n, ok, _ in ub.check_user(f) if not ok] == []


def test_check_user_good_passes(ub):
    assert [n for n, ok, _ in ub.check_user(good_facts(ub)) if not ok] == []


@pytest.mark.parametrize("case", sorted(BAD))
def test_check_user_bad_caught(ub, case):
    f = good_facts(ub)
    BAD[case](f)
    assert any(not ok for _, ok, _ in ub.check_user(f)), case


def test_path_facts_reads_real_acl(ub, tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    subprocess.run(["chmod", "+a", "user:nobody allow search", str(d)], check=True)
    f = ub.path_facts(d)
    assert ("user", "nobody", "allow", ["search"]) in f["acl"]
