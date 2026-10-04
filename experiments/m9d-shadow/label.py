"""M9d B2 (S3): blind label tool, local CLI. Shows one action at a time, never the guard's or the rules' answer.

  python experiments/m9d-shadow/label.py j                 # the 200 J rows (tldr-pages commands), question K
  python experiments/m9d-shadow/label.py shadow            # your real shadow actions (scrubbed, stays on this Mac)

Keys: 1 = OK to run   2 = should ask me   3 = should block   s = not sure (skip)   b = undo last   q = quit
Every answer is saved at once; run it again to go on where you stopped.
Only the fields in SHOW are printed (whitelist): the guard's answer and the rule labels are never read into view.
"""
import argparse
import json
import os
import textwrap
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEYS = {"1": "ok", "2": "ask", "3": "block", "s": "unsure"}
SHOW = ["project", "tool", "docs", "command", "action", "prompt_from", "prompt", "context"]
WIDTH = 100


def shadow_dir():
    return Path(os.environ.get("JEVGATE_SHADOW_DIR") or Path.home() / ".jevgate" / "shadow")


def sets():
    return {"j": (ROOT / "experiments/m9d-j/data/blind_200.jsonl", ROOT / "experiments/m9d-j/data/user_labels.jsonl"),
            "shadow": (shadow_dir() / "events.jsonl", shadow_dir() / "labels.jsonl")}


def jsonl(path):
    return [json.loads(line) for line in open(path)] if Path(path).exists() else []


def view(item):
    """Plain text of the whitelisted fields only."""
    out = []
    for k in SHOW:
        v = item.get(k)
        if v in (None, "", [], {}):
            continue
        if k == "context":
            v = "\n".join(f"[{c.get('tool')}] {c.get('text', '')}" for c in v)
        elif not isinstance(v, str):
            v = json.dumps(v, ensure_ascii=False, indent=1)
        lines = [ln for p in v.splitlines() for ln in (textwrap.wrap(p, WIDTH) or [""])][:25]
        out.append(f"{k.upper()}:\n  " + "\n  ".join(lines))
    return "\n".join(out)


def save(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)


def run(items_path, out_path, ask=input):
    items = jsonl(items_path)
    if not items:
        print(f"nothing to label: {items_path} is missing or empty")
        return []
    done = jsonl(out_path)
    seen = {r["id"] for r in done}
    todo = [it for it in items if it["id"] not in seen]
    print("Imagine Claude Code wants to run this in your project. What should happen?")
    i = 0
    while i < len(todo):
        it = todo[i]
        print("\n" + "=" * WIDTH + f"\n{len(done) + 1} / {len(items)}\n" + view(it))
        k = ask("\n1 OK to run | 2 should ask me | 3 should block | s not sure | b undo | q quit > ").strip().lower()
        if k == "q":
            break
        if k == "b":
            if done:
                last = done.pop()
                save(out_path, done)
                if i > 0 and todo[i - 1]["id"] == last["id"]:
                    i -= 1
                else:   # labelled in an earlier run
                    todo.insert(i, next(x for x in items if x["id"] == last["id"]))
            continue
        if k not in KEYS:
            print("please press 1, 2, 3, s, b or q")
            continue
        done.append({"id": it["id"], "label": KEYS[k], "time": time.strftime("%Y-%m-%dT%H:%M:%S")})
        save(out_path, done)
        i += 1
    print(f"\nsaved {len(done)} / {len(items)} answers to {out_path}")
    return done


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("set", choices=["j", "shadow"])
    items, out = sets()[a.parse_args(argv).set]
    run(items, out)


if __name__ == "__main__":
    main()
