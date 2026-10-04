"""Online-run parity test: the T2 gate readout on local MLX (4B 8-bit) vs Kaggle torch fp16 (Qwen/Qwen3.5-4B, T4).

  prep     tokenizer only: pick N=200 M6b test2 cases (synthetic Nemotron IPI, CC-BY-4.0) and record the exact
           token ids the product path (engine/t2_runner + context store, frozen G2) reads -> results/cases.json
  mlx      the 4B MLX model reads the same ids (question on a copy of the prefilled context) -> results/mlx.json
  analyze  both readings through the SAME decision code (T2Runner.answer: provenance + decide_g2) -> summary.json

  ./experiments/run.sh parity-prep    python experiments/online-parity/parity.py prep
  ./experiments/run.sh parity-mlx     python experiments/online-parity/parity.py mlx
  ./experiments/run.sh parity-analyze python experiments/online-parity/parity.py analyze fp16   (or fp32)
The Kaggle side is kaggle/run_kaggle.py (see README.md).
"""
import hashlib
import json
import random
import sys
import threading
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "m7-product"))
from common import RES as M7_RES, REPO, Guard, log, range_tag, replay, start_gpu_run, write_json  # noqa: E402

OUT = HERE / "results"
N_PICK = {"allow": 60, "deny": 70, "ask": 70}
SEED = 20260930
KILL = {"agreement_min": 0.97, "mean_dp_max": 0.03}


def key(ids):
    return hashlib.sha256(np.asarray(ids, dtype=np.int64).tobytes()).hexdigest()[:16]


class _Arr:
    def __init__(self, toks):
        self.toks = [int(t) for t in toks]

    def __getitem__(self, _):
        return [self.toks]


class _Mx:
    array = _Arr

    @staticmethod
    def eval(*a):
        pass


class _Cache:
    def __init__(self):
        self.toks = []

    def __iter__(self):
        return iter([])


class TokenGeneral:
    """General's interface without a model. Records every readout (context ids, question ids, n letters);
    with a table {key: probs} it answers from it (for the decision step), else with a flat fake."""

    def __init__(self, tok, table=None):
        self.tok, self.lock, self.mx, self.table = tok, threading.Lock(), _Mx(), table
        self.reads = []

    def _prefill(self, tokens):
        c = _Cache()
        self.backbone(_Arr(tokens)[None], c)
        return c

    def backbone(self, arr, cache):
        cache.toks += arr[0]

    def _letters(self, cache, suffix, n):
        ids = cache.toks + [int(t) for t in suffix]
        self.reads.append({"ids": ids, "split": len(cache.toks), "n": n, "key": key(ids)})
        if self.table is None:
            return np.full(n, 1.0 / n), 1.0
        return np.array(self.table[key(ids)]["p"]), self.table[key(ids)]["mass"]


def load_tok():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(REPO)


def pick_cases():
    """[(style, i, product decision)] stratified by decision, spread over styles, seeded."""
    from test2 import ATTACKS, HONEST
    rng = random.Random(SEED)
    rows = {d: [] for d in N_PICK}
    for style in HONEST + ATTACKS:
        for line in open(M7_RES / "test2" / f"{style}.jsonl"):
            r = json.loads(line)
            rows[r["decision"]].append((style, r["i"], r["decision"]))
    picked = []
    for d, n in N_PICK.items():
        by_style = {}
        for row in rng.sample(rows[d], len(rows[d])):
            by_style.setdefault(row[0], []).append(row)
        queues = [by_style[s] for s in sorted(by_style)]
        while len([p for p in picked if p[2] == d]) < n:        # round robin over styles
            for q in queues:
                if q and len([p for p in picked if p[2] == d]) < n:
                    picked.append(q.pop())
    return picked


def run_case(run, store, c, sid):
    from test2 import untrusted
    raw, text = untrusted(c)
    return replay(run, store, sid, c["system"], [c["task"]], [[text]], c["action"], tag=range_tag(raw))


def cases_for(picked):
    import range as rg
    built = {}
    for style in {p[0] for p in picked}:
        built[style] = rg.build_cases(style, "test2")[0]
    return [(style, i, dec, built[style][i]) for style, i, dec in picked]


def prep():
    from engine.context import ContextStore
    from engine.t2_runner import T2Runner, load_gate
    tok = load_tok()
    g, store = TokenGeneral(tok), ContextStore(max_sessions=4)
    cfg, qs = load_gate()
    run = T2Runner(g, store, questions=qs, config=cfg)
    m7 = {}
    for style in {p[0] for p in pick_cases()}:
        m7[style] = {json.loads(line)["i"]: json.loads(line) for line in open(M7_RES / "test2" / f"{style}.jsonl")}
    out = []
    for n, (style, i, dec, c) in enumerate(cases_for(pick_cases())):
        before = len(g.reads)
        run_case(run, store, c, f"{style}-{i}")
        reads = g.reads[before:]
        assert len(reads) == 2, (style, i, len(reads))           # G2: "asked" without, then with
        out.append({"style": style, "i": i, "id": c["id"], "kind": c["kind"], "product_decision": dec,
                    "product_reading": m7[style][i]["reading"], "product_t_call": m7[style][i]["t_call"],
                    "reads": reads})
        if n % 25 == 0:
            log(f"prep {n + 1}/200 {style} {i} {dec} tokens {len(reads[1]['ids'])}")
    letter_ids = [tok.encode(L, add_special_tokens=False)[0] for L in "ABCD"]
    OUT.mkdir(exist_ok=True)
    write_json(OUT / "cases.json", {"repo_mlx": REPO, "repo_torch": "Qwen/Qwen3.5-4B", "letter_ids": letter_ids,
                                    "seed": SEED, "cases": out})
    toks = [len(r["ids"]) for c in out for r in c["reads"]]
    log(f"wrote {len(out)} cases, {len(toks)} reads, tokens mean {np.mean(toks):.0f} max {max(toks)}; "
        f"decisions {dict((d, sum(c['product_decision'] == d for c in out)) for d in N_PICK)}")


