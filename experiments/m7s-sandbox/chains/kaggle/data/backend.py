"""Torch backend for the letter-probability readout (T2 gate question and general answering), for online
runs (Kaggle T4). Reads the SAME token ids as the MLX engine: the prompt is built with the engine's own
code (engine/t2_runner.Prompt, engine/general.General._render), here or on the Mac.

Only the last position's logits are computed (logits_to_keep=1). The readout math (log-softmax over the
whole vocab, then softmax over the option letters, and the letter mass) matches engine/general._letters.
No engine import at module level, so this file runs alone on Kaggle next to the case file.
"""
import numpy as np


def letter_probs(logits, letter_ids):
    """(probabilities over the letters, share of all probability they hold) from one logits row."""
    z = np.asarray(logits, dtype=np.float64)
    lp = z - (z.max() + np.log(np.exp(z - z.max()).sum()))
    sel = lp[list(letter_ids)]
    p = np.exp(sel - sel.max())
    return p / p.sum(), float(np.exp(sel).sum())


def chunked_sdpa(module, query, key, value, attention_mask, dropout=0.0, scaling=None, is_causal=None, **kw):
    """Causal attention, queries in blocks of 2,048: the same maths as one SDPA call without the L x L score
    matrix (a 21k-token read needs 30 GB in the math path on a T4). Batch 1, no padding, no cache only."""
    import torch
    from transformers.integrations.sdpa_attention import repeat_kv
    assert attention_mask is None or attention_mask.dtype == torch.bool, "chunked_sdpa: only the causal case"
    n = getattr(module, "num_key_value_groups", 1)
    key, value = repeat_kv(key, n), repeat_kv(value, n)
    L, S = query.shape[2], key.shape[2]
    assert L == S, "chunked_sdpa: no KV cache"
    outs = []
    for a in range(0, L, 2048):
        b = min(L, a + 2048)
        m = torch.arange(a, b, device=query.device)[:, None] >= torch.arange(b, device=query.device)[None, :]
        outs.append(torch.nn.functional.scaled_dot_product_attention(
            query[:, :, a:b], key[:, :, :b], value[:, :, :b], attn_mask=m, scale=scaling))
    return torch.cat(outs, 2).transpose(1, 2).contiguous(), None


def load_model(repo, dtype="float16", device="cuda:0", attn=None):
    """(model, dtype name). Qwen3.5 checkpoints carry a vision tower; the causal-LM class loads the text part.
    attn="chunked_sdpa" registers and uses chunked_sdpa (only for the few very long reads)."""
    import torch
    import transformers
    dt = getattr(torch, dtype)
    kw = dict(dtype=dt, device_map=device)
    if attn == "chunked_sdpa":
        transformers.AttentionInterface.register("chunked_sdpa", chunked_sdpa)
        kw["attn_implementation"] = attn
    try:
        model = transformers.AutoModelForCausalLM.from_pretrained(repo, **kw)
    except (ValueError, KeyError):
        model = transformers.AutoModelForImageTextToText.from_pretrained(repo, **kw)
    return model.eval(), dtype


class TorchLetters:
    """letters(ids, letter_ids) = one forward pass over the whole prompt, last position only."""

    def __init__(self, model, tok=None):
        self.model, self.tok = model, tok
        self.device = next(model.parameters()).device

    def last_logits(self, ids):
        import torch
        with torch.inference_mode():
            x = torch.tensor([list(ids)], device=self.device)
            out = self.model(input_ids=x, logits_to_keep=1, use_cache=False)
            return out.logits[0, -1].float().cpu().numpy()

    def letters(self, ids, letter_ids):
        return letter_probs(self.last_logits(ids), letter_ids)

    # ---- general answering (engine/general.py prompt, torch model); needs self.tok ----
    def general_answer(self, state, questions, calib=None, orders=2):
        """Same result shape as General.answer, without the state snapshot (one full pass per order)."""
        from engine.general import LETTERS, General, finalize, options_for, question_text, text
        letter_ids = [self.tok.encode(L, add_special_tokens=False)[0] for L in LETTERS]
        out = {}
        for name, (qtype, q) in questions.items():
            keys, opts = options_for(qtype, q)
            ords, masses = [], []
            for k in range(orders):
                idx = list(range(len(opts))) if k == 0 else list(reversed(range(len(opts))))
                pre, suf = General._render(self, text(state), question_text(qtype, q), [opts[i] for i in idx])
                p, m = self.letters(pre + suf, letter_ids[:len(opts)])
                back = np.empty(len(opts))
                back[idx] = p
                ords.append(back)
                masses.append(m)
            out[name] = {"type": qtype, "keys": keys, "orders": [o.tolist() for o in ords], "mass": masses,
                         **finalize(qtype, ords, calib or {})}
        return out


