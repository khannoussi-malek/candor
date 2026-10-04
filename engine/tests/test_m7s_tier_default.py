"""M7s step 0.2 (PO fix 5, po/reviews/M8.md): the sink tier is experimental and default off, and nothing that installs
or starts jevgate for the user sets JEVGATE_TIER."""
from pathlib import Path

from engine.server import HERE, Engine

ROOT = HERE.parent
INSTALL_DIRS = [ROOT / "doors"] + [p for p in ROOT.glob("jevgate*") if p.is_dir()]


def test_tier_default_off(monkeypatch, tmp_path):
    monkeypatch.delenv("JEVGATE_TIER", raising=False)
    eng = Engine(HERE / "rules.yaml", HERE / "policy.yaml", tmp_path / "log.jsonl")
    assert eng.tier_mode == "off"


def test_install_never_sets_tier():
    files = [f for d in INSTALL_DIRS for f in d.rglob("*")
             if f.is_file() and f.suffix in {".py", ".sh", ".json", ".md", ".toml", ".yaml"} and not f.name.startswith("test_")]
    assert files
    assert [str(f) for f in files if "JEVGATE_TIER" in f.read_text(errors="replace")] == []
