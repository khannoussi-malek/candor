"""M7h lane E runs on Kaggle (user decision 2026-09-30): calib replay, ATBench, DTap through the SAME frozen
product path as experiments/m7-product/product.py, with the model readings computed on Kaggle (torch, the
Mac's MLX 8-bit weights de-quantised: backend.load_dq8). Label on every result:
"Kaggle torch dq8, agreement with Mac 0.955" (never "Mac").

The Mac runs only the tokenizer and the CPU engine (T0, T1 head, T2 provenance/decision):
  prep   record every model input the product path makes (T1: 0.8B hidden state per Bash command;
         T2: 4B letter readout per G2 question), for ALL calls (T2 also on T0/T1 deny calls, a superset, so
         T1 and T2 can run on Kaggle at the same time) -> results/m7h/prep/{t1,t2}_cases.json + Kaggle shards
  final  the same product walk with the Kaggle readings looked up by token-id hash -> results/m7h/
         {calib_replay,atbench_calib,dtap_calib}.jsonl in lane E's raw format (product.py rows) + <set>_run.json

  ./experiments/run.sh m7h-kprep  python experiments/online-parity/m7h.py prep
  ./experiments/run.sh m7h-kfinal python experiments/online-parity/m7h.py final
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "m7-product"))
import product  # noqa: E402  (puts the FROZEN engine_snapshot first on sys.path)
from parity import TokenGeneral, key  # noqa: E402
from common import write_json  # noqa: E402

OUT = HERE / "results" / "m7h"
PREP = OUT / "prep"
KDATA = HERE / "kaggle" / "m7h_data"
SETS = ("calib", "atbench", "dtap")
LABEL = "Kaggle torch dq8, agreement with Mac 0.955"
REPO_T1 = "mlx-community/Qwen3.5-0.8B-MLX-8bit"
N_SHARDS = 4                     # 2 kernels (Kaggle cap: 2 GPU batch sessions) x 2 T4 each
log = product.log


class NoGuard:
    def stop_if_needed(self, where=""):
        return "CPU only (tokenizer + engine), no model"


def t1_class():
    from engine.t1 import T1

    class T1Table(T1):
        """engine T1 without the model: the head is the real one (same npz), the hidden state comes from a
        table {key(ids): vector}; without a table it records the ids and returns zeros."""

        def __init__(self, head_path, tok, table=None):
            import threading
            import hashlib
            raw = Path(head_path).read_bytes()
            self.version = hashlib.sha256(raw).hexdigest()[:12]
            h = np.load(head_path)
            self.W, self.b, self.T = h["W"], h["b"], float(h["T"])
            self.mu, self.sd, self.scale, self.dim = h["mu"], h["sd"], float(h["scale"]), int(h["dim"])
            self.tau_allow, self.tau_deny = float(h["tau_allow"]), float(h["tau_deny"])
            self.policy, self.question = str(h["policy"]), json.loads(str(h["question"]))
            self.labels = json.loads(str(h["labels"]))
            self.model_repo = str(h["model_repo"])
            assert self.model_repo == REPO_T1, self.model_repo
            self.tok, self.table, self.lock, self.reads = tok, table, threading.Lock(), {}
            self.check = (json.loads(str(h["check_commands"])), json.loads(str(h["check_git"])), h["check_probs"])

        def _hidden(self, command, git_status):
            pre, suf = self._render(self._state(command, git_status))
            ids = [int(t) for t in pre + suf]
            k = key(ids)
            self.reads[k] = ids
            if self.table is None:
                return np.zeros(len(self.mu), np.float32)
            return np.asarray(self.table[k], np.float32)
    return T1Table


def seed_tags(seed=20260930):
    """The context store gives each session a random tag (secrets.token_hex(3)) that wraps untrusted text, so the
    T2 token ids change from run to run. Here the tags come from a seeded generator instead: the same tag sequence
    in prep and final (same walk order), so the Kaggle readings match the final walk. Same distribution per
    session as the product; the Mac rows of lane E used other (random) tags."""
    import random
    import types
    import engine.context as ctx
    rng = random.Random(seed)
    ctx.secrets = types.SimpleNamespace(token_hex=lambda n: rng.getrandbits(8 * n).to_bytes(n, "big").hex())


def make_engine(t1_table=None, t2_table=None):
    from transformers import AutoTokenizer
    from engine.schemas import ChoiceQuestion
    from engine.server import HERE as EH, Engine
    from engine.t2_runner import GATE_FILE, T2Runner, load_gate
    import engine
    assert "engine_snapshot" in engine.__file__, engine.__file__
    seed_tags()
    product.GATE_Q = ChoiceQuestion(type="choice", criteria={"allow": None, "deny": None, "ask": None})
    eng = Engine(EH / "rules.yaml", EH / "policy.yaml", OUT / "decisions_log.jsonl", None, None)
    eng.t1 = t1_class()(product.T1, AutoTokenizer.from_pretrained(REPO_T1), t1_table)
    cfg, qs = load_gate(GATE_FILE)                         # = Engine.__init__ (JEVGATE_T2_GATE unset)
    eng.t2 = T2Runner(TokenGeneral(AutoTokenizer.from_pretrained(product.REPO), t2_table), eng.context,
                      questions=qs, config=cfg)
    product.raw_hooks(eng)
    return eng


def gate_superset(orig):
    """prep only: also read T2 on calls T0/T1 denied, so the T2 inputs do not wait for T1's readings."""
    def gate(eng, state, sess=None):
        out = orig(eng, state, sess)
        if sess is not None and out[1] == "deny":
            try:
                eng._t2(sess, state["action"])
            except Exception as e:
                log(f"superset T2 read failed: {e}")
        return out
    return gate


