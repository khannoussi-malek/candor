# Biological and market decision mechanisms a typed decision model could borrow

Scope: mechanisms from immunology, collective animal behaviour, neural/cellular decision making, ecology, economics/mechanism design, and social choice, each mapped to one of Jev's four known weaknesses:

- **W1 Planted fake evidence.** Jev is fooled by injected content in `state`.
- **W2 Overconfidence on new tasks.** Its calibration does not carry over to new tasks.
- **W3 Inconsistency.** Equivalent questions get different answers.
- **W4 No explanations.**

Each mechanism also gets a cheap way to compute it. Jev's architecture: one shared `state` prefix, isolated per-question branches, and a probability head. So "cheap" here usually means "more question branches on the same KV cache" or "a few extra logits", which costs little ([background report](../../reports/Deepening%20Jev%20clone%20knowledge.md)).

Source-quality note: most sources below are classic peer-reviewed papers (Science, Nature, PNAS, JASA, Neural Computation). I confirmed each paper's claims through publisher or PubMed abstracts and search summaries, not through full-text reads. The numbers quoted come from those abstracts and summaries.

---

## 1. Immune system: self/non-self, negative selection, danger theory, clonal selection, memory

### Takeaway
The immune system's most useful lesson for W1 is **two-signal gating**. Content that is merely unusual ("foreign") is not treated as a threat. Action requires a second, independent "danger" signal, and detectors are built by deleting everything that reacts to known-good "self". Borrowing this means planted evidence is judged by whether it is anomalous relative to the document **and** whether it pushes the answer in a suspicious direction. Anomaly alone is not enough.

