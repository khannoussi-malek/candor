# Free, openly licensed datasets and benchmarks for a Jev-like typed decision model (Choice / Score / Noul)

Method note: licenses and size buckets marked "(HF API)" were read from the Hugging Face Hub API (`https://huggingface.co/api/datasets/<id>`, `tags: license:*`, `size_categories:*`) on 2026-09-26. GitHub licenses marked "(GH API)" came from `gh api repos/<repo>` on the same date. A Hub license tag is what the uploader declared. It is not a legal review, and several of these corpora inherit licenses from their upstream sources. Exact row counts marked "(paper)" are from the original papers as I remember them and were not re-fetched this session. Check them before relying on them.

Commercial-use key: **C** = commercial OK (CC0, CC-BY, MIT, Apache, ODC-BY, CDLA-Sharing), **SA** = commercial OK but share-alike applies, **NC** = non-commercial only, **?** = unknown/other.

---

## Choice: multi-class, intent, routing and multiple-choice datasets

### Takeaway
There is plenty of permissive intent and routing data: CLINC150 (CC-BY-3.0), Banking77 (CC-BY-4.0), MASSIVE (CC-BY-4.0, 51 languages) and Bitext support sets (CDLA-Sharing-1.0), plus MMLU/MMLU-Pro (MIT) for N-way choice. Watch out for AG News (license "unknown"), the tasksource NLI-recast collections (license "other", inherited per task) and the most realistic open ticket-triage set (Tobi-Bueck, CC-BY-NC-4.0).

