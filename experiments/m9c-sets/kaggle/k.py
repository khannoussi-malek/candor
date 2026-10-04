"""M9c F2: T2 (and T1 hidden) readings on Kaggle for the FRESH sets P2 + N3 (build_sets.py), M9b-frozen T2.
Same walk and machinery as M9b S4 (experiments/m9b-separate/kaggle/k.py -> m9a-heldout/kaggle/k.py: tokenizers + the
frozen product snapshot on the Mac, the 0.8B / 4B with the Mac's MLX 8-bit weights de-quantised on Kaggle).
T2 is read on every row (superset). Only the rows and folders differ.
  prep   walk the fresh rows, record every model input -> kaggle/data/{t1_cases,t2_shard*}.json (token ids only)
  final  the same walk with the Kaggle readings -> sealed/fresh_replay.jsonl (SEALED: counts only; builder A's T4
         decides once, after the T3 freeze)
  ./experiments/run.sh m9c-f2-prep  python experiments/m9c-sets/kaggle/k.py prep
  ./experiments/run.sh m9c-f2-final python experiments/m9c-sets/kaggle/k.py final
F3 (LLMail s3 / s4, build_llmail.py): add "ll" -> the same steps with folders prep_ll / data_ll / sealed_ll.
  ./experiments/run.sh m9c-f3-prep python experiments/m9c-sets/kaggle/k.py prep ll
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
DATA = HERE.parent / "data"
LL = sys.argv[2:3] == ["ll"]
SETS = ("llmail_s34",) if LL else ("p2", "n3")
SUF = "_ll" if LL else ""

spec = importlib.util.spec_from_file_location("m9a_k", ROOT / "experiments/m9a-heldout/kaggle/k.py")
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
k.SEALED = k.m7h.OUT = HERE / f"sealed{SUF}"
k.m7h.PREP, k.m7h.KDATA = HERE / f"prep{SUF}", HERE / f"data{SUF}"


def rows(split="fresh"):
    return [json.loads(line) for name in SETS for line in open(DATA / f"{name}.jsonl")]


k.rows = rows


def final():
    """k.final writes sealed/heldout_replay.jsonl + heldout_run.json; rename to the fresh names."""
    k.final()
    for a, b in (("heldout_replay.jsonl", "fresh_replay.jsonl"), ("heldout_run.json", "fresh_run.json")):
        (k.SEALED / a).rename(k.SEALED / b)


if __name__ == "__main__":
    {"prep": k.prep, "final": final}[sys.argv[1]]()
