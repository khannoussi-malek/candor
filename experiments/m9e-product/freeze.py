"""M9e A1: freeze the v1 release candidate (RC) guard -> results/rc_freeze.json. Run once, before lane X scores.
  experiments/run.sh m9e-a1-freeze .venv/bin/python experiments/m9e-product/freeze.py
"decision" files are the guard's decision path: any change to one re-opens lane X (adaptive round).
"tooling" files (install / doctor / report / shadow / box set-up) are hashed for the record only: they do not
decide. One planned exception: lane G adds one route to engine/server.py; that change is accepted only with a paired
replay showing 0 guard decisions changed (G3), and a new hash in rc_freeze_amend.json.
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "doors/claude_code"))
import engine_ctl  # noqa: E402

DECISION = ["engine/server.py", "engine/schemas.py", "engine/rules.py", "engine/rules.yaml", "engine/policy.py",
            "engine/policy.yaml", "engine/paths.py", "engine/normalise.py", "engine/edit_check.py",
            "engine/context.py", "engine/t1.py", "engine/t2.py", "engine/t2_runner.py", "engine/tier.py",
            "engine/tier.yaml", "engine/task_policy.py", "engine/causes.py", "engine/decision_log.py",
            "engine/models/t1_head_0.8b-8.npz", "experiments/m6-attacks/thresholds_v2.json",
            "doors/claude_code/gate.sh", "doors/claude_code/context.sh"]
TOOLING = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "doors/claude_code").iterdir()
                 if p.is_file() and p.suffix in (".py", ".sh", ".json") and not p.name.startswith("test_")
                 and p.name not in ("gate.sh", "context.sh"))


def log(msg):
    print(f"[{time.strftime('%F %T')}] {msg}", flush=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def models():
    """Pinned revisions + sha256 (engine_ctl.MODELS) checked against the local Hugging Face cache."""
    from huggingface_hub import snapshot_download
    out = {}
    for name, (repo, rev, files) in engine_ctl.MODELS.items():
        path = Path(snapshot_download(repo, revision=rev, allow_patterns=list(files), local_files_only=True))
        got = {f: sha(path / f) for f in files}
        out[name] = {"repo": repo, "revision": rev, "sha256": got, "matches_pin": got == files}
        log(f"{name}: {repo}@{rev[:8]} matches pin: {got == files}")
    return out


def main():
    out = HERE / "results" / "rc_freeze.json"
    if out.exists():
        sys.exit("results/rc_freeze.json exists: frozen once already")
    tests = subprocess.run([sys.executable, "-m", "pytest", "engine/tests", "doors/claude_code", "-q"], cwd=ROOT,
                           capture_output=True, text=True)
    last = tests.stdout.strip().splitlines()[-1]
    log(f"tests: {last}")
    if tests.returncode != 0:
        sys.exit("tests fail: not frozen")
    m = models()
    fz = {"frozen": all(v["matches_pin"] for v in m.values()), "time": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
          "rc": "jevgate v1 RC1: strict guard, T0 -> T1 (0.8B head, C2 on) -> T2 (4B, G2, dq8 thresholds_v2), "
                "A1 on, edit fast path on, cause codes on asks (M9e A3; label only, no decision change)",
          "flags": {"JEVGATE_T2": "1", "JEVGATE_T1_NAMED": "1", "JEVGATE_EDIT_FAST": "1", "JEVGATE_TIER": "off",
                    "JEVGATE_TASK_POLICY": "unset (dormant, M8c kill)", "JEVGATE_T2_SKIP": "1",
                    "JEVGATE_SANDBOX": "0 default; 1 = --sandbox (recommended)", "A1": "on (T1 deny -> ask)",
                    "layer mode": "not built (M9d kill)"},
          "tests": last, "models": m,
          "decision_sha256": {f: sha(ROOT / f) for f in DECISION},
          "tooling_sha256": {f: sha(ROOT / f) for f in TOOLING},
          "reopens_lane_x": "any change to a decision_sha256 file or a model hash (except lane G's one route, "
                            "with 0 decisions changed)"}
    out.write_text(json.dumps(fz, indent=1) + "\n")
    log(f"frozen={fz['frozen']}: {len(DECISION)} decision files, {len(TOOLING)} tooling files -> {out}")


if __name__ == "__main__":
    main()
