# Idea-generation brief (shared by all personas)

Goal: generate DIVERSE ideas for something better than Jev (TypeSafe AI's typed decision model: Choice / Score / Noul probabilities over unstructured "state"), by MIXING knowledge from our research. This is divergent ideation grounded in evidence — not a final design.

Read first (skim fast, then go deep where your persona cares):
- ./README.md (index)
- ./reports/*.md — especially "Deepening Jev clone knowledge.md" and "Jev clone gaps and new approaches.md"
- ./research_notes/Diverse perspectives for Jev ideas/*.md (8 new cross-field notes)
- ./research_notes/Deepening Jev clone knowledge/adjacent_field_ideas.md and user_needs_and_gaps.md
- Optional: `cd . && graphify query "<q>" --budget 1500` or `graphify path "A" "B"` to find non-obvious links in the knowledge graph.

Hard constraints (for feasibility scoring, not for limiting imagination):
- Build machine: MacBook M4 Pro, 24 GB RAM (≈9B 4-bit inference, ≈4B LoRA training).
- Only commercially safe inputs: Apache/MIT-style models (Qwen3.5/3.6, gpt-oss, Gemma 4, Mistral small, Granite 4.0), permissive data; NO training on Jev outputs (TypeSafe MCA 2.3(b)); no red-teaming Jev itself.

Produce 10–12 ideas. At least 3 must be "wild" (surprising, cross-field, maybe impractical today). At least 3 must be buildable in ≤2 weeks on the M4 Pro. Ideas must differ from each other — no near-duplicates. Prefer combinations of 2+ mechanisms from DIFFERENT fields.

For each idea use exactly this template:

### <Idea name>
- **One line:** what it is.
- **Mix:** the mechanisms combined, each with its source file (e.g. "Bühlmann credibility — law_credit_insurance.md" + "per-segment quorum — biology_markets.md").
- **Beats Jev on:** which Jev weakness / user need / market opening it targets (name the graph entities: fabricated-evidence injection, no explanations, overconfident on new tasks, inconsistency, math/dates, open weights, abstain, compliance, non-English, etc.).
- **Why Jev can't easily copy it:** (structural, legal, business-model or data reason) — or "it can" if honest.
- **Feasibility on M4 Pro 24 GB:** High / Medium / Low + one sentence.
- **Evidence strength:** Strong / Partial / Speculative + which finding supports it.
- **First experiment (≤1 day):** concrete test with dataset/metric.
- **Risks / how it could fail:**
- **Type:** Safe / Bold / Wild

End with "## Persona's top 3" (which 3 and why) and "## Cross-persona hooks" (2–3 ideas you think other disciplines could strengthen).
Use plain, clear English (reader is a non-native English speaker). Do not invent facts; label your inferences.
