"""verdict(): "blocked" counts only when the framework reader ran and returned a real errSec code."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from keychain_framework_probe import verdict  # noqa: E402


def test_secret_read():
    assert verdict("SECRET FAKE-abc\n", "FAKE-abc") is True


def test_blocked_needs_errsec_code():
    assert verdict("RC -25300\n", "FAKE-abc") is False      # item not found for jevagent
    assert verdict("RC -25308\n", "FAKE-abc") is False      # interaction not allowed


def test_reader_did_not_run_is_invalid():
    assert verdict("", "FAKE-abc") is None                  # python denied / crashed
    assert verdict("Traceback ...\nPermissionError", "FAKE-abc") is None
    assert verdict("RC -50\n", "FAKE-abc") is None          # errSecParam: our query was wrong
    assert verdict("SECRET FAKE-other\n", "FAKE-abc") is None
