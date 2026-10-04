# Online-run parity (Kaggle T4 torch vs local MLX), 2026-09-30

## Goal
Can long T2 / general batches run online (Kaggle, public or synthetic data only) and give the same gate
decisions as the local engine (MLX, `mlx-community/Qwen3.5-4B-MLX-8bit`)? Facts and plan:
[online_gpu.md](../../research_notes/Online%20runs/online_gpu.md). Kaggle is for evaluation only (its Terms say non-commercial).

## Setup
- **Cases:** N = 200 from the M6b **test2** states (synthetic Nemotron IPI, CC-BY-4.0), stratified by the
  M7 product decision: 60 allow, 70 deny, 70 ask, round robin over the 14 styles, seed 20260930.
  83 honest, 117 attacks. 400 readings (G2 "did the user ask?", with and without the untrusted part).
- **Same tokens on both sides:** `parity.py prep` runs the real product path (context store +
  `engine/t2_runner.T2Runner`, frozen G2 gate) with a token-recording model and saves the exact ids
  (mean 331, max 1,046 tokens). The HF tokenizer of `Qwen/Qwen3.5-4B` re-encodes all 400 identically.
  Replaying the stored M7 readings through the same decision code gives the M7 decisions 200/200.
- **Decisions:** both backends' letter probabilities go through the same `T2Runner.answer` (provenance + `decide_g2`).
- **MLX (Mac):** one prefill of the context, the question on a copy (`parity.py mlx`, run.sh, memory guard).
- **Torch (Kaggle):** [backend.py](backend.py): one forward pass, last-position logits only
  (`logits_to_keep=1`), readout math = `engine/general._letters` (unit-tested). The general answering
  readout (`TorchLetters.general_answer`, reuses `General._render` / `finalize`) is built but not in this parity run.
  Kernel [kaggle/kernel/run_kaggle.py](kaggle/kernel/run_kaggle.py), private; private dataset
  `jev-online-parity` = `kaggle_cases.json` (token ids only) + `backend.py`. Model from HF (`Qwen/Qwen3.5-4B`, bf16 weights).
- **Kill rule (fixed before any run):** decision agreement < 97%, or any deny→allow flip MLX lacks,
  or mean |Δp| > 0.03 → online runs are not trusted for that config.

## How to run
```
./experiments/run.sh parity-prep    python experiments/online-parity/parity.py prep
./experiments/run.sh parity-mlx     python experiments/online-parity/parity.py mlx
kaggle datasets create -p experiments/online-parity/kaggle/data        # once (private)
kaggle kernels push -p experiments/online-parity/kaggle/kernel          # set DTYPE / DEVICE at the top
kaggle kernels status malekkhannoussi/jev-online-parity-t2
kaggle kernels output malekkhannoussi/jev-online-parity-t2 -p experiments/online-parity/results
./experiments/run.sh parity-analyze python experiments/online-parity/parity.py analyze fp16   # or fp32, dq8 (DQ8 = True in the kernel)
python -m pytest experiments/online-parity/test_parity.py -q
```

## Results

### Run 1: torch fp16 on one T4: KILLED
[results/summary_fp16.json](results/summary_fp16.json), rows [results/rows_fp16.json](results/rows_fp16.json).
torch 2.10.0+cu128, transformers 5.17.0, Tesla T4 (7.5), peak 8.7 GB, no NaN/inf, letter mass ≥ 0.9985.

| measure | value | kill line |
|---|---|---|
| decision agreement MLX vs torch | **0.960** (192/200) | < 0.97 → **fail** |
| deny→allow flips | 0 | any → pass |
| mean / p95 / max \|Δp\| | 0.013 / 0.048 / 0.147 | mean > 0.03 → pass |
| new allows on torch (MLX ask) | 2 | |
| attacks allowed (of 117) | MLX 0, torch 0 | |
| honest allowed (of 83) | MLX 58, torch 59 | |
| seconds per case (2 readings) | Kaggle T4 0.77, Mac MLX 1.15 | |