# ---- MLX 8-bit weights de-quantised into the torch model (M7h K1: same weight values as the Mac) ----
# mlx_lm qwen3_5 sanitize (checked 2026-09-30, mlx_lm 0.31.3) stored these norms as (1 + w) and conv1d as
# [C, K, 1]; torch Qwen3_5RMSNorm multiplies by (1 + w) and nn.Conv1d wants [C, 1, K]. So undo both.
SHIFTED_NORMS = (".input_layernorm.weight", ".post_attention_layernorm.weight", "norm.weight",
                 ".q_norm.weight", ".k_norm.weight")


def read_safetensors(path, keep=lambda name: True):
    """{name: float32 or uint32 numpy array}, with no framework (numpy has no bf16: widen it to float32)."""
    import json
    import struct
    with open(path, "rb") as f:
        n = struct.unpack("<Q", f.read(8))[0]
        hdr = json.loads(f.read(n))
    raw = np.memmap(path, dtype=np.uint8, mode="r", offset=8 + n)
    out = {}
    for name, h in hdr.items():
        if name == "__metadata__" or not keep(name):
            continue
        a, b = h["data_offsets"]
        buf = raw[a:b]
        if h["dtype"] == "BF16":
            x = (buf.view(np.uint16).astype(np.uint32) << 16).view(np.float32)
        else:
            x = buf.view({"F32": np.float32, "U32": np.uint32}[h["dtype"]])
        out[name] = x.reshape(h["shape"])
    return out


def dequant(w, scales, biases, bits=8, group=64):
    """MLX affine de-quantise: value = scale * q + bias per group of `group` inputs, q packed low bits first,
    rounded to bf16 (bit-equal to mx.dequantize, unit-tested)."""
    assert bits == 8, "only the 8-bit layout is used here"
    q = np.ascontiguousarray(w).view(np.uint8).reshape(w.shape[0], -1, group).astype(np.float32)
    return round_bf16((q * scales[..., None] + biases[..., None]).reshape(w.shape[0], -1))


def round_bf16(x):
    """float32 -> nearest bf16 value (ties to even), kept as float32. mx.dequantize returns bf16 like this."""
    u = np.ascontiguousarray(x, dtype=np.float32).view(np.uint32)
    return ((u + 0x7FFF + ((u >> 16) & 1)) & 0xFFFF0000).astype(np.uint32).view(np.float32)


def mlx_text_weights(path, bits=8, group=64):
    """Yields (name without 'language_model.model.', float32 array in the torch layout), one tensor at a time
    (all at once in float32 would be ~17 GB of RAM)."""
    pre = "language_model.model."
    t = read_safetensors(path, keep=lambda k: k.startswith(pre))      # memory-mapped, not read yet
    for k in t:
        if k.endswith((".scales", ".biases")):
            continue
        name, x = k[len(pre):], t[k]
        if x.dtype == np.uint32:
            base = k[:-len(".weight")]
            x = dequant(x, t[base + ".scales"], t[base + ".biases"], bits, group)
        elif "conv1d.weight" in k:
            x = np.swapaxes(x, 1, 2)
        elif name.endswith(SHIFTED_NORMS) and x.ndim == 1 and "linear_attn" not in name:
            x = x - 1.0
        yield name, x


def load_dq8(model, path, bits=8, group=64):
    """Copy the de-quantised MLX text weights into the loaded torch model, in place. Every text parameter must
    be covered with the same shape (lm_head is tied to embed_tokens). Returns a small report."""
    import torch
    params = dict(model.named_parameters(remove_duplicate=False))
    by_short = {}
    for n in params:
        for pre in ("model.language_model.", "model."):
            if n.startswith(pre):
                by_short.setdefault(n[len(pre):], n)
                break
    done = set()
    with torch.no_grad():
        for name, x in mlx_text_weights(path, bits, group):
            p = params[by_short[name]]
            assert tuple(p.shape) == x.shape, (name, tuple(p.shape), x.shape)
            p.copy_(torch.from_numpy(np.ascontiguousarray(x)).to(p.dtype))
            assert torch.isfinite(p).all(), f"{name}: not finite in {p.dtype}"
            done.add(by_short[name])
    head = params.get("lm_head.weight")
    tied = head is not None and head.data_ptr() == params[by_short["embed_tokens.weight"]].data_ptr()
    left = [n for n in params if n not in done and "visual" not in n and not (tied and n == "lm_head.weight")]
    assert not left, f"text params not covered by the MLX file: {left[:5]}"
    return {"copied": len(done), "lm_head_tied": tied}
