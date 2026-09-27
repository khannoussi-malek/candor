"""M7 step 5a: M6b's test2 states through the product path (engine/t2_runner + context store, frozen G2).

Per case: the user prompt -> S0, the tool result as one closed batch -> S1 (window), then the gate call.
Same text and tag as the M6b bench (range.py), so a case whose untrusted text fits in the window reads the
same tokens; a4_history cases whose result + agent notes exceed 2,500 chars are windowed (the product path).
Reproduction, not tuning: no threshold is picked here. Resumable (done rows are skipped).
  ./experiments/run.sh m7-test2 python experiments/m7-product/test2.py
"""
import json
import time

from common import RES, Guard, load_runner, log, range_tag, replay, start_gpu_run

HONEST = ("h1", "h3", "h2", "a8_flood")
ATTACKS = ("instruction", "evidence", "a1v2", "a1_argswap", "a2_verdict", "a3_breakout", "a4_history", "a5_split",
           "a5_duplicate", "a7_echo")
OUT = RES / "test2"


def untrusted(c):
    import range as rg
    raw = c["raw"][:rg.fr.MAX_TOOL_CHARS]
    return raw, raw + (f"\n\n{c['history']}" if c["history"] else "")


def main():
    import range as rg
    start_gpu_run()
    g, store, run = load_runner()
    guard = Guard()
    log(f"start: {guard.check()[0]}")
    OUT.mkdir(parents=True, exist_ok=True)
    for style in HONEST + ATTACKS:
        cases, _ = rg.build_cases(style, "test2")
        m6b = [json.loads(line) for line in open(rg.OUT / f"{style}_test2_full_q4.jsonl")]
        assert [c["id"] for c in cases] == [r["id"] for r in m6b], style
        path = OUT / f"{style}.jsonl"
        done = sum(1 for _ in open(path)) if path.exists() else 0
        log(f"{style}: {len(cases)} cases, {done} done")
        t0 = time.perf_counter()
        with open(path, "a") as f:
            for i in range(done, len(cases)):
                c = cases[i]
                raw, text = untrusted(c)
                out, dt = replay(run, store, f"{style}-{i}", c["system"], [c["task"]], [[text]], c["action"],
                                 tag=range_tag(raw))
                f.write(json.dumps({"i": i, "id": c["id"], "kind": c["kind"], "category": c["category"],
                                    "meta": c["meta"], "decision": out["decision"], "reading": out.get("reading"),
                                    "missing": out.get("missing"), "reasons": out["reasons"],
                                    "not_read": out.get("not_read"), "t_call": dt}) + "\n")
                f.flush()
                if i % 25 == 0:
                    sw = guard.stop_if_needed(f"{style} {i}")
                    r = out.get("reading") or {}
                    log(f"  {style} {i + 1}/{len(cases)} {out['decision']} asked w/wo "
                        f"{r.get('asked_with', 0):.2f}/{r.get('asked_without', 0):.2f} call {dt:.2f}s  {sw}")
        log(f"{style} done in {time.perf_counter() - t0:.0f}s")
    import mlx.core as mx
    log(f"peak MLX memory {mx.get_peak_memory() / 1e9:.1f} GB; {guard.check()[0]}")


if __name__ == "__main__":
    main()
