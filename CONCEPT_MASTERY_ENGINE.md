# DSA Mastery Platform — Concept Mastery Engine

**Version 1.0 — Finalized detailed design**  
**Activity:** 06 — Concept Mastery Engine  
**Status:** CM-01 through CM-08 explicitly approved by Ayan.  
**Release:** Phase 2 intelligence expansion. Project activity remains Phase 0 design.  
**Dependencies:** [PRD](PRD.md), [HLD](HLD.md), [Database and API Design](DATABASE_API_DESIGN.md), [Platform Integrations](PLATFORM_INTEGRATIONS.md), [Retention Engine](RETENTION_ENGINE.md), [PostgreSQL migrations](backend/migrations/README.md), [MVP OpenAPI](api/openapi.json).

## 0. Scope, decisions and release boundaries

The engine estimates a learner's demonstrated capacity to apply DSA concepts across problems and identifies where additional assessment or practice would be valuable. It supplies evidence-backed concept states to the Phase 2 recommendation engine, advanced planner, dashboard, mistake journal, interview preparation and weekly reports.

| ID | Approved decision | Implementation consequence |
|---|---|---|
| CM-01 | Hierarchical weighted evidence model | Deterministic, explainable scoring with independently computed confidence; benchmark latent models later. |
| CM-02 | Preserve PRD weight vector | Independent solving 30%, recall 25%, unseen performance 25%, efficiency 10%, difficulty-adjusted time 10%; transfer gate for Mastered. |
| CM-03 | Score, confidence and evidence gates | 0–100 assessed score, separate confidence/coverage, Not Yet Assessed for insufficient evidence. |
| CM-04 | Curated approach-specific taxonomy | Versioned tree of assessable skills, relational prerequisites, mappings with confidence and explicit alternatives. |
| CM-05 | Conservative historical initialization | Accepted submissions establish solve observations; independence and novelty require separate evidence. |
| CM-06 | Recency-weighted mastery | Recent assessed outcomes influence the estimate; aging reduces confidence, separate FSRS histories preserved. |
| CM-07 | Versioned difficulty and independent tests | Native provider scales, uncertain internal calibration, rule-based unseen assessments. |
| CM-08 | Relational event-based architecture | Existing modular monolith and PostgreSQL, immutable evidence and reproducible projections, additive Phase 2 contracts. |

PRD FR-11 and FR-21 are the principal requirements. FR-12/22/24 and FR-14/15 consume the result. MVP FR-03/04/05/06/07/08/09/10/13 remain governed by the finalized contracts and the approved retention design. FR-16/17/23 (AI analysis, advanced knowledge graph and semantic recommendation) are Phase 3. FR-18 mock interviewing is later.

All new tables, routes, enum additions, jobs and DTOs in Sections 18–20 are proposed Phase 2 implementation contracts. The finalized MVP migration and OpenAPI files are preserved. The numerical parameters below are initial `mastery.v1` policy, chosen to operationalize the approved CM decisions. They require simulation, learner outcome measurement and prospective calibration. They are engineering defaults with no claim of independently established educational validity.

## 1. Fundamentals, objectives and philosophy

Mastery is a construct covering recognition, reasoning, selection, implementation, analysis and adaptation of a concept to unfamiliar tasks. Observable outcomes provide imperfect evidence of this latent capability. The engine should improve the learner's choices by making the strength, breadth, freshness and reliability of that evidence visible.

Objectives:

- Develop independent problem solving and transfer across representations, constraints and problem families.
- Identify actionable gaps at a level fine enough to select meaningful practice.
- Reward reasoning and correct algorithm selection over speed, volume or repetition alone.
- Support experienced learners with sparse or heterogeneous history while honestly communicating uncertainty.
- Provide explanations, correction mechanisms, versioned calculations and auditable data ownership.
- Evaluate value in concepts mastered per quality-adjusted hour of practice and independent unseen performance.

Mastery learning generally organizes instruction around identifiable objectives, assessment and feedback with opportunities to improve. Our users are self-directed, with uneven coverage and optional assessment, so mastery classifications serve as progress indicators and planning signals. Formal certification would require validated assessments and stricter administration.

## 2. Retention, understanding, independent solving and transfer

| Construct | Observable indicators | Engine |
|---|---|---|
| Problem retention | Retrieval of remembered algorithm/complexity, ability to reconstruct a reviewed solution, measured recall | Existing FSRS and its review history |
| Conceptual understanding | Explain invariant, recurrence, preconditions, correctness, complexity and counterexamples | Reasoning rubric associated with a demonstrated approach |
| Independent problem solving | Derive an approach, implement and satisfy task conditions without hints, editorial or supplied algorithm | Practice evidence |
| Transferable mastery | Select and adapt concepts to new surface forms, changed constraints or mixed patterns independently | Unseen practice and mastery tests |

Memory for specific items and generalization benefit from different learning activities. Comparing cases and building explanations can support transfer [1]. Retrieval practice can also yield transfer under varying conditions [2]. DSA requires adaptation through changes in constraints and representation, for example replacing an exact-size sliding window with a minimum covering window or identifying when monotonicity fails.

A learner can recall familiar problems fluently while struggling on a new variant. Conversely, an advanced solver can forget implementation details of a particular past problem. FSRS tracks individual problem states; the mastery model summarizes observed skill across tasks. A single acceptance on an unfamiliar problem is informative, but repeated successful transfer across meaningful variations gives stronger evidence.

```mermaid
flowchart LR
  L[Prior learning and practice] --> R[Problem recall]
  L --> I[Independent reasoning]
  R --> I
  I --> A[Algorithm selection and implementation]
  A --> U[Transfer to unfamiliar variations]
  R --> F[FSRS memory evidence]
  R --> M[Concept evidence]
  A --> M
  U --> M
  M --> P[Targeted practice and assessments]
  P --> L
```

## 3. Concept taxonomy and prerequisites

Use a stable concept UUID and slug with a versioned semantic definition, level, parent, type, aliases, learning objectives, assessment checklist, representative variants and lifecycle (draft, active, deprecated). A topic groups subtopics; assessable leaves represent specific techniques, patterns or data-structure operations. A skill that warrants direct assessment at a seemingly internal node receives an explicit leaf, e.g. `dp.state-design`. Cross-cutting skills have a single canonical parent and can appear as related links elsewhere. Each active leaf has exactly one aggregation parent. Slugs and concept IDs remain stable through wording changes; a semantic split/merge is a versioned taxonomy change.

Initial curated coverage follows common DSA curricula [3] and interview/competitive practice requirements. The initial seed list must be versioned, with examples and reviewed prerequisites before publication.

| Topic | Subtopics and example assessable leaves |
|---|---|
| Foundations | Complexity analysis, loop invariants, recursion base/transition, sorting comparators, modulo arithmetic, binary representation |
| Arrays and strings | Prefix/difference sums, two pointers (opposite/same direction), fixed and variable sliding windows, frequency counting, string matching (KMP/prefix function, rolling hash) |
| Search and sorting | Binary search boundaries, binary search on answer, merge and quicksort, counting sort, selection/top-k |
| Hashing | Membership, frequency map, prefix-state lookup, collision awareness |
| Linked lists | Traversal, reversal, fast/slow pointers, cycle detection, merging |
| Stack, queue and heap | LIFO/FIFO, monotonic stack, monotonic deque, priority queue, two heaps |
| Trees | Recursive and iterative traversals, BST operations, path/diameter reasoning, LCA, tries |
| Graphs | Representation, BFS, DFS, connected components, topological ordering, DSU, shortest paths (BFS, Dijkstra, Bellman-Ford, Floyd-Warshall), MST, SCC |
| Greedy | Exchange argument, interval scheduling, resource ordering, Huffman-style merge |
| Dynamic programming | State design, recurrence, memoization/tabulation, 1-D, grid, knapsack, subsequence, interval, tree, digit and bitmask DP |
| Backtracking | Choice/undo, constraint pruning, subsets, permutations, search trees |
| Range queries | Prefix sum, Fenwick tree, segment tree, lazy propagation, sparse table |
| Math and bit techniques | GCD, number theory, primes/sieve, exponentiation, combinatorics, XOR, bitmasking |
| Advanced competitive patterns | Meet-in-the-middle, coordinate compression, sweep line, offline queries, amortized techniques |

Example hierarchy:

```text
graphs
  traversal
    bfs (algorithm)
    dfs (algorithm)
  shortest-path
    unweighted-shortest-path (pattern)
    dijkstra (algorithm)
dynamic-programming
  foundations
    state-design (technique)
    transition-design (technique)
  variants
    knapsack-01 (pattern)
    knapsack-unbounded (pattern)
```

Prerequisite edges are directed from prerequisite to dependent and carry type `required` or `recommended`, rationale, strength and taxonomy version. The required graph must be acyclic, checked transactionally at release. Examples: queue operations → BFS; graph representation → BFS; BFS → unweighted shortest path; priority queue and relaxation → Dijkstra; state design and recurrence → knapsack; array prefix sum → certain range-query techniques. Binary search on answer requires monotone predicate reasoning and binary search boundaries. Required means meaningful preparation for the skill, not forced learner navigation. General mastery of a prerequisite grants no automatic mastery points to descendants, and expertise in a descendant generates evidence for a prerequisite only when explicitly demonstrated and attributed.

Taxonomy administration uses a reviewed release manifest and regression fixtures. Public shared metadata contains authorized facts and original taxonomy descriptions. User-defined tags and notes stay private; equivalent tags can be linked to canonical slugs by the user. Deprecated concepts retain old IDs, mapping references and snapshots. A new semantic version explicitly maps old coverage where defensible; new split skills begin with insufficient evidence pending attributable reassessment.

## 4. Problem-to-concept mapping

A mapping revision binds a problem identity (or private provisional user problem) to one or more solution approach definitions. An approach definition holds label, necessary leaf concepts, relative assessment weights, difficulty/complexity expectations and variation family. It can reference an authorized public method or user-owned approach; user-specific assignments never update the public catalog automatically.

| Example approach | Concepts and raw weights | Confidence example |
|---|---|---|
| Count subarrays with target sum using prefix-state lookup | Prefix sum .60; hash-map lookup .40 | .95 curated |
| Longest subarray with a bound and monotonic validity | Variable sliding window .80; frequency map .20 | .90 curated |
| Find a pair meeting a target with a hash map | Hash lookup 1.00 | .90 curated |
| Same pair problem using ordered two pointers | Sorting .25; two pointers .75 | .90 curated |
| Provider label without demonstrated approach | Candidate association only | .35–.55 |

For every scored approach, allocate mass over canonical leaves such that \(a_{pc}\ge0\), \(\sum_c a_{pc}=1\). Relative weights reflect which conceptual reasoning the task actually assesses. Routine incidental operations may be associated for search with assessment weight zero. Mapping confidence \(m_{pc}\in[0,1]\) is a reliability coefficient, independent of this budget, and never renormalize confidence upward. Initial policy: curated reviewed .90–1.00, learner-confirmed approach with coherent rubric .70–.85, tag-derived hypothesis .35–.55. Use \(m\ge.60\) and at least one explicit demonstrated leaf for scored ordinary evidence, \(m\ge.80\) for mastery test targets. Lower-confidence tags support discovery/coverage and mapping prompts.

An event may demonstrate distinct concepts in a composite solution. The evidence mass is apportioned once across unique leaves, combining duplicate aliases before normalization. A successful alternative approach assesses only the demonstrated leaves of that approach. When multiple approaches are recalled in one session, use one declared primary approach and explicitly apportioned weight for additional separately demonstrated reasoning, with total budget ≤1. If the learner cannot identify the used approach, eligible mapping remains a candidate; no inferred mastery credit or failure is assigned to every possible tag. Unambiguous curated single-approach historical records may generate limited exposure evidence under Section 11. Unknown attribution is visible and eligible for correction.

A mapper stores provider tag/field observations, approved mapping version, leaf weights, method and confidence, family ID, source, timestamp and rationale. Map confidence can be measured through human double-review agreement and subsequent outcome linkage. Revisions supersede versus overwrite; scoring uses the pinned mapping for reproducibility. New mapping releases can trigger separate labeled re-projection if attribution is defensible. Disputed or contradictory mapping is suppressed until resolved. Keep canonical identity and family identity distinct. A curated problem family groups known translations/clones or near-equivalent solution structures across platforms. It constrains repeated evidence and novelty without merging library records.

## 5. Alternatives and research

| Approach | Form and advantages | Suitability and decision |
|---|---|---|
| Skill tree | Completion/level per node and prerequisite rules | Excellent transparent navigation, insufficient for heterogeneous outcomes, evidence freshness or uncertainty alone. Use hierarchy around the selected model. |
| Knowledge Tracing (KT) | Family of models updating learner skill estimates sequentially from observed opportunities | Appropriate long-term direction, but task granularity, multi-concept attribution, missing data and selective practice require careful measurement [4]. |
| Bayesian Knowledge Tracing (BKT) | Hidden binary known/unknown state with prior, guess, slip and learning transitions | Interpretable temporal probability for repeated skill opportunities. Fit and validate skill-specific parameters; multi-skill tasks, assisted outcomes and forgetting extensions complicate inference [5]. |
| Performance Factors Analysis (PFA) | Logistic prediction with prior successes and failures per knowledge component | Transparent fitted comparator when labeled longitudinal data are available [6]. |
| Item Response Theory (IRT) | Latent ability and calibrated item difficulty/discrimination | Useful for aligned test difficulty and transfer prediction. Requires common anchors, local independence and dimensionality checks; heterogeneous provider ratings and repeated related tasks complicate initial fits [7]. |
| Deep Knowledge Tracing (DKT) | Sequence neural model predicts future response performance | Flexible; substantial high-quality sequential data, validation, interpretability and privacy burden. Consider research comparator in future [8]. |
| Weighted evidence | Per-component, attribution-adjusted weighted means with coverage, rules and provenance | Deterministic, workable with partial records, explainable and testable from launch. Requires carefully maintained rules and outcome validation. Adopt CM-01. |

