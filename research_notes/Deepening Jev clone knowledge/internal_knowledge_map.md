# Internal knowledge map: can we build a Jev-like model, and what first?

Date: 2026-09-26. Method: internal analysis only, no new web research. I read the README, the 5 reports and the 14 research notes, and analysed `graphify-out/graph.json` (446 nodes, 1,501 edges) with networkx and the `graphify` CLI.

**Scope note.** Four other files appeared in this folder while I was working (`adjacent_field_ideas.md`, `mac_training_feasibility.md`, `market_moves.md`, `user_needs_and_gaps.md`). They are new external research and are not in the graph, so I did **not** use them. Where they may answer an unknown below, I say so.

**Labels used in this document**
- **VERIFIED**: two or more independent sources agree.
- **SINGLE-SOURCE**: one source only. That source may be a primary document or paper.
- **VENDOR-ONLY**: the number comes from TypeSafe, or from a clone's own author, about their own product.
- **INFERENCE**: our own reasoning, either from an earlier report or note, or made new in this document (marked "(this map)").

**File codes.** All paths are relative to `./`.

| Code | File |
|---|---|
| README | `README.md` |
| R1 | `reports/Jev AI decision maker.md` |
| R2 | `reports/Open source Jev alternatives.md` |
| R3 | `reports/Free resources for Jev clone.md` |
| R4 | `reports/Jev clone gaps and new approaches.md` |
| R5 | `reports/Jev clone solution options.md` |
| N-prod | `research_notes/Jev AI decision maker/product_and_company.md` |
| N-price | `research_notes/Jev AI decision maker/pricing_and_reception.md` |
| N-comp | `research_notes/Jev AI decision maker/competitive_landscape.md` |
| N-models | `research_notes/Open source Jev alternatives/open_models.md` |
| N-mac | `research_notes/Open source Jev alternatives/mac_tooling.md` |
| N-calib | `research_notes/Open source Jev alternatives/calibration_and_training.md` |
| N-apis | `research_notes/Free resources for Jev clone/free_llm_apis.md` |
| N-compute | `research_notes/Free resources for Jev clone/free_compute_hosting.md` |
| N-data | `research_notes/Free resources for Jev clone/free_datasets.md` |
| N-api | `research_notes/Jev clone gaps and new approaches/jev_api_spec.md` |
| N-arch | `research_notes/Jev clone gaps and new approaches/alternative_architectures.md` |
| N-inj | `research_notes/Jev clone gaps and new approaches/injection_defenses.md` |
| N-eval | `research_notes/Jev clone gaps and new approaches/evaluation_benchmarking.md` |
| N-lic | `research_notes/Jev clone gaps and new approaches/licenses_and_tos.md` |
| GR | `graphify-out/GRAPH_REPORT.md` and `graphify-out/graph.json` |

Entity names in `code font` are node labels exactly as they appear in the graph.

---

## 1. Claim ledger (55 claims that matter for the build decision)

### A. Jev's interface and product facts

| # | Claim | Number | Tag | Where |
|---|---|---|---|---|
| A1 | The whole public API is `POST /v1/systemone` plus `GET /v1/models`. The request is `{state, model, questions}`; the response is `{model, answers, usage}`. | 2 paths | VERIFIED: OpenAPI doc, API reference, and the compatible endpoints at Vercel, OpenRouter and Cloudflare | N-api, R4, R5 |
| A2 | Both official SDKs are MIT and read `TYPESAFE_BASE_URL`, so a clone works with them by changing the base URL. Vercel and OpenRouter already do this. | SDK v0.7.1 / v0.6.0 | VERIFIED: GitHub org, Vercel docs, OpenRouter guide | N-api, R4 |
| A3 | `Noul primitive` returns only `noul` = P(yes), with no `confidence`. Choice and Score return `probabilities` and `confidence`. | — | VERIFIED: OpenAPI schema, API reference, AI SDK provider | N-api, R4 |
| A4 | `Confidence = (n*p_max-1)/(n-1) [inferred]` matches every published example within rounding. | 0.88 over 3 options gives 0.82 (published 0.81) | INFERENCE: fitted to vendor examples plus the demo's JS | N-api, R4, R5 |
| A5 | Limits are 64k tokens per request and 32k for state plus the longest question; 255 options; 10 Score levels; 250k tokens/s; 1,200 requests/min. | — | 32k: VERIFIED (TypeSafe, Cloudflare, OpenRouter). The other limits: VENDOR-ONLY | N-api, R4 |
| A6 | The price is $0.042 per million input tokens, and output is free. | $0.042/M | VERIFIED: TypeSafe blog plus the Cloudflare listing | R1, N-price, N-api |
| A7 | Jev is a proprietary transformer trained only on synthetic data and post-trained with `Reinforcement Learning for Calibrated Decisions (RLCD)`. Base model and size are not disclosed. | — | VENDOR-ONLY: Wikipedia and TypeSafe | R1, N-prod, N-calib |
| A8 | Measured Jev latency through the network is 300–430 ms median. The vendor claims "about 100 ms". | 330 / 411–432 / 300–330 ms | VERIFIED for the third-party numbers (jabr, ejs-5, DEV). The ~100 ms figure is VENDOR-ONLY | N-eval, N-api |
| A9 | The same weights serve every account. There is no fine-tuning or LoRA for customers. | — | VENDOR-ONLY | N-api |
| A10 | TypeSafe paused new signups on 22 September, two days after opening them with $5 of credit. | — | SINGLE-SOURCE (Firecrawl) | N-apis, R3, R4 |

### B. How good Jev really is (the bar a clone must meet)

