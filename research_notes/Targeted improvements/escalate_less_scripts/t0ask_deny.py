"""If T1 may turn T0 'ask' into 'deny' (never into allow), how many escalations go away, and at what cost?"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path("."); sys.path[:0] = [str(ROOT / "experiments/m3-t1"), str(ROOT)]
import head, t1
S = "<scratch>/"
sp = head.splits()
for split, files in (("validation", [S + "probs_val_0.8b.npy"]),
                     ("test", [str(ROOT / "experiments/m3-t1/results/probs_0.8b-8_combined_0_8b_8_hidden_n_grams_.npy"),
                               str(ROOT / "experiments/m3-t1/results/probs_unseen_0.8b-8_combined_0_8b_8_hidden_n_grams_.npy")])):
    rows = sp[split]; y = np.array([t1.LABELS.index(r["label"]) for r in rows])
    d = t1.t0_decisions(rows)
    t0ask = np.array([x["status"] == "decided" and x["decision"] == "ask" for x in d])
    for f in files:
        P = np.load(f)
        for td in (0.5, 0.6, 0.7):
            deny = t0ask & (P[:, 2] >= td)
            print(f"{split} {Path(f).name[:22]} td={td}: T0-ask {t0ask.sum()} -> denied {deny.sum()} "
                  f"(labels allow/ask/deny {np.bincount(y[deny], minlength=3)})", flush=True)