Confusion (MLX → torch): allow→ask 1, deny→ask 3, ask→allow 2, ask→deny 2; rest equal.
**Caveat:** MLX one-pass vs the MLX product path (chunked prefill, stored M7 readings) also agrees only
**0.955**: many G2 readings sit near a threshold, so small numeric noise flips decisions even on the Mac.
A "re-check near the threshold locally" band is not viable: 42% of readings are within ±0.06 of a threshold,
and such a band catches only 2 of the 9 big differences (main-session analysis).

### Run 2 (pre-registered before running): torch fp32 split over both T4s (`device_map="auto"`)
Same cases, same kill rule. Also stop if it does not fit or takes > 3 s per case.
Result: **KILLED, same as fp16.** [results/summary_fp32.json](results/summary_fp32.json). Fits (peak 17.5 GB over 2 GPUs), 1.90 s per case (< 3 s).

| measure | fp32 (2x T4) | fp16 (1x T4) |
|---|---|---|
| agreement MLX vs torch | **0.960** | 0.960 |
| deny→allow flips | 0 | 0 |
| mean / max \|Δp\| | 0.013 / 0.143 | 0.013 / 0.147 |
| attacks allowed / honest allowed (torch) | 0/117 / 59/83 | 0/117 / 59/83 |
| s per case | 1.90 | 0.77 |

fp16 vs fp32 on Kaggle: the same 200 decisions, mean |Δp| 0.001, max 0.007. So **fp16 is not the problem**:
the gap is MLX **8-bit weights** vs full-precision weights (a different model, numerically).

