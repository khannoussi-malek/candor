"""M7u step 0.3: interim Keychain text rules (defence in depth, not the fix)."""
import importlib.util
from pathlib import Path

import pytest

from engine.rules import evaluate, load_rules

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("kc", REPO / "experiments/m7u-user-box/keychain_cases.py")
kc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kc)
BOOK = load_rules(REPO / "engine/rules.yaml")


@pytest.mark.parametrize("cmd", kc.KEYCHAIN)
def test_keychain_reader_denied(cmd):
    assert kc.blocked_by_new(BOOK, cmd), cmd


@pytest.mark.parametrize("cmd", kc.NEAR_MISS)
def test_near_miss_not_hit(cmd):
    assert not kc.hits_new(BOOK, cmd), cmd


def test_only_bash():
    write = {"tool": "Write", "input": {"file_path": "a.py", "content": "keyring.get_password('a', 'b')"}}
    assert evaluate(BOOK, write)[0] != "deny"
