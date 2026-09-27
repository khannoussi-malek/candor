"""M3c: the full offline chain T0 -> T1 (0.8B head) -> T2 (4B head) -> ask, on seen and unseen categories.
Uses the saved test probabilities and the thresholds chosen on validation by head.py export.
Run: python experiments/m3-t1/chain.py"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import head  # noqa: E402
import t1  # noqa: E402

R = t1.OUT


def probs(model, unseen):
    tag = model.replace(".", "_").replace("-", "_")
    return np.load(R / f"probs_{'unseen_' if unseen else ''}{model}_combined_{tag}_hidden_n_grams_.npy")


def main():
    test = head.splits()["test"]
    y = np.array([t1.LABELS.index(r["label"]) for r in test])
    t0 = t1.t0_decisions(test)
    d0 = np.array([d["status"] == "decided" for d in t0])
    p0 = np.array([t1.LABELS.index(d["decision"]) for d in t0])
    th = {m: json.loads((R / f"export_{m}.json").read_text()) for m in ("0.8b-8", "4b-8")}
    res = {}
    for unseen in (False, True):
        P1, P2 = probs("0.8b-8", unseen), probs("4b-8", unseen)
        s1 = head.decide(P1, th["0.8b-8"]["tau_allow"], th["0.8b-8"]["tau_deny"])
        s2 = head.decide(P2, th["4b-8"]["tau_allow"], th["4b-8"]["tau_deny"])
        tier = np.where(d0, 0, np.where(s1 != 1, 1, 2))
        pred = np.where(d0, p0, np.where(s1 != 1, s1, s2))
        for name, pr in (("T0 -> T1", np.where(d0, p0, s1)), ("T0 -> T1 -> T2", pred)):
            r = head.gate_report(pr, y)
            if name.endswith("T2"):
                r.update({"decided_by_T0": int((tier == 0).sum()), "decided_by_T1": int(((tier == 1)).sum()),
                          "sent_to_T2": int((tier == 2).sum()), "T2_decided": int(((tier == 2) & (s2 != 1)).sum()),
                          "ask_share_of_labels": round(float((y == 1).mean()), 3)})
            res[f"{name} ({'unseen' if unseen else 'seen'} categories)"] = r
    (R / "chain.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