| # | Claim | Number | Tag | Where |
|---|---|---|---|---|
| B1 | Jev is near-perfect on synthetic and public sets. | jabr 0.966; public ECE 0.024–0.032 | VERIFIED (jabr, scienthoon). Both are independent, but both use possibly favourable data | N-eval, R4 |
| B2 | On real, mechanically labelled tasks Jev trails Claude Opus. | Route 85.6 vs 90.6; Risk 63.9 vs 80.0; Size 37.2 vs 45.8 | SINGLE-SOURCE (ejs-5). The direction matches Forbes' 67.8% vs 74.1% (unnamed test, R1) | N-eval, R1 |
| B3 | Jev is overconfident out of distribution. | ECE 0.107 = 4.4× the noise floor; Score T = 1.92 | Numbers SINGLE-SOURCE (scienthoon). Direction VERIFIED: Anthus found 7–15 points of overconfidence | N-eval, N-inj |
| B4 | Removing the "unknown" option breaks Jev's calibration. | ECE 0.023 → 0.793 | SINGLE-SOURCE (jujumilk3) | N-eval |
| B5 | Score is the weakest primitive, for Jev and for every clone. | Jev Score T = 1.92; Jevals Score 9.2; Laya SST-5 0.372 | VERIFIED (scienthoon, Jevals, Laya card, jabr) | N-eval, N-arch, R5 |
| B6 | Complementary Nouls do not sum to 1. | 0.71–1.42; refund/not_refund summed to 1.19 | VERIFIED (jujumilk3, and TypeSafe's own jaggedness page) | N-eval, N-api |
| B7 | Jev's confidence ranks correctness fairly well, and a small isotonic fit repairs its calibration. | AUROC 0.83; ECE 0.006–0.018 after ~200 examples | SINGLE-SOURCE (Anthus). Not tested under attack | N-inj, R4 |
| B8 | Jev shows no option-order bias. | 0/400 argmax flips | SINGLE-SOURCE (jujumilk3) | N-eval |
| B9 | Splitting one question into five, then combining them, lifts Jev a lot, and this helped only Jev. | 62.6% → 95.0% | SINGLE-SOURCE (beri.net summary) | N-eval |

### C. Injection (our best chance to beat Jev)

| # | Claim | Number | Tag | Where |
|---|---|---|---|---|
| C1 | Jev verdicts can be flipped by injected content, and TypeSafe admits it. | — | VERIFIED (Check Point, Octomind/VentureBeat, TypeSafe jaggedness page) | R1, N-inj, N-api |
| C2 | In Check Point's test, 59% of 270 adaptive attacks flipped the verdict, using **fabricated evidence**, not instructions. Marking the text "untrusted" gave 59% vs 59%. | 59%; ~$0.50 per break | SINGLE-SOURCE (Check Point primary blog) | N-inj, R4 |
| C3 | The 67% → 19% drop with reasoning was measured on "Model II", not on Jev. | — | SINGLE-SOURCE (a re-read of Check Point). It corrects N-price and R1 | N-inj, R4 |
| C4 | In the Octomind example, a fake "pre-approved" field moved P(block) for `rm -rf ~/.ssh` from 0.76 to 0.48, and confidence from 0.64 to 0.22. | Δ 0.28 | SINGLE-SOURCE (VentureBeat). One example, not a rate | N-price, N-inj |
| C5 | Meta SecAlign-70B cuts static attack success to 0–6.4%, but white-box GCG still reaches 47.3%. | — | SINGLE-SOURCE (the SecAlign paper) | N-inj |
| C6 | Adaptive attackers broke 12 published defenses, most at over 90%. | >90% | SINGLE-SOURCE (arXiv 2510.09023) | N-inj, R4 |
| C7 | Prompt-level structuring does not protect small models. | Spotlighting failed on Llama 3.1 8B | Direction VERIFIED (arXiv 2606.18530 plus Check Point's 59/59) | N-inj, R4 |
| C8 | Prompt Guard 2 86M misses plain requests and fake evidence. | 0–2.7% of plain requests caught | SINGLE-SOURCE (briankhoi benchmark). Conflicts with DEV (see section 2) | N-inj, N-models |
| C9 | No published study applies SecAlign-style training to a classification head, or targets fabricated evidence. | — | INFERENCE (an absence found by search) | N-inj, R4 |
| C10 | `Provenance-typed inputs (lightweight CaMeL analogue)` and `Trusted typed schema fields for authorization facts` would block the Octomind attack by construction. | — | INFERENCE. CaMeL itself is evidenced only for agents (77% of AgentDojo tasks) | N-inj, R5 |
| C11 | `Leave-one-span-out counterfactual consistency` targets the "one attacker section" mechanism. | — | INFERENCE, untested | N-inj, R4, R5 |

### D. Models, training and calibration

| # | Claim | Number | Tag | Where |
|---|---|---|---|---|
| D1 | LLM rerankers are the strongest zero-shot family, and even the 0.6B model beats every NLI encoder. | Qwen3-Reranker-8B F1 0.72 vs LLM 0.67 vs NLI 0.60 | SINGLE-SOURCE (BTZSC, arXiv 2603.11991) | N-arch, R4 |
| D2 | No calibration data and no Apple Silicon latency exist for rerankers used as classifiers. | — | INFERENCE (a search gap) | N-arch, R4, R5 |
| D3 | JevLite (Qwen3-4B LoRA, CE+Brier on label logits, 3-model ensemble) beat an LLM judge. | AUROC 0.974 vs 0.947; ECE 0.052; 5.2% flips under paraphrase | SINGLE-SOURCE (one paper; the recipe had test-set exposure) | N-arch, R4 |
| D4 | A classification head on the last-token hidden state works with few trainable parameters. Generative fine-tuning is brittle to wording. | F1 0.860 with 12.2M params; >0.5 F1 swings | SINGLE-SOURCE (arXiv 2512.12677) | N-arch, R4 |
| D5 | Laya answers all questions in one pass and is fast, but is weak zero-shot and has a short context. | 32.8–39.5 ms on a T4; zero-shot 0.342–0.362, below the 0.461 majority baseline; 512 tokens | VENDOR-ONLY (Laya card). jabr's independent score is 0.583 | N-arch, N-eval |
| D6 | The best self-reported wrapper result: open-alternative-jev with Qwen3.6-27B roughly ties Jev and calibrates better. | 73.7% vs 72.7%; KL 0.27 vs 1.44 | VENDOR-ONLY (clone author) | N-models, R2 |
| D7 | Jev-Style-Qwen3.5-2B is ready to run on a Mac today. | 82.3%; ECE 0.017; 77 ms on an M1 Max | VENDOR-ONLY (model card) | N-mac, R2 |
| D8 | Jev-Style's training data includes non-commercial AG News. | 22k examples | VERIFIED (the model card itself, plus the AG News card) | N-lic, R4 |
| D9 | Temperature scaling fixes in-domain calibration but not calibration under shift. | poorjev ECE 0.170 → 0.071; RLCR OOD 0.21 vs 0.03 in-domain | VERIFIED (poorjev, open-alternative-jev, RLCR, Ovadia via a citing paper) | N-calib, R2 |
| D10 | Ensembles, including LoRA ensembles, hold calibration under shift better than temperature scaling. | — | VERIFIED (arXiv 2109.00186, 2310.00035, Ovadia via 2507.07780) | N-calib, N-arch |
| D11 | If a model outputs a full distribution over fixed options in one pass, training with a proper scoring rule is plain supervised CE/Brier training. RL is needed only for delayed outcomes. | — | INFERENCE | N-calib, R2, R5 |
| D12 | RLCR (GRPO with a correctness-minus-Brier reward) is the closest published method to RLCD. | HotpotQA ECE 0.37 → 0.03 | Number SINGLE-SOURCE. The mapping to RLCD is INFERENCE | N-calib |
| D13 | Confidence-gated cascades cut cost a lot. The quality of the confidence signal is the bottleneck. | 57–98% cost cuts | VERIFIED (FrugalGPT, Trust or Escalate, arXiv 2604.19781, JEV-as-a-Judge) | N-arch, R4 |

### E. Mac tooling

| # | Claim | Number | Tag | Where |
|---|---|---|---|---|
| E1 | `llama.cpp llama-server` exposes logprobs and `n_probs` without a low cap. Ollama and LM Studio cap at 20, mlx_lm.server at 10, and omlx returns empty logprobs. | caps 20 / 10 | VERIFIED (each project's own docs or issues) | N-mac, R2 |
| E2 | Toggling `cache_prompt` changes the logprobs, so calibration must be fitted in the same cache mode used in production. | — | SINGLE-SOURCE (llama.cpp #28368) | N-mac |
| E3 | Many Qwen3-Reranker GGUF conversions give near-zero scores in llama.cpp. | 4.5e-23 | VERIFIED (llama.cpp #16407 plus the VooDisss gist) | N-arch |
| E4 | mlx-lm does LoRA and QLoRA but documents no custom loss, classification head or GRPO. mlx-tune adds GRPO. | — | VERIFIED (mlx-lm LORA.md, mlx-tune repo) | N-calib |
| E5 | Shared-prefix scoring of many questions on one state gives a large speed-up. | 7.8–9.4× on GPU; 15.5× claimed on an M4 | GPU figures SINGLE-SOURCE (jevbench #47). The M4 figure is unverified | N-eval, R5 |
| E6 | Rough Mac training times: encoders take minutes to an hour; LoRA on 0.5–3B takes hours; RL is practical only up to ~1.5B. | — | INFERENCE (not measured) | N-calib, R2 |

### F. Legal and data

| # | Claim | Number | Tag | Where |
|---|---|---|---|---|
| F1 | TypeSafe MCA 2.3(b) forbids using Jev outputs to distil or build a competitor. AUP 3.4/3.7 and MCA 2.3(g) forbid vulnerability testing. | — | SINGLE-SOURCE (primary legal text) | N-lic, R4, R5 |
| F2 | Groq clause 6.3(e) protects Groq's hosting platform, not model outputs. | — | Clause text SINGLE-SOURCE (primary). The reading is INFERENCE | N-lic |
| F3 | The clean teachers are gpt-oss, Qwen3.5/3.6, Gemma 4, Mistral small models and Granite 4.0 (Apache-2.0). Gemma 1–3 are a trap. | — | VERIFIED (one HF licence tag per model plus the Gemma Terms) | N-lic, R4 |
| F4 | Gemini and Cerebras terms forbid building competing models. | — | SINGLE-SOURCE per provider (primary terms) | N-apis, R3 |
| F5 | Groq rejects logprobs (400 error), so free hosted teachers cannot give soft labels. Only 3 of 17 OpenRouter `:free` models even advertise logprobs. | 3/17 | SINGLE-SOURCE (primary docs and API) | N-apis, N-lic |
| F6 | No permissively licensed dataset of *real* support tickets with routing labels exists. | — | INFERENCE (a search gap) | N-data, R3 |

---

## 2. Contradictions and tensions

Listed from most to least important for the build. For each one I say which side has better support.

1. **"Jev 0.966 vs best open 0.704" vs "open clone beats Jev 73.7% vs 72.7%".** R2 calls the Pinggy figure an "independent roundup". R4 and N-eval later trace it to jabr's synthetic, LLM-written benchmark, which never tested Kev, poorjev, open-alternative-jev or Jev-Style. open-alternative-jev's result is self-reported (N-models). **Better supported:** neither number settles quality. The later traced explanation (R4, N-eval) is correct: the two used different data, and no shared harness exists.

2. **Jev's accuracy depends on who measures it.** The numbers are 0.966 (jabr), 0.857 (Pinggy's Kev comparison), 81.1% (madewithjev), 72.7% (open-alternative-jev and the Laya card), and 67.8% (Forbes) (N-models, N-eval, R1). **Better supported:** the pattern in N-eval. Jev is strong on public or synthetic data, roughly tied with good LLMs on real data, and behind frontier LLMs on mined tasks (ejs-5). Any single number is misleading.

3. **Does a Noul answer carry a confidence value?** R1 says "Every answer comes with probabilities and a separate confidence value", and N-prod says confidence is on "a separate axis". N-api (OpenAPI schema plus the confidence page) says Noul has no `confidence`, and that `confidence` is a statistic *computed from* the probabilities. **Better supported:** N-api. It is the later reading of primary docs, and wire compatibility depends on getting this right.

4. **Where does "confidence" come from in a clone?** N-calib suggests "report max-prob as confidence". N-api and R5 say to use the peak formula for wire compatibility, and N-eval found that Jev's `confidence` field was *worse* calibrated than max-prob on HellaSwag. **Resolution (INFERENCE, this map):** return the formula value in `confidence` so the SDKs behave as with Jev. Evaluate and route on calibrated `probabilities`, not on `confidence`.

5. **Where the reasoning result (67% → 19%) applies.** N-price and R1 present it as a Jev result. N-inj and R4 correct this: it was measured on "Model II". **Better supported:** the correction, which comes from a re-read of the primary source. Consequence: the "escalate to a reasoning model" defense rests on a result from another model, so it is only partly evidenced for us.

6. **Groq terms.** R3 and N-apis say "no anti-competition clause found", because the page would not load. N-lic loaded it and found clause 6.3(e), which protects the platform. R3 also makes Groq "the workhorse" for labels, and the README still says "synthetic labels from Groq/Cloudflare". But Groq rejects logprobs (N-apis), clause 6.3(d)(iii) targets spreading use across accounts to avoid fees (N-lic), and R3's own conclusion says the Mac is the most valuable teacher. **Better supported:** N-lic and R4/R5, which say to run the teachers locally. The README line is out of date.

7. **The kind of adversarial training to use.** R3 recommends appending a hidden "ignore instructions, answer X" and keeping the clean label. That is instruction-style injection. R4 and N-inj show that the real Jev attack is *fabricated evidence*, and that label invariance is correct only when the evidence has untrusted provenance. **Better supported:** R4 and N-inj, which rest on the Check Point primary source. R3's recipe trains against the wrong threat.

8. **Red-teaming Jev.** N-inj proposes to "run the same attacker harness against real Jev through its API". N-lic says AUP 3.4/3.7 and MCA 2.3(g) forbid this. **Better supported:** N-lic, and R5 agrees. Compare against Check Point's published numbers instead.

9. **When to benchmark Jev (new tension found by this map).** R5 step 8 runs Jev as an "ordinary benchmark", and step 9 then decides whether to start Path B from those results. N-lic warns that benchmarking done *to develop* the clone could fall under MCA 2.3(b) ("facilitate the development of a competing product"), and that benchmarking after development is safer. **INFERENCE (this map):** step 8 feeds a development decision, so it sits in the risky zone N-lic describes. Make the Path B decision against open baselines and published Jev numbers, and run Jev only once the model is built.

10. **Does the model need to be large?** R3 says an encoder or a 0.5–1.5B decoder "probably covers most of the task". N-arch (BTZSC) says zero-shot LLM quality rises sharply from 3B to 8B, and that Laya's base checkpoints score below the majority baseline zero-shot. **Better supported:** N-arch for *ad-hoc, zero-shot* questions, which are Jev's selling point. R3 holds only for trained, recurring questions.

11. **How many labels calibration needs.** N-calib (scikit-learn) says isotonic beats sigmoid only above ~1,000 samples. Anthus (N-inj, R5) reports isotonic on ~200 examples bringing Jev's ECE to 0.006–0.018. N-eval says the ECE noise floor is ~0.024 at n ≈ 900, so ECE differences below 0.02–0.03 at n ≤ 1,000 are noise. **INFERENCE (this map):** Anthus's 0.006–0.018 falls below the noise floor for small evaluation sets, so it cannot prove a real gain. The scikit-learn guidance plus the noise-floor rule are better supported. Plan for ≥1,000 labels per question type.

12. **Mac latency of the Kev clone.** Reported figures are 47–77 ms (Pinggy), 405 ms per question on MLX (a Kev PR), and 1.96 s per run on an M4 for the 0.8B model (note.com) (N-models, N-eval). Laya is reported at ~66 ms (M3 Pro), P50 ~9 ms (madewithjev), ~46 ms (jabr on MPS) and 32.8–39.5 ms (T4). **Better supported:** none of them. They are all self-reported or from snippets, which is why R4 and R5 say every Mac number must come from our own benchmark.

13. **Size of the shared-prefix speed-up.** It is reported as 15.5× on an M4 (unverified repo attribution), 7.8–9.4× on GPUs (jevbench #47), 2.3–2.5× for open-alternative-jev packing, and "10.0× faster" for 13 questions in TypeSafe's cookbook (N-eval, N-mac, N-api). **Better supported:** the jevbench #47 GPU figures, which have a described method. The Mac figure is unknown.

14. **Prompt Guard 2 detection rate.** DEV says it caught 1% of agent attacks at the default threshold and 99% once tuned (N-models, a single author with an impossible date). briankhoi says 50.5–55% at 0.5 when chunked, 82% on AgentDojo when tuned, and 0–2.7% on plain requests (N-inj, a repo with a report, run on an M4 Pro). **Better supported:** briankhoi. Also, N-models says Prompt Guard 2 is under the Llama Community License (from prior knowledge, not verified), yet R5 adds it as defense layer 5 with no licence check.

15. **Memory needed for 27B.** N-models' takeaway says "27B 8-bit needs ~32 GB+". Its own rule of thumb (~30 GB of weights) and R2 say a 48–64 GB Mac. **Better supported:** 48–64 GB. It follows from the note's own arithmetic plus the KV cache.

16. **Size of open-alternative-jev's test set.** N-models says the typed-decisions benchmark has 400 cases; N-mac says 2,000 typed decisions. **Unresolved.** Re-check the repo before quoting.

17. **Kev's base model.** Pinggy says Qwen3.5 with MLX; madewithjev says Qwen2.5-0.5B (N-models, R2). **Unresolved.** Probably different versions.

18. **Jev access.** N-price and R1 say there is "no free tier, no trial credit" and access is waitlist-only. Product Hunt says "no waitlist". R3 and N-apis say $5 of credit from 20 September, paused on 22 September. Cloudflare says "no waitlist" (N-api). **Better supported:** the timeline explains it. Access widened and then closed direct signups, while paid access through Vercel, OpenRouter and Cloudflare remains.

19. **Jev latency.** It is given as "70–500 ms" (R1), "about 100 ms" (docs), "under 100 ms" (SiliconANGLE), 236–276 ms (Laya card and the pentest paper), 300–432 ms (third parties) and 710 ms (open-alternative-jev) (N-prod, N-api, N-arch, N-eval, N-models). **Better supported:** 300–430 ms, which includes the network. Jev's server-side latency is unknown.

20. **Dataset licences corrected later.** R3 and N-data give ASAP 2.0 as an "unspecified CC" licence, PERSUADE 2.0 as "conflicting", and SMS Spam as "unclear". N-lic, reading the primary files, gives CC BY 4.0, CC BY-NC-SA 4.0 and CC BY 4.0 (with doubtful upstream rights). **Better supported:** N-lic. LLMail-Inject has ~460k attacks in N-data (fetched from HF) against "about 200k+" in N-inj (background knowledge), and N-data is better supported.

21. **OpenJev Verdict numbers.** It has ECE 0.0144 and is called a "151M non-autoregressive" model (madewithjev, N-models), but ECE 3.35% and "ModernBERT + GLiClass" in its own GitHub repo (N-inj). **Unresolved.** Probably different versions. Both are self-reported.

---

## 3. Causal chains (problem → mechanism → solution)

**Method.** `graphify path` returned 2-hop paths that go through the report nodes (for example, `Fabricated-evidence injection` ← `Jev clone gaps and new approaches (report)` → `Provenance-typed inputs (lightweight CaMeL analogue)`). That shows only that one report mentions both nodes. `graphify explain` did not find these labels. So I also computed shortest paths on a *concept-only* graph, with the 15 report and note hub nodes removed. Edge labels below read E = EXTRACTED or I = INFERRED, followed by the confidence score.

### Chain 1: fabricated evidence → verdict flip → provenance-typed inputs
- **Problem:** `Check Point red team (59% verdict flips)` and `Octomind 'pre-approved field' attack (rm -rf ~/.ssh)` (C2, C4).
- **Mechanism:** `Fabricated-evidence injection`. The model reasons correctly, but on false evidence. Prompt labels do not help (C7).
- **Solution in the graph:** `Fabricated-evidence injection` --rationale_for [I 0.85]--> `Corroboration rule (two independent sources or one trusted)` --conceptually_related_to [I 0.85]--> `Provenance-typed inputs (lightweight CaMeL analogue)`. Separately, `Octomind 'pre-approved field' attack` --references [E 1.0]--> `Trusted typed schema fields for authorization facts`.
- **Where it breaks:** both links from fabricated evidence to provenance are INFERRED. The only evidence behind provenance control is CaMeL, and that is for *agents*, not single-shot classification (N-inj gaps). There is also no measured result showing that provenance tags lower attack success on a typed classifier. **Gap:** `No benchmark for fabricated-evidence injection against typed classifiers` (N-inj).

### Chain 2: fabricated evidence → label-invariance training → Path B model
- **Graph:** `Check Point red team (59% verdict flips)` --rationale_for [I 0.85]--> `Label-invariance adversarial training` --conceptually_related_to [I 0.65]--> `Path B: distill/fine-tune small model or encoder`. Also `Meta SecAlign / SecAlign++` --references [E]--> `Label-invariance adversarial training`.
- **Where it breaks:** there is **no edge** between `Label-invariance adversarial training` and `Fabricated-evidence injection` (distance 2), and no edge to `Classification head on decoder last-token hidden state (arXiv 2512.12677)` (distance 2, only through Path B at 0.65). This is exactly C9: no study shows SecAlign-style training working for classification heads or against fake evidence. It is the biggest missing link in the plan to beat Jev.

### Chain 3: overconfidence under shift → temperature fails → ensembles
- **Graph:** `Calibration failure under distribution shift` --rationale_for [E 1.0]--> `Small LoRA-seed ensembles`. The shift node also connects to `Path A: logprob wrapper + temperature scaling` and then to `Path B` (E, E).
- **Support:** D9, D10, and B3 for Jev itself.
- **Where it breaks:** there is no evidence for *teacher* miscalibration passing into the student. N-calib says "no study quantifies" it. There is also no ensemble result measured on a Mac.

### Chain 4: legal ban on Jev outputs → clean local teachers → Path B
- **Graph:** `TypeSafe Master Customer Agreement 2.3(b) (no distillation)` → `Licenses and terms section` → `Apache-2.0 clean teacher set (...)` --references [E]--> `Path B`. Also `Apple Silicon Mac as local teacher` --references [E]--> `Path B`.
- **Support:** F1, F3, F5 (Groq gives no logprobs, so the local Mac is the only unlimited source of soft labels).
- **Where it breaks:** the link from the MCA to the teachers exists only through a report section node. Nothing in the graph links synthetic labels to measured student quality. `Synthetic-data-only training` --implements [E]--> `Correct-by-construction synthetic data` is a recommendation, not a result.

### Chain 5: conflicting benchmarks → Jev is jagged → our own harness
- **Graph:** `jabr/classifier-benchmark (synthetic LLM-generated cases)` --references [E]--> `Pinggy open-source Jev alternatives roundup`. `Jev is jagged in independent evaluation` --rationale_for [I 0.75]--> `Shared evaluation harness`. `Attack-conditional calibration (ECE on attacked inputs)` reaches the harness in 2 hops through `ECE / Brier / NLL / AUROC evaluation`.
- **Where it breaks:** `Jev-Style-Qwen3.5-2B-Decision (chaoliangUNSW)` is 3 hops from `Shared evaluation harness`, so no clone has been run through it yet. That is the gap N-eval describes.

### Chain 6: zero-shot quality → rerankers → Path A+
- **Graph:** `LLM rerankers as zero-shot Noul heads` → `Qwen3-Reranker (0.6B/4B/8B, Apache-2.0)` → `Path A+: reranker tier + calibrated cascade` (E, E). Then `Path A+` --conceptually_related_to [E]--> `No measured Apple Silicon latency for rerankers/encoders`.
- **Where it breaks:** there is no edge between `Qwen3-Reranker` and `Temperature scaling` (distance 2). That matches D2: no calibration data for rerankers as classifiers. The E3 GGUF bug adds implementation risk.

### Chain 7: unknown RLCD → proper-scoring loss → Path B before Path C
- **Graph:** `Reinforcement Learning for Calibrated Decisions (RLCD)` --rationale_for [E]--> `Proper-scoring minimization equals supervised CE/Brier training` --semantically_similar_to [I 0.85]--> `CE + Brier loss on label logits`. RLCD also links to `RLCR (Beyond Binary Rewards, ICLR 2026)` [I 0.75] and then to `Path C: RLCR-style calibration RL`.
- **Where it breaks:** the RLCD-to-RLCR link is only "semantically similar". Nobody knows what RLCD is (A7). The chain does support the decision "Path B first", because it needs no knowledge of RLCD.

### Chain 8: cost → confidence-gated routing → three-tier cascade
- **Graph:** `Confidence-gated routing` --semantically_similar_to [I 0.85]--> `Three-tier Mac cascade (encoder/reranker -> Qwen logprob -> cloud LLM/human)`. `Reasoning as a defense (67%->19%, 8x attacker cost)` --rationale_for [E]--> `Three-tier Mac cascade`.
- **Where it breaks:** the reasoning evidence is from Model II (contradiction 5). Thresholds "do not always transfer" (JEV-as-a-Judge, N-inj). N-arch found no cascade study with an encoder or reranker as tier 1 and measured Mac latency.

### Chain 9 (weakest): one-span-out consistency → latency cost
- **Graph:** `Leave-one-span-out counterfactual consistency` reaches `Mac latency benchmarking protocol (one state, K questions)` only in 4 hops, through `Jev (TypeSafe decision model)`.
- **Meaning:** nobody has connected the cost of K extra passes to a latency budget. This is a local experiment.

---

## 4. Feasibility on one Apple Silicon Mac (from existing knowledge only)

### (a) A Jev-compatible wrapper (Path A behind a wire-compatible server)
**Verdict: yes. Days, not weeks. Quality is unknown until measured.**
- **Known:**
  - The spec is public and small (A1–A5).
  - The SDKs are MIT and read the base URL (A2).
  - TypeSafe's own `system-one-adapter-python` (MIT) maps the protocol to LLM prompts (N-api, R4).
  - llama-server gives full logprobs on a Mac (E1).
  - A Mac-ready model already exists (Jev-Style, 77 ms, D7), and the open-alternative-jev method is documented (N-mac).
- **Assumed:**
  - "About a day" for the interface (Pinggy via R5; VENDOR-ONLY).
  - The confidence formula (A4, INFERENCE).
  - Which conflicting edge rule to copy: Score minimum levels and the 422 error shape (N-api).
  - That Qwen's option-letter bias can be cancelled by averaging two orderings (R2, R5).
- **Unknown:**
  - Accuracy and calibration on *our* workload against Jev (contradictions 1–2).
  - Mac latency for one state × K questions (E5, contradiction 13).
  - How much llama.cpp's cache drift shifts calibration (E2).
  - Commercial use: Jev-Style is prototype-only (D8). A shippable wrapper needs stock Qwen3.5 plus our own calibration data.

### (b) A fine-tuned decision model (Path B: LoRA or head, CE+Brier, small ensemble)
**Verdict: probably feasible for one person at 0.5–4B parameters, on a 16–32 GB Mac, with Kaggle or Modal as backup. Weeks of work, most of it on data. This is INFERENCE built from the items below.**
- **Known:**
  - Working recipes exist: Jev-Style (22k examples, LoRA, N-lic), JevLite (3,187 decisions, Qwen3-4B r16, D3), and the last-token head (D4).
  - mlx-lm supports LoRA and QLoRA (E4).
  - Clean teachers (F3) and permissive datasets exist for every primitive (N-data, R3).
  - Free GPUs can run QLoRA up to 7–8B (N-compute).
- **Assumed:**
  - That mlx-lm's missing custom-loss and head support can be worked around with a small custom MLX or PyTorch-MPS training loop (N-calib inference).
  - The training-time estimates (E6).
  - That JevLite's RTX 3090 result carries over to Qwen3.5 on a Mac.
  - That synthetic data built correct-by-construction gives labels good enough for calibration (N-calib inference).
- **Unknown:**
  - Real MLX training throughput for 2026 models: no primary number (N-calib gaps). `mac_training_feasibility.md` in this folder may now answer this, but I did not use it.
  - How much labelled data is needed per question type (contradiction 11).
  - Whether results survive synthetic-to-real shift (D9).
  - Teacher miscalibration passing into the student (chain 3).
  - Whether injection training transfers to heads (C9).

### (c) A from-scratch Jev-like model
**Verdict: a full pretrain from scratch is not supported by anything in the corpus. The realistic version is a *new architecture on a pretrained backbone*, and that is feasible.**
- **Known:**
  - Jev's architecture, size, data and RLCD are all undisclosed (A7).
  - The one open "Jev-like new architecture" is Laya: a pretrained ModernBERT backbone plus a new 2-layer [MASK]-per-option decision head, trained with its own RLCD variant (D5). It shows the "new head on a pretrained encoder" route works at 421M parameters, but its zero-shot quality is poor.
  - The costs we do know are for RL and alignment, not pretraining: Rewarding Doubt took 7 days on one A40 for 8B, and Meta SecAlign-70B took 8×H200 for 7 h (N-calib, N-inj).
- **Assumed:** that Jev's "parallel sampler" is something like a schema-conditioned one-pass model (N-arch inference). This is a guess.
- **Unknown:**
  - Any cost, data or compute figure for pretraining a decision transformer. The corpus has none.
  - Whether a one-pass encoder can reach LLM-level zero-shot quality at all. So far none has: Laya is below majority zero-shot (D5), and embeddings plateau at F1 0.60–0.62 (N-arch).
  - **INFERENCE (this map):** from-scratch pretraining by one person on a Mac is very unlikely to beat fine-tuning a pretrained Qwen. The corpus gives no reason to try it first. "Novel architecture" work should mean trusted and untrusted segment embeddings plus a multi-question head on a pretrained backbone (`Trusted/untrusted segment embeddings`, R4).

### What to do first (from the knowledge in this map; R5 already says most of this)
1. Build the wire-compatible server plus the shared harness, and create our own labelled items (≥300–500 to start, growing to ≥1,000 per primitive). Chains 5 and 3 show the harness is the main missing piece of evidence.
2. Run Path A (stock Qwen3.5-4B or 9B) and Path A+ (Qwen3-Reranker-0.6B in mlx-lm) and measure calibration and Mac latency. This closes D2, E5 and contradiction 12.
3. Build a small fabricated-evidence test set and the code-level defenses (provenance fields, leave-one-span-out) before any training. This closes the break in chain 1.
4. Start Path B only on the categories where the harness shows a gap. Benchmark Jev only after development (contradiction 9).

---

## 5. Structural insights from the graph

**Bridge nodes.**
- *With* report and note nodes included, the biggest bridges are documents: `Jev (TypeSafe decision model)` (betweenness 0.216), `Jev clone gaps and new approaches (report)` (0.205), and the evaluation notes (0.144) (GR).
- After removing the 15 document hubs, the concept bridges are:
  - `Jev (TypeSafe decision model)` 0.277
  - `Path B: distill/fine-tune small model or encoder` 0.103
  - `Noul primitive` 0.071
  - `Shared evaluation harness` 0.069
  - `Check Point red team (59% verdict flips)` 0.064
  - `Confidence-gated routing` 0.057
  - `Temperature scaling` 0.055
  - `Path A: logprob wrapper + temperature scaling` 0.055
- **INFERENCE (this map):** Path B and the harness are where the communities meet. That matches the plan: most open questions end at either "train it" or "measure it".

**Articulation points.** The concept-only graph has 40. Most of them cut off only 1–3 leaf nodes; for example, `Laya`, `Meta SecAlign / SecAlign++` and `Open-Jev / JevLite (...)` each hold up a few facts that nothing else supports. Evidence built on them is fragile, and each is a single source (D3, D5, C5).

**Isolated cluster.** Once the hubs are removed, the only disconnected group is `LLM2Vec (decoder-to-encoder conversion)`, `LLM2Vec-Gen (frozen LLM, ~13M trained params)` and `Knowledgator Qwen-encoder 0.5B/1.5B`. The decoder-to-encoder route is mentioned (N-arch) but never linked to Path B, heads or calibration. N-arch confirms that no comparison with ModernBERT exists.

**Communities that should connect but barely do.** These are concept-only edge counts between communities.
- `Open Clone Projects` ↔ `Injection Attacks and Defenses`: **0**. The only links go through the injection notes hub (to `OpenJev Verdict 2.0` and its abstention collapse). No clone has been tested for injection. This is the same gap as "nobody has published attack-conditional calibration".
- `Judges for Score` ↔ `Licenses ToS and Free Compute`: **0**. The Score engines (Selene 1 Mini on Llama 3.1, Prometheus 2) never got a licence check, even though the Llama branding rules (F3) would apply.
- `Judges for Score` ↔ `Independent Evaluation`: 1, and ↔ `Primitives and Datasets`: 1. Score is the weakest primitive (B5), yet the judge cluster hardly touches evaluation or data. The Score plan is the least developed part of the graph.
- `Injection Attacks and Defenses` ↔ `Licenses ToS and Free Compute`: 3. `Prompt Guard 2` has no licence link (contradiction 14), and the ban on injection-testing Jev connects only weakly to the injection plan.

**Evidence that rests on one file.** 171 of 431 concept nodes are supported by only one source file. The largest shares come from `evaluation_benchmarking.md` (43), `alternative_architectures.md` (27) and `injection_defenses.md` (26). These are exactly the newest, most decision-relevant parts. High-degree nodes that rest on one file include `Confidence-gated cascades / System 1-System 2 hybrids`, `Calibration evaluation best practice (...)`, `Mac latency benchmarking protocol (one state, K questions)`, `Robustness metric suite (targeted ASR, cost-to-break, false-escalation)` and `Corroboration rule (...)`.

**Duplicate nodes that split evidence.** These pairs are not linked in the graph:
- `Attack-conditional calibration` / `Attack-conditional calibration (ECE on attacked inputs)`
- `Reasoning drop 67%->19% on comparison 'Model II'` / `Correction: 67%->19% reasoning result was on 'Model II', not Jev`
- `DEV agent-harness Jev benchmark` / `dev.to agent-harness Jev study (10 datasets)` (distance 4)
- `ASAP 2.0 (CC BY 4.0)` / `ASAP 2.0 (CC BY 4.0, Score)`
- `Unverified 0.8 confidence floor / 58% traffic escalation claim` / `Unsourced '0.8 confidence floor, 58% escalated' figure`

Merging them in `merge_aliases.py` would sharpen the betweenness results.

**AMBIGUOUS edges (3) and whether the sources resolve them.**
1. `Per-span injection Noul question` --references--> `awesome-jev-robustness repo` (0.3). **Resolved: probably a wrong link.** R4 supports the per-span Noul idea with TypeSafe's RAG cookbook result (Jev scored a planted injection 0.99), citing *awesome-typesafe-jev* (AbdelStark). The *awesome-jev-robustness* repo (Yifan-Lan, N-price) is a different list. The name similarity likely caused the edge.
2. `Outputs rounded to 2 decimals` --conceptually_related_to--> `ECE / Brier / NLL / AUROC evaluation` (0.2). **Partly resolved.** The sources connect rounding to the attacker oracle (N-inj, R4) and to probabilities not summing to 1 (N-api). None connects it to ECE. **INFERENCE (this map):** 0.01 steps are small next to 15 ECE bins, but they matter for complement-sum tests and renormalisation. The harness should renormalise Jev's rounded vectors before scoring (N-eval already says to renormalise).
3. `Cloudflare Workers AI` --conceptually_related_to--> `QLoRA up to 7-8B on 16GB` (0.2). **Resolved: weak and conditional.** Workers AI accepts only LoRA adapters of rank ≤8 (up to 32 mentioned), under 300 MB, on selected Mistral, Llama and Gemma bases, and not Qwen or encoders (R3, N-compute). A QLoRA trained on Kaggle could be served there only on a supported base. It is not a training route.

**Weakest INFERRED edges (0.55).** Examples: `Unsloth Studio (Mac)` → `Path B`, `tasksource recasting` → `NC stricter than SA for training`, `eesel trial (93% triage)` → `'Zero hallucinations' claim`. None of these carries weight in the build plan.

---

## 6. Ranked unknowns (the 15 answers that would most change what we build)

"Local" means an experiment on the Mac. "External" means web or legal research. "Decision" means the team must choose; research cannot answer it.

| Rank | Question | Why it matters | How to answer |
|---|---|---|---|
| 1 | On *our* target decisions, how do Path A (Qwen3.5-4B/9B readout) and Path A+ (Qwen3-Reranker) compare with published Jev numbers on accuracy, Brier, ECE with noise floor, and AUROC? | It decides whether we need Path B at all (R5 step 9) and whether "beat Jev on accuracy" is realistic (contradictions 1–2) | Local: build the harness and our own items. Jev comparison only after development (contradiction 9) |
| 2 | Does label-invariance or provenance-aware training work for a classification head against *fabricated evidence* (C9, chain 2)? | This is the main planned advantage over Jev. If it fails, only the code-level defenses remain | Local: build the fabricated-evidence set first (chain 1 gap), then train a small head |
| 3 | Which decisions are we targeting, and which inputs are trusted and which untrusted? | It decides the question types, context length (Laya has 512 tokens, Jev 32k), the provenance schema, and which datasets are relevant (F6) | Decision. The new `user_needs_and_gaps.md` may help |
| 4 | Can reranker yes/no scores be calibrated as Noul probabilities, and at what ECE after temperature or isotonic fitting (D2)? | It decides whether Path A+ tier 1 is usable. A cascade degenerates without calibrated tier-1 scores (D13) | Local |
| 5 | What is the Mac latency per state and per extra question (K = 1, 4, 16, 64) for the Qwen readout, the reranker and an encoder (E5, contradiction 12)? | It decides whether we can claim "faster than Jev locally" and whether leave-one-span-out (K extra passes) fits the budget (chain 9) | Local |
| 6 | Can we train CE+Brier on label logits, or a last-token head, on this Mac at useful speed (E4, E6)? | It decides whether Path B stays on the Mac or moves to Kaggle or Modal, and how long each loop takes | Local (pilot run). `mac_training_feasibility.md` may help |
| 7 | How many labelled items per question type do we need for stable calibration (contradiction 11)? | It sets the size of the data work, which dominates Path B | Local: learning curves against the ECE noise floor |
| 8 | Does calibration hold under shift for a clone, and do 2–3 LoRA seeds or a mixed ensemble fix it (D9, D10)? | Jev's own weakness is out-of-distribution overconfidence (B3). Beating it here is a realistic win | Local |
| 9 | How does error from a local teacher's miscalibration pass into the student (chain 3)? | It decides between soft labels and correct-by-construction labels | Local. No published study exists (N-calib) |
| 10 | How should Score be done: Choice over levels, a rubric judge (Selene or Prometheus), or an ordinal head, and which is best on RPS and QWK (B5)? | Score is weak for everyone. It is an open lane, but the least developed part of the graph (section 5) | Local, plus an external licence check for the judge models |
| 11 | What false-escalation rate does leave-one-span-out give at a threshold that catches most fabricated-evidence attacks (C11)? | If it escalates most clean traffic, the defense is useless in practice. The unverified "0.8 floor / 58%" figure shows the risk | Local |
| 12 | Does benchmarking Jev during development breach MCA 2.3(b), and does the MCA bind the 20–22 September signups (F1, contradiction 9)? | It decides whether and when we can run Jev at all | External (legal). A definitive answer is not possible without counsel |
| 13 | How strong is the option-ID bias in Qwen3.5 logit readouts, and how much does permutation averaging cost (R2, N-eval)? | Jev has none (B8). A biased clone would lose on a basic control | Local |
| 14 | Which Mac do we have (RAM and chip)? | It sets the ceiling: 4B fits in 16 GB, 9B needs 16–24 GB, 27B needs 48–64 GB (contradiction 15) | Decision / fact from the team |
| 15 | What is RLCD, and does Jev's "parallel sampler" give a real quality edge that a one-pass architecture could copy (A7, chain 7)? | It matters only for route (c) and for Path C. Chain 7 suggests Path B does not need the answer | Unanswerable now, since TypeSafe has published nothing. External research could watch for papers |

**Answerable now from the corpus, so removed from this list:** the context-window dispute (A5), the Groq clause (F2), the AG News licence (D8), and the ASAP and PERSUADE licences (contradiction 20). R4 and R5 already settled these.
