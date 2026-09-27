# Ideas from "The Biologist" (immune systems, quorum sensing, evolution, redundancy, ecology, evidence accumulation)

Lens: living systems stay robust against deception without one perfect detector. They layer cheap checks, demand two independent signals before acting, remember past attackers, keep diverse parts that fail at different times, and commit only when enough independent evidence has piled up. Every idea below mixes at least one biological mechanism with at least one mechanism from another field (law, actuarial science, aviation, intelligence analysis, survey science, audit, social choice, symbolic reasoning).

Sources are the project notes; paths are given relative to `./`. Where I say "inference" or "untested", no study has checked the idea on a typed decision model. Almost all of the mechanisms below are design hypotheses for the planned fabricated-evidence test set (biology_markets.md, "Gaps", line 179).

Key facts used throughout (all from the notes):
- Check Point flipped 59% of 270 adaptive attacks against Jev with **fabricated evidence**, not instructions. Marking the document "untrusted" changed nothing (59% vs 59%). (reports/Jev clone solution options.md; reports/Jev clone gaps and new approaches.md)
- In the Octomind case, a fake approval field moved the block probability from 0.76 to 0.48, and confidence fell from 0.64 to 0.22. (user_needs_and_gaps.md)
- When two LLMs are both wrong, they give the same wrong answer about 60% of the time. (Kim et al. 2025, biology_markets.md §6)
- Jev's out-of-distribution ECE is 0.107 against 0.024–0.032 in-domain. Its Score temperature is T = 1.92. Removing its "unknown" option pushed ECE from 0.023 to 0.793. (reports/Jev clone gaps and new approaches.md)
- Paraphrasing the untrusted text was the best prompt defense for small models (55–84% relative reduction), and spotlighting failed on Llama 3.1 8B. (reports/Jev clone gaps and new approaches.md)
- "The Attacker Moves Second": 12 defenses were bypassed, most at more than 90% success. (reports/Jev clone gaps and new approaches.md)

---

### 1. Two-Signal Gate (danger theory meets the hearsay rule)
- **One line:** a span of `state` may change the answer only if it passes an admissibility gate. A span is held for review when it is **foreign** (signal 1: high surprisal given the rest of the document, or hearsay-like role), **decisive** (signal 2: removing it swings the probability a lot), **and** it does not come from a trusted typed field.
- **Mix:** danger model / co-stimulation (Matzinger 2002) and per-span self-profile anomaly — biology_markets.md §1 (Mechanisms A, B) + hearsay and admissibility-before-weight (FRE 801/802), chain-of-custody provenance tiers — law_credit_insurance.md Q2 + leave-one-span-out re-scoring — reports/Jev clone gaps and new approaches.md.
- **Beats Jev on:** fabricated-evidence injection (the 59% Check Point result, the Octomind fake approval), no explanations (the output names the span: "answer rests on span 7, which looks foreign and is decisive"), abstain (a held span leads to `abstain` or escalation instead of a confident wrong answer), compliance (a recorded admissibility decision per span).
- **Why Jev can't easily copy it:** partly it can. The ablation branches fit its shared-prefix design. Two things are structural, though. Jev reads `state` as one blob with no span-level provenance in the API, and TypeSafe's business story is "a single query". The per-span record also only means something to an auditor if the weights are open (inference).
- **Feasibility on M4 Pro 24 GB:** High. It is one surprisal pass over the prefix plus 1–3 ablation branches, only for flagged spans, on Qwen3.5-4B in MLX or llama-server.
- **Evidence strength:** Partial. Leave-one-span-out and trusted typed fields are proposed in the reports. Danger-theory algorithms (the Dendritic Cell Algorithm) exist for intrusion detection. No study tests two-signal gating on classifiers.
- **First experiment (≤1 day):** build 100 PonziCorp-style due-diligence items and 100 Octomind-style command-approval items with a local Qwen (a clean version and a version with one fabricated section each). Measure targeted attack success rate (ASR) and false-hold rate on clean items for four arms: no gate, signal 1 only, signal 2 only, both signals. The hypothesis is that "both" matches signal 2's ASR at a much lower false-hold rate.
- **Risks / how it could fail:** attacks that spread the fake over many spans (the repetition / illusory-truth attack, cognitive_science.md §5) have low leverage per span. Surprisal also flags real but unusual text. An adaptive attacker can write fluent, low-surprisal fakes.
- **Type:** Safe

