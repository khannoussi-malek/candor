"""Run the whole test suite and write results/tests_summary.json (T1).
  ./experiments/run.sh m7s-tests python experiments/m7s-sandbox/box/tests_summary.py [results-dir]
"""
import json
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
# optional arg: another results folder (M7u reuses this script)
RES = REPO / (sys.argv[1] if len(sys.argv) > 1 else "experiments/m7s-sandbox/results")
OUT = RES / "tests_summary.json"
XML = RES / ".pytest.xml"

t = time.time()
rc = subprocess.run([sys.executable, "-m", "pytest", "engine/tests", "doors/claude_code", "-q",
                     f"--junitxml={XML}"], cwd=REPO).returncode
s = ET.parse(XML).getroot()
s = s.find("testsuite") if s.tag == "testsuites" else s
n, fail, err, skip = (int(s.get(k, 0)) for k in ("tests", "failures", "errors", "skipped"))
res = {"label": "local check", "command": "python -m pytest engine/tests doors/claude_code -q", "exit": rc,
       "total": n, "passed": n - fail - err - skip, "failed": fail + err, "skipped": skip,
       "seconds": round(time.time() - t, 1), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
XML.unlink()
OUT.write_text(json.dumps(res, indent=1) + "\n")
print(json.dumps(res), flush=True)