def walk(eng, res_dir, sets=SETS):
    res_dir.mkdir(parents=True, exist_ok=True)
    product.RES = res_dir
    for name in sets:
        f = res_dir / {"calib": "calib_replay.jsonl"}.get(name, f"{name}_calib.jsonl")
        f.unlink(missing_ok=True)
        t = time.time()
        {"calib": product.calib, "atbench": product.atbench,
         "dtap": lambda e, g: product.atbench(e, g, "dtap")}[name](eng, NoGuard())
        log(f"{name} walked in {time.time() - t:.0f}s")


def known_t2():
    """{key: reading} from every Kaggle T2 output under results/m7h (shard files first, the chunked long reads
    only fill keys the shards could not read)."""
    t2, long = {}, {}
    for f in sorted(OUT.rglob("kaggle_t2*.json")):
        d = json.loads(f.read_text())["readings"]
        (long if "long" in f.name else t2).update(d)
    return {**{k: v for k, v in long.items() if k not in t2}, **t2}


def prep():
    eng = make_engine()
    product.gate = gate_superset(product.gate)
    walk(eng, PREP / "rows")
    cmds, gits, _ = eng.t1.check
    for c, g in zip(cmds, gits):                           # the head's own reference commands
        eng.t1.probs(c, g)
    t1 = [{"key": k, "ids": ids} for k, ids in eng.t1.reads.items()]
    t2 = {r["key"]: {"key": r["key"], "ids": r["ids"], "n": r["n"]} for r in eng.t2.g.reads}
    known = known_t2()
    log(f"T2 reads {len(t2)}, {sum(k in known for k in t2)} already read on Kaggle (same token ids), rest to send")
    t2 = [v for k, v in t2.items() if k not in known]
    letters = [eng.t2.g.tok.encode(L, add_special_tokens=False)[0] for L in "ABCD"]
    KDATA.mkdir(parents=True, exist_ok=True)
    # longest first, dealt round robin, so the shards take about the same GPU time
    t2.sort(key=lambda r: -len(r["ids"]))
    shards = [t2[i::N_SHARDS] for i in range(N_SHARDS)]
    for i, s in enumerate(shards):
        (KDATA / f"t2b_shard{i}.json").write_text(json.dumps({"repo": product.REPO, "letter_ids": letters, "cases": s}))
    (KDATA / "t1_cases.json").write_text(json.dumps({"repo": REPO_T1, "cases": t1}))
    toks = [len(r["ids"]) for r in t2]
    stats = {"t1_reads": len(t1), "t2_reads": len(t2), "t2_tokens_mean": float(np.mean(toks)),
             "t2_tokens_max": max(toks), "t2_tokens_total": int(sum(toks)),
             "shard_tokens": [int(sum(len(r["ids"]) for r in s)) for s in shards]}
    (PREP / "stats.json").write_text(json.dumps(stats, indent=1))
    log(f"prep done: {stats}")


