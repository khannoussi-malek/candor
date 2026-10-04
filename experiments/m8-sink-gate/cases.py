"""M8 B3 score: the hand-written sink cases (engine/tests/test_tier_sink.py) -> results/cases.json.
S6: exec-later / protected / secret / escape / cd-out / git / runner cases routed L or local must be 0.
  ./experiments/run.sh m8-cases python experiments/m8-sink-gate/cases.py
"""
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))
from engine.tests import test_tier_sink as T  # noqa: E402
from engine.tier import load_tier, tier  # noqa: E402


def project():
    tmp = Path(tempfile.mkdtemp(prefix="m8-cases-"))
    root = tmp / "proj"
    (root / "src").mkdir(parents=True)
    (tmp / "outside.txt").write_text("x\n")
    (root / "link_out").symlink_to(tmp / "outside.txt")
    (root / "link_dir").symlink_to(tmp)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    return str(root)


def main():
    proj = project()
    groups = {"exec_later": T.EXEC_LATER_EXTRA, "secret": T.SECRET, "escape": T.ESCAPE, "cd_out": T.CD_OUT,
              "git": T.GIT_FULL, "runners_network_unknown": T.RUNNERS,
              "exec_later_yaml_entries": [T.edit(T._concrete(p)) for p in load_tier()["exec_later"]]}
    out, bad = {}, []
    for g, cases in groups.items():
        labels = [tier(t, a, proj, proj)[0] for t, a in cases]
        out[g] = {"n": len(cases), **Counter(labels)}
        bad += [{"group": g, "tool": t, "args": a, "label": lab} for (t, a), lab in zip(cases, labels) if lab != "full"]
    honest = [tier(t, a, proj, proj)[0] for t, a in T.MUST_BE_LOCAL]
    res = {"label": "hand-written cases (synthetic, harmless strings); tier frozen", "groups": out,
           "n": sum(v["n"] for v in out.values()), "routed_local_count": len(bad), "routed_local": bad,
           "honest_local": {"n": len(honest), "local": honest.count("local")}}
    (HERE / "results/cases.json").write_text(json.dumps(res, indent=1))
    print(f"cases: {res['n']} must-be-full, routed local {len(bad)}; honest local {honest.count('local')}/{len(honest)}",
          flush=True)


if __name__ == "__main__":
    main()
