# Kaggle datasets: access and licences (verified 2026-09-26)

Scope: licence and access status only. The subagent's full write-up was blocked by a safety filter, so this file keeps only access and licence facts. Content details for the useful sets are in [datasets_public.md](datasets_public.md) (upstream sources).

## Access (tested)
- **Public datasets:** download **without** a Kaggle account or API token, via `https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}` (redirects to a signed GCS zip; worked for 14 datasets). Metadata (`/api/v1/datasets/metadata/{owner}/{slug}`) and search (`/api/v1/datasets/list?search=`) also work without login. **VERIFIED**
- **Competition data:** returns 401 without login. It needs an account, accepting the rules, and a `kaggle` CLI token. **VERIFIED**

## Licence rule for Kaggle
Kaggle's licence label is often **wrong for mirrors**. A mirror inherits the **original** licence, so always check the upstream source. **VERIFIED examples:**

| Kaggle mirror of | Kaggle label | Original licence (source) | Notes |
|---|---|---|---|
| glaive-function-calling-v2 | CC0 | **Apache-2.0** (HF) | use the original |
| ToolBench | CC BY 4.0 | Apache-2.0, "research and education only" (original) | ⚠️ research-only wording → avoid for commercial |
| xlam-function-calling-60k | Unknown / Other | **CC-BY-4.0**, gated, card says "for research purposes only" | ⚠️ unclear → avoid for commercial |
| NL2SH-ALFA | — | **MIT** (HF) | OK |
| JBB-Behaviors | — | **MIT** (HF) | OK |
| marclove/llama_functions | — | CC-BY-SA-4.0 | share-alike |
| verazuo/jailbreak_llms | — | **MIT** (GitHub) | OK |
| Morzeux/HttpParamsDataset | — | **MIT** (GitHub) | OK |
| TellinaTool/nl2bash | — | **GPL-3.0** (GitHub) | ⚠️ copyleft → avoid |
| SafeAgentBench | — | **no licence** | avoid |
| llm-security-research/malicious-prompts | — | **no licence** | avoid |
| tldr-pages | MIT | **CC-BY-4.0** (page content) | OK with attribution |
| SMS Spam Collection, PhiUSIIL phishing (UCI) | — | **CC BY 4.0** (UCI) | OK |

## Kaggle competitions (rules pages read)

| Competition | Data licence | Commercial use |
|---|---|---|
| Jigsaw Agile Community Rules | CC0 (Reddit comments; Reddit terms may still apply) | Allowed, with care |
| **AI Agent Security – Multi-Step Tool Attacks (2026)** | **MIT** | **Allowed** (needs an account) |
| AI Village CTF @ DEFCON31 | CC BY 4.0 | Allowed |
| gpt-oss-20b Red-Teaming | CC BY 4.0 (no sponsor data) | n/a |
| LLM Prompt Recovery | Apache-2.0 | Allowed |
| LMSYS Chatbot Arena; WSDM Cup Multilingual Arena; LLM Classification Finetuning | CC BY-NC 4.0 | **No** |
| LLMs – You Can't Please Them All | competition use only | **No** |
| Jigsaw toxicity; LLM – Detect AI Generated Text | "subject to competition rules" | **No** |

## ⚠️ Exclusion (our Rule 3)
`sehastrajits/windows-troubleshooting-llm-agent-benchmark` contains `jev_predictions.csv` and baseline runs marked "with_jev". These are **Jev outputs**, so they must never be used for training (TypeSafe MCA 2.3(b)). If this dataset is used at all, exclude those files.
