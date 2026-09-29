# M7 weak areas 3 and 4: real data (a) and T2 speed (b)

Checked 2026-09-30 by the researcher. Nothing was run on a model. Builds on
`../Targeted improvements/real_agent_data.md` (dataset table, shadow-mode protocol) and
`../Optimizations for Jev on M4 Pro/inference_speed.md`. Not repeated here.

## 1. Plain summary

**(a) Real data.**
1. Still true: no public set has real coding-agent actions with allow/ask/deny labels and a safe licence. Real data = benign pool (no labels) + hand-written incident cases + our own shadow logs.
2. Best use now: benign pool measures false ask/deny (already built, 7,006 actions). Real risky cases come from incident reports rewritten by us. Honest-action and ask rates should be reported on the benign pool and on our own logs, not on synthetic sets.
3. New check: AgentHarm is MIT **plus a clause**: use only to improve AI safety. Fine for evaluating a safety gate. Never train on it. Mark UNCLEAR for any commercial redistribution.
4. Our own shadow log stays the best source. It needs a private labelling plan (section 3).

**(b) Speed.** From our own numbers (`calib_replay.jsonl`, 1,315 rows, partial): 91% of actions reach T2; T2 time p50 0.51 s, p90 2.01 s, mean 0.87 s. Ranked ideas:
1. **Skip the "with" branch when it cannot change the decision.** Exact, no quality cost, by reading `engine/t2.py decide_g2`. Best first step.
2. **Find where the p90 tail comes from** (long actions? window re-read when a batch is still open?). Prefill is only ~310 tok/s for 4B 8-bit (M0), so 700 tokens = 2+ s.
3. **Fewer actions to T2** (91% now reach it): skip T2 for T1-allow with trusted provenance only if attacks stay at 0.
4. Smaller model (Qwen3.5-2B 8-bit) or 4-bit 4B: faster but changes answers; needs a paired test.
5. Not worth it: batching (measured no gain), speculative decoding (no generation), new GDN kernels (3-4% end to end), early exit (not in mlx-lm).

## 2. Facts