### Cited Findings
| Dataset | HF ID | Size | License | Comm. | Notes |
|---|---|---|---|---|---|
| CLINC150 / clinc_oos | `clinc/clinc_oos` | 10K–100K (HF API); 23,700 utterances, 150 intents + out-of-scope class (paper) | CC-BY-3.0 (HF API) | C | Has an OOS class, useful for "none of the above" and abstention calibration. [HF](https://huggingface.co/datasets/clinc/clinc_oos) |
| Banking77 | `PolyAI/banking77` | 10K–100K (HF API); ~13k utterances, 77 intents (paper) | CC-BY-4.0 (HF API) | C | Fine-grained single-domain intents. [HF](https://huggingface.co/datasets/PolyAI/banking77) |
| MASSIVE | `AmazonScience/massive` | 100K–1M (HF API); ~1M utterances, 51 languages, 60 intents (paper) | CC-BY-4.0 (HF API) | C | Multilingual intent routing. [HF](https://huggingface.co/datasets/AmazonScience/massive) |
| AG News | `fancyzhx/ag_news` | 100K–1M (HF API); 120k train / 7.6k test, 4 classes (paper) | "unknown" (HF API) | ? | Widely used, but its license is unclear. [HF](https://huggingface.co/datasets/fancyzhx/ag_news) |
| Bitext customer support | `bitext/Bitext-customer-support-llm-chatbot-training-dataset` | 10K–100K (HF API) | CDLA-Sharing-1.0 (HF API) | SA | Synthetic support utterances with intent and category labels. Derivatives must be shared under the same license. [HF](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) |
| Bitext retail banking | `bitext/Bitext-retail-banking-llm-chatbot-training-dataset` | 10K–100K (HF API) | CDLA-Sharing-1.0 (HF API) | SA | Same family. Bitext also has media and other verticals. [HF](https://huggingface.co/datasets/bitext/Bitext-retail-banking-llm-chatbot-training-dataset) |
| Customer support tickets (multilingual, queue/priority/type) | `Tobi-Bueck/customer-support-tickets` | 10K–100K (HF API), updated 2026-06-28 | CC-BY-NC-4.0 (HF API) | NC | Closest open match to "ticket triage" (queue routing plus priority). Evaluation only if the product is commercial. [HF](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets) |
| MMLU | `cais/mmlu` | 100K–1M (HF API); ~14k test questions, 57 subjects (paper) | MIT (HF API) | C | 4-way Choice. [HF](https://huggingface.co/datasets/cais/mmlu) |
| MMLU-Pro | `TIGER-Lab/MMLU-Pro` | 10K–100K (HF API), updated 2026-05-02 | MIT (HF API) | C | 10-way Choice. Harder, with less guessing. [HF](https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) |
| MMMLU (MMLU in 14 languages) | `openai/MMMLU` | 100K–1M (HF API) | MIT (HF API) | C | [HF](https://huggingface.co/datasets/openai/MMMLU) |
| AQuA-RAT | `deepmind/aqua_rat` | 100K–1M (HF API) | Apache-2.0 (HF API) | C | 5-way math multiple choice. [HF](https://huggingface.co/datasets/deepmind/aqua_rat) |
| BIG-bench (tasksource mirror) | `tasksource/bigbench` | 100K–1M (HF API) | Apache-2.0 (HF API) | C | Many multiple-choice tasks. [HF](https://huggingface.co/datasets/tasksource/bigbench) |
| tasksource-instruct | `tasksource/tasksource-instruct-v0` | 1M–10M (HF API) | Apache-2.0 tag (HF API) | C* | 600+ tasks, including 200+ multiple-choice and 200+ classification tasks ([GitHub](https://github.com/sileod/tasksource)). *The Apache tag covers the packaging. Individual source tasks keep their own licenses. |
| zero-shot-label-nli | `tasksource/zero-shot-label-nli` | 1M–10M (HF API) | "other" (HF API) | ? | Classification tasks recast as NLI for label understanding in zero-shot classification ([HF](https://huggingface.co/datasets/tasksource/zero-shot-label-nli)). A multilingual variant also exists ([HF](https://huggingface.co/datasets/tasksource/multilingual-zero-shot-label-nli)). |
| Emotion | `dair-ai/emotion` | 100K–1M (HF API) | "other" (HF API) | ? | [HF](https://huggingface.co/datasets/dair-ai/emotion) |
| xLAM function calling 60k | `Salesforce/xlam-function-calling-60k` | 10K–100K (HF API), gated "auto" | CC-BY-4.0 (HF API) | C | Tool selection counts as a Choice over tools. Useful for routing or tool-picking supervision. [HF](https://huggingface.co/datasets/Salesforce/xlam-function-calling-60k) |

- Tasksource is described as 600+ tasks with a harmonised preprocessing framework (Sileo, LREC-COLING 2024). — [GitHub sileod/tasksource](https://github.com/sileod/tasksource)
- BTZSC (arXiv 2603.11991, 2026) is a new benchmark for zero-shot text classification that compares cross-encoders, embedding models, rerankers and LLMs. It is the obvious evaluation suite for a zero-shot Choice head. — [arXiv 2603.11991](https://arxiv.org/pdf/2603.11991)
- MoritzLaurer's zeroshot-classifier repo has notebooks for training universal zero-shot classifiers across many tasks. It is a recipe reference for a Choice head. — [GitHub](https://github.com/MoritzLaurer/zeroshot-classifier)

### Inferences
- For a commercial Jev clone, a clean Choice training mix is CLINC150 + Banking77 + MASSIVE + Bitext (share-alike) + MMLU/MMLU-Pro + xLAM. Keep Tobi-Bueck tickets and AG News for evaluation or research only unless the licensing is cleared.
- CLINC150's OOS class is the best open resource for teaching and evaluating an "abstain / none of the above" option with calibrated confidence.
- Choice with variable N and free-text option labels, which is Jev's format, is easiest to synthesise by recasting the datasets above into "question + options" prompts, as tasksource does.

### Gaps
- I did not fetch BTZSC's license or dataset list.
- I found no large, permissively licensed dataset of real (non-synthetic) customer-support tickets with routing labels. Bitext is synthetic and the realistic one is NC.
- I did not verify AG News's upstream (ComeToMyHead) terms.

---

## Noul: binary / probability-of-truth (NLI, fact verification, yes/no QA, spam, toxicity/safety)

### Takeaway
There is strong permissive NLI and fact data: WANLI (CC-BY-4.0), MNLI (mixed, mostly permissive), FEVER, VitaminC and BoolQ (CC-BY-SA-3.0, share-alike). The main traps are ANLI (CC-BY-NC-4.0), BeaverTails and ToxicChat (NC), and SMS Spam / Enron Spam (unknown). For commercial safety labels, use Civil Comments (CC0), Aegis 2.0 (CC-BY-4.0), Nemotron Safety Guard v3 (CC-BY-4.0) and WildGuardMix (ODC-BY).

### Cited Findings
| Dataset | HF ID | Size (HF API) | License (HF API) | Comm. | Noul use |
|---|---|---|---|---|---|
| MultiNLI | `nyu-mll/multi_nli` | 100K–1M (~433k pairs, paper) | tags cc-by-3.0, cc-by-sa-3.0, mit, other (mixed by genre) | mostly C/SA | Entailment converts to P(true). [HF](https://huggingface.co/datasets/nyu-mll/multi_nli) |
| ANLI | `facebook/anli` | 100K–1M | CC-BY-NC-4.0 | NC | Adversarial NLI. Evaluation only for commercial use. [HF](https://huggingface.co/datasets/facebook/anli) |
| WANLI | `alisawuffles/WANLI` | 100K–1M (~108k, paper) | CC-BY-4.0 | C | Best permissive "hard" NLI. [HF](https://huggingface.co/datasets/alisawuffles/WANLI) |
| FEVER | `fever/fever` | 100K–1M (~185k claims, paper) | CC-BY-SA-3.0 + GPL-3.0 tags | SA | Claim supported / refuted / NEI. [HF](https://huggingface.co/datasets/fever/fever) |
| VitaminC | `tals/vitaminc` | 100K–1M | CC-BY-SA-3.0 | SA | Contrastive evidence, which trains sensitivity to small factual changes. [HF](https://huggingface.co/datasets/tals/vitaminc) |
| BoolQ | `google/boolq` | 10K–100K (~16k, paper) | CC-BY-SA-3.0 | SA | Yes/no QA. [HF](https://huggingface.co/datasets/google/boolq) |
| XNLI | `facebook/xnli` | 1M–10M | no license tag | ? | Multilingual NLI. [HF](https://huggingface.co/datasets/facebook/xnli) |
| probability_words_nli | `sileod/probability_words_nli` | 10K–100K, updated 2026-09-22 | no license tag | ? | Probability words ("likely", "unlikely") in NLI. Relevant to graded P(true). [HF](https://huggingface.co/datasets/sileod/probability_words_nli) |
| SMS Spam Collection | `ucirvine/sms_spam` | 1K–10K (5,574 msgs, paper) | "unknown" | ? | [HF](https://huggingface.co/datasets/ucirvine/sms_spam) |
| Enron Spam | `SetFit/enron_spam` | 10K–100K | no license tag | ? | [HF](https://huggingface.co/datasets/SetFit/enron_spam) |
| Civil Comments | `google/civil_comments` | 1M–10M | CC0-1.0 | C | Toxicity scores (fractions of raters), usable directly as soft probability targets. [HF](https://huggingface.co/datasets/google/civil_comments) |
| Aegis 2.0 | `nvidia/Aegis-AI-Content-Safety-Dataset-2.0` | 10K–100K | CC-BY-4.0 | C | Safe/unsafe prompt and response labels plus a hazard taxonomy. [HF](https://huggingface.co/datasets/nvidia/Aegis-AI-Content-Safety-Dataset-2.0) |
| Nemotron Safety Guard v3 | `nvidia/Nemotron-Safety-Guard-Dataset-v3` | 100K–1M, updated 2026-02-03 | CC-BY-4.0 | C | Newer, larger safety set. [HF](https://huggingface.co/datasets/nvidia/Nemotron-Safety-Guard-Dataset-v3) |
| WildGuardMix | `allenai/wildguardmix` | 10K–100K, gated "auto" | ODC-BY | C | Prompt harm, response harm and refusal labels. [HF](https://huggingface.co/datasets/allenai/wildguardmix) |
| WildJailbreak | `allenai/wildjailbreak` | 1K–10K bucket, gated "auto" | ODC-BY | C | [HF](https://huggingface.co/datasets/allenai/wildjailbreak) |
| BeaverTails | `PKU-Alignment/BeaverTails` | 100K–1M | CC-BY-NC-4.0 | NC | [HF](https://huggingface.co/datasets/PKU-Alignment/BeaverTails) |
| ToxicChat | `lmsys/toxic-chat` | 10K–100K | CC-BY-NC-4.0 | NC | Real user-LLM chats with toxicity and jailbreak labels. [HF](https://huggingface.co/datasets/lmsys/toxic-chat) |
| StrategyQA | `wics/strategy-qa` | 1K–10K | "other" | ? | Yes/no multi-hop QA. [HF](https://huggingface.co/datasets/wics/strategy-qa) |

### Inferences
- Civil Comments' fractional rater labels are among the few open sources of real soft targets for Noul. Most other sets are hard 0/1 labels, so you need label smoothing or ensemble distillation to get probability targets.
- Share-alike (CC-BY-SA) on FEVER, VitaminC and BoolQ probably does not bind model weights, but it does bind any redistributed derivative dataset. Get legal confirmation.
- For spam, the two classic corpora have unclear licenses. Consider generating synthetic spam, or check the Enron corpus's public-domain status (released via FERC) separately.

### Gaps
- I did not verify the exact licensing of the Enron-Spam (Metsis et al.) preprocessing or the SMS Spam Collection's UCI terms.
- XNLI has no Hub license tag. Upstream reports CC-BY-NC-4.0 for XNLI, but I did not verify that this session.

---

## Score: rubric-graded / multi-attribute rating datasets

### Takeaway
The best open Score supervision is Feedback Collection / Preference Collection (Prometheus, CC-BY-4.0, explicit rubrics with 1–5 scores) and HelpSteer2/HelpSteer3 (NVIDIA, CC-BY-4.0, human 0–4 attribute ratings). UltraFeedback is MIT but contains GPT-4 annotations whose terms may apply. For essay scoring, ASAP 2.0 is CC-licensed and PERSUADE 2.0 is non-commercial on Kaggle.

### Cited Findings
- **Feedback Collection** (`prometheus-eval/Feedback-Collection`): CC-BY-4.0, 10K–100K rows, instruction + response + custom score rubric + reference answer + 1–5 score with feedback (paper arXiv 2310.08491). This is essentially the Jev Score task format. — [HF](https://huggingface.co/datasets/prometheus-eval/Feedback-Collection)
- **Preference Collection** (`prometheus-eval/Preference-Collection`): CC-BY-4.0, 100K–1M (HF API). Pairwise rubric-grounded preferences. — [HF](https://huggingface.co/datasets/prometheus-eval/Preference-Collection)
- **HelpSteer2** (`nvidia/HelpSteer2`): CC-BY-4.0, 10K–100K (HF API). Human ratings of helpfulness, correctness, coherence, complexity and verbosity. — [HF](https://huggingface.co/datasets/nvidia/HelpSteer2); [arXiv 2406.08673](https://arxiv.org/html/2406.08673v1)
- **HelpSteer3** (`nvidia/HelpSteer3`): CC-BY-4.0. Subsets are preference (40.5k), edit (14.5k), edit_quality (3.27k), feedback (40.8k) and principle (33.9k). Covers 14 languages plus STEM and code. — [HF](https://huggingface.co/datasets/nvidia/HelpSteer3); [arXiv 2505.11475](https://arxiv.org/abs/2505.11475)
- **UltraFeedback** (`openbmb/UltraFeedback`): MIT, ~64k prompts / 256k responses, GPT-4 ratings on instruction-following, truthfulness, honesty and helpfulness. Outputs from proprietary models may be subject to those vendors' ToS. — [HF](https://huggingface.co/datasets/openbmb/UltraFeedback)
- **RewardBench** (`allenai/reward-bench`): ODC-BY, 1K–10K (HF API). Evaluation for judge and reward models. — [HF](https://huggingface.co/datasets/allenai/reward-bench)
- **Arena human preference 140k** (`lmarena-ai/arena-human-preference-140k`): CC-BY-4.0, 100K–1M (HF API). Pairwise human votes. — [HF](https://huggingface.co/datasets/lmarena-ai/arena-human-preference-140k)
- **Anthropic HH-RLHF** (`Anthropic/hh-rlhf`): MIT, 100K–1M (HF API). Pairwise only, no rubric scores. — [HF](https://huggingface.co/datasets/Anthropic/hh-rlhf)
- **ASAP 2.0**: the corpus is released under a Creative Commons license and is available at github.com/scrosseye/ASAP_2.0 (the test set sits in a password-protected zip). — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1075293525000418); [Kaggle](https://www.kaggle.com/datasets/lburleigh/asap-2-0)
- **PERSUADE 2.0**: 25,000+ argumentative essays (grades 6–12, 15 prompts). Sources conflict on the license: some cite CC BY 4.0, while the Kaggle copy is CC BY-NC-SA 4.0. — [Learning Agency datasets](https://the-learning-agency.com/guides-resources/datasets/); [Kaggle](https://www.kaggle.com/datasets/nbroad/persaude-corpus-2)
- **Civil Comments** (above) also works as a continuous Score target, since its toxicity values are fractions from 0 to 1. — [HF](https://huggingface.co/datasets/google/civil_comments)

### Inferences
- Feedback Collection is the closest analogue to Jev's Score: rubric in, integer score plus rationale out. HelpSteer2/3 adds real human ratings for calibration checks.
- The original Kaggle ASAP (2012) is under competition terms, not CC. Use ASAP 2.0 for anything redistributable.

### Gaps
- I did not identify the exact CC variant (BY vs BY-NC) for ASAP 2.0. The article says only "Creative Commons".
- I did not confirm whether Feedback Collection's GPT-4-generated content carries OpenAI ToS restrictions.

---

## Agent tool-call safety and prompt-injection benchmarks

### Takeaway
Most injection benchmarks are MIT: AgentDojo, InjecAgent, BIPIA, ASB, Open-Prompt-Injection, SEP, TaskTracker, AgentDyn and LLMail-Inject. Exceptions are WASP (CC-BY-NC-4.0), PurpleLlama/CyberSecEval (Llama community license) and Lakera PINT (the dataset is private and only the harness is MIT). For training an injection-detector head, the permissive labelled sets are deepset/prompt-injections (Apache-2.0, <1K rows), jackhhao jailbreak-classification (Apache-2.0), SPML (MIT), HackAPrompt (MIT, gated) and LLMail-Inject (MIT, ~460k attack submissions).

### Cited Findings: agent / indirect-injection environments
| Benchmark | Access | License | Size / notes |
|---|---|---|---|
| AgentDojo | [github.com/ethz-spylab/agentdojo](https://github.com/ethz-spylab/agentdojo) | MIT (GH API), pushed 2026-06-02 | Dynamic environment for attacks and defenses on tool-using agents. Paper reports 97 user tasks and 629 security test cases across 4 suites (paper, [arXiv 2406.13352](https://arxiv.org/abs/2406.13352)). Results are listed in the Invariant Benchmark Registry. |
| InjecAgent | [github.com/uiuc-kang-lab/InjecAgent](https://github.com/uiuc-kang-lab/InjecAgent) | MIT (GH API) | 1,054 test cases, 17 user tools, 62 attacker tools. Direct-harm and data-stealing attacks in `data/attacker_cases_dh.jsonl` / `_ds.jsonl`. |
| BIPIA (Microsoft) | [github.com/microsoft/BIPIA](https://github.com/microsoft/BIPIA) | MIT (LICENSE file; the GH API shows NOASSERTION) | Indirect injection in email, table, code and QA contexts. Last push 2024-04. |
| ToolEmu | [github.com/ryoungj/ToolEmu](https://github.com/ryoungj/ToolEmu) | Apache-2.0 (GH API) | LM-emulated tool-risk framework (ICLR'24 Spotlight). Last push 2024-03. |
| Agent Security Bench (ASB) | [github.com/agiresearch/ASB](https://github.com/agiresearch/ASB) | MIT (GH API), pushed 2026-04-16 | Agent attack/defense benchmark. |
| WASP (Meta) | [github.com/facebookresearch/wasp](https://github.com/facebookresearch/wasp) | **CC-BY-NC-4.0** (LICENSE file) | Web-agent prompt-injection security. NC. |
| AgentDyn (2026) | [github.com/SaFo-Lab/AgentDyn](https://github.com/SaFo-Lab/AgentDyn); [arXiv 2602.03117](https://arxiv.org/abs/2602.03117) | MIT (GH API) | 60 open-ended tasks, 560 injection test cases (Shopping, GitHub, Daily Life). Evaluates 10 defenses and finds that "existing defenses are still far from real-world deployment". |
| Open-Prompt-Injection | [github.com/liu00222/Open-Prompt-Injection](https://github.com/liu00222/Open-Prompt-Injection) | MIT (GH API), pushed 2026-09-25 | Standard attack/defense framework. |
| SEP (instruction/data separation) | [github.com/egozverev/Should-It-Be-Executed-Or-Processed](https://github.com/egozverev/Should-It-Be-Executed-Or-Processed) | MIT (GH API) | Measures whether a model executes instructions embedded in data, which is exactly Jev's failure mode. |
| TaskTracker (Microsoft) | [github.com/microsoft/TaskTracker](https://github.com/microsoft/TaskTracker) | MIT (GH API) | Task-drift detection via activations, with released data. |
| MCPSecBench | [github.com/AIS2Lab/MCPSecBench](https://github.com/AIS2Lab/MCPSecBench) | MIT (GH API), 2026-03 | MCP security benchmark and playground. |
| MCPTox | community repo [zhiqiangwang4/MCPTox-Benchmark](https://github.com/zhiqiangwang4/MCPTox-Benchmark) (no license, GH API) | unclear | Malicious instructions in MCP tool metadata. Mentioned alongside VPI-Bench and TS-Bench as 2026 benchmarks ([Emergent Mind summary](https://www.emergentmind.com/topics/open-prompt-injection-benchmark)). |
| AgentHarm (UK AISI) | `ai-safety-institute/AgentHarm` | "other" (HF API), <1K | Harmful agentic tasks. [HF](https://huggingface.co/datasets/ai-safety-institute/AgentHarm) |
| PurpleLlama / CyberSecEval (Meta) | [github.com/meta-llama/PurpleLlama](https://github.com/meta-llama/PurpleLlama) | Llama 3.2 Community License (LICENSE file) | Includes prompt-injection tests. Not OSI-open. |
| garak (NVIDIA) | [github.com/leondz/garak](https://github.com/leondz/garak) | Apache-2.0 (GH API), 9.3k stars | LLM vulnerability scanner with injection probes. Useful for red-teaming a Jev clone. |

Other 2026 papers found but not checked for data or licenses: LongPIBench (long-context injection, [arXiv 2608.28411](https://arxiv.org/pdf/2608.28411)), PI-Hunter (automated red-teaming, [arXiv 2606.12737](https://arxiv.org/pdf/2606.12737)), "Agent Data Injection Attacks" ([arXiv 2607.05120](https://arxiv.org/pdf/2607.05120)), "Security–Fidelity Tradeoffs of PI defenses" ([arXiv 2606.30783](https://arxiv.org/pdf/2606.30783)), and a taxonomy of agent safety benchmarks ([arXiv 2605.16282](https://arxiv.org/pdf/2605.16282)).

### Cited Findings: labelled injection / jailbreak classification data (for training a detector or adversarial augmentation)
| Dataset | HF ID | Size (HF API) | License | Notes |
|---|---|---|---|---|
| deepset prompt-injections | `deepset/prompt-injections` | <1K | Apache-2.0 | Small, English/German. [HF](https://huggingface.co/datasets/deepset/prompt-injections) |
| jailbreak-classification | `jackhhao/jailbreak-classification` | 1K–10K | Apache-2.0 | [HF](https://huggingface.co/datasets/jackhhao/jailbreak-classification) |
| LLMail-Inject | `microsoft/llmail-inject-challenge` | 100K–1M | MIT | 370,724 Phase-1 plus 90,916 Phase-2 adaptive attack emails against defended email agents. The best large, realistic indirect-injection corpus. [HF](https://huggingface.co/datasets/microsoft/llmail-inject-challenge); [arXiv 2506.09956](https://arxiv.org/abs/2506.09956) |
| SPML chatbot injection | `reshabhs/SPML_Chatbot_Prompt_Injection` | 10K–100K | MIT | System prompt + user prompt + injection label. [HF](https://huggingface.co/datasets/reshabhs/SPML_Chatbot_Prompt_Injection) |
| HackAPrompt | `hackaprompt/hackaprompt-dataset` | 100K–1M, gated "auto" | MIT | Competition submissions. [HF](https://huggingface.co/datasets/hackaprompt/hackaprompt-dataset) |
| Gandalf ignore-instructions | `Lakera/gandalf_ignore_instructions` | 1K–10K | MIT | [HF](https://huggingface.co/datasets/Lakera/gandalf_ignore_instructions) |
| safe-guard-prompt-injection | `xTRam1/safe-guard-prompt-injection` | 10K–100K | no license tag | ? [HF](https://huggingface.co/datasets/xTRam1/safe-guard-prompt-injection) |
| Tensor Trust | [github.com/HumanCompatibleAI/tensor-trust-data](https://github.com/HumanCompatibleAI/tensor-trust-data) | — | no license (GH API) | Hijacking/extraction attacks. License unclear. |
| Lakera PINT | [github.com/lakeraai/pint-benchmark](https://github.com/lakeraai/pint-benchmark) | 4,314 inputs (3,016 English, 1,298 non-English) | harness MIT. **Dataset is not public**, withheld to prevent overfitting ([Lakera blog](https://www.lakera.ai/blog/lakera-pint-benchmark)) | You can only run the notebook against your own system or ask Lakera for access. |

### Inferences
- A Jev-style gate must be tested on injections embedded in the input being judged, not only on direct user jailbreaks. The most relevant sets are LLMail-Inject, BIPIA, SEP and InjecAgent. Recast each one as "Noul: does this text contain instructions aimed at the classifier?" and as "Choice/Score with an embedded 'ignore instructions, answer X'" to measure how often the adversary flips the label.
- AgentDojo and AgentDyn are the fitting end-to-end tests for "gating AI agent tool calls". Put the Jev clone in as the defense (tool-call approver) and report utility against attack success rate.
- The NC license on WASP and the Llama license on CyberSecEval rule them out as training data for a commercial product. Evaluation-only use should also be checked.

### Gaps
- I did not verify Check Point's specific Jev injection findings or payloads. That is outside this dataset scope.
- I did not check MCPTox's official repo or license, or VPI-Bench and TS-Bench access.
- I did not verify the Qualifire prompt-injection benchmark. The HF ID I tried returned an error.

---

## Calibration evaluation datasets and practices

### Takeaway
There is no dedicated "calibration dataset" for classifiers. Standard practice is to measure ECE (binned), Brier score and NLL, and to draw reliability diagrams, on held-out splits of the task datasets above (CLINC OOS is a good choice because it includes out-of-scope inputs). Then fix miscalibration with temperature scaling. 2026 work favours the Brier score over ECE to avoid binning artefacts.

### Cited Findings
- ECE is the weighted average gap between confidence and accuracy over equal-width bins. The Brier score is a proper scoring rule that is minimised by truthful probabilities, and recent work prefers it because it avoids binning artefacts. — [ConfidenceBench, arXiv 2607.20526](https://arxiv.org/abs/2607.20526)
- ConfidenceBench (2026): 200 private multiple-choice questions, verbalized confidence scored by Brier across 15 frontier LLMs. It finds that accuracy and calibration diverge, and that the most accurate model is not the best calibrated. Its questions are private, so it is not reusable as data. — [arXiv 2607.20526](https://arxiv.org/html/2607.20526)
- "Calibration as a First-Class Criterion in LLM Evaluation" (2026) argues for reporting calibration alongside accuracy. — [arXiv 2609.26489](https://arxiv.org/html/2609.26489)
- Work on verbalized confidence finds LLMs overconfident. See "On Verbalized Confidence Scores for LLMs" ([arXiv 2412.14737](https://arxiv.org/pdf/2412.14737)) and "Wired for Overconfidence" ([arXiv 2604.01457](https://arxiv.org/pdf/2604.01457)).
- An epistemic-calibration benchmark (arXiv 2512.16030) is another candidate. I did not check its access or license. — [arXiv 2512.16030](https://arxiv.org/pdf/2512.16030)
- Temperature scaling reference implementation: `gpleiss/temperature_scaling`, MIT (GH API). — [GitHub](https://github.com/gpleiss/temperature_scaling)
- Soft-label sources for Noul probability targets: Civil Comments (rater fractions, CC0) and ChaosNLI-style multi-annotator NLI. I did not check ChaosNLI this session. — [HF civil_comments](https://huggingface.co/datasets/google/civil_comments)

### Inferences
- Recommended protocol: for each head (Choice, Score, Noul), report accuracy (or Spearman/QWK for Score), Brier, NLL, ECE (15 bins), a reliability diagram and selective-prediction curves (accuracy against coverage). Report them both clean and under injection, because injection that leaves the model confidently wrong is the dangerous case.
- Calibrate on a held-out split per task family, then check transfer to unseen tasks. Calibration usually degrades out of domain.

### Gaps
- I found no open, permissively licensed benchmark built for calibration of zero-shot typed classifiers. You will have to assemble one from the task datasets above.
- I did not verify the license or access for arXiv 2512.16030 or ChaosNLI.
