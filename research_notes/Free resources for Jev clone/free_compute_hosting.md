# Free GPU Compute and Free Hosting for a Jev-like Decision Model

Research date: 2026-09-26. Blog and aggregator sources are marked as such. Official docs are preferred wherever they could be fetched. Quotas on these platforms change often, so re-check before relying on any number.

## Free GPU notebooks and credits: quotas, hardware, and restrictions

### Takeaway
Kaggle (about 30 GPU-h/week on a P100 or 2x T4 16GB) and Modal ($30/month in credits that renew each month) are the most useful free training options. Colab free gives you a T4, but with no guaranteed limits. Lightning AI gives about 15 credits/month. Paperspace free machines are old M4000/P4000 cards. Big-cloud trials mostly block GPUs.

### Cited Findings
**Kaggle Notebooks**
- The weekly GPU quota is about 30 hours. It is a "floating" quota that can vary week to week — [Kaggle GPU docs](https://www.kaggle.com/docs/efficient-gpu-usage); [Kaggle floating quota announcement](https://www.kaggle.com/product-feedback/173129)
- GPU options: 1x P100 16GB VRAM with 32GB RAM, or 2x T4 (16GB each) with 32GB RAM. Both options draw from the same quota — [Kaggle T4 announcement](https://www.kaggle.com/product-feedback/361104); [aicreditmart 2026 guide (aggregator)](https://aicreditmart.com/ai-credits-providers/kaggle-free-gpu-tpu-30-hours-week-access-guide-2026/)
- The maximum session length is reported as 12 hours in some sources and 9 hours in others. They conflict, so check the Kaggle UI — [Kaggle forum](https://www.kaggle.com/general/286404); [perlod tutorial](https://perlod.com/tutorials/kaggle-gpu-training-with-best-configs/)
- Kaggle announced that Colab Pro subscribers can unlock extra Kaggle GPU quota — [Kaggle announcement](https://www.kaggle.com/product-announcements/575468)

**Google Colab (free)**
- Official FAQ: free notebooks run "for at most 12 hours, depending on availability". Idle runtimes are terminated, but the idle timeout is not published. GPU types "vary over time" — [Colab FAQ](https://research.google.com/colaboratory/faq.html)
- Third-party reports put the idle disconnect at about 90 minutes and say the free GPU is normally a T4 — [Hivenet guide](https://www.hivenet.com/post/google-colaboratory-gpu-complete-guide-to-free-cloud-gpu-access-and-limitations); [joshthompson 2026 guide](https://joshthompson.co.uk/ai/google-colab-2026-guide-free-compute-automations-pro-tips/)
- Disallowed on the free tier: hosting files, serving media, or "providing web services unrelated to interactive computing"; SSH or remote desktop; bypassing the notebook UI; multiple accounts; proxies; mining; distributed-compute workers. This means you cannot host a demo API from Colab free — [Colab FAQ](https://research.google.com/colaboratory/faq.html)
- The FAQ says nothing explicit about commercial use — [Colab FAQ](https://research.google.com/colaboratory/faq.html)

**Lightning AI**
- Free plan: 15 credits/month (about $1 each), roughly 22 T4 GPU-hours. Credits don't roll over. Free GPUs are T4, L4, A10G, and L40S, with no A100/H100/H200. Verifying a phone number unlocks a 7-hour GPU bonus. Storage is 10GB Drive plus 100GB Studio. Studios restart every 4 hours. Source dated 2026-02-21 (aggregator; the official pricing page did not load) — [aicreditmart Lightning guide](https://aicreditmart.com/ai-credits-providers/lightning-ai-free-plan-22-gpu-hours-month-guide-2026/)
- The official billing FAQ and student pages exist but could not be fetched — [Lightning billing docs](https://lightning.ai/docs/platform/overview/faq/billing); [Lightning students](https://lightning.ai/docs/team-management/academia/students)

**Modal**
- Starter plan: $0/month, with $30/month in compute credits and a limit of 10 concurrent GPUs. Startups can apply for credits, and academics can get "up to $10k free compute credits" — [Modal pricing](https://modal.com/pricing)
- Per-second GPU prices: T4 $0.000164 (about $0.59/h), L4 $0.000222 (about $0.80/h), A10 $0.000306 (about $1.10/h), A100-40GB $0.000583 (about $2.10/h), A100-80GB $0.000694 (about $2.50/h), H100 $0.001097 (about $3.95/h) — [Modal pricing](https://modal.com/pricing)
- Aggregators say no credit card is needed on Starter and credits don't roll over. They estimate $30 buys about 50 T4 hours or about a dozen A100 hours. My figure is about 14h on A100-40GB at the listed rate — [aicreditmart Modal guide](https://aicreditmart.com/ai-credits-providers/modal-free-tier-how-to-get-30-month-in-compute-credits-2026/); [eesel](https://www.eesel.ai/blog/modal-ai-pricing)

**Paperspace (DigitalOcean)**
- The Free plan still exists. It includes 5GB storage and the "Free GPU (M4000)" and "Free P4000" machines, usable "only for Notebooks in private workspaces". No deprecation notice as of the docs verification date, 2026-07-13 — [DigitalOcean Paperspace pricing](https://docs.digitalocean.com/products/paperspace/pricing/)
- Older sources say free sessions last up to 6 hours. Availability of free machines is often poor — [yangmao.ai (aggregator)](https://yangmao.ai/en/compute/paperspace/)

**SageMaker Studio Lab**
- No credit card or AWS account needed. GPU sessions last up to 4 hours, with a limit of 4 GPU-hours per 24 hours. Older sources say 8h/day — [Spheron 2026 comparison](https://www.spheron.network/blog/google-colab-alternatives-8-gpu-clouds-compared-2026/); [DataCamp](https://www.datacamp.com/tutorial/sagemaker-studio-lab)
- UNVERIFIED: one 2026 search summary said AWS would stop accepting new Studio Lab sign-ups on 2026-07-30. I could not find an AWS primary source, so treat this as unconfirmed — [Spheron 2026 comparison (possible origin)](https://www.spheron.network/blog/google-colab-alternatives-8-gpu-clouds-compared-2026/)

**Hyperscaler trials**
- Google Cloud: the $300 Free Trial does not allow GPUs on VMs. You must upgrade to a paid account and request GPU quota — [Google Cloud free program docs](https://docs.cloud.google.com/free/docs/free-cloud-features); [gce-discussion](https://groups.google.com/g/gce-discussion/c/1hWhtmackSE)
- AWS: the free tier covers only micro instances with no GPU. Hyperscaler trial credits usually run $200–300 and expire in 30–90 days — [GMI Cloud (vendor blog)](https://www.gmicloud.ai/blog/where-can-i-get-free-gpu-cloud-trials-in-2026-a-complete-guide)

### Inferences
- The best free training stack: prototype locally on the Mac with MLX, run the main LoRA/QLoRA jobs on Kaggle (30h/week of 16GB GPU), and use Modal's $30 for burst jobs on an A10/A100 or for scripted, reproducible runs. Kaggle and Colab are interactive notebooks, so long unattended runs risk being cut off.
- Hyperscaler trials are practically useless for GPU fine-tuning unless you get startup-program credits (Google for Startups, AWS Activate, Microsoft for Startups). Those need an application and I did not research them.

### Gaps
- No official Lightning AI pricing page could be fetched. The 15 credits/month figure comes from an aggregator.
- Kaggle's current session cap (9h vs 12h) and whether Kaggle forbids commercial use of notebook outputs were not confirmed.
- Azure free account ($200 for 30 days) GPU eligibility was not checked.
- Current amounts for startup credit programs (Google for Startups, AWS Activate, Microsoft) were not researched.

## Free model hosting for a demo API

### Takeaway
Hugging Face Spaces CPU basic (2 vCPU / 16GB RAM, free) and Oracle Always Free ARM (4 OCPU / 24GB) can realistically serve a small quantized decision model or encoder on CPU. ZeroGPU is Gradio-only and gives free users just 5 minutes of GPU a day. Cloudflare Workers AI only accepts LoRAs on its own base models. Render free has 512MB RAM, which is too little for anything larger than a tiny encoder. Fly.io and Railway no longer have real free tiers.

### Cited Findings
**Hugging Face Spaces**
- CPU basic is free: 2 vCPU, 16GB RAM, 50GB of non-persistent disk. A Space sleeps after 48h without activity and wakes on the next visit. Custom sleep times need paid hardware — [HF Spaces overview](https://huggingface.co/docs/hub/en/spaces-overview); [HF space runtime docs](https://huggingface.co/docs/huggingface_hub/en/package_reference/space_runtime)
- ZeroGPU hardware: `large` is half an RTX Pro 6000 Blackwell (48GB, 1x quota). `xlarge` is a full card (96GB, 2x quota). Calls default to 60s, which can be raised with `duration=` — [HF ZeroGPU docs](https://huggingface.co/docs/hub/en/spaces-zerogpu)
- Daily ZeroGPU quota: unauthenticated users 2 min, free accounts 5 min, PRO 40 min, Enterprise 60 min. The quota is charged to the visitor, not the Space owner. PRO users can pay $1 per 10 GPU-minutes beyond the quota — [HF ZeroGPU docs](https://huggingface.co/docs/hub/en/spaces-zerogpu)
- A free account can host up to 2 ZeroGPU Spaces if it is in good standing (verified email, account older than 30 days). PRO accounts get 10 — [HF ZeroGPU docs](https://huggingface.co/docs/hub/en/spaces-zerogpu)
- ZeroGPU works only with the Gradio SDK, needs PyTorch 2.8+, and does not support `torch.compile` (ahead-of-time compilation is supported) — [HF ZeroGPU docs](https://huggingface.co/docs/hub/en/spaces-zerogpu)
- Forum reports say free ZeroGPU usage got worse around April 2026 — [HF forum](https://discuss.huggingface.co/t/free-account-zerogpu-quota-issue/175180)

**Cloudflare Workers AI**
- The free allocation is 10,000 Neurons/day. Above that it costs $0.011 per 1,000 Neurons — [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/)
- LoRA adapters are supported only on selected non-quantized catalog base models (Mistral, Llama, and Gemma variants). Rank must be ≤8, "larger ranks up to 32" are mentioned, adapters must be under 300MB, and the limit is 100 adapters per account. The docs do not describe uploading a full custom base model — [Workers AI LoRA docs](https://developers.cloudflare.com/workers-ai/features/fine-tunes/loras/)

**Render / Fly.io / Railway**
- Render free web services: 512MB RAM, 750 instance-hours/month. They spin down after 15 minutes idle, and a cold start takes about 1 minute — [Render article](https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026); [dev.to comparison 2026](https://dev.to/pavel-hostim/render-vs-railway-vs-flyio-pricing-compared-2026-2e5p)
- Fly.io has no free tier for new users. It needs a credit card, and the trial is 2 VM-hours or 7 days — [saaspricepulse 2026](https://www.saaspricepulse.com/blog/flyio-free-tier-2026)
- Railway dropped its free tier in 2023. New accounts get a one-time $5 trial, then the Hobby plan costs $5/month — [dev.to comparison 2026](https://dev.to/pavel-hostim/render-vs-railway-vs-flyio-pricing-compared-2026-2e5p)

**Oracle Cloud Always Free**
- Ampere A1: up to 4 ARM OCPUs and 24GB RAM, free (as of Feb 2026) — [easecloud 2026 guide](https://blog.easecloud.io/ai-cloud/launch-oracle-cloud-llms-in/); [Ampere/OCI](https://amperecomputing.com/products/partners/oracle-cloud)
- A 7B Q4_K_M model runs at about 5–8 tok/s and a 13B Q4 at about 3–4 tok/s on a 4 OCPU / 24GB instance. llama.cpp has ARM NEON optimizations — [easecloud](https://blog.easecloud.io/ai-cloud/launch-oracle-cloud-llms-in/); [Tiffena Kou benchmark](https://tiffena.me/blog/ai-infrastructure/benchmark-cpu-only-llm-inference-oracle-ampere-a1-llama.cpp-ollama-docker/); [Oracle blog](https://blogs.oracle.com/ai-and-datascience/smaller-llama-llm-models-cost-efficient-ampere-cpus)

### Inferences
- A Jev-style model returns short structured output (Choice / Score / probability), not long text, so CPU serving is enough. An encoder classifier (DeBERTa or ModernBERT scale) or a 0.5–1.5B GGUF model answers in well under a second or two on HF CPU basic or on Oracle A1. Oracle A1 is the only free option that stays always on, allows a custom API (FastAPI or llama.cpp server), and has no sleep.
- ZeroGPU suits a public Gradio demo of a 3–8B model, since each short call uses a few seconds of the visitor's quota. It does not work as a programmatic API backend for sustained traffic.
- Cloudflare works only if the Jev clone is a LoRA on one of its supported catalog models with rank ≤8–32. A custom encoder head or a Qwen-based model would not deploy there, based on the docs I fetched.
- Render's 512MB free tier fits only a tiny quantized encoder (for example ONNX int8 MiniLM) and has about 1 minute of cold start.

### Gaps
- Whether Oracle A1 capacity is actually available in popular regions, and Oracle's idle-instance reclamation policy, were not verified from Oracle docs.
- The exact current list of Cloudflare LoRA-compatible models (for example whether Qwen or newer Llama/Gemma versions are included) and the Neuron cost per request were not retrieved.
- HF CPU Space commercial-use terms were not checked.

## Session limits, idle timeouts, allowed use, and practical gotchas

### Takeaway
Every free notebook limits sessions to somewhere between 4 and 12 hours. Save checkpoints often, keep datasets and models on the HF Hub, and never use notebooks to host an API.

### Cited Findings
- Colab: at most 12h, early termination depending on demand and your recent usage, no published idle timeout (about 90 min reported by third parties), no web serving, no SSH — [Colab FAQ](https://research.google.com/colaboratory/faq.html); [Hivenet](https://www.hivenet.com/post/google-colaboratory-gpu-complete-guide-to-free-cloud-gpu-access-and-limitations)
- Kaggle: about 30h/week floating quota, 9–12h sessions (sources conflict) — [Kaggle docs](https://www.kaggle.com/docs/efficient-gpu-usage)
- Lightning: Studio restarts every 4h and storage persists — [aicreditmart](https://aicreditmart.com/ai-credits-providers/lightning-ai-free-plan-22-gpu-hours-month-guide-2026/)
- Studio Lab: 4h GPU per 24h — [Spheron](https://www.spheron.network/blog/google-colab-alternatives-8-gpu-clouds-compared-2026/)
- Paperspace free: private notebooks only — [DO docs](https://docs.digitalocean.com/products/paperspace/pricing/)
- HF ZeroGPU: default 60s per call, Gradio only, free hosting needs an account older than 30 days — [HF ZeroGPU docs](https://huggingface.co/docs/hub/en/spaces-zerogpu)
- HF CPU Space: sleeps after 48h idle, 50GB disk that does not persist — [HF Spaces overview](https://huggingface.co/docs/hub/en/spaces-overview)
- Render: 15-min idle spin-down — [Render](https://render.com/articles/platforms-with-a-real-free-tier-for-developers-in-2026)

### Inferences
- Gotchas: P100 and T4 have no bf16 support and no FlashAttention-2, so use fp16 or QLoRA. A 2x T4 setup is two separate 16GB cards, not one 32GB pool, so large models need device_map or DDP. Colab and Kaggle forbid multiple accounts.
- Commercial use: none of the free notebook terms I retrieved explicitly allow or ban commercial training. The model licence (Qwen / Llama / Gemma) is probably the tighter constraint.

### Gaps
- Explicit commercial-use clauses for Kaggle, Colab free, Lightning free, and Modal Starter were not found.

## Rough estimate: model sizes that can be LoRA-fine-tuned within each free quota

### Takeaway
A 16GB T4 or P100 (Kaggle, Colab) handles QLoRA on models up to about 7–8B and full LoRA on 0.5–3B models or any encoder. Kaggle's 30h/week is enough for several 8B QLoRA runs on a dataset of about 10–50k short examples. Modal's $30 buys about 14h on an A100-40GB.

### Cited Findings
- Hardware VRAM: Kaggle P100 16GB and T4 16GB (x2) — [Kaggle](https://www.kaggle.com/product-feedback/361104). Modal A100 40/80GB at $2.10–2.50/h — [Modal pricing](https://modal.com/pricing). Lightning free up to L40S (48GB) — [aicreditmart](https://aicreditmart.com/ai-credits-providers/lightning-ai-free-plan-22-gpu-hours-month-guide-2026/)

### Inferences (no direct source; standard memory arithmetic, verify empirically)
| Platform | Free GPU budget | Encoder classifier (≤400M) | LoRA 0.5–3B (fp16) | QLoRA 7–8B (4-bit) |
|---|---|---|---|---|
| Kaggle | ~30h/wk, 16GB P100 / 2x T4 | Easy | Yes | Yes (short seqs, batch 1–4, grad checkpointing) |
| Colab free | ≤12h/session, T4 16GB, unguaranteed | Easy | Yes | Yes, but risk of disconnects |
| Lightning free | ~15 credits/mo (~22 T4-h, fewer on L40S) | Easy | Yes | Yes; on L40S 48GB also bf16 LoRA 8B |
| Modal Starter | $30/mo ≈ 50 T4-h / ≈14 A100-40GB-h | Easy | Yes | Yes, fast on A100 |
| Paperspace free | M4000 8GB / P4000 8GB | Yes | ~0.5–1.5B QLoRA | Unlikely |
| Studio Lab | 4h/day T4-class | Yes | Yes | Tight per-session |
| ZeroGPU | Inference only, 5 min/day | n/a | n/a | n/a |
- Memory arithmetic: 8B at 4-bit is about 5GB of weights. With LoRA adapters, optimizer state, and activations at seq len about 512–1024, the total is about 10–14GB, which fits on 16GB. A 3B model in fp16 is about 6GB of weights, plus LoRA, which fits on 16GB.
- For a Choice/Score/probability model, a fine-tuned encoder with classification and regression heads, or a 0.5–1.5B decoder, probably covers most of the task. Both train in minutes to an hour on any free GPU, or locally on the Apple Silicon Mac with MLX or PyTorch MPS.

### Gaps
- No benchmark source was fetched for tokens/sec or hours per epoch when doing QLoRA 8B on a T4 or P100. Measure on a small pilot run.
