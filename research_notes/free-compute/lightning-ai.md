# Lightning AI free tier (checked 2026-10-01)

## Summary
- The free tier is **not 80 GPU hours every month**. It is a **one-time credit grant**: 5 credits at sign-up, 25 more if you add a card (30 total, 1 credit = $1). Lightning says 30 credits is "~80 GPU hours on interruptible machines" (T4). Credits "do not accumulate" and may change at any time.
- Plus 1 free **CPU** Studio (4 CPU). GPUs always cost credits.
- Phone number (real, not virtual) is required. One credit grant per person.
- Remote control from a Mac works: `pip install lightning-sdk`, `lightning login`, `lightning studio start/cp/stop`, Python `studio.run("cmd")`, and normal SSH.
- No non-commercial restriction found for research use. Free-tier-specific terms are UNCLEAR (the terms page is an enterprise-style agreement).
- Verdict: good for about 80 h of T4 batch work in total, one time. Not a recurring weekly source like Kaggle.

## Facts
| Fact | Status | Source | Notes |
|---|---|---|---|
| Free credits: 5 at sign-up, +25 with a card; expire 12 months; 1 credit = $1 | VERIFIED | https://lightning.ai/pricing (FAQ "How do the free credits work?"); https://lightning.ai/docs/platform/overview/faq/billing.md | Docs also say "Free credits are promotional, non-transferable, and do not accumulate"; may change anytime |
| "Up to 80 free GPU hours" | VERIFIED but conditional | pricing page FAQ: "Up to 30 free credits gets you ~80 GPU hours on interruptible machines" | Not monthly. Interruptible = can be preempted. Older blogs say "monthly": WRONG |
| GPU prices ($/h, on-demand / interruptible) | VERIFIED | pricing page table | Columns not clearly labelled in the render. Table lists T4 $0.55, L4 $0.79, L40S $2.14, A100-80G $2.71, H100 $4.68, H200 $4.50. "Free hours to start": T4 75, L4 31, L40S 5, A100-80G 5. Read the live table before relying on it |
| Free GPUs allowed: T4, L4, L40S (session unlimited); A100/H100/H200 session limit 4 h; max 1 GPU per Studio; max 2 concurrent GPUs | VERIFIED | pricing page compare table | |
| Free Studio "runs 24/7 but needs restart every 4 h" | VERIFIED (CPU) / UNCLEAR (GPU) | pricing page footnote; table says free CPU Studio session limit 4 h, T4/L4/L40S "Unlimited" | Plan long GPU runs with checkpoints |
| Idle auto-sleep after 10 min idle; running jobs/training are not idle | VERIFIED | https://lightning.ai/docs/platform/build/ai-studio/auto-sleep.md | Sleeping Studios cost nothing |
| Phone verification required, non-virtual numbers; 1 credit grant per person | VERIFIED | https://lightning.ai/docs/platform/overview/faq.md ; pricing FAQ | |
| Storage: first 10 GB free, free-tier limit 50 GB, extra $0.10/GB/month | VERIFIED | billing.md | Studio home persists across sleep |
| Credits out: Lightning warns, then gracefully shuts down Studios | VERIFIED | billing.md | |
| Terms: no non-commercial clause found; customer models/data are "exclusive property of Customer"; license to Lightning only to provide the service | VERIFIED (text) / UNCLEAR (applies to free tier) | https://lightning.ai/legal/terms-and-conditions (section "Ownership and Customer Models") | Doc is a B2B agreement (Order Forms). Also: Lightning may use "Performance Data" freely |
| Prohibited: illegal use, attacks on the service, scraping, "commercial activities and/or sales without prior written consent" | VERIFIED | same page, acceptable-use clause | No ban on batch jobs/training found. Do not run attack tests on the platform |
| Privacy docs: TLS in transit, encryption, SOC 2 Type II, GDPR | VERIFIED | https://lightning.ai/docs/platform/security/privacy.md | Rule 3: still dev/public data only |
| Install: `pip install lightning-sdk -U` (v2026.9.18.post1 on PyPI, Apache-2.0) | VERIFIED | https://pypi.org/pypi/lightning-sdk/json ; https://github.com/Lightning-AI/sdk | Not installed by me (read-only) |
| Login: `lightning login` (or env `LIGHTNING_API_KEY`) | VERIFIED | SDK README on PyPI | Headless: use the API key |
| CLI: `lightning studio create/start/stop/list/connect/cp/ls`; `lightning job run/inspect/stop` | VERIFIED | https://raw.githubusercontent.com/Lightning-AI/sdk/main/python/examples/studios_cli.rst, jobs_cli.rst | `--machine CPU` shown; GPU name (e.g. T4) not shown in examples: UNCLEAR, check `lightning studio start --help` |
| Run a command: Python `Studio(name, teamspace=..., create_ok=True)`, `.start(Machine.X)`, `.run("cmd")`, `.stop()` | VERIFIED | SDK README | |
| Upload: `lightning studio cp ./train.py lit://owner/teamspace/studios/NAME/train.py` | VERIFIED | studios_cli.rst | |
| SSH from Mac: click "Connect via SSH" in the Studio's Terminal plugin, copy command, paste in Mac terminal (one-time per device); rsync/SFTP allowed | VERIFIED | https://lightning.ai/docs/platform/build/ai-studio/ssh-access.md | Free SSH stated on pricing page |
| Stop: `lightning studio stop --name NAME --teamspace owner/teamspace` (or `studio.stop()`) | VERIFIED | studios_cli.rst | Always stop; idle sleep is 10 min but a running process never sleeps |
| `lightning job run` on free tier (jobs may need credits / "Reserve machines for jobs" not in Free) | UNCLEAR | pricing compare table | Prefer Studio + SSH |

## What it means for us
- Use it as a **one-time ~80 h T4 budget** for dev/public data, after Kaggle weekly quota. Do not plan on monthly refills.
- Run via SSH or `studio.run(...)` with a script that checkpoints; stop the Studio at the end (`lightning studio stop`).
- Confirming experiment: sign up, run `nvidia-smi` + a 10 min T4 job via the CLI, read the credit balance before/after (expect about $0.55/h = about 1.8 credits per 3.3 h), and see whether a GPU run is cut at 4 h.

## Steps the user does by hand
1. Sign up at https://lightning.ai/sign-up (no card needed), verify a real phone number (needed for credits). Optionally add a card for +25 credits (set a spend limit; we only use the free credits).
2. On the Mac: `pip install -U lightning-sdk` then `lightning login`. For headless use, copy the API key from account settings and `export LIGHTNING_API_KEY=...`.
3. Create a Studio once in the web UI (or `lightning studio create --name jev --teamspace USER/TEAMSPACE`), then open the Terminal plugin, click "Connect via SSH" and run the shown command once on the Mac.
4. Tell the builder the Studio name and teamspace; builder uses `lightning studio start/cp/stop`.
