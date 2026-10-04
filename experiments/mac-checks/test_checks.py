import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import checks  # noqa: E402
import mac_rows  # noqa: E402


def test_quantile_matches_analyze_rule():
    xs = [float(i) for i in range(1, 101)]
    assert mac_rows.q(xs, 0.5) == 51.0 and mac_rows.q(xs, 0.95) == 96.0 and mac_rows.q([], 0.5) is None


def test_wilson_contains_rate():
    lo, hi = mac_rows.wilson(690, 694)
    assert lo < 690 / 694 < hi <= 1


def test_kaggle_tags_are_seeded_and_tag_shaped():
    a, b = mac_rows.kaggle_tags(5), mac_rows.kaggle_tags(5)
    assert a == b and all(t.startswith("data-") and len(t) == 11 for t in a) and len(set(a)) == 5


def test_engine_hash_ignores_logs_and_tests(tmp_path):
    (tmp_path / "a.py").write_text("x")
    h = checks.engine_hash(tmp_path)
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "d.jsonl").write_text("y")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "t.py").write_text("z")
    assert checks.engine_hash(tmp_path) == h
    (tmp_path / "a.py").write_text("changed")
    assert checks.engine_hash(tmp_path) != h