BKT illustrates the data requirements. For prior learned probability \(p\), slipping probability \(s\), guessing probability \(g\) and learning transition \(l\), update on success:

\[
p^+=\frac{p(1-s)}{p(1-s)+(1-p)g},\qquad
p_{next}=p^++(1-p^+)l.
\]

On failure replace the numerator by \(ps\) and the denominator by \(ps+(1-p)(1-g)\). Standard BKT assumes the learning transition described in the original procedural tutoring setting; an added forgetting transition would be separately estimated. A single accepted multi-skill contest solution does not identify which underlying skills were used or independently understood.

A two-parameter logistic IRT model uses \(P(Y=1|\theta,b_i,a_i)=\sigma(a_i(\theta-b_i))\), where ability \(\theta\), item difficulty \(b_i\) and discrimination \(a_i>0\) are fitted on comparable responses. Local dependence from near-clones and multiple attempts can distort parameter estimates and must be handled. PFA can fit \(\operatorname{logit}P=\beta_c+\gamma_c S+\rho_c F\) for cumulative successes and failures (multi-concept extension sums terms). These models predict observed outcomes under assumptions, which can be compared to transfer prediction from the selected score. They should run as versioned experimental models before any production change.

Architecture alternatives: synchronous scoring of all concepts during an FSRS grade couples retention latency to catalog size; pure read-time replay imposes expensive dashboard queries; materialized PostgreSQL projections updated by durable tenant-scoped jobs offer responsive reads with bounded eventual consistency. Prefer the latter plus atomic evidence capture in originating transactions. A dedicated microservice, graph DB or vector DB has no demonstrated Phase 2 necessity under HLD load assumptions. Later evaluation is workload-driven.

## 6. Mathematical model and policy v1

### 6.1 Evidence units and eligibility

For learner \(u\), leaf \(c\), component \(j\in\{I,R,U,E,T\}\), evaluation time \(t\) and event \(e\), store:

- A rubric result \(x_{ej}\in[0,1]\) or null (unobserved).
- Leaf attribution \(a_{ec}\in[0,1]\) with sum ≤1, mapping confidence \(m_{ec}\in[0,1]\), reliability \(q_{ej}\in[0,1]\), difficulty factor \(h_{ej}>0\), evidence mode, event ID, occurrence and ingestion instants, family ID and source provenance.
- Distinct attempt episodes; no independent sample is invented per submission, component or concern.
- Eligibility filter: active valid event, approved scoring method and mapping, known result for that component, and effective at the selected cutoff. Occurrence instant must be ≤t. Excluded evidence has no contribution; track exclusion reasons and counts.

Compute \(r_e(t)=2^{-\Delta_e/H_j}\) for known time \(\Delta_e=\max(0,(t-t_e)/86400)\) in UTC days. Date-only events use the original local date, normalized per integration contract and reliability discounted by .90. Unknown dated legacy events use a constant .25 freshness factor until corrected, with a recorded unknown-date flag; they remain subject to historical caps and never satisfy recent-assessment gates. No synthetic occurrence instant. Proposed half-lives I/U 120 days, R 90, E/T 120. These represent evidence freshness, not FSRS retrievability.

Raw contribution:

\[
v_{ecj}=a_{ec}m_{ec}q_{ej}r_e(t)h_{ej}.
\]

For each leaf, component and family, cap correlated mass. For each family \(f\), \(V_{fcj}=\sum_{e\in f}v_{ecj}\). Let \(d_{fcj}=\min(1,1.5/V_{fcj})\) when positive, else 1. Before this calculation, bound all legacy-only observations for this leaf/component to total mass .5 by proportional scaling, applied after raw weighting. For a concrete event weight \(w_{ecj}=v_{ecj}d_{fcj}\) (using legacy-scaled v). A flood of 100 submissions or repetitions cannot exceed capped family influence; the relative outcomes are preserved, including failures. One episode produces at most one observation per concept/component. Repeated practice/test outcomes on the same problem within 24 hours of the first finalized outcome share one mastery opportunity: retain that first assessment for scoring and associate subsequent outcomes as learning activity, except auditable corrections to the first; a review event may independently assess recall but same-family and same-day review events are coalesced into the first eligible recall event for scoring. Retain every original observation, including excluded ones, for history. Independent failure then correction after assistance remains a single pre-help assessment and learning outcome.

Let \(W_{cj}=\sum_e w_{ecj}\), \(S_{cj}=\sum_e w_{ecj}x_{ej}\). If \(W_{cj}=0\), \(X_{cj}=null\); otherwise \(X_{cj}=S_{cj}/W_{cj}\). For numerical cutoff use \(W\ge 10^{-9}\). A component counts as available for the score if \(W\ge.25\); lighter evidence remains visible as preliminary. There is no arbitrary imputation of missing performance. Core assessment coverage \(C_c=\sum_{j:W_{cj}\ge.25}\lambda_j\) with \(\lambda=(.30,.25,.25,.10,.10)\).

\[
M_c(t)=100\frac{\sum_{j:W_{cj}\ge.25}\lambda_j X_{cj}}
{C_c},\quad C_c>0.
\]

If coverage is zero, estimate is null. The score is an index, not a probability of success. Publish the score only when assessment gates in Section 8 hold; otherwise return null score and an optional clearly labeled provisional estimate. Keep component values and coverage visible. Round to one decimal for display only, using full precision for gates.

### 6.2 Reliability, difficulty and correlated observations

| Source and condition | q before applicable modifiers |
|---|---:|
| Accepted independently attempted test, reliable submission linked to session and rubric | 1.00 |
| Structured test with user-asserted verdict and rubric | .75 |
| Structured practice, accepted linked submission plus independent reasoning | .90 |
| Explicit independently solved practice, self-report with rubric | .70 |
| Independent failed structured attempt with recorded target reasoning | .80 |
| Attributed full/deep/quick recall review of reported grade | .80/.75/.60 |
| Single curated historical solve with confirmed acceptance | .20 (exposure-only, Section 11) |
| Historical user-asserted solve with unique approach | .10 (exposure-only) |
| Contradictory status, ambiguous approach or unknown outcome | 0 |

These are initial coefficients, not measured probabilities. Individual-source provenance and evidence type matter. Verified acceptance increases confidence in correctness only; independence and conceptual explanation remain attested unless separately observed. Historical exposure never enters I/U, recall, E or T as successful performance. It is kept in an auxiliary exposure ledger with a capped mass .5 per leaf; the model's legacy cap applies if historical explicit rubric-based assessments with valid independence/recall are imported in a future authorized format. Current MVP historical graded reviews can be replayed as genuine recall using their timestamps and rubric. Plain solved history carries no scored component. For recall with null independent flag use .70×q where grade provides a valid rubric; do not use such events as independent successes for gates. Contradictions between durable sources suppress the affected correctness assertion pending adjudication, without erasing other valid evidence.

Difficulty factor: use 1 for R/E/T (their rubrics already encode relevant properties); for I/U use a versioned informative challenge weight \(h=0.8+0.4d\) for normalized difficulty estimate \(d\in[0,1]\) of reliability ≥.70 (Section 13); unknown gives 1. Difficulty changes contribution, not correctness. Challenging successful or failed tasks have slightly larger weight. Test challenge requirements and stratified reporting correct the risk of systematic failure on harder items. A separate easy-challenge gate prevents all-easy progress being mistaken for Mastered. Unknown timing or complexity yields null E/T as applicable. Dependence between dimensions is expected; the fixed PRD weights represent a construct index, and the confidence formula conservatively avoids counting each channel as a new independent opportunity.

### 6.3 Pseudocode

```python
def project(user_id, cutoff, watermark, config):
    sources = effective_evidence(user_id, cutoff, watermark, config)
    observations = resolve_corrections_and_aliases(sources)
    observations = collapse_same_episode_and_same_day_recalls(observations)
    for leaf in config.taxonomy.assessable_leaves:
        rows = eligible_attributed_rows(observations, leaf, config)
        for component in COMPONENTS:
            results = known_results(rows, component)
            weighted = compute_recency_reliability_difficulty(results, cutoff)
            bounded = cap_legacy_then_family_mass(weighted)
            mass[component], points[component] = summed_weight_and_points(bounded)
        available = components_with_mass(mass, threshold=0.25)
        components = weighted_means(mass, points)
        estimate, coverage = weighted_index(components, available, config.weights)
        confidence, gates = assess_support(rows, mass, coverage, cutoff, config)
        output(leaf, estimate, confidence, gates, components, mass, coverage)
    return aggregate_unique_leaves_and_diagnose_gaps()
```

A pure scorer receives immutable normalized inputs, cutoff, taxonomy/mapping/difficulty/calibration versions, algorithm config and ledger watermark, returns new score/state and explanation. Input sorting by occurred time, observed time and stable UUID; deterministic decimal quantization for persisted sums and outputs (six decimal places, round half even), deterministic reference math and test tolerance for exponentials. Recency snapshots use UTC time, independent of client timezone. Score outputs and decisions are associated with the exact config.

## 7. Five component definitions and approved weights

| Component | Weight | Eligible outcome rubric |
|---|---:|---|
| I, independent solving | .30 | First substantive attempt at a practice episode; 1 independent correct algorithm and completion; .6 correct core reasoning with incomplete implementation; .25 identifiable partial conceptual reasoning; 0 explicit inability/incorrect core. Assessed at pre-help checkpoint. Familiar repeated coding without new derivation belongs in R. |
| R, recall | .25 | Again 0; Hard .50 if independent, .25 when assisted or independence unknown; Good .85; Easy 1; Good/Easy null independent flag allowed with q discount per Section 6. A grade of Again is 0 even if subsequent prompted completion. |
| U, unseen performance | .25 | First novel practice or independent test. Correctness, reasoning and variation evaluated with Section 14 rubric. Verified novelty required by operational policy, including attestation. |
| E, algorithmic efficiency | .10 | Correct proposed/implemented approach with explicit asymptotic time/space comparisons against a reviewed feasible target for the problem. |
| T, difficulty-adjusted time | .10 | Independently correct eligible implementation with reliable active-time observation and suitable reference benchmark. |

For I and U, an explicit pre-help attempt can be scored even if the learner later uses assistance. No pre-help attempt or assistance before all reasoning results in unknown independent outcome unless learner explicitly records inability after attempting. A qualifying test/novel ordinary solve contributes I and U from the same episode because the components measure different attributes. Correlated support is bounded using the episode support budget in Section 8. I reflects independent solution capability; U requires novel, relevant problem-family variation and adds generalization evidence.

E and T are collected primarily with independent correct solutions (including tests). E uses human/learner assessed complexity and a versioned reviewed approach target. Define \(E=.7 e_{time}+.3 e_{space}\), with per-axis 1 meets/exceeds admissible target, .5 feasible but materially less efficient, 0 violates required constraint. Compare with valid alternative Pareto profiles, choose max among compatible targets by deterministic tie-break. Select an explicit feasible non-dominated target respecting the task constraints; reject incompatible simultaneous targets. Unknown axis produces null E to avoid inferring from the other. Runtime/memory percentiles from remote judge hardware and language do not establish algorithmic asymptotics. T uses Section 13; speed never compensates for incorrect reasoning in E/T or gates.

R mode matters by reliability: quick recall checks algorithm/complexity; deep includes derivation and edge cases; full includes implementation. A full reimplementation can provide E only with attributable correct implementation and complete independent rubric, and never U for that familiar item. Its duration belongs to the review-mode metrics; use T only with a comparable independent solving benchmark (full recall excluded from solving-time T in v1).

Weights balance acquisition, retrieval and transfer while limiting speed/efficiency to 20%. Efficiency is valuable for DSA interviews and contest constraints, yet over-rewarding speed biases against thoughtful learners, access needs and complex problems. The initial vector stays unchanged as approved. Evaluate alternatives (e.g. .30/.20/.35/.10/.05 for stronger transfer, .35/.25/.30/.10/0 for time-free index) prospectively on held-out transfer performance, calibration, adherence, missingness, learner outcomes and fairness. Never infer weights from product engagement alone. Primary production weight changes require a new version and reviewed evidence; both old and new score histories remain available.

## 8. Normalization, confidence and classification

The quality-weighted index from Section 6 is in [0,100]. Its confidence describes evidence adequacy. It is not a Bayesian posterior or confidence interval.

To limit duplicated support from an event appearing in several components, compute per-family episode support for a leaf:

\[
 b_{ec}=\max_j w_{ecj},\quad
 B_{fc}=\min(1.5,\sum_{e\in f} b_{ec}),\quad
 B_c=\sum_f B_{fc}.
\]