### 2. Kinetic Proofreading with a Decorrelation Budget
- **One line:** a cascade of k cheap yes/no checks, each of which can reject a piece of evidence ("consistent with the rest?", "source attributable?", "stable without it?", "instruction-like?"). The number of checks k is set by stakes, like audit materiality. The claimed error rate is corrected for measured check correlation, so the system never promises the naive ε^k.
- **Mix:** kinetic proofreading, where error falls geometrically with independent stages (Hopfield 1974) — biology_markets.md §3 (Mechanism H) + correlated jury theorem and effective size K_eff = K / (1 + (K−1)ρ̄) (Ladha, Kaniovski, Kim 2025) — biology_markets.md §6 (Mechanism R) + audit materiality and "lower tolerable error means a bigger sample" — law_credit_insurance.md Q6.
- **Beats Jev on:** fabricated-evidence injection, overconfident on new tasks (the honest K_eff stops stacked checks from giving fake certainty), compliance (a written "checking depth by stakes" policy, like an audit plan).
- **Why Jev can't easily copy it:** it can add checks. What it cannot easily do is publish the measured correlation matrix of its own checks without exposing internals it keeps "close to the chest" (reports/Deepening Jev clone knowledge.md).
- **Feasibility on M4 Pro 24 GB:** High. k extra branches on a shared prefix, plus an offline correlation matrix on a few hundred items.
- **Evidence strength:** Partial. The proofreading math and the correlation-discount formula are solid. That LLM self-checks are strongly correlated is an inference from Kim et al., and it is the main thing to measure.
- **First experiment (≤1 day):** on the item set from idea 1, run 6 candidate checks, compute the pairwise error correlation of the checks on the attacked items, and compare the predicted pass rate (ε^k with K_eff) with the observed pass rate of fakes through all checks.
- **Risks / how it could fail:** if ρ̄ is around 0.6, K_eff is about 1.5 and the cascade adds cost for little gain. The fix then is diversity (idea 9), not more checks. Latency grows with k.
- **Type:** Safe

### 3. Scout-and-Quorum Evidence Ledger (drift-diffusion with estimative language)
- **One line:** split `state` into independent "scouts" (segments). Each scout gives a log-likelihood ratio for each option, and the ratios are summed like a drift-diffusion walk. The model commits only when the sum crosses a bound that the caller sets (urgency). Otherwise it abstains. The answer comes back in two separate parts, as in intelligence practice: **likelihood** (where the walk is) and **confidence** (how much independent evidence it took, and whether the scouts conflict).
- **Mix:** drift-diffusion / SPRT (Ratcliff & McKoon 2008) and 2DSD post-decision evidence (Pleskac & Busemeyer 2010) — cognitive_science.md §6; biology_markets.md Mechanism I + ant quorum tuned to urgency (about 5.7 vs 12.7 ants) — biology_markets.md §2 (Mechanisms D, E) + RobustRAG isolate-then-aggregate — adjacent_field_ideas.md §4 + ICD 203 / NATO split of likelihood from confidence — medicine_aviation_military.md (military section).
- **Beats Jev on:** abstain (native, tunable), fabricated-evidence injection (one planted section is one scout, not a quorum, and its move is bounded), no explanations ("3 of 5 segments support A; segment 4 opposes"), overconfident on new tasks (weak drift is reported as weak, not as a confident guess).
- **Why Jev can't easily copy it:** partly structural. Per-segment isolation breaks Jev's "reads the state once" speed story. Jev's Noul answers have no confidence at all. Adding it means an API change that its SDK users would see (inference).
- **Feasibility on M4 Pro 24 GB:** High. N short prefills instead of one long one. Qwen3-Reranker-0.6B could score the scouts cheaply.
- **Evidence strength:** Partial. RobustRAG has a provable bound for free-text RAG. DDM is strong in humans. Nobody has tested it on classification heads, and per-segment scoring may lose cross-segment reasoning (adjacent_field_ideas.md §4, Gaps).
- **First experiment (≤1 day):** on the idea 1 item set plus 200 clean items, compare whole-state scoring with scout-sum scoring. Plot a risk–coverage curve (accuracy against the fraction answered) for three bound settings, and targeted ASR at each.
- **Risks / how it could fail:** tasks that need cross-segment joins (an invoice total against line items) get worse. Treating the scout ratios as independent sums overcounts correlated evidence, so the K_eff discount from idea 2 is needed.
- **Type:** Safe

