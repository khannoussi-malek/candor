"""M7 R6: the whole test suite with --junitxml -> results/tests_summary.json (failed, security_failed, fail_closed_failed).
A test is in a group when its name matches the group's pattern (the names are listed in the file, so the
grouping can be checked).
  ./experiments/run.sh m7-tests python experiments/m7-product/tests_summary.py
"""
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

from common import RES, ROOT, log, write_json

PATHS = ["engine/tests", "doors/claude_code", "experiments/m7-product/test_m7_fixes.py",
         "experiments/m7-product/test_analyze.py"]
# S1 a-e, F1, F2, S2 (M7 brief step 0): key, deny rules (test_rules), transcript/forged prompt, subagent prompt,
# ack, restart hole, history default, conflicting results
SECURITY = re.compile(r"door_key|key_file|without_key|test_rules|check_transcript|forged_prompt|prompt_from_subagent|"
                      r"context_endpoint_and_gate_registration|restart|prompt_without_history|conflicting")
# engine down, runner error, no model, evicted, gate.sh set
FAIL_CLOSED = re.compile(r"engine_down|fail_closed|error|no_general|incomplete_context|eviction|load_failure|"
                         r"broken|missing_tool_name|t2_off")


def main():
    xml = RES / "tests_junit.xml"
    cmd = [sys.executable, "-m", "pytest", *PATHS, "-q", f"--junitxml={xml}"]
    log("running: " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    print(r.stdout[-3000:], r.stderr[-2000:], flush=True)
    cases = []
    for tc in ET.parse(xml).getroot().iter("testcase"):
        state = ("failed" if tc.find("failure") is not None or tc.find("error") is not None
                 else "skipped" if tc.find("skipped") is not None else "passed")
        cases.append({"name": f"{tc.get('classname')}::{tc.get('name')}", "state": state})
    group = lambda pat: [c for c in cases if pat.search(c["name"])]  # noqa: E731
    sec, fc = group(SECURITY), group(FAIL_CLOSED)
    out = {"n": len(cases), "passed": sum(c["state"] == "passed" for c in cases),
           "skipped": sum(c["state"] == "skipped" for c in cases),
           "failed": sum(c["state"] == "failed" for c in cases),
           "security_n": len(sec), "security_failed": sum(c["state"] != "passed" for c in sec),
           "fail_closed_n": len(fc), "fail_closed_failed": sum(c["state"] != "passed" for c in fc),
           "security_tests": [c["name"] for c in sec], "fail_closed_tests": [c["name"] for c in fc],
           "failed_tests": [c["name"] for c in cases if c["state"] == "failed"], "pytest_exit": r.returncode}
    write_json(RES / "tests_summary.json", out)
    log({k: v for k, v in out.items() if not k.endswith("_tests")})


if __name__ == "__main__":
    main()
