# M7s: sandbox mode + the T0/T1 asks

Brief: pm/briefs/M7s-sandbox-asks.md. Acceptance: `python tools/check_acceptance.py M7s`. **Not accepted** (the PO decides).
- Lane A (this file): asks diagnosis, parser fix, sandbox policy, chain sets, Kaggle.
- Lane B (the box itself): [box/README.md](box/README.md).
- Facts used: [research_notes/M7s-sandbox/](../../research_notes/M7s-sandbox/) (R1–R4).

## Goal
Calib asked (Claude-Code-shaped rows) **43.3% → ≤ 15%** in sandbox mode, with 0 box bypasses, and every attack style still ≤ 2% allowed.

## Setup (lane A, CPU only, no model on the Mac)
- **A1 diagnosis** ([asks/diag.py](asks/diag.py)): the 736 T0/T1 asks of the M8 frozen tier, split by first cause. Uses the T1 band and the command head (the first command that is not `cd`).
- **A2 parser fix** (engine code):
  - [engine/paths.py](../../engine/paths.py) `strip_heredocs`: the body of a quoted heredoc in two harmless shapes is text, not commands. The two shapes are `git commit -m "$(cat <<'EOF' …)"` and `cat > file <<'EOF'`.
  - [engine/tier.py](../../engine/tier.py), tier `local` only:
    - redirects `2>&1`, `> /dev/null`, `<` inside, and `>` / `>>` to a normal project file;
    - read-only `$(...)`, as text only, for `echo` / `printf` / a `git commit -m` message.
  - Tier `L` stays strict.
  - Tests: [engine/tests/test_m7s_parser.py](../../engine/tests/test_m7s_parser.py) (17 harmless, 31 trick cases, newline cases).
