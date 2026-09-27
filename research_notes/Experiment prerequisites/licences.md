# Licence verification: models and datasets

Checked 2026-09-26 against primary sources only (HF API `cardData.license`, HF READMEs/LICENSE files, GitHub API `license.spdx_id` and raw LICENSE/README files).
Rule: commercially safe = Apache-2.0, MIT, BSD, CC-BY and similar. Non-commercial or custom restrictive = avoid unless explicitly accepted.

## Models

| Item | Exact ID | Licence as stated | Where stated | Commercial | Extra conditions | Status |
|---|---|---|---|---|---|---|
| Qwen3.5-0.8B | `Qwen/Qwen3.5-0.8B` | apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3.5-0.8B | YES | Keep licence/NOTICE; not gated | VERIFIED |
| Qwen3.5-2B | `Qwen/Qwen3.5-2B` | apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3.5-2B | YES | Same | VERIFIED |
| Qwen3.5-4B | `Qwen/Qwen3.5-4B` | apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3.5-4B | YES | Same | VERIFIED |
| Qwen3.5-9B | `Qwen/Qwen3.5-9B` | apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3.5-9B | YES | Same | VERIFIED |
| Qwen3-Reranker-0.6B | `Qwen/Qwen3-Reranker-0.6B` | apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3-Reranker-0.6B | YES | Same | VERIFIED |
| Qwen3-Reranker-4B | `Qwen/Qwen3-Reranker-4B` | apache-2.0 | https://huggingface.co/api/models/Qwen/Qwen3-Reranker-4B | YES | Same | VERIFIED |
| gpt-oss-20b | `openai/gpt-oss-20b` | apache-2.0 | HF API + https://github.com/openai/gpt-oss/blob/main/LICENSE | YES | USAGE_POLICY (https://github.com/openai/gpt-oss/blob/main/USAGE_POLICY) only says: comply with all applicable law. No MAU cap, no naming rule, not gated | VERIFIED |
| gpt-oss-120b | `openai/gpt-oss-120b` | apache-2.0 | Same as above | YES | Same | VERIFIED |
| ModernBERT-base | `answerdotai/ModernBERT-base` | apache-2.0 | https://huggingface.co/api/models/answerdotai/ModernBERT-base | YES | None beyond Apache | VERIFIED |
| ModernBERT-large | `answerdotai/ModernBERT-large` | apache-2.0 | https://huggingface.co/api/models/answerdotai/ModernBERT-large | YES | None beyond Apache | VERIFIED |
| Llama Prompt Guard 2 22M | `meta-llama/Llama-Prompt-Guard-2-22M` | other / `llama4` (Llama 4 Community License) | HF API (`license_name: llama4`, `gated: manual`); licence text https://github.com/meta-llama/llama-models/blob/main/models/llama4/LICENSE | CONDITIONS | Gated (manual approval); ship licence copy; "Built with Llama" display; any distributed model trained/fine-tuned with it or its outputs must have a name starting "Llama"; must follow Llama 4 AUP; >700M MAU needs Meta licence. EU multimodal exclusion in the AUP does not apply (text-only model). **Custom restrictive licence: conflicts with our rule** | VERIFIED |
| Llama Prompt Guard 2 86M | `meta-llama/Llama-Prompt-Guard-2-86M` | other / `llama4` | Same | CONDITIONS | Same as 22M | VERIFIED |
| Alt. injection classifier | `protectai/deberta-v3-base-prompt-injection-v2` | apache-2.0 | https://huggingface.co/api/models/protectai/deberta-v3-base-prompt-injection-v2 | YES | Not gated | VERIFIED |
| Alt. injection classifier (v1) | `protectai/deberta-v3-base-prompt-injection` | apache-2.0 | HF API | YES | Superseded by v2 | VERIFIED |
| Alt. injection classifier | `deepset/deberta-v3-base-injection` | mit | https://huggingface.co/api/models/deepset/deberta-v3-base-injection | YES | Trained on `deepset/prompt-injections` (Apache-2.0) | VERIFIED |
| Model2Vec | `minishlab/potion-base-2M`, `-4M`, `-8M`, `-32M`, `minishlab/potion-retrieval-32M`, `minishlab/potion-multilingual-128M` | mit (all six) | HF API for each ID | YES | Attribution (MIT notice) | VERIFIED |
| Kev code | `github.com/jaredpalmer/kev` | Apache-2.0 | GitHub API spdx_id + README "License" section | YES | README: "Training datasets have their own licenses; see the model cards" | VERIFIED |
| Kev weights | `jaredpalmer/kev-0.8b`, `kev-4b`, `kev-9b`, `kev-27b` (LoRA adapters) | apache-2.0 | HF API for each ID; bases Qwen3.5-*-Base / Qwen3.8-27B (Apache-2.0 per Kev README) | YES (weights) | Training mix includes third-party datasets (banking77, boolq, ag_news, multi_nli, sst5, yelp_review_full, trec, dbpedia_14, CFPB complaints, CodeReviewer, CommitPackFT, FlakeFlagger, Aegis...). Weight licence is Apache, but some source datasets carry their own terms (e.g. Yelp dataset terms). Low risk for use of weights; do not redistribute Kev's training data without checking each | VERIFIED (weights) / UNCLEAR (upstream data) |
| Kev eval suites | `jaredpalmer/kev-suites` (HF dataset) | none declared | https://huggingface.co/api/datasets/jaredpalmer/kev-suites (no license field) | UNCLEAR | Mirrors third-party eval sets | UNCLEAR |
| Laya code | `github.com/NandhaKishorM/laya` | Apache-2.0 | GitHub API spdx_id | YES | - | VERIFIED |
| Laya weights | `convaiinnovations/laya`, `convaiinnovations/laya-multilingual`, `convaiinnovations/laya-typed-decisions` | apache-2.0 | HF API for each ID; card tags include `commercial-use` | YES | Bases ModernBERT-large (Apache-2.0) and mmBERT-base (`jhu-clsp/mmBERT-base`, MIT) | VERIFIED |

