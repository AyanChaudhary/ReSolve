# Daily Planning & Study Optimization Engine

**Status:** Finalized design, approved by Ayan (DP-01–DP-20).  
**Project stage:** Phase 0 discovery and design.  
**Design activity:** Daily Planning (Activity 08 in the expanded intelligence-engine sequence).  
**Implementation scope:** Phase 1 retention-first planner, Phase 2 intelligent planner, Phase 3 recommendation-source enhancements, later learned optimization.

The activity number follows `AI_RECOMMENDATION_ENGINE.md` §8.2 and its completion section, which designate daily planning as Activity 08 after the recommendation design. An earlier roadmap used 08 for Frontend & UX and 09 for Deployment & Infrastructure. Those workstreams remain outstanding. Their numbering should be reconciled in the project roadmap when the design activities are sequenced. This document completes the daily planning design activity independently of that administrative numbering.

## 1. Purpose, success criteria and decisions

Given a learner's study capacity, current knowledge, due reviews, unfinished work and goals, construct an actionable daily itinerary that makes productive use of the available time and adapts as new evidence arrives. Optimize long-term recall, independent problem-solving, conceptual mastery and interview readiness per hour. Deliver honest forecasts, actionable reasons, visible overflow and controllable choices. A learner may deliberately choose a different allocation; choices and their resulting capacity trade-offs are recorded.

Product requirements derive from PRD FR-06/07/10/13, FR-11/12/14/15/21/22/24 and nonfunctional requirements. Preserve the online-first PWA workflow, authoritative server acknowledgments, private data, bounded execution, accessibility and export/deletion capabilities. Time estimates are forecasts. A learner may take longer, pause, abandon or use less time. Only authoritative owner observations establish recall, solves or mastery.

### 1.1 Decision register

| ID | Approved design | Alternatives considered and rationale | Engineering consequence | Phase |
|---|---|---|---|---|
| DP-01 | Educational utility within a budget and retention policy | Counts, streaks and raw completion favor easy work. | Evaluate delayed recall, independent solving and transfer. | 1–2 |
| DP-02 | Stable priority-based greedy MVP | Global optimization complicates strict priority and adds dependency cost. | Pure seconds-based allocator, golden policy tests. | 1 |
| DP-03 | Dynamic programming for simple discretionary pools, CP-SAT for constrained pools | Greedy density misses combinations; full enumeration scales poorly. | Solver interface, pinned integer coefficients, deterministic fallback and certification. | 2 |
| DP-04 | Approved retention bands, initial reserve and minimum-progress exception | Fixed universal allocations interfere with risk/order. | Invoke retention policy exactly; reserve first, allow urgent precedence. | 1–2 |
| DP-05 | Dynamic discretionary category allocation | Static percentages fail under fluctuating backlog and diverse goals. | Allocate residual time; manual protected study allocation if learner chooses. | 2 |
| DP-06 | Consume recommendation utility plus plan coverage/diversity | Rescoring weakness or goals independently duplicates owner logic. | Versioned AR inputs, explicit bounded plan terms. | 2 |
| DP-07 | Integer-second daily/custom and weekly budgets | Task counts hide variability. | 60–86400 seconds per persisted daily plan; explicit calendars. | 1–2 |
| DP-08 | Approved retention estimator and conservative practice estimates | Mean-only durations hide tail risk. | Store expected, planning estimate, uncertainty and provenance. | 1–2 |
| DP-09 | Forecast and recover backlog without changing FSRS | Artificial staggering distorts memory and opportunity history. | Owner read/simulation adapters; expose due and projected separately. | 1–2 |
| DP-10 | Multiple sessions and contiguous-time constraints | Single undifferentiated budget cannot fit long tasks across gaps. | Ordered available windows and nonpreemptible allocation in Phase 2; MVP multiple owner sessions. | 1–2 |
| DP-11 | Manual changes, locks, ordering and capacity validation | Silent replacement loses agency. | Preserve overrides, protect active resources, compare-and-swap edits. | 1–2 |
| DP-12 | Adjust remaining work as evidence/time changes | Static morning itinerary becomes stale. | Explicit MVP regenerate, Phase 2 event-triggered proposed/persisted revisions with opt-in. | 1–2 |
| DP-13 | Eligible carry with lineage | Blind carry duplicates work and can expose tests. | Owner revalidation, preserve terminal results and novelty. | 1–2 |
| DP-14 | Rolling seven-day horizon | Rigid weekly commitments break after missed days. | Advisory daily forecasts; only current day committed. | 2 |
| DP-15 | Goal/deadline-weighted readiness | Uniform topic coverage wastes scarce preparation time. | Consume approved role curriculum and deadline signals. | 2 |
| DP-16 | Outcome-based effectiveness validation | Engagement is insufficient evidence of learning. | Replay, outcome cohorts and randomized policy experiments. | 1–2 |
| DP-17 | Learned optimization after adequate validation | Sparse early outcomes bias learned policies. | Later opt-in models with logged propensities and guardrails. | Later |
| DP-18 | Additive mixed activity storage/order | Replacing MVP plan rows breaks review evidence and clients. | Sibling practice items and unified order; additive routes. | 1–2 |
| DP-19 | Version inputs, configuration and decisions | Current-only representation cannot replay choices. | Immutable allocation manifests and historical plan versions. | 1–2 |
| DP-20 | Synchronous daily generation, asynchronous expensive forecasts and solves | Universal async harms ordinary interactive latency. | Shared domain service, durable fenced jobs and explicit result state. | 1–2 |

These decisions are approved. Numerical optimizer coefficients, forecast distributions, latency targets and study-response parameters introduced here are provisional configuration `planning.v1` and require empirical and operational validation.

### 1.2 Scope by release

| Release | Delivered functionality |
|---|---|
| 1 | Current-day unique persistent plan; due/overdue FSRS revision, 3 modes, initial historical assessment, budget editing, overflow, carry, manual choices, actual duration display, explicit regeneration and current schedule workload. |
| 2 | Mixed activities, goal/experience personalization, deterministic recommendations, weak/prerequisite practice, diagnostics, eligible unfamiliar practice, mastery tests, interview preparation, multiple-window optimization, seven-day horizon and reports, predictive scenario forecasting and opt-in replanning. |
| 3 | Recommendation engine may supply semantic and graph-enhanced candidate retrieval and authorized AI-analysis-derived curated signals; same planning contract, constraints and owner attribution. |
| Later | Calibrated adaptive tutoring, AI interviewers, learned duration/utility/allocation policies and controlled contextual-bandit exploration. |

No AI API, embedding, autonomous external judge or advanced concept graph is required for either first release. Phase 2 still uses the approved reviewed concept taxonomy and prerequisite edges.

## 2. Educational basis and learner model

Spaced practice and effortful retrieval improve later recall in controlled learning studies [1–3]. Transfer testing can improve generalization in some settings [4]. Interleaving in mathematics can help learners discriminate appropriate approaches [5]. Apply those findings through independent review, time for unaided attempts, varied problem families and feedback after independent checkpoints. DSA programming performance has additional demands (algorithm selection, implementation, debugging and complexity reasoning). The magnitude of these effects and appropriate task mixture in this population are open empirical questions. Avoid substituting recall of a familiar solution for independent transfer. Provide feedback by approved review and mastery flows. Avoid overloading a novice with unfamiliar advanced material when prerequisites are demonstrably weak. Offer meaningful breaks and flexible time preferences without imposing a universal session length.

| Input | Source, interpretation and behavior when missing |
|---|---|
| Daily capacity, timezone, overrides | Preferences and daily plan; defaults 1800 s, UTC; ask for custom capacity, validate timezone. |
| Study preferences | Opt-in session lengths, automatic mode shortening, available windows, provider constraints, preferred focus and breaks. Unknown means flexible. |
| Experience | Self-reported novice, experienced, competitive; influences suitable recommendations, never establishes mastery. |
| Recall/history | Retention owner due occurrences, severity, history, mode estimates and independent recall. Unknown historical solves enter initial assessment. |
| Concept evidence | CM score, coverage, confidence, gaps, transfer gates and freshness; unknown remains unassessed. |
| Goals | Versioned role/curriculum and target date, custom goals, priority; balanced default across appropriate foundational leaves. |
| Practice performance | Owner episodes, independent checkpoint, assistance, difficulty, exposure/family, timing, mistakes. Unknown timing excluded from estimation; imports supply exposure/solve evidence only. |
| Data availability | Provider coverage, rights, timestamps, stale projections, candidate novelty uncertainty. Display limitations; never fetch unavailable protected source content. |

Learner segments: novice with little evidence receives approachable diagnostics and prerequisite practice; experienced learner receives gap-oriented independent problems and calibrated challenge progression; competitive programmer with large imported history receives initial-assessment batches alongside established reviews and eligible transfer variants in residual time. Interview countdown changes goal weights and emphasizes representative skills. Segments and preferences guide selection; each learner's measured outcomes govern personalized adaptation.

## 3. Engine ownership and integration

| Service | Owns | Planner consumes or invokes |
|---|---|---|
| Retention | FSRS card/state/configuration, due occurrence, history, recommended mode and eligibility, priority and reservation policy, grade transaction | Snapshot due lane, version, urgency and mode-specific estimates; session start/grade through owner; forecasts read/sandbox simulation. |
| Concept mastery | Taxonomy, reviewed mappings/families/prerequisites, independent practice episodes, evidence ledger/projections, mastery tests and test results | Eligibility, gaps, coverage, candidate reservation, opaque safe assessment, owner start/complete/skip. CM Mastered requires score≥90, K≥75, U≥.85, I≥.80, ≥4 families, B≥4 and two qualifying distinct independent novel successes within 120 days including a changed-constraint/representation test at appropriate challenge; recent eligible failure suppresses gate per CM. Planner uses these owner results, never declares mastery. |
| Recommendation | Ranked candidate runs, utility/rate, reasons, exclusion/coverage, expiry, feedback and owner reservation/acceptance linkage | Internal ranked learning activity DTO (AR §8.2); resolve selected candidates via owner; record impression/acceptance only when those events occur. |
| Daily planning | Budgets, available windows, task ordering, day/timezone, allocation, locks, plan versions, carry and overflow, session grouping and forecasts | Read owner facts, validate chosen activities, link owner results; no independent grading, difficulty calibration or mastery-score mutation. |
| Library/integrations | Identity, provenance, rights, imports, solve status and dedup | Source evidence, identity resolution, eligible live roots and notifications. |
| Progress | Metric aggregation and authorized reports | Plan-based utilization and forecast context plus owner recall/mastery outcomes. |

```mermaid
flowchart TD
  UI[Next.js PWA] --> API[FastAPI planning application]
  API --> D[Planning domain]
  D --> R[Retention query and mode policy]
  D --> M[Mastery eligibility and evidence]
  D --> A[Ranked recommendation contract]
  A --> R
  A --> M
  D --> L[Library and goals]
  D --> O[Priority allocator and residual optimizer]
  D --> S[Snapshot and plan repository]
  R --> DB[(PostgreSQL)]
  M --> DB
  A --> DB
  S --> DB
  D --> J[Durable job and invalidation service]
  J --> F[Forecast and replay]
  F --> R
  F --> S
```

Python modular monolith stays within HLD app/domain/infrastructure separation. Modules exchange DTOs or application services through internal interfaces. All writes cross the relevant owner service and shared transactional unit of work. Integrations never grade or assign study activities. The planner depends on a retention interface even in MVP and may omit recommendation/mastery modules entirely at that release. Consent and authorized source coverage follow Platform Integrations and AR rules.

### 3.1 Activity taxonomy

| Activity | Kind/model | Objective | Duration policy | Earliest release |
|---|---|---|---|---|
| Quick recall | revision `quick` | Recover core idea and complexity | 120–180 s | 1 |
| Deep recall | revision `deep` | Derive algorithm, complexity and edge cases | 300–600 s | 1 |
| Full revision | revision `full` | Implement independently from scratch | 900–1800 s | 1 |
| Initial assessment | revision `quick` recommended for estimated due state | Establish first graded memory observation | 120–180 s, accepted override within owner rules | 1 |
| Diagnostic | practice `diagnostic` | Establish an evidence baseline or discriminate gaps | AR estimate, reviewed candidate/CM eligibility | 2 |
| Weak-concept practice | practice `practice`, recommendation intent | Address a supported gap through reasoning and implementation | AR estimate, contiguous block | 2 |
| Unfamiliar problem | practice `practice`, new/variation intent | Independent application and progression | AR estimate, typically 20–45 min per AR applicable kind | 2 |
| Prerequisite practice | practice `practice`, prerequisite intent | Establish readiness for harder skills | AR estimate and reviewed dependency | 2 |
| Mastery test | practice `mastery_test` | Unfamiliar changed variation under independent checkpoint and rubric | 1200–2400 s reviewed test estimate | 2 |
| Interview preparation | practice or mastery_test, interview intent | Representative timed problem/reasoning or independent test | AR/CM estimate, appropriate uninterrupted time | 2 |

Initial assessment is a due FSRS revision and never a separate mastery test. Intent is metadata on the sibling practice kind, so an interview activity can be an ordinary episode or a test with its exact owner grading. Unsupported diagnostic/tutorial activities have no fabricated evidence. Assessment presentation is generic until owner start; hide exact target, problem title, URL, family, solution and sensitive explanations. Ordinary candidate delivery records exposure through CM before returning identifying metadata. Family collisions and candidate rights checked before rendering and starting. Manual choices cannot manufacture eligibility.

## 4. Time budgets and duration estimates

All arithmetic uses integer seconds. For persisted day use budget `B` in [60,86400], default preferences 1800. Daily override is explicit, stored with plan and timezone. A zero-study day is a Phase 2 calendar/rest setting without generating a zero-budget MVP plan. Weekly desired budget `W` and date budgets `B_d` satisfy `sum(B_d) <= W` for a configured week; if schedules are individually fixed, expose inconsistency and require explicit change rather than silently reducing saved days. Custom windows use UTC instants derived from local date/time and IANA timezone, positive duration, disjoint, within the selected day; sum available active lengths bounds the daily usable budget. Breaks are gaps; a user can omit windows and provide duration-only capacity. Changes to future dates are advisory; prior plan snapshots remain stable. See §11.

For plan at snapshot time let `C` = sum of estimates of directly completed plan items, `M` = estimates of pending manual items, `L` = pending active/explicitly locked items not already in M, `B` = requested day budget. All sets disjoint; skip/defer/superseded estimates contribute zero. In MVP active items are protected by linked open owner sessions, and count as pending. `P = B - C - M - L` is automatic planned capacity. If negative, reject edit with 409 and report locked/completed work; no partial edit. The legacy arithmetic is exactly `remaining_budget_seconds = B - C - pending_estimated_seconds` with valid plans nonnegative. Per approved RE and DB, completed estimate continues to count even when actual differs; raw actual completed seconds are separate.

For adaptive capacity let `A` = deduplicated known actual active time so far on this day, including owner-linked/ad hoc/skipped attempts when measured; `R` = conservative remaining seconds of active locked/manual work, each counted once. `Q = max(0, B - A - R)` is remaining execution headroom, further bounded by remaining usable windows. Use `min(P,Q)` for new automatic Phase 2 allocation (and for MVP explicit regeneration when trustworthy actual input and derived headroom are available via existing owner measurements; otherwise use P and indicate unknown actual). Completed estimates still count for legacy compatibility. When estimates exceed actual, automatic allocations remain bounded by P; extra study requires explicit budget change or eligible ad hoc work. When a task overruns, preserve it and completed outcomes; set actual overrun status, reduce future automatic pending allocation as allowed, and ask for budget/defer choices if locked work exceeds remaining execution capacity. No mutation makes observed time artificial. Missing, interrupted and conflicting durations are flagged; unknown time is not imputed as observed zero. Use conservative reserved estimates for known unmeasured terminal attempts in execution headroom, separately label this uncertainty. Daily reports include observed/estimated distinction.

### 4.1 Estimation methodology

Retention follows `revision.v1` exactly: take median of last five eligible same-problem/same-mode completed actual times when at least three; otherwise up to 20 recent analogous learner same-mode and known difficulty band observations when at least five; otherwise defaults 180/600/1800 s. Round up to 30 seconds and clamp by PRD mode range. Keep raw time including genuine outliers. Respect shorter acceptable mode only when baseline cannot fit and suitable, user accepts automatic selection; repeated failures prefer full/deep or defer, quick only with agreement. Preserve recommended and actual mode distinctly. Manual estimated seconds positive, saved explicitly, validated against budget; raw estimate provenance from owner and override value both retained in allocation record.

