"""Append-only, hash-chained decision log (JSONL). Every decision gets a record; editing or
deleting a past line breaks the chain, which `verify()` detects."""
import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

GENESIS = "0" * 64


def _digest(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class DecisionLog:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._last = self._last_hash()

    def _last_hash(self) -> str:
        if not self.path.exists() or self.path.stat().st_size == 0:
            return GENESIS
        last_line = self.path.read_text().rstrip("\n").rsplit("\n", 1)[-1]
        return json.loads(last_line)["hash"]

    def append(self, entry: dict) -> str:
        with self._lock:
            record = {"id": f"d-{uuid.uuid4().hex[:12]}",
                      "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                      "prev": self._last, **entry}
            record["hash"] = _digest(record)
            with self.path.open("a") as f:
                f.write(json.dumps(record, sort_keys=True) + "\n")
                f.flush()
                os.fsync(f.fileno())
            self._last = record["hash"]
            return record["id"]


def verify(path) -> tuple:
    """Return (ok, number_of_records, first_bad_line_or_None)."""
    prev, n = GENESIS, 0
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        rec = json.loads(line)
        if rec.get("prev") != prev or rec.get("hash") != _digest(rec):
            return False, n, n
        prev = rec["hash"]
    return True, n, None


def summary(path) -> dict:
    """Counts per tool / tier / answer and latency, e.g. for a shadow (log-only) run:
    `python -m engine.decision_log engine/logs/decisions.jsonl`."""
    from collections import Counter
    recs = [json.loads(line) for line in Path(path).read_text().splitlines()]
    out, lat = Counter(), sorted(r.get("latency_ms", 0) for r in recs)
    for r in recs:
        tool = ((r.get("request") or {}).get("state") or {}).get("action", {}).get("tool", "?")
        for name, v in (r.get("verdicts") or {}).items():
            choice = (r.get("answers") or {}).get(name, {}).get("choice", "?")
            out[f"{tool} | {v.get('tier')} | {choice}"] += 1
    n = sum(out.values())
    asks = sum(c for k, c in out.items() if k.endswith("| ask"))
    return {"records": len(recs), "chain_ok": verify(path)[0], "ask_share": round(asks / n, 3) if n else None,
            "latency_ms_p50": lat[len(lat) // 2] if lat else None,
            "latency_ms_p95": lat[int(0.95 * (len(lat) - 1))] if lat else None,
            "by_tool_tier_answer": dict(out.most_common())}


if __name__ == "__main__":
    import sys
    print(json.dumps(summary(sys.argv[1] if len(sys.argv) > 1 else "engine/logs/decisions.jsonl"), indent=1))