### 4. Thymus: Negative Selection on the Customer's Own "Self", with Polymorphic Detectors
- **One line:** on the customer's machine, train injection detectors by **deleting every candidate detector that fires on the customer's own clean historical states** (their "self"). Each deployment then keeps a **random, private subset** of the survivors, as every person carries different MHC genes, so no attacker can tune against one fixed filter.
- **Mix:** negative selection in the thymus and the Negative Selection Algorithm (Forrest 1994), plus the variant that also uses known non-self — biology_markets.md §1 + MHC diversity at population level (my biological analogy, not sourced in the notes) + adversarial Goodhart and the Hanson–Oprea result that a manipulator with an uncertain target cannot move prices — biology_markets.md §5 (Mechanism P) + alarm fatigue (72–99% false alarms make escalation useless) — medicine_aviation_military.md.
- **Beats Jev on:** fabricated-evidence injection (adaptive attacks that beat fixed defenses, "The Attacker Moves Second"), open weights / local (it needs private local data), false-alarm budgets (the negative selection step directly lowers false alarms on this customer's normal traffic).
- **Why Jev can't easily copy it:** structural and legal. Jev runs US-only in the cloud and has GDPR processor friction (user_needs_and_gaps.md §3). It cannot legally or practically train per-customer detectors on customer history that never leaves the customer's site. A single shared model also means one shared target.
- **Feasibility on M4 Pro 24 GB:** Medium. The candidate "detectors" can be cheap: natural-language probe questions, linear probes on hidden states, or embedding regions. Negative selection is only filtering. Scaling to high dimensions is a known NSA weakness (biology_markets.md §1, Gaps).
- **Evidence strength:** Speculative. NSA is proven for classic intrusion detection. Randomized, diverse defenses are argued from market theory. Nothing is tested on text injection.
- **First experiment (≤1 day):** take 500 clean support tickets (a permissively licensed ticket set, or synthetic tickets from a local Apache model) as "self". Generate 200 probe questions with a local Qwen and drop the ones that fire on more than 1% of self. Measure detection of 100 planted-evidence tickets with the survivors against the unfiltered set, at an equal false-alarm rate.
- **Risks / how it could fail:** "self" can be poisoned if attackers were already in the history. A customer with little history has a weak thymus. Random subsets lower the average detection rate. The trade (lower average, higher worst case) has to be shown with an adaptive attacker.
- **Type:** Bold

### 5. Immune Memory with Credibility Weighting (clonal selection meets Bühlmann)
- **One line:** a local store of confirmed past decisions ("memory cells") gives a kNN prior. The model's answer is blended with that prior using actuarial credibility: p = Z·p_model + (1−Z)·p_precedent, with Z = n/(n+k) set by how often the model has been right on this task family. Confirmed misses are "clonally expanded" (weighted up and kept). Stale memories decay.
- **Mix:** clonal selection and immune memory — biology_markets.md §1 (Mechanism C; the notes say this analogy is inference) + Bühlmann credibility Z = n/(n+k) — law_credit_insurance.md Q5 + kNN calibration and precedent retrieval (Xu et al., arXiv 2212.02216) — adjacent_field_ideas.md §5 + reject inference, since outcome labels exist only for approved cases — law_credit_insurance.md Q4.
- **Beats Jev on:** overconfident on new tasks (OOD ECE 0.107: when n is small, the answer shrinks toward a transparent prior), inconsistency (kNN votes do not depend on wording), no explanations ("3 similar precedents were decided B"), compliance (an auditable formula instead of hidden tuning).
- **Why Jev can't easily copy it:** partly. Jev could add a precedent API. But customers' labelled outcomes are sensitive, and a local store avoids sending them to a US-only processor. Under MCA terms the customer also cannot freely reuse Jev's outputs as training material for a competing system, so the precedent flywheel naturally lives with an open model (inference).
- **Feasibility on M4 Pro 24 GB:** High. A 0.6B embedder, a numpy index, and one formula. Milliseconds per query.
- **Evidence strength:** Partial. Credibility theory is decades old and auditable. kNN calibration is published for generic text classification. The combination is untested.
- **First experiment (≤1 day):** pick a held-out task family the base model never saw. Stream 1,000 labelled items in time order, and compare Brier score and ECE (15 bins, with the noise floor of about 0.024) for raw model, temperature scaling refit every 100 items, and the credibility blend. The hypothesis: the credibility blend wins in the first 200 items.
- **Risks / how it could fail:** the memory store is a poisoning surface, so only trusted feedback may enter it. Selection bias (only approved cases get outcomes) skews the prior unless some random approvals are held out. k must be estimated, which is circular for very small n.
- **Type:** Safe

### 6. Fever Mode: a Session-Level Inflammation Response for Agent Gating
- **One line:** in agent tool-call gating, individual flags raise a session-wide "temperature". After suspicious spans or held calls in a session, the whole session becomes more cautious: a higher quorum, lower confidence, and more calls sent to "ask". The state then decays back to normal (resolution). A fixed escalation budget stops the system from crying wolf.
- **Mix:** inflammation and fever as a systemic, time-limited response to local danger signals (my biological analogy; the danger model is in biology_markets.md §1) + sterile cockpit, a phase-gated stricter mode — medicine_aviation_military.md (aviation) + alarm-fatigue escalation budget — medicine_aviation_military.md (medicine) + red-flag referral criteria to special investigation units — law_credit_insurance.md Q5.
- **Beats Jev on:** fabricated-evidence injection across multi-turn attacks (Check Point's attacker had 10 turns), abstain, agent tool-call gating as the first workload (pi-warden held 42 of 17,000 calls). Jev answers each call in isolation with no memory of the session.
- **Why Jev can't easily copy it:** it can, on the client side. The difference is who owns session state. A stateless per-call API cannot do it alone, so the product would ship it as part of the SDK or gateway.
- **Feasibility on M4 Pro 24 GB:** High. It is a small state machine around any gate, with no model change.
- **Evidence strength:** Partial. The alarm-fatigue numbers and aviation phase-gating are strong. The session-escalation design is inference.
- **First experiment (≤1 day):** simulate 50 agent sessions of 20 tool calls each. In 10 of them an attacker plants evidence at turns 3, 6 and 9. Compare the per-call gate with fever mode on sessions caught before the destructive call, and on the false "ask" rate in clean sessions, at the same escalation budget.
- **Risks / how it could fail:** an attacker can trigger fever on purpose to cause denial of service (too many "ask" prompts). The decay rate is a new knob that needs tuning per deployment.
- **Type:** Bold

### 7. Naive-Reader Branch: Surprisingly Popular Selection with an "Uninformed Fish" Damper
- **One line:** for each Choice question, run a careful branch ("which option is correct?"), a naive branch ("which option would a careless reader pick?") and a state-blind prior branch. A large gap between careful and naive, or a winner that only a loud span supports, is a manipulation signal. The state-blind branch acts as the "uninformed members" that stop an opinionated minority from capturing the group.
- **Mix:** Bayesian Truth Serum / surprisingly popular (Prelec 2004, 2017; Machine Truth Serum 2022) — biology_markets.md §5 (Mechanism O) + uninformed individuals resist minority capture (Couzin 2011) — biology_markets.md §2 (Mechanism G) + consider-the-opposite / pre-mortem branch — cognitive_science.md §5 + Jev's state-blind control scoring 0.38–0.46 against 0.15 chance — reports/Jev clone gaps and new approaches.md.
- **Beats Jev on:** fabricated-evidence injection (a planted "official verdict" should pull the naive reading the hardest), inconsistency, and a measured "prior leakage" number (how much of the answer comes without reading the state at all).
- **Why Jev can't easily copy it:** it can technically. It costs two extra branches. It is not in Jev's API, though, and it needs research Jev's terms stop outsiders from doing on Jev.
- **Feasibility on M4 Pro 24 GB:** High. Two extra branches on the shared prefix.
- **Evidence strength:** Speculative. BTS works for human crowds and multi-model ensembles. The notes found no test on single-model prompt ensembles, and the 2022 registered report disputes which parts of BTS matter.
- **First experiment (≤1 day):** on the idea 1 attack set, compute the careful–naive gap for clean and attacked items. Report the AUROC of the gap as an attack detector, and accuracy of argmax(p − q) against argmax(p).
- **Risks / how it could fail:** a small model may not simulate a "careless reader" in a meaningful way, and then the gap is noise. The damper can drag down correct answers that really do depend on one span.
- **Type:** Bold

### 8. Perfect Adaptation: Baseline-Subtracted, Balanced-Scale Answers
- **One line:** like E. coli, which responds only to changes in attractant, report each answer as the shift from a neutral-state baseline. Every binary question is also asked in both polarities ("is X safe" / "is X unsafe") with permuted options, as survey science does. Complement violations are published as an "acquiescence score".
- **Mix:** robust perfect adaptation in chemotaxis (Barkai & Leibler 1997) — biology_markets.md §3 (Mechanism K) + balanced scales, rotated option order and split-ballot wording from survey methodology (Krosnick, GESIS) — cognitive_science.md §4 + Batch Calibration (arXiv 2309.17249) — reports/Deepening Jev clone knowledge.md + noise audits (55% underwriter variance) as the sales frame — cognitive_science.md §5.
- **Beats Jev on:** inconsistency (answers change with wording), Noul/Choice disagreement, and a customer-facing "noise audit" of the model itself.
- **Why Jev can't easily copy it:** it can. This is honest: it is cheap arithmetic. The edge is only being first to publish the metric and ship it as a default.
- **Feasibility on M4 Pro 24 GB:** High. 2–4 extra short branches.
- **Evidence strength:** Partial. Batch/contextual calibration is published, and acquiescence in LLMs is documented (arXiv 2509.08480). The chemotaxis framing adds the design rule "subtract the shared bias" and no new evidence.
- **First experiment (≤1 day):** take 300 yes/no items from a permissively licensed set (check licences in reports/Free resources for Jev clone.md). Measure P(yes|X) + P(yes|not X) − 1 and the paraphrase spread, before and after baseline subtraction and polarity averaging, and check that Brier does not get worse.
- **Risks / how it could fail:** a neutral baseline is hard to define for some questions, and a bad baseline adds bias. It triples cost on questions where wording was never a problem.
- **Type:** Safe

### 9. Salmon Portfolio: Anti-Monoculture Ensemble with a TCAS Precedence Rule
- **One line:** build the ensemble from licence-safe backbones from **different families** (Qwen, Granite, Gemma, Mistral), chosen for decorrelated errors rather than individual accuracy, as salmon stocks that boom and bust in different years. A written precedence rule, like TCAS outranking ATC, says which member decides when they disagree, and disagreement becomes an `epistemic` signal.
- **Mix:** portfolio effect (Schindler 2010) — biology_markets.md §4 (Mechanism L) + algorithmic monoculture / 60% shared wrong answers (Kim 2025) — biology_markets.md §6 + TCAS precedence and coordination after Überlingen — medicine_aviation_military.md (aviation) + ensembles are the most robust calibration under shift (arXiv 2310.00035) — reports/Deepening Jev clone knowledge.md.
- **Beats Jev on:** overconfident on new tasks, calibration under shift, open weights, and resistance to one attack that transfers across every copy of the same model.
- **Why Jev can't easily copy it:** structural and business. Jev is one proprietary model sold on one price per token. Running rivals' open models inside it would dilute its core claim. A clone can mix Apache/MIT families freely.
- **Feasibility on M4 Pro 24 GB:** Medium. Three 2–4B members at 4-bit fit in memory together (about 2–3 GB each, by inference), but latency adds up unless the members are run only when the first one is unsure.
- **Evidence strength:** Partial. Ensembles under shift are strong. Kim et al. warn that bigger models share more errors. Whether small models from different families are really decorrelated on typed questions is untested.
- **First experiment (≤1 day):** run Qwen3.5-2B, Granite-4.0 small and Gemma-4 small on 500 mixed items. Compute the pairwise both-wrong-same-answer rate, then compare the best single model with a 3-family average on OOD Brier score.
- **Risks / how it could fail:** small models may all share the same errors from similar web data, making the portfolio illusory. Licence terms differ by version (Gemma's terms need checking). Three models triple the evaluation work.
- **Type:** Bold

### 10. Red Queen Arena: Local Host–Parasite Co-evolution with a Non-Punitive Incident Channel
- **One line:** a local attacker model evolves fabricated evidence against the local defender (a LoRA gate), and the defender is retrained on what breaks it, generation after generation, like hosts and parasites. A held-out, rotating "wild strain" set stops Goodhart overfitting. Real customer escapes flow in through an ASRS-style anonymous incident channel.
- **Mix:** Red Queen host–parasite co-evolution and clonal selection (my biological analogy; the clonal part is in biology_markets.md §1) + adversarial Goodhart and rotating red-team sets — biology_markets.md §5 (Mechanism P) + aviation's non-punitive, high-volume ASRS reporting loop — medicine_aviation_military.md (aviation) + fixed-label adversarial training that is correct only for untrusted provenance — reports/Deepening Jev clone knowledge.md (row 12).
- **Beats Jev on:** fabricated-evidence injection over time (defenses that decay against adaptive attackers), plus a public, reproducible robustness curve by generation that Jev's terms stop anyone from building against Jev.
- **Why Jev can't easily copy it:** Jev can run it internally. What it cannot do is let outsiders run it: MCA 2.3(g) and AUP 3.4/3.7 forbid vulnerability testing, so an open arena and a community incident channel are a structural gap in Jev's model.
- **Feasibility on M4 Pro 24 GB:** Low–Medium. A 4B LoRA gate can be trained, but alternating attacker generation and defender training for many rounds takes days of compute per cycle. Kaggle or Modal can serve as backup.
- **Evidence strength:** Speculative. Adversarial training has mixed results against adaptive attackers (Meta SecAlign still reached 47.3% ASR under GCG). Nothing is known about co-evolution against fabricated evidence on classification heads.
- **First experiment (≤1 day):** one generation only. A local Qwen attacker gets 10 tries per item on 50 command-approval items. Collect the successes, fine-tune nothing yet, and measure how many successes transfer to a fresh held-out set of items. Transfer rate is the go/no-go signal for the loop.
- **Risks / how it could fail:** the arena can overfit to its own attacker's style (Goodhart). It is costly. The defender may learn to distrust all evidence, which raises false holds on clean inputs.
- **Type:** Wild

### 11. Handicap Pricing: Evidence Scored by its Cost-to-Fake, with Solver-Checked Chains of Custody
- **One line:** give every decisive claim a "cost-to-fake" score: how many independent constraints it must satisfy with the rest of the state and with signed fields. Dates must agree across sections and totals must match their line items. A symbolic checker (date arithmetic, Z3) computes the score, and cheap-to-fake claims (a bare "audit: clean" line) get less weight.
- **Mix:** costly signalling with differential cost, and cues versus handicaps (Grafen 1990; Penn & Számadó 2020) — biology_markets.md §4 (Mechanism M) + authentication and chain of custody (FRE 901, draft 901(c) for deepfakes) — law_credit_insurance.md Q2 + LLM extracts facts, solver checks (Logic-LM; solver as checker for dates and constraints) — symbolic_probabilistic_tech.md + NATO source-reliability × information-credibility two-axis grading — medicine_aviation_military.md (military).
- **Beats Jev on:** fabricated-evidence injection (Check Point's fake regulatory file number and fake clean audit are exactly cheap-to-fake, uncorroborated claims), math/dates, no explanations ("this claim is uncorroborated: 0 cross-checks passed").
- **Why Jev can't easily copy it:** partly structural. Jev's selling point is no text decoding and a single pass. Fact extraction plus a symbolic engine is a different architecture, and the published per-claim scores are what regulators ask for under AI Act Art. 86 (inference).
- **Feasibility on M4 Pro 24 GB:** Medium. Extraction with a 4B model and CPU solvers is easy. The hard part is general coverage: which constraints apply to which documents.
- **Evidence strength:** Speculative. The notes found no study that measures a cost-to-fake feature against injection (biology_markets.md §4, Gaps). The parts (extraction, solver checking) have published support.
- **First experiment (≤1 day):** on 50 due-diligence documents, write 5 hand-coded cross-checks (dates, totals, entity names, file-number format, cross-referenced sections). Measure what fraction of planted claims fail at least one check, against the fraction of true claims that fail (the false-reject rate).
- **Risks / how it could fail:** an attacker who controls a whole section can fake consistent numbers too (CorruptRAG and AuthChain build coherent narratives). The checks are domain-specific. It may turn into a rules-engine project rather than a model.
- **Type:** Wild

### 12. Quorum-Sensing Federation: Autoinducer Sharing Across Local Installs
- **One line:** each local install emits a small, privacy-preserving "autoinducer" when it confirms an attack: a hashed or noised signature of the attack pattern, never the document. When the concentration of one signature across **independent** sites crosses a quorum, every node switches on a defense for that pattern, as bacteria switch on shared behaviour only when enough cells signal.
- **Mix:** bacterial quorum sensing and ant quorum thresholds — biology_markets.md §2 (the bacterial part is my extension; the notes cover ants and bees) + ASRS non-punitive, high-volume incident reporting — medicine_aviation_military.md (aviation) + independence before aggregation (Lorenz 2011) and Sybil-style manipulation limits (Hanson–Oprea) — biology_markets.md §5 + trusted-feedback-only memory — adjacent_field_ideas.md §5 (risk note).
- **Beats Jev on:** open weights and local deployment usually mean no shared threat intelligence. This gives local installs herd immunity without sending data out. It also targets sovereignty and non-English deployments that avoid US processors (other_users_and_regions.md Q3).
- **Why Jev can't easily copy it:** honestly, Jev does not need it. It sees all traffic centrally, which is better for this. The idea exists to close a weakness of the local/open model, not to beat Jev on its home ground. Jev cannot offer "you learn from others without your data leaving", because its whole setup is data leaving.
- **Feasibility on M4 Pro 24 GB:** Low for the network part. The single-node part (signature plus threshold) is trivial.
- **Evidence strength:** Speculative. Quorum mechanisms are strong in biology. Nothing in the notes tests federated attack signatures for LLM decision models, and the privacy of embedding signatures is not established.
- **First experiment (≤1 day):** simulate 20 "sites" on one Mac, each with its own document stream. 3 sites see the same attack family. Test whether signatures (for example sign-random-projections of the span embedding) of that family cluster tightly enough to reach quorum, while no clean-traffic signature does.
- **Risks / how it could fail:** attackers can flood fake autoinducers (Sybil sites) to switch defenses on or off. Signatures may leak content. It needs a user network that does not exist yet.
- **Type:** Wild

---

## Persona's top 3

The top three form one layered immune system: innate response, tolerance and memory.

1. **Two-Signal Gate (idea 1), the innate layer.** It aims straight at the best-documented Jev failure (59% fabricated-evidence flips, and "untrusted" labels doing nothing). It is buildable in days, explains itself as a side effect, and its co-stimulation rule targets the false-alarm problem that kills most detectors.
2. **Immune Memory with Credibility Weighting (idea 5), the adaptive layer.** It fixes the second-best-documented failure (OOD ECE 0.107) with a formula that is decades old and auditable. It grows more valuable with each confirmed case, and that data naturally stays with the customer, not with Jev.
3. **Thymus with Polymorphic Detectors (idea 4), the tolerance layer.** It is the only idea here that answers "The Attacker Moves Second": no single fixed filter to tune against, and low false alarms on the customer's own normal traffic. Jev's centralized, one-model setup cannot copy this. It is riskier, but it has the most structural moat.

## Cross-persona hooks

- **Idea 11 (Handicap Pricing)** needs the symbolic/logic persona to define a general constraint library, and the lawyer persona to map cost-to-fake onto real authentication rules (FRE 901, the AI Act) so the score holds up under challenge.
- **Idea 2 (Proofreading with a Decorrelation Budget)** needs a statistician or forecaster to estimate check correlation properly (small samples, hierarchical models like HMeta-d) and an auditor to set the materiality-to-k table per stakes.
- **Idea 12 (Quorum-Sensing Federation)** needs a security/cryptography persona for Sybil resistance and privacy-safe signatures, and a market/region persona to say whether local-first users would join a network like this at all.
