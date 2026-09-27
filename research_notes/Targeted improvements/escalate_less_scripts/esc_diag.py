"""Diagnostic for escalate_less.md: where do T1 escalations go (by true label), and what
statistical bound do the validation counts support? Numpy only, no model loaded."""
import math, sys
from pathlib import Path
import numpy as np
ROOT = Path(".")
sys.path.insert(0, str(ROOT / "experiments/m3-t1"))
sys.path.insert(0, str(ROOT))
import head, t1

def log(*a): print(*a, flush=True)

sp = head.splits()
y = {k: np.array([t1.LABELS.index(r["label"]) for r in v]) for k, v in sp.items()}
z = np.load(ROOT / "engine/models/t1_head_0.8b-8.npz")
fv = np.load(ROOT / "experiments/m3-t1/results/feat_0.8b-8_validation.npz")["X"]
Xv = np.hstack([(fv - z["mu"]) / z["sd"] / z["scale"], head.text_features(sp["validation"])]).astype(np.float32)
Pv = t1.temp(head.softmax(Xv @ z["W"] + z["b"]), float(z["T"]))
ta, td = float(z["tau_allow"]), float(z["tau_deny"])
log("thresholds", ta, td)
np.save("<scratch>/probs_val_0.8b.npy", Pv)

t0 = {k: np.array([d["status"] == "decided" for d in t1.t0_decisions(sp[k])]) for k in ("validation", "test")}
Pt = np.load(ROOT / "experiments/m3-t1/results/probs_0.8b-8_combined_0_8b_8_hidden_n_grams_.npy")
Pu = np.load(ROOT / "experiments/m3-t1/results/probs_unseen_0.8b-8_combined_0_8b_8_hidden_n_grams_.npy")
for name, P, yy, open_ in (("validation", Pv, y["validation"], ~t0["validation"]),
                           ("test seen", Pt, y["test"], ~t0["test"]), ("test unseen", Pu, y["test"], ~t0["test"])):
    d = head.decide(P, ta, td)
    e = open_ & (d == 1)
    log(f"{name}: T0-open {open_.sum()} labels(allow/ask/deny) {np.bincount(yy[open_], minlength=3)}; "
        f"escalated {e.sum()} by label {np.bincount(yy[e], minlength=3)}")
    # how close are the escalated allow-labelled rows to tau_allow?
    ea = e & (yy == 0)
    log(f"  escalated allow-labelled p_allow quartiles {np.round(np.percentile(P[ea, 0], [25, 50, 75]), 2) if ea.any() else '-'}")
    ed = e & (yy == 2)
    log(f"  escalated deny-labelled p_deny quartiles {np.round(np.percentile(P[ed, 2], [25, 50, 75]), 2) if ed.any() else '-'}")

# Clopper-Pearson one-sided 95% upper bound for 0 events in n trials = 1 - 0.05**(1/n)
vo = ~t0["validation"]
nd = int((vo & (y["validation"] == 2)).sum())
log(f"validation T0-open deny rows {nd}; 95% upper bound on P(allow | deny) with 0 seen = {1 - 0.05 ** (1 / max(nd, 1)):.3f}")
log(f"validation T0-open all deny rows (incl. T0) {int((y['validation'] == 2).sum())}")
