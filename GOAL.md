# Our goal

_Confirmed 2026-09-26. Change this file when the goal changes._

## In one sentence

Build a **working product**: a decision model for **developers and AI agents** that is **harder to fool, more honest and explainable, and local, private and open**, which makes it better than Jev where it matters most.

## Product direction (decided 2026-09-26): BOTH
1. **A general Jev-like engine:** any Choice / Score / Noul question about any input (spam, routing, scoring, …), local and open, speaking Jev's API.
2. **The agent safety guard on top:** our strongest advantage (resisting fake evidence, fail-closed, reasons), first for Claude Code.

Status (2026-09-26): the guard works for commands (T0 rules + path policy + T1 0.8B head + Claude Code door). **M5 general engine v0:** any Choice / Score / Noul question is answered by Qwen3.5-4B when the general model is enabled (6 of 8 targets met; weak spots planned in M8). See pm/ROADMAP.md.

Status (2026-10-01, M8g, not accepted): general engine checked on 4 held-out task families (possibly seen in pretraining): worst Choice/Noul ECE 0.106, 25.9% "not decided" with +27 pts accuracy gap (worst family WinoGrande: 33.7% flagged, decided ECE 0.151); Score "not decided" is built but weak (flag 5.8%, HANNA Spearman 0.265 < M5 0.41). See [reports/M8g.md](reports/M8g.md).

## What we are building

A typed decision engine, like Jev, that answers three kinds of question about some input (an email, a document, an agent's planned action):

- **Choice**: pick one option from a list.
- **Score**: rate the input against a rubric.
- **Noul**: the probability that a statement is true.

## How we will be better than Jev (our 3 priorities)

| Priority | What it means | Jev today |
|---|---|---|
| 1. **Hard to fool** | Fake evidence planted in the input cannot flip the decision. | 59% of Check Point's fake-evidence attacks flipped Jev's verdict. |
| 2. **Honest and explainable** | Says "not decided" when unsure and gives the real reasons (which parts of the input decided). | Cannot explain and is overconfident on new tasks. |
| 3. **Local, private, open** | Runs on your own machine, with open weights. No cloud, no vendor lock-in. | Closed, cloud-only, US-hosted, waitlisted. |

## First users

**Developers and AI agents.** The first use case is **checking whether an AI agent's action is safe** before it runs (agent tool-call gating), plus routing and classification.

## Limits

- **Machine:** MacBook M4 Pro, 24 GB RAM (about 18 GB usable by the GPU by default). Decision models should be 0.8B–4B at 8-bit, or 9B at Q6_K at most. 4-bit damages small models' probabilities (see [Optimizations for Jev on M4 Pro](reports/Optimizations%20for%20Jev%20on%20M4%20Pro.md)). Training fits up to about 4B, at 512 tokens or less until mlx-lm PR #1870 lands; longer training goes to Kaggle or Modal.
- **Legal:** only commercially safe models and data (Apache/MIT-style). Never train on Jev outputs (TypeSafe MCA 2.3(b)), and never attack-test Jev itself.
- **Approach:** start from existing open models and build our layer around them. No model from scratch. See the build paths below.

## Build paths (in simple words)

Think of the model as an employee who makes decisions.

| Path | Simple meaning | Same as | Use it when |
|---|---|---|---|
| **0** | Hire an existing employee and give them good rules: our layer (gates, "not decided", reasons, calibration) around unchanged open models | Path A / A+ | **Start here** |
| **4b** | Tiny helpers built from zero (Model2Vec + logistic regression, GoRules rules) for simple repeated questions | part of A+ | Right after Path 0 |
| **1** | Train the existing employee for our job (LoRA or a head on Qwen3.5 0.8–4B, encoder fine-tuning) | Path B | Only if Path 0 isn't good enough |
| **2** | Change how the employee works: read once, answer many questions (branches, option heads, state reuse) | engine work | When speed is the problem. Kev's MLX backend already does this, so it may come early |
| **3** | Train honest confidence with RL (RLCD/RLCR-style) | Path C | Last, only if a calibration gap remains |
| **4** | Build a new model from zero | none | **Never**: about 400 years on this Mac, and weaker than free models |

## Not decided yet

- Business model: commercial, open source or open core. Until we decide, we keep everything commercially safe so every option stays open.

## What this means for the idea bank

These stacks from [Jev idea bank](reports/Jev%20idea%20bank.md) match the goal best:

- **Stack A: Gate that cannot be talked into yes**, for agent tool-call gating. Matches first users, hard to fool, and local.
- **Stack B: Forgery-proof reader.** Matches hard to fool and explainable.
- Parts of **Stack C** (reason codes, decision records) and **Stack D** (honest calibration, "not decided").

Stacks E (second opinion) and F (local-language box) are kept for later.
