# How Jev most likely works internally (architecture and training hypothesis)

Scope note: facts are sourced inline. Anything under "Inferences" is HYPOTHESIS (my reasoning), not something TypeSafe has confirmed. Things already covered in `reports/Jev AI decision maker.md` and `reports/Jev clone gaps and new approaches.md` (the API shape, Laya, Check Point injection, jabr benchmark) are only referenced here, not repeated.

## 1. What TypeSafe and its staff have said publicly about internals

### Takeaway
TypeSafe has revealed only three high-level pieces: "a new model architecture, a parallel sampler, and RLCD". It also documents a quantitative detail that matters a lot: **the state is ingested once and every question is scored against it in parallel, in isolation.** The CEO says the architecture is being kept "close to the chest" and that data matters more than architecture. The CEO declined to give model size, hardware, tokenizer or compute.

### Cited Findings
- Launch post: Jev is built from "a new model architecture, parallel sampler for maximum efficiency, and training method we call Reinforcement Learning for Calibrated Decisions (RLCD)". It "generates all outputs in a single query", unlike LLMs that generate "one token at a time, each conditioned on the last". Latency is "70ms-500ms", and it is "40x-200x faster for the same levels of frontier intelligence for System One shaped queries". Training data, model size, hardware and public benchmarks are not disclosed. — [TypeSafe blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev)
- RLCD, from TypeSafe's own wording: it optimizes for "answers with epistemically honest probabilities on System One tasks", as opposed to RLHF (human preference) or RLVR (verifiable rewards). The primer says RLCD "trains [the system] to return decisions and calibrated probabilities instead of generated text". It criticizes RLHF for rewarding "confident-sounding hallucinations" and for "mode dropping". — [TypeSafe blog](https://typesafe.ai/blog/introducing-system-one-models-and-jev); [AI primer](https://docs.typesafe.ai/introduction/machine-learning-primer.md)
- Model limits: `jev-1.13.0`. The context is "64k tokens per request (combined state + questions)" and "32k tokens for state plus longest individual question". The rate limit is 250,000 tokens/s and 1,200 requests/min. Pricing is $0.042/M input tokens with free output. The input is text only (strings, JSON, text arrays). English is optimized, and CJK and other languages are supported "with variable accuracy". — [Models doc](https://docs.typesafe.ai/models.md)
- Parallel-questions cookbook: "each question is scored on its own against the document, so its answer doesn't depend on what else is in the request." Batching 13 questions into one call was "12.2x cheaper, 10.0x faster", and "Whatever noise a question has, it has under both batching strategies. Batching adds none." — [Parallel questions cookbook](https://docs.typesafe.ai/cookbooks/parallel_questions.md)
- A secondary source reports that TypeSafe now says Jev "ingests the `state` once and evaluates every question against it in parallel". I could not find this exact wording on a TypeSafe page myself. — [AgentUnicorn](https://agentunicorn.ai/research/jev-architecture-open-source)
- The jaggedness page for 1.13 lists these weaknesses: literal interpretation ("answers the question you wrote, not the one you meant"), arithmetic ("keep the arithmetic in code"), date/time comparison, indirect or multi-hop reasoning, degradation with irrelevant context ("filter first; send only what the question needs"), inability to generate text, and no structural consistency between related questions (P(noul) is not guaranteed to equal 1 − P(not noul)). — [Jaggedness 1.13](https://docs.typesafe.ai/model-jaggedness/jev-1.13.md)
- HN launch thread: the CEO (user CompleteSkeptic, who is Diogo Almeida on X) wrote "architecture is close to the chest for now, but we have talked about writing a paper" and "data is probably far most interesting than architecture", linking to his "Bitterest Lesson" post. He called the training "zero-shot" rather than instruction-tuning, and described the model as "text or structured state (like a JSON with multiple pieces of text in) -> decisions out". A staff user (zenlikethat) said the input is "just JSON... for now :)". The team never confirmed a parameter count. One commenter's guess of "probably like a 1billion param model" is speculation. — [HN 49717558](https://news.ycombinator.com/item?id=49717558); [X handle](https://x.com/CompleteSkeptic/status/2098097767512179135)
- Latent Space podcast (21 Sep 2026), Diogo Almeida: "All your data is synthetic". Humans with "a lot of taste" review the data, "articulating what's wrong, going back, regenerating". "We are a data lab rather than a model lab." They avoid user data because it would "overfit to the present". They test robustness by inserting UUID nonces into prompts and expecting the same outputs. He contrasts calibrated or mode-covering objectives with GAN-style mode dropping. He says determinism is possible but "gets you less intelligence per dollar". He is "extremely anti-public benchmarks". He described RLCD as a task or "North Star" rather than one algorithm: "Just like DPO and all of its descendants also do RLHF, despite not using the algorithm in that paper." According to the episode summary, he declined to give size, hardware, tokenization, compute, or whether it is a transformer. — [Latent Space](https://www.latent.space/p/jev)
- "The Bitterest Lesson" (10 Sep 2026): "doing the right task > data > compute > algorithms". The example is InstructGPT, where models more than 100x smaller than GPT-3, trained on the right task "with the dumbest algorithm", beat GPT-3. — [Complete Skeptic](https://www.completeskeptic.com/p/the-bitterest-lesson)
- A secondary source attributes the phrase "calibration is total poison into the probability distributions of strings" to the TypeSafe side. I could not find the original source. — [dsebastien](https://www.dsebastien.net/reinforcement-learning-for-calibrated-decisions-rlcd/)
- Job postings: Ashby lists a "Member of Technical Staff, Backend/Platform" role and a marketing role. I could not retrieve any skills list; Ashby rendered empty and Glassdoor returned 403. The team is fully in person in SF and describes itself as coming "from OpenAI, Google Brain, and Meta/FAIR". — [Ashby](https://jobs.ashbyhq.com/typesafe-ai); [Built In](https://builtin.com/company/typesafe-ai); [ZipRecruiter](https://www.ziprecruiter.com/co/Typesafe-AI/Jobs)
- Patents: a search found no TypeSafe patent or application. — [search, no hits](https://beam.ai/agentic-insights/jev-typesafe-ai-agents)

### Inferences
- The "32k for state + longest single question" limit, together with the "64k total" limit, is the strongest official clue. It means each question is processed as a sequence of state + that question, and questions are never concatenated with each other. That is exactly the pattern of a **shared prefix KV cache with per-question branches** (a tree attention mask). A plain encoder over the whole request would have one limit, not two.
- "Zero-shot" plus "all your data is synthetic" plus "data lab" suggests the moat is a large, human-curated **synthetic task generator** (state, question, typed answer, target probability), not an exotic network.
- "Just JSON... for now" and "text only" suggest a text backbone, with multimodality possible later.

### Gaps
- No paper, model card, patent or detailed job description exists. "Writing a paper" is only an intention.
- The official size, hardware, tokenizer and backbone origin (from scratch or initialized from open weights) are all undisclosed.

## 2. Black-box reverse engineering (latency, tokenization, behaviour)

### Takeaway
Independent probing, mainly Archer Hume with about 10k calls, strongly supports **direct probability readout (no decoding), shared state with isolated question branches, and listwise option scoring**. Latency scales with input tokens, not options or output tokens. The tokenizer is custom and close to o200k/Qwen. MMLU-Pro is about 84.6% with ECE of about 0.03, which implies a knowledgeable, LLM-class backbone.

### Cited Findings
- Latency vs state length: 360 tokens gives a median of 57.5 ms, and 29,835 tokens gives 218 ms. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Latency vs number of questions: 1 question takes 86.5 ms and 1,500 questions take 610 ms. "Up to about 100 questions, server time barely changed. Beyond that it rose steadily." — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Latency vs options: "A question with 200 options (1,911 output tokens) returned as quickly as one with two, and server time grew only with input length." — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- `output_tokens` is a billing figure. For yes/no questions it equals 4 shared tokens + 15 per answer + the token length of each question id. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/); [search snippet](https://github.com/franckverrot/lev)
- Input-token additivity: one minimal yes/no question billed 268 input tokens and two billed 276. That "fits a common prefix plus question suffixes". — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Tokenizer: it matched none of 192 public tokenizers. The vocabulary "tracks OpenAI's o200k closely" but is not unchanged o200k. It matches Qwen on 348 of 415 probes, and digits are split. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Question isolation: a secret code declared in a sibling question was detected with probability 0.00, and the same code placed in the shared state gave 0.90–0.92. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Listwise options: adding an irrelevant option moved the log-odds between existing options from +0.49 to +0.08, and in a replication from +0.38 to +0.11. The mean change was −0.28 and every block decreased. This is "evidence against fixed independent logits followed by unchanged softmax". — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Position bias: with the reference card first, 12 of 16 were correct; with it last, 16 of 16. Reversing option order moved probability from about 0.84–0.89 to 0.93–0.96. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Calibration and knowledge: 84.6% on MMLU-Pro across 1,200 items, with ECE 0.0313. In the 0.9–1.0 bin, predicted was 98.7% and observed 96.3%. On 3-digit products, predicted was 83.0% and observed 86.7%. Probabilities are returned at two-decimal precision. The confidence field matches c = (p_max − 1/K)/(1 − 1/K). — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- Size and hardware estimate (Hume's own reasoning): about 30k tokens in about 160 ms. "A dense 70B model on an 8×H100 node would need around a second, while a MoE with about 10B active parameters fits." Hume's own confidence ladder: direct readout very high; shared state high; isolation high; listwise high; causal transformer "probable"; sparse MoE "speculative". — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/); [AgentUnicorn](https://agentunicorn.ai/research/jev-architecture-open-source)
- Second probe (rev project): Jev stayed at about 140–150 ms from under 256 to over 2k tokens, which the authors read as "either constant-state prefill or prefill that is so fast it's drowned by other overhead". 20 questions took 210 ms. Qwen 4B/9B with LoRA and pointer heads, trained on 19,792 public decisions for about $30, scored 87.7% and 88.7% against Jev's 85.0% on 975 public questions. — [robbalian/rev](https://github.com/robbalian/rev)
- A secondary review stresses that the causal decoder, KV sharing, classification heads and MoE are all "reconstructions or inferences". — [SmartScope](https://smartscope.blog/en/blog/jev-black-box-architecture-2026/)

### Inferences
- **Flat latency up to about 100 questions, then linear growth** matches batched branch computation on the GPU. Small per-question suffixes (about 8 billed tokens each, on top of a ~260-token fixed template) fill spare compute until it saturates. 1,500 questions × roughly 10–20 tokens is about 15–30k branch tokens, which is similar to the cost of a 30k state and fits the 610 ms figure.
- **A ~260-token fixed input overhead** suggests a hidden template or preamble, i.e. a prompt-formatted input to an LM-style backbone. It could also be learned type or schema scaffolding.
- **Listwise option interaction plus latency flat in options** means the options are part of the question branch as tokens, and each option's score is read from its own position (for example the last token of each option, or a marker token per option). The options attend to each other inside the branch, and a softmax over option logits comes from one head. This matches the "one marker per option" design of FIRST, PaLM-style MCQ symbol binding, and Laya.
- **A tokenizer close to Qwen/o200k with digit splitting** is weak evidence that Jev started from an open-weight Qwen-family base (Qwen uses single-digit splitting and a large BPE vocabulary). The other possibility is that TypeSafe trained its own tokenizer on similar data. I rate "initialized from open weights" as moderately likely, because 84.6% MMLU-Pro knowledge from synthetic-only pretraining would be unprecedented. "Trained only on synthetic data" most plausibly describes the post-training or task data, not web-scale pretraining. This is HYPOTHESIS and conflicts with a literal reading of the Wikipedia or marketing phrasing.
- The position bias (last position better) and the UUID-nonce robustness testing both fit a **causal (left-to-right) decoder**, where later tokens see more context. A bidirectional encoder would not show recency effects as strongly.
- Two-decimal probability rounding and variance across runs (reported in the earlier reports) point to something stochastic on the output side. Possibilities include non-deterministic batched kernels or MoE routing, or a real "sampler" (see section 3). Diogo's remark that determinism "gets you less intelligence per dollar" fits batch-invariance costs (non-deterministic batched inference) better than it fits deliberate sampling.

### Gaps
- There is no public measurement of per-GPU throughput, TTFT breakdown, or behaviour near 32k of state (only 29.8k was measured).
- The rev project's "flat 140–150 ms to 2k" and Hume's "57→218 ms" are not contradictory, since they cover different ranges. Nobody has measured both on the same harness.

## 3. Published techniques that match "parallel non-autoregressive typed answers"

### Takeaway
Everything observed can be reproduced with known parts: a causal (possibly MoE) LM backbone, **shared-prefix attention** (Hydragen, SGLang RadixAttention, tree masks), and **single-forward-pass option scoring** (marker tokens or MCQ symbols read by a small head, as in FIRST, Robinson & Wingate, and Laya). The word "sampler" does not require diffusion. Diffusion LMs are a possible but less supported alternative.

### Cited Findings
- Shared-prefix attention: Hydragen computes attention over a shared prefix once for many suffixes ([arXiv 2402.05099](https://arxiv.org/abs/2402.05099)). SGLang's RadixAttention reuses the KV cache across requests that share a prefix ([arXiv 2312.07104](https://arxiv.org/abs/2312.07104)). ChunkAttention does prefix-aware KV sharing ([arXiv 2402.15220](https://arxiv.org/abs/2402.15220)). These links were not re-fetched this session.
- Single-pass option scoring: "Leveraging LLMs for MCQA" shows that option symbols read from one forward pass beat per-option likelihood scoring once models have "symbol binding" ([arXiv 2210.12353](https://arxiv.org/abs/2210.12353)). FIRST reranks a whole list from the logits of a single first token ([arXiv 2406.15657](https://arxiv.org/abs/2406.15657)). Neither link was re-fetched.
- Open one-pass encoder clones already exist. Laya puts one [MASK] per option into ModernBERT with a decision head. rev puts pointer heads on Qwen with LoRA. lev builds on LFM2.5-350M. — [HF Laya](https://huggingface.co/convaiinnovations/laya) (from earlier report); [robbalian/rev](https://github.com/robbalian/rev); [franckverrot/lev](https://github.com/franckverrot/lev)
- Schema-driven encoders: GLiNER2 ([arXiv 2507.18546](https://arxiv.org/abs/2507.18546), not re-fetched) and ModernBERT ([arXiv 2412.13663](https://arxiv.org/abs/2412.13663), not re-fetched).
- Non-autoregressive or diffusion alternatives: LLaDA, a masked diffusion LM ([arXiv 2502.09992](https://arxiv.org/abs/2502.09992)), Mercury, a commercial diffusion LLM ([arXiv 2506.17298](https://arxiv.org/abs/2506.17298)), and Mask-Predict ([arXiv 1904.09324](https://arxiv.org/abs/1904.09324)). None were re-fetched this session.

### Inferences
- **Most likely design (HYPOTHESIS, medium-high confidence):**
  1. The request is serialized as a template, then JSON state, then per-question branches. Each branch is [instructions/criteria] [option_1 marker] ... [option_K marker] or a noul/score slot.
  2. One prefill runs over the state. Then all branches are prefilled together as a batch against the shared state KV cache, with a tree mask so branches cannot see each other. This explains both context limits, the input-token additivity, and question isolation.
  3. A readout head (a linear layer on the hidden state at each marker or slot position) produces choice logits, then a softmax over the K options. The options see each other inside the branch, which is why results are listwise. Noul is a single sigmoid or 2-way softmax. Score is probably a distribution over rubric levels (or bins) with an expected value. There is zero decode, so output is "free", and the billed output tokens are synthetic.
  4. The "parallel sampler" may simply be marketing for this all-at-once readout. It could also mean sampling from the categorical head, since answers vary across runs. A diffusion-style iterative denoiser is less likely, because 200 options cost the same as 2 and there is no sign of multiple refinement steps.
- **Diffusion or bidirectional alternative (lower confidence):** a bidirectional encoder over state + all questions would violate the per-question isolation unless masked. It also fits the recency or position bias less well.

### Gaps
- There is no direct evidence on whether the head is a learned linear head or re-uses the LM vocabulary logits (for example the logits of the "A/B/C" or "Yes/No" tokens).

## 4. What RLCD plausibly is, and synthetic-only training at scale

### Takeaway
RLCD is almost certainly RL, or RL-flavoured fine-tuning, whose reward is a **proper scoring rule** (log score or Brier) on typed answers. It is trained on a huge, human-curated, programmatically generated synthetic task distribution. The closest published analogues are RLCR (2025) and related proper-scoring-rule RL work. Diogo himself frames RLCD as "a task/North Star", not a specific algorithm.

### Cited Findings
- RLCR (Damani et al., Jul 2025) adds a Brier-score term to a binary correctness reward. "A bounded, proper scoring rule yields models whose predictions are both accurate and well-calibrated." It improves calibration without losing accuracy, and does better than post-hoc confidence classifiers. It cites earlier work (Xu et al. 2024; Stangel et al. 2025, "Rewarding Doubt") that used proper scoring rules as rewards but optimized only calibration. — [arXiv 2507.16806](https://arxiv.org/abs/2507.16806)
- Other related 2025–2026 work: outcome-based RL for forecasting ([arXiv 2505.17989](https://arxiv.org/pdf/2505.17989)), RL for distributional reasoning beyond the mode ([arXiv 2603.24844](https://arxiv.org/pdf/2603.24844)), distribution-aware reward for LLM regression ([arXiv 2605.20740](https://arxiv.org/pdf/2605.20740)), maximum-likelihood RL ([arXiv 2602.02710](https://arxiv.org/pdf/2602.02710)), and miscalibration in tool-use agents ([arXiv 2601.07264](https://arxiv.org/pdf/2601.07264)). I did not read these in full.
- Diogo: "Just like DPO and all of its descendants also do RLHF, despite not using the algorithm in that paper." Calibrated or mode-covering objectives, as opposed to mode dropping, are the stated motivation. — [Latent Space](https://www.latent.space/p/jev)
- Synthetic pipeline description: "All your data is synthetic". People "articulating what's wrong, going back, regenerating". They "aim for a complete sci-fi future" of use cases, not present-day logs. — [Latent Space](https://www.latent.space/p/jev)
- A third-party guess that RLCD uses proper scoring rules (log loss or Brier) is labelled as speculation and "unfalsifiable as shipped". — [dsebastien](https://www.dsebastien.net/reinforcement-learning-for-calibrated-decisions-rlcd/)

### Inferences
- **Why "RL" when the head is a softmax:** with a direct probability head, minimizing log loss against a known label is ordinary supervised learning. The "RL" part most plausibly comes from one or more of these:
  (a) Labels are not fixed ground truth but **outcomes sampled from a latent true probability**. The generator or a teacher ensemble defines P(true), and the model is rewarded with a proper score against sampled outcomes. That is still a proper-scoring objective, but it is framed as reward on outcomes.
  (b) **Reward from a verifier or teacher ensemble** (frontier LLMs with reasoning, several runs, and agreement giving soft targets) instead of hard labels. This matches the "frontier intelligence" claim and the fact that TypeSafe's own benchmarks grade against "model-generated reference labels" (Wavect, earlier report).
  (c) Policy-gradient updates through a stochastic "sampler", for example REINFORCE on sampled answers with proper-score reward, as Laya's open imitation does.
- **Likely synthetic generator (HYPOTHESIS):** LLM-written states across many domains, such as tickets, contracts, logs, tool calls and agent traces. Each state is paired with programmatically composed questions (choice, score, noul) and adversarial variants (option shuffles, distractor options, UUID nonces, negations, paraphrases) for robustness. Soft labels come from a strong-reasoning teacher ensemble, and humans review failure clusters. Programmatic labels are used where truth is computable. The jaggedness on arithmetic and dates suggests those areas are under-covered, or that single-pass readout is fundamentally weak there.
- The jaggedness note that P(noul) and 1 − P(not noul) are not guaranteed consistent suggests no explicit consistency loss between logically related questions. That is a cheap improvement a clone could add.

### Gaps
- TypeSafe has not described the RLCD algorithm, the reward, or the teacher models. No independent calibration study of RLCD beyond Hume's ECE check was found.

## 5. Founders' prior work that hints at methods

### Takeaway
The team combines InstructGPT/RLHF post-training (Almeida), genomics ML and fast enterprise engineering (Gafni), and FAIR research engineering (Sheng). None of their prior publications describes a non-autoregressive decision model. The clear influence is InstructGPT's lesson that the right post-training task beats scale.

### Cited Findings
- Diogo Almeida: about 4 years at OpenAI on RLHF, InstructGPT, ChatGPT and GPT-4, leaving in 2024. Before that, Google Brain, an early employee at Invitae (2 foundational patents), and Enlitic (US patent 10,340,044, "Medical scan image analysis system"). He won a Kaggle cause-effect competition and has more than 63k citations. — [TypeSafe team](https://typesafe.ai/team); [aiwiki](https://aiwiki.ai/wiki/diogo_almeida); [Scholar](https://scholar.google.com/citations?user=azAPPEgAAAAJ&hl=en); [explainx](https://www.explainx.ai/blog/diogo-almeida-typesafe-ai-rlhf-detour-profile-2026)
- Erik Gafni (CTO): repeat founder (Ravel, ML for DNA sequencing), previously at Invitae and Freenome, described as a "fast implementer" with enterprise experience. — [search summary of team page](https://typesafe.ai/team)
- Sasha Sheng (COO): ex-research engineer at Meta/FAIR (News Feed, AI Experiences, AI Research), with NeurIPS and ECCV publications. I could not identify the specific papers. — [TypeSafe team](https://typesafe.ai/team)
- Almeida has an X article titled "Scaling Laws, Honestly". It was paywalled (HTTP 402) and I could not read it. — [X](https://x.com/CompleteSkeptic/article/2073442518117884197)

### Inferences
- The GPT-4 era result that RLHF degraded the calibration of pretrained models, which Almeida would have seen first-hand, fits the pitch "RLHF → mode dropping → we need RLCD". He appears to be reusing the InstructGPT playbook: a pretrained backbone plus a new post-training objective and task.

### Gaps
- There are no specific Sheng or Gafni papers on calibration or structured prediction, and the "Scaling Laws, Honestly" content was unavailable.

## 6. Model size and hardware estimate

### Takeaway
Latency, price and knowledge together point to a **sparse MoE or dense model with roughly 3–25B active parameters**, served on H100/B200-class GPUs with prefix-shared batched prefill. This is HYPOTHESIS. Nothing official exists.

### Cited Findings
- About 30k tokens in about 160–218 ms. Hume estimates about 10B active parameters in an MoE and rules out a dense 70B on 8×H100. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)
- The price is $0.042/M input tokens with free output. The rate limit is 250k tokens/s per account. — [Models doc](https://docs.typesafe.ai/models.md)
- MMLU-Pro is 84.6% in single-pass readout. — [Archer Hume](https://archerhume.com/posts/jevs-architecture-unmasked/)

### Inferences (my arithmetic)
- Prefill costs about 2·N_active FLOPs per token. An H100 at about 50% MFU gives about 5e14 FLOP/s in bf16.
  - N_active = 10B: 2e10 FLOPs/token, so about 25k tokens/s per GPU. That is about 90M tokens per GPU-hour, or about $0.03/M at $2.5/hr. So $0.042/M is roughly break-even at ~10B active on H100 bf16.
  - N_active = 3B: about 83k tokens/s per GPU, or about $0.008/M. That leaves a healthy margin at $0.042.
  - On B200 FP8 (about 2e15 effective), 20B active costs about $0.03/M at about $5/hr.
- Latency constraint: 30k tokens in about 0.16 s is about 190k tokens/s for one request. That needs about 8 GPUs in tensor or expert parallel at ~10B active, or 1–2 GPUs at ~1–2B active.
- Knowledge constraint: 84.6% MMLU-Pro without reasoning is well above what 1–4B dense models reach. It is more consistent with a large-total-parameter MoE (tens to hundreds of billions total, about 10–25B active).
- Best-supported point estimate: **an MoE with about 10–25B active parameters and 100B+ total, a causal decoder backbone probably initialized from open weights (Qwen-family tokenizer resemblance), FP8 on Hopper or Blackwell, prefix-shared batched prefill, and a linear probability head.** The price is likely near cost, since this is an early-access land grab. The 250k tokens/s account limit is consistent with a few multi-GPU replicas.
- **Implications for a clone:** the architecture is reproducible today by putting a readout head plus tree-masked prefix sharing (vLLM or SGLang prefix caching) on an open MoE such as Qwen3-30B-A3B or larger. The hard part is (1) the curated synthetic task corpus with teacher soft-labels, and (2) proper-score RL. rev showed a 4B/9B Qwen with pointer heads can match Jev on a narrow public-task benchmark for about $30, but that does not prove broad zero-shot parity.

### Gaps
- There are no official figures on size, hardware, MFU, batching policy or margin. The arithmetic above assumes typical 2026 GPU rental prices and MFU.
