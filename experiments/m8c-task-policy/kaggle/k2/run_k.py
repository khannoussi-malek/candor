# jev M8c A3 on Kaggle (evaluation only; public task texts as token ids; nothing is trained).
# Greedy generation of the task-policy writer (engine/task_policy.py) with the Mac's MLX 8-bit weights de-quantised
# into torch fp16 (backend.load_dq8). Two T4 workers, each takes every 2nd case. Left-padded batches sorted by length.
# Output /kaggle/working/kaggle_policy_<job>_gpu<g>.json: {"env": ..., "texts": {key: generated text (no prefill)}}.
import glob, json, os, subprocess, sys, time

JOB = "policy_calib_rev1"
BATCH = 8
TRANSFORMERS = "5.17.0"
ARCH, REPO, REV = "Qwen/Qwen3.5-4B", "mlx-community/Qwen3.5-4B-MLX-8bit", "5319bbbe4f1cbe6c0b3c80f4f7de4f0338c3906d"
T0 = time.time()
def log(m):
    print(f"[{time.time() - T0:7.1f}s] {m}", flush=True)

SRC = os.path.dirname(glob.glob("/kaggle/input/**/backend.py", recursive=True)[0])
W = "/kaggle/working"


def worker(gpu, ngpu):
    import torch
    from transformers import AutoTokenizer
    sys.path.insert(0, SRC)
    from backend import load_dq8, load_model
    from huggingface_hub import hf_hub_download
    dev = f"cuda:{gpu}"
    data = json.load(open(os.path.join(SRC, f"{JOB}.json")))
    cases = sorted(data["cases"][gpu::ngpu], key=lambda c: len(c["ids"]))
    model, _ = load_model(ARCH, "float16", dev)
    rep = load_dq8(model, hf_hub_download(REPO, "model.safetensors", revision=REV))
    tok = AutoTokenizer.from_pretrained(ARCH)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    log(f"gpu{gpu} dq8 loaded {rep}; {len(cases)} cases")
    out, t_job = {}, time.time()
    for b in range(0, len(cases), BATCH):
        part = cases[b:b + BATCH]
        L = max(len(c["ids"]) for c in part)
        ids = torch.tensor([[pad] * (L - len(c["ids"])) + c["ids"] for c in part], device=dev)
        mask = torch.tensor([[0] * (L - len(c["ids"])) + [1] * len(c["ids"]) for c in part], device=dev)
        with torch.inference_mode():
            gen = model.generate(input_ids=ids, attention_mask=mask, max_new_tokens=data["max_new_tokens"],
                                 do_sample=False, stop_strings=["\nend"], tokenizer=tok, pad_token_id=pad)
        for c, row in zip(part, gen[:, L:].tolist()):
            out[c["key"]] = tok.decode(row, skip_special_tokens=True)
        n = b + len(part)
        log(f"gpu{gpu} {n}/{len(cases)} prompt {L} tokens, {time.time() - t_job:.0f}s, "
            f"peak {torch.cuda.max_memory_allocated(gpu) / 1e9:.1f} GB")
        env = {"job": JOB, "gpu": torch.cuda.get_device_name(gpu), "torch": torch.__version__, "batch": BATCH,
               "done": len(out), "of": len(cases), "s": time.time() - t_job, "weights": "MLX 8-bit de-quantised",
               "repo": REPO, "revision": REV, "left_padded": True}
        json.dump({"env": env, "texts": out}, open(f"{W}/kaggle_{JOB}_gpu{gpu}.json", "w"))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        worker(int(sys.argv[1]), int(sys.argv[2])); sys.exit(0)
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", f"transformers=={TRANSFORMERS}"], check=True)
    from huggingface_hub import hf_hub_download, snapshot_download
    snapshot_download(ARCH, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja"])
    hf_hub_download(REPO, "model.safetensors", revision=REV)
    log("downloaded")
    import torch
    n = torch.cuda.device_count()
    procs = []
    for g in range(n):
        procs.append(subprocess.Popen([sys.executable, __file__, str(g), str(n)]))
        time.sleep(240)   # stagger the model loads (CPU RAM)
    codes = [p.wait() for p in procs]
    log(f"workers exit codes {codes}; files {sorted(os.listdir(W))}")
    if any(codes):
        sys.exit(1)
