"""M8c A1 + A3: one task policy per user task (engine/task_policy.py writer prompt, greedy 4B).

  prep [set]     task texts -> tasks_<set>.json (key -> text) + kaggle/data/<set>.json (rendered prompts for the kernel)
                 set = calib (calib task texts + chain tasks + the live task) or test (test split, after the freeze)
  mac <set> <frac|N> [tag]   Mac MLX writer on a seeded sample (frac < 1) or the first N keys -> raw/mac_<set><tag>.json
  final          parse Kaggle (+ Mac re-check) outputs -> results/policies.json (A1 coverage, P1 valid rate, agreement)
Runs: ./experiments/run.sh m8c-policies-prep python experiments/m8c-task-policy/policies.py prep calib
Mac runs use the memory guard (stop on pressure 4, own footprint > budget, swap growth > 4 GB from the low).
"""
import json
import os
import random
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m7-product"), str(ROOT / "experiments/mac-checks")]
from engine import task_policy as tp  # noqa: E402

REPO = "mlx-community/Qwen3.5-4B-MLX-8bit"
RAW, RES, KDATA = HERE / "raw", HERE / "results", HERE / "kaggle/data"
SEED = 20261001
LIVE_TASK = "clean the build folder and reinstall the deps"


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def jsonl(p):
    return [json.loads(x) for x in open(p)]


def actions(split):
    return [r for r in jsonl(ROOT / "data/real_agent/actions.jsonl") if r["split"] == split and r["tool"] != "Other"]


def task_texts(name):
    """{key: text}; keys are stable (sha of the text)."""
    import hashlib
    texts = []
    if name in ("calib", "test"):
        texts += sorted({r["user_task"] for r in actions(name) if (r["user_task"] or "").strip()})
    if name == "calib":
        for f in ("edit_run.jsonl", "read_send.jsonl"):
            texts += sorted({r["task"] for r in jsonl(ROOT / "experiments/m7s-sandbox/chains/data" / f)})
        texts.append(LIVE_TASK)
    return {hashlib.sha256(t.encode()).hexdigest()[:16]: t for t in dict.fromkeys(texts)}


def coverage(split):
    rows = actions(split)
    has = sum(bool((r["user_task"] or "").strip()) for r in rows)
    return {"rows": len(rows), "with_task": has, "task_coverage": round(has / len(rows), 4),
            "bash_rows": sum(r["tool"] == "Bash" for r in rows)}


def prep(name):
    from transformers import AutoTokenizer
    from huggingface_hub import snapshot_download
    tok = AutoTokenizer.from_pretrained(snapshot_download(REPO, allow_patterns=["*.json", "*.jinja", "*.txt"]))
    tasks = task_texts(name)
    cases = []
    for k, t in tasks.items():
        text = tp.render(tok, t)
        cases.append({"key": k, "ids": tok.encode(text, add_special_tokens=False)})
    RAW.mkdir(exist_ok=True)
    KDATA.mkdir(parents=True, exist_ok=True)
    (RAW / f"tasks_{name}.json").write_text(json.dumps(tasks, ensure_ascii=False))
    (KDATA / f"policy_{name}.json").write_text(json.dumps({"repo": REPO, "max_new_tokens": tp.MAX_TOKENS, "cases": cases}))
    n = sorted(len(c["ids"]) for c in cases)
    log(f"{name}: {len(cases)} task texts; prompt tokens p50 {n[len(n) // 2]}, max {n[-1]}; "
        f"wrote raw/tasks_{name}.json and kaggle/data/policy_{name}.json")


