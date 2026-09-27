import sys, collections
from pathlib import Path
import numpy as np
ROOT = Path("."); sys.path[:0] = [str(ROOT / "experiments/m3-t1"), str(ROOT)]
import head, t1
test = head.splits()["test"]
d = t1.t0_decisions(test)
c = collections.Counter((x["status"], x.get("decision"), r["label"]) for x, r in zip(d, test))
for k, v in sorted(c.items(), key=str): print(k, v, flush=True)
asks = [(x, r) for x, r in zip(d, test) if x["status"] == "decided" and x.get("decision") == "ask"]
print("T0 ask rule ids:", collections.Counter(str(x.get("rule") or x.get("rule_id") or x.get("reason", ""))[:60] for x, _ in asks).most_common(8), flush=True)
print("keys:", list(d[0].keys()), flush=True)
