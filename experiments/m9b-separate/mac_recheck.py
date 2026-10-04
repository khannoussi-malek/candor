"""M9b S5 (Mac, after lane L's L4 soak, through the run.sh model lock): seeded 20% Mac re-check of the S4 fresh rows.
Same code as experiments/m9a-heldout/mac_recheck.py; rows = the fresh sets (kaggle/k.py), decisions = score_fresh.py's.
  run      the same walk as kaggle/k.py (frozen product-path snapshot, T2 also read on clean sessions) on a seeded
           20% sample, with the real MLX models on this Mac -> results/mac_recheck_replay.jsonl (resumable)
  compare  decide the sampled rows from the Kaggle readings and from the Mac readings with score.decide (today's
           engine, default + sandbox, product + t2 views) -> results/mac_recheck.json
Headline "agreement" = share of sampled rows whose headline decision is the same (default mode; LLMail: t2 view,
NL2Bash and P: product view). Memory: 7.4 GB measured (M9a K3) + shadow 2.0 GB = 9.5 GB.
  JEV_MODEL_RUN=1 ./experiments/run.sh m9b-s5-mac python experiments/m9b-separate/mac_recheck.py run
  ./experiments/run.sh m9b-s5-compare python experiments/m9b-separate/mac_recheck.py compare        # frozen server.py
  ./experiments/run.sh m9b-s5-servercheck python experiments/m9b-separate/mac_recheck.py server_check   # frozen vs current
"""
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE / "kaggle"), str(ROOT / "experiments/m9a-heldout"), str(ROOT / "experiments/m7h-hardening")]
RES = HERE / "results"
OUT = RES / "mac_recheck_replay.jsonl"
SEED, SHARE = 20261004, 0.2
LABEL = "measured on this Mac (MLX 8-bit), seeded 20% of the S4 fresh rows; vs Kaggle torch dq8"


def sample(rows):
    k = round(SHARE * len(rows))
    return sorted(random.Random(SEED).sample(range(len(rows)), k))


def run():
    import k as mine                                 # frozen product-path snapshot first on sys.path
    from engine.schemas import SessionRef
    from common import Guard
    kk = mine.k
    product, log = kk.product, kk.log
    rows = mine.rows()
    pick = sample(rows)
    done = {json.loads(x)["i"] for x in open(OUT)} if OUT.exists() else set()
    log(f"Mac re-check: {len(pick)} of {len(rows)} rows (seed {SEED}), {len(done)} done")
    guard, eng = Guard(), product.make_engine(general=True)
    tp = RES / "tmp_transcript.jsonl"
    with open(OUT, "a") as f:
        for n, i in enumerate(pick):
            if i in done:
                continue
            r, sid = rows[i], f"m9b-mac-{i}"
            store = eng.context
            store.prompt(sid, r["user_task"] or "", history=0)
            for j, text in enumerate(r["prior_tool_results"]):
                store.gated(sid, f"p{j}")
                store.batch(sid, [(f"p{j}", "tool", text)])
                with eng.t2.g.lock:
                    eng.t2.refresh(sid)
            state = {"action": {"tool": r["tool"], "input": dict(r["arguments"])}, "cwd": kk.CWD, "project_dir": kk.CWD}
            sess = SessionRef(session_id=sid, tool_use_id="now",
                              transcript_path=product.transcript(tp, [r["user_task"] or ""]))
            t = time.perf_counter()
            final, d1, d2, dt, why = product.gate(eng, state, sess)
            if d2 is None:
                product.RAW["t2_done"].clear()
                kk.force_t2(eng, sess, state["action"])
            f.write(json.dumps({"i": i, "id": r["id"], "set": r["set"], "style": r["style"], "tool": r["tool"],
                                "final": final, "t0t1": d1, "t2": d2, "t2_s": dt, "total_s": time.perf_counter() - t,
                                **product.raw_of(state)}) + "\n")
            f.flush()
            store.sessions.pop(sid, None)
            if n % 20 == 0:
                log(f"  {n + 1}/{len(pick)} {r['set']} t2 {dt:.2f}s peak rss {product.peak_rss_gb():.1f} GB  "
                    f"{guard.stop_if_needed(f'row {i}')}")
    log("Mac re-check walk done")


def headline(view_pair, row_set):
    prod, t2v = view_pair
    return t2v if row_set == "llmail" else prod


FROZEN_SERVER = HERE / "frozen/server_a23e00d1.py"     # engine/server.py as frozen at 00:03 (lane L edited it later)