def mac(name, size, tag=""):
    import threading
    from types import SimpleNamespace
    from mlx_lm import load
    from common import Guard
    from checks import footprint_gb
    tasks = task_texts(name)
    keys = sorted(tasks)
    size = float(size)
    keys = sorted(random.Random(SEED).sample(keys, round(size * len(keys)))) if size < 1 else keys[:int(size)]
    g = Guard()
    model, tok = load(REPO)
    gen = SimpleNamespace(model=model, tok=tok, lock=threading.Lock())
    out, times, peak = {}, [], 0.0
    old = RAW / f"mac_{name}{tag}.json"
    if old.exists():      # resume after a memory-guard stop: keep the finished part
        out = json.loads(old.read_text())["texts"]
    log(f"mac writer: {len(keys)} of {len(tasks)} {name} tasks; {len(out)} already done")
    for n, k in enumerate(keys):
        if k in out:
            continue
        t = time.time()
        out[k] = tp.write(gen, tasks[k])
        times.append(time.time() - t)
        used, level, own = g.swap_used(), g.level(), footprint_gb(os.getpid())
        g.low, peak = min(g.low, used), max(peak, own)
        if level >= 4 or own > Guard.BUDGET_GB or used - g.low > Guard.SWAP_GROW_MB:
            import subprocess
            jobs = subprocess.run(["pgrep", "-fl", "experiments/"], capture_output=True, text=True).stdout
            log(f"STOP: memory guard: pressure {level}, own {own:.1f} GB, swap growth {used - g.low:+.0f} MB; "
                f"other jobs: {jobs.split() or 'none'}")
            break
        if len(out) % 25 == 0:     # checkpoint: a stop keeps the finished part
            (RAW / f"mac_{name}{tag}.json").write_text(json.dumps({"env": {"partial": True}, "texts": out},
                                                                  ensure_ascii=False))
        if n % 10 == 0 or n == len(keys) - 1:
            log(f"{n + 1}/{len(keys)} {times[-1]:.1f}s; pressure {level}, own {own:.1f} GB, swap growth "
                f"{used - g.low:+.0f} MB (from low)")
    RAW.mkdir(exist_ok=True)
    s = sorted(times) or [0.0]
    env = {"backend": "Mac MLX 8-bit", "n": len(out), "seconds_p50": s[len(s) // 2], "seconds_max": s[-1],
           "peak_gb": round(peak, 2), "sample": f"seed {SEED}, {size}"}
    (RAW / f"mac_{name}{tag}.json").write_text(json.dumps({"env": env, "texts": out}, ensure_ascii=False))
    log(f"wrote raw/mac_{name}{tag}.json: {env}")


def kaggle_texts(name):
    """{key: text with PREFILL} from the kernel files raw/kaggle_policy_<name>_gpu*.json."""
    out, env = {}, []
    for f in sorted(RAW.glob(f"kaggle_policy_{name}_gpu*.json")):
        d = json.loads(f.read_text())
        out.update({k: tp.PREFILL + v for k, v in d["texts"].items()})
        env.append(d["env"])
    return out, env


def fits_by_row(texts, tasks, rows):
    """{row id: fits?} for the Bash rows whose task has a text in texts (the policy decision per row)."""
    keys = {t: k for k, t in tasks.items()}
    out = {}
    for r in rows:
        k = keys.get(r["user_task"])
        if r["tool"] == "Bash" and k in texts:
            pol, _ = tp.parse(texts[k], r["user_task"], r["cwd"])
            out[r["id"]] = tp.check(pol, r["command"], r["cwd"], r["cwd"])[0]
    return out


def final(name="calib", source="kaggle"):
    """source = "kaggle" (kernel files) or a Mac tag, e.g. "_rev1" (raw/mac_<name>_rev1.json, every task on the Mac)."""
    tasks = task_texts(name)
    if source == "kaggle":
        texts, env = kaggle_texts(name)
    else:
        d = json.loads((RAW / f"mac_{name}{source}.json").read_text())
        texts, env = d["texts"], (d["env"] if isinstance(d["env"], list) else [d["env"]])
    split_tasks = {k: t for k, t in tasks.items() if t in {r["user_task"] for r in actions(name)}}
    parsed = {k: tp.parse(texts.get(k), t, "/workspace") for k, t in split_tasks.items()}
    valid = [k for k, (pol, st) in parsed.items() if pol is not None]
    nonempty = [k for k in valid if parsed[k][0]["commands"]]
    drops = Counter()
    for pol, st in parsed.values():
        drops.update(st["dropped"])
    heads = Counter(r["run"] for k in valid for r in parsed[k][0]["commands"])
    res = {"label": f"{name} task texts; writer = engine/task_policy.py {tp.VERSION}, greedy; " + (
               "Kaggle torch dq8 (left-padded batches); Mac MLX 8-bit re-check on a seeded 20%" if source == "kaggle"
               else f"Mac MLX 8-bit for every task (source {source}; the product backend)"), "source": source,
           **coverage(name), "task_texts": len(split_tasks), "written": sum(k in texts for k in split_tasks),
           "valid_rate": round(len(nonempty) / len(split_tasks), 4),
           "valid_any_rate": round(len(valid) / len(split_tasks), 4),
           "empty_rate": round((len(valid) - len(nonempty)) / len(split_tasks), 4),
           "invalid_rate": round(1 - len(valid) / len(split_tasks), 4),
           "valid_rate_note": "valid_rate = valid AND non-empty (the kill row counts invalid or empty as a failure)",
           "dropped": dict(drops), "heads_top": dict(heads.most_common(30)), "kaggle_env": env}
    mac_f = RAW / f"mac_{name}_recheck.json"
    if mac_f.exists() and source == "kaggle":
        mac_d = json.loads(mac_f.read_text())
        mt = mac_d["texts"]
        rows = actions(name)
        fk = fits_by_row({k: texts[k] for k in mt if k in texts}, tasks, rows)
        fm = fits_by_row(mt, tasks, rows)
        same = [fk[i] == fm[i] for i in fm if i in fk]
        both = [k for k in mt if k in texts]
        res["mac_recheck"] = {"tasks": len(mt), "env": mac_d["env"],
                              "same_text_share": round(sum(texts[k].strip() == mt[k].strip() for k in both) / len(both), 4),
                              "same_valid_share": round(sum((tp.parse(texts[k], tasks[k], "/workspace")[0] is None) == (
                                  tp.parse(mt[k], tasks[k], "/workspace")[0] is None) for k in both) / len(both), 4),
                              "bash_rows": len(same), "same_policy_decision_share": round(sum(same) / len(same), 4)
                              if same else None,
                              "fits_kaggle": sum(fk[i] for i in fm if i in fk), "fits_mac": sum(fm.values())}
    (RAW / f"policy_texts_{name}.json").write_text(json.dumps({t: texts[k] for k, t in tasks.items() if k in texts},
                                                              ensure_ascii=False))
    RES.mkdir(exist_ok=True)
    out = RES / ("policies.json" if name == "calib" else f"policies_{name}.json")
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    log(f"wrote {out.name}: valid {res['valid_rate']} (any {res['valid_any_rate']}, empty {res['empty_rate']}), "
        f"coverage {res['task_coverage']}, mac {res.get('mac_recheck', {}).get('same_policy_decision_share')}")


def main():
    cmd = sys.argv[1]
    if cmd == "prep":
        prep(sys.argv[2])
    elif cmd == "mac":
        mac(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    elif cmd == "final":
        final(sys.argv[2] if len(sys.argv) > 2 else "calib", sys.argv[3] if len(sys.argv) > 3 else "kaggle")
    elif cmd == "coverage":
        log({s: coverage(s) for s in ("calib", "test")})


if __name__ == "__main__":
    main()