Use the AR §5 expected and conservative estimates for practice/test, preserving provenance, uncertainty, category/challenge and supported sample counts. AR uses median of at least five comparable own independent episodes, otherwise a reliable CM cohort median (at least 30 comparable distinct learners) shrunk toward reviewed estimate with weight n/(n+10) when both exist, otherwise reviewed range (ordinary 15–45 min, default 30; test 20–40 min). Expected is rounded to whole minute, at least 60 s. Conservative is p80 from at least ten comparable own timings or a reliable distribution, else heuristic ceil(1.25 × expected) within configured planning range; p80≥expected, measured long durations retained. Use conservative seconds as the plan item estimate. A low-confidence missing estimate requires reviewed estimate/learner confirmation before a hard fit; never use zero. A reviewed estimate is a prior/reference. For forecast simulation obtain sampled duration distribution through owner or use documented low/base/high scenario values. No per-card history N+1; owner batches latest samples; cache keyed by owner version and configuration.

Example: quick observations 115, 141, 147 seconds → median 141, round up 150, clamp 150. Deep observations 410, 485, 740 → median 485, round up 510; raw 740 preserved. If expected practice duration is 18 min and conservative estimate 24 min, optimizer consumes 24 min and rate from AR uses the expected 18 min. The difference 6 min is an uncertainty buffer, not an independently allocated task.

For later duration modeling consider conditional quantiles Q_tau(T|learner,kind,challenge,history), with right-censored interrupted sessions and explicit break labels; initial candidate features are privacy-minimized. Fit on temporal learner splits; evaluate MAE, median absolute percentage error (positive actual only), quantile pinball loss and empirical quantile coverage. Select quantile based on observed overrun risk and cost of unused capacity. Do not penalize accommodations or infer active time from submission gaps. Distinguish active from elapsed time and owner timing eligibility.

## 5. Retention-first deterministic allocation

### 5.1 Eligible roots, priority and reservation

Use one UTC `as_of` and owner snapshot. Due eligibility is active live root with `due_at <= as_of`. No automatically selected future-due problem, even if due later today; show upcoming separately. Owner priority as RE §6.1:

```
interval = max(86400, due_at - last_review_at in seconds)  # fallback 86400 if invalid
severity = max(0, as_of - due_at in seconds) / interval
band = 0 if reviewed and (Relearning or severity >= 1)
       1 if reviewed otherwise
       2 if estimated
reviewed key = (band, -severity, -carried_flag, due_at, problem_id)
estimated key = (band, 0, -carried_flag, due_at, solve_time_missing,
                 known_solve_at_or_sentinel, problem_id)
```

Use cross multiplication or fixed precision rational ordering as owner policy. Recall urgency display for reviewed valid predicted recall `r` and target `tau`: `u_r=clamp((tau-r)/tau,0,1)`. Estimated urgency null, reason initial assessment. Priority is independent of AR practice score. Prioritize the exact owner order in each pass, try shorter acceptable suitable mode only if the recommended mode does not fit; skip blocked candidate and consider subsequent candidate without removing due opportunity. A terminal same-day root item bars creating a second row even if a new version is due; show as overflow/ad hoc. Linked active items stay protected. Manual overrides can choose eligible items explicitly, including a protected Phase 2 practice block; report displaced capacity. Use infinite pagination if needed to locate the next fitting item, within request work limits, preserving exhaustive due counts and indicating truncation when search incomplete. Sorted due queue supports cutoff by minimum feasible duration only if all remaining candidates truly cannot fit.

The approved reservation (RE §13) is a staged policy, not a global review/practice scalar objective. Its nominal capacity uses approved estimated-budget arithmetic; an actual-time headroom constraint can cap the feasible selection without changing the nominal reserve. Let `p_plan` be the remaining automatic planned capacity after completed and protected pending work, `p` the usable automatic capacity bounded by execution headroom, `m_i` protected manual initial estimates, `q_i = max(0, floor(p_plan/4) - m_i)` when estimated due backlog exists, else 0. Active protections are analogous reserved pending work (deduplicate with manual). If active initial already planned it satisfies minimum-progress existence. Urgent allocation `u` runs first. `r=min(q_i,p-u)` is reserved after urgent work. If a quick assessment fits r, select by priority within r. Otherwise if initial backlog exists, no initial item already planned, and one quick assessment fits the remaining post-urgent capacity, select at least one (minimum-progress exception). Urgent work can consume all capacity. Then scan ordinary established band 1, then remaining estimated band 2, in order. Manual initial deduction is computed on the original remaining automatic capacity, not on total day budget. Reasons include `DUE_RELEARNING`, `OVERDUE_FULL_INTERVAL`, `DUE_REVIEW`, `INITIAL_RESERVE`, `INITIAL_MIN_PROGRESS`, `SHORTER_MODE_ACCEPTED`, `MANUAL_OVERRIDE`, `CARRIED_DUE`, `INSUFFICIENT_CAPACITY`.

### 5.2 MVP algorithm

```
generate(day, request, expected_version):
    ctx = read_owner_snapshot(day, request, server_now)
    reconcile = derive_reconciliation(ctx.plan, ctx.owner_versions)
    protected, terminal = preserve_manual_active_terminal(reconcile)
    validate_capacity_and_manual_eligibility(protected, terminal, request)
    p_plan = planned_automatic_capacity(ctx, protected, terminal)
    p = min(p_plan, usable_execution_headroom(ctx, protected))
    eligible = owner_due_pages(ctx, exclude_same_day_terminal_and_protected)
    carry = latest_relevant_eligible_lineage(eligible, ctx.prior_plans)
    ranked = owner_priority(eligible, carry)
    reserve = max(0, floor(p_plan / 4) - manual_initial_seconds(protected))
              if ctx.estimated_due_exists else 0
    choices = fit_scan(ranked.band0, p)
    p -= cost(choices)
    initial = fit_quick_scan(ranked.band2, min(reserve, p))
    if not initial and no_initial_already_planned(protected) and quick_fits(ranked.band2, p):
        initial = first_fitting_quick(ranked.band2, p)
    choices += initial
    p -= cost(initial)
    normal = fit_scan(ranked.band1, p)
    choices += normal
    p -= cost(normal)
    tail = fit_scan(ranked.band2 without selected, p)
    choices += tail
    p -= cost(tail)
    if ctx.phase2:
        choices += optimize_residual(ctx, p, choices, protected)
    order = stable_order_with_manual_anchors(protected, choices, terminal)
    return transactionally_publish(ctx, order, expected_version)
```

`fit_scan` attempts baseline estimate, then owner-authorized shorter alternatives in descending suitability; checks contiguous availability if windows configured and reserves a fitting slot, otherwise records overflow. Within Phase 2 the allocator first produces a feasible retention allocation across remaining windows; it may rearrange automatically placed retention blocks to improve feasible fit without dropping protected/selected obligations or undoing owner-approved mode selection. Any final placement must pass constraints. The conservative fallback is the already feasible retention placement. If only a total duration supplied, use a virtual ordered block of that length. If no mode fits, leave task due and visible. Preserve manual row positions relative to each other and active anchors; terminal historical order remains attributable in snapshots. Use stable owner rank for automatic retention order. Explicit manual ordering may put protected study before due work; show it as learner choice.

### 5.3 Worked retention cases

All modes and estimates are assumed owner-approved. Each row independent. Time in minutes.

| Budget | Due backlog | Allocation | Remainder |
|---:|---|---|---:|
| 1 | Quick 3 | Empty, truthful overflow | 1 |
| 10 | Established deep 7, one initial quick 3, no urgent | Reserve floor(600/4)=150 s; minimum-progress selects quick 3 then deep 7 | 0 |
| 30 | 500 imported estimated, no established | Reserve 7.5 fits 2 quick; tail adds 8, total 10 assessments | 0 |
| 60 | 500 estimated, established ordinary 45 min, no urgent | Reserve 15, five quick; ordinary 45 | 0 |
| 60 | Urgent 55, initial quick 3 | Reserve initially 15, post-urgent 5; one initial fits | 2 |
| 30 | Urgent 30, many initial | Urgent 30, initial overflow and pressure notice | 0 |
| 60 | Completed 10, manual initial 3, manual ordinary 7, urgent 25, ordinary 10, 3-min initial backlog | p=40, reserve floor(40/4)-3=7, urgent 25, initial 6, ordinary 10 cannot fit remaining 9 unless approved shorter fit; assume none, tail 9 | 0 |

In the final row total C=10, manual=10, automatic 25+6+9=40. A due item whose baseline 10 min fails fit may choose shorter if authorized; the stated example assumes shorter modes unsuitable. Overflow includes it. The owner prioritizes severity (3 days on 2-day interval=1.5 urgent, 3 days on 30-day interval=.1 ordinary), then carry, due and stable identity. Neither a skip nor deferral changes FSRS state.

## 6. Intelligent planning objective and constraints

Phase 2 first applies §5 to the due lane. Discretionary optimization receives residual capacity after retention, locks and completed work. Under approved retention policy, if backlog chronically fills budget, discretionary automatic work can be zero. Show reasons, forecast capacity shortfall, and allow an explicit learner-protected practice block where eligible. No hidden quota bypasses urgent or initial-assessment policy. Phase 2 can make different curriculum choices when discretionary time exists; actual planning is dynamic rather than fixed category percentages. Candidate retrieval can reserve diverse opportunities in recommendation slate, with no promise they fit the daily budget.

### 6.1 Inputs and utility

Consume AR §8.2 ranked activity contract, including the exact due priority tuple, occurrence/state version, acceptable mode/duration and recommendation run. Practice candidate `i` has opaque ID, kind/intent, expected active seconds `e_i`, conservative seconds `d_i`, `U_i` utility [0,1], `S_i=U_i/max(10,e_i/60)` utility/min, benefit vector/direction, confidence, prerequisite gates, family exclusion token, goals/deadline, reservation details, eligibility versions, expiry, reason codes, coverage and exclusion counts. Existing AR fixed-point scoring:

`U_i=.25 W_i+.15 I_i+.15 D_i+.15 N_i+.10 E_i+.10 P_i+.10 G_i`.

Definitions in AR §4: weakness, information opportunity, suitable difficulty, novelty, educational value, prerequisite readiness and goal relevance. The planner consumes these values with owner versions. It does not compute a competing weakness objective or reweight interview urgency twice. Missing score is not a zero mastery state. U is an ordinal opportunity proxy (not causal mastery probability or additive predicted score gain). Its sum serves as the explicitly provisional planning objective; validate utility-scale cardinality assumptions empirically. Duration budget already prices study time, so maximize total U plus plan terms, rather than sum of rates. Use rates for greedy fallback and explanation; fixed budget makes total value per available minute equivalent for plans on the same budget. Preserve unused capacity as slack; avoid filling meaningless or infeasible tasks just to reach 100% utilization.

Example AR candidate W=.52, I=.44, D=.90, N=.80, E=.85, P=.80, G=1: U=.716, score .0358/min at 20 min expected. If conservative time=24 min, feasibility charges 24 and utility/conservative minute=.029833; the AR rate remains .0358. Urgency remains a separate owner descriptor and never competes numerically with this score.

The scientifically meaningful future objective uses a fixed horizon H, outcomes Y_j for independent recall, independent unfamiliar solve, mastery and readiness, goal weights beta_j>=0 summing to 1, and an equal-capacity comparator action a0:

`Delta_j(x,a) = E[Y_j(H)|do(a),x] - E[Y_j(H)|do(a0),x]`

`V(x,a) = sum_j beta_j Delta_j(x,a)` and `efficiency = V(x,a)/E[T_a|x]` for positive expected time. Differences are counterfactual and need randomized or defensibly identified data. During Phase 2 report U, direction, uncertainty and real observed subsequent outcomes separately. For diagnostics information gain is future `H(Z|x)-E_y H(Z|x,a,y)` where entropy is `-sum_z p(z)log2 p(z)`; prior .5/.5 and posterior .8/.2 under symmetric observations yield .2781 bits. Phase 2 information term follows AR's evidence adequacy proxy.

### 6.2 Mixed integer formulation

Let `I` be discretionary candidate options (an option specifies activity, eligible variant and duration). Use binary `x_i` and `y_c` (covered goal leaf), `z_ij` (selected pair). Let residual seconds `b`, `a_ic` mapped reviewed goal relevance weight, and `h_c` priority of yet-uncovered eligible leaf in [0,1], from AR goal/gap context and pinned curriculum. Set `c` coverage eligible when reviewed mapping and target, A_ic=1 if eligible mapping exceeds existing owner threshold, else 0. Let `s_ij` in [0,1] be reviewed AR structural similarity, `v_i` be 1 if interruption-safe continuation opportunity deliberately carried and 0 otherwise. Avoid double-counting U novelty by penalizing same-plan overlap rather than candidate novelty. Initial tentative coefficients `lambda_cov=.08`, `lambda_sim=.06`, `lambda_cont=.02`, cap coverage bonus at .16, pair penalties at .12, continuation bonus at .04. These are hypotheses for replay/experiments and may be set to zero. Use auxiliary continuous/integer cap variables with fixed-point representation; for negative capped penalty linearize with a bounded piecewise model (or conservative uncapped sum for configured bounded pool; keep the selected objective explicitly recorded). An exact executable equivalent uses `min` equality constraints in CP-SAT. For simple DP use zero pair/coverage/continuity coefficients or an exactly equivalent additive reduction; do not silently discard nonadditive terms. Allocation objective:

```
Z(x) = sum_i U_i*x_i
     + min(.16, .08 * sum_c h_c*y_c)
     - min(.12, .06 * sum_{i<j} s_ij*z_ij)
     + min(.04, .02 * sum_i v_i*x_i)
maximize Z(x)
subject to sum_i d_i*x_i <= b
           sum_{i in alternatives(g)} x_i <= 1       for each activity/problem g
           sum_{i in family(f)} x_i <= 1             for each reviewed family f in discretionary work
           x_i <= eligible_i                       current rights, challenge, mastery, owner constraints
           y_c <= sum_i A_ic*x_i; y_c >= A_ic*x_i   for each i,c
           z_ij <= x_i, z_ij <= x_j, z_ij >= x_i+x_j-1
           x_i <= x_j + ready_ij                    only if j is a schedulable operational prerequisite
```

`ready_ij=1` if operational prerequisite already satisfied; for several approved substitute prerequisite options, use sum of acceptable j rather than every j. Mastery prerequisites are hard owner eligibility when already known to block; completing a candidate earlier in a proposed plan cannot be assumed to establish mastery. Offer prerequisite practice now and reevaluate harder activity only after actual result. Operational dependencies (e.g. setup before practice) are sequence constraints; cycles/unknown hard dependency reject candidate or surface reason. For same-day protected activity or retention family match, discretionary same-family and same-root candidates are excluded where overlapping; distinct protected due roots in a family retain owner rank and cannot be removed by diversity rules. Unknown family never proves novelty; ordinary unknown may be eligible and flagged, tests require owner-reviewed eligibility. Test and ordinary candidate identity exclusion includes aliases and reserved/open family. User-protected eligible manual tasks can overlap only where owner rules allow; explain meaningful deliberate repeat, never duplicate episode/reservation or test exposure.

Define free windows `k` of length `w_k` after fixed locks, protected allocations, breaks and feasible retention placement; binary `x_ik`, `sum_k x_ik=x_i`, `sum_i d_i*x_ik<=w_k`. Each indivisible task uses exactly one window, and optional interval variables with `NoOverlap` across allocated tasks and fixed blocks ensure sequencing. For chosen operational edges `end_j <= start_i`, enforce only when dependent i selected and prerequisite j selected in same plan; previously satisfied prerequisites need no interval. Long activities are nonpreemptible for planning; owner can legitimately pause/abandon during execution, but a test is never split into two independent assessments or silently shortened. Lock positions are honored through anchors; if exact windows cannot fit protected activities report manual conflict. Soft goals include diversity, continuity, preferences, minimizing interruptions and avoiding consecutive same primary leaf where practical. Coverage is a bounded reward, not proof of skill gain. No coverage reward for a leaf already covered by protected work unless a reviewed intentional assessment variation calls for independent evidence and is still eligible. Interview deadline and gap relevance already embedded in AR utility.

### 6.3 Algorithms, complexity and determinism