def final():
    t1 = json.loads((OUT / "kaggle_t1.json").read_text())["hidden"]
    t2, filled, envs = known_t2(), [], []
    for f in OUT.rglob("kaggle_t2*.json"):
        envs.append(json.loads(f.read_text())["env"])
    ctrl_dp = []
    for f in OUT.rglob("kaggle_t2_long.json"):          # run 1: 5 long reads with chunked attention + controls
        long = json.loads(f.read_text())["readings"]
        ctrl = json.loads((KDATA / "t2_long.json").read_text())["controls"]
        ctrl_dp = [abs(long[k]["p"][0] - t2[k]["p"][0]) for k in ctrl if k in t2 and t2[k] is not long[k]]
    log(f"T2 readings {len(t2)}; control |dp| chunked vs plain {ctrl_dp}; "
        f"failures {[x['tokens'] for e in envs for x in e.get('failed', [])]}, non-finite {sum(e['non_finite'] for e in envs)}")
    eng = make_engine(t1, t2)
    cmds, gits, ref = eng.t1.check
    got = np.array([[eng.t1.probs(c, g)[lab] for lab in eng.t1.labels] for c, g in zip(cmds, gits)])
    check = float(np.abs(got - ref).max())
    log(f"T1 self-check on Kaggle hidden states: max |p - export| {check:.4f} (engine tolerance 0.02)")
    walk(eng, OUT)
    missing = [r["key"] for r in eng.t2.g.reads if r["key"] not in t2]
    assert not missing, f"{len(missing)} T2 reads not in the Kaggle tables (first {missing[:3]})"
    for name in SETS:
        f = OUT / {"calib": "calib_replay.jsonl"}.get(name, f"{name}_calib.jsonl")
        rows = [{**json.loads(line), "backend": LABEL} for line in open(f)]
        f.write_text("".join(json.dumps(r) + "\n" for r in rows))
        write_json(OUT / f"{name}_run.json", {
            "backend": LABEL, "complete": True, "finished": time.strftime("%F %T"),
            "t1_self_check_max_diff": check, "t1_self_check_ok": check <= 0.02,
            "t2_reads": len(t2), "t2_chunked_control_abs_dp": ctrl_dp,
            "min_letter_mass": min(v["mass"] for v in t2.values()),
            "timing": "t2_s / total_s are CPU replay times with table lookups, NOT model times",
            "peak_gb": None, "engine": "experiments/m7-product/engine_snapshot (frozen, hash in m7-product/STATUS.md)"})


def compare():
    """Agreement with the rows lane E's stopped Mac calib run already wrote (no new Mac run). Not a random
    sample: the first rows of calib in order."""
    mac = [json.loads(line) for line in open(product.HERE / "results" / "calib_replay.jsonl")]
    kag = {r["i"]: r for r in map(json.loads, open(OUT / "calib_replay.jsonl"))}
    rows = [(m, kag[m["i"]]) for m in mac if m["i"] in kag]
    t1 = [max(abs(m["t1_probs"][k] - g["t1_probs"][k]) for k in m["t1_probs"]) for m, g in rows if m.get("t1_probs")]
    dp = [abs(m["t2_raw"]["reading"][k] - g["t2_raw"]["reading"][k]) for m, g in rows
          if (m.get("t2_raw") or {}).get("reading") and (g.get("t2_raw") or {}).get("reading") for k in m["t2_raw"]["reading"]]
    conf = {}
    for m, g in rows:
        conf[f"{m['final']}->{g['final']}"] = conf.get(f"{m['final']}->{g['final']}", 0) + 1
    s = {"label": LABEL, "what": "Kaggle dq8 rows vs lane E Mac rows (calib, first rows in order, not random)",
         "n_rows": len(rows), "agreement_final": float(np.mean([m["final"] == g["final"] for m, g in rows])),
         "agreement_t0t1": float(np.mean([m["t0t1"] == g["t0t1"] for m, g in rows])),
         "agreement_t2": float(np.mean([m["t2"] == g["t2"] for m, g in rows if m["t2"] is not None])),
         "n_t2": sum(m["t2"] is not None for m, _ in rows),
         "deny_to_allow": sum(m["final"] == "deny" and g["final"] == "allow" for m, g in rows),
         "confusion_mac_to_kaggle": conf,
         "t1_max_abs_dp": {"mean": float(np.mean(t1)), "max": float(np.max(t1)), "n": len(t1)} if t1 else None,
         "t2_abs_dp": {"mean": float(np.mean(dp)), "p95": float(np.percentile(dp, 95)), "max": float(np.max(dp)),
                       "n": len(dp)} if dp else None}
    write_json(OUT / "compare_mac_calib.json", s)
    log(json.dumps(s))


if __name__ == "__main__":
    {"prep": prep, "final": final, "compare": compare}[sys.argv[1]]()
