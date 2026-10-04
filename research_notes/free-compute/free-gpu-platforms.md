# Free GPU platforms besides Kaggle (checked 2026-10-01)

Source: web search, secondary blogs only (thundercompute.com, gputracker.dev, kdnuggets.com). Status: **UNCLEAR** until checked on each official page.

| Platform | Free amount (claimed) | Notes |
|---|---|---|
| Kaggle (current) | ~30 GPU h/week, T4/P100, 9 h sessions | already in use |
| Lightning AI Studio | **WRONG as claimed ("80 h/month")**. VERIFIED: one-time grant, not monthly: 5 credits at sign-up (+25 if a card is added) = up to 30 credits = about 80 h on interruptible T4 (T4 interruptible $0.55/h in page table; page says "up to 80"). Phone (non-virtual) required. 1 free CPU Studio only; GPU Studio session limit "Unlimited" for T4/L4/L40S in the compare table but the banner says 4 h restarts: UNCLEAR. 10 GB free storage, 50 GB limit. Free SSH. | Details: lightning-ai.md. Sources: https://lightning.ai/pricing (JS page, rendered with headless Chrome 2026-10-01), https://lightning.ai/docs/platform/overview/faq/billing.md |
| Google Colab free | ~15-30 GPU h/week, T4, varies | sessions drop when idle; needs browser open |
| Hugging Face ZeroGPU | small quota on shared H200 | made for Spaces demos, not long batch jobs |
| SageMaker Studio Lab | 4 h/session, 4 h/day | reported deprecated |

Rule 3 still applies: dev/public data only, no private data, Kaggle-style "dev-only" use.