| Method | Complexity and properties | Use |
|---|---|---|
| Rule priority | O(n log n) sort, O(n) scan once mode estimates read; with owner indexed paging, scan in order | Exact MVP approved procedural priority |
| Greedy utility density | O(n log n) sort; with window/family checks additional bounded cost | Baseline and deterministic fallback |
| 0/1 knapsack | O(n b') time and O(b') value memory where b' integer capacity slots | Exact simple budget-only pool, independent items |
| Multiple-choice knapsack | O(b' sum_g options_g), O(b') value memory; choose zero/one option per group | Simple mutually exclusive independent groups with additive objective |
| Integer programming | Worst-case exponential; exact solution proof possible; linear constraint strength matters | Modeling benchmark |
| CP-SAT | Worst-case exponential; integer objective, interval/disjunctive constraints, conditional rules | Phase 2 constrained pool and multiple windows, coverage/overlap |
| Learned scheduling | Data/model dependent, exploration and feedback effects | Later; candidate policy still respects hard guards |

Knapsack is NP-hard in general. Pseudopolynomial DP suitable for bounded seconds; use `b'=floor(b/q)`, `cost'_i=ceil(d_i/q)` with q=1 for exact seconds on small pool, q=30 proposed coarse bound if deliberately selected for performance. Rounding conservative, final exact-budget verifier required; any coarse DP solution is optimal only for rounded model. Default q=1 with 200 candidates and 86,400 seconds could require ~17m transitions, with smaller typical capacities; use bounded candidate cap from AR and tested computational budget, 30-second quantization when necessary. Multiple-choice recurrence `F_g(t)=max(F_(g-1)(t), max_{i in g,cost_i<=t} (F_(g-1)(t-cost_i)+U_i))`. Backtracking stores choices or uses reconstruction pass; memory O(g b') if storing full path. Simple DP path used only when modeled constraints and coverage/pair terms reduce to additive group values (e.g. all terms disabled or independent and caps nonbinding); otherwise CP-SAT. Family/alternative groups must partition options for simple group DP. Use solver interface and stable coefficient quantization: integer `U_micro=round_half_even(U*1e6)`, AR rate precision retained at 9 decimals. Pin optimizer/config/package, sorted variable IDs, fixed seed, one worker and deterministic solver-work budget. Multiobjective tie-break sequence: maximize Z, then meaningful covered priority, then minimize conservative occupied seconds for equal utility, then lexicographically smallest sorted selected candidate/option IDs and canonical feasible slot assignments; avoid exponential numeric positional weights by iterative fixing or ordered exact comparisons. Retention owner ordering remains separate. A solution is called exact only with certified optimal status at all required tie stages. Use fixed deterministic transition/work limits and fallback if exact certification or unique tie resolution unavailable; wall-clock watchdog is a safety boundary, return deterministic fallback if interrupted, record why. Operational wall-clock fallback path can differ under load, so reproducibility means replay saved algorithm path/input manifest with pinned config, and exact successful passes deterministic within that environment. Never claim global optimality beyond retrieved eligible pool or rounding assumptions.

Fallback: use stable descending `S_i` then U, deadline signal, stable ID, and feasible first-fit windows with all hard checks, incremental coverage terms allowed only if explicitly configured and deterministic; attempt deterministic bounded single replacement/one-to-two improvement search, accept only if objective increases with exact validation, else stable tie. Log gap to optimum/bound when certified; unknown otherwise. For CP-SAT feasible uncertified candidate, diagnostic only by default; publish deterministic fallback for reproducibility unless explicitly versioned policy accepts a pinned deterministic-budget result. A timeout or absent solver yields safe valid plan, with `optimization_status='fallback'`; a hard constraint conflict with manual locks yields conflict. Never loosen test, budget or priority constraints. Google CP-SAT integer optimization and statuses documented [6–8].

### 6.4 Candidate and plan pipeline

```
optimize_residual(ctx, residual, retention, protected):
    if residual <= 0: return []
    pool = recommendation.ranked_activities(ctx.as_of, ctx.allowed_kinds, residual)
    validate_run_expiry_and_versions(pool)
    options = filter_current_owner_eligibility(pool, protected, retention)
    options = remove_alias_family_conflicts_and_infeasible_windows(options)
    model = build_integer_problem(options, residual, free_windows, ctx.policy)
    result = exact_dp(model) if additive_partitioned(model) else bounded_cp_sat(model)
    if not certified_and_tie_resolved(result):
        result = deterministic_feasible_fallback(model)
    assert validate_hard_constraints(result, ctx, retention, protected)
    return result.with_manifest(model, result.status, eligible_count, exclusion_counts)
```

Ranking retrieval from AR bounded channels (up to 200 ordinary survivors per documented defaults) and independently paged full due lane. Allow only user-authorized sources. No speculative test exposure during retrieval, optimizer, logs or explanation. Persist reason and unallocated count/seconds by category, separating eligible budget overflow from invalid/expired/no candidate and retrieval truncation. Candidate items remain suggestions until planner publishes; planning assignment records are provisional owner-safe reservations only if required and accepted through owner service, not artificial mastery assignment/graded outcome. Selected item start delegates exact candidate to CM; revalidation and safe reservation may invalidate selection and trigger replacement. User-visible explanation uses safe code and duration, e.g. `COVERAGE_COMPLEMENT`, `TRANSFER_NEEDED`, `INTERVIEW_GOAL`, `ALTERNATIVE_NOT_ALLOCATED`, `CONTIGUOUS_TIME_UNAVAILABLE`. Avoid exposing test target through reason codes or API order metadata when revealing. Due rank always retained; interleave discretionary category/leaf order when possible, respecting fixed anchors and hard dependencies. Group foundational instruction where beneficial for novice; vary practice across reviewed distinctions without arbitrary switching.

### 6.5 Worked intelligent allocation

All practice utility numbers illustrate the proxy; coverage/similarity/continuity set zero here so arithmetic is transparent.

| Situation | Candidates and budget | Result |
|---|---|---|
| Short 20 min residual | A 12 min U=.70 rate=.058333; B 10 min U=.55 rate=.055; C 10 min U=.55 rate=.055, different families | Greedy A leaves 8, U=.70; DP B+C uses 20, U=1.10 (57.14% relative proxy improvement). |
| Medium day 60 min | Urgent deep 8, ordinary full 20, one initial 3, no other due; weak A 20 U=.716, alternative B 25 U=.80, mutually exclusive goal family | Retention 31, residual 29; greedy A by .0358 > .032 leaves 9 min, exact B uses 25 leaves 4, total 56. With goal coverage/continuity bonus large enough A could win; explain. |
| Extended day 120 min | Retention 45; residual 75; P 25 U=.74, T 40 U=.92 (test, distinct family), N 30 U=.68, D 15 U=.42; P and N same family | P+T=65 U=1.66; N+T=70 U=1.60; P+N invalid; T+D=55 U=1.34; P+D=40 U=1.16. Optimal P+T, 10 residual. |
| Split session 20+20 min | Eligible test 30 min U=.95, two 18-min practices U=.55 each | Test infeasible despite aggregate 40. Pick both practices, 36 min U=1.10, each in distinct window. |
| Coverage | Two different-family practices A/B same leaf with U=.72/.69, both 15 min; C another needed leaf U=.65 at 15 min, no overlap penalty; h=1 each | A+B score 1.41+.08=1.49; A+C score 1.37+.16=1.53. Choose A+C. |

In 60-minute example the initial reserve is nominal 15 min before urgent, but exactly one initial candidate is available. Initial 3 is chosen within post-urgent reserve, then ordinary 20. Example is consistent with AR §8.2's illustrative allocation (both plans allowed by its contract). These are numerical golden tests, not effect-size claims.

## 7. Daily execution and adaptive replanning

### 7.1 Lifecycle, authoritative outcomes and accounting

A plan is created for a learner-local date, versioned on every material mutation, and becomes historical when that date ceases to be current under preference resolution. Its items can be pending, completed, skipped, deferred or superseded as in MVP. Active is a derived pending substate backed by owner session, not a new legacy enum. Phase 2 practice items use the same five plan statuses; owner activity status separately includes assigned/open/assisted/familiar/abandoned/stale as appropriate. An unsuccessful graded review or completed independent evaluated attempt is a completed *activity* with outcome failure. A skip/abandon/familiar finding is evidence of disposition only and does not fabricate a scored attempt or grade. Only owner result completion can set plan completed with a unique typed link. An ad hoc review of matching scheduled state supersedes obsolete tasks unless directly linked; ad hoc study time contributes execution headroom when known but has no fabricated item. Same-day terminal revision row remains unique; later new occurrence of same root can be ad hoc and visible in due/overflow. Terminal item is immutable except explicit audit correction projection or baseline identity reconciliation necessary to preserve referential integrity. Historical snapshots remain as observed.

```mermaid
stateDiagram-v2
  [*] --> Pending: generate or carry
  Pending --> Pending: permitted edit or reorder
  Pending --> Pending: owner starts, derived active
  Pending --> Completed: linked authoritative result
  Pending --> Skipped: explicit skip or owner skip/familiar
  Pending --> Deferred: unfinished carry or learner defer
  Pending --> Superseded: owner eligibility/version changed
  Skipped --> Pending: explicit current-day eligible restore
  Deferred --> Pending: explicit current-day eligible restore
  Completed --> [*]
  Superseded --> [*]
```

Restore is explicit and validated under current due/novelty rules, budget and version; superseded/completed are terminal. For practice owner abandonment or expiry use deferred or superseded depending on current eligibility, with owner disposition recorded. Practice carry may need fresh candidate and lineage rather than reopening exposed test. Old task status is not changed to completed when another candidate later succeeds. An exposed test recognized as familiar becomes skipped/superseded with owner familiar; offer other unseen candidate or deliberate familiar practice. An undisplayed canceled reservation may be reused if owner permits. Owner conflicts from stale test/exposure evidence never bypass novelty checks. Imported pre-start evidence may invalidate test or revise results via CM's correction pathway. Correction updates reported outcome/eligibility projection with source version, without rewriting immutable allocation snapshot.

### 7.2 Replanning triggers and rules

| Event | Behavior |
|---|---|
| Successfully evaluated activity | Link exact owner result, record time separately, recompute due/mastery signals; MVP explicit regenerate, Phase 2 optionally replan automatically. |
| Again, failed practice or test | Complete evaluated attempt, owner schedules/updates evidence; no artificial redo of previous opportunity. Newly due eligible work and remedial practice considered next generation. |
| Skip | No grade; applicable due remains open; current skipped task remains visible; restore explicitly or carry next day. |
| Interrupted | Protect live owner session and remaining estimate; pause grouped session only if permitted, preserve checkpoint/assistance; do not complete. After timeout/explicit abandon reconcile disposition and revalidate carry. |
| Overrun | Deduct known actual time, shrink remaining automatic tasks; show time pressure; keep active/completed and manually protected work. |
| Early completion | Recompute remaining execution headroom and use spare capacity within the approved planned estimate constraint. |
| Time budget changes | Validate locked/completed allocation and new feasible windows; reject infeasible plan edit with specific capacity; invite explicit defer or budget revision. |
| Source sync, merge, deletion of catalog rights | Recheck current root/version/exposure; supersede obsolete rows, release owner reservation if allowed, refill only on regenerate or opt-in policy. |
| Mastery/recommendation freshness due | Keep selected valid activities until explicit generation or eligible automatic trigger; mark stale context honestly. |
| Preference/date changes | Resolve current date, use saved timezone for historical keys, invalidate future forecasts and relevant candidate cache. |

Automatic Phase 2 replanning after owner completion, changed capacity or stale event is an opt-in preference. Debounce events (provisional 5 seconds; coalesce by user,date,version and owner watermarks). Never reorder a locked/active task or mutate manual choices; if policy is disabled present updated headroom and a regenerate action. A GET may reconcile obsolete status for representation as DB/RE allow, but never regenerates selection. Grade transaction persists directly linked completion/supersession. A plan generated via last stale version must retry with new input after CAS failure, respecting caller intent and idempotency. An explicit manual edit is authoritative; background job publishes only if base plan version and relevant owner versions still match. Active session started after snapshot invalidates any affected batch. Same-day regeneration respects prior skipped/learner-deferred status until explicit restore; automatic pending candidates that lose selection become deferred with reason `AUTO_REALLOCATED`, and may be reconsidered automatically within the same day only if omitted by automatic allocator (not learner defer/skip) and eligible; persist origin distinction in decision metadata. Reuse row ID for same-day eligible update, not duplicate root. Baseline MVP row status, manual override and reason are sufficient to distinguish origin; Phase 1 appended allocation record makes distinction auditable.

```
replan_after_event(event):
    consume_owner_notification_idempotently(event.logical_key)
    reconcile_plan_with_owner_result(event)  # direct completion per owner transaction
    if plan_is_historical or account_inactive: return
    context = snapshot_one_now_with_actuals_and_locks()
    if context.raw_execution_headroom_before_locks < context.locked_remainder:
        mark_capacity_pressure_and_notify_safely()
    if context.phase1 or not context.opted_in:
        expose_regenerate_action_and_current_capacity()
        return
    debounce_or_enqueue(context.plan_id, context.plan_version, owner_watermarks)
    proposal = generate(context.day, context.budget, context.plan_version)
    verify_current_version_and_owner_versions_before_publication(proposal)
```

Example: 60-minute plan contains completed deep 10 estimated/16 actual, an urgent 20-min active revision (remaining estimate 12 min, 8 already active), locked practice 20, and pending automatic 10. Known time A=24, R=32, Q=4. P before selecting automatic tasks is 60-10-20-20=10. Only 4 min of new automatic allocation fits. A suitable 3-min quick can replace automatic 10 if owner policy permits; completed estimate remains 10. If active then overruns further, preserve observed outcome and show overrun. If learner lowers budget to 40, completed+pending locks=50, so reject with 409. A manual request to explicitly defer 20-min practice and reduce budget in the same mutation may succeed after owner validation.

### 7.3 Carry and manual changes

On explicit MVP generation for today's date, consider latest previous relevant pending/deferred/skipped item for each live eligible due root; create current-day row with `carried_from_id`, preserving snapshot and associating latest relevant source; old pending transitions to deferred in the same publication transaction. A manual selection/estimate/ordering is preserved within its day; carry across day uses prior choice if still suitable and budget allows and learner requested carry preservation (Phase 2 metadata). Otherwise treat as ranked carry with visible old choice. If historical date's plan receives a late owner outcome, apply direct link to original item and supersede exact obsolete duplicates, never double count. Carry after vacations examines latest relevant lineage, not one copy per missed day. User can explicitly add eligible due problem, reorder, override estimate/mode, defer, skip or restore according to existing PlanPatch. Any collective invalid change rejects transaction. Phase 2 supports analogous mixed edits with explicit `locked` flag, window selection and manual eligible discretionary block. Removing active work first requires owner-authorized skip/abandon, preserving evidence. Locks protect valid allocation but do not force stale activity to remain eligible. If a learner explicitly sets a budget lower than locked estimates and completed allocation, return 409 with required minimum and IDs; modification and deferral can be atomic. No hidden due-date edits.

### 7.4 Multiple study sessions and time measurement

MVP supports multiple owner review sessions on one plan/day, including ad hoc activity and resumption per owner rules; no new required session wrapper. Phase 2 adds optional `study_sessions` (learner grouping of activities with start/end/pause and optional planned window) and typed owner session links for actual accounting. Grouping records context, does not grade. Enforce at most one active grouping per user (explicit end/resume another), allow independent owner semantics (RE supports concurrent version-bound sessions; CM family guard prevents overlapping same-family assessment). Group wall time separate from active owner time; never add group elapsed to owner durations. Timing segments record UTC intervals, explicit pauses, linkage, source and confidence; report union of verified active intervals, clip to elapsed bounds, deduplicate owner reference and overlapping intervals. Where only owner aggregate is present, charge once to originating plan's execution accounting, and report calendar bucket at start with unknown split; do not infer exact distribution. Valid raw recorded seconds remain in authoritative owner. Track skipped/abandoned active time only when valid observed. No duplicate evidence for two grouping sessions or different browser tabs. If owner time cannot be verified, report known minutes and missing coverage; treat conservative estimates separately for headroom. Start claims current eligible item and version; completion/assistance use owner routes. User pauses and resumes grouping independently; owner test timeout/independence policy remains authoritative. No hard stop when allocated budget elapsed.

## 8. Workload forecasts and backlog recovery

### 8.1 Deterministic known workload (MVP)

Use current open due occurrences from active live roots and owner estimated baseline mode. For UTC evaluation time t and local daily bounds `[start_d,end_d)`, partition into (1) current overdue/due reviewed, (2) current estimated due, (3) scheduled future occurrences, by first eligible due instant `max(due_at,eligible_from_at)`. Count distinct opportunity ID, not plan rows. For future bucket d, `K_d=sum_{o: t<first_due(o), start_d<=first_due<end_d} estimate_o` seconds, plus current due backlog shown separately `Q_t=sum_{o: first_due<=t, open} estimate_o`. Preserve existing 1–90-day upcoming API semantics (current due instants only, not all future FSRS repetitions). An item's currently scheduled future review may disappear due to early grade, suspend/merge or new config projection; forecasts snapshot as-of and display this limitation. Estimated-workload counts and time distinguish reviewed/initial. For unfittable selected modes show overflow with owner default estimate, not arbitrary required time. Retention metrics denom uses RE §16 opportunity rules (including early closures and withdrawals), never forecasted or carried tasks.

### 8.2 Rolling scenario forecast (Phase 2)

Use seven days by default, optional 14/30/90-day advisory horizon; current day committed only. For each day use available active budget B_d, known arrivals K_d, carry backlog Q_d, generated new future reviews F_d (simulation only), and initial backlog I_d. Simulate daily allocation using the same priority/reservation and candidate eligibility; `Q_{d+1}=max(0,Q_d+K_d+F_d-H_d)` where H_d is estimated seconds cleared by eligible graded reviews. This simple workload balance approximation ignores mode substitutions; authoritative simulation enumerates occurrence IDs and removes on simulated completion. Initial count `I_{d+1}=max(0,I_d+J_d-N_d)` where J is new imported estimated roots scenario and N simulated first grades, including failed grades that initialize state. Failure may create short future intervals and more work. Never close a real occurrence as predicted completion. Absence of FSRS future repeats in known workload is explicit.

For varying future outcomes, clone current owner card/config in an isolated simulation adapter (`py-fsrs` pinned from RE), call grade transition on cloned state at simulated attempt instant with plausible outcome distribution from learner eligible outcomes and validated cohort prior; preserve independent scheduler behavior including prospective config, scheduler step and no fuzz where baseline requires. Simulated events have separate in-memory/forecast namespace with no source IDs masquerading as actual. Vary duration, adherence, skipped days, new learning/import load, current recall outcomes (calibrated only where evidence supports) and use fixed seed and 100 scenario runs as provisional Phase 2 default; use deterministic low/base/high scenarios when sample sparse. Owner FSRS predictions remain estimates, scenario quantiles are conditional on assumptions, not guarantees or ground-truth probability of completion. Include snapshot cutoff, version, scenario assumptions, conservative/median range and known schedule lane. Do not invent future source access or mastery-test eligibility; use current authorized availability bound and conditional practice completion assumptions. Forecasts are invalidated on material due/config/evidence/capacity changes; background regeneration uses dated manifest and does not affect real plan.

For each day compute demand ratio `rho_d = demand_seconds / max(1, available_seconds)` and weekly capacity margin `W - cumulative estimated demand` including carried backlog only once in horizon demand accounting. Compute cohort-level throughput `lambda_review` completed reviews/day, `lambda_initial` first grades/active day, backlog age distribution and overdue severity. Project recovery time under stable rates using `ceil(I / (lambda_initial - lambda_new_initial))` active days when net positive, else state unbounded under current assumptions. For general backlog, compare rolling estimated incoming demand and effective serviced work; if no positive margin, recovery infeasible without capacity/goal changes or different actual adherence. Offer user-adjusted budget, manual protected focus, appropriate revision-mode selection via owner, smaller import batch processing expectation and explicitly allowed goal reprioritization. Imported items remain due and visible regardless of batch display; no artificial due staggering/suspension/interval multiplication. Under sustained urgent burden initial assessments may starve; report daily streak with no initial progress, oldest age and projected net, then suggest user-choice protected allocation or additional time. Minimum-progress exception and within-band carry prevent avoidable starvation when feasible. Infeasibility cannot be eliminated by algorithm guarantees under insufficient capacity. Also report discretionary starvation streak for Phase 2 and allow explicit manual study block, never automatic policy violation.

Numerical forecast in minutes (simplified known demand, no new repetitions). Day 1 reviewed backlog 30, new known arrivals 20, capacity 40 → process 40, carry 10. Day 2 arrivals 25, capacity 30 → carry 5. Day 3 arrivals 15, capacity 30 → clear 20, carry 0, remaining capacity 10. If simulated new repetitions add 8 min each day, backlog becomes 18, 21, 14 respectively under same simplifying assumptions. Label latter as scenario forecast. For 500 imported items at 5 assessments/active day and no new imports, estimate 100 active days; at 5/day and 2 newly arriving/day, net 3/day yields ceil(500/3)=167 active days; if urgent permits 0/day on two of five weekly study days, effective initial baseline 3/day across active days before additions. A 30-min day with reserve 7.5 permits at least two 3-min assessments if no urgent and appropriate candidates, potentially ten if no established work. Expose actual initial count trajectory as observed. A vacation setting of zero capacity has no new daily plan; existing due states age and forecast carries pressure.

## 9. Weekly goals and interview readiness

Rolling horizon starts from learner local current date and week schedule (Monday default, configurable in Phase 2); use date-specific overrides and repeated weekly availability. Only advisory suggestions in future days, due eligibility and candidate novelty revalidated at actual day start. Plan future windows to absorb expected spikes, protect availability chosen by learner, and avoid loading new work when forecast indicates retention pressure. Weekly allocation can choose target concept coverage/assessment milestones and recommend study budget changes without materializing future daily committed items. Every morning recompute with current observations; weekly settings do not retroactively rewrite day budget or history. Use consistent local-date cohort windows for report, UTC instants for evidence.

Interview deadline as AR §8.3: `delta=max(0,target_date-today)` days; `rho=clamp((60-delta)/60)` or zero when no date; leaf weight `G_c=clamp(b_c*(.75+.25*rho)+.25*rho*g_c)`, `b_c` role/curriculum relative importance and `g_c` supported weakness or transfer need. Unknown skill gets diagnostic signal, not fabricated weakness. Consume versioned goal vector and U from AR; planner does not apply formula twice. For interview in 10 days, rho=.8333. Example b=.8 and gap=.6 yields `.8*(.75+.208333)+.125=.891667`. Prioritize relevant independent variations and prerequisite remediation, retain eligible due policy and avoid expanding advanced nonessential topics under deadline. No promise of interview pass. Readiness summary uses weighted assessed coverage and relevant independent novel success with confidence/denominators/freshness per CM and AR, alongside recent independent recall and remaining practice time.

Illustrative capacity calculation: deadline 10 days, budget schedule 6 days × 60=360 min, known/median forecast retention 170/210 min (range shown), discretionary estimate 150 min base. If 12 relevant required leaves have only 4 assessed and 8 representative 25-min diagnostics would require 200 min before remediation, disclose at least 50-min deficit under base plus uncertain additional practice; recommend learner choose fewer target leaves, increased feasible time or longer horizon. Do not infer mastery completion from planned tasks. Forecast achievable attempts and assessed coverage opportunities conditional on eligible distinct families, durations, existing gate evidence and outcomes. A leaf needs CM's minimum evidence/family/independence/transfer gates, so tests alone may not unlock mastery. Example goal of 4 additional mastered leaves in a week with 120 discretionary minutes and 8 required 20-min qualifying tests (160 min) is already capacity-infeasible by conservative lower bound and other evidence may be needed. If no candidate exists, report source or eligibility shortfall rather than suggesting unavailable items.

Weekly report shows date/calendar and coverage, scheduled vs actual time (known timing share), due opportunities/completions/independent recall per RE, overdue and initial backlog trend, mode distribution and estimate accuracy, verified vs asserted solves, independent checkpoint success and novel transfer count, assessed/mastered leaves and weighted goal coverage using same CM config or labeled version comparison, family diversity, repeated mistakes, protected/manual choices, utilization and missed days, forecast ranges and three evidence-based actions. Avoid causal statements from observational progress. Share private data only under existing consent/authorization. A learner can adjust next week's capacity, rest days and goal priorities; suggestions are inputs to subsequent generation.

## 10. Persistence and database design

All schema below is a **proposed additive migration design**. Approved 001–005 migrations, OpenAPI and existing docs remain authoritative. No migration is applied by this design. Phase 1 normal entrypoints remain compatible; optional new audit tables can land as a follow-on to baseline schema before MVP release. Phase 2 migrations depend on CM and AR owner tables; order migrations after their FK dependencies, avoiding cycles with deferred FKs added after both table creations. Use PostgreSQL UUIDs, `timestamptz`, date, checked finite numeric/fixed-point values; integers seconds; same-user composite keys. Existing `daily_plans` UQ(user_id,local_date), timezone, 60–86400 budget, version and `plan_items` UQ(plan_id,user_problem_id), UQ(plan_id,position) deferred, typed mode/status, direct completion event unique and version FK unchanged. Baseline `review_sessions.plan_item_id` still references owned same-problem legacy item. Baseline `due_work_occurrences` uniqueness and authoritative review history retain their semantics. Legacy plan order is zero-based; mixed order uses common zero-based positions. Source outcome and opportunity FKs are authoritative. No direct planner writes to owner state.

### 10.1 Additive tables and constraints

Notation `owned` means `user_id NOT NULL REFERENCES users ON DELETE CASCADE`, `UNIQUE(user_id,id)`, tenant RLS and composite FK. For every FK to owned record use `(user_id,id)` or stronger compound relation that includes plan/problem/family where needed. For shared reviewed catalog/config use immutable shared reference and permission check. All nonnull refs required unless `?`. `version` starts 1 positive. All time/quantity range checks use finite integer/decimal types. All mutable owner references validated under locks.

| Phase/Table | Columns and keys | Constraints, semantics and indexes |
|---|---|---|
| 1 `planning_policy_configs` (shared immutable) | id UUID PK, config_version text, policy jsonb, algorithm/package versions, coefficient quantization, hash bytea UQ, created_at | canonical verified config, no raw learner data, read roles only; RE config referenced separately in manifests |
| 1 `plan_versions` (owned immutable) | id, plan_id, plan_version bigint, as_of, local_date, timezone, budget_seconds, config_id, trigger, input_digest, input_manifest jsonb, snapshot jsonb, created_at | UQ(plan_id,plan_version), owned FK to plan; immutable snapshot with ordered item summaries, budgets, prior version and decision IDs; CHECK positive version/budget range/JSON object; index(user_id,plan_id,plan_version DESC) |
| 1 `plan_allocation_decisions` (owned immutable) | id, plan_version_id, position?, revision_item_id?, practice_item_id? (Phase 2 add FK/column), safe logical candidate token?, lane, selected bool, reason_code, estimate_seconds?, recommended_mode?, actual_mode?, score_snapshot jsonb, input_ref jsonb | owner references, selected implies position and exactly one typed item; unselected decisions may have safe candidate token, position null; UQ(plan_version_id,position) for selected; estimates >0 if present; index(user_id,plan_version_id,selected) |
| 1 `planning_invalidations` (owned) | id, plan_id?, source_kind, source_id, source_version, logical_key, observed_at, status pending/processed, processed_at?, safe_reason | UQ(user_id,logical_key), partial index(user_id,observed_at) where pending; transactionally enqueue/coalesce using durable jobs; typed owner event verification, not a substitute grade |
| 2 `study_calendar_settings` (owned) | id,user_id UQ, timezone_source, weekly_budget_seconds?, week_start int 1–7, auto_replan bool, planning_window_days, version | weekly budget [0,604800], horizon range, explicit settings changes; default same existing preference timezone |
| 2 `study_day_availability` (owned) | id, local_date, timezone_snapshot, budget_seconds, rest_day bool, overridden bool, version | UQ(user_id,local_date); range [0,86400], budget zero iff rest_day; not a daily plan; immutable historical plan timezone unaffected |
| 2 `study_availability_windows` (owned) | id, availability_id, start_at, end_at, position | check end>start; UQ(availability_id,position); contiguous UTC within date bounds, nonoverlap and total capacity enforced under parent lock, index(user_id,availability_id,start_at) |
| 2 `practice_plan_items` (owned, CM contract) | id, plan_id, user_problem_id?, candidate_problem_id?, target_concept_id?, family_ref?, kind practice/mastery_test/diagnostic, status, estimate_seconds, reason, manual_override, carried_from_id?, episode_id?, test_id?, result_id?, version, intent_code?, recommendation_item_id?, eligibility_digest?, created_at, updated_at | same owner+plan, positive estimate, one qualifying completion link, family/identity uniqueness on active assignments, target and candidate visibility controlled; completed iff kind-valid owner result: ordinary/diagnostic authoritative completed episode/checkpoint, mastery test matching valid result; no FSRS event field; index(user_id,plan_id,status), index(user_id,family_ref,status), UQ nonnull test_id/result_id and direct ordinary episode_id with partial index; recommendation links owned |
| 2 `phase2_plan_order` (owned, CM contract) | user_id, plan_id, position, revision_plan_item_id?, practice_plan_item_id? | PK surrogate or equivalent child uniqueness, CHECK exactly one child, UQ(plan_id,position) DEFERRABLE INITIALLY DEFERRED, UQ(revision_plan_item_id), UQ(practice_plan_item_id), same owner and same plan composite child FKs; index(user_id,plan_id,position); verify order completeness and contiguous positions under plan lock |
| 2 `plan_item_controls` (owned) | id, plan_id, revision_item_id? xor practice_item_id?, locked bool, window_id?, reserved_start_at?, scheduled_end_at?, manual_origin?, version | one row per item, owned same-plan FKs, interval pair null together/end>start, user lock independent from derived active, never bypass eligibility; index(user_id,plan_id) |
| 2 `study_sessions` (owned) | id, plan_id?, local_date, timezone, window_id?, status active/paused/ended/abandoned, started_at, ended_at?, version | one active grouping per user via partial unique, terminal iff ended, check times and same owner; indexes(user_id,started_at DESC,id), (user_id,plan_id) |
| 2 `study_session_activities` (owned) | id, study_session_id, review_session_id? xor practice_episode_id?, linked_at, source_version, plan_item_refs? typed | exactly one owner ref, each owner session/episode appears at most once across groupings (an explicit resume uses same grouping/owner), same-owner FK, index(user_id,study_session_id) |
| 2 `study_time_segments` (owned) | id, session_activity_id, start_at, end_at, observed_seconds, timing_source, logical_key, source_version | UQ(user_id,logical_key), positive span, 0≤observed≤elapsed; admissible nonoverlap and owner source verification, index(user_id,session_activity_id,start_at); append correction rather than overwrite raw source |
| 2 `planning_forecast_runs` (owned) | id, as_of, horizon_days, timezone, input_digest, policy_config_id, source_watermarks jsonb, assumptions jsonb, seed?, status, job_id?, created_at, expires_at, version | checked status/horizon, UQ(user_id,input_digest) for same semantic requested run when reusable, indexes(user_id,created_at DESC), (user_id,job_id) |
| 2 `planning_forecast_days` (owned) | id, forecast_run_id, local_date, budget_seconds, known_review_seconds, initial_due_count, p10/p50/p90 workload_seconds, p50_remaining_backlog, p50_discretionary_seconds, scenario_summary jsonb | UQ(forecast_run_id,local_date), nonnegative seconds/counts, ordered quantiles, no grade links; index(user_id,forecast_run_id,local_date) |
| 2 `planning_weekly_reports` (owned, optional cache) | id, week_start_date, timezone, as_of, input_digest, report_payload, policy_config_id, source_watermarks, created_at | UQ(user_id,week_start_date,input_digest), immutable, index(user_id,week_start_date DESC); derive from owner ledger and plan snapshots |

For ordinary practice completion `result_id` may refer to an owner final checkpoint when resolved; create typed `practice_checkpoint_id` and `mastery_test_result_id` mutually exclusive as physical implementation, preserve CM `result_id` logical projection, ensure matching episode/test. Use a same-owner direct episode terminal link even when no checkpoint eligible for mastery (actual evaluated attempt). Explicit completed status requires completed episode and evaluated authoritative result as required by CM; abandoned/non-evaluated stays deferred/skipped. Test result can record evaluated failure or assisted result without independent qualification; no duplicate direct link. Unique test/episode resource association is scoped to direct linkage; same activity carry across dates does not clone active episodes, old linkage preserved as history while fresh candidate only if valid. For unique direct resource keys on active/current rows use checked FK plus partial uniqueness on nonnull direct link where applicable; carry of an unopened reserved resource either releases and creates fresh owner reservation or transfers it transactionally to current plan and records source lineage; never attach both items. Candidate physical columns distinguish private library root vs shared catalog identity; verify equivalence when both present per CM. Family token internal only; `family_ref` uses typed/versioned family mapping reference per CM. `candidate_problem_id` may be opaque at API, internal real ID authorized server side. `target_concept_id` withheld for tests. `recommendation_item_id` refers to AR persisted item, and owner acceptance route claims exact candidate. Use user-level family guard as CM dictates across owner active sessions and planned active family; per-day partial indexes and scoped owner lock protect plan duplicates. Distinct due review family overlap allowed. Carry source FK checks same owner, strictly earlier local date, no cycles, and compatible root/intent or explained replacement. For revision row baseline FK `(user_id,carried_from_id)` plus service check root/schedule lineage. Snapshot manifest stores only needed candidate IDs, eligibility/exclusion/duration source versions, stable rank and safe metrics, not code/editorials or private prompt. Test protected data in server-only manifest with restricted access and redaction; exports/account deletion obey owner and rights policy.

### 10.2 SQL shape and transactional invariants

Illustrative essential additive DDL (full executable Alembic migration follows implementation gates):

```sql
-- Phase 1 additive audit table, dsa schema under migration owner
CREATE TABLE planning_policy_configs (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), config_version text NOT NULL,
 policy jsonb NOT NULL CHECK (jsonb_typeof(policy)='object'),
 algorithm_versions jsonb NOT NULL CHECK (jsonb_typeof(algorithm_versions)='object'),
 hash bytea NOT NULL UNIQUE, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE plan_versions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
 plan_id uuid NOT NULL, plan_version bigint NOT NULL CHECK(plan_version>0),
 as_of timestamptz NOT NULL, local_date date NOT NULL, timezone text NOT NULL,
 budget_seconds integer NOT NULL CHECK(budget_seconds BETWEEN 60 AND 86400),
 config_id uuid NOT NULL REFERENCES planning_policy_configs,
 trigger text NOT NULL, input_digest bytea NOT NULL,
 input_manifest jsonb NOT NULL CHECK(jsonb_typeof(input_manifest)='object'),
 snapshot jsonb NOT NULL CHECK(jsonb_typeof(snapshot)='object'),
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(user_id,id), UNIQUE(plan_id,plan_version),
 FOREIGN KEY(user_id,plan_id) REFERENCES daily_plans(user_id,id)
     DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX plan_versions_owner_idx ON plan_versions(user_id,plan_id,plan_version DESC);
ALTER TABLE plan_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE plan_versions FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_scope ON plan_versions
 USING(user_id=dsa.current_user_id()) WITH CHECK(user_id=dsa.current_user_id());

-- Phase 2 after creating practice_plan_items with UNIQUE(user_id,plan_id,id)
ALTER TABLE plan_items ADD CONSTRAINT plan_item_owner_plan_key UNIQUE(user_id,plan_id,id);
CREATE TABLE phase2_plan_order (
 user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
 plan_id uuid NOT NULL, position integer NOT NULL CHECK(position>=0),
 revision_plan_item_id uuid, practice_plan_item_id uuid,
 CHECK(num_nonnulls(revision_plan_item_id,practice_plan_item_id)=1),
 UNIQUE(plan_id,position) DEFERRABLE INITIALLY DEFERRED,
 UNIQUE(revision_plan_item_id), UNIQUE(practice_plan_item_id),
 FOREIGN KEY(user_id,plan_id) REFERENCES daily_plans(user_id,id) DEFERRABLE INITIALLY DEFERRED,
 FOREIGN KEY(user_id,plan_id,revision_plan_item_id) REFERENCES plan_items(user_id,plan_id,id)
     DEFERRABLE INITIALLY DEFERRED,
 FOREIGN KEY(user_id,plan_id,practice_plan_item_id) REFERENCES practice_plan_items(user_id,plan_id,id)
     DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX phase2_plan_order_owner_idx ON phase2_plan_order(user_id,plan_id,position);
```

Enable and FORCE RLS on every new owned table with tenant policy like above, no bypass role, grant least required privileges to existing dsa_api/dsa_worker and deletion/export through approved roles. Shared config tables read-only to app, migration/policy pipeline writes immutable versions. Grant INSERT/SELECT only on immutable plan audit records for normal runtime; controlled deletion using baseline account workflow/cascade. SQL CHECK cannot enforce multirow budget, current owner eligibility or all order relationships, so domain transaction locks parent plan and checks summed C+pending≤B, uniqueness/status/linkage and order, plus a deferred cross-table constraint trigger for mixed order completeness and same owner result/status consistency. Audit inserts in same transaction by plan version; account deletion freezes work and cascades data; worker uses tenant context and fencing. Add indexes for child FKs and deletion, RLS scope; assess query plans before partition. Existing data backfill Phase 2 order from revision positions (stable by position,id) under per-plan lock; no new practice rows for old reviews. Plan_versions historical migration seeds only current snapshot per existing plan with `legacy_imported` flag and unknown original decision inputs (cannot reconstruct missing history); future snapshots exact. Roll out schema compatible then dual-write/validate then phase-gated client. No destructive enum alterations to MVP.

```mermaid
erDiagram
  USERS ||--o{ DAILY_PLANS : owns
  DAILY_PLANS ||--o{ PLAN_ITEMS : revision
  DAILY_PLANS ||--o{ PRACTICE_PLAN_ITEMS : practice
  DAILY_PLANS ||--o{ PLAN_VERSIONS : snapshots
  PLANNING_POLICY_CONFIGS ||--o{ PLAN_VERSIONS : configures
  PLAN_VERSIONS ||--o{ PLAN_ALLOCATION_DECISIONS : records
  DAILY_PLANS ||--o{ PHASE2_PLAN_ORDER : orders
  PLAN_ITEMS ||--o| PHASE2_PLAN_ORDER : revision_child
  PRACTICE_PLAN_ITEMS ||--o| PHASE2_PLAN_ORDER : practice_child
  USER_PROBLEMS ||--o{ PLAN_ITEMS : root
  PLAN_ITEMS o|--o{ REVIEW_SESSIONS : links
  REVIEW_SESSIONS ||--o| REVIEW_EVENTS : grades
  REVIEW_EVENTS o|--o| PLAN_ITEMS : completes
  PRACTICE_PLAN_ITEMS o|--o| PRACTICE_EPISODES : direct
  PRACTICE_EPISODES ||--o| MASTERY_TESTS : assesses
  MASTERY_TESTS ||--o| MASTERY_TEST_RESULTS : result
  MASTERY_TEST_RESULTS o|--o| PRACTICE_PLAN_ITEMS : completes
  DAILY_PLANS o|--o{ STUDY_SESSIONS : groups
  STUDY_SESSIONS ||--o{ STUDY_SESSION_ACTIVITIES : includes
  STUDY_SESSION_ACTIVITIES ||--o{ STUDY_TIME_SEGMENTS : measures
  USERS ||--o{ STUDY_DAY_AVAILABILITY : budgets
  STUDY_DAY_AVAILABILITY ||--o{ STUDY_AVAILABILITY_WINDOWS : contains
  USERS ||--o{ PLANNING_FORECAST_RUNS : owns
  PLANNING_FORECAST_RUNS ||--o{ PLANNING_FORECAST_DAYS : projects
```

## 11. Dates, consistency and concurrency

Resolve learner-local date from server UTC now and current IANA timezone. A persisted daily plan keeps creation timezone, date and budget snapshot; uniqueness is `(user_id,local_date)` even after timezone travel. On date collision return existing plan for same key, with historical timezone label; no second plan. New timezone affects current date resolution and future plans; past due instants remain absolute. Compute local bounds using midnight-to-next-midnight converted to UTC, half-open `[start,end)`; never add 24h blindly. Spring DST day can be 23 hours and autumn 25. Explicit local times falling into nonexistent/ambiguous DST periods require correction or offset/fold choice (validate timezone round trip); store UTC windows. A session crossing midnight stays linked to its originating plan, result uses actual owner instant. Calendar reports can split verified active segments at boundaries with no double count, while originating plan retains full direct resource timing for historical allocation; aggregate time reports use calendar buckets, not sum of overlapping plan attribution. Unknown aggregate-only timing bucket at start is labeled approximate. No automatic carry of active session across midnight; wait for owner terminal or retain active linkage and reserve relevant available time separately on new day when known. Late completion reconciles eligible duplicate from exact schedule version. Travel to previous date can reselect existing date without altering historical timezone; only current learner-local key editable, historical snapshot versions remain immutable. If no eligible current-date plan show 404 `PLAN_NOT_GENERATED`. Break/vacation days simply absent or Phase 2 rest flag; first return shows true backlog. No synthesized missing-day plans or fake grades.

Use existing database API lock order: account shared and active check, profiles/jobs as applicable, affected learner problem IDs sorted, revision states, owner session/test/practice/family guards under the documented CM lock order, then daily plan row(s) sorted and items, then recommendation projection association if required. Never hold plan lock while calling owner service that needs earlier locks. Read IDs and snapshot under short read tx, compute outside locks, acquire original ordered owner locks and publication lock, recompute relevant eligibility/versions and CAS. Baseline row-level locking and READ COMMITTED with retry on serialization/deadlock, bounded retries [9–10]. For generation lock unique day identity with insert-on-conflict and validate same semantic requested date/budget, avoid two current plans. Use tenant-scoped row locks; serialize operations modifying same plan via version. For full-pool freshness, owner watermark/generation token from relevant modules (account preferences, plan, retention changes, CM evidence cut and rights, AR run) must be revalidated at publication. Candidate version validation guarantees eligibility, even if unrelated event changes ranking; if source watermark drift changes protected lane/candidate order, discard and recompute. Gate current-day resolution/time-zone and expiry on commit. Capture a due boundary deadline or recompute when now crosses next due instant during calculation. One snapshot timestamp per run, never imply future reviews were due at generation. Revalidate chosen candidates atomically before persist; if conflicts, leave stale pending/deferred according to owner lifecycle, or bounded retry. Test assignment/acceptance uses owner reservation atomically or existing AR outbox+unique accept operation if separate tx; no visible accepted activity until confirmed. If async failure discard tentative resource only via owner cancellation, respecting exposure and independence. Revise plan in same transaction as owner outcome where baseline requires; Phase 2 inbox reconciles projection idempotently and captures watermark, not duplicate source result.

```mermaid
sequenceDiagram
  actor U as Learner
  participant P as Planning API
  participant R as Retention owner
  participant A as Recommendation owner
  participant M as Mastery owner
  participant DB as PostgreSQL
  U->>P: Generate or regenerate (key, version)
  P->>R: Snapshot due lane and policy
  opt Phase 2 with residual capacity
    P->>A: Ranked eligible activity DTO
    A->>M: Eligibility and mastery cut
  end
  P->>P: Allocate and verify exact capacity
  P->>DB: Lock owner resources then plan, check snapshots
  P->>DB: Persist ordered items, plan version, audit, idempotency
  DB-->>P: Commit
  P-->>U: Plan and ETag
  U->>R: Start and grade review with plan item
  R->>DB: Owner grade, state, occurrence and direct link
  DB-->>R: Commit
  R-->>U: Outcome and next due
  opt Phase 2 practice
    U->>M: Start selected candidate through owner
    M->>DB: Revalidate novelty and reserve, checkpoint/result
    DB-->>P: Owner notification for plan reconciliation
  end
  U->>P: Regenerate or receive opt-in update
```

## 12. API contracts

Base `/api/v1`; existing OpenAPI JSON is authoritative for Phase 1, including names, validation, ETags, error envelope, no-store, idempotency and cursor semantics. Endpoints current date only for generation/edit, past GET supported. `Idempotency-Key` UUID on mutations creating/triggering work; baseline PATCH uses If-Match. All authenticated state mutations require `X-CSRF-Token` per existing contract; new Phase 2 routes inherit it. Strong `If-Match` on required mutations, 412 stale version and 428 missing required precondition. Multi-item changes atomic. 409 conflicts include `PLAN_BUDGET_CONFLICT`, `PLAN_ACTIVITY_STALE` (new Phase 2 code), `PLAN_NOT_CURRENT`, `PLAN_DUPLICATE`, `IDEMPOTENCY_KEY_REUSED`, `REQUEST_IN_PROGRESS`; the existing OpenAPI error envelope accepts code string, actual MVP error codes follow its contract. 404 missing/inaccessible, 422 validation, 429/503 retry details; `application/problem+json`. No cross-user IDs, protected candidate identity in errors or unredacted cursors. UTC ISO instants, YYYY-MM-DD keys, UUID strings, unknown nulls, omitted PATCH unchanged, reject unknown request fields. `Cache-Control: no-store` on authenticated responses. Collection `{items:[],next_cursor:null}`, opaque cursor binds tenant, snapshot and sort, limit 1–100 default 50. Plan item lists bounded by time budget and distinct eligible IDs; historical terminal rows may increase, use new cursor for immutable versions/overflow collections. No in-place changes to existing wire enums. Success ETags carry the resource version; quoted version strings below are illustrative and must match the existing common ETag implementation. APIs below additive for Phase 2 unless explicitly labeled MVP.

### 12.1 MVP exact projection and examples

| Route | Request | Result |
|---|---|---|
| GET /plans/today | none | 200 Plan or 404 PLAN_NOT_GENERATED |
| GET /plans/{date} | date | 200 Plan + ETag |
| POST /plans | `local_date?`, `budget_seconds?` | 201 Plan + Location, or 200 existing for same intent |
| POST /plans/{date}/regenerate | `budget_seconds?`, If-Match, key | 200 Plan + ETag |
| PATCH /plans/{date} | budget_seconds?, item_changes?, If-Match | 200 Plan + ETag |
| GET /plans/{date}/overflow | approved pagination | 200 collection DueProblem omitted from active plan |

POST /plans with `Idempotency-Key: 11111111-1111-4111-8111-111111111111` on local date 2027-01-15:

```json
{"local_date":"2027-01-15","budget_seconds":1800}
```

201 `Location: /api/v1/plans/2027-01-15`, `ETag: "1"`; complete illustrative MVP Plan response (one eligible selected, others overflow because no suitable fitting mode/terminal same-day exclusions, with backlog count observed):

```json
{
 "id":"10000000-0000-4000-8000-000000000001",
 "local_date":"2027-01-15","timezone":"Asia/Kolkata","budget_seconds":1800,
 "completed_estimated_seconds":0,"pending_estimated_seconds":1800,
 "remaining_budget_seconds":0,"actual_completed_seconds":0,
 "overflow":{"count":2,"estimated_seconds":360},"unassessed_backlog_count":1,
 "items":[{"id":"10000000-0000-4000-8000-000000000002",
 "problem_id":"10000000-0000-4000-8000-000000000003","status":"pending","position":0,
 "recommended_mode":"full","actual_mode":"full","estimated_seconds":1800,
 "manual_override":false,"carried_from_id":null,"completed_event_id":null,
 "reason":"relearning_due","version":1}],"version":1
}
```

Example PATCH with `If-Match: "1"` (mode override allowed, position zero valid):

```json
{"budget_seconds":1200,"item_changes":[{"item_id":"10000000-0000-4000-8000-000000000002","actual_mode":"deep","estimated_seconds":600,"position":0}]}
```

200 example response after manual edit; no automatic reallocation on PATCH unless explicit regeneration:

```json
{"id":"10000000-0000-4000-8000-000000000001","local_date":"2027-01-15","timezone":"Asia/Kolkata","budget_seconds":1200,"completed_estimated_seconds":0,"pending_estimated_seconds":600,"remaining_budget_seconds":600,"actual_completed_seconds":0,"overflow":{"count":2,"estimated_seconds":360},"unassessed_backlog_count":1,"items":[{"id":"10000000-0000-4000-8000-000000000002","problem_id":"10000000-0000-4000-8000-000000000003","status":"pending","position":0,"recommended_mode":"full","actual_mode":"deep","estimated_seconds":600,"manual_override":true,"carried_from_id":null,"completed_event_id":null,"reason":"manual_override","version":2}],"version":2}
```

POST regenerate request `{"budget_seconds":1200}` with `If-Match: "2"` and new key keeps manual item and fills eligible capacity; GET returns same plan representation with live obsolete reconciliation only. PATCH `item_changes` supports baseline add (`problem_id`,`action":"add"` with optional mode, estimate, position), item restore/defer/skip or mode/order/estimate changes; add/restore must remain due. `actual_mode` request is optional but, when present, must be one of quick, deep or full (non-null). Reorder manual override persists. Validate examples against actual schema including nullable fields and positions. Overflow uses current eligible backlog counts and estimates (include same-day terminal root when new due), excluding active plan items. Past GET retains historical budget and date, representation may use source reconciliation and clearly current backlog in MVP according to DB; immutable plan_version snapshot preserves original overflow. Following grade response, read plan item status/completed_event_id from owner-authoritative linkage and actual independent timing.

### 12.2 Phase 2 mixed activity successor

Honor CM proposed `GET/PATCH /plans/{date}/activities`. Use separate Phase 2 endpoint for mixed generation, audit, calendars, forecasts and grouping, negotiated feature flag/contract revision `planning.v2`. Legacy clients continue `/plans` revision-only projections; on a mixed plan legacy revision-only positions remain contiguous among revision items in mixed relative order and summary arithmetic remains revision-only representation (daily budget is same). Global capacity validates all mixed items on any mutation; if legacy request conflicts with protected mixed work return existing 409 envelope. Legacy regeneration preserves valid existing mixed practice assignments as protected during legacy operation and never creates practice implicitly; revision selection uses remaining global capacity. Legacy overflow remains revision due only; mixed route exposes full unified budget and overflow. Link and order updates committed atomically. Phase 2 client uses mixed endpoints for all mixed edits and allocation, avoids presenting revision-only remaining capacity as unified. Legacy same-date generation returns existing plan projection as baseline. Historical plan snapshots include contract version and safe redaction.

| Route | Request | Success |
|---|---|---|
| GET /plans/{date}/activities | none, version negotiated | 200 MixedPlan + ETag |
| POST /plans/{date}/activities/generate | budget_seconds?, allowed_kinds?, async?, optional window IDs, key; If-Match required when plan exists | 201 if created, 200 if updated, 202 Job + Location if queued |
| PATCH /plans/{date}/activities | optional budget_seconds, item_changes, order, window IDs, If-Match | 200 MixedPlan + ETag |
| GET /plans/{date}/versions | limit,cursor | 200 collection version summaries sorted version DESC |
| GET /plans/{date}/versions/{version} | version int | 200 safe immutable snapshot |
| GET /plans/{date}/activities/overflow | kind?,limit,cursor | 200 safe excluded/unallocated collection |
| GET/PATCH /study-calendar | weekly_budget_seconds?,week_start?,auto_replan?,default_daily_seconds?, If-Match for PATCH | 200 calendar settings/version |
| GET/PATCH /study-calendar/{date} | budget_seconds?,rest_day?,windows? [{start_at,end_at}], If-Match for PATCH existing | 200 availability/version (current or future) |
| POST /planning/forecasts | horizon_days?, start_date? current, scenario profile?, key | 202 Job or 200 cached current forecast |
| GET /planning/forecasts/{id} | — | 200 Forecast |
| GET /planning/weekly-reports/{week_start} | date | 200 report |
| POST /study-sessions | plan_id?,window_id?, key | 201 StudySession + ETag |
| PATCH /study-sessions/{id} | action pause/resume/end/abandon, If-Match | 200 StudySession |
| POST /study-sessions/{id}/activities | typed existing review_session_id or practice_episode_id, key | 201 link or 200 equivalent; owner start separate |

For create of availability use PATCH If-Match `"0"` as explicit create-if-absent convention in new contract (or initial GET returns default virtual version 0); subsequent version ≥1. Dates current/future only, rest flag enforces zero calendar budget; do not silently cancel existing current plan, return conflict when a current date has protected/committed work and require explicit plan disposition. One current day plan generation may accept allowed category filter, never suppress required due lane except explicit individual manual learner action; mastery test is eligible only with uninterrupted capacity and owner novelty. PATCH mixed ItemChange discriminated by `kind` (`revision`, `practice`, `diagnostic`, `mastery_test`) plus `item_id` for existing; actions `defer|restore|skip|lock|unlock` and allowed mode/estimate/window/position where applicable; add uses owned `problem_id` and eligible due for revision or opaque `recommendation_item_id` for practice/test owner acceptance. Reorder optional order list includes each existing item once, no conflict with simultaneous per-item positions; full list checked under lock and preserves active anchors. Manual addition requires budget. Test estimate/window change only if owner-approved constraint and full assessment fits. Mode absent for practice/test. Response items discriminated `revision` with nested exact PlanItem; other kinds have id, safe intent, status, owner-link state, estimate, manual, locked, position, carry, version and safe reason. Test candidate ID/target/URL withheld until CM start, even in snapshot and forecast. Owner activity start/grade/assist/complete routes unchanged; no planner complete endpoint. For plan revision linking use existing review-session `plan_item_id`; practice/test CM owner routes accept matching plan link with internal reserved candidate argument and safe resource return per CM/AR.

Example mixed generation (`If-Match: "2"`, key) with 60 min and two study windows already registered:

```json
{"budget_seconds":3600,"allowed_kinds":["practice","diagnostic","mastery_test"],"async":false}
```

200 `ETag: "3"`, complete example with one due deep recall completed, one protected eligible practice, one unseen test planned (indivisible, separate window):

```json
{
 "id":"10000000-0000-4000-8000-000000000001","local_date":"2027-01-15","timezone":"Asia/Kolkata","budget_seconds":3600,"version":3,"contract_version":"planning.v2",
 "as_of":"2027-01-15T04:30:00Z","policy_version":"planning.v1",
 "completed_estimated_seconds":600,"pending_estimated_seconds":2700,"remaining_budget_seconds":300,
 "actual_completed_seconds":540,"execution_remaining_seconds":300,"actual_timing_complete":true,
 "overflow":{"revision_count":0,"revision_estimated_seconds":0,"practice_unallocated_count":2,"practice_unallocated_estimated_seconds":2100,"excluded_count":1,"truncated":false},"unassessed_backlog_count":0,
 "optimizer":{"status":"optimal","utility":0.9,"pool_count":4,"gap":0.0,"reason":"OBJECTIVE_MAXIMIZED"},
 "items":[
  {"kind":"revision","position":0,"locked":false,"window_id":null,"revision":{"id":"10000000-0000-4000-8000-000000000002","problem_id":"10000000-0000-4000-8000-000000000003","status":"completed","position":0,"recommended_mode":"deep","actual_mode":"deep","estimated_seconds":600,"manual_override":false,"carried_from_id":null,"completed_event_id":"10000000-0000-4000-8000-000000000004","reason":"due_review","version":3}},
  {"kind":"practice","id":"20000000-0000-4000-8000-000000000001","position":1,"intent":"weak_concept","status":"pending","estimate_seconds":1200,"manual_override":true,"locked":true,"window_id":"30000000-0000-4000-8000-000000000001","carried_from_id":null,"episode_id":null,"test_id":null,"result_id":null,"reason":"MANUAL_OVERRIDE","version":1,"title":"Authorized practice activity"},
  {"kind":"mastery_test","id":"20000000-0000-4000-8000-000000000002","position":2,"intent":"transfer_assessment","status":"pending","estimate_seconds":1500,"manual_override":false,"locked":false,"window_id":"30000000-0000-4000-8000-000000000002","carried_from_id":null,"episode_id":null,"test_id":null,"result_id":null,"reason":"INDEPENDENT_ASSESSMENT","version":1,"title":"Unfamiliar assessment"}
 ]
}
```

Mixed execution remaining field is additional automatic headroom after planned work, `max(0,min(planned remaining, raw execution remaining after all pending commitments))`; in example actual 540+2700=3240, raw 360, min 300. Optimizer utility example is the discretionary model objective, excluding protected manual practice; the test utility .82 plus coverage .08 yields .90. Public optimizer metrics for tests are aggregate safe; suppress if they would reveal protected choice. Pool count here includes four eligible options (two selected including one protected, two unallocated) with one additional excluded; the solver manifest distinguishes protected and discretionary pool counts. UI reason remains generic for a test.

PATCH `/plans/2027-01-15/activities` with `If-Match: "3"`:

```json
{"item_changes":[{"kind":"practice","item_id":"20000000-0000-4000-8000-000000000001","action":"unlock"},{"kind":"practice","item_id":"20000000-0000-4000-8000-000000000001","action":"defer"}],"budget_seconds":3000}
```

Multiple changes for same ID in a patch may be combined only as explicit compatible ordered unlock+defer; treat as one atomic mutation (otherwise duplicate incompatible changes reject). Response is full MixedPlan with version 4 and changed practice deferred, pending 1500 and remaining 900. The manual item remains in historical order. If budget reduced without unlock/defer to 1500 while completed+manual=1800, return:

```json
{"type":"urn:dsa:error:plan-budget-conflict","title":"Allocated work exceeds capacity","status":409,"code":"PLAN_BUDGET_CONFLICT","request_id":"req_plan_42","detail":"Completed and protected work requires at least 1800 seconds.","current_version":3}
```

For forecast request `{"horizon_days":7}` asynchronously:

```json
{"job_id":"40000000-0000-4000-8000-000000000001","status":"queued","resource_type":"planning_forecast","resource_id":"40000000-0000-4000-8000-000000000002"}
```

202 with `Location: /api/v1/jobs/40000000-0000-4000-8000-000000000001` (new planning job envelope/status type negotiated, preserve existing Job schema for MVP). Forecast response example abridged to horizon 1 for complete one-day payload; supported horizon 1–90, default 7:

```json
{"id":"40000000-0000-4000-8000-000000000002","as_of":"2027-01-15T04:30:00Z","timezone":"Asia/Kolkata","horizon_days":1,"status":"ready","policy_version":"planning.v1","assumptions":{"scenario_count":100,"seed":42,"attendance":"configured","forecast_kind":"conditional_simulation","timing_coverage":"partial"},"days":[{"local_date":"2027-01-15","budget_seconds":3600,"known_review_seconds":1500,"initial_due_count":5,"p10_workload_seconds":1800,"p50_workload_seconds":2400,"p90_workload_seconds":3300,"p50_remaining_backlog_seconds":0,"p50_discretionary_seconds":1200}],"version":2}
```

Date availability update request `{"budget_seconds":3600,"rest_day":false,"windows":[{"start_at":"2027-01-15T04:30:00Z","end_at":"2027-01-15T05:00:00Z"},{"start_at":"2027-01-15T12:00:00Z","end_at":"2027-01-15T12:30:00Z"}]}`; response includes `local_date`, timezone, owned id/version, budget, rest_day, windows with IDs and UTC times. Study session start request `{"plan_id":"10000000-0000-4000-8000-000000000001","window_id":"30000000-0000-4000-8000-000000000001"}`; response example:

```json
{"id":"50000000-0000-4000-8000-000000000001","plan_id":"10000000-0000-4000-8000-000000000001","local_date":"2027-01-15","timezone":"Asia/Kolkata","window_id":"30000000-0000-4000-8000-000000000001","status":"active","started_at":"2027-01-15T04:30:00Z","ended_at":null,"known_active_seconds":0,"timing_coverage":"unknown","version":1}
```

Link existing owner session request `{"review_session_id":"50000000-0000-4000-8000-000000000002"}`; response `{ "id":"50000000-0000-4000-8000-000000000003", "study_session_id":"50000000-0000-4000-8000-000000000001", "review_session_id":"50000000-0000-4000-8000-000000000002", "practice_episode_id":null, "linked_at":"2027-01-15T04:31:00Z"}`. Authentication and source/same owner verified. PATCH grouping `{"action":"end"}` returns same resource with ended_at, observed timing and incremented version. Owner review grade, not grouping end, controls item completed.

### 12.3 Additional response definitions and examples

The following complete proposed response shapes use the same version/date/ownership conventions. A calendar settings GET returns the effective weekly/default study rules, version and preference timezone. Example after `PATCH /study-calendar` with `If-Match: "1"` and body `{"weekly_budget_seconds":21600,"auto_replan":true}`:

```json
{"id":"60000000-0000-4000-8000-000000000001","timezone":"Asia/Kolkata","weekly_budget_seconds":21600,"default_daily_seconds":1800,"week_start":1,"auto_replan":true,"planning_window_days":7,"version":2}
```

`default_daily_seconds` reflects existing preference study budget; a request changing this field must use preference application service and audit in same UoW (or reject conflicting versions). `weekly_budget_seconds` may be null for no global cap, and rest-day calendar budgets can be zero. An availability response for the two-window PATCH example is:

```json
{"id":"60000000-0000-4000-8000-000000000002","local_date":"2027-01-15","timezone":"Asia/Kolkata","budget_seconds":3600,"rest_day":false,"overridden":true,"windows":[{"id":"30000000-0000-4000-8000-000000000001","start_at":"2027-01-15T04:30:00Z","end_at":"2027-01-15T05:00:00Z"},{"id":"30000000-0000-4000-8000-000000000002","start_at":"2027-01-15T12:00:00Z","end_at":"2027-01-15T12:30:00Z"}],"version":1}
```

GET `/plans/2027-01-15/versions?limit=1` returns the latest safe summary (cursor opaque and tenant/date/version bound):

```json
{"items":[{"plan_id":"10000000-0000-4000-8000-000000000001","version":3,"as_of":"2027-01-15T04:30:00Z","trigger":"explicit_regenerate","budget_seconds":3600,"policy_version":"planning.v1","optimizer_status":"optimal","snapshot_url":"/api/v1/plans/2027-01-15/versions/3"}],"next_cursor":"opaque-signed-cursor"}
```

The version detail returns `snapshot` as a complete immutable saved Plan or MixedPlan as appropriate to `contract_version`, plus plan ID, version, trigger, as_of, policy version, input digest (server-generated safe digest) and `reproducibility_status` (`replayable` or `legacy_snapshot_only`). Redact identities/reasons according to current rights even when historical allocation is retained. Never return raw internal model, test target or protected manifest. The GET on mixed overflow returns only currently eligible unselected activities, and counts unavailable/expired separately in summary. Example from a one-item eligible overflow list; candidate is a safe opaque suggestion token, not a reserved assessment:

```json
{"items":[{"kind":"practice","recommendation_item_id":"70000000-0000-4000-8000-000000000001","intent":"prerequisite","estimate_seconds":1800,"reason":"INSUFFICIENT_CAPACITY","safe_title":"Eligible prerequisite practice","expires_at":"2027-01-15T04:35:00Z"}],"next_cursor":null}
```

Revision overflow items use the approved DueProblem object wrapped with kind `revision`, and an opaque safe recommendation token is absent. Test overflow uses generic title and safe reason, no exact target or identity; recording ordinary candidate identity delivery still invokes exposure owner if actual identifying data is delivered. A report response example (week starting 2027-01-11, as_of during week):

```json
{"week_start":"2027-01-11","week_end_exclusive":"2027-01-18","timezone":"Asia/Kolkata","as_of":"2027-01-15T04:30:00Z","available_seconds":14400,"planned_seconds":10800,"observed_active_seconds":9600,"timing_coverage":0.8,"due":{"opportunities":20,"completed":14,"independent_recall_successes":12,"graded_due":14,"independent_recall_rate":0.857143,"initial_backlog_start":30,"initial_backlog_now":24,"overdue_start":8,"overdue_now":5},"practice":{"evaluated_attempts":4,"independent_successes":3,"verified_solves":2,"asserted_only_solves":1,"qualified_transfer_attempts":1,"qualified_transfer_successes":1},"mastery":{"assessed_leaves":8,"mastered_leaves":2,"newly_mastered_leaves":1,"weighted_goal_coverage":0.42,"config_version":"concept_mastery_v1","projection_freshness":"current"},"workload":{"median_remaining_week_retention_seconds":4200,"median_remaining_week_discretionary_seconds":1800,"forecast_status":"ready"},"coverage":{"source_history":"partial","test_novelty":"attested"},"actions":[{"code":"CONTINUE_INITIAL_ASSESSMENTS","estimated_seconds":900},{"code":"REVIEW_GOAL_CAPACITY","estimated_seconds":null}]}
```

The action codes and report scalar types are versioned; rates/quantiles and weighted coverage nullable if no valid denominator/evidence; count zero remains a valid count. Reports mark partial week and source cut, and use RE/CM denominators rather than recomputing status from plan rows. All above examples use authorized illustrative IDs. Phase 2 contract validation and generated successor OpenAPI are implementation milestones; only existing MVP examples are validated against the shipped JSON schema.

## 13. Python contracts and module boundaries

Suggested package within approved backend modular monolith: `planning/domain/{models,priority_allocation,capacity,optimizer,calendar,forecast}` (pure), `planning/application/{generate,reconcile,edit,execute,report}` (transaction orchestration), `planning/ports.py`, `planning/infrastructure/{repository,owner_adapters,solver,jobs}`, `planning/api/{schemas,routes}`. Retention, CM and recommendation own their Python DTO definitions; adapters map their fields without changing semantics. Use frozen typed DTOs, UUID, aware UTC datetimes, Decimal or scaled integers; domain code has no DB/HTTP or clock hidden dependency. Owner operations use application UoW rather than direct table writes. Minimal interface sketch (domain-specific types refer to approved owner DTOs):

```python
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Protocol, Sequence
from uuid import UUID

Mode = Literal['quick', 'deep', 'full']
Kind = Literal['revision', 'practice', 'diagnostic', 'mastery_test']

@dataclass(frozen=True)
class Budget:
    seconds: int
    local_date: date
    timezone: str
    windows: tuple['StudyWindow', ...]

@dataclass(frozen=True)
class StudyWindow:
    id: UUID | None
    start: datetime
    end: datetime

@dataclass(frozen=True)
class Snapshot:
    user_id: UUID
    as_of: datetime
    budget: Budget
    policy_version: str
    plan_version: int | None
    owner_watermarks: tuple[tuple[str, str], ...]
    expires_at: datetime

@dataclass(frozen=True)
class RevisionOption:
    problem_id: UUID
    occurrence_id: UUID
    state_version: int
    due_at: datetime
    recommended_mode: Mode
    actual_mode: Mode
    estimate_seconds: int
    mode_eligible: bool
    priority_key: tuple
    reason: str

@dataclass(frozen=True)
class PracticeOption:
    recommendation_item_id: UUID
    opaque_candidate_id: str
    kind: Literal['practice', 'diagnostic', 'mastery_test']
    intent: str
    expected_seconds: int
    conservative_seconds: int
    utility: Decimal
    rate: Decimal
    confidence: Decimal
    benefit_directions: tuple[str, ...]
    family_token: str | None
    prerequisite_tokens: tuple[str, ...]
    goal_signals: tuple[tuple[str, Decimal], ...]
    eligibility_versions: tuple[tuple[str, str], ...]
    owner_reservation_required: bool
    expires_at: datetime
    safe_reason_codes: tuple[str, ...]

class RetentionPort(Protocol):
    def due_page(self, s: Snapshot, cursor: str | None) -> 'DuePage': ...
    def modes(self, s: Snapshot, roots: Sequence[UUID]) -> Sequence[RevisionOption]: ...
    def verify(self, s: Snapshot, option: RevisionOption, uow: 'UnitOfWork') -> None: ...
    def known_workload(self, s: Snapshot, horizon_days: int) -> 'KnownWorkload': ...
    def simulate(self, clone: 'CardClone', observations: Sequence['ScenarioReview']) -> 'CardClone': ...

class RecommendationPort(Protocol):
    def ranked_activities(self, s: Snapshot, seconds: int,
                          kinds: Sequence[Kind]) -> 'RankedLearningActivityRun': ...
    def verify_current(self, s: Snapshot, run_id: UUID, uow: 'UnitOfWork') -> None: ...

class MasteryActivityPort(Protocol):
    def verify(self, s: Snapshot, option: PracticeOption, uow: 'UnitOfWork') -> None: ...
    def reserve_exact(self, s: Snapshot, option: PracticeOption,
                      operation_key: str, uow: 'UnitOfWork') -> 'OwnerReservation': ...
    def release(self, resource: 'OwnerReservation', uow: 'UnitOfWork') -> None: ...

class AllocationOptimizer(Protocol):
    def select(self, model: 'AllocationProblem', policy: 'PlanningPolicy') -> 'AllocationResult': ...

class PlanRepository(Protocol):
    def current(self, user_id: UUID, day: date) -> 'DailyPlan | None': ...
    def relevant_carry(self, s: Snapshot) -> 'CarryCandidates': ...
    def lock_and_compare(self, s: Snapshot, uow: 'UnitOfWork') -> 'DailyPlan': ...
    def publish(self, plan: 'DailyPlan', manifest: 'AllocationManifest',
                expected_version: int | None, uow: 'UnitOfWork') -> 'DailyPlan': ...
    def reconcile_owner_event(self, event: 'OwnerOutcome', uow: 'UnitOfWork') -> None: ...

class PlanningService(Protocol):
    def generate(self, request: 'GeneratePlan', idempotency_key: str) -> 'DailyPlan | JobRef': ...
    def edit(self, command: 'PlanEdit', expected_version: int) -> 'DailyPlan': ...
    def replan(self, event: 'OwnerOutcome') -> None: ...
    def forecast(self, request: 'ForecastRequest', operation_key: str) -> 'Forecast | JobRef': ...
```

Define `DuePage` from RE snapshot and pagination (complete counts, exact tuple, state/config version, next cursor); `RankedLearningActivityRun` from AR §8.2 includes separate due/practice lanes, run id, expiry, safe/privileged representations, exclusions and coverage. Avoid recomputing due rank in planner beyond invocation of RE policy. `AllocationProblem` contains fixed locks, residual windows, option groups, objective coefficients and dependency tokens; result contains selected option IDs/windows, objective/status/bounds/truncation, verifier report. `AllocationManifest` includes input digest, algorithm path, solver version/config, ordered candidates and decisions, timestamps and exclusions. `OwnerOutcome` typed revision event or completed episode/test result / disposition, source_version and logical_key. Repositories use SQLAlchemy transactions, `SELECT ... FOR UPDATE`, composite ownership and row version CAS. `UnitOfWork` holds account/owner/plan ordered locks, idempotency/notification records and commit once. Fake ports for pure domain tests. Simulation clone adapter exported by retention owner rather than planner implementing FSRS formulas.

## 14. Execution, scalability, reliability and privacy

Normal MVP generation synchronous with bounded due-page size and batched duration statistics; explicit current-user plan lock only at publication. Provisional beta performance goals: p95 MVP generation ≤300 ms for 500 due roots and ≤1 s for 5,000 in representative staging; p95 Phase 2 interactive ≤1 s for ≤200 ordinary candidates; if optimization work exceeds deterministic path budget or request timeout use fallback or explicitly return queued job (new route only). Forecast and weekly projection jobs durable background. Measure actual values before accepting SLO. Existing HLD 99.5% monthly availability remains platform target. At heavy scale query due indexed `(user_id,due_at,user_problem_id)` and initial queue index; severity sort may require bounded owner-side sort/materialized version-aware priority key, exact owner tuple ordering maintained across pages. Batch history statistics, library/mapping lookups, reuse AR cache within expiry and tenant. For all due counts, separate index-friendly aggregates and eligible selected ID exclusion; use `EXPLAIN (ANALYZE, BUFFERS)` on staging with synthetic distributions. Do not falsely claim exhaustive optimum if pool truncated; include scan coverage and retry/background continuation. When relevant eligible pool retrieval fails before any safe selection, return 503 or valid partial plan if explicitly labeled; never present complete due summary as known where unavailable.

Durable async job uses existing `jobs`, attempts/lease/fencing and idempotency conventions, additive Phase 2 job kinds/contracts after CM/AR migrations. Enqueue with logical key `(user,kind,date/base_version,input_digest)` and outbox tx. Worker claims lease with fencing epoch, retries transient failures capped exponential backoff+jitter, on computation success publish only matching owner versions/day/lease; stale compute discard/requeue on latest context if intent still valid. Permanent conflict produces terminal safe error; job cancellation/deletion stops publication. On process failure between owner reservation and plan publish either shared transaction rolls back or outbox reconciler resumes/reverses permitted owner reservation once. Lost HTTP response retry original key returns committed result. For same semantic key changed request return 409; in-flight wait briefly or `REQUEST_IN_PROGRESS`. No GET mutation regeneration; no private data in shared HTTP caches, SW static shell only. Internal candidate cache keys include tenant, phase, preference/goal revisions, due/memory state relevant versions, taxonomy/mapping/family/difficulty/catalog rights, AR run config/expiry, plan version and window/budget. Expire at earliest owner expiry, future due boundary, source invalidation or local midnight. Cache optimization pure data, never grants authorization. Invalidation from imports, grades, evidence corrections, rights, preference, plan edit and due passage. Missing stale mastery > AR tolerated window avoids targeted unsafe ranking and uses safe eligible diagnostic or retention-only. Recommendation outage fallback Phase 2 retention-only with status and opportunity to regenerate; mastery test validation unavailable means no assignment; DB unavailable return 503. A storage fault cannot leak another user's records; audit, logs and tracing use safe IDs, reason codes, coarse counts and request IDs, suppress test identity/target and user notes. No arbitrary external content fetch, no AI dependency and source permissions unchanged. Export per approved account workflow (safe historical plans, own observed activity IDs, version and allowed data). On deletion freeze new plan work and cancel leases/outbox, cascade all owned tables and caches, purge derived artifacts, respect baseline deletion suppression and backup expiry policy decisions. Audit/config provenance retained only where legally/user-authorized and nonidentifying.

Observability: track request/solver duration distribution, candidate counts and truncation, due pages, fallback reason, constraint verification rejection, stale publish retries, manual conflict rate, idempotency replays, plan versions and session reconciliation lag, job queue/lease/retry/deadletter counts, forecast age, p50/p90 estimate error, tenant isolation failures and privacy-safe test leakage checks. Alert on failed constraints, duplicate direct outcomes, active reservation leak, elevated fallback/latency/out-of-date projections, repeated backlog starvation and owner-notification lag as appropriate; use operational metrics not learner-level logs for analytics. Reconcile periodically via indexed pending items and owner result pointers, exact state/version and idempotent correction; recover from database backup according to HLD recovery drills. Rollback policy config by pinning a new version and regenerating eligible automatic pending tasks; immutable snapshots unaffected.

## 15. Evaluation and validation

### 15.1 Definitions and metrics

Use approved RE due opportunity denominator (first eligible due instant, exclude early withdrawal before due, count eligible withdrawals after due separately, numerator exact eligible-due graded occurrence in window; disclose early closures). Use approved CM evidence gate and score/config; avoid summing arbitrary mastery points across leaves/config versions. Standard evaluation windows 7/28/90 days provisional, local reporting calendar and UTC evidence boundaries. Stratify by baseline experience, goals, library size, provider coverage, timing coverage and opt-in, with uncertainty and missing data. Do not condition outcome comparisons only on task completion when policies affect completion; intention-to-treat for experiments.

| Metric | Formula/definition |
|---|---|
| Plan feasibility | Fraction generated plans with exact budget, owner eligibility, mutually exclusive choices, windows and locks satisfied at publish (target 100%). Later actual overruns separate. |
| Planned utilization | `(C_est + P_est)/B`, with estimates positive and valid plan ≤1; percent unused capacity and reason. |
| Actual utilization | `observed active seconds / B`, may exceed 1; report timing coverage and missing seconds separately. |
| Completion | Unique completed direct owner-linked eligible plan items / eligible planned active opportunities in fixed plan version at risk; also session skip/defer and revised plan counts; count unsuccessful evaluated completion separate from success. |
| Due clearance | Approved RE numerator/denominator; overdue reviewed, initial distinct counts and age/severity; `initial progress=number first grades`. |
| Backlog reduction | Opening overdue/initial plus new eligible arrivals minus closing, separate grades and withdrawals; compare demand/service rates. |
| Estimate error | MAE=`mean(abs(t_hat-t))`, median signed error, median absolute percentage error on t>0, quantile calibration fraction observed≤estimate; track interruption/censoring and raw valid outliers. |
| Independent recall | RE count of eligible graded due reviews reporting independent recall without hints or reveal / all eligible graded due reviews, including unknown feedback in denominator; separately show response coverage and known-label calibration. Delayed comparable probes by horizon. |
| Independent problem-solving | Qualified first-attempt independent successes / eligible observed unfamiliar attempts, report novelty coverage, assistance and verified/asserted separately. |
| Transfer | CM valid independent unfamiliar variation successes / qualified attempted transfer checkpoints, same challenge/novelty/rubric; show tests, missingness and confidence. |
| Mastered leaves/hour | Newly satisfying CM mastered gates on same config and eligible evidence / known active hours; report actual hours coverage, leaf regressions, starting stage, curriculum; observational association. |
| Educational efficiency | Delayed outcome improvement per allocated or observed hour (state denominator); for equal-time randomized comparison use §6 causal V, confidence intervals. |
| Interview readiness | AR weighted assessed coverage and independent novel success with supported leaves and denominators; no pass probability. |
| Optimization quality | Hard violations, objective gap `(Z_opt-Z_chosen)/max(abs(Z_opt),epsilon)` for benchmark same pool; exact/rounded/fallback and runtime; compare against greedy, retention-only and alternative admissible policies. |
| Learner agency | Preserved manual/locked choice rate when valid, explicit conflicts, override reasons, plan satisfaction and churn; stale invalidation separately. |
| Forecast quality | MAE/RMSE of known and scenario demand on aligned snapshot, percentile interval coverage and backlog recovery calibration; separate new unpredicted arrivals, eligibility withdrawal and attendance. |

Preserve the PRD beta hypotheses and RE definitions: independent recall 85–90% by week 4, comparable recall improvement +15 percentage points where baseline permits, 20% median revision-time reduction without recall deterioration, due completion ≥70% among active users, activation ≥60% within 24 h, week-four retention ≥25%, ≥95% eligible sync reliability and zero duplicate confirmed solves or lost reviews in acceptance scenarios. Evaluate transfer performance using Phase 2 baseline and measured improvement. These are initial product targets with cohort size/uncertainty disclosure, not optimizer output promises.

### 15.2 Offline evaluation and simulations

Historical replay uses only facts available at each as_of (owner versions, source recorded_at, available time, goals known then). Reconstruct authoritative snapshots and candidate sets when available; no retrospective future leakage or missing candidate invention. Evaluate policy on same duration budget and owner due sequence, compare MVP exact priority baseline, naive earliest due, duration greedy, (Phase 2) utility density, simple knapsack and constrained optimum; unsafe baseline policy simulated offline only, never deployed if violates retention. When historical logs contain only selected outcomes, alternatives lack counterfactual results; report objective quality and feasibility, use explicit behavior scenarios or randomized experiment for educational effect. Replay deterministic input manifest incl version, candidate pool and tie path; compare exact selected IDs/order/seconds/explanations. Simulate beginner, competitive imports (0/500/5000), missed days, vacation, varying weekday sessions (10/30/60/120 min), urgent bursts, repeated failure, source outage, stale mastery, deadline, novelty exhaustion and DST travel. Vary actual time distributions and skips; preserve real scheduler via sandbox owner adapter; fixed seeds and synthetic data. Test optimizer with exhaustive enumeration for small pools and independent CP-SAT/DP baselines; assert certified objective equals exact enumeration, same hard constraints, expected tie. Record runtime/memory and gap under 1–200 candidates and various windows. Sensitivity for λ_cov, λ_sim, λ_cont, mode estimate and conservative quantile; evaluate backlog starvation and agency. Tuning thresholds only versioned after evidence.

Online rollout Phase 1 retention-first baseline, collect opt-in privacy-approved beta telemetry with timing and outcome eligibility. Phase 2 offline validation then shadow optimization using same candidate pool, no unapproved test exposure, review differing plans; feature flag candidate allocator and small randomized policy experiment among eligible learners. Randomize by learner (or predeclared block/week) to avoid within-learner carry contamination, stratify baseline backlog/experience; equal study capacity and eligibility/retention guardrails. Pre-register primary delayed independent recall/novel success per available hour and secondary mastery leaf coverage, completion, retention safety and satisfaction, power based on pilot variance, analysis intention-to-treat including attrition, confidence intervals and stop for harm/operational issues. Example guardrail proposal: no material reduction in due opportunity completion or increase in overdue severity beyond pre-specified noninferiority margins determined with beta power; hard validity and evidence privacy 100%; no arbitrary statistical thresholds treated as proven. Measure subgroup timing fairness and source coverage. Learned duration and contextual bandits later require enough representative independent outcomes, consent, validated features, no exploration on urgent reviews or mastery eligibility, safe baseline and logged opportunity propensities, bounded experimentation, off-policy evaluation (IPS/doubly robust with support diagnostics) and randomized validation. Reject learned actions failing hard guardrail. Avoid optimizing for engagement alone, treating skipped/dismissed as inability or using exposed tests for novelty. Later adaptive tutoring/AI interviewing remains distinct feature scope.

### 15.3 Testing matrix

| Test category | Required cases and invariants |
|---|---|
| Unit | RE severity fallback, owner ordering, urgent then reserve then ordinary then tail; exact 25% floor and manual deduction, minimum-progress; estimate round/clamp; mode alternatives and opt-out; budget range, zero residual, tiny budgets; stable ties; multiple windows, no duplicate family, prerequisite operational vs mastery; missing utility/time; actual accounting. |
| Numerical goldens | All §5.3 and §6.5, 60-min overrun §7.2, seven-day math and net recovery §8, interview weighting §9; decimal quantization and closed-form vs solver. |
| Property-based | For random eligible pools and budgets: C+protected+auto≤B, total exact seconds≤residual/window, no duplicate roots/options/family, urgent scan/order preserved independent of U, first assessment fits reserve or minimum exception when feasible, carry graph acyclic, manual/terminal immutable, larger budget does not reduce exact discretionary objective on identical feasible pool/constraints; fallback feasible even if value may not be monotonic; no invalid FSRS writes. |
| Integration PostgreSQL | Apply approved 001–005 unchanged first; additive migration constraints, same owner composite FKs, deferred position uniqueness and status/result consistency, RLS API/worker/deletion, duplicate direct result rejection, carry transactional, plan/config version snapshots, backfill legacy projection, rollback on invalid state. |
| Owner integration | Grade Again and Good, ad hoc grade, stale two sessions, mid-day due, import initialization, suspension/resume/merge, CM unfamiliar recognition or pre-start exposure via late import, assisted failure, AR acceptance idempotency, rights invalidation, no candidate, partial source coverage. |
| Contract | Validate MVP examples against shipped OpenAPI, same required/null/enums, date, strong precondition, idempotency semantics; generate negotiated Phase 2 OpenAPI after approved design, test all discriminated variants and safe no-store responses, cursor tamper, errors and version mismatch. |
| Concurrency | Two generate calls same date, PATCH vs auto replan, active session starts during solver, grade vs renewal, import merge vs plan lock, timezone change mid-job, forecast lease expiration, lost response, duplicate worker result and account deletion. Preserve owner lock order and unique outcomes. |
| E2E | Import 500, generate 30-min plan, manual reorder, complete/skip, carry; novice diagnostic→practice→test with independent rubric; interview countdown and calendar windows; offline interruption retry, stale UI, insufficient budget, plan historical read, export/deletion redaction. |
| Performance and resilience | 5,000 due root, 200 practice candidates, exact vs fallback, high contention and worker retries, unavailable AR/CM/DB, deadline expiry, CPU/watchdog, restore backup and reconciliation, query/RLS plan analysis. |
| Privacy | Hidden test identities/reasons/targets in mixed list, snapshots, logs, forecast, errors/cursors/exports; authorized ordinary delivery exposure before response; cross-user access, shared-cache tests; privacy-safe telemetry. |

Acceptance gates: MVP due generation fits 100% estimated budget under approved policy, manual choices preserved, no fake grades, all backlog visible, exact once outcome linkage, explicit carry/overdue semantics, historical timezone correctness, current contract tests and tenant isolation pass; performance targets staging measured and revised if necessary. Phase 2 mixed order and global budget validated under both legacy and successor routes, no test leakage/novelty/independence bypass, mathematical validator and deterministic replay pass; exact solver quality and fallback benchmarked; forecast assumptions/coverage displayed; controlled pilot confirms safety guardrails and useful learning/efficiency signal before wider release. Actual overruns are expected variability and surfaced, not hard plan feasibility violations. Operational launch gates also require approved deployment/identity/queue/provider choices, backups/restoration, accessibility, observability, incident recovery and security tests. No runtime production readiness is implied by design acceptance.

## 16. End-to-end learner scenarios

1. **New learner with 10 minutes.** Two due cards: ordinary deep 7 and an initial quick 3. Reserve 2.5, minimum-progress selects quick 3, then deep 7. Initial grade initializes reviewed state. Next schedule is owner FSRS. New learning is offered only when feasible or explicitly allocated in Phase 2.
2. **Competitive programmer imports 500 solved problems.** All active estimated due roots available, 30 min capacity, 10 quick if no established reviews. No synthetic grades or staggered due. Returning after two missed days sees true backlog. Forecast 100 active days at five/day assumption, updated for new arrivals and urgent load. User chooses a protected 20-min independent practice block after Phase 2 and sees reduced initial progress.
3. **Novice preparing for SWE interviews.** 60 min, urgent 8, ordinary 20, initial 3; optimizer sees residual 29 and eligible weak prerequisite versus new practice. Unknown mastery is diagnostic signal. Advanced candidate with hard prerequisite unmet excluded. Complete independent prerequisite episode through owner; CM projects updated evidence, next plan reevaluates advanced challenge.
4. **Experienced engineer with ten-day deadline.** Role weights and urgent recall preserved, current eligible 25-min unfamiliar practice selected over 20-min alternative based on proxy and budget. Weekly report shows 150 min base discretionary vs 200 min needed for eight assessment opportunities; learner adjusts target leaves/time explicitly, readiness no pass promise.
5. **Short fragmented availability.** Two 20-min windows cannot host a 30-min mastery test; select feasible 18-min different-family ordinary activities. Learner later adds 35 contiguous minutes via calendar edit and regenerates, eligible test receives generic card. Owner rechecks rights/exposure/attestation before opening and independent checkpoint.
6. **Unsuccessful test and imported exposure.** Test evaluated independently but failed; plan completed attempt and CM records appropriate evidence, no original FSRS review. If later import proves pre-start exposure, CM corrects novelty qualification; planning projection reflects updated owner status without rewriting allocation history. If recognized immediately, disposition familiar, no manufactured failure, offer unseen replacement/familiar practice.
7. **Manual edits and overrun.** Learner locks practice and starts revision; review takes 16 versus 10 estimated. Headroom computed as §7.2; automatic pending shrinks, manual retained. Another device submits stale budget PATCH receives 412. Defer protected work deliberately with validated collective patch if desired.
8. **Travel and DST.** Learner crosses midnight while review open; exact original item link survives, owner actual grade time drives FSRS. Current-day plan key resolves new timezone, existing collision uses stored timezone. DST ambiguous local time is clarified via offset, no double counting in duration segments. Return from vacation shows all still-due opportunities and honest recovery forecast.
9. **Simultaneous import, grade and generation.** Generation snapshot references state version v; grade advances v+1 and import merges root; publication revalidation fails, recompute current eligible lane, preserve graded direct link and supersede stale duplicate. Same key retries committed response, no second event/plan.
10. **Recommendation outage or no unseen family.** Return safe retention allocation, label unavailable practice or no eligible novelty. Continue learner's own valid due work, never invent a problem or relax mastery test gates. Source/candidate becomes available later and explicit regeneration can fill residual time.

## 17. Implementation sequence and dependencies

| Milestone | Work and dependency | Release |
|---|---|---|
| P1 | Domain budget/priority/eligibility adapter; requires approved PRD/HLD, library identity, RE owner API and migration baseline | 1 |
| P2 | Plan persistence, current date/timezone, manual changes, carry and exact owner grade reconciliation; requires retention session/event implementation and transaction order | 1 |
| P3 | Legacy FastAPI routes, PWA flow, overflow/actuals, idempotency, version snapshots and metrics, test/seed migrations; requires DB/API and Frontend UX decisions | 1 |
| P4 | Known workload, replay, golden/property/end-to-end and staging performance, provider coverage/security/deletion, beta feedback calibration | 1 |
| P5 | CM/AR Phase 2 migrations and ranked DTO, typed practice plan items and mixed order, legacy projection/backfill, session/availability APIs | 2 |
| P6 | Deterministic optimizer with budget/window constraints, manual and adaptive regeneration, candidate novelty/exposure integration, shadow tests | 2 |
| P7 | Goals, interview/weekly horizon, forecast jobs, reports, retention/CM outcomes and experiment calibration; deploy feature flags and pilot | 2 |
| P8 | Consume AR semantic enhancements under same owner contracts and privacy gates | 3 |
| P9 | Calibrated predictive duration and learned optimization research, controlled experiments | Later |

Design dependencies resolved by this document: Retention priority/reservation, mixed allocation, carry, authoritative outcome, windows/timezones, owner boundary and additive API/schema proposals. Remaining project design work includes Frontend & UX (planner generation/edit conflict views, day/week calendar, explicit overflow, review/practice/test reveal states, consent and accessibility, offline acknowledgment), Deployment & Infrastructure (hosting/identity/queue/storage, environment topology, secrets, backup/restore, observability/recovery), and implementation planning as required by project roadmap. These are separate outstanding workstreams irrespective of Activity 08 numbering. Earlier baseline open gates remain: authorized provider capability normalization, Py-FSRS package pin and executable golden tests, planner estimate and difficulty calibration, exact storage/retention/deletion and telemetry controls, migration and OpenAPI successor implementation, staffing/rollout/test strategy. Phase 1 implementation begins after remaining key design and UX decisions and release planning; Phase 2 implementation depends on validated Phase 1 plus CM/AR delivery. Phase 3/later capabilities remain gated by their approved scopes.

## 18. Research references

Research provides directional principles, not validated DSA-specific utility weights, category allocations, optimizer coefficients, initial reserve (already approved policy), forecast distributions or delivery latencies. Validate platform policies empirically as §15 describes.

1. Dunlosky et al. (2013), *Improving Students' Learning With Effective Learning Techniques*. Review of retrieval/testing, spacing, interleaving and other techniques. [APS publication](https://www.psychologicalscience.org/journals/pspi/1529100612453266/), [DOI](https://doi.org/10.1177/1529100612453266).
2. Cepeda et al. (2008), *Spacing Effects in Learning: A Temporal Ridgeline of Optimal Retention*. Review interval and retention delay interact. [DOI](https://doi.org/10.1111/j.1467-9280.2008.02209.x), [author institutional record](https://digitalcommons.usf.edu/psy_facpub/1766/).
3. Karpicke and Roediger (2008), *The Critical Importance of Retrieval for Learning*. Repeated retrieval in experimental vocabulary learning. [DOI](https://doi.org/10.1126/science.1152408), [authors' paper](https://psychnet.wustl.edu/memory/wp-content/uploads/2018/04/Karpicke-Roediger-2008_Sci.pdf).
4. Butler (2010), *Repeated Testing Produces Superior Transfer of Learning Relative to Repeated Studying*. Controlled transfer experiments using prose/knowledge questions. [DOI](https://doi.org/10.1037/a0019902), [APA supplement](https://supp.apa.org/psycarticles/supplemental/a0019902/a0019902_supp.html).
5. Rohrer and Taylor (2007), *The Shuffling of Mathematics Problems Improves Learning*. Mixed and spaced mathematics practice. [ERIC indexed publication](https://eric.ed.gov/?id=EJ786797).
6. Google OR-Tools, [Knapsack Problem](https://developers.google.com/optimization/pack/knapsack).
7. Google OR-Tools, [Constraint Optimization](https://developers.google.com/optimization/cp), [CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver/). Integer model, solver statuses and callbacks.
8. Google OR-Tools, [Employee Scheduling](https://developers.google.com/optimization/scheduling/employee_scheduling). Practical constraint scheduling example.
9. PostgreSQL, [Transaction Isolation](https://www.postgresql.org/docs/current/transaction-iso.html). Read Committed and concurrent transaction behavior.
10. PostgreSQL, [Index Uniqueness Checks](https://www.postgresql.org/docs/18/index-unique-checks.html). Concurrency and uniqueness checks.
11. FSRS owner source and pinned policy versions are those referenced in `RETENTION_ENGINE.md`; see also [Py-FSRS source](https://github.com/open-spaced-repetition/py-fsrs) as scheduler implementation context. Scheduling tests target approved pinned version, not current upstream behavior.

## 19. Traceability and consistency review

### 19.1 Requested topic coverage

| Request | Section |
|---|---|
| 1 objectives; 2 boundaries; 3 release differences; 4 activities; 5 learner model; 6 scheduling approaches | §§1–3,6.3 |
| 7 budgets; 8 duration; 9 dynamic allocation; 10 utility/min; 11 hard/soft constraints; 12 retention/reserve; 13 forecasts; 14 growing backlog; 15 recovery/starvation; 16 session lengths | §§4–6,8 |
| 17 generation/filtering; 18 algorithm evaluation; 19 phase selection; 20 objective; 21 recommendation/urgency/gaps/goals/time; 22 alternatives; 23 coverage/interleaving; 24 de-dup; 25 prerequisites/sequence/contiguous time; 26 deterministic ties/explanation; 27 worked examples; 28 complexity/fallback | §§5–6 |
| 29 replanning; 30 overrun/underrun; 31 carry; 32 overrides/locks/reorder; 33 changing time; 34 authoritative completion; 35 sessions; 36 inactivity; 37 timezone/DST; 38 concurrency | §§7,11 |
| 39 weekly horizon; 40 countdown; 41 curriculum/goals; 42 retention/mastery balance; 43 achievable progress; 44 infeasible goals; 45 personalization; 46 reports; 47 later learning | §§2,6,8–9,15 |
| 48 architecture; 49 ranked contract; 50 sync/async/cache; 51 schema; 52 baseline contracts; 53 lifecycle/versioning; 54 API examples; 55 idempotency/errors; 56 Python interfaces; 57 indexes/tenant; 58 scalability/ops; 59 diagrams | §§3,7,10–14 |
| 60 plan quality; 61 efficiency/mastery/transfer; 62 utilization/backlog/estimates; 63 baselines; 64 replay/simulation; 65 experiments; 66 tests; 67 goldens/invariants; 68 gates; 69 milestones; 70 learner scenarios | §§5.3,6.5,15–17 |

### 19.2 Baseline consistency checklist

| Baseline artifact | Design check |
|---|---|
| `PRD.md` §§4–5,9 and release table | Budget fit and retention-first MVP; three modes; Phase 2 mastery, recommendations, tests, interview and weekly report; Phase 3 semantic/graph/AI analysis, later interviewers. |
| `HLD.md` §§2–5,8–11 | Python modular monolith, Next.js PWA, PostgreSQL, persistent current day timezone, owned services, background jobs and no-store static shell, SLA and implementation gates. |
| `DATABASE_API_DESIGN.md` §§4.5,5.3,6,7.5 | Unique plan/date and revision root, estimated budget arithmetic, direct event link, current-date write, preserving manual/terminal tasks, no GET regeneration, carry lineage, owner-before-plan lock order, ETags/idempotency, error envelope and pagination. |
| `PLATFORM_INTEGRATIONS.md` | Authorized source rights/coverage, import initialization, no implicit grades, merge/reconciliation, account and worker fencing, no hidden fetching. |
| `RETENTION_ENGINE.md` §§6,8,13–16 | Priority tuple severity, mode policy/estimates, 25% reserve after protected budget and initial minimum progress, true due snapshot, no changes to FSRS/no synthetic history, ad hoc supersession, same-day unique root, denominator and upcoming workload distinction. |
| `CONCEPT_MASTERY_ENGINE.md` §§13–15,19–20 | Mastery eligibility, reviewed novelty/family/challenge, independence and assistance/checkpoint separation, familiar correction, result linkage, separate practice rows and unified order, Phase 2 routes, score/confidence/transfer gates. |
| `AI_RECOMMENDATION_ENGINE.md` §§4–8 | Exact U/rate and AR §8.2 planner DTO/owner boundaries, AR safe test representation, rank snapshot and expiry, goal/deadline weighting, independent due lane, eligibility revalidation, acceptance/reservation/outcome linkage. |
| migrations `001_identity`, `002_library` | Preferences budget/timezone, owned library roots and canonical IDs, account deletion contracts. |
| `003_retention_planning.sql` | Existing daily plan and item keys, position and mode/status, completed event exact owner/problem/version, review session linkage and opportunity evidence constraints; additive proposed tables only. |
| `004_jobs.sql` | Job/idempotency/lease conventions; new phase-gated kinds require successor migration. |
| `005_security.sql`, provision roles and tenant tests | Forced RLS, existing safe role model, tenant context, no bypass, service permissions and account cascade. |
| `api/openapi.json` | Existing /plans endpoints and required fields, enum/status/range, PlanPatch, headers and errors; mixed/forecast/calendar/session routes proposed separately, no modification to generated baseline. |

### 19.3 Design exit criteria

DP-01 through DP-20 approved. All 70 requested topics mapped. Numerical examples, constraints, baseline and proposed API/database relationships have been reviewed at design level. Verification on this artifact parsed JSON examples, checked all four existing MVP create/patch request/response examples against the relevant OpenAPI schema properties, required fields, discriminators, types, and bounds, and checked budget arithmetic. Exhaustive enumeration independently confirmed the three simplified optimizer examples, and arithmetic checks confirmed the utility, forecast and interview-weight examples. This is document verification; the proposed migrations, successor API implementation and solver have not been executed. Executable additive SQL migrations, successor OpenAPI artifact generation, runtime implementation, calibrated estimates and eye-level UX testing, provider verification, load tests and beta outcome validation are delivery gates. The finalized design does not apply migrations or modify approved baseline files. Activity 08 (Daily Planning & Study Optimization Engine in the expanded design sequence) is complete at the design level; Frontend & UX and Deployment & Infrastructure remain separate design dependencies. The production release gates remain pending.