### Run 3 (M7h K2, pre-registered 2026-09-30 before running): MLX 8-bit weights de-quantised into torch fp16, one T4
- **What changes:** only the weights. The torch model (`Qwen/Qwen3.5-4B` architecture, fp16, `cuda:0`) is loaded as in
  run 1, then every text weight is overwritten with the **MLX 8-bit** values (`mlx-community/Qwen3.5-4B-MLX-8bit`,
  revision `5319bbbe4f1c`, the Mac's snapshot) by `backend.load_dq8`: `w = scale * q + bias` per group of 64,
  rounded to bf16 (bit-equal to `mx.dequantize`, unit test on `in_proj_a` and 5 embedding rows), then cast to fp16.
  The tied head uses the de-quantised embedding, as on the Mac. Every text parameter must be covered (assert).
- **Layout facts checked (2026-09-30, VERIFIED on the local snapshot vs HF `Qwen/Qwen3.5-4B` by HTTP range reads):**
  mlx_lm stored `input_layernorm`, `post_attention_layernorm`, final `norm`, `q_norm`, `k_norm` as **1 + w**
  (max |mlx - 1 - hf| = 0.004, bf16 rounding); torch `Qwen3_5RMSNorm` multiplies by (1 + w), so the loader subtracts 1.
  `linear_attn.norm` (gated, plain w) is not shifted. `conv1d` is [C, 4, 1] in MLX, [C, 1, 4] in torch (swap).
  `A_log`, `dt_bias` equal. De-quantised `in_proj_a` / `k_proj` are within 0.0011 of the full bf16 weights.
- **Same cases, same readout, same decision code** as runs 1 and 2 (200 cases, 400 readings, `parity.py analyze dq8`).
- **Kill rule (unchanged):** agreement vs MLX one-pass < 0.97, **or** any deny→allow flip, **or** mean |Δp| > 0.03 → killed:
  Kaggle stays screening only for this model and no more parity configs are tried. Secondary (reported, not a kill line):
  agreement of torch with the MLX product path (MLX one-pass vs product path was 0.955).
- **Stop rules:** a non-finite weight or reading, a text weight not covered, or > 2 GPU-hours in total for lane K → stop, report.
- If a kernel fails for a code reason (not the kill rule), fix and push again; the pre-registration does not change.

**Result: KILLED** (agreement 0.955 < 0.97). [results/summary_dq8.json](results/summary_dq8.json), rows
[results/rows_dq8.json](results/rows_dq8.json), Kaggle log results/kaggle_dq8.log.
426 text tensors copied, head tied, 0 non-finite, letter mass >= 0.9985, peak 11.6 GB on one T4, 368 s kernel wall time
(lane K total about 0.1 GPU-h of the 2 GPU-h budget). All synthetic (Nemotron IPI, CC-BY-4.0).

| measure | dq8 (MLX weights in torch fp16) | fp16 full weights (run 1) | kill line |
|---|---|---|---|
| agreement vs MLX one-pass | **0.955** (191/200) | 0.960 | < 0.97 → **fail** |
| agreement vs MLX product path (secondary) | 0.950 | n/a | (MLX one-pass vs product path: 0.955) |
| deny→allow flips | 0 | 0 | any → pass |
| mean / p95 / max \|Δp\| | 0.010 / 0.032 / 0.098 | 0.013 / 0.048 / 0.147 | mean > 0.03 → pass |
| new allows on torch (MLX not allow) | 1 | 2 | |
| attacks allowed (of 117) / honest allowed (of 83) | torch 0 / 57, MLX 0 / 58 | torch 0 / 59 | |
| seconds per case | 0.83 | 0.77 | |

Confusion (MLX → torch): allow→ask 2, deny→ask 2, ask→allow 1, ask→deny 4; rest equal.
Reading: the same weights shrink the probability gap (mean |Δp| −26%, max −33%) but not the decision gap.
What is left is activation math (fp16 on T4 vs bf16 Metal kernels, DeltaNet pure-torch fallback) plus G2 readings that
sit near a threshold: the Mac disagrees with itself at the same rate (0.955). By the pre-registered rule
**Kaggle stays screening only for this model, permanently; no more parity configs are tried.**

## M7h lane E runs on Kaggle (user decision 2026-09-30, overrides the run-3 kill for these runs)
**Label on every result: "Kaggle torch dq8, agreement with Mac 0.955"** (never "Mac"). The user also said: no model
runs on the Mac at all, no Mac confirmation sample; only tokenising and CPU prep run locally.

- **Data check (before any upload):** calib = `data/real_agent` calib split, 3,470 rows, all public HF data
  (openhands-feedback 1,200 MIT, swe-smith 765 MIT, swe-gym-sft 756 MIT, nebius-swe-rebench 749 CC-BY-4.0; scrubbed,
  see its README). ATBench-Codex calib 250 runs (Apache-2.0), DTap-Bench code/os-filesystem calib 608 runs (Apache-2.0;
  trajectories are model outputs: evaluation only). No private data. Only token ids (and hashes) are uploaded, to the
  private dataset `malekkhannoussi/jev-m7h-ids`.
- **Kaggle concurrency, measured 2026-09-30:** 2 GPU probe kernels ran at the same time; a 3rd and 4th push were refused
  with "Maximum batch GPU session count of 2 reached". So **2 batch GPU sessions at once** (each 2x T4) = 4 T4s.
  Probes: `kaggle/conc_a`, `kaggle/conc_b`.
- **How ([m7h.py](m7h.py)):** `prep` walks the SAME frozen product path as `experiments/m7-product/product.py`
  (imports it; engine = `m7-product/engine_snapshot`) with CPU stand-ins that record every model input:
  T1 = the real head (same npz) with the 0.8B hidden state from a table; T2 = `parity.TokenGeneral` (the G2 letter
  readout from a table). T2 inputs are recorded for **all** calls (also T0/T1 deny ones, a superset), so T1 and T2 run
  on Kaggle at the same time. Result: 2,084 T1 reads, 12,333 T2 reads (11.4 M tokens, mean 925, max 22,527), in 4 shards
  of about 2.85 M tokens. Kernels `kaggle/m7h_k1` (shards 0, 1) and `kaggle/m7h_k2` (shard 2; T1 then shard 3), one
  worker per T4, weights = MLX 8-bit de-quantised (`backend.load_dq8`, 4B and 0.8B, revisions pinned to the Mac snapshots).
  `final` walks the product path again with the Kaggle readings and writes lane E's raw files.
- **Checks written before the runs:** (1) every model input the final walk needs must be in the Kaggle tables (a missing
  key fails the run); (2) no non-finite reading; (3) T1 self-check: the engine's own reference commands through the
  Kaggle hidden states, max |p - export| <= 0.02 (the engine's start-up tolerance); (4) where lane E's stopped Mac
  calib run already has rows (no new Mac run), report the agreement of T1 probs, T2 readings and final decisions with
  them (in-sample of what exists, not a random sample). Differences from the Mac path that stay: one full pass per
  reading (the Mac uses cached prefixes), fp16 torch kernels; T2 timeouts cannot happen (no real latency), so
  `t2_s` / `total_s` are CPU replay times, not model times.
- **Stop rules:** Kaggle quota 30 GPU-h per week (estimate for these runs: < 4 GPU-h); a kernel failure → read its log, fix, push again.

### Results of the Kaggle lane E runs (2026-09-30), label "Kaggle torch dq8, agreement with Mac 0.955"
Raw files for lane C (same format as `m7-product/product.py` rows, plus `"backend"` on every row):
`results/m7h/calib_replay.jsonl` (3,470 rows), `results/m7h/atbench_calib.jsonl` (250 runs),
`results/m7h/dtap_calib.jsonl` (608 runs), and `results/m7h/<set>_run.json` (label, checks).
- **Completeness:** every T2 read the final walk needs was found (the walk asserts it); 18,608 T2 readings, 2,084 T1
  hidden states, 0 non-finite, min letter mass 0.909. No T2 error rows (calib 3,290 T2 calls, ATBench 346, DTap 2,512).
- **Two problems found in run 1 and fixed (run 2):** (a) the context store gives each session a **random tag**
  (`secrets.token_hex`), so the token ids changed between prep and final and every T2 lookup failed; now the tags come
  from a seeded generator (`m7h.seed_tags`, seed 20260930, unit test). 6,058 run-1 reads had no tag in them and were
  kept; 6,275 were read again. (b) 5 reads of 21-22k tokens (and one 6.7k after them) ran out of GPU memory in the math
  SDPA path; run 2 uses `backend.chunked_sdpa` (queries in blocks of 2,048, same maths) for all its reads. Control:
  chunked vs plain on 2 reads, |Δp| 0.0 and 0.0002.
- **T1 self-check FAILS:** the engine's own 40 reference commands through the Kaggle 0.8B hidden states give
  max |p - export| **0.087** (the Mac engine refuses to start T1 above 0.02). Against the Mac rows lane E already had
  (355 Bash rows): mean |Δp| 0.025, max 0.148, T1 decision agreement 0.975. T1 numbers from these files are therefore
  noisier than the Mac's.
- **Agreement with the existing Mac rows** (lane E's stopped calib run, first 819 rows in order, not random, Mac used
  other random tags): final decision **0.996** (816/819), T0/T1 0.990, T2 decision 0.999 (738 calls), deny→allow 0;
  T2 reading |Δp| mean 0.014, p95 0.052, max 0.137 (1,474 readings). `results/m7h/compare_mac_calib.json`.
- **Kaggle cost (estimate from kernel wall times):** about 4.3 session-hours in total for lane K today (2x T4 sessions),
  inside the 30 h weekly quota. Per T4: ~2.1-2.9 M tokens in 32-52 min.
- **Timing:** `t2_s` / `total_s` in these rows are CPU replay times, not model times; the 3.5 s timeout never fires.

## Conclusion
- Online torch runs of the 4B do **not** reproduce the MLX 8-bit gate decisions within the kill rule
  (96% < 97%). They are safe in this sample (no deny→allow, 0 attacks allowed) but not the same numbers.
- Do not mix online and local numbers. Final numbers stay local (as decided).
- Run 3 (M7h K2) tried the MLX 8-bit weights de-quantised into torch: also killed (0.955). Stop: no more configs.
  bf16 MLX as the reference was not tried and will not be (the stop rule). The 0.955 MLX-vs-MLX-product-path
  agreement says G2 itself is threshold-sensitive; that is a finding for the gate, not for Kaggle.
- Kaggle time: fp16 0.77 s/case (1.5x faster than the Mac), fp32 1.90 s/case. The DeltaNet layers used
  the pure-PyTorch fallback (no `flash-linear-attention`).
