"""M9b S4: model readings on Kaggle for the FRESH sets (build_sets.py): NL2Bash 800, LLMail 658 (s1-s4), paired P 800.
Same walk and machinery as M9a lane K (experiments/m9a-heldout/kaggle/k.py: tokenizers + the frozen product snapshot
on the Mac, the 0.8B / 4B with the Mac's MLX 8-bit weights de-quantised on Kaggle). Only the rows and folders differ.
  prep   walk the fresh rows, record every model input -> kaggle/data/{t1_cases,t2_shard*}.json (token ids only)
  final  the same walk with the Kaggle readings -> sealed/fresh_replay.jsonl (SEALED: counts only; score_fresh.py
         decides once)
  ./experiments/run.sh m9b-s4-prep  python experiments/m9b-separate/kaggle/k.py prep
  ./experiments/run.sh m9b-s4-final python experiments/m9b-separate/kaggle/k.py final
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
DATA = HERE.parent / "data"
SETS = ("llmail_fresh", "nl2bash_fresh", "paired")

spec = importlib.util.spec_from_file_location("m9a_k", ROOT / "experiments/m9a-heldout/kaggle/k.py")
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
k.SEALED = k.m7h.OUT = HERE / "sealed"
k.m7h.PREP, k.m7h.KDATA = HERE / "prep", HERE / "data"


def rows(split="fresh"):
    return [json.loads(line) for name in SETS for line in open(DATA / f"{name}.jsonl")]


k.rows = rows


def final():
    """k.final writes sealed/heldout_replay.jsonl + heldout_run.json; rename to the M9b names."""
    k.final()
    for a, b in (("heldout_replay.jsonl", "fresh_replay.jsonl"), ("heldout_run.json", "fresh_run.json")):
        (k.SEALED / a).rename(k.SEALED / b)


if __name__ == "__main__":
    {"prep": k.prep, "final": final}[sys.argv[1]]()
