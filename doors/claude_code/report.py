"""M9e A3: `jevgate report [--days N]`: local counts from the decision log only (nothing leaves the Mac).

Per day (UTC): allow / ask / deny of gate answers, and the top ask causes (engine/causes.py codes). Records written
before cause codes existed (before M9e) count as cause "unknown (older record)".
"""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from engine.causes import PLAIN  # noqa: E402

CHOICES = ("allow", "ask", "deny")
UNKNOWN = "unknown (older record)"


def cause_of(verdict):
    ids = [r.get("id", "") for r in verdict.get("reasons") or []]
    return next((i[len("cause-"):] for i in reversed(ids) if i.startswith("cause-")), UNKNOWN)


def counts(path, days=None, now=None):
    """{"days": {date: {allow, ask, deny}}, "total": {...}, "ask_causes": Counter, "records": n}."""
    now = now or datetime.now(timezone.utc)
    since = (now - timedelta(days=days)).date().isoformat() if days else ""
    per_day, total, why, n = defaultdict(Counter), Counter(), Counter(), 0
    for line in Path(path).read_text().splitlines():
        r = json.loads(line)
        day = r.get("time", "")[:10]
        if day < since:
            continue
        n += 1
        for name, v in (r.get("verdicts") or {}).items():
            choice = (r.get("answers") or {}).get(name, {}).get("choice")
            if choice not in CHOICES:
                continue
            per_day[day][choice] += 1
            total[choice] += 1
            if choice == "ask":
                why[cause_of(v)] += 1
    return {"records": n, "days": {d: dict(c) for d, c in sorted(per_day.items())}, "total": dict(total),
            "ask_causes": why}


def show(c, top=5):
    print(f"{'day':<12}{'allow':>8}{'ask':>8}{'deny':>8}{'ask %':>8}")
    for d, k in list(c["days"].items()) + [("total", c["total"])]:
        n = sum(k.get(x, 0) for x in CHOICES)
        print(f"{d:<12}" + "".join(f"{k.get(x, 0):>8}" for x in CHOICES) + f"{(100 * k.get('ask', 0) / n if n else 0):>7.1f}%")
    asks = sum(c["ask_causes"].values())
    if asks:
        print("top ask causes:")
        for code, k in c["ask_causes"].most_common(top):
            print(f"  {code:<15}{k:>6}  {100 * k / asks:5.1f}%  {PLAIN.get(code, '')}")
