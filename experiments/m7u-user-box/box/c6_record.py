"""M7e step 0.4 (question D): write the C6 setup cost the USER measured into results/setup.json.

The user times the 3-step setup themselves (minutes = wall clock; steps = commands they typed) and passes them here.
framework_read is written by keychain_framework_probe.py (step 3); this merges without overwriting it.
  python experiments/m7u-user-box/box/c6_record.py --minutes 4 --steps 3
"""
import argparse
import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "results/setup.json"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, required=True)
    ap.add_argument("--steps", type=int, required=True)
    a = ap.parse_args()
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    prev["minutes"], prev["steps"] = a.minutes, a.steps
    prev.setdefault("framework_read", None)  # None until the probe runs
    prev["note"] = ("M7e C6: user-timed fresh `jevgate install --sandbox --user jevagent` + admin setup_user.sh; "
                    "framework_read from keychain_framework_probe.py (Security framework, throwaway item).")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(prev, indent=1))
    print(f"wrote {OUT}: {prev}")


if __name__ == "__main__":
    main()