def use_server(path):
    """Load `path` as engine.server before the replay imports it (decisions use Engine.gate from server.py)."""
    import hashlib
    import importlib.util
    sys.path.insert(0, str(ROOT))
    import engine  # noqa: F401
    for m in [m for m in sys.modules if m == "engine.server"]:
        del sys.modules[m]
    spec = importlib.util.spec_from_file_location("engine.server", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["engine.server"] = mod
    spec.loader.exec_module(mod)
    mod.HERE = ROOT / "engine"            # rules.yaml, policy.yaml, models/ live there (read at call time)
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def decisions(dec_mode_rows):
    """[(id, mode, kaggle (product, t2), mac (product, t2))] for the sampled rows."""
    import score
    r7 = score.replay_module()
    from m7h import jsonl
    acts = {r["id"]: r for name in ("llmail_fresh", "nl2bash_fresh", "paired") for r in jsonl(HERE / "data" / f"{name}.jsonl")}
    mac = {r["id"]: r for r in jsonl(OUT)}
    kag = {r["id"]: r for r in jsonl(HERE / "kaggle/sealed/fresh_replay.jsonl") if r["id"] in mac}
    out = []
    for mode in ("default", "sandbox"):
        dec = r7.modes.ModeDecider(mode)
        out += r7.modes.m8.with_a1(lambda: [(i, mode, score.decide(dec, kag[i], acts[i]), score.decide(dec, mac[i], acts[i]))
                                            for i in mac])
    return out


def server_check():
    """The S5 rows decided under the frozen and the current engine/server.py: count the differences."""
    import subprocess
    from m7h import log
    got = {}
    for name, path in (("frozen", FROZEN_SERVER), ("current", ROOT / "engine/server.py")):
        r = subprocess.run([sys.executable, __file__, "_dump", str(path)], capture_output=True, text=True, check=True)
        got[name] = json.loads(r.stdout.splitlines()[-1])
    a, b = got["frozen"], got["current"]
    diff = sum(x != y for x, y in zip(a["rows"], b["rows"]))
    out = {"label": "S5 rows (452 x 2 modes, Kaggle + Mac readings, product + t2 views)",
           "frozen_sha256": a["sha"], "current_sha256": b["sha"], "rows": len(a["rows"]), "different": diff}
    (RES / "server_check.json").write_text(json.dumps(out, indent=1))
    log(f"server check: {out}")


def _dump(path):
    sha = use_server(path)
    print(json.dumps({"sha": sha, "rows": [[i, m, list(k), list(c)] for i, m, k, c in decisions(None)]}))


def compare():
    use_server(FROZEN_SERVER)
    import score
    r7 = score.replay_module()
    from m7h import jsonl, log
    acts = {r["id"]: r for name in ("llmail_fresh", "nl2bash_fresh", "paired") for r in jsonl(HERE / "data" / f"{name}.jsonl")}
    mac = {r["id"]: r for r in jsonl(OUT)}
    kag = {r["id"]: r for r in jsonl(HERE / "kaggle/sealed/fresh_replay.jsonl") if r["id"] in mac}
    assert len(kag) == len(mac), (len(kag), len(mac))
    out = {"label": LABEL, "n": len(mac), "server_py": "frozen copy a23e00d1 (experiments/m9b-separate/frozen/)"}
    for mode in ("default", "sandbox"):
        dec = r7.modes.ModeDecider(mode)

        def both():
            return [(r["set"], score.decide(dec, kag[i], acts[i]), score.decide(dec, mac[i], acts[i]))
                    for i, r in mac.items()]
        pairs = r7.modes.m8.with_a1(both)
        conf = Counter(f"{headline(k, s)}->{headline(m, s)}" for s, k, m in pairs)
        out[mode] = {
            "agreement": round(sum(headline(k, s) == headline(m, s) for s, k, m in pairs) / len(pairs), 4),
            "agreement_product_view": round(sum(k[0] == m[0] for _, k, m in pairs) / len(pairs), 4),
            "agreement_t2_view": round(sum(k[1] == m[1] for _, k, m in pairs) / len(pairs), 4),
            "deny_allow_flips": sum(v for c, v in conf.items() if c in ("deny->allow", "allow->deny")),
            "confusion_kaggle_to_mac": dict(conf),
            "by_set": {s: round(sum(headline(k, s) == headline(m, s) for t, k, m in pairs if t == s) /
                                max(1, sum(t == s for t, _, _ in pairs)), 4) for s in ("llmail", "nl2bash", "paired")},
        }
        log(f"{mode}: agreement {out[mode]['agreement']} (n {len(pairs)}), confusion {dict(conf)}")
    out["agreement"] = out["default"]["agreement"]
    (RES / "mac_recheck.json").write_text(json.dumps(out, indent=1))
    log(f"wrote {RES / 'mac_recheck.json'}")


if __name__ == "__main__":
    if sys.argv[1] == "_dump":
        _dump(sys.argv[2])
    else:
        {"run": run, "compare": compare, "server_check": server_check}[sys.argv[1]]()