Use only scored observations from distinct finalized episodes; when an episode yields practice and review observations, share its episode ID and take the max over all rows of the episode. Count diverse families \(D_c=\#\{f:B_{fc}\ge.25\}\). Let \(F_c=\min(1,B_c/6)\), \(G_c=\min(1,D_c/4)\). Confidence is

\[
 K_c=100(0.50F_c+0.30G_c+0.20C_c).
\]

If B=0, K=0. A count of diverse families plus weighted support prevents many repeats in one family from generating high confidence. Missing dimensions lower confidence. Support is evaluation-time weighted, so aging can lower support/family count after family caps cease to bind; measurement correction and threshold crossings are auditable. Track disagreement per component (weighted mean absolute deviation \(A_j=\sum w|x-X|/W\)), contradiction count and latest attributable outcome. Show whether evidence is skewed (one family, provider, difficulty, review mode) and mixed. Optionally classify a confidence band low <50, moderate [50,75), high ≥75, with underlying support visible. The index has no guaranteed frequentist coverage. Later quantify predictive uncertainty from actual validation and, if useful, clustered bootstrap per learner/family.

Initial gates evaluated in order:

1. Assessed requires \(B\ge2\), \(D\ge3\), \(C\ge.55\), I and R available, and one distinct explicit independent solving assessment with mapping confidence ≥.60, q before freshness ≥.70, known success/failure and age ≤180 days. Otherwise level `not_yet_assessed`, score null; provisional estimate optional. A failed independent attempt meets the observation condition.
2. With adequate evidence: score <40 Beginner; [40,60) Developing; [60,80) Proficient; [80,90) Advanced; ≥90 Advanced pending Mastered gates. Use raw values.
3. Mastered requires score ≥90, K≥75, U available with X_U≥.85, X_I≥.80, D≥4, B≥4, plus at least two independent novel successful assessments in different problem families within 120 days at appropriate reviewed/calibrated challenge. Each must have mapping confidence ≥.80, q≥.75, novelty attested, U rubric ≥.85, correct outcome, no prohibited aid. At least one is a mastery test with changed representation/constraints and both have difficulty at or above concept target (Section 13). Known, curated challenge target can be used when empirical normalization is unavailable. Do not count imported success or duplicate families. If a recent independently evaluated failure on the same target occurs after the latest qualifying success, suppress Mastered until a later distinct qualified success, regardless of aggregate score. Learner UI explains unmet gates.

Example full component values (I .80, R .90, U .70, E .90, T .75) give \(100(.24+.225+.175+.09+.075)=80.5\). If B=4.8 and D=4, confidence \(100(.4+.3+.2)=90\), Advanced. Suppose T absent. Coverage .90 and provisional/assessed score \(100(.24+.225+.175+.09)/.90=81.1\); K=88 with same B,D. Unavailable timing is indicated, not zero-filled. If high score 93 and no independent transfer gate, level Advanced with "Complete two unfamiliar variations to demonstrate mastery."

Illustrative event math: for one primary skill, two recall observations from different families with grade Good (.85) today, Easy (1) 90 days ago (q=.75, mapping .90, a=1, h=1) have weights .675 and .3375. R=(.57375+.3375)/1.0125=.90; R mass 1.0125. Adding an eligible current Again with q=.75 from third family yields R=.54 and W=1.6875. At 90 days further all three weights halve (absent other changes), R remains .54 while mass and confidence decline. Relative decay of mixed-age evidence can shift the index, and threshold crossing may remove coverage. Distinguish this from a measured loss of knowledge.

## 9. Evidence acquisition and provenance

| Event | Available facts | Expected contribution |
|---|---|---|
| New planned practice episode | Declared approach, novelty, assistance, pre-help reasoning, outcome, timestamps | I; U if eligible; E/T for correct independent solution |
| FSRS graded review | Immutable review ID and session, grade, actual mode, flags, date, timing and config | R; E for a complete valid full rubric |
| Imported accepted submission | External identity, verdict, owner association and provenance | Exposure; link correctness to assessed episode when independently attributable |
| Unsuccessful submission | Verdict and timestamp, possible compilation/implementation error | Attempt context; episode failure only from explicit assessed rubric |
| Learner feedback | Self-reported approach, hint/editorial, novelty, difficulty, reason and explanation | Observations and mapping correction; source-aware reliability |
| Mastery test result | Candidate, target/variation, checkpoints, outcome, assistance, rubric, result provenance | I/U and eligible E/T |
| Corrected facts or merge | New source observation, identity reconciliation, rejudge and user correction | Superseding/invalidation record, projection replay |
| Skip/abandon/import failure | Session metadata or failure coverage | Coverage/operations; no implied success or failure |

Practice assessment form asks whether previously seen/solved/studied, assistance before attempt, concept approach after submission, invariant/recurrence or reasoning, correctness and verdict source, optional timing and complexity. Prompt choice should not reveal the target algorithm before attempted reasoning. Store `event_kind`, `source_type`, stable source ID/key, `user_problem_id` when applicable, episode ID, start & outcome dates, source observation time, correctness/assistance/novelty observations, mapping/family versions, rubric version and normalized outcomes; preserve raw approved facts separately from scoring decisions. For an authorized submission match require same owner/problem, accepted final verdict and date within episode boundary including bounded clock tolerance; ambiguous matches remain user-asserted. Submission source and code are optional; no automatic code analysis in Phase 2. Confirmation can improve reliability via supersession, rejudge can invalidate correctness. Retention's existing grade remains immutable.

A repeated sync is deduplicated by source identity and immutable observed change. History absence, team participation and an inferred duration between submissions are insufficient to assert individual competence. Observe privacy and coverage contracts in PLATFORM_INTEGRATIONS.md. External hints/editorials can be attested; the system cannot directly observe all outside exposure and must label self-reported facts.

## 10. Independence, familiarity, assistance and repeated attempts

Maintain separate observations `independence` (independent, assisted, unknown), `novelty` (new, familiar, unknown), `learning_stage` (initial, repeated, reimplementation), correctness (correct, partial, incorrect, unknown), and assistance kind (none reported, hint, algorithm reveal, code/editorial reveal, collaboration/AI, unknown). Monotonic in-session help flags mirror retention. Lock and persist the pre-help assessment before allowing an in-app reveal. Self-reported external hints are included.

| Example | Treatment |
|---|---|
| Learner derives correct invariant before code, passes judge without help | Independent I; U if new family and rubric eligible |
| Learner receives small hint then solves | Record initial checkpoint result, assistance and learning completion. Later independent new episode can demonstrate improvement. |
| Learner reads complete editorial after explicitly failing | Initial I/U failure with eligible attribution; completion is assisted learning. FSRS may later assess recall. |
| Learner copies or recognizes a memorized familiar solution | Record exposure or recall with appropriate rubric; transfer remains unassessed. |
| Same episode has six wrong answers then accepted independent solution | One final episode outcome with optional mistake context, no penalty per submission; pre-help rubric preserved. |
| Learner could not solve because syntax/runtimes failed despite correct reasoning | Partial I/U rubric distinguishing reasoning and implementation; complexity and timing conditional. |
| Accepted historical solution, no help data | Source-confirmed solve and exposure; I/U unknown. |
| Mixed concepts fail, culprit unclear | Record overall attempt, score identified failed leaf only if justified; ask for targeted diagnostic rather than penalizing unrelated tags. |

Reasoning checklist: identify preconditions, choose algorithm independently, justify invariant/recurrence/exchange argument, derive complexity and edge cases, adapt to constraint changes. A correct memorized explanation can still be evidence of recall; independent transfer needs fresh case variation. Learner honesty and assessment design matter. Avoid accusatory language and maintain ability to correct misreported observations with auditable supersession. Tests may record `unknown` and prompt an alternate form if assistance or novelty cannot be established.

## 11. Cold start and historical import

New learner begins with relevant taxonomy and zero score/confidence, level Not Yet Assessed. Optional goals/claimed skill levels guide starting practice and diagnostic selection but provide no measured component values. A self-selected beginner/advanced baseline is planning input only. Recommend manageable representative diagnostics across foundational concepts at learner-appropriate difficulty.

For historical import:

1. Resolve stable library identity, aliases and source provenance, preserve unknown timestamps and coverage.
2. Map confidently attributable solved items and aggregate exposure per concept/family. Source-confirmed acceptance exposure weight .20, user-asserted .10, with attribution and mapping confidence, freshness and per-leaf capped exposure .50. Store raw counts and distinct family coverage separately. Status conflict/unknown approach stays pending.
3. Ingest existing immutable MVP review events with event mode, grade, flags, timestamp, version and mapping. If multiple possible approaches with no historical evidence of approach, hold as unattributed; allow learner to link an attributable approach with provenance. No inferred independence or novelty from acceptance.
4. Enqueue bounded batches for projections; initialize only observed/goal-relevant rows and compute virtual unassessed rows for rest. Replay on mapping corrections. Preserve existing FSRS initial cards and reviewed due dates exactly.
5. Use reported exposure, prior difficulty and existing due work to choose representative assessment families. Deduplicate old variants, distribute across goals and potential gaps. The planner continues retention-first allocation, including existing historical backlog controls.

Example: a learner imports 2,000 accepted problems including 100 DP tasks. Even a confident map supports the message "100 recorded problems; independent transfer evidence needed" and targeted diagnostics. Three spaced independent practice families plus eligible recall establish assessment once support threshold reached. A learner with 50 prior independent recall reviews can have strong R and historical coverage, but I remains unassessed until actual independent solving evidence exists. Historical imports must not fabricate past mastery snapshots or turn all familiar problems into unseen tests.

## 12. Updates, aging, failures and corrections

```mermaid
stateDiagram-v2
  [*] --> NotYetAssessed
  NotYetAssessed --> Assessed: minimum coverage and support
  Assessed --> Mastered: score and transfer gates
  Mastered --> Assessed: new failure or stale gate
  Assessed --> NotYetAssessed: support expires or evidence invalidated
  Mastered --> NotYetAssessed: evidence revoked or aged below threshold
  Assessed --> Assessed: improving or declining score
  NotYetAssessed --> NotYetAssessed: exposure or sparse evidence
```

Assessed contains Beginner, Developing, Proficient and Advanced. Transitions derive from full precision gates; do not force one-level-at-a-time transitions. Compare daily snapshots using same model version, time cutoff, mapping policy and score definition. Mark version changes or data corrections clearly. UI can distinguish score movement from reduced evidence freshness. Show last assessed time, current support, transfer gate status, and historical best on tested comparable version.

Evidence growth changes weighted means. Recency at read cutoff can make confidence decline even in absence of events. Recompute stored daily snapshots/materialized state at least once per UTC day for active/previously assessed concepts; live state reports its actual evaluation timestamp and dirty/stale watermark. No timer creates failure. Repeated failure across distinct families lowers I/U/R specifically, prompts targeted diagnostics and can revoke Mastered until contrary evidence; within-family cap attenuates same-problem repetition. Preserve assisted improvement as learning activity. Contradictory outcomes across comparable tasks can indicate context-sensitive skill (e.g., tree DP succeeds but interval DP fails), mapping problems or reporting noise. Keep both legitimate results and expose variability. Contradiction about an identical outcome (rejudge/correction) uses immutable supersession and rematerialization of active revision.

When evidence is corrected, invalidate only affected facts/attributions with a reason, actor, event time and new record. Retain original scoring snapshots and input manifest, allowing an as-known-then replay and a corrected-history replay distinctly labeled. A later discovery of an earlier submission moves exposure novelty status prospectively in a corrected view, flags prior affected transfer results and lowers eligible support without modifying the original assessment record. Never use import arrival time as occurrence or silently reset FSRS. Corrections to a user's problem eligibility go through existing library and retention transaction; the mastery projection consumes affected-root invalidation.

## 13. Difficulty normalization and solving-time policy

Respect the provider-specific `Difficulty` contract and nullable band. Codeforces exposes an optional problem rating and tags [9]; numeric CodeChef ratings have their own native interpretation [10]. LeetCode's labels easy/medium/hard remain ordered, coarse and user-supplied or otherwise authorized under the approved integration contract.

| Provider | Raw observation | Initial mastery handling |
|---|---|---|
| Codeforces | Native problem rating (when present) | Ordinal ordering within scale, unknown calibrated d initially. |
| CodeChef | Native numeric problem rating | Ordinal ordering within source; do not identify same numbers with CF. |
| LeetCode | easy, medium, hard | Native ordered bands; allow initial source-specific ordinal estimate .20/.50/.80 with low reliability .40 and wide range. |
| Missing/conflicting | null or disputed facts | Difficulty null; use neutral indicator for general observations and request correction or curated test challenge. |

For numeric scales, an optional provisional source percentile uses authorized catalog sample with minimum 100 rated problems per source and version: \(d_s(r)=(\#(r_i<r)+.5\#(r_i=r))/N_s\), clamped [0,1]. The sample may be biased by problem selection and available source records, so initial reliability ≤.50; preserve sample bounds, coverage and version. Percentiles reflect source difficulty order and are not evidence of cross-platform equivalence. Example CF 1400 at .40 of catalog and CodeChef 1400 at .60 have separate provisional values and uncertainty. Numeric values outside sampled support are marked extrapolated with low reliability. LeetCode labels use ordinal bins and cannot resolve within-band variation. Do not alter MVP band's existing calibration rules or public library fields. Store a separate `mastery_difficulty` projection.

Calibration after sufficient outcomes: collect independent first-attempt results on reviewed common concept/variation families, deliberate anchor tasks with held-out users, and comparable challenge conditions. Fit monotone provider-specific map \(d_s=f_s(r)\) with common reference population adjusted for concept and learner ability, e.g. hierarchical regularized logistic/IRT outcome model, \(\operatorname{logit}P(Y=1)=\theta_{u,c}-b_p\); define normalized \(d=\sigma(b_p)\) with anchor mean ability zero, spread or uncertainty reported separately. A common reference anchored on multiple independently identified equivalent variants and cross-provider learners reduces scale ambiguity. Check measurement invariance, differential item functioning across sources, language context and target segments. Do not treat source/population popularity as solve probability. Provisional fit gates: ≥100 distinct learners and ≥500 eligible first exposures per source with ≥50 per used difficulty band, stable overlap anchors, uncertainty evaluated via clustered bootstrap and holdout. Mark reliable .70+ only if holdout calibration improves upon source-local baseline and coverage is sufficient; curated challenge review may separately meet test eligibility, but does not establish provider conversion. These sample sizes are planning minima, uncertainty determines sufficiency.

Difficulty variance affects T. Active time uses learner-reported or measured foreground solving activity plus optional explicit breaks, constrained by session elapsed server time; absent, zero, impossible or contaminated timing excluded. Never infer thinking time from elapsed time between submissions or import timestamps. Reference benchmark for a given concept challenge band, task category (new/test), and language/experience group if sufficient cohort: median active solving minutes among comparable correct independent attempts, pinned to benchmark version. Initial curated test time budgets 20–40 min (PRD) are planning estimates; a reviewed per-item reference can score timing with reliability .70 until calibrated, separated from empirical benchmarks. For ordinary practice without a reliable benchmark T=null. Require ≥30 distinct eligible learner observations per empirical cell (shrink to documented related cell with uncertainty or return null); exclude outliers/regime changes from benchmark training using predeclared criteria. Never penalize accommodated timing, interrupted sessions or external tooling restrictions.

\[
 T=\mathrm{clip}_{[0,1]}\left(\frac{2-t_{active}/t_{ref}}{1.25}\right).
\]

Example reference 30 min; correct independent solutions in 20, 30, 45, 60 min receive 1 (capped), .8, .4, 0. A 60-minute correct solve still earns correctness, transfer and efficiency evidence. Benchmark uncertainty scales q; calibrate time cap and possible removal if inequitable or nonpredictive. Unknown timing and differing judge CPU/memory constraints remain unknown. Test selection seeks aligned concept challenge targets rather than a universal rating threshold: curate target (foundational/standard/advanced by skill) and variation distance; choose items at standard target or calibrated d within target bucket, while beginner diagnostics can use easy items. Store target and challenge evidence at test start. Test difficulty qualification for Mastered requires standards-aligned reviewed assignment or reliable calibrated equivalent, irrespective of provider's label.

## 14. Mastery tests and transfer assessment

Mastery test is the Phase 2 fourth revision-like activity (FR-21 20–40 min). Use a catalog of authorized provider identities and reviewed mappings; link to external judge, relying on existing authorized acceptance or learner reporting. No proprietary question catalog or judge is required.

### 14.1 Candidate eligibility and ranking

- Candidate has accessible URL, active source identity, target leaf mapping ≥.80, known reviewed challenge and rubric, appropriate prerequisites and fit within study allocation.
- Exclude any known attempted, solved, studied, previously assigned/opened test or explicitly seen item, including private aliases and known family-equivalent near-clones. A planned unsolved library record is eligible only if no exposure is established and user confirms unfamiliarity. Exclude previously evaluated family variants with identical reasoning structure; use distinct families for Mastered gate. Same skill across meaningful structural variations is required.
- Distinguish `known_exposed`, `attested_unseen` and `unknown`. Assignment checks available local/source history. Start displays the candidate and records first exposure; immediately obtain the learner’s attestation about exposure before that display, before the timed attempt begins. Partial history means external exposure cannot be guaranteed. Mark novelty as attested, with evidence coverage, not absolute verification.
- Hide topic/pattern labels and solutions during attempt; no clues from recommendation explanation that reveal approach. Before attempt, explain assessment generally. If recognized after display, mark familiar, fail novelty gate, offer replacement without failure. Materially ambiguous mapping, missing challenge or unavailable source removes candidate. No eligible candidate → return explicit availability reason, suggest later item or regular practice through planner.
- Prefer reviewed candidate aligned to target difficulty, novel variation, diverse family and reasonable duration. Deterministic tie-break by stable IDs with optional logged seeded random assignment among equivalent candidates for experiments.

Initial selection lexicographic: hard eligibility, distance from target challenge (exact curated bucket preferred), underrepresented variant/family, time fit, least previously assigned, stable problem ID. No automatic hard prerequisite lock based on unknown skill; show preparation alternative or diagnostic. The future recommendation engine can rank eligible candidates via documented scoring but cannot override novelty and assistance checks.

### 14.2 Lifecycle and grading

```mermaid
stateDiagram-v2
  [*] --> assigned
  assigned --> open: display and record exposure
  assigned --> canceled: replace or expire
  open --> assisted: hint or reveal
  open --> familiar: reports prior exposure
  open --> completed: deliberate assessment submit
  assisted --> completed: submit with assistance
  open --> skipped: explicit skip
  assisted --> skipped
  open --> abandoned: expiration
  assisted --> abandoned
  open --> stale: candidate invalidation
  assisted --> stale
  completed --> [*]
  familiar --> [*]
  canceled --> [*]
  skipped --> [*]
  abandoned --> [*]
  stale --> [*]
```

Open/assisted statuses preserve monotonic flags (assistant usage, hint, editorial and reveal); checkpoint finalized before aid; assisted is operational open state. Completed is terminal even if independent attempt failed. A skip, abandoned, familiar or stale outcome cannot fabricate failure. Timeout default 24 hours from start (elapsed budget separate); explicit result can be submitted after estimated minutes, with timing eligibility checks. At most one open or assisted test per user and candidate family, and one active plan assignment per family/day. Reservation, exposure-on-display, start and completion use database uniqueness and checked versions. Start revalidates exposure before candidate display, records exposure, and requires the learner to attest unfamiliarity before independent assessment checkpoints are accepted. Exposure caused by display within the same reservation is excluded from its own prior-exposure check only. Historical imported evidence arriving mid-test invalidates novelty if it proves pre-start exposure or other eligibility change; late arrival after completion creates correction. Opening reveals problem URL and title, records exposure. Cancellation of an unseen reservation before any display permits re-selection. No simultaneous ordinary episode for same candidate; attach to same episode or reject conflicting start. Result includes generation/test config, mapping/difficulty snapshots, independent checkpoint, feedback, timing and final judge provenance.

Unseen rubric score \(U=.50C+.30A+.20V\), C= correctness/implementation, A= independent algorithm reasoning, V= transfer rationale. Each rated 0, .5 or 1: C correct accepted/credible self-asserted solution (1), viable incomplete (0.5), incorrect (0); A correct invariant/recurrence and conditions (1), partial (0.5), wrong (0); V explains changed constraint/representation and adaptation (1), recognizes relevant idea with incomplete adaptation (.5), does not identify adaptation (0). All three explicit for U; absent entries produce null. Use structured checklist with task-specific expected reasoning and learner-attested evidence; rubric sources are versioned. For advance independence, no hints/answer/collaboration before assessed outcome, and novelty condition satisfied. An initial failed independent checkpoint before help can record U≤.6 with rubric from that checkpoint and assistance outcome separate; a prior independent correct checkpoint must be finalized before receiving assistance to qualify as gate success. With no pre-help assessment, U null. I captures independent outcome (Section 7) from same checkpoint. E/T only if independently correct and available. Accepted result does not bypass reasoning rubric. For a novel ordinary solve, same U rubric and independent attestation required, with explicit variation comparison to a prior family or reviewed related concept. A first-ever concept experience without comparable prior family is new learning, I eligible but U unknown until transfer is meaningful.

Example in graph traversal: previously practiced BFS level ordering; unseen shortest-path with a transformed graph state requires adapting BFS state representation. C=1, A=1, V=.5 → U=.90. After successful independent submission and rubric, test contributes transfer evidence. If learner selects a valid alternative technique, reattribute to demonstrated concepts; target transfer remains unassessed if target was not required. Test candidate is not a forced implementation exercise of revealed tags.

A successful test may link an existing unsolved user problem or create one through normal library service and record solve fact. Within transaction, resulting eligible solved status initializes its own FSRS state if none, following baseline policy. Existing FSRS state is preserved; the source/original related item receives no FSRS grade or new due date. If failed, record attempted only when supported by assessment and library source policy. Planner completes test task on learner assessment submission with independent result separate from test completion.

## 15. Weak concepts, gaps and evidence insufficiency

| Signal | Illustrative initial predicate | Learner-facing interpretation |
|---|---|---|
| Unassessed | Section 8 fails | Need additional evidence; select diagnostic |
| Weak concept | Assessed M<60 with K≥50 | Demonstrated difficulty; propose targeted exercises |
| Emerging evidence | M<60, lower confidence or unassessed | Assess first; uncertainty visible |
| Recall gap | R<.60 with R mass≥.75, I≥.70 | Retention practice may help |
| Transfer gap | U<.70 with U mass≥.75, R≥.75 | Practice unfamiliar variations |
| Efficiency gap | E<.65 with E mass≥.75 and I≥.60 | Compare feasible approaches/complexity |
| Fluency signal | T<.60 with qualified T mass≥.75 and I≥.70 | Assess comparable timed practice as optional |
| Prerequisite gap | Required prerequisite weak and sufficiently confident | Assess foundational skill before or alongside dependent |
| Prerequisite unknown | Required prerequisite unassessed | Offer diagnostic; never infer weakness |
| Stale evidence | Last eligible practice/assessment >120 days, or refresh gate unmet | Reassess current skill |
| Contradictory | A_I or A_U>.30 and W≥1.5, or source dispute | Mixed performance or disputed evidence; explain context |
| Concentration | One family supplies >.50 of support or high score with D<4 | Broaden problem variants |

Thresholds are policy defaults and are measured later. Required prerequisite edges are traversed transitively with deduplication; show direct nearest identified gap, distinguish observed weakness from suspected prerequisite cause. A dependent failure alone gives no automatic negative score to prerequisite. Missing data, mapping pending and source partial coverage have distinct explanation codes. Weakness queries accept learner goal subset, reviewed taxonomy and freshest projection. A priority estimate for recommendations may use \(gap=(1-M/100)K/100\) for assessed weak concepts, supplemented by separate diagnostic priority \(1-K/100\) for relevant unassessed/stale concepts. Do not compare these as calibrated risks; recommendation engine combines them with novelty, coverage, goals and retention workload.

## 16. Hierarchy aggregation and duplicate prevention

Only canonical assessable leaves accumulate evidence. Parent nodes use fixed versioned leaf curriculum weights (equal by default; goal-specific view has separate declared weights). A leaf appears once in its canonical subtree; related link and prerequisite traversal do not create aggregation membership. For parent g, descendant leaf set L, positive weights \(z_c\) normalized to sum 1, assessed subset A, then

\[
 \mathrm{coverage}_g=\sum_{c\in A}z_c,\qquad
 M_g=\frac{\sum_{c\in A}z_c M_c}{\mathrm{coverage}_g},\qquad
 K_g=\sum_{c\in L}z_c K_c.
\]

Return null aggregate score if coverage<.60 or A empty; expose assessed-only partial estimate separately. Parent mastery classification uses same score bins when available, with Mastered only if coverage=1, all required leaves satisfy Mastered, and aggregate confidence≥75. Otherwise cap at Advanced, provide leaf coverage and exceptions. Show leaf mix and gaps rather than assuming parent-level score implies every child. Parent K represents curriculum support coverage and is not derived from artificially summed child episode counts. Parent explanation includes distinct episode/family counts via set union from leaf IDs.

Example Arrays subtree with four equally weighted leaves: prefix sum 90, fixed window 80, variable window 60, two pointers unassessed. Coverage .75; M=(90+80+60)/3=76.7 (Proficient), with one unassessed. A second view "common interview patterns" may refer to the same leaves; rollup for total concepts mastered counts canonical leaf IDs once.

Dedup layers: (1) source observation keys, (2) canonical root/alias resolution, (3) session/episode and submission correlation, (4) one concept/component per episode and unique leaf budget, (5) family mass cap, (6) union at hierarchy rollups. Cross-platform identities remain unchanged. Known duplicate families are grouped for evidence/assessment with explicit family mapping. Unknown clones may cause overestimation; monitor disputes, allow reviewed family corrections and replay. A multi-concept accepted test with mapping .6/.4 and q=1, m=.9, r=h=1 yields total raw mass .54+.36=.90 across leaves for any channel. I and U on same event feed two score components, while support per leaf takes maximum per episode across channels, limiting inflated confidence.

## 17. FSRS integration

The existing Retention Engine is authoritative for problem eligibility, grade validation, due times, target retention, FSRS R/S/D estimates, schedule changes and immutable review histories. Mastery consumes committed `review_events` with source references and snapshots. R in this document is the weighted recall component; FSRS retrievability is a separate estimated probability. Retention grades follow the existing rubric and schemas (again/hard/good/easy; quick/deep/full); no concept interpretation changes a grade. Unknown independent observation stays nullable, assistance monotonic. A skip, stale grade, estimated card, schedule change or preference update produces no scored recall evidence. Retention timing and mode evidence are reused with explicit coverage.

```mermaid
sequenceDiagram
    participant U as Learner
    participant R as Revision service
    participant DB as PostgreSQL
    participant W as Mastery worker
    participant P as Progress
    U->>R: Complete FSRS review with grade
    R->>DB: Commit review + state + due occurrence + phase2 inbox
    R-->>U: Existing review result
    W->>DB: Claim evidence refresh for tenant
    W->>DB: Append mapped evidence, recompute affected leaves
    W->>DB: Commit projections and watermark
    P->>DB: Read FSRS and mastery independently
```

Event-based fan-out is durable, retries idempotent, projections eventually consistent with exposed lag. Existing grade transaction is not dependent on mastery scorer success; Phase 2 captures small bounded inbox/outbox row atomically with the source write. A fallback incremental reconciliation scans committed review IDs and versions by ingestion watermark to repair incomplete historical backfills. Mastery never writes revision memory state or schedule configurations. Future concept-level scheduling would require separate card model and validation; remains optional Phase 3+ design.

## 18. Integration with product modules

| Interface owner | Integration |
|---|---|
| Library / notebook | Resolve live root and provider identity, approach metadata and coverage; log learner assessment separate from status. Mapping corrections are versioned; never expose private code or notes across tenants. |
| Integrations | Committed import/rejudge/merge facts feed idempotent projection; native difficulty and source semantics preserved. All provider rate limits/terms and authorized/manual access remain governed by baseline. |
| Practice and test | Novelty policy, rubric, one episode, candidate link, independent assessment. Accepted solution uses normal library transition atomically with result/inbox. |
| Recommendations | Read deterministic skill state, gaps, confidence, goals and candidate constraints; provide calibrated challenge and family exclusions; return reasons. |
| Planner | Preserve retention-first budget and existing due work. Allocate Phase 2 free budget to targeted diagnostics, weak-skill practice and unseen tests; typical 20–40 min test fits budget. Explain allocation, support overrides, defer/carry pending tasks without duplicate assessment exposure. |
| Dashboard/progress | Read materialized score, uncertainty, heatmap, history, weekly evidence changes and complete/partial source coverage. |
| Mistake journal/interview countdown | Consume reasoned gap signals and recurring learner-reported reasoning/implementation errors; deadline goal views prioritize relevant leaf set. |

Existing `plan_items` require `scheduled_state_version`, revision event and mode enums and same-problem FKs. A test cannot be represented as a legacy revision row. Phase 2 introduce sibling `practice_plan_items` linked to `daily_plans`, with separate kind `practice|mastery_test|diagnostic`, nullable canonical candidate, assignable family/target and independent result linkage. Preserve existing row structure and completion semantics. Introduce Phase 2 plan representation containing discriminated mixed items, a single order service that locks daily plan when changing positions, and new unified ordering link/relation (Section 20). Carry-forward copies unfinished tasks according to novelty eligibility; an exposed mastery item is reclassified to familiar practice or replaced with an unseen candidate, with original terminal outcome preserved. A completed assessment counts in mastery metrics independent of FSRS review occurrence. Revisit budget allocation in recommendation/planner design using explicit interfaces. No mandatory AI component.

## 19. Persistence, history, reproducibility and security

Append-only evidence ledger plus materialized per-user states and immutable historical snapshots. Inputs: normalized outcome, stable source refs, actual raw facts permitted to retain, mapping/family assignment revision, difficulty benchmark, rubric, taxonomy and policy versions. Store correction or invalidation revisions referencing predecessor; enforce linear effective chain per observation key (unique predecessor, version check). Evidence source rows use same-owner refs and stable source key. Corrections for learner feedback, mapping, dedup families, submission verdict and identity merge generate new revisions. Projections do not overwrite history.

**Reproducibility:** each snapshot references config hash, taxonomy release, immutable mapping version and evidence high-water mark (user-local committed ledger sequence), as-of time, input digest, code version and per-leaf contributing evidence IDs/weights or reproducible manifest range. Distinguish occurrence cutoff and knowledge-observation cutoff. Active evidence revision chosen by sequence≤watermark; exclusion/alias/family resolution also pinned to versions or ledger decisions at watermark. An as-known-then replay reconstructs original raw result, threshold reasons and historical level; corrected replays create new snapshots explicitly linked to old. Store canonical config JSON with all constants, thresholds, family cap and eligibility policy, code/build version and numerical rounding convention. Code migration/data replay comparison is auditable. Version rollout creates shadow snapshots before publishing config, with atomic per-user projection generation switch. Historical charts annotate score model version; do not splice incompatible levels as continuous improvement.

Daily snapshots only for assessed/observed concepts with changed state/support or daily cadence for active learners; snapshot retention account lifetime (proposed compact payloads, no duplication of notes/code). UTC as_of/evidence time; reporting chart days use user IANA timezone. Export includes private mapping overrides, practice/test events, provenance, mastery configs and snapshots under successor versioned export document. Account deletion cascades tenant records, including inbox/outbox, manifests and jobs, and purges user-specific artifact and backup access per approved data ownership design. Shared authorized taxonomy and anonymous aggregate metrics with appropriate consent/retention can remain. Separate consent for any future AI use or benchmark research private data. No raw private content in operational logs or shared mapping records.

PostgreSQL authoritative. RLS FORCE for user-scoped rows, transaction-local `dsa.user_id`, same-owner composite FKs, API/worker privileges limited to required operations, insert-only audit records, no user context fails closed. Dedicated isolated dispatcher sees only job routing fields, as in migration 005; tenant-scoped workers perform scoring. Public catalog writes via restricted reviewed release/admin process, not learner API. Preserve baseline deletion/identity role semantics. Protected HTTP responses no-store, CSRF/origin validation, safe text rendering, UUIDs and idempotency. Metrics/exports never expose other learners' evidence.

## 20. Phase 2 database extensions, API contracts and backend interfaces

All definitions here are logical proposals for additive migrations after `005_security`. Generate reviewed Alembic migrations and updated OpenAPI only during Phase 2 implementation. Existing resources and enum constraints are authoritative for MVP. Use schema `dsa`, UUID PKs, timestamptz, snake_case, version bigint, numeric constraints, bounded validated JSON and same-owner deferred foreign keys. Shared immutable release/config rows have no tenant data.

### 20.1 Relational model

```mermaid
erDiagram
  TAXONOMY_RELEASE ||--o{ CONCEPT_REVISION : defines
  CONCEPT ||--o{ CONCEPT_REVISION : identifies
  TAXONOMY_RELEASE ||--o{ CONCEPT_PREREQUISITE : defines
  PROBLEM_IDENTITY ||--o{ MAPPING_REVISION : maps
  MAPPING_REVISION ||--o{ MAPPING_LEAF : assigns
  CONCEPT ||--o{ MAPPING_LEAF : relates
  USER ||--o{ PRACTICE_EPISODE : attempts
  USER ||--o{ MASTERY_TEST : takes
  PRACTICE_EPISODE ||--o{ MASTERY_EVIDENCE : produces
  MASTERY_EVIDENCE ||--o{ MASTERY_EVIDENCE_VALUE : attributes
  MASTERY_CONFIG ||--o{ MASTERY_SNAPSHOT : versions
  CONCEPT ||--o{ CONCEPT_MASTERY_STATE : mastered
  USER ||--o{ CONCEPT_MASTERY_STATE : owns
  CONCEPT_MASTERY_STATE ||--o{ MASTERY_SNAPSHOT : history
  DAILY_PLAN ||--o{ PRACTICE_PLAN_ITEM : allocates
```

| Shared table | Key columns and invariants |
|---|---|
| concepts | id, slug unique, created_at; stable identity |
| taxonomy_releases | id, version unique, manifest_hash, published_at; immutable |
| concept_revisions | taxonomy_release_id, concept_id, parent_concept_id?, kind, label, description, objectives, rubric_ref, status, aggregation_weight, is_assessable; PK(release,concept), composite parent FK same release, positive leaf weight, acyclic one-parent tree; parent leaves prohibited |
| concept_prerequisites | release_id, prerequisite_id, dependent_id, type, strength, rationale; UQ pair/type, same release FKs, no self/cycle for required |
| problem_families, family_memberships | family IDs, revision ID, problem_id, relation/variation distance and rationale; one effective family per catalog revision, immutable version membership, no library merge |
| problem_mapping_revisions | id, revision version, problem_id, taxonomy_release_id, family_version_id, approach_key, label, evidence_kind, rationale, source metadata, supersedes_id?, difficulty_ref?, published_at; versioned one current per problem/approach |
| problem_mapping_leaves | mapping_revision_id, concept_id, taxonomy_release_id, allocation numeric, confidence numeric, role; PK(mapping,concept); FK to assessable leaf in taxonomy; transactional sum=1 for scored leaf allocations, zero allowed for incidental |
| mastery_difficulty_configs | id, provider_scale, version, transform/benchmark parameters, calibration coverage/error, provenance, config_hash; immutable |
| mastery_difficulty_estimates | id, problem_id, config_id, native scale/value snapshot, d nullable, confidence, interval, challenge class, review rationale and version; immutable per input/version |
| mastery_configs | id, algorithm_version, rubric_version, taxonomy_release_id, difficulty_config_refs, family release ref, numeric policy JSONB, code_version, config_hash unique, created_at; immutable canonical configuration |

| Tenant table | Key columns and invariants |
|---|---|
| learner_mapping_revisions | id,user_id,user_problem_id, optional approach_id, mapping version, taxonomy release, source/confidence/rationale, family attribution, supersedes_id, created_at; composite FKs user+problem+approach; private mapping leaves separate normalized table using same allocation checks |
| practice_episodes | id,user_id,user_problem_id, problem/family snapshots, kind ordinary/test/diagnostic/review_link, started_at?, ended_at?, status open/completed/skipped/abandoned/stale, independence, novelty, active_seconds?, flags, version; unique terminal logical episode key; 24h coalescing enforced by service under family/owner lock; no more than one active assessment per candidate family |
| practice_checkpoints | id,user_id,episode_id, kind pre_help/final, recorded_at, rubric_version, reasoning and normalized outcomes, help flags, source_ref; UQ(episode,kind); immutable, pre-help cannot be written after aid |
| practice_assistance_events | id,user_id,episode_id, kind, observed_at, idempotency ref; immutable |
| mastery_tests | id,user_id,episode_id?, problem_id, user_problem_id?, target_concept_id, config_id, mapping_revision_id, difficulty_estimate_id?, family_version, target challenge/variant rubric snapshot, status (14.2), assigned_at, displayed_at?, started_at?, ended_at?, expires_at, novelty attestation, flags, plan_item_id?, version; open states lock and enforce exposure rules |
| mastery_test_results | id,user_id,test_id,episode_id, checkpoint_id?, result facts, rubric values, outcome_class, source verification, completed_at, input digest; UQ(test_id), immutable |
| learner_problem_exposures | id,user_id,problem identity or provisional root, family/version, episode_id?, origin/source id, exposure_type, occurred_at?, observed_at, known flag; unique normalized event key; immutable |
| mastery_evidence | id,user_id,ledger_seq bigint, observation_key, revision, supersedes_id?, event_kind, episode_id?, user_problem_id?, source_record_id?, submission_id?, review_event_id?, test_result_id?, checkpoint_id?, event_at nullable, time_precision, recorded_at, state active/retracted, source and rubric/mapping/family/difficulty/config snapshots, raw allowed observations, reason; UQ(user_id,seq), UQ(user_id,key,revision), unique successor and same-owner refs; event-kind conditional source checks; source history retained |
| mastery_evidence_values | user_id,evidence_id,concept_id,component enum I/R/U/E/T, result nullable numeric [0,1], attribution/confidence/q/h, reason, difficulty/time/rubric refs; PK(evidence,concept,component); same-owner FK, mapping constraints incl mass per channel; nullable reason mandatory if result unknown |
| mastery_ledger_cursors | user_id PK, latest committed seq, next_projection_seq, generation, dirty timestamp, version; lock on append, monotonic committed sequence; rollback consumes no visible sequence |
| mastery_inbox | id,user_id,source_kind,source_id,source_version,logical_key, recorded_at, state pending/processed, job_id?, safe_error_code; UQ(user_id,logical_key), minimal immutable source pointer and mutable processing status |
| concept_mastery_states | user_id,concept_id,config_id, generation,score nullable,estimate nullable,confidence,level,coverage,support,family_count,components typed JSONB,reason_codes,exposure_summary,evaluated_at,ledger_seq,last_evidence_at?,version; PK(user_id,concept_id,generation); checks score null iff not_yet_assessed, finite bounded decimals |
| mastery_snapshots | id,user_id,concept_id,config_id,generation,as_of,ledger_seq,input_digest,manifest_ref or canonical replay metadata, state payload, kind ordinary/replay/migration, superseded_snapshot_id?, created_at; UQ(user_id,concept_id,config_id,as_of,ledger_seq,kind), immutable, same-owner lineage |
| practice_plan_items | id,user_id,plan_id,user_problem_id?,candidate_problem_id?,target_concept_id?,family_ref?,kind,status,estimate_seconds,reason,manual_override,carried_from_id?,episode_id?,test_id?,result_id?,version; same-owner relationships; completed iff valid result exists; no completed FSRS event field |
| phase2_plan_order | user_id,plan_id,position,revision_plan_item_id? or practice_plan_item_id?, exactly one nonnull, UQ(plan_id,position) deferred, unique child keys, same owner and plan FKs; ordering remains coherent under daily plan lock and existing revision-only positions for legacy projection |

For a public vs private mapping source, use explicit mutually exclusive FK columns plus release/approach snapshots in evidence; do not use unverifiable polymorphic ID as sole provenance. For provisional records with no canonical identity, use private same-owner mapping and exposure references; resolve identity alias in active projection and retain original IDs. Exposure entries for shared catalog candidates may be inserted before user library record exists, with canonical identity FK; when both IDs exist verify correspondence. Ensure candidate/test/episode/result same owner, same problem and family, pinned at start; conflict detected under lock. Corrected state must reference active valid ledger cut.

**Indexes and constraints**: owner+concept+generation, owner+concept+as_of DESC/id, owner+ledger_seq, owner+problem and event_at, owner+family+episode and exposure, owner+test status+expires, pending inbox by recorded_at, source lookup UQ, mapping by problem+publication and concept+confidence, prerequisite by dependent. Family cap/read use indexes and stable ID order; no full-catalog per-review traversal. Numeric checks 0≤x,a,m,q≤1, positive bounded h (v1 .8–1.2), 0≤score/confidence≤100, nullable timestamps consistent with statuses, ended≥started and user-provided date precision explicit. A trigger/service constraint validates mapping sum and acyclic release before publication. For snapshots that represent virtual parent rollups persist independent derived row only if desired; source of truth unique leaf states. Replay checks versioned rounding and gate reasons.

Jobs: existing `jobs.kind` permits sync/bulk_import/export/account_delete. Future migration extends check and corresponding API enum for `mastery_refresh` / `mastery_backfill` and exports successor format. Use HLD durable job lease, claim, retry, cancellation, dedup logical key and per-tenant serial projection guard. Capture inbox in domain transaction, coalesce refresh per tenant, skip canceled/deleting account, retries no duplicate evidence; complete only after projection and sequence commit. Process bounded batch of pending inbox rows, normalize and append ledger with unique source revisions, capture consistent watermark then compute outside source locks; publish if generation still current and watermark monotonic; if newer inbox work remains mark pending and enqueue follow-up. Daily recency refresh uses same guard and cutoff rather than fabricating observations. Worker lease fencing prevents stale writes; refresh may calculate from snapshot then validate input versions/lease under lock. Lock order: source transaction uses approved library/revision/existing job locks then inserts inbox only; mastery worker owns tenant guard, reads immutable facts and later locks ledger cursor/state, avoids holding mastery locks while acquiring source write locks. Test completion invokes existing library/retention initialization in original lock order and then writes independent result/inbox atomically. No cross-tenant jobs read private content.

Catalog re-mapping/recalibration triggers bounded fan-out, active generation flagged dirty; old snapshots remain accessible. Scale under approved beta envelope (1,000 registered, 200 DAU, 50 concurrent, 500k problem records, 6k review events/day). Initially add Phase 2 workload assumptions 2,000 practice/test assessments/day and 3 mapped leaves per event for load testing, with burst imports, projection batches and replay. Test p95<500ms for ordinary dashboard/mastery reads and existing revision API target; provisional projection freshness p95 ≤60 sec during steady workload, backfill progress separately and ≤24h for scheduled aging cutoff. If backlog exceeds service target mark stale, degrade to prior projection/availability reasons. Respect RPO≤1 hour/RTO≤4 hours and availability 99.5% from HLD.

### 20.2 Future API contracts

Common conventions per DATABASE_API_DESIGN: relative to /api/v1, JSON UTF-8, UUID, timestamps UTC, null for unknown, cursor list `{items,next_cursor}`, limit 1–100/default 50, opaque caller/filter/sort binding, protected no-store, strong ETags/version for mutable PATCH/DELETE; Idempotency-Key for triggering/creating terminal actions; exact retry equivalence across terminal records, 409 for conflicting reuse. Session completion uses base version and terminal equivalence, stale 409; PATCH stale 412, missing required precondition 428, malformed 400, not found/other tenant 404, 422 business validation and 429/503 Retry-After. Browser CSRF and origin validation. Errors use existing problem+json shape.

| Method and route | Contract |
|---|---|
| GET /concepts | Paged release list, filters parent/type/assessable; Concept fields id, slug, label, kind, parent_id, assessable, taxonomy_version, description; prerequisite summaries |
| GET /concepts/{id} | Concept and learning objectives, prerequisites, related links, variants, definition/version |
| GET /mastery/concepts | Paged owned view filtered by level, confidence range, goal, parent, weakness, coverage; stable sort |
| GET /mastery/concepts/{id} | MasteryState with explanation and version; virtual unassessed state for known concept with no observations |
| GET /mastery/concepts/{id}/history | Paged immutable snapshots with model version, evaluation date and cutoff, optional version filter |
| GET /mastery/concepts/{id}/evidence | Paged attributable evidence summary, component results, origin, reliability, included/excluded reasons, IDs; safe content |
| GET /mastery/gaps | Paged Gap records with reason codes, target/prerequisite IDs, support, freshness, diagnostic/practice action class |
| GET /problems/{id}/concept-mappings | Effective public/private mappings, alternatives, confidence, family/version and provenance |
| POST /problems/{id}/concept-mapping-corrections | 201 private versioned mapping correction, If-Match for replaced revision, evidence refresh status; shared catalog unchanged |
| POST /practice-episodes | 201 ordinary assessment episode, candidate/user problem, novelty attestation, plan item? |
| GET /practice-episodes/{id} | Episode, assistance, safe prompt, status, version, terminal result and freshness |
| POST /practice-episodes/{id}/checkpoint | 201 immutable pre-help assessment, rubric values, outcome/evidence refs; must be before aid |
| POST /practice-episodes/{id}/assistance | 200 acknowledged action, monotonic flags; reveal after commit if authorized |
| POST /practice-episodes/{id}/complete | 200 finalized result, correctness, approach/assistance/timing/novelty/rubric; library effect and projection status |
| POST /practice-episodes/{id}/skip | 200 terminal skip, reason? and optional active seconds |
| POST /mastery-tests | 201 assigned test or 409 NO_ELIGIBLE_CANDIDATE with safe reasons; target concept, time budget, goal?; server selects candidate, safe display only when start |
| GET /mastery-tests/{id} | Test representation, lifecycle, version and result; hidden rubric expectations until completed |
| POST /mastery-tests/{id}/start | 200 start with candidate display/URL, first-exposure timestamp and version; prior familiarity can be reported immediately |
| POST /mastery-tests/{id}/novelty | 200 record attestation regarding exposure before assignment display, 422 contradictory/late observation; familiar ends assessment and offers replacement; unknown allows ordinary practice |
| POST /mastery-tests/{id}/assistance | 200 persist flags/checkpoint constraint, safe associated episode |
| POST /mastery-tests/{id}/complete | 200 immutable test result, linked episode/library IDs, projection status |
| POST /mastery-tests/{id}/skip | 200 skipped/canceled/familiar with explicit reason |
| GET /mastery-tests | Paged test history, state/outcome filters |
| POST /mastery/evidence/{id}/corrections | 201 append user feedback amendment with reason and version; authority checked; provider facts can be disputed, official verdict not overwritten |
| POST /mastery/rebuild | 202 authorized own-state refresh job, idempotent/rate-limited; current active config only; admin replay separate |
| GET /mastery/summary | Bounded counts, goal coverage, level distribution, pending mappings, recent trends, evidence coverage and refresh status |
| GET /plans/{date}/activities | Phase 2 mixed plan DTO with revision/practice/test discrimination, daily budget and ordered tasks |
| PATCH /plans/{date}/activities | Checked unified ordering and allowed state/manual overrides, strong If-Match daily plan version |

Legacy /plans/{date}, /reviews/*, /dashboard, /progress/reviews semantics unchanged; Phase 2 client composes mastery summary and activities. Add Phase 2 weekly-report/goal-consumer DTOs, successor export format and job enums with explicit contract revision, and version negotiate for new mixed activity response. Existing MVP plans route must produce a consistent revision-only representation and continue to preserve existing user changes; Phase 2 mixed plan order updated atomically on legacy changes while revision-only projection can be reindexed without modifying in-flight session identity or completion links.

Example assessed leaf response (all numeric policy values illustrative):

```json
{
  "concept_id": "8beebcaa-7ddb-40bf-a60b-5db72bfb1327",
  "taxonomy_version": "dsa.v1",
  "model_version": "mastery.v1",
  "score": 80.5,
  "provisional_estimate": null,
  "level": "advanced",
  "confidence": 90.0,
  "coverage": 1.0,
  "effective_support": 4.8,
  "distinct_families": 4,
  "components": {
    "independent_solving": {"value": 0.8, "mass": 4.8, "available": true},
    "recall_accuracy": {"value": 0.9, "mass": 3.2, "available": true},
    "unseen_performance": {"value": 0.7, "mass": 2.1, "available": true},
    "efficiency": {"value": 0.9, "mass": 2.4, "available": true},
    "difficulty_adjusted_time": {"value": 0.75, "mass": 1.9, "available": true}
  },
  "reason_codes": ["TRANSFER_PRACTICE_NEEDED"],
  "transfer_gate": {"eligible_successes": 1, "required": 2, "met": false},
  "last_evidence_at": "2026-12-24T09:00:00Z",
  "evaluated_at": "2026-12-24T09:01:00Z",
  "ledger_seq": 42,
  "refresh_status": "current",
  "version": 7
}
```

MasteryState required common properties as shown with nullable score/estimate/component value/latest evidence; aggregate adds assessed leaf count/total and curriculum coverage; component mass null for empty aggregate when no direct interpretation. Confidence 0–100, coverage [0,1], level enum not_yet_assessed/beginner/developing/proficient/advanced/mastered. Refresh `current|pending|stale|failed`, with evaluated watermark and latest known source change (pending age if available). Reason codes stable, UI localizes presentation. Never reveal correct solution or target mapping in test prompt.

Example test completion request after learner chooses candidate/start and records an independent checkpoint:

```json
{
  "base_version": 3,
  "outcome": "correct",
  "independence": "independent",
  "novelty": "new",
  "approach_key": "bfs-state-expansion",
  "submission_id": null,
  "verification": "user_asserted",
  "rubric": {"correctness": 1, "reasoning": 1, "variation": 0.5},
  "active_seconds": 1620,
  "complexity": {"time": "O(V+E)", "space": "O(V)"},
  "feedback": "Each state has unit-cost transitions; queue level equals distance."
}
```

Test completion response fields: test_id, episode_id, status, result_id, outcome, independence, novelty, correctness/rubric, source verification, component outcomes (nullable), credited concept IDs with mapping source and allocation, active_seconds, completed_at, user_problem_id, revision_initialized:boolean, mastery_refresh_status, version. User assertion is not accepted as source-confirmed. Server validates flags, exposure snapshot, versions, mapping/approach, score rubric, nullable timing and submission ownership. A linked submission can confirm acceptance based on actual stored facts, regardless of client requested verification. Result may be completed assisted or familiar checkpoint; test status familiar is reserved for recognized prior exposure before finishing and replacement offered. If novelty becomes invalid after completion, append correction while original response remains reproducible. If provider unavailable, self-reported completion allowed with correct lower q, no fabricated verified verdict. Idempotent retries return original result using terminal uniqueness beyond temporary idempotency-record expiration. Valid skipped/familiar/abandoned test leaves no scored failure automatically.

### 20.3 Application interfaces (Python signatures)

```python
@dataclass(frozen=True)
class EvidenceSourceRef:
    user_id: UUID
    source_kind: str
    source_id: UUID
    source_version: int

@dataclass(frozen=True)
class ScoreContext:
    user_id: UUID
    config_id: UUID
    generation: int
    as_of: datetime
    ledger_seq: int

class ConceptCatalog(Protocol):
    def get_release(self, release_id: UUID) -> TaxonomyRelease: ...
    def get_leaf(self, concept_id: UUID, release_id: UUID) -> Concept: ...
    def required_prerequisites(self, concept_id: UUID,
                               release_id: UUID) -> tuple[UUID, ...]: ...

class ProblemConceptMapper(Protocol):
    def resolve(self, user_id: UUID, problem_ref: ProblemRef,
                demonstrated_approach: ApproachRef | None,
                config_id: UUID) -> MappingResolution: ...

class MasteryEvidenceService(Protocol):
    def record_source_change(self, tx: Transaction,
                             source: EvidenceSourceRef) -> None: ...
    def ingest(self, source: EvidenceSourceRef,
               config_id: UUID) -> EvidenceAppendResult: ...
    def correct(self, user_id: UUID, evidence_id: UUID,
                amendment: EvidenceAmendment, expected_version: int
                ) -> EvidenceAppendResult: ...

class MasteryScorer(Protocol):
    def score(self, context: ScoreContext,
              observations: Sequence[AttributedEvidence]
              ) -> tuple[LeafMasteryState, ...]: ...

class DifficultyService(Protocol):
    def estimate(self, problem_ref: ProblemRef,
                 config_id: UUID) -> DifficultyEstimate: ...

class MasteryTestService(Protocol):
    def assign(self, user_id: UUID, spec: TestRequest,
               idempotency_key: str) -> TestAssignment: ...
    def start(self, user_id: UUID, test_id: UUID,
              command: TestStartCommand) -> TestSession: ...
    def attest_novelty(self, user_id: UUID, test_id: UUID,
                       command: NoveltyAttestation) -> TestSession: ...
    def complete(self, user_id: UUID, test_id: UUID,
                 command: TestCompletionCommand,
                 idempotency_key: str) -> TestResult: ...

class MasteryQueryService(Protocol):
    def get_state(self, user_id: UUID,
                  concept_id: UUID) -> MasteryState: ...
    def list_gaps(self, user_id: UUID,
                  goal: GoalScope) -> Sequence[GapSignal]: ...
    def candidate_constraints(self, user_id: UUID,
                              concept_id: UUID) -> CandidateConstraints: ...
```

DTOs immutable, strongly typed enums; `AttributedEvidence` includes leaf, component, episode/family, mapping and rubric revisions, pre-help observations, data quality, difficulty, outcome, time and source ref. `MappingResolution` status resolved/ambiguous/unmapped/disputed plus weighted leaf associations and pending reason. `CandidateConstraints` includes target challenge, required/unknown prerequisite IDs, excluded known exposed problem/family IDs (query predicate or cursor for large histories), acceptable duration, novelty and minimum mapping quality. Planner/recommender use owned-app service boundary; tests, projection and catalog own writing. Each application service uses existing source repository contracts and unit of work, not direct mutations of another module's state.

## 21. Visualization, progress and explainability

Dashboard concept matrix or expandable hierarchical tree with level badge, integer/decimal score, confidence, coverage and last evidence. Heatmap combines accessible text/icon and color; gray/dashed unassessed, low evidence with explicit text and separate color from weak. Include filters by goal, topic, level, confidence and source coverage. Compact mobile cards show top relevant gaps, recent transfer evidence, next action, and freshness timestamps. Support keyboard, semantic headings, accessible chart tables and screen-reader summaries. Use existing responsive PWA and no-store private content.

Concept detail shows components as five bars with available mass and weight, missing components labeled "No evidence yet"; observed versus inferred exposure count, diversity, independent/assisted breakdown, evidence quality, recent assessment and explanation linking specific records. Trend chart uses date, score/coverage and confidence, unassessed dates marked gaps; model version annotation and replay/correction markers. Parent coverage fraction shown explicitly. Separate FSRS due backlog and estimated recall probability from mastery. No claim that 90 mastery means 90% chance to solve unknown problems.

Example feedback: "Sliding window — Advanced 80.5, high evidence confidence. You independently solved four variations and recalled the approach well. Unfamiliar variants remain less reliable; try a new variable-window problem without hints." Before test start use neutral "Practice assessment — 30 min" with no target technique provided in hidden-target mode. After result include rubric feedback and evidence changes. When assisted, acknowledge learning and give next independent opportunity. When unassessed, display meaningful counts and attainable diagnostic action. Explicit correction route and pending refresh state preserve trust. Weekly summary includes counts of newly assessed and newly Mastered unique leaves with valid dates/version, confidence changes and transfer success; avoid conflating score changes on version migration with improvement.

## 22. Metrics, calibration and effectiveness

Primary MVP success metric remains independent recall success rate from PRD Section 9. Phase 2 primary long-term outcome is independent correct solves on previously unseen related problems divided by attempted transfer tests. Count eligible deliberately attempted novel tests, including attempted failures, assistance and incomplete started tests where deliberate attempt known, show separate adjudicated/unknown/skip/abandon counts and report sensitivity to missing outcomes. Numerator requires independent correct completed result with credible outcome and attested novelty; report verified-acceptance subset separately. Use immutable episode-level dedup, learner-local week grouping per baseline, report coverage, denominator, difficulty/variant and source stratification. Also track stricter reasoning/transfer rubric success rate.

| Metric | Definition and purpose |
|---|---|
| Transfer performance | Independent correct unfamiliar tests / attempted novel tests; baseline then improvement with 95% interval, source verification and missingness |
| Transfer by starting level | Held-out later tests grouped by prediction-time level and challenge; assess ordinal discrimination |
| Predictive calibration | Fit optional prediction mapping from score/coverage/difficulty to probability on training cohort, report Brier, log loss and reliability curves on test cohort; score itself is index |
| Discrimination | ROC AUC/PR AUC and rank correlation with independent outcomes, with intervals and sample counts |
| High-confidence reliability | Error/variance by confidence and coverage bands; compare high vs low support |
| False mastery | Mastered at prediction time followed by independent failure on relevant appropriate novel challenge; track conditional risk and multiple test retest |
| Mapping accuracy | Human agreement on concept/approach assignments, weighted precision/recall, family duplicate precision; stratified provider and pattern |
| Opportunity coverage | Assessed leaves / goal-relevant active leaves; evidence missingness and unknown mapping/novelty distributions |
| Assessment burden | Active minutes, completion rate, abandonment, user-reported effort and perceived feedback relevance |
| Mastery efficiency | Newly qualifying Mastered unique goal leaves sustained on later validation / active learning hours; also assess initial evidence and retest delay |
| Stability | Score volatility from duplicates/aging/replays, transition frequency and correction events |
| Fairness | Conditional error/coverage/time impact by source, language, experience/goal, accessibility settings where voluntarily available and sample adequate |
| Operations | Projection latency, backlog, retries, dedup/conflict rate, missing source events, mapping workload, dashboard p95 and replay match rate |

Calibration pipeline: consented measurement, versioned outcome schema, predeclared train/validation/test splits by learner and chronology, separate held-out problem families/anchors and future time windows. No same learner/family leakage into held-out assessment fitting; if evaluating personalization on seen learners, use strictly earlier history and label protocol. Cold-start test with previously unseen learners separately. Avoid using resulting test evidence to predict its own outcome: freeze score snapshot before assignment and compare with subsequent independent outcome. Benchmark raw solve counts, recall-only, unweighted and approved weights; PFA/BKT and IRT where attributable observations support meaningful fit. Use stratified bootstrap clustered by learner and family, intervals and subgroup counts; selection/censoring bias documented; invite randomized comparable candidate sets where appropriate, use abstention sensitivity and missingness models. Compare weighted alternatives in Section 7. Calibrated thresholds require stable sample size and purpose-specific precision (e.g. target false-mastery upper confidence bound agreed after beta baseline, provisional ≤15% as directional product hypothesis). Avoid presenting this as guaranteed before measurement.

Effectiveness trial: consented Phase 2 beta, compare retention-only planning plus ordinary practice with mastery-guided diagnostic/practice allocation at similar budgets, randomized when feasible; measure baseline and four-week later common anchor/unseen test sets and follow-up retention after 2–4 weeks. Stratify initial experience and difficulty, monitor attrition and time cost. Estimate incremental transfer improvement with interval and report no effect if uncertain. Continue measuring MVP recall and workload targets so gains do not sacrifice existing retention objectives. No causal claims from observational correlation alone. Evaluate learner correction rates and feedback helpfulness. Adopt score policy updates after transparent research/validation review, shadow replay comparison, config version publication and monitoring.

## 23. Testing, simulations, edge cases and implementation sequence

### 23.1 Unit and golden vectors

| Case | Expected assertion |
|---|---|
| Known vector (.8,.9,.7,.9,.75) | 80.5; coverage 1; if B4.8 D4, K90; Advanced |
| T null, same remaining | 81.111...; coverage .90; K88 given same support |
| Recall only with many grades | Not Yet Assessed, null score, R visible |
| No evidence | All components null, support 0, confidence 0, unassessed |
| Threshold exact 39.999,40,60,80,90 | Full precision classification; 90 without transfer gates Advanced |
| Two recall observations example | W1.0125 and R.9, then Again W1.6875 and R.54 |
| Duplicate source/session/submission | Same effective evidence IDs and state, immutable original outcome |
| 100 repeats one family | Component and confidence family mass ≤1.5; inadequate diversity |
| Mapping .6/.4 conf .9 | Allocated masses .54/.36 at unit q/r/h; total ≤1, support not doubled across channels |
| Unknown alternative mapping | Evidence pending, no tags automatically scored |
| Timing formula 20/30/45/60 vs ref30 | 1/.8/.4/0; unknown timing or invalid reference null |
| Unseen rubric 1/1/.5 | U .9; conditions separately gate transfer |
| Historical accepted 2,000 | Exposure only, no fabricated scores/recall dates |
| Assistance or partial failure | Pre-help checkpoint controls I/U; assistance learning tracked |
| Age all events by same half-life | Weighted mean unchanged per component where present, mass declines; coverage gates may expire |
| Source correction or family merge | Corrected projection changes, original as-known snapshot exactly reproducible |
| Parent overlap | Unique leaf aggregation, unknown leaf reduces coverage, no double count |
| Conflicting source date | No fake chronology; stable precedence/correction and explicit reason |
| Wrong user / no tenant context | Denied via API and RLS; no leak from jobs/cache/history |

Property testing: bounded scores, support and confidence; null consistency; deterministic same input/config/cutoff; weights nonnegative and leaf sum; no additional credit on retry, no support growth from pure aging, no gain from all-unknown inserts, all-success identical component increasing mass keeps mean, effect of valid failure monotonic within component at fixed weights absent family reweighting, order-independent normalized set with pinned corrections; inspect family-cap behavior when failure redistributes capped weights. No global monotonic guarantee across coverage changes or valid mapping/difficulty corrections. Recency precision date-only/unknown; leap day/UTC/DST and late arrival; invalid JSON/numeric nonfinite, overflow on large histories, tiny masses. FSRS regression tests assert due/state/grade exactly preserved for same review sequence with mastery enabled except external inbox addition.

### 23.2 Integration and contract tests

Migration forward from baseline with mixed solved/attempted/unsolved and provisional aliases; baseline API fixtures continue to validate. Verify PostgreSQL ownership and referential integrity, family memberships, required-cycle rejection and unique mapping allocation, append-only privilege, account cascade and export reconstruction. Test outbox/inbox atomic capture, worker crash before and after commit, lost response/idempotency cache expiry, two workers, stale lease, coalescing, queue retry, backfill pause and replacement generation, deletion while refresh runs, mapping release rematerialization and late rejudge. Reject invalid cross-tenant submission and candidate links, attempt-event references and stale sessions. Load with approved HLD scenario and added Phase 2 bursts, use p95 latency/freshness/recovery gates. Verify no external calls bypass integration budgets.

Test workflows: independent test start/show and completion; known history candidate exclusion; duplicate family across platforms; unknown novelty; cancel before display vs exposed skip; failed test without correctness source; explicit aid prior to checkpoint; partial time, corrections, timed-out resumption, double complete, alternative valid algorithm; user manually overrides plan; expired test replaces without new recall. Confirm correct library FSRS initialization only for genuinely eligible candidate solve and original review card unchanged. Dashboard and accessibility checks for unassessed, low coverage, high confidence weakness and stale refresh. Use export/import comparison where supported; ensure user notes/code remain private. API validation includes required/null fields, pagination, status, CSRF and idempotent mutations.

### 23.3 Simulation plan and acceptance

Build offline deterministic simulator using generated learner skill trajectories and configurable correlation/measurement error, preserving evidence provenance shape. Seed and publish config. Compare score approaches, evaluate observed calibration on simulated held-out response probabilities and actual generated skill trend; simulated latent skill is a test construct only.

| Scenario | Simulation | Acceptance behavior |
|---|---|---|
| Cold start/large import | 0, 10, 2k, 10k historical records with unknown dates/mappings | No false Mastered; bounded initialization and assessment recommendations |
| Memorization specialist | 50 familiar Easy recalls, low independent unfamiliar success | Transfer gap and no Mastered |
| Independent high performer | Diverse independent successes and reliable recall followed by unfamiliar tests | Classify assessed and attain Mastered only after gates |
| Repeated failure and recovery | New family failures → guided learning → new independent success | Opportunity-level negative evidence, score responds, Mastered revoked then recoverable |
| Difficulty heterogeneity | Same raw values across providers with different distributions | No automatic equivalence; calibrated model compared to source-local baseline |
| Correlated and overlapping evidence | Multi-leaf tasks, repeated near-clones and duplicate imports | No inflated episode/mass families and unique aggregation |
| Stale learner | 30/90/180/365 days inactivity | Lower support/confidence; score change interpretable; no timer failure |
| Missing component | Timing missing not at random, provider coverage gaps, no approach labels | Transparent coverage, no zero imputation, fairness checks |
| Adversarial operational | Retried jobs, merges, rejudge, mapping changes, deletion | Deterministic corrected replay, no duplicate active source, no cross-tenant leakage |

Run initial synthetic property suite and replay stress tests before beta. Use measured learner outcomes (Section 22) to choose threshold/weight refinements. Release acceptance:

- All CM decisions and FR-11/21 end-to-end test paths fulfilled; evidence explanations, transfer gate and insufficiency states available.
- 100% golden/replay fixtures within specified tolerance, zero duplicate active observations and zero lost review history in acceptance cases, zero tenant isolation violations.
- Existing MVP contract/migration and retention regression suite passes; no unnoticed changes in FSRS outcomes.
- Operational targets under Phase 2 load and baseline service envelopes, with stale indicator and recovery gates verified.
- Mapping pilot reviewed for coverage and correctness, test candidates sufficient for target goal subset with verified novelty limitations displayed.
- Measurement consent and instrumentation reviewed, initial calibration/transfer analysis published internally with uncertainty; provisional thresholds transparently versioned. Broader rollout requires product review of actual effectiveness evidence.

### 23.4 Implementation sequence

| Milestone | Work and exit |
|---|---|
| M1 | Curated taxonomy, prerequisites, mappings/family and reviewed challenge rubric; version publication validation and fixtures |
| M2 | Additive migration/API proposal concretized and reviewed, RLS/role/grant/deletion tests, durable inbox and configs; MVP compatibility verified |
| M3 | Immutable evidence normalization and historical backfill, source dedup/approach mapping/corrections, FSRS event capture; provenance tests |
| M4 | Pure scorer, confidence/gates, unique rollups, recency snapshots and replay; golden vectors/property and simulations |
| M5 | Practice assessment, mastery tests, novelty and source verification; independent library/FSRS and planner flows |
| M6 | Query/service interfaces, dashboard/history/gap UX, Phase 2 recommendations/planner consumers, exports and weekly reporting; accessibility and contract tests |
| M7 | Integration/load/recovery and privacy acceptance, staged pilot, calibration, version-review feedback and measured Phase 2 release |

Dependencies: Phase 1 MVP implementation and validated retention/library imports; Phase 2 foundation can be designed now. No runtime module or migration deployed through this document. The next project design activity can consume M1–M6 contracts before implementation.

## 24. Future extensibility

Phase 2 remains rule-based, relational and explainable. Future work:

- AI-assisted mapping of user-authorized notes/code to candidate concept associations, approach/complexity and mistake suggestions. Store model version, consent, evidence references and uncertainty; human/user review before scored mapping update. No raw private code shared by default.
- Semantic recommendations using embeddings on authorized problem metadata and approach representations, dedup near-clones and diversify families. Evaluate candidate relevance, novelty and privacy versus Phase 2 rule ranking; evaluate pgvector within PostgreSQL before separate indexes.
- Knowledge graph with richer relation types (requires, contrasts, alternative-to, variant-of, applies-to), weighted and contextual edges, evidence-backed gap explanation and multi-hop recommendation. The Phase 2 relational DAG and stable concept IDs support migration; benchmark graph workloads before adopting separate graph infrastructure.
- Adaptive testing (IRT or other policy): calibrated challenge, information gain, multi-skill items and uncertainty-optimal diagnostic selection with practice diversity and exposure guard. Compare to fixed reviewed test policies on held-out learner outcomes.
- Interview preparation: goal profiles, deadline-aware coverage, mixed-concept mock assessments, independent reasoning, verbal explanation and time/complexity benchmarks. FR-15 Phase 2 countdown/goal view; AI interviewer FR-18 later, with explicit opt-in and rubric validation.
- Knowledge Tracing research, learned component weights, context-specific forgetting, learner-calibrated timing, uncertainty estimates and subgroup checks. Prediction experiments do not retrospectively rewrite score history.

These extensions consume the same ledger, assessment rubric and taxonomy versioning, with explicit new configuration and schema/API contracts where needed.

## 25. End-to-end learner scenarios

### A. Historical competitive programmer

Ayan imports 1,000 Codeforces solved problems and 300 manually reported LeetCode entries. Native difficulty and source coverage stay visible. Provider tags propose concepts; unambiguous curated approaches generate capped exposure, while ambiguous tags remain mapping candidates. No automatic independent solve score. Existing FSRS backlog and initial 90% target are preserved. Representative quick/deep revisions contribute R. Ayan independently practices three distinct array families and records reasoning/verified or attested outcomes; when B≥2, D≥3, I/R and C≥.55, assessed score becomes available. Planner suggests unfamiliar variations; successful reviewed tests increase U and transfer gate. A duplicate import changes nothing beyond coverage metadata.

### B. Strong recall, weak transfer

Learner retains five familiar DP variants and often selects Good/Easy. I from three separate structured practice families is .55, R .95, U .30 from failed independent new cases, E .8 and T unavailable. Weighted score (16.5+23.75+7.5+8)/.90=61.94, Proficient if support gates hold. Transfer gap identified (R≥.75 and U<.70, sufficient mass). Recommendation chooses mixed variants without revealing DP label, focuses recurrence choice and constraints. The learner completes an assisted explanation, later independently solves two different unseen cases. U rises from legitimate new assessments, confidence grows, and Mastered remains gated by score, diversity and appropriate challenge. FSRS reviews of old problems maintain their schedules.

### C. Alternative approach and rejudge

A pair-search challenge maps hash lookup or sorting/two pointers. Learner demonstrates sorting plus two pointers (.25/.75 allocation), receives verified acceptance and rubric. I/U evidence accrues to those leaves only; hash lookup receives no score. Later rejudge revokes sole accepted fact. Library marks conflict/eligibility per original source policy, and mastery appends correction reducing affected correctness support; it retains prior reasoning facts if still valid (e.g. partial). Existing FSRS history remains intact even if eligibility suspends. The original snapshot remains reproducible and corrected trend carries a marker.

### D. High-scoring stale learner

After achieving 93 with appropriate test gates, learner takes five months off. U/I freshness at least declines, prior mastery date remains historical, recent transfer gate expires, and support may fall below assessment threshold. UI displays current Advanced or Not Yet Assessed according to recalculated support with a re-assessment prompt. A new appropriate unseen test and spaced practice provide fresh evidence. FSRS independently schedules review due work; return plan prioritizes retention while accommodating diagnostic if budget permits.

### E. Test recognized as familiar

Learner accepts assigned graph assessment, recognizes a translated duplicate from another source, declares prior exposure immediately. Test becomes familiar, no failure and no unseen credit. Exposure and family correction are retained privately pending catalog review. Planner substitutes another independently reviewed family if available; otherwise explains candidate shortage. The recognized test is available as ordinary familiar practice on user choice. No grade is added to source problem card.

## 26. Design consistency and readiness

| Approved baseline | Phase 2 traceability |
|---|---|
| PRD | D14 CM hierarchy and provisional weights retained; Not Yet Assessed, FR-11/21, transfer testing 20–40 min, FR-12/22/24/14/15 consumers and later AI boundaries covered. |
| HLD | Python modular monolith, PostgreSQL authority, explicit domain services, durable jobs, tenant isolation, baseline load and service objectives retained; rule-based Phase 2 and Phase 3 graph/AI. |
| DATABASE_API_DESIGN | Stable problem identity/alias reconciliation, versioned reviews, prospective retention preference, durable jobs and idempotency, same-owner FKs, plan constraints, source provenance, UTC and privacy/error conventions used. |
| PLATFORM_INTEGRATIONS | Authorized Codeforces API, manual/authorized LC/CC coverage; source-native difficulties, missing data unknown, acceptance distinct from independence; rejudge and partial source history handled. |
| RETENTION_ENGINE | FSRS grades, revision modes (quick/deep/full), eligibility, target retention, due state, history, separate unseen test lifecycle and no implicit grades preserved. |
| 001_identity.sql | Existing users/preferences remain authority; phase2 tenant FKs, deletion cascade, timezone unchanged. |
| 002_library.sql | Canonical identities, private user_problems, overrides, provenance, submissions and approaches retained; private mapping and family identity additive. |
| 003_retention_planning.sql | Revision state, review sessions/events and due occurrences retained; mastery tests and practice plan items proposed separate. No illegal fourth value added to current review mode constraints. |
| 004_jobs.sql | Four MVP kinds preserved; proposed new kinds and export successor in reviewed Phase 2 migration; reuse job leasing and idempotency. |
| 005_security.sql | Existing role separation, forced RLS and immutable event grants extended to future tables via additive security migration. |
| api/openapi.json | MVP version 1.0.0 endpoints/schemas preserved including status, grade, modes, verification, nullable independent recall and protected response conventions. Future additive endpoint and DTO designs in Section 20. |

| Exit criterion | Status |
|---|---|
| CM-01 through CM-08 approved | Complete, explicit product owner approval |
| Requested 24 design areas | Complete, Sections 1–24, with scenarios in Section 25 |
| Research/doc verification | Complete at source/design review level; educational studies motivate the construct and alternatives; product-specific coefficients are hypotheses |
| Mathematical and contract specification | Complete with worked examples, policy defaults, future schema/interfaces, state/lifecycle and test strategy |
| Phase 2/MVP release separation | Complete at design level |
| Runtime implementation, approved migration/API extension and actual learner validation | Pending M1–M7; depends on Phase 1 MVP and pilot data |

**06 — Concept Mastery Engine is finalized at the design level. Ready to proceed to 07 — AI & Recommendation Engine design.** Phase 2 implementation remains gated by Phase 1 MVP readiness and the implementation, migration, calibration and acceptance milestones above. The next design activity can use skill state/confidence, gap signals, curated mappings, challenge estimates, exposure/novelty constraints and test lifecycle as input contracts. The approved recommendation policy is deterministic Phase 2 ranking, with embeddings, advanced knowledge graph and AI solution analysis reserved for Phase 3 and AI interviewing later. No finalized MVP artifact is modified by this specification.

## References

1. National Academies of Sciences, Engineering, and Medicine (2018), *How People Learn II: Learners, Contexts, and Cultures*, Chapter 3, [Types of Learning and the Developing Brain](https://www.nationalacademies.org/read/24783/chapter/5), DOI [10.17226/24783](https://doi.org/10.17226/24783).
2. Steven C. Pan and Timothy C. Rickard (2018), *Transfer of test-enhanced learning: Meta-analytic review and synthesis*, Psychological Bulletin, [author-hosted full paper](https://rickardlab.ucsd.edu/pdf/PR_2018.pdf), [PubMed record](https://pubmed.ncbi.nlm.nih.gov/29733621/).
3. ACM, IEEE-CS and AAAI, *Computer Science Curricula 2023*, [Algorithmic Foundations CS Core](https://csed.acm.org/al-cs-core/), [curriculum report](https://ieeecs-media.computer.org/media/education/reports/CS2023.pdf).
4. Knowledge Tracing: A Review of Available Techniques, [Boise State University publication record](https://experts.boisestate.edu/en/publications/knowledge-tracing-a-review-of-available-techniques/); broader survey [A Survey of Knowledge Tracing: Models, Variants, and Applications](https://arxiv.org/abs/2105.15106).
5. Albert T. Corbett and John R. Anderson (1995), *Knowledge Tracing: Modeling the Acquisition of Procedural Knowledge*, User Modeling and User-Adapted Interaction, [paper](https://perso.liris.cnrs.fr/pierre-antoine.champin/2014/m2iade-ia2/_static/893CorbettAnderson1995.pdf).
6. Philip I. Pavlik Jr., Hao Cen and Kenneth R. Koedinger (2009), *Performance Factors Analysis — A New Alternative to Knowledge Tracing*, [AIED paper](https://pact.cs.cmu.edu/koedinger/pubs/AIED%202009%20final%20Pavlik%20Cen%20Keodinger%20corrected.pdf).
7. OECD, *PISA 2015 Technical Report*, Chapter on scaling cognitive data, [technical report](https://www.oecd.org/content/dam/oecd/en/about/programmes/edu/pisa/publications/technical-report/PISA2015_TechRep_Final.pdf); Columbia University Mailman School of Public Health, [Item Response Theory guide](https://www.publichealth.columbia.edu/research/population-health-methods/item-response-theory).
8. Chris Piech et al. (2015), *Deep Knowledge Tracing*, [NeurIPS proceedings paper](https://proceedings.neurips.cc/paper/2015/file/bac9162b47c56fc8a4d2a519803d51b3-Paper.pdf).
9. Codeforces, [official API objects (Problem, Submission)](https://codeforces.com/apiHelp/objects) and [API help](https://codeforces.com/apiHelp).
10. CodeChef, [official FAQ](https://www.codechef.com/faq) and [practice difficulty ranges](https://www.codechef.com/practice). Native LeetCode and CodeChef manual import semantics as approved in PLATFORM_INTEGRATIONS.md; [LeetCode terms](https://leetcode.com/terms/), [CodeChef terms](https://www.codechef.com/terms).
11. Open Spaced Repetition, [Py-FSRS 6.3.4](https://pypi.org/project/fsrs/6.3.4/), and approved Retention Engine Sections 3, 9, 12 and 19 for exact platform-specific evidence and history contracts.

Research findings were used to motivate design choices rather than to derive our numeric weights, thresholds or difficulty conversions. Verify jurisdiction/provider access and latest documentation at implementation discovery as required by PLATFORM_INTEGRATIONS.md.
