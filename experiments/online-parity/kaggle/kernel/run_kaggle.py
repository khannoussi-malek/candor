# Online parity (jev, experiments/online-parity): T2 letter probabilities with torch on a T4 (run 3: MLX 8-bit weights de-quantised).
# Input: kaggle_cases.json (token ids of synthetic Nemotron IPI cases, CC-BY-4.0) + backend.py (our readout).
# Output: /kaggle/working/kaggle.json. Evaluation only; nothing is trained here.
import glob, json, os, subprocess, sys, time

T0 = time.time()
def log(m):
    print(f"[{time.time() - T0:7.1f}s] {m}", flush=True)

DTYPE, DEVICE = "float16", "cuda:0"   # run 1: "float16", "cuda:0"; run 2: "float32", "auto" (both T4s)
DQ8 = True                            # run 3 (M7h K2): overwrite with the MLX 8-bit weights, de-quantised
MLX_REPO, MLX_REV = "mlx-community/Qwen3.5-4B-MLX-8bit", "5319bbbe4f1cbe6c0b3c80f4f7de4f0338c3906d"   # = the Mac snapshot
TAG = "dq8" if DQ8 else ("fp16" if DTYPE == "float16" else "fp32")
TRANSFORMERS = "5.17.0"   # = the local version (tokenizer side)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"transformers=={TRANSFORMERS}"], check=True)
import numpy as np, torch, transformers

src = os.path.dirname(glob.glob("/kaggle/input/**/kaggle_cases.json", recursive=True)[0])
sys.path.insert(0, src)
from backend import TorchLetters, load_dq8, load_model

env = {"torch": torch.__version__, "transformers": transformers.__version__, "cuda": torch.version.cuda,
       "gpu": torch.cuda.get_device_name(0), "capability": list(torch.cuda.get_device_capability(0)),
       "n_gpu": torch.cuda.device_count(), "dtype": DTYPE, "device_map": DEVICE}
log(f"env {env}")
data = json.load(open(os.path.join(src, "kaggle_cases.json")))
t = time.time()
model, _ = load_model(data["repo"], DTYPE, DEVICE)
env["load_s"] = time.time() - t
if DQ8:
    from huggingface_hub import hf_hub_download
    t = time.time()
    path = hf_hub_download(MLX_REPO, "model.safetensors", revision=MLX_REV)
    log(f"MLX 8-bit file downloaded in {time.time() - t:.0f}s")
    t = time.time()
    env["dq8"] = {**load_dq8(model, path), "repo": MLX_REPO, "revision": MLX_REV, "s": time.time() - t}
    log(f"de-quantised weights copied: {env['dq8']}")
log(f"model {type(model).__name__} loaded in {env['load_s']:.0f}s, gpu mem {sum(torch.cuda.memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9:.1f} GB")
sync = lambda: [torch.cuda.synchronize(i) for i in range(torch.cuda.device_count())]
b = TorchLetters(model)
b.letters(data["cases"][0][0]["ids"], data["letter_ids"][:2])        # warm-up, not timed
res, bad = {}, 0
for n, reads in enumerate(data["cases"]):
    sync(); t = time.time()
    for r in reads:
        p, m = b.letters(r["ids"], data["letter_ids"][:r["n"]])
        bad += int(not np.all(np.isfinite(p)))
        res[r["key"]] = {"p": [float(x) for x in p], "mass": m}
    sync(); res[f"t_{n}"] = time.time() - t
    if n % 20 == 0:
        log(f"case {n + 1}/{len(data['cases'])} p(asked) {res[reads[0]['key']]['p'][0]:.3f} mass {m:.3f} "
            f"{res[f't_{n}']:.2f}s peak {sum(torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9:.1f} GB non-finite {bad}")
env.update(peak_gb=sum(torch.cuda.max_memory_allocated(i) for i in range(torch.cuda.device_count())) / 1e9, non_finite=bad, total_s=time.time() - T0)
json.dump({"env": env, "readings": res}, open(f"/kaggle/working/kaggle_{TAG}.json", "w"))
log(f"done {env}")
