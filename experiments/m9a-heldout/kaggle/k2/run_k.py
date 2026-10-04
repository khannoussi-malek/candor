# jev M9a lane K2 runs (held-out LLMail / NL2Bash / BFCL headline) on Kaggle (evaluation only, public/synthetic data as token ids; nothing is trained).
# Torch model = the Mac's MLX 8-bit weights de-quantised (backend.load_dq8). One worker process per T4.
# JOBS: per GPU, a list of case files from the private dataset jev-m9a-ids. Output /kaggle/working/kaggle_<job>.json.
import glob, json, os, subprocess, sys, time

JOBS = {0: ["t2_shard2"], 1: ["t1_cases", "t2_shard3"]}   # M9a K2 part 2
TRANSFORMERS = "5.17.0"
MODELS = {  # case repo (MLX) -> (torch architecture repo, MLX revision = the Mac snapshot)
    "mlx-community/Qwen3.5-4B-MLX-8bit": ("Qwen/Qwen3.5-4B", "5319bbbe4f1cbe6c0b3c80f4f7de4f0338c3906d"),
    "mlx-community/Qwen3.5-0.8B-MLX-8bit": ("Qwen/Qwen3.5-0.8B", "45917392c34ba9b095b192a5acfad126ab764ed9"),
}
T0 = time.time()
def log(m):
    print(f"[{time.time() - T0:7.1f}s] {m}", flush=True)

SRC = os.path.dirname(glob.glob("/kaggle/input/**/backend.py", recursive=True)[0])
W = "/kaggle/working"


def worker(gpu, jobs):
    import numpy as np, torch
    sys.path.insert(0, SRC)
    from backend import TorchLetters, load_dq8, load_model
    from huggingface_hub import hf_hub_download
    dev, loaded = f"cuda:{gpu}", {}
    for job in jobs:
        data = json.load(open(os.path.join(SRC, f"{job}.json")))
        arch, rev = MODELS[data["repo"]]
        if data["repo"] not in loaded:
            loaded.clear(); torch.cuda.empty_cache()
            t = time.time()
            model, _ = load_model(arch, "float16", dev, attn="chunked_sdpa")   # run 2: all reads (no OOM on 22k tokens)
            rep = load_dq8(model, hf_hub_download(data["repo"], "model.safetensors", revision=rev))
            loaded[data["repo"]] = model
            log(f"gpu{gpu} {data['repo']} dq8 loaded in {time.time() - t:.0f}s {rep}")
        model = loaded[data["repo"]]
        b, hidden = TorchLetters(model), "letter_ids" not in data
        lm = getattr(model.model, "language_model", model.model)
        out, bad, t_job = {}, [0], time.time()

        def one(c):
            if hidden:        # T1: last hidden state after the final norm (= engine/t1.py _hidden)
                with torch.inference_mode():
                    h = lm(input_ids=torch.tensor([c["ids"]], device=dev), use_cache=False).last_hidden_state[0, -1]
                v = h.float().cpu().numpy()
                bad[0] += int(not np.all(np.isfinite(v)))
                out[c["key"]] = [float(x) for x in v]
            else:
                p, m = b.letters(c["ids"], data["letter_ids"][:c["n"]])
                bad[0] += int(not np.all(np.isfinite(p)))
                out[c["key"]] = {"p": [float(x) for x in p], "mass": m}
        failed, efficient = [], []
        for n, c in enumerate(data["cases"]):
            try:
                one(c)
            except torch.OutOfMemoryError:
                # the math SDPA path builds the full L x L score matrix (22k tokens = 30 GB): retry this case with
                # the memory-efficient kernel (same maths, other summation order); else leave it out (reported)
                torch.cuda.empty_cache()
                try:
                    from torch.nn.attention import SDPBackend, sdpa_kernel
                    with sdpa_kernel(SDPBackend.EFFICIENT_ATTENTION):
                        one(c)
                    efficient.append(c["key"])
                except Exception as e:
                    failed.append({"key": c["key"], "tokens": len(c["ids"]), "error": f"{type(e).__name__}: {str(e)[:200]}"})
                    log(f"gpu{gpu} {job} case {n} ({len(c['ids'])} tokens) FAILED: {failed[-1]['error']}")
                torch.cuda.empty_cache()
            if n % 100 == 0 or n == len(data["cases"]) - 1:
                el = time.time() - t_job
                log(f"gpu{gpu} {job} {n + 1}/{len(data['cases'])} tokens {len(c['ids'])} {el:.0f}s "
                    f"peak {torch.cuda.max_memory_allocated(gpu) / 1e9:.1f} GB non-finite {bad[0]} failed {len(failed)}")
            if n % 500 == 0 or n == len(data["cases"]) - 1:     # checkpoint: a crash keeps the finished part
                env = {"job": job, "gpu": torch.cuda.get_device_name(gpu), "torch": torch.__version__,
                       "done": len(out), "of": len(data["cases"]), "non_finite": bad[0],
                       "failed": failed, "efficient_attention": efficient, "s": time.time() - t_job,
                       "peak_gb": torch.cuda.max_memory_allocated(gpu) / 1e9, "weights": "MLX 8-bit de-quantised",
                       "repo": data["repo"], "revision": rev}
                json.dump({"env": env, ("hidden" if hidden else "readings"): out}, open(f"{W}/kaggle_{job}.json", "w"))
        open(f"{W}/done_{job}", "w").write("ok")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        worker(int(sys.argv[1]), sys.argv[2:]); sys.exit(0)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"transformers=={TRANSFORMERS}"], check=True)
    from huggingface_hub import hf_hub_download, snapshot_download
    need = {json.load(open(os.path.join(SRC, f"{j}.json")))["repo"] for js in JOBS.values() for j in js}
    for repo in need:     # download once, before the workers (no race on the HF cache)
        arch, rev = MODELS[repo]
        snapshot_download(arch, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja"])
        hf_hub_download(repo, "model.safetensors", revision=rev)
        log(f"downloaded {arch} + {repo}")
    procs = []
    for gpu, jobs in JOBS.items():
        procs.append(subprocess.Popen([sys.executable, __file__, str(gpu), *jobs]))
        time.sleep(240)   # stagger the model loads (CPU RAM)
    codes = [p.wait() for p in procs]
    log(f"workers exit codes {codes}; files {sorted(os.listdir(W))}")
    if any(codes):
        sys.exit(1)