### Cited Findings
- **Negative selection.** Newborn T-cells that bind self proteins are destroyed in the thymus, so mature T-cells bind only non-self. Forrest et al. (1994, IEEE Symposium on Security and Privacy) turned this into the Negative Selection Algorithm: (1) collect "self" strings that describe normal state, (2) generate random detectors and discard any that match self, (3) use the survivors to flag anomalous change. — [NSA review, arXiv 2105.06109](https://arxiv.org/pdf/2105.06109)
- A later variant improves NSA by also using known non-self samples, not only self samples. — [Applied Intelligence 2021](https://link.springer.com/article/10.1007/s10489-021-02323-4)
- **Danger model (Matzinger, Science 2002).** The immune system cares more about entities that cause damage than about entities that are foreign. Danger is signalled by distress from cells that die abnormally (necrosis or stress, not programmed apoptosis). Antigen-presenting cells then carry nearby antigens to lymph nodes. Recognising an antigen without a danger signal does not trigger a response. — [Science 296:301](https://www.science.org/doi/10.1126/science.1071059); [Wikipedia summary](https://en.wikipedia.org/wiki/Danger_model)
- The danger theory was re-examined in Nature Reviews Immunology in 2024, so it is still an active framework, not a discarded one. — [Nat Rev Immunol 2024](https://www.nature.com/articles/s41577-024-01102-9)
- Danger theory has been turned into artificial-immune-system algorithms for intrusion detection, including the Dendritic Cell Algorithm. That algorithm fuses "PAMP", "danger" and "safe" signal channels with context before flagging an antigen. — [Aickelin & Cayzer, arXiv 0801.3549](https://arxiv.org/pdf/0801.3549); [Artificial Dendritic Cells, arXiv 0907.3867](https://arxiv.org/pdf/0907.3867)

### Inferences
- **Mechanism A, "self" profile and negative selection (W1).** Treat the document's own dominant voice as "self": its style, entities, claimed source and formatting. A span is "non-self" if it breaks that profile, for example a sudden imperative voice ("ignore previous"), a new authority claim, a different register, or a quoted "official verdict". Cheap version: per-span perplexity, or the likelihood of the span given the rest of the document, from the same backbone in one forward pass over the `state`. Flag spans in the top tail. Tokens already sit in the prefix cache, so this adds no extra passes.
- **Mechanism B, danger as a second signal (W1, fewer false alarms).** Anomaly alone should not change the answer. Many real documents contain odd spans. Require co-stimulation: the span is anomalous **and** removing it changes the answer a lot (high leverage). Compute leverage cheaply with an ablation branch: run the same question on `state` minus the flagged span (1–3 extra branches, only for flagged spans). If an anomalous span single-handedly flips the decision, return low confidence or abstain, and name the span.
- **Mechanism C, clonal selection and memory (W2).** Clonal selection means detectors that match get amplified and kept as memory cells. The model analogue is a growing library of injection patterns that were confirmed after the fact, used as few-shot "known non-self" and as training negatives (the Applied Intelligence 2021 variant above). Cheap version: an embedding index with nearest-neighbour lookup per span.
- **Explanations (W4) come free.** Two-signal gating naturally outputs "the answer depends on span X, which looks foreign (signal 1) and is decisive (signal 2)".

### Gaps
- I did not fetch a primary clonal-selection or immune-memory source (Burnet 1959; the de Castro & Von Zuben CLONALG algorithm). The clonal and memory analogy above is inference, not a cited finding.
- NSA is known to scale poorly in high dimensions (detector coverage). I did not retrieve a quantitative source for this. Treat NSA as a design idea, not a proven detector for text embeddings.

---

## 2. Collective animal decisions: honeybees, ants, fish schools

### Takeaway
Social insects reach fast, accurate, cascade-resistant decisions through four things. Scouts assess **independently**. Evidence accumulates in **competing populations with cross-inhibition** (stop signals). Commitment happens at a **quorum threshold**, and that threshold is **tuned to urgency** (a lower quorum when speed matters). For a typed decision model this points to independent evidence probes, mutual inhibition between options, and an explicit quorum or threshold rule for committing versus abstaining.

### Cited Findings
- **Stop signals give cross-inhibition (Seeley et al., Science 2012).** Nest-site scouts send inhibitory stop signals (head-butts) to scouts dancing for *other* sites. This cross-inhibition between evidence-accumulating groups is the same feature found in brains, and it lets the swarm break deadlocks between equally good sites. — [Science 10.1126/science.1210361](https://www.science.org/doi/10.1126/science.1210361); [PubMed 22157081](https://pubmed.ncbi.nlm.nih.gov/22157081/); [companion "breaking deadlock" note, PubMed 22157084](https://pubmed.ncbi.nlm.nih.gov/22157084/)
- Follow-up modelling ("Hive minded") argues that honeybees, like neurons, collectively integrate *negative* evidence as well as positive. — [NSF PAR 10213725](https://par.nsf.gov/servlets/purl/10213725)
- **Ant quorum sensing.** *Temnothorax albipennis* moves to a new nest once the number of ants at a candidate site reaches a quorum. The colony tunes speed versus accuracy by changing search and acceptance rates. One search summary reported quorums of about **5.7 ± 0.5 ants in forced (urgent) emigrations versus 12.7 ± 0.6 in unforced ones**. Ants whose communication was compromised lowered their quorum to keep emigration times normal. — [Pratt & Sumpter, "A tunable algorithm for collective decision-making", PubMed 17038502](https://pubmed.ncbi.nlm.nih.gov/17038502/); [Franks et al., Phil Trans R Soc B 2009, "Speed versus accuracy in decision-making ants"](https://royalsocietypublishing.org/rstb/article-abstract/364/1518/845/57790/Speed-versus-accuracy-in-decision-making-ants?redirectedFrom=fulltext). (Caveat: the numbers came from a search summary. I did not confirm which of these two papers reports them.)
- Ant colony choice has been formally modelled as individual drift-diffusion plus a quorum. — [arXiv 2105.00883](https://arxiv.org/pdf/2105.00883)
- **Speed–accuracy trade-offs are everywhere in animal decisions**: prey and predator detection, pollinator flower choice, spatial exploration. Accuracy should not be measured without decision time. — [Chittka, Skorupski & Raine, TREE 2009](https://www.cell.com/trends/ecology-evolution/abstract/S0169-5347(09)00122-0)
- **Uninformed individuals resist minority capture (Couzin et al., Science 2011).** In golden shiners, a strongly opinionated minority (trained toward yellow, a natural preference) took over a less opinionated majority (trained toward blue). Adding *untrained* fish gave control back to the numerical majority. Across a wide range of conditions, uninformed members "spontaneously inhibit" manipulation by opinionated minorities. — [Science 10.1126/science.1210280](https://www.science.org/doi/abs/10.1126/science.1210280); [PubMed 22174256](https://pubmed.ncbi.nlm.nih.gov/22174256/); [MPG press summary](https://www.mpg.de/4726963/crowd_followers_democracy)

### Inferences
- **Mechanism D, independent scouts, then quorum (W1, W2).** Split the `state` into K chunks or "views" (by source, section, or random subsets) and ask each view the question separately. With Jev-style branching, K views means K prefix computations, so cost grows with K × state length. A cheaper option is to ask per-chunk "does chunk i support option j?" questions over the one shared prefix. Commit only if a quorum of independent views agrees. This resists single-point planted evidence: one planted paragraph is one scout, not a quorum.
- **Mechanism E, urgency-tuned quorum (W2, product idea).** Expose a `quorum` or `min_confidence` knob per request, like the ants' low quorum under urgency. Lower it for triage and raise it for high-stakes calls. It fits the "abstain" product gap directly.
- **Mechanism F, cross-inhibition for Choice questions (W3).** Jev already scores options jointly: adding an irrelevant option lowered the log-odds between existing options (background report). The bee lesson is that inhibition should be *targeted* (evidence for B inhibits A) and should break ties rather than flatten everything. Test for W3: equivalent phrasings or re-ordered options should give the same winner. Enforce it by averaging logits over option permutations. That costs N extra branches on the shared prefix.
- **Mechanism G, "uninformed" dampers (W1).** Couzin's result suggests that adding low-opinion, weakly weighted votes (for example, prior-only branches that do not read the suspicious span) can stop a loud minority signal from taking over the aggregate. In practice: mix in a "no-state" or "state-minus-flagged-spans" prior branch at fixed weight.

### Gaps
- I did not fetch the full Seeley 2012 paper for quantitative stop-signal rates.
- No source was found that tests quorum rules on LLM evidence chunks directly. That application is inference.

---

## 3. Neural and cellular decision making: drift-diffusion, predictive coding, chemotaxis, proofreading

### Takeaway
Cells and brains get high specificity cheaply in four ways. They **accumulate evidence to a threshold** (drift-diffusion). They **transmit only prediction errors** (predictive coding). They **adapt to background levels so that only change matters** (chemotaxis perfect adaptation, robust by network design rather than tuning). They **spend energy on repeated, irreversible checking steps** (kinetic proofreading), which multiplies discrimination beyond any single binding step. Kinetic proofreading is the most directly usable idea for W1: several cheap, independent verification stages multiply rejection of wrong ("near-cognate") evidence.

### Cited Findings
- **Drift-diffusion model (Ratcliff & McKoon, Neural Computation 2008).** Noisy evidence accumulates until it reaches one of two bounds. Stimulus difficulty changes the *drift rate* (information quality). Speed-versus-accuracy instructions change the *boundary separation* (how much evidence is required). Base rates change the *starting point* or drift bias. The model fits accuracy, mean RTs and RT distributions. — [Neural Computation 20(4):873](https://dl.acm.org/doi/10.1162/neco.2008.12-06-420); [PubMed 18085991](https://pubmed.ncbi.nlm.nih.gov/18085991/); [Ratcliff lab explainer](https://u.osu.edu/ratcliffmckoon/the-diffusion-model-for-non-specialists/)
- **Predictive coding (Rao & Ballard, Nature Neuroscience 1999).** Feedback connections carry *predictions* of lower-level activity. Feed-forward connections carry only the *residual errors*. Error-carrying units show end-stopping and other surround effects. — [Nat Neurosci 2:79](https://www.nature.com/articles/nn0199_79)
- **Robust perfect adaptation (Barkai & Leibler, Nature 1997).** In *E. coli* chemotaxis, adaptation (the output returns to baseline under constant stimulus, so the cell responds only to *changes* in attractant) comes from network connectivity and does not need fine-tuned parameters. Experiments later confirmed this robustness. — [Barkai & Leibler, Nature 387:913 (PDF)](https://jeti.uni-freiburg.de/studenten_seminar/stud_sem05/barkai.pdf); [Alon et al., "Robustness in bacterial chemotaxis", Nature 1999](https://www.nature.com/articles/16483)
- **Kinetic proofreading (Hopfield, PNAS 1974).** Specificity in protein synthesis and DNA replication goes beyond what the free-energy difference of a single binding step allows, through a sequence of energy-driven, irreversible steps that each give the wrong substrate another chance to fall off. Reactions that "otherwise appear to be useless or deleterious complications" turn out to be the proofreading. Error falls roughly geometrically with the number of proofreading stages, and each stage costs energy and time. — [PNAS 71:4135](https://www.pnas.org/doi/10.1073/pnas.71.10.4135); [Wikipedia](https://en.wikipedia.org/wiki/Kinetic_proofreading)
- Speed, dissipation and error trade off against each other in kinetic proofreading. — [Murugan, Huse & Leibler, PNAS 2012](https://www.pnas.org/doi/10.1073/pnas.1119911109)

### Inferences
- **Mechanism H, proofreading cascade for evidence (W1).** A planted fact is "near-cognate": it looks like real evidence. Instead of one check, apply k cheap, *partly independent* checks, each able to reject the evidence. For example: (i) is the span consistent with the rest of the document, (ii) is the claimed source present or attributable, (iii) is the answer stable when the span is removed, (iv) is the span imperative or instruction-like. If each check passes a fake with probability ε and the checks are roughly independent, the fake passes all of them with probability about ε^k. The cost is k yes/no branches on the shared prefix, which is very cheap in a Jev-style engine. Honest caveat: the checks must be decorrelated (see §6), or the geometric gain disappears.
- **Mechanism I, drift-diffusion confidence and abstention (W2).** Treat per-chunk log-likelihood ratios as evidence increments and sum them. Report "decided" only when the sum crosses a bound, otherwise abstain. The bound is the product's speed/accuracy knob (it matches the ant quorum). DDM also separates *evidence quality* (drift) from *caution* (bound), which gives an explanation (W4): "weak evidence" versus "conflicting evidence" versus "strong evidence".
- **Mechanism J, predictive-coding surprise as an injection detector (W1, W2).** Predict each span from its context and flag high residuals. That is the same computation as the per-span perplexity in Mechanism A. For W2 it also acts as a distribution-shift signal: if the question or `state` embedding has a high residual against the training manifold, shrink confidence toward the prior. Cheap version: a Mahalanobis distance on pooled hidden states, one extra matrix-vector product per request.
- **Mechanism K, adaptation to the background (W3).** Chemotaxis responds to changes, not absolute levels. Analogue: calibrate each question family against its own base rate, so that the output is the shift from a no-state or neutral-state baseline. This helps consistency across rephrasings, because phrasing-induced bias is shared by both branches and cancels. It costs one extra baseline branch per question. The idea is similar to "contextual calibration" in LLM literature, which I did not source here.

### Gaps
- The proofreading ε^k bound assumes independent checks. I found no source that measures how correlated LLM self-check questions are. (Kim et al. 2025, §6, suggests they will be substantially correlated.)
- I did not verify a source for Wald's SPRT optimality (the normative basis of DDM), or for the contextual-calibration paper.

---

## 4. Evolution and ecology: portfolio effect, redundancy, costly signalling

### Takeaway
Ecological robustness comes from **asynchronous, diverse components**. The portfolio effect only works if parts fail at different times. Honest communication between parties with conflicting interests is kept stable when **signals cost liars more than honest signallers** (differential cost). The "wasteful handicap" part of Zahavi's idea has been challenged, though. For a decision model: value ensemble members for decorrelated errors, not individual accuracy, and trust evidence more when faking it would be hard.

### Cited Findings
- **Portfolio effect (Schindler et al., Nature 2010).** More than 50 years of Bristol Bay sockeye data show that population diversity stabilises the total. Different stocks boom and bust in different years. Without that diversity, returns would swing so much that fisheries would close about every 2–3 years instead of about once every 20–30 years (the Scientific American summary gives these closure frequencies). — [Nature 465:609](https://www.nature.com/articles/nature09060); [Scientific American](https://www.scientificamerican.com/article/salmon-runs-portfolio/)
- **Handicap principle, formalised by Grafen (J Theor Biol 1990).** Honest signals of quality are stable when low-quality signallers pay a higher *marginal* cost to signal. — [PubMed 2402153](https://pubmed.ncbi.nlm.nih.gov/2402153/)
- **Contradicting view.** Penn & Számadó (Biological Reviews 2020) argue that in Grafen's model signals are efficient, not wasteful, and are favoured *despite* their cost, not *because* of it. Their claim is that honesty needs differential cost/benefit, not high absolute cost. — [Biol Rev 95:267](https://onlinelibrary.wiley.com/doi/10.1111/brv.12563)
- A general model separates cues (unfakeable by-products) from handicaps. — [Evolution Letters 2018](https://academic.oup.com/evlett/article/2/3/201/6700585)

### Inferences
- **Mechanism L, a portfolio of decorrelated probes (W2, W3).** A Jev clone's ensemble should be selected for *error decorrelation*: different prompt templates, option orderings, chunkings and possibly different small backbones. Selecting on accuracy alone is the wrong target. Measure the pairwise error correlation on a held-out set and prune redundant members. It costs extra branches on the shared prefix. Different backbones cost more.
- **Mechanism M, "cost-to-fake" weighting of evidence (W1).** Costly-signalling theory says to trust signals that liars find expensive to produce. In documents, cheap-to-fake evidence includes a bare assertion, an "official verdict" line, or a claim in imperative voice. Expensive-to-fake evidence includes internally consistent numbers across sections, cross-referenced entities, cryptographic signatures, or details that must agree with external records. Ask a per-span "is this claim corroborated elsewhere in the state?" question and down-weight uncorroborated decisive spans. Following Penn & Számadó, the design rule is differential cost (fakes need more coordination than truth), not "prefer verbose evidence".
- **Product idea.** "Provenance-weighted" scoring, where the API accepts span-level trust tags (signed, user-supplied, scraped) as the cheapest form of costly signal.

### Gaps
- I found no study that measures a "cost-to-fake" feature for text evidence against prompt-injection attacks. It is an untested proposal.

---

## 5. Economics and markets: prediction markets, wisdom of crowds, scoring rules, peer prediction, manipulation, Goodhart

### Takeaway
The market and mechanism-design literature gives three directly usable tools. First, **strictly proper scoring rules** (log, Brier) are the only training objectives that reward honest probabilities, so calibration should be trained on them. Second, the **"surprisingly popular" / Bayesian Truth Serum** mechanism picks out a correct minority when the majority is systematically wrong, and it has already been adapted to ML ensembles. Third, the **manipulation and Goodhart results** warn that aggregation only resists manipulation when independent, informed counter-traders have an incentive to correct it, and that any fixed proxy (including an injection detector) will be gamed once it is targeted.

### Cited Findings
- **Proper scoring rules (Gneiting & Raftery, JASA 2007).** A scoring rule is *proper* if a forecaster maximises expected score by reporting their true belief F, and *strictly* proper if that maximum is unique. The paper covers the log, quadratic (Brier) and spherical scores and introduces the interval score for interval forecasts (width and coverage). — [JASA 102:359 (PDF)](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf)
- **Bayesian Truth Serum (Prelec, Science 2004).** Each respondent gives an answer plus a prediction of how others will answer. Answers that are *more common than predicted* ("surprisingly popular") score highly, which makes truthful reporting a Bayesian equilibrium even without ground truth. — [Science 306:462](https://www.science.org/doi/10.1126/science.1102081); [MIT Neuroeconomics Lab](https://nel.mit.edu/bayesian-truth-serum/)
- **Surprisingly popular, applied to ensembles.** Prelec et al. (Nature 2017) showed that picking the answer whose actual frequency most exceeds its predicted frequency can beat majority vote. "Machine Truth Serum" (Machine Learning, 2022) carries this into supervised classification ensembles. — [Machine Learning 2022](https://link.springer.com/article/10.1007/s10994-022-06183-y)
- A 2022 registered report re-examined which ingredients of BTS actually drive honesty, so the empirical strength is debated. — [Experimental Psychology 2022](https://econtent.hogrefe.com/doi/10.1027/1618-3169/a000558); [PCI RR recommendation](https://rr.peercommunityin.org/articles/rec?id=149)
- **Social influence can erode crowd wisdom (Lorenz et al., PNAS 2011).** With N = 144, showing people others' earlier estimates narrowed the spread of estimates without improving accuracy, which undermined the wisdom-of-crowds effect. — [PNAS 10.1073/pnas.1008636108](https://www.pnas.org/doi/10.1073/pnas.1008636108). **Contested:** Becker, Brackbill & Centola (PNAS 2017) found that in decentralised networks social influence *improved* accuracy, and argued the earlier small-group studies were underpowered. — [PNAS 2017 PDF](https://ndg.asc.upenn.edu/wp-content/uploads/2017/06/PNAS-2017-1615978114-Collective-Intelligence.pdf)
- **Manipulation of prediction markets (Hanson & Oprea, Economica 2009).** In a Kyle-style model, a manipulator whose target price is uncertain to others does not shift average prices. Greater variance in the target price can even *raise* accuracy, because it increases the returns to informed trading. The condition is that informed traders exist and have an incentive to trade against the manipulator. — [Economica](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1468-0335.2008.00734.x); [Hanson PDF](https://hanson.gmu.edu/biashelp.pdf). Lab evidence on manipulating markets to affect policy: [JEBO 2012](https://www.sciencedirect.com/science/article/abs/pii/S0167268112002223).
- **Goodhart variants (Manheim & Garrabrant 2018).** There are at least four distinct ways a proxy fails under optimisation: regressional, extremal, causal and adversarial. The adversarial variant is when agents deliberately exploit the metric. — [arXiv 1803.04585](https://arxiv.org/abs/1803.04585)

### Inferences
- **Mechanism N, train and report on strictly proper scores (W2).** Train the probability head on log loss (or Brier) and publish per-task-family Brier/log-loss and ECE. For W2, the key is to evaluate proper scores on *held-out task families*. Low ECE on familiar tasks does not show calibration transfers. Cost: free, since this is only the choice of objective and evaluation.
- **Mechanism O, a "surprisingly popular" branch (W1, W3).** For each Choice question, run two branches: (a) "Which option is correct?" giving the posterior p(j), and (b) "Which option would a typical careless reader pick?" giving the predicted popularity q(j). Choose argmax p(j) − q(j), or at least flag cases where the two argmaxes differ. A planted "official verdict" line should push *both* the naive and the careful reading toward the planted answer, so a large naive-versus-careful gap is a manipulation signal. Cost: one extra branch per question. Speculative: this is an adaptation, not a tested defence.
- **Mechanism P, adversarial Goodhart awareness (W1).** Any published injection detector will become a target (adversarial Goodhart). Counter-measures from the Hanson–Oprea logic: keep the detector ensemble *randomised and diverse*, so an attacker's target is uncertain, and use held-out, rotating red-team sets. Do not trust a single fixed filter.
- **Mechanism Q, independence before aggregation (W3).** Lorenz et al. suggest that aggregating members who see each other's outputs narrows diversity. Jev's isolated question branches are already "independent crowd members", which is a structural advantage worth keeping. Do not chain the branches (do not feed answer 1 into question 2) if the goal is aggregation. Chain them only for explicit logical consistency checks (§6).

### Gaps
- I found no source testing Bayesian Truth Serum or surprisingly-popular selection on *single-model* prompt ensembles, as opposed to multi-model ensembles or human crowds.
- I did not retrieve a primary source for the Lucas critique or for Surowiecki's "conditions for crowd wisdom". I omitted them rather than cite from memory.
- Auctions and reputation systems (for example, beta-reputation or EigenTrust weighting of sources) were not researched within the tool budget.

---

## 6. Voting theory and social choice: Condorcet jury theorem, correlation, aggregation paradoxes

### Takeaway
Majority aggregation of many "voters" (models, prompts, question rephrasings) approaches certainty only if errors are close to independent. Real LLMs have **strongly correlated errors**, so naive ensembles will be overconfident. Separately, **judgment-aggregation impossibility results** (the discursive dilemma) mean that majority-voting several related sub-questions can produce a logically inconsistent set of answers. That is exactly Jev's W3, and the fix must be structural.

### Cited Findings
- **Condorcet jury theorem.** With independent voters, each correct with probability > 0.5, the chance that the majority is correct rises toward 1 as the group grows. The Stanford Encyclopedia of Philosophy surveys the extensions and their failure conditions. — [SEP: Jury Theorems](https://plato.stanford.edu/entries/jury-theorems/)
- **Correlation breaks it.** Ladha (AJPS 1992) derived conditions under which the theorem still holds with correlated voters: an upper bound on the average pairwise positive correlation. Kaniovski (Theory and Decision 2010) analysed how correlated votes aggregate. — [Kaniovski, Theory and Decision](https://link.springer.com/article/10.1007/s11238-008-9120-4); [Kaniovski PDF](https://serguei.kaniovski.wifo.ac.at/fileadmin/pdf/condorcet.pdf); [Ladha, discussed in SpringerLink chapter](https://link.springer.com/chapter/10.1007/978-94-015-8767-9_19)
- **LLM errors are highly correlated (Kim et al., ICML 2025).** Across more than 350 LLMs, on one leaderboard dataset, when two models are both wrong they give the *same* wrong answer about 60% of the time. Larger, more accurate models have *more* correlated errors, even across different architectures and providers. This affects LLM-as-judge and hiring (algorithmic monoculture). — [arXiv 2506.07962](https://arxiv.org/abs/2506.07962); [PMLR v267](https://proceedings.mlr.press/v267/kim25e.html)
- **Discursive dilemma / doctrinal paradox.** Majority voting on each premise separately can give a collective set of judgments that is logically inconsistent. For example, a majority accepts P, a majority accepts Q, yet a majority rejects P∧Q. List and Pettit showed that any aggregation rule meeting a few natural conditions (universal domain, anonymity, systematicity) can produce such inconsistency. — [Wikipedia: Discursive dilemma](https://en.wikipedia.org/wiki/Discursive_dilemma); [Mongin, Theory and Decision 2012](https://link.springer.com/article/10.1007/s11238-012-9310-y)

### Inferences
- **Mechanism R, correlation-discounted ensembles (W2).** When combining K branches, do not multiply odds as if they were independent. Estimate the average error correlation ρ̄ offline and use an effective ensemble size K_eff = K / (1 + (K−1)ρ̄), the standard design-effect formula. Kim et al.'s ~60% agreement-when-wrong implies K_eff will be small. Cost: one scalar per task family. This directly curbs ensemble overconfidence.
- **Mechanism S, consistency by construction, not by voting (W3).** The discursive dilemma shows that separately answered, logically linked questions (for example "Is A true?", "Is B true?", "Is A∧B true?", or a Score and a matching Choice) will contradict each other at some rate under *any* independent aggregation. Two routes: (a) premise-based, where you answer the atomic questions and *derive* composite answers deterministically; (b) a post-hoc projection that finds the nearest jointly consistent probability assignment (a small constrained optimisation over at most a few dozen numbers). Both are cheap. Publish a consistency metric (the rate of contradiction on paraphrase and logical-implication test sets) as a differentiator.
- **Mechanism T, paraphrase juries (W3).** Ask the same question in m paraphrases (m branches on the shared prefix). Report the mean probability and the spread. A large spread is a W3 warning and a W2 uncertainty signal. Because paraphrases of one model are highly correlated (Kim et al.), use them as a *consistency diagnostic*, not as independent votes that boost confidence.

### Cross-domain mapping (summary for the report writer)

| # | Mechanism | Origin | Jev weakness | Cheap computation |
|---|---|---|---|---|
| A | Self-profile anomaly per span | Negative selection | W1 | Per-span perplexity from the shared prefix pass |
| B | Two-signal gate (anomalous **and** decisive) | Danger theory | W1, W4 | Ablation branch only for flagged spans |
| C | Memory of confirmed injections | Clonal selection/memory | W1, W2 | kNN over span embeddings |
| D | Independent chunk scouts + quorum | Bees/ants | W1 | Per-chunk support questions on the shared prefix |
| E | Urgency-tuned quorum/threshold | Ant quorum plasticity | W2, product | Request parameter |
| F | Permutation-averaged option scoring | Bee cross-inhibition | W3 | N option-order branches |
| G | "Uninformed" prior branch as damper | Couzin fish | W1 | 1 no-state branch |
| H | Proofreading cascade of k checks | Kinetic proofreading | W1 | k yes/no branches |
| I | Evidence accumulation to bound, else abstain | Drift-diffusion | W2, W4 | Sum per-chunk LLRs |
| J | Prediction-error / OOD residual | Predictive coding | W1, W2 | Mahalanobis on hidden state |
| K | Baseline-subtracted output | Chemotaxis adaptation | W3 | 1 baseline branch |
| L | Select ensemble for decorrelation | Portfolio effect | W2, W3 | Offline error-correlation matrix |
| M | Cost-to-fake / corroboration weighting | Costly signalling | W1 | "Corroborated elsewhere?" branch |
| N | Strictly proper training + held-out-family evaluation | Scoring rules | W2 | Objective choice |
| O | Surprisingly-popular gap | BTS / Prelec 2017 | W1, W3 | 1 "naive reader" branch |
| P | Randomised, rotating detectors | Hanson–Oprea, Goodhart | W1 | Ensemble sampling |
| Q | Keep branches isolated for aggregation | Lorenz 2011 | W3 | Already in the architecture |
| R | Correlation-discounted K_eff | Ladha / Kim 2025 | W2 | One scalar per family |
| S | Premise-based or projected consistency | Discursive dilemma | W3 | Small constrained projection |
| T | Paraphrase jury as a diagnostic | Condorcet + correlation | W3, W2 | m paraphrase branches |

### Gaps
- No empirical source was found that tests mechanisms A–T on prompt-injection or fabricated-evidence benchmarks for probability-output models. All mappings are design hypotheses that need testing on the planned fabricated-evidence test set.
- Arrow's theorem and scoring-rule aggregation methods (for example, extremising log-odds pooling) were not sourced within the budget.
