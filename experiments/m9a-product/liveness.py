"""M9a D1: how fast `jevgate doctor --shadow` sees a down or hung shadow engine (whole command, process start incl.).
Never stops the real shadow engine: 'down' = a closed port, 'hung' = a socket that accepts and never answers.
Run: experiments/run.sh m9a-liveness python experiments/m9a-product/liveness.py"""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JEVGATE = ROOT / "doors" / "claude_code" / "jevgate.py"
OUT = Path(__file__).parent / "results" / "liveness.json"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def doctor(url):
    t = time.monotonic()
    r = subprocess.run([sys.executable, str(JEVGATE), "doctor", "--shadow", "--json"], capture_output=True, text=True,
                       env={**os.environ, "JEVGATE_URL": url}, timeout=30)
    secs = time.monotonic() - t
    out = json.loads(r.stdout)
    return {"exit": r.returncode, "ok": out["ok"], "seconds": round(secs, 3),
            "engine_check": out["checks"][0]}


def main():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        closed = s.getsockname()[1]
    hung = socket.socket()
    hung.bind(("127.0.0.1", 0))
    hung.listen(8)
    runs = {"down": [], "hung": [], "live": []}
    for i in range(5):
        runs["down"].append(doctor(f"http://127.0.0.1:{closed}"))
        runs["hung"].append(doctor(f"http://127.0.0.1:{hung.getsockname()[1]}"))
        runs["live"].append(doctor(os.environ.get("JEVGATE_URL", "http://127.0.0.1:8765")))
        log(f"run {i}: " + ", ".join(f"{k} ok={v[-1]['ok']} {v[-1]['seconds']} s" for k, v in runs.items()))
    hung.close()
    detected = all(not r["ok"] and r["exit"] == 1 for k in ("down", "hung") for r in runs[k])
    res = {"detect_s": max(r["seconds"] for k in ("down", "hung") for r in runs[k]),
           "all_down_and_hung_detected": detected,
           "live_ok": all(r["ok"] for r in runs["live"]),
           "label": "measured on this Mac, 5 runs each; whole `doctor --shadow` command incl. Python start",
           "runs": runs}
    OUT.write_text(json.dumps(res, indent=1) + "\n")
    log(f"detect_s {res['detect_s']} (target <= 2.0), detected {detected}, live ok {res['live_ok']} -> {OUT}")


if __name__ == "__main__":
    main()
