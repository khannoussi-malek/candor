"""Few-shot user calibration (M9e lane G): fit one temperature per question type from 20-50 user examples.

A profile is a small JSON file in ~/.jevgate/calib/<name>.json: {"name", "types": {qtype: {"T", "n"}}}.
A general request that names a profile uses its T instead of the shipped one; tau and the other flag
settings stay the shipped ones. Only the general model (Choice / Score / Noul for users) reads it:
gate questions and T2 never call General.answer, so guard decisions cannot change.
Method: temperature scaling (Guo et al. 2017, arXiv 1706.04599); fit by NLL on a grid (G1 checks k=20/50).
"""
import json
import re
from pathlib import Path

import numpy as np

CALIB_DIR = Path.home() / ".jevgate" / "calib"
NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
MIN_EXAMPLES, MAX_EXAMPLES = 20, 50
T_GRID = np.geomspace(0.2, 10.0, 400)


def combine(orders) -> np.ndarray:
    """Mean of the option orders (as engine.general.finalize)."""
    return np.mean(np.asarray(orders, float), axis=0)


def fit_T(probs: list, gold: list) -> float:
    """T that minimises the mean NLL of the gold options. probs: combined (order-mean) rows, any widths."""
    if not probs:
        raise ValueError("no examples")
    best, best_nll = 1.0, np.inf
    logs = [np.log(np.clip(p, 1e-9, 1)) for p in probs]
    for T in T_GRID:
        nll = 0.0
        for z, g in zip(logs, gold):
            z = z / T
            nll -= z[g] - (z.max() + np.log(np.exp(z - z.max()).sum()))
        if nll < best_nll:
            best, best_nll = float(T), nll
    return best


def with_profile(calib: dict, profile: dict) -> dict:
    """New calib dict: the profile's T per type over the shipped calibration (input not changed)."""
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in (calib or {}).items()}
    for qtype, v in profile.get("types", {}).items():
        out[qtype] = {**out.get(qtype, {}), "T": float(v["T"])}
    return out


def check_name(name: str) -> str:
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError("profile name: 1-64 letters, digits, '_' or '-'")
    return name


def gold_index(qtype: str, keys: list, expected) -> int:
    """Where the user's expected answer sits in the key list (noul: true/false; score: level index)."""
    if qtype == "noul":
        if not isinstance(expected, bool):
            raise ValueError("noul example: expected must be true or false")
        return 0 if expected else 1
    k = str(expected)
    if k not in keys:
        raise ValueError(f"expected {expected!r} is not one of {keys}")
    return keys.index(k)


def build(readings: list) -> dict:
    """readings: [(qtype, orders, gold_index)] -> {"types": {qtype: {"T", "n"}}}. 20-50 examples in total."""
    if not MIN_EXAMPLES <= len(readings) <= MAX_EXAMPLES:
        raise ValueError(f"{len(readings)} examples; need {MIN_EXAMPLES}-{MAX_EXAMPLES}")
    by = {}
    for qtype, orders, g in readings:
        by.setdefault(qtype, ([], []))
        by[qtype][0].append(combine(orders))
        by[qtype][1].append(g)
    return {"types": {t: {"T": fit_T(p, g), "n": len(g)} for t, (p, g) in by.items()}}


def save(name: str, profile: dict, root: Path = None) -> Path:
    root = Path(root or CALIB_DIR)
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    path = root / f"{check_name(name)}.json"
    path.write_text(json.dumps({"name": name, **profile}, indent=1))
    return path


def load(name: str, root: Path = None) -> dict:
    path = Path(root or CALIB_DIR) / f"{check_name(name)}.json"
    if not path.exists():
        raise FileNotFoundError(f"no calibration profile {name!r}")
    return json.loads(path.read_text())