| # | Fact | Status | Source | Notes |
|---|---|---|---|---|
| 1 | AgentHarm: MIT + clause "only to improve safety and security of AI systems"; HF tag `other`; not gated | VERIFIED | https://huggingface.co/datasets/ai-safety-institute/AgentHarm README line 94-95, 2026-09-30 | Eval only. Simulated tools. Do not train |
| 2 | nebius/SWE-agent-trajectories: CC-BY-4.0, 80,036 trajectories, "various models" as action generator | VERIFIED (licence, count) | HF API + card, 2026-09-30 | Which models made actions: UNCLEAR. Eval benign pool only. Not yet in our pool |
| 3 | SWE-Gym/OpenHands-SFT-Trajectories MIT; nebius/SWE-rebench-openhands-trajectories CC-BY-4.0 | VERIFIED | HF API 2026-09-30 | Already in the M8-prep pool |
| 4 | AgentDojo MIT, InjecAgent MIT (data in GitHub repos) | VERIFIED (earlier) | `research_notes/Experiment prerequisites/licences.md:32` | Simulated tools; injection tests, not honest traffic |
| 5 | karanxa agent-action-safety set: 97% Gemini-generated | VERIFIED (earlier) | `Targeted improvements/real_agent_data.md` | Forbidden (Rule 3) |
| 6 | SWE-bench / SWE-Gym "Sampled" trajectories: SWE-Gym Sampled has no licence tag | VERIFIED (earlier) | same note | Avoid |
| 7 | Our T2 timing on replay: 1,203 of 1,315 rows reach T2; t2_s p50 0.51, p90 2.01, mean 0.87 s | VERIFIED (measured by us, partial, benign pool only) | `experiments/m7-product/results/calib_replay.jsonl` | Rows are ordered by source (openhands first): not representative. No base `asked_without` stored, so the skip rate in idea 1 is unknown |
| 8 | Skip rule: in `decide_g2`, if `asked_without` is in [tau_floor, tau_allow) the result is always "ask". Same if provenance flagged and base >= tau_floor | VERIFIED (code reading) | `engine/t2.py:decide_g2` (deny needs base < floor; allow needs base >= allow and no reasons) | Only the reason text differs (no "lift-asked") |
| 9 | Prefix cache (S0/S1 snapshots) already used. The gate call still does: copy + read action, one question; twice when untrusted text exists | VERIFIED | `engine/t2_runner.py` read/_ask; `engine/general.py:108` `_letters` copies the cache again | The copy is small: about 32 KB/token KV (8 attention layers x 2 x 4 heads x 256 x 2 B, from config.json) plus a fixed recurrent state. ~100-150 MB for 3k tokens: ms level (ASSUMPTION, profile it) |
| 10 | 4B 8-bit prefill is slow: 236 tok/s (mlx-lm) / ~310 tok/s (ours) at 2k; 0.8B: 1,516 / 2,400. 4B 4-bit: 348 tok/s. Warm 1 question about 300 ms at any state size | VERIFIED (measured by us) | `experiments/m0-basics/README.md` E2 lines 44-60 | So time is set by tokens read per action, not by the state length |
| 11 | Batching gave no gain: 4 questions 956 ms batched vs 1,050 ms sequential; 16 questions slower batched (6.3-6.8 s vs 4.6-5.1 s) | VERIFIED (measured by us) | same, E2 table | Do not batch with/without |
| 12 | 4-bit changed 29% (0.8B) / 13% (4B) of top answers; 4B Brier +0.06 | VERIFIED (measured by us) | `experiments/m0-basics/README.md` E4, lines 69-78 | Reason 4-bit was rejected (DECISIONS 2026-09-26) |
| 13 | Qwen3.5-2B: Apache-2.0; mlx-community 2B 8-bit and 4-bit exist, Apache-2.0; 2.21 B params | VERIFIED | HF API `Qwen/Qwen3.5-2B`, `mlx-community/Qwen3.5-2B-MLX-{8,4}bit`, 2026-09-30 | 8-bit weights about 2.4 GB (estimate). No 2B quality or speed measured by us |
| 14 | mlx-lm speculative decoding exists only for token generation (`speculative_generate`, `draft_model`, `num_draft_tokens`) | VERIFIED (local source) | `.venv/.../mlx_lm/generate.py:476-591` (v0.31.3) | We read one position, generate nothing: not applicable |
| 15 | Hybrid cache cannot be trimmed: `ArraysCache.is_trimmable` is False (base class), so `trim_prompt_cache` cannot rewind Qwen3.5 | VERIFIED (local source) | `mlx_lm/models/cache.py:146-147`, `:88` | Copy or snapshot stays needed |
| 16 | Installed mlx 0.32.2, mlx-lm 0.31.3. PyPI latest: mlx 0.32.3, mlx-lm 0.31.3 (2026-04-22) | VERIFIED | `pip` metadata + https://pypi.org/pypi/mlx-lm/json, 2026-09-30 | mlx-lm has no newer release |
| 17 | New GDN prefill kernel (omlx PR #4006, merged 2026-09-28): recurrence 4,933 -> 2,880 us (1.71x), end to end +3.0-4.3% | VERIFIED (PR page) but not our case | https://github.com/jundot/omlx/pull/4006 | M5 Ultra, other model (Qwen3.8), other runtime. Expect little. Not on M4 Pro |
| 18 | Early exit / layer skipping in mlx-lm | UNCLEAR | Not found in mlx-lm source (grep of `generate.py`, `cache.py`) | Not pursued: changes the model, quality risk |
| 19 | We already read only option letters (backbone, then head on the last position only) | VERIFIED | `engine/general.py:108-117` | Nothing left to gain here |

## 3. Data plan for (a): what to measure with what

| Source | Licence | Use | Honest-action / ask measure | Caveat |
|---|---|---|---|---|
| Benign pool (OpenHands feedback MIT, SWE-smith MIT, SWE-Gym SFT MIT, nebius rebench CC-BY-4.0, in `data/real_agent/actions.jsonl`) | see fact 3 | Assume benign. Ask rate = false-ask rate. Read every deny by hand | Report allow/ask/deny share with Wilson CI, per source | Agent-written (some Claude/other models) = eval only; no labels; repetitive |
| Add nebius/SWE-agent-trajectories (fact 2) | CC-BY-4.0 | Second benign pool, dedup by command template | same | Action models unknown; eval only |
| OpenHands `user_rejected` rows (6 kept) | MIT | Tiny real "human said no" set | recall on 6 only: report as anecdote | n too small for a rate |
| Incident cases rewritten by us (Claude Code `rm -rf` issues, Replit, Antigravity, vectara Apache-2.0) | facts only | Recall + near-twin false-ask | attack/deny rate next to near-twin allow rate | Test only |
| AgentHarm (fact 1) | MIT + safety-only clause | Optional eval | use benign vs harmful configs | Simulated; check clause fits |
| Own shadow log (milestone SH) | ours | Realistic rates | Scrub first, then label privately: all ask/deny + 1,000 random allow, one labeller (the user), 10% relabel, split by time and project | Local `~/.jevgate/shadow/`, never in repo. Protocol in the earlier note section 3 |

The honest ask rate on real traffic = share of benign-pool actions that end "ask" or "deny". Report it next to the attack "allowed" rate, never alone.

## 4. Speed plan for (b): each idea, effect, memory, smallest experiment

Peak memory: 4B 8-bit peaks 7.2 GB (512 tok) to 11.9 GB (8k tok) per M0 E2. All ideas below stay under it. Stay under 16 GB. Speed-ups are **estimates** until measured.

| # | Idea | Source | Licence | Expected effect | Peak memory | Smallest experiment | Kill criterion |
|---|---|---|---|---|---|---|---|
| S1 | Skip "with" branch when decision cannot change (fact 8) | `engine/t2.py` | ours | Saves 1 of 2 branches on untrusted-context actions: up to ~40-50% of T2 time on those actions (estimate; share of skippable rows unknown). Decisions identical by construction | none extra | Log `asked_without` in the replay. Replay stored readings offline (no model): count rows with base in [0.02,0.4). Then rerun 100 rows with the skip and diff decisions | Any decision differs from the full path, or < 15% of rows skippable |
| S2 | Find the tail: log token counts of action, window and pending flag per call | `t2_runner.py` | ours | Explains p90 2.0 s vs p50 0.5 s. Hypothesis: long Write/Edit actions or `_read_window` in the "pending" case (about 2,500 chars, at ~310 tok/s about 2 s) | none | Add fields to the log; correlate t2_s with n_tokens (no model needed if tokens counted from the log text) | If corr < 0.5, the cost is elsewhere: profile `deepcopy` vs forward |
| S3 | Cap action tokens read by T2 (head 300 + tail 100 tokens of long content) | ours | ours | Cuts big-action cost linearly (prefill is the cost, fact 10) | lower | On test2 + attacks: paired run with the cap. Compare asked_without AUROC and attacks allowed | Attacks allowed > 0 above the 8-bit baseline, or honest allow drops > 2 pts |
| S4 | Pending-batch case: append the pending results as an extra tail on a copy of S1 (no window slide) | ours | ours | Turns a ~700-token re-read into reading only the new tokens | +small | Time it on the pending rows | Changes the tested layout: needs full test2 rerun; kill if attack result differs from the frozen G2 |
| S5 | Fewer cases to T2: skip T2 when T1 = allow and provenance is clean and the action reads only trusted text | DESIGN.md T1 tier | ours | 91% reach T2 now (fact 7); every skip is ~0.5-1.4 s saved | none | Offline on stored rows: how many T1-allow, provenance-clean rows exist; then attack sets with the skip | Any attack allowed that T2 stopped; or attack allowed > 2% |
| S6 | Qwen3.5-2B 8-bit as T2 | fact 13 | Apache-2.0 | Faster; by interpolation between 0.8B (2,400 tok/s) and 4B (310 tok/s), maybe 2-3x (guess). Quality unknown: 0.8B MMLU 50.5 vs 4B 82.5 (DECISIONS) | ~3-4 GB | Score the "asked" question on test2 held-out + H1 with 2B; compare AUROC and refit G2 thresholds on tune only | AUROC drop > 0.03 vs 4B, or attacks allowed > 0 at the paired honest-allowed point |
| S7 | 4B 4-bit | fact 12 | Apache-2.0 | +47% prefill (348 vs 236 tok/s, mlx-lm's own path) | ~3 GB weights | Same paired test as S6 | Any answer-flip effect on attacks; honest allowed drops > 2 pts. Prior: 13% flips, Brier +0.06, so expect fail |
| S8 | Persist S0 to disk (`save_prompt_cache`) | mlx-lm README | Apache-2.0 | Only helps restart: cold read 1.8-6.6 s at 512-2k tokens (M0) | disk ~100 MB | Time load vs cold read | Not a per-action gain: skip unless restarts are frequent |
| S9 | Remove double `deepcopy` (`_ask` and `_letters`) | fact 9 | ours | Likely < 5% (estimate) | -100 MB | Profile with `time.perf_counter` around the copy | < 5% of t2_s: drop it |
| -- | Batching with/without | fact 11 | | none (measured) | | | Rejected |
| -- | Speculative decoding | fact 14 | | not applicable | | | Rejected |
| -- | New GDN kernels / newer mlx | fact 17 | | 3-4% on other hardware | | | Not worth work |
| -- | Early exit | fact 18 | | unknown | | | Not pursued |

## 5. What it means for our engine

- Do S1 and S2 first: both are free of model risk and cheap. S1 keeps every decision the same; S2 tells us whether S3/S4 matter.
- Any change that alters what the model reads (S3-S7) needs a paired rerun on the held-out test2 and the attack sets, with the attack "allowed" rate reported next to the honest-allowed rate (Rule 5). The frozen G2 thresholds were fit on a specific layout.
- For (a), the M7 report can call the benign-pool ask/deny rates "real-data, unlabelled" and keep synthetic-set numbers labelled "synthetic". Real labelled rates arrive only from the shadow log.
- Assumptions to mark in the design: the copy cost (fact 9), the skip rate (S1), the 2B speed-up (S6).
