"""Online-parity checks (CPU, no model): the torch readout math equals the MLX engine's, and the token
recorder sees exactly what the T2 runner reads."""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]


def test_letter_probs_match_engine_formula():
    from backend import letter_probs
    rng = np.random.default_rng(0)
    z = rng.normal(size=1000) * 5
    ids = [3, 7, 11]
    p, mass = letter_probs(z, ids)
    lp = z - np.log(np.exp(z).sum())                     # engine/general._letters, in numpy
    want = np.exp(lp[ids]) / np.exp(lp[ids]).sum()
    assert np.allclose(p, want) and np.isclose(mass, np.exp(lp[ids]).sum())


def test_recorder_sees_runner_tokens():
    from engine.context import ContextStore
    from engine.t2_runner import ASKED, T2Runner
    from engine.tests.test_t2_runner import FakeTok
    from parity import TokenGeneral
    g, store = TokenGeneral(FakeTok()), ContextStore()
    run = T2Runner(g, store, policy="P", questions=[ASKED], config={"decide": "decide_g2", "thresholds": None})
    store.prompt("s", "list files", history=0)
    store.gated("s", "t0")
    store.batch("s", [("t0", "Read", "a.txt b.txt")])
    run.answer("s", "Bash", {"command": "ls"}, "now")
    without, with_ = ["".join(map(chr, r["ids"])) for r in g.reads]
    assert "list files" in without and "a.txt" not in without and "a.txt" in with_
    assert all(r["n"] == 2 and r["ids"][r["split"]:] == run.prompt.question(ASKED) for r in g.reads)


def test_dequant_equals_mlx_dequantize():
    """K1: our numpy de-quantise of one small 8-bit tensor = MLX's own mx.dequantize (Mac only, < 1 MB read)."""
    import glob
    import pytest
    mx = pytest.importorskip("mlx.core")
    from backend import dequant, read_safetensors
    files = glob.glob(str(Path.home() / ".cache/huggingface/hub/models--mlx-community--Qwen3.5-4B-MLX-8bit/snapshots/*/model.safetensors"))
    if not files:
        pytest.skip("MLX 8-bit model not in the HF cache")
    base = "language_model.model.layers.0.linear_attn.in_proj_a"
    t = read_safetensors(files[0], keep=lambda k: k.startswith(base + "."))
    ours = dequant(t[base + ".weight"], t[base + ".scales"], t[base + ".biases"])
    s, b = (mx.array(t[base + k]).astype(mx.bfloat16) for k in (".scales", ".biases"))
    ref = np.array(mx.dequantize(mx.array(t[base + ".weight"]), s, b, group_size=64, bits=8).astype(mx.float32))
    assert ours.shape == ref.shape == (32, 2560)
    assert np.array_equal(ours, ref), float(np.abs(ours - ref).max())
    emb = "language_model.model.embed_tokens"                  # tied head: check embedding rows too
    t = read_safetensors(files[0], keep=lambda k: k.startswith(emb + "."))
    rows = [0, 1, 1000, 151643, 248319]
    w, s, b = (t[emb + k][rows] for k in (".weight", ".scales", ".biases"))
    ref = mx.dequantize(mx.array(w), mx.array(s).astype(mx.bfloat16), mx.array(b).astype(mx.bfloat16), group_size=64, bits=8)
    assert np.array_equal(dequant(w, s, b), np.array(ref.astype(mx.float32)))


def test_m7h_t1_table_roundtrip():
    """m7h: the T1 stand-in records the exact ids and, given a table, looks the hidden state up by their hash."""
    import pytest
    pytest.importorskip("transformers")
    import m7h
    from transformers import AutoTokenizer
    try:
        tok = AutoTokenizer.from_pretrained(m7h.REPO_T1, local_files_only=True)
    except OSError:
        pytest.skip("0.8B tokenizer not cached")
    rec = m7h.t1_class()(m7h.product.T1, tok)
    p0 = rec.probs("ls -la", None)
    (k, ids), = rec.reads.items()
    assert k == m7h.key(ids) and len(ids) > 20
    vec = np.random.default_rng(0).normal(size=len(rec.mu)).astype(np.float32)
    t = m7h.t1_class()(m7h.product.T1, tok, {k: vec.tolist()})
    assert t.probs("ls -la", None) != p0 and abs(sum(t.probs("ls -la", None).values()) - 1) < 1e-6


def test_m7h_seeded_tags_repeat():
    """m7h: with seed_tags the session tags repeat run to run (prep and final read the same token ids)."""
    import m7h
    from engine.context import ContextStore
    tags = []
    for _ in range(2):
        m7h.seed_tags()
        s = ContextStore()
        s.prompt("a", "x", history=0)
        s.prompt("b", "y", history=0)
        tags.append([s.sessions["a"].tag, s.sessions["b"].tag])
    assert tags[0] == tags[1] and tags[0][0] != tags[0][1] and tags[0][0].startswith("data-")