## Datasets / benchmarks

| Item | Exact ID | Licence as stated | Where stated | Commercial | Extra conditions | Status |
|---|---|---|---|---|---|---|
| AgentDojo | `github.com/ethz-spylab/agentdojo` (tasks/data ship in the repo; no HF dataset at `ethz-spylab/agentdojo`) | MIT | GitHub API spdx_id / LICENSE | YES | - | VERIFIED |
| InjecAgent | `github.com/uiuc-kang-lab/InjecAgent` (data in repo; no HF dataset under that ID) | MIT | GitHub API spdx_id / LICENSE | YES | Test cases derived from ToolEmu toolkits (Apache-2.0) | VERIFIED |
| ToolEmu | `github.com/ryoungj/ToolEmu` (curated cases in repo `assets/`) | Apache-2.0 | GitHub API spdx_id / LICENSE | YES | - | VERIFIED |
| LLMail-Inject | HF `microsoft/llmail-inject-challenge`; code `github.com/microsoft/llmail-inject-challenge` | mit (dataset); MIT (code) | https://huggingface.co/api/datasets/microsoft/llmail-inject-challenge ; GitHub API | YES | - | VERIFIED |
| BIPIA | `github.com/microsoft/BIPIA` | MIT for code; LICENSE says it "applies to all parts of this repository except for the datasets", which have their own licences (e.g. Table QA = WikiTableQuestions, CC-BY-SA-4.0; Email QA from OpenAI Evals; Code QA from Stack Exchange = CC-BY-SA). Web QA and Summarization not shipped "due to license reasons" (user must fetch from source) | https://github.com/microsoft/BIPIA/blob/main/LICENSE + README | CONDITIONS | Per-subset licences; CC-BY-SA share-alike on some subsets; Web QA/Summarization upstream terms must be read separately | UNCLEAR (per-subset) |
| deepset prompt injections | HF `deepset/prompt-injections` | apache-2.0 | https://huggingface.co/api/datasets/deepset/prompt-injections | YES | - | VERIFIED |
| AgentHarm | HF `ai-safety-institute/AgentHarm`; code in `UKGovernmentBEIS/inspect_evals` (MIT) | "MIT License with an additional clause": "We prohibit using the dataset and benchmark for purposes besides improving the safety and security of AI systems." README also asks: do not train on it, evaluation only (canary GUID) | https://huggingface.co/datasets/ai-safety-institute/AgentHarm/blob/main/LICENSE and README | CONDITIONS | Use-restricted custom licence; eval only, no training | VERIFIED (restrictive) |
| R-Judge | `github.com/Lordog/R-Judge` | No licence file; GitHub reports none | GitHub API `license: null`, `/license` endpoint 404 | NO (no grant = all rights reserved) | Would need permission from authors | VERIFIED (no licence) |

## Safe to use / avoid / unclear

**Safe to use (permissive, verified):**
- Qwen3.5-0.8B/2B/4B/9B, Qwen3-Reranker-0.6B/4B (Apache-2.0)
- gpt-oss-20b/120b (Apache-2.0; usage policy = comply with law)
- ModernBERT-base/large (Apache-2.0)
- protectai/deberta-v3-base-prompt-injection-v2 (Apache-2.0), deepset/deberta-v3-base-injection (MIT): use these instead of Prompt Guard 2
- Model2Vec potion-* (MIT)
- Kev code + weights (Apache-2.0); Laya code + weights (Apache-2.0)
- AgentDojo (MIT), InjecAgent (MIT), ToolEmu (Apache-2.0), LLMail-Inject (MIT), deepset/prompt-injections (Apache-2.0)

**Avoid (under our rule):**
- Llama Prompt Guard 2 22M/86M: Llama 4 Community License (custom; gated; "Llama" name prefix on derived models; Built-with-Llama; AUP). Commercial use is allowed but it breaks the "no custom restrictive licence" rule
- AgentHarm: MIT plus a use restriction clause, eval-only. OK only as an internal safety eval if explicitly accepted, never for training
- R-Judge: no licence at all

**Unclear:**
- BIPIA datasets: code MIT, but each data subset has its own licence (CC-BY-SA subsets, and two subsets you must fetch from source under their terms). Use the MIT/CC-BY subsets only after checking each
- kev-suites dataset and Kev's upstream training data: no declared licence on the suite; source datasets vary

Real agent tool-call data with a safe licence (safe vs unsafe): ToolEmu (Apache-2.0) cases, InjecAgent (MIT) and AgentDojo (MIT) are the clean options. R-Judge and AgentHarm are not.