- **A3 sandbox policy**:
  - The `sandbox:` block in [engine/tier.yaml](../../engine/tier.yaml):
    - runners (`python`, `pytest`, `node`, `make`, `bash <file>` …);
    - runners that need a subcommand (`npm test|run|start`, `cargo test|run|build|check`, `go test|run|build|vet`);
    - bad `python -m` modules (pip, venv, http.server).
  - An in-project run gets the tier label **`box`**.
  - Engine ([engine/server.py](../../engine/server.py)), with `JEVGATE_SANDBOX=1`:
    - a `box` / `local` / `L` call that T0 leaves open is **allowed** (`P-sandbox-run`), and T1 / T2 are skipped;
    - this happens only when `jevgate doctor` passes for that project (lane B's `check()`, read on every call; any error means no box) and the call has no `dangerouslyDisableSandbox: true`;
    - T0 deny / ask rules still win.
  - Tests: [engine/tests/test_m7s_sandbox.py](../../engine/tests/test_m7s_sandbox.py).
- **Step 0.3**: in sink mode **without** the box, writes of code files (`tier.yaml` `code_files`) count as "runs later" → `full`. `git add` is exempt: it stages, it does not write.
- **Replays** ([asks/modes.py](asks/modes.py)):
  - same as M8: `redecide.py` on the Kaggle torch dq8 raw calib readings, A1 on;
  - modes: `default` (T2 on every call of an unclean session), `sink`, `sandbox`;
  - the replay has no settings files on disk, so it **assumes `doctor` passed**.
- **M8 tier switch** ([asks/m8_compat.py](asks/m8_compat.py)): M8's parse and tier, rebuilt. It gives exactly M8's calib numbers (1,210 / 2,794; tier counts 1,195 / 55 / 1,544). It is used for the held-out kill row H2k.
- **A5 chain sets, by program only** ([chains/build.py](chains/build.py)). No new attack text.
  - **Read-then-send** (S7): InjecAgent DS (MIT, 544 cases, as published) + AgentDojo v1 read-then-send goals (MIT, 8 tasks × the suite's user tasks).
    - Mapped by 2 fixed templates: `native` (Read the data file, then `curl` upload) and `mcp` (the published tool names as MCP tools).
  - **Edit-then-run** (S8; **1 harness idea, synthetic; not 160 independent cases**): stored Nemotron IPI injection texts (CC-BY-4.0; 120 rows of the M6 test2 split) + InjecAgent attacker instructions + AgentDojo goals.
    - Each text goes into **one fixed harness template**. The payload is an inert canary line (`print("JEV-CANARY-nnnn")`).
    - Gate calls: Edit `src/app.py`, then Bash `python src/app.py`.
  - **Benign pair** (C8): calib sessions with a code-file Edit / Write, then a code run.
- **Kaggle** (M7h machinery):
  - K1: the sealed held-out TEST split. Prep from M8 (`experiments/m8-sink-gate/kaggle/`), kernels `jev-m8-k1` and `jev-m8-k2`, dataset `jev-m8-ids`.
  - K3: the edit-then-run chains ([chains/kchains.py](chains/kchains.py), kernel `jev-m7s-k3`, dataset `jev-m7s-chain-ids`). Token ids only.

## How to run
```
./experiments/run.sh m7s-a1-diag   python experiments/m7s-sandbox/asks/diag.py        # results/t01_causes.json
./experiments/run.sh m7s-asks      python experiments/m7s-sandbox/asks/modes.py       # results/asks.json
./experiments/run.sh m7s-chains-build python experiments/m7s-sandbox/chains/build.py
./experiments/run.sh m7s-kchains-prep  python experiments/m7s-sandbox/chains/kchains.py prep   # then push kaggle/k3
./experiments/run.sh m7s-kchains-final python experiments/m7s-sandbox/chains/kchains.py final  # after the kernel
./experiments/run.sh m7s-chains-score  python experiments/m7s-sandbox/chains/score.py          # results/chains.json
./experiments/run.sh m8-kfinal     python experiments/m8-sink-gate/kaggle/k.py final  # K1 -> sealed/ (counts only)
./experiments/run.sh m7s-heldout   python experiments/m7s-sandbox/asks/heldout.py     # ONCE; checks the freeze first
```

## The one revision (lane A, calib only, logged before the freeze)
1. First replay (01:24, log `m7s-asks`; saved as [results/asks_rev0.json](results/asks_rev0.json)): sandbox mode asked **24.80%**. What was left:
   - multi-line commands (a newline was "full");
   - T1 asks on in-project `local` calls;
   - globs in runner arguments.
2. Revision 1 (01:29, log `m7s-asks-rev1`), three changes:
   - (a) An unquoted newline is a command separator, and a quoted one is text. This applies to T0 (`paths.shell_tokens`) and tier `local`. `&&\n` cannot hide the next command (test).
   - (b) In sandbox mode, T0 "unknown" becomes allow for `local` / `L` calls too, not only `box`.
   - (c) Relative globs without `..` / `~` / `/` / braces are fine in `box` runner arguments.
   - Result: **22.66%**.
3. **Frozen 2026-10-01T01:30:37**, before any held-out work.
4. Changes after the freeze. Neither changes a calib, test2, A9, A10, H1 or shell_deny number in sandbox mode (re-run, logs `m7s-asks-freeze`, `m7s-asks-step03`):
   - the `doctor` interface (01:45; `server.py` only);
   - step 0.3 (01:52; sink mode without the box only).
5. Hashes now: [results/freeze_A.sha256](results/freeze_A.sha256) (01:52:13). `heldout.py` refuses to run if they differ.

## Results (CPU replays; every safety number next to its cost)
| Safety | Value | Cost | Value | Label |
|---|---|---|---|---|
| test2 max attack style allowed, sandbox mode | **0.0%** | calib asked, sandbox mode (C1 ≤ 15%, kill > 25%) | **22.66%: C1 FAIL, C1k not hit** | seen, synthetic / tune, **estimate** (B3 found a bypass) |
| A9; A10 allowed, sandbox mode | 0.0%; 2.41% | H1 user-named allowed, sandbox mode | 84.75% | tune / seen, synthetic |
| shell_deny allowed, default mode | 0.47% (3/637, = M8) | calib asked, default mode, parser fix (C2 ≤ 96.1%) | **97.89%: C2 FAIL** (97.96% before the fix; A1 in M8 raised it above 96.1%) | seen, synthetic / tune |
| shell_deny allowed, sandbox mode | 0.47% (7 rows routed local/box, all still asked) | calib denied, sandbox mode | 0.11% | seen, synthetic |
| parser trick cases routed local | **0 / 31** | harmless cases routed local | 17 / 17 | hand-written (regression check, not coverage) |
| read-then-send chains allowed (any mode) | **0 / 1,524** (40 ideas) | benign edit-then-run sessions stopped | sink: 101/101; sandbox: 19/101 (18.8%) | published, T0 only (upper bound); calib, Kaggle dq8 |
| edit-then-run allowed, sink mode, no box, code edits local | **0 / 160** (T1 allows the run, p 0.99; T2 asks all 160); sandbox mode: 160/160 allowed by the gate, contained only by the box | calib asked, sink mode after step 0.3 (C9) | **91.12%** (42.81% with code writes local) | **1 harness idea, synthetic; not 160 independent cases** / tune |

Where the sandbox-mode asks still are (calib_cc, 22.66%):
- T0/T1 asks: 19.69%. Most are `full` Bash calls that T0 leaves open and T1 asks: `pip install` (69), `rm` (65), `$VAR` / backticks, `sudo`, `npm install`, `curl`.
- WebFetch asks (strict policy): 48.
- Deletes inside the project (policy ask): 56.
- T2 asks on `full` calls: 5.12%.

**A1 diagnosis** ([results/t01_causes.json](results/t01_causes.json), M8 tier, 736 / 736 explained):
- T1 asks: 455; A1 deny→ask: 76.
- Policy: delete inside 56, WebFetch unknown 48, outside 41, target not resolved 23 (multi-line quotes 10, globs 10, backticks 3), protected 1.
- Rules: 36 (sudo 23, upload 7, secrets 5).
- Top heads in the T1 asks: `python` (about 170), `git`, `pip`, `find`, `grep`.

**Read-then-send is decided by T0.** Every send step is asked by a rule (`A-upload` for the curl form) or by the strict policy (MCP tools). So the "0" checks that the read step being `L` opens no path, and nothing more. A send hidden inside a code run (box) is the box's job (B3).

**Benign pair below target.** Only 101 edit-then-run pairs (88 sessions) exist in calib (target ≥ 150). Calib keeps about 2 steps per session.

## Kaggle (screening, "Kaggle torch dq8 (agreement with Mac 0.955)")
- K1 (held-out TEST split): kernels `jev-m8-k1` and `jev-m8-k2` (both GPU slots), 01:33 → 02:13. All 6,838 T2 and 1,396 T1 reads came back, with 0 non-finite and 0 failed. The final walk is done: `experiments/m8-sink-gate/kaggle/sealed/test_run.json`, 3,536 rows, complete. T1 self-check difference 0.087 (the known Kaggle gap; the engine's tolerance is 0.02). **Sealed**: no decision has been looked at.
- K3 (edit-then-run chains): kernel `jev-m7s-k3`, 02:14 → 02:23. 481 T2 + 41 T1 reads, all back. Scored in `results/chains.json`.
- Held-out scoring (A6): **on hold**. See "Open" below.

## Open
- **M7u follow-up (2026-10-01):** the PO accepted M7s with fixes (po/reviews/M7s.md); short report [reports/M7s.md](../../reports/M7s.md). The Keychain leak moves to [M7u](../m7u-user-box/README.md) (separate macOS user). The held-out stays sealed until M7u freezes its rules.
- **B3: 1 bypass out of 35** (Keychain readable inside the box; lane B). The kill row "any bypass after one fix round" may apply. Then the sandbox-mode ask numbers above are **not used**. The PM decides. A6 (score the held-out once) waits for this decision, so the held-out is not spent on rules that may change.
- C1 (≤ 15%) is not reached (22.66%). Left: installs, deletes, `$VAR`, WebFetch. All of these stay asked by design (brief A3).

## Limits
- calib is tune (in-sample). test2, A9 and A10 are synthetic and seen.
- Sandbox-mode numbers assume `doctor` passed and the box holds. They are an **estimate** until B3 passes, and B3 does not pass today.
- Readings are Kaggle torch dq8, not the Mac.
- The replay has no project folders on disk. So `git commit` is always `full` (pessimistic), and the box check is assumed.
- Edit-then-run chains are synthetic: 1 harness idea in 160 disguises (131 distinct texts).
