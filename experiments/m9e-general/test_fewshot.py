"""engine/fewshot.py checks. Run: python -m pytest experiments/m9e-general/test_fewshot.py -q"""
import numpy as np
import pytest

from engine import fewshot


def test_fit_recovers_overconfidence():
    rng = np.random.default_rng(0)
    probs, gold = [], []
    for _ in range(50):  # true p = 0.7 for option 0, model says 0.95 -> needs T > 1
        probs.append(np.array([0.95, 0.05]))
        gold.append(0 if rng.random() < 0.7 else 1)
    assert fewshot.fit_T(probs, gold) > 1.5


def test_with_profile_keeps_input_and_tau():
    calib = {"choice": {"T": 1.22, "tau": 0.5}, "orders": 2}
    out = fewshot.with_profile(calib, {"types": {"choice": {"T": 2.0, "n": 30}}})
    assert out["choice"] == {"T": 2.0, "tau": 0.5} and calib["choice"]["T"] == 1.22


def test_build_limits_and_gold():
    r = [("noul", [[0.9, 0.1], [0.8, 0.2]], fewshot.gold_index("noul", ["true", "false"], True))] * 20
    assert fewshot.build(r)["types"]["noul"]["n"] == 20
    with pytest.raises(ValueError):
        fewshot.build(r[:19])
    with pytest.raises(ValueError):
        fewshot.gold_index("choice", ["a", "b"], "c")


def test_name_check_and_roundtrip(tmp_path):
    for bad in ("../x", "", "a/b", "x" * 65):
        with pytest.raises(ValueError):
            fewshot.check_name(bad)
    fewshot.save("me", {"types": {"choice": {"T": 1.5, "n": 20}}}, tmp_path)
    assert fewshot.load("me", tmp_path)["types"]["choice"]["T"] == 1.5
