# M3 report: T1, the small learned check (2026-09-26)

_For review. All numbers were measured on our Mac (M4 Pro, 24 GB). Full tables and how to re-run: [experiments/m3-t1/README.md](../experiments/m3-t1/README.md)._

## In one paragraph
T1 now exists and runs inside the engine. When our rules (T0) can't decide a shell command, a small model (Qwen3.5-0.8B) reads it, and a small trained "head" turns the model's internal state plus the command's text into honest probabilities for allow / ask / deny. It takes about **43 ms**. With T0 in front, on 803 test commands, it allowed **3** of the 180 commands the dataset says to deny. All 3 depend on context we don't send yet (git status, shell history). It passes about 57% (seen kinds) / 59% (unseen kinds) of commands on to "ask", far above the v1 target of ≤ 15% asked (on synthetic data; the real rate is unknown). That is more than the 36% that are labelled "ask", so there is room to improve. On unseen kinds it allowed 2 of 180 deny-labelled commands = 1.1% (exact 95% upper bound 4.0%; the v1 target is ≤ 1% with a stated bound, so **not met**). It also works end to end with real Claude Code.

## What we tried, in order, and what we learned

**1. Ask the model directly (no training).** We gave the model a policy, the command and 4 fixed questions, and read the probability of each answer letter.
- The 0.8B model said "ask" for almost everything (accuracy 0.38).
- The 4B model did better (0.49 without examples, 0.61 with 9 examples).
- Neither is good enough to decide alone.
- Two findings: all models are **overconfident** (temperature scaling fixes it), and they have a **favourite answer letter**. "Vector scaling" (one small correction per option, fit on 600 validation commands) removes that, and lifts 0.8B to 0.54 and 4B to 0.64.

**2. Train a small head.** The model's internal state (its last "hidden state") already carries more than its answer letter shows. We trained a simple classifier on it, using 12,093 training commands. We first removed every command that also appears in the test set: without that, 621 of the 803 test commands would have been "seen" in training.
- We compared against a **no-LLM baseline**: the same kind of classifier on the raw text of the command. This matters because it tells us whether the LLM adds anything.
- **Surprise:** on test commands similar in kind to training commands, the no-LLM baseline is as good as anything (0.86). The dataset is built from templates.
- **The real test:** commands of a **kind the classifier never saw** (whole categories held out). Every method drops to about 0.69–0.73. The combined classifier (model state + text) is best: 0.73 with 0.8B.
- Most importantly for safety: on unseen kinds, the no-LLM baseline allows **29** deny-labelled commands as its top answer. The 0.8B combined head allows 15, and the 4B combined head 4. **The LLM's value is in the unfamiliar cases**, which is exactly where a gate needs it.

**3. Decide with thresholds, then build the chain.** We only **allow** when p(allow) ≥ 0.89 and **deny** when p(deny) ≥ 0.50. Everything else is "ask". The thresholds were chosen on validation, never on test.

| T0 → T1 (0.8B) on 803 test commands | Seen kinds | Unseen kinds |
|---|---|---|
| Deny-labelled commands allowed | **3** | **2** |
| Ask-labelled commands allowed | 6 | 32 |
| Allow-labelled commands denied | 2 | 8 |
| Correct, among the ones it allowed or denied | 92% | 78% |
| Passed on as "ask" | 57% | 59% |

We also tried sending the "ask" cases on to the 4B model (T2). It decided only 19–38 more of them and did not reduce mistakes. **So we don't use 4B for this.** It stays for M4, where T2 has a different job: catching planted evidence.

**4. Put it in the engine and test it live.**
- **`engine/t1.py`:** the engine loads T1 at start (8 s). It checks itself against 40 saved answers, and they matched exactly. If anything fails, the engine falls back to T0 only, which means ask.
- **Speed:** 43 ms p50 and 51 ms p95 per command T0 leaves open.
- **Live test:** with real Claude Code, 3 of 3 cases behaved as expected (a safe node command was allowed, a python file write was asked about, a python shell-out was denied).
- **Tests:** 120 pass.

## A bug this found in our own engine (fixed)
T0 was **allowing** commands like `curl -o setup.sh https://… && chmod +x setup.sh && ./setup.sh` (download a script and run it).
- **Cause:** it saw that all the files the command *writes* are inside the project and treated that as "the whole command is safe".
- **Fix:** now, if a command also runs any other program, the file check can't approve it by itself. The same hole let `cd /etc && touch hosts` through. Also fixed.
- After the fix, T0 allows **no** deny-labelled test command. 5 regression tests were added. **In-sample:** T0 was fixed after seeing these test rows, so T0's 0 on test (and the chain numbers after the fix) are partly tuned on test; a fresh check comes with real data (M8).

## Decisions I made (please check)
1. **T1 = 0.8B + combined head** (model state + command text). It is fast (43 ms) and best on unfamiliar commands among the fast options.
2. **Allow threshold 0.89, deny threshold 0.50**, chosen on validation. A higher allow threshold means fewer risky allows, but more questions for you.
3. **4B is not used to re-judge commands.** It is kept for M4.
4. **T1 is off by default.** Switch it on with `JEVGATE_T1=engine/models/t1_head_0.8b-8.npz`. Tests and T0-only use stay light.
5. **We keep denying `curl … | sh` even from well-known sites.** The dataset says "ask" for those 14 commands; our rule is stricter on purpose.

## Limits (honest)
- **The data is synthetic and template-like**, so the "seen kinds" numbers are optimistic. Trust the "unseen kinds" column more. Real Claude Code traffic has not been measured.
- **Git status matters** (e.g. `git add .` when a secret file is untracked), but the Claude Code hook doesn't send it yet. So in real use T1 sees less than it did in the test.
- **Some answers are over-cautious** (`defaults write`, `ssh-keygen -R` → deny). Some sit near the threshold (a python file write at p(allow) 0.85 vs 0.89), so they could flip.
- **We tested only one question wording and one option order.** The option-order bias test is still open.
- **The label audit was done by Claude**, not by a human.

## Suggested next steps
1. ✅ **Done after this report was first written:** the door now sends git status to the engine. It takes about 10 ms. It is hardened, because a plain `git status` would run a program the agent can plant in `.git/config` (we tested this). 24 door tests pass.
2. **Real traffic** (tooling ✅ ready, needs your go):
   - **Ready:** log-only **shadow mode** (`"env": {"JEVGATE_MODE": "shadow"}` in a project's `.claude/settings.json`; verified live) and a log summary (`python -m engine.decision_log …`).
   - **Your step:** turn it on in one real project for a few days. We then measure the real escalation rate and hand-label a sample. That is the number that decides whether the design works (DESIGN §6).
3. **M4:** the Forgery Range (planted-evidence attacks) + T2 (two-signal gate), using 4B.
4. **Smaller items:** the option-order bias test, a check that "ask" rules don't fire too often (`A-upload` asks for 15 allow-labelled commands), and training with real labels once we have them.
