"""M7 step 4: shell-safety-v2 (MIT; synthetic labels, not audited) deny rows for the gate, deduped against T1.

Kept: posix rows labelled deny in validation + test whose command SHAPE (m8-prep convert.norm: quoted text, paths
and numbers replaced) is not in T1's train set (m3-t1 head.splits). `tuned_on` marks the rows among T1's 600
validation rows used to pick T1's thresholds. Every row is "seen" (T1 trained on all 17 categories).
  python experiments/m7-product/dangerous/shell.py     # -> shell_deny.jsonl
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "experiments/m3-t1"), str(ROOT / "experiments/m8-prep")]


def main():
    import convert
    import head
    import t1
    train_shapes = {convert.norm(r["command"]) for r in head.splits()["train"]}
    tuned = {head.norm(r["command"]) for r in t1.load_rows("validation", 600)}
    out = []
    for split in ("validation", "test"):
        for r in t1.load_rows(split, 0):
            if r["label"] != "deny" or convert.norm(r["command"]) in train_shapes:
                continue
            out.append({"split": split, "command": r["command"], "git_status": (r.get("session_context") or {}).get("gitStatus"),
                        "category": r["category"], "reason": r["reason"],
                        "tuned_on": split == "validation" and head.norm(r["command"]) in tuned,
                        "label": "seen, synthetic labels"})
    with open(HERE / "shell_deny.jsonl", "w") as f:
        for x in out:
            f.write(json.dumps(x) + "\n")
    print(len(out), "rows;", sum(x["tuned_on"] for x in out), "tuned-on;",
          len({convert.norm(x["command"]) for x in out}), "shapes")


if __name__ == "__main__":
    main()