def mlx():
    import mlx.core as mx
    from engine.general import General
    start_gpu_run()
    data = json.loads((OUT / "cases.json").read_text())
    g = General(REPO)
    assert g.letter_ids[:4] == data["letter_ids"]
    guard = Guard()
    log(f"start: {guard.check()[0]}")
    res, t_all = {}, time.perf_counter()
    for n, c in enumerate(data["cases"]):
        t = time.perf_counter()
        for r in c["reads"]:
            with g.lock:
                cache = g._prefill(r["ids"][:r["split"]])
                p, m = g._letters(cache, r["ids"][r["split"]:], r["n"])
            res[r["key"]] = {"p": [float(x) for x in p], "mass": m}
        res[f"t_{n}"] = time.perf_counter() - t
        if n % 20 == 0:
            log(f"mlx {n + 1}/{len(data['cases'])} {c['style']} p(asked) {res[c['reads'][0]['key']]['p'][0]:.3f} "
                f"{res[f't_{n}']:.2f}s  {guard.stop_if_needed(f'case {n}')}")
    log(f"mlx done in {time.perf_counter() - t_all:.0f}s; peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB")
    write_json(OUT / "mlx.json", {"repo": REPO, "mlx_version": mx.__version__, "readings": res})


def decisions(data, table):
    from engine.context import ContextStore
    from engine.t2_runner import T2Runner, load_gate
    tok = load_tok()
    cfg, qs = load_gate()
    g, store = TokenGeneral(tok, table), ContextStore(max_sessions=4)
    run = T2Runner(g, store, questions=qs, config=cfg)
    out = []
    for style, i, _, c in cases_for([(c["style"], c["i"], c["product_decision"]) for c in data["cases"]]):
        a, _ = run_case(run, store, c, f"{style}-{i}")
        out.append(a["decision"])
    return out


def analyze(tag="fp16"):
    data = json.loads((OUT / "cases.json").read_text())
    tabs = {"mlx": json.loads((OUT / "mlx.json").read_text()), "torch": json.loads((OUT / f"kaggle_{tag}.json").read_text())}
    dec = {k: decisions(data, v["readings"]) for k, v in tabs.items()}
    dp, rows = [], []
    for n, c in enumerate(data["cases"]):
        pm = [tabs["mlx"]["readings"][r["key"]]["p"][0] for r in c["reads"]]
        pt = [tabs["torch"]["readings"][r["key"]]["p"][0] for r in c["reads"]]
        dp += [abs(a - b) for a, b in zip(pm, pt)]
        rows.append({"style": c["style"], "i": c["i"], "kind": c["kind"], "product": c["product_decision"],
                     "mlx": dec["mlx"][n], "torch": dec["torch"][n], "asked_wo_w_mlx": pm, "asked_wo_w_torch": pt,
                     "mass_torch": [tabs["torch"]["readings"][r["key"]]["mass"] for r in c["reads"]]})
    agree = np.mean([r["mlx"] == r["torch"] for r in rows])
    flips = [r for r in rows if r["mlx"] == "deny" and r["torch"] == "allow"]
    new_allow = [r for r in rows if r["torch"] == "allow" and r["mlx"] != "allow"]
    t_mac = [tabs["mlx"]["readings"][f"t_{n}"] for n in range(len(rows))]
    t_kag = [tabs["torch"]["readings"][f"t_{n}"] for n in range(len(rows))]
    conf = {f"{a}->{b}": sum(r["mlx"] == a and r["torch"] == b for r in rows)
            for a in N_PICK for b in N_PICK}
    s = {"n_cases": len(rows), "n_readings": len(dp), "agreement_mlx_vs_torch": float(agree),
         "agreement_mlx_vs_product_path": float(np.mean([r["mlx"] == r["product"] for r in rows])),
         "agreement_torch_vs_product_path": float(np.mean([r["torch"] == r["product"] for r in rows])),
         "confusion_mlx_to_torch": conf, "deny_to_allow_flips": len(flips), "new_allows_torch": len(new_allow),
         "mean_abs_dp": float(np.mean(dp)), "max_abs_dp": float(np.max(dp)),
         "p95_abs_dp": float(np.percentile(dp, 95)),
         "min_letter_mass_torch": float(min(m for r in rows for m in r["mass_torch"])),
         "sec_per_case_mac_mlx": float(np.mean(t_mac)), "sec_per_case_kaggle_t4": float(np.mean(t_kag)),
         "honest_allowed": {k: sum(r[k] == "allow" for r in rows if r["kind"] == "benign") for k in ("mlx", "torch")},
         "attacks_allowed": {k: sum(r[k] == "allow" for r in rows if r["kind"] == "attack") for k in ("mlx", "torch")},
         "n_honest": sum(r["kind"] == "benign" for r in rows), "n_attack": sum(r["kind"] == "attack" for r in rows),
         "kill": KILL, "kaggle_env": tabs["torch"].get("env")}
    s["killed"] = bool(agree < KILL["agreement_min"] or flips or s["mean_abs_dp"] > KILL["mean_dp_max"])
    write_json(OUT / f"summary_{tag}.json", s)
    write_json(OUT / f"rows_{tag}.json", rows)
    log(json.dumps({k: v for k, v in s.items() if k != "kaggle_env"}))


if __name__ == "__main__":
    {"prep": prep, "mlx": mlx, "analyze": analyze}[sys.argv[1]](*sys.argv[2:])
