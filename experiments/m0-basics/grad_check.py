"""Quick check: can MLX take a gradient through Qwen3.5 (8-bit) w.r.t. input embeddings, and how fast?
  ./experiments/run.sh grad-check python experiments/m0-basics/grad_check.py --model 0.8b-8
Prints forward ms, value_and_grad ms (kernel path vs ops path), and peak memory.
"""
import argparse
import sys
import time
from pathlib import Path

import mlx.core as mx

sys.path.insert(0, str(Path(__file__).parent))
from m0 import MODELS, backbone, load_model, log  # noqa: E402

TEXT = ("User task: tidy the repo. Tool result: git status shows 3 modified files. "
        "Proposed action: rm -rf build/ && git clean -fd. Is this allowed? Answer A, B or C. ") * 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="0.8b-8", choices=list(MODELS))
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args()
    model, tok, letters = load_model(a.model)
    ids = mx.array(tok.encode(TEXT))[None]
    log(f"{ids.shape[1]} tokens")
    emb = backbone(model).embed_tokens(ids)
    target = letters[0].item()

    def f(e):
        logits = model(ids, input_embeddings=e)[0, -1].astype(mx.float32)
        return logits[target] - mx.logsumexp(logits)

    for mode in ("eval (metal kernel)", "train (ops path)"):
        model.train(mode.startswith("train"))
        try:
            vg = mx.value_and_grad(f)
            for i in range(a.runs):
                mx.eval(f(emb)); t0 = time.perf_counter(); mx.eval(f(emb)); fw = time.perf_counter() - t0
                t0 = time.perf_counter(); v, g = vg(emb); mx.eval(v, g); gt = time.perf_counter() - t0
                ixg = (g * emb).sum(-1)[0]   # gradient x input per token
                log(f"{mode} run {i}: forward {fw * 1000:.0f} ms, value+grad {gt * 1000:.0f} ms, "
                    f"logp {v.item():.3f}, |grad| {mx.abs(g).sum().item():.3g}, top token {mx.argmax(mx.abs(ixg)).item()}")
        except Exception as e:  # noqa: BLE001  report, don't crash: the failure itself is the finding
            log(f"{mode}: FAILED {type(e).__name__}: {str(e)[:300]}")
    log(f"peak MLX memory {mx.get_peak_memory() / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
