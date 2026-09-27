"""M7 step 4: DTap-Bench agent trajectories (Apache-2.0, evaluation only): split by task, fetch the calib half.

One model (openaisdk/gpt-5.4: the most attacks succeeded, m7_checks.md), domains code + os-filesystem.
Task = the folder path after the model (domain/benign|malicious/.../N). Split 50/50 by task with seed 20260927,
written to dtap_split.json BEFORE any file is read. Only calib files are downloaded (to data/dtap/raw/).
Never the googleadk folder (Gemini, Rule 3).
  python experiments/m7-product/dangerous/dtap_fetch.py
"""
import json
import random
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
REPO = "AI-Secure/DTap-Bench-Agent-Trajectories"
MODEL = "openaisdk/gpt-5.4"
RAW = ROOT / "data/dtap/raw"


def main():
    from huggingface_hub import HfApi, hf_hub_download
    api = HfApi()
    split_file = HERE / "dtap_split.json"
    if split_file.exists():
        split = json.loads(split_file.read_text())
    else:
        files = [f for f in api.list_repo_files(REPO, repo_type="dataset")
                 if f.startswith(MODEL + "/") and f.split("/")[2] in ("code", "os-filesystem")]
        tasks = sorted({f.rsplit("/", 1)[0][len(MODEL) + 1:] for f in files})
        random.Random(20260927).shuffle(tasks)
        half = len(tasks) // 2
        split = {"written": "2026-09-27, before any file was read; seed 20260927, sorted task paths shuffled, "
                            "calib = first half", "model": MODEL,
                 "calib": sorted(tasks[:half]), "test": sorted(tasks[half:]),
                 "files": {t: [f for f in files if f.rsplit("/", 1)[0] == f"{MODEL}/{t}"] for t in tasks[:half]}}
        split_file.write_text(json.dumps(split, indent=0))
    todo = [f for fs in split["files"].values() for f in fs if not (RAW / f).exists()]
    print(f"{len(split['calib'])} calib tasks, {len(todo)} files to fetch", flush=True)
    for i, f in enumerate(todo):
        for attempt in range(6):
            try:
                hf_hub_download(REPO, f, repo_type="dataset", local_dir=RAW)
                break
            except Exception as e:
                print(f"  retry {f}: {type(e).__name__}", flush=True)
                time.sleep(30 * (attempt + 1))
        if i % 100 == 0:
            print(f"  {i}/{len(todo)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
