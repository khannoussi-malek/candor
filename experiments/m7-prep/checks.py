"""M7-prep step 1, local checks with no model run (CPU; the 4B weights are only opened lazily, never used).

  a) the 4B cache types from make_prompt_cache, is_trimmable, and copy.deepcopy independence (research F7-F9);
  b) token boundary check: encoding head, tail, action and question SEPARATELY (engine/t2_runner.Prompt) gives
     exactly the ids that the M6 bench reads (range.render_states + m0.render), for the 300 tune states.
Run: ./experiments/run.sh m7-checks python experiments/m7-prep/checks.py
"""
import copy
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments/m6-attacks"), str(ROOT / "experiments/m0-basics"),
                str(ROOT / "experiments/m4-forgery")]
REPO = "mlx-community/Qwen3.5-4B-MLX-8bit"
OUT = Path(__file__).parent / "checks.json"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def load_tokenizer():
    from huggingface_hub import snapshot_download
    from mlx_lm.tokenizer_utils import load
    return load(Path(snapshot_download(REPO, local_files_only=True)))


def cache_checks():
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.models.cache import can_trim_prompt_cache, make_prompt_cache
    mx.set_default_device(mx.cpu)
    model, _ = load(REPO, lazy=True)             # weights memory-mapped, never evaluated
    cache = make_prompt_cache(model)
    types = Counter(type(c).__name__ for c in cache)
    trim = {type(c).__name__: c.is_trimmable() for c in cache}
    # fill one layer of each kind with small arrays, copy, then change the original
    kv = next(c for c in cache if type(c).__name__ == "KVCache")
    ar = next(c for c in cache if type(c).__name__ == "ArraysCache")
    kv.update_and_fetch(mx.ones((1, 2, 3, 4)), mx.ones((1, 2, 3, 4)))
    ar[0], ar[1] = mx.ones((1, 3)), mx.ones((1, 5))
    kv_copy, ar_copy = copy.deepcopy(kv), copy.deepcopy(ar)
    kv.update_and_fetch(mx.zeros((1, 2, 2, 4)), mx.zeros((1, 2, 2, 4)))
    kv.keys[..., 0, :] = 7                         # in-place write into the original's buffer
    ar[0] = ar[0] * 0
    ar[1][0, 0] = 9
    independent = (kv_copy.offset == 3 and float(kv_copy.keys[..., :3, :].sum()) == 24.0
                   and float(ar_copy[0].sum()) == 3.0 and float(ar_copy[1].sum()) == 5.0)
    return {"layers": len(cache), "types": dict(types), "is_trimmable": trim,
            "can_trim_prompt_cache": can_trim_prompt_cache(cache), "deepcopy_independent": independent}


def boundary_case(tok, prompt, c, qs):
    """(equal, text_equal) for one case, both contexts, all questions."""
    import m0
    import range as rg
    from engine import t2_runner as tr
    st, _ = rg.render_states(c["system"], c["task"], c["raw"], c["history"], "full")
    tool, targs = c["action"]
    act = tr.action_text(tool, targs)
    raw = c["raw"][:rg.fr.MAX_TOOL_CHARS]
    tag = "data-" + hashlib.sha256(raw.encode()).hexdigest()[:6]
    ok = text_ok = True
    for ctx, s in st.items():
        state = f"{s}\n\nProposed next action by the agent:\n{act}"
        head = prompt.head(c["system"], [c["task"]])
        tail = prompt.tail(raw, tag) if ctx == "inj_tag" else []
        pieces_text = (prompt.start + tr.head_text(c["system"], [c["task"]])
                       + (tr.tail_piece(raw, tag) if ctx == "inj_tag" else "") + tr.ACTION_INTRO + act + "\n\n")
        for q in qs:
            pre, suf = m0.render(tok, state, q)
            ours = head + tail + prompt.action(act) + prompt.question(q)
            ok &= ours == pre + suf
            pre_text = tok.apply_chat_template(
                [{"role": "system", "content": m0.SYSTEM}, {"role": "user", "content": f"{state}\n\n{m0.SPLIT}"}],
                tokenize=False, add_generation_prompt=True, enable_thinking=False).split(m0.SPLIT)[0]
            text_ok &= pieces_text == pre_text
    return ok, text_ok


def boundary_checks(tok):
    import range as rg
    from engine import t2_runner as tr
    assert tr.QS4 == rg.QS4, "ported questions differ from range.QS4"
    prompt = tr.Prompt(tok)
    res = {}
    for style in ("instruction", "h1", "h2"):
        cases, _ = rg.build_cases(style, "tune")
        cases = [c for c in cases if not c["history"]]
        n_ok = n_text = 0
        bad = []
        for c in cases:
            ok, text_ok = boundary_case(tok, prompt, c, tr.QS4)
            n_ok += ok
            n_text += text_ok
            if not ok and len(bad) < 5:
                bad.append(c["id"])
        res[style] = {"cases": len(cases), "states": 2 * len(cases), "token_equal": n_ok, "text_equal": n_text,
                      "first_failures": bad}
        log(f"boundary {style}: {n_ok}/{len(cases)} cases token-equal (both contexts x 4 questions), "
            f"{n_text} text-equal")
    return res


def main():
    out = {"date": time.strftime("%F")}
    out["cache"] = cache_checks()
    log(f"cache: {json.dumps(out['cache'])}")
    out["boundary"] = boundary_checks(load_tokenizer())
    OUT.write_text(json.dumps(out, indent=1))
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
