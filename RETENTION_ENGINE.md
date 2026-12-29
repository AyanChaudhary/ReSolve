# DSA Mastery Platform — Retention and FSRS Revision Engine

**Version 1.0 — Finalized detailed design**  
**Status:** RE-01 through RE-06 explicitly approved by Ayan.  
**Activity:** 05 — Retention and FSRS Revision Engine  
**Dependencies:** [PRD.md](PRD.md), [HLD.md](HLD.md), [DATABASE_API_DESIGN.md](DATABASE_API_DESIGN.md), [PLATFORM_INTEGRATIONS.md](PLATFORM_INTEGRATIONS.md), [PostgreSQL migrations](backend/migrations/README.md), [OpenAPI](api/openapi.json).  
**Research and package verification:** December 2026, official documentation and tagged source.

## 0. Scope and approved decisions

Deliver reliable problem-level retention for the MVP (FR-06, FR-07, FR-10), integrated with the library, import, notebook, daily planner, progress, export and deletion capabilities. A learner can recall an already solved problem, report feedback and receive a reproducible next due instant within a realistic study budget. Later phases build conceptual mastery and transfer assessment from separately attributable evidence.

| Decision | Trade-off | Approved policy |
|---|---|---|
| RE-01 | Newer models may improve prediction, while upgrading introduces different state semantics and validation costs. | Py-FSRS `fsrs==6.3.4`, FSRS-6 official 21 weights, 90% default, suggested UI range 80–95%, 365-day cap, fuzzing disabled, and parameter optimization later. |
| RE-02 | Detailed scoring increases session burden, and a simple self-assessment can be noisy. | Four explicit grades based on algorithm recall, with assistance constraints and independent-recall observations. |
| RE-03 | Minute-based steps consume study capacity, and long relearning delays may leave gaps. | New and imported solves immediately eligible and unassessed, no learning steps, one 24-hour relearning step after lapse, deeper assessment after repeated failure. |
| RE-04 | Historical assessment competes with established reviews. | Reserve 25% of automatic study capacity for first assessments when possible, quick mode by default, urgent established reviews first, and expose entire backlog. |
| RE-05 | Deeper assessment gives richer evidence at greater time cost. | Deterministic recommendations from history, problem difficulty, interval and remaining time, and user override, and one explicit grade updates the memory model. |
| RE-06 | A model can predict recall accurately while creating impractical workload. | Compare FSRS with Fibonacci and fixed exponential scheduling through simulations and measured beta outcomes, and measure transfer independently in Phase 2. |

The approved database decisions continue to apply, particularly prospective retention changes (DB03), multiple version-bound sessions (DB06), persistent daily plans (DB07), explicit schedule choice when reconciling two reviewed duplicates (DB02), and PostgreSQL-backed authoritative records. Source integrations provide evidence, never implicit recall grades. All schema and wire names below refer to the approved baseline. Numerical thresholds introduced to implement approved policies are initial `revision.v1` tuning values and should be evaluated during beta.

## 1. FSRS fundamentals and suitability for DSA

Free Spaced Repetition Scheduler (FSRS) is a family of algorithms using observed recall history to estimate memory and allocate future practice. FSRS-6 represents item memory with stability and difficulty, computes the probability of recall as time elapses, updates estimates using an explicit rating and schedules the next review at a selected retention probability. Failed recall changes the estimates and triggers relearning under our configured policy.

The learning unit is one live `user_problem` for one learner. The cue is the problem identity, title, permitted problem description accessed at the original platform and mode instructions. The target is retrieval of the algorithmic approach, its applicability and complexity. More demanding modes also exercise derivation, correctness reasoning, edge cases and implementation. One problem has one FSRS card even when multiple approaches exist. Alternative methods remain in the notebook. Distinct platform identities maintain separate cards in MVP.

DSA has useful properties for retrieval practice. Learners can attempt the problem with previous solutions hidden, provide immediate feedback, revisit forgotten reasoning and review familiar algorithms efficiently. Spacing research supports distributed practice in many contexts. The [Cepeda et al. meta-analysis](https://pubmed.ncbi.nlm.nih.gov/16719566/) found that optimal spacing depends on the desired retention interval. [Ye, Su and Cao, KDD 2022](https://doi.org/10.1145/3534678.3539081) developed a memory-model-based scheduling optimization evaluated on language-learning data. The [SRS benchmark](https://github.com/open-spaced-repetition/srs-benchmark) evaluates recall prediction using temporal splits and calibration/discrimination metrics on review histories. These motivate the design but do not establish optimal DSA parameters or causal superiority for coding tasks.

Limitations are material. A remembered pattern may fail on a novel variation. A quick successful recall may coexist with inability to implement, prove correctness or handle tricky inputs. Self-reports can be biased, review modes differ in effort and feedback, related problems reinforce each other, repeated exposures and external solves are often unobserved, and difficulty differs among learners. FSRS treats a card's observed history as its learning evidence, and its flashcard-derived weights and binary success mapping require DSA validation. Predicted 90% retention represents a model target for recall, never a promise of interview success. [Pan and Rickard, 2018](https://pdf.retrievalpractice.org/transfer/Pan_Rickard_2018.pdf) show that transfer from retrieval practice depends on factors including similarity of responses, retrieval success and elaboration. This supports deep recall and future unseen-task assessment.

## 2. Library evaluation, version and configuration

| Candidate | Benefits | Fit |
|---|---|---|
| Py-FSRS 6.3.4 | Python, MIT, direct server integration, typed state serialization, configurable steps, target and interval cap, and optional optimizer | Selected by HLD and RE-01 |
| FSRS Rust (`fsrs-rs`) | Rust implementation and optimization ecosystem, useful for high-throughput experiments | Additional binding and state compatibility effort for Python MVP |
| TypeScript FSRS | Convenient in JS applications and browser demonstrations | Server-mediated Python scheduling remains authoritative, and client-side scheduling adds divergent state risk |
| Hand-coded FSRS-6 | Direct control of implementation | High maintainability cost, numerical and edge-case divergence risk |
| FSRS-7 | Documented newer model, short/long stability and fractional-day modeling | Different state and interval semantics, and evaluate independently in a later versioned migration |

Sources: [PyPI release](https://pypi.org/project/fsrs/6.3.4/), [Py-FSRS releases](https://github.com/open-spaced-repetition/py-fsrs/releases), [tagged project metadata](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/pyproject.toml), [FSRS Rust](https://github.com/open-spaced-repetition/fsrs-rs), [TypeScript FSRS](https://github.com/open-spaced-repetition/ts-fsrs), [FSRS algorithm versions](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm).

At verification, the official release and package metadata identify v6.3.4 as the latest published Py-FSRS release, released November 29, 2026. It implements FSRS-6, supports Python >=3.10, uses `typing-extensions`, and has an optional optimizer extra with ML dependencies. The scheduler-only package is sufficient for the MVP. FSRS-7 is independently documented upstream, and a package version and algorithm version are distinct and must be persisted separately.

Lock the wheel and dependencies in the backend dependency lockfile at implementation. PyPI lists the v6.3.4 universal wheel SHA-256 as `53c9f3fa971cbb7cc8e16e920b7cb83720e82e9139d0b622a3954cd2444e36b1`. Validate installation and checksums in CI. No optimizer installation in the request path. Evaluation of optimizer requirements and minimum useful DSA sample size belongs to the future calibration project.

### 2.1 Configuration v1

Use a thin Python adapter, with explicit arguments on construction. Immutable `scheduler_configs.parameters` stores an object with the algorithm identifier, exact weight vector, step seconds, maximum interval, fuzzing settings and serializer identification. Target retention lives in its existing dedicated column. The engine version is `6.3.4`, and `state_schema_version=1`, and `policy_version='revision.v1'`. Store all defaults explicitly rather than implicitly inheriting package defaults on upgrades.

```python
from datetime import timedelta
from fsrs import Scheduler

WEIGHTS = (
    0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334,
    3.0194, 0.001, 1.8722, 0.1666, 0.796, 1.4835,
    0.0614, 0.2629, 1.6483, 0.6014, 1.8729,
    0.5425, 0.0912, 0.0658, 0.1542,
)

def make_scheduler(retention: float) -> Scheduler:
    return Scheduler(
        parameters=WEIGHTS,
        desired_retention=retention,
        learning_steps=(),
        relearning_steps=(timedelta(days=1),),
        maximum_interval=365,
        enable_fuzzing=False,
    )
```

| Zero-based weight positions | Role |
|---|---|
| 0–3 | Initial stability for ratings 1–4 |
| 4–7 | Initial and subsequent difficulty, damping and mean reversion |
| 8–10 | Long-term successful recall stability gains |
| 11–14 | Long-term post-lapse stability |
| 15–16 | Hard penalty and Easy bonus on successful long-term recall |
| 17–19 | Same-day stability update |
| 20 | Forgetting-curve decay |

The application validates exactly 21 finite weights against the tagged implementation bounds (including positivity where required), and supplied weights are server-controlled. Retention uses exact decimal values at four fractional digits as in the database and OpenAPI (`0.0001` through `0.9999`). The settings UI guides users to 0.80–0.95 and displays higher workload at higher targets. Preserve the wider approved API range and validate finite values, decimal precision and safe output. The model's whole-day min/max and step policy bound schedule intervals at extremes. Avoid silently clamping a requested retention value. Show 90% initially.

### 2.2 Verified Py-FSRS behavior

The [tagged scheduler source](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/fsrs/scheduler.py) and [Card source](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/fsrs/card.py) establish the following contracts.

- `Card(card_id=..., due=...)` starts in Learning with step 0 and unknown stability/difficulty, and missing IDs otherwise default to wall-clock milliseconds with a sleep. Provide a deterministic integer ID from the originating UUID (`uuid.int`) to avoid collisions during burst imports. It is an opaque Python integer in private JSONB, never a JavaScript numeric identifier.
- `review_card(card, rating, review_datetime, review_duration)` returns a copied updated card and library log. Always provide an explicit timezone-aware UTC instant. Duration is milliseconds or null. Translate application seconds to milliseconds once, and duration does not determine the state update.
- `get_card_retrievability(card, current_datetime)` accepts an explicit instant. The source uses whole elapsed days (floored, nonnegative) and yields zero if no last review/stability exists. Map the latter to API null because the learner is unassessed. The model has coarse same-day retrievability even though it updates short-term stability separately.
- Learning without steps graduates to Review on the very first rating, including Again. Thus an initial failure produces a Review card due after an FSRS-computed interval (one day at 90% default) with a failure event. A later Again from Review enters Relearning for one day. In Relearning, Again resets step 0 for one day, Hard stays in step 0 for 1.5 days, Good/Easy graduate to Review using calculated whole-day intervals. These are exact durations from the library, including the 36-hour Hard behavior.
- Review intervals are rounded to nearest whole day by Python `round`, then constrained to 1–365 days, and 24-hour and 36-hour steps bypass that day rounding. Same-day success is constrained by the short-term stability rule. Fuzzing is disabled. Do not alter resulting due times to force grade-interval ordering or fit a local calendar slot.
- `Card.to_dict()/from_dict()` and JSON methods preserve ID, state enum, step, stability, difficulty, due and last review. `Scheduler.to_dict()` contains configuration, with step durations encoded in seconds. Guard parsing by a versioned envelope and validate before constructing runtime objects.

Verification level is static official package and tagged-source verification. An isolated pip install was attempted in the design workspace but the available package index returned no matching distribution. Numerical examples in this document are calculated from the tagged source equations. Running the actual pinned installed wheel, verifying its integrity, serialization and equivalent outputs is an explicit implementation gate in Section 18.

## 3. Grades and assessment rubric

The learner evaluates recall before consulting notes and reports one explicit rating. Treat complexity, reasoning, edge cases and implementation as mode-specific quality evidence. A missing core algorithm is an Again irrespective of eventual completion after learning. Self-reported implementation errors unrelated to the remembered algorithm need not lower the core-recall rating automatically.

| Wire grade | Py-FSRS rating | Learner rubric | Examples |
|---|---|---|---|
| `again` | Again (1) | Unable to retrieve a viable core approach, guessed incorrectly, or a hint/reveal supplied the missing algorithm | Couldn't recall binary-search invariant, and needed the sliding-window technique explained. |
| `hard` | Hard (2) | Retrieved the viable approach but with considerable struggle or limited prompting, and substantial missing details that do not invalidate it | Remembered DP recurrence after effort but needed a minor boundary hint. |
| `good` | Good (3) | Independently retrieved and adequately explained the approach at ordinary effort for the chosen mode | Explained BFS and complexity and reconstructed the required steps. |
| `easy` | Easy (4) | Fluent, confident independent recall including the mode's essential checkpoints | Immediately derived two-pointer invariant and edge cases without help. |

For quick mode, Good/Easy require core idea and complexity. For deep mode, require a coherent derivation and essential edge cases. For full mode, require reconstructing the core algorithm, and a minor syntax mistake alone is compatible with independent recall, while inability to implement core algorithm calls for Hard or Again. If an answer reveals a central missing idea, select Again. Hard is a model success and should mean that the core approach was retrieved, even if the learner needed a limited prompt. The rating follows learner assessment, with server validation of assistance/recall consistency. No automatic rating from difficulty band, acceptance verdict, time or AI.

### 3.1 Grade validation

`ReviewGrade` requires `grade` and nullable `independent_recall`, with optional nullable integer `active_seconds`. Apply this table after checking session status and base version.

| Session observations | Valid feedback |
|---|---|
| Neither hint nor notes reveal | All grades consistent with actual recall, and Good/Easy imply independent recall when an observation is supplied, and Again implies failure of core recall. Hard may be independent or limited assistance reported outside the session (record hint). |
| `hint_used=true` or `notes_revealed=true` | Again/Hard, independent recall false or null. |
| `independent_recall=true` and assistance | 422 contradictory observation, and no changes. |
| `grade=again` with `independent_recall=true`, or Good/Easy with explicit false | 422 contradictory feedback under the core-recall rubric. A null observation is accepted for coverage. |
| Non-enum grade, missing required field, negative or excessive active seconds | 422 with field errors, and no changes. |

UI supplies explicit observation where possible, with null representing unanswered. Validate active_seconds as a nonnegative integer within `ceil(ended_at - started_at in seconds) + 2` seconds (v1 rounding tolerance) for complete/skip. The field can be null when timing was unavailable. Reject an elapsed interval beyond the session expiration for new grading. If a learner independently recalls before revealing feedback, the UI encourages completing the independent review first, and any assistance recorded before completion disallows Good/Easy and independent true according to the approved schema. This conservative MVP rule means assistance and quality are partly confounded. Evaluate separately in metrics.

## 4. Memory state, difficulty, stability, retrievability and retention

Distinguish model state, application eligibility, initialization and externally supplied difficulty.

| Concept | Meaning and storage |
|---|---|
| Eligibility | `active` for live solved problem, and `suspended` for previously scheduled unsolved/merged records. No schedule for never-solved records. |
| Initialization | `estimated` from solve evidence awaiting first explicit grade, and `reviewed` after any grade including Again. |
| Library state | Learning, Review or Relearning, plus step. Stored inside full `card_state`. |
| Difficulty D | Learned memory difficulty, continuous 1–10. Stored as nullable projection. Not the platform problem's easy/medium/hard band. |
| Stability S | Number of days at which predicted recall falls to 90% in FSRS-6, and strictly positive finite when reviewed. |
| Retrievability R | Predicted recall at an evaluation time, 0–1. Compute on demand using state's model and elapsed time. Null until first grade. |
| Desired retention r | Configured target probability used for choosing a next interval, and preferences current and config applied may differ. |
| Due instant | Authoritative UTC instant from the adapter, and eligibility evaluated with server time. |

Using FSRS-6 notation, let `t` be whole elapsed days since last review and `a=w[20]`. With defaults, `a=0.1542`.

```text
f = 0.9^(-1/a) - 1
R(t,S) = (1 + f*t/S)^(-a)
I(S,r) = S * (r^(-1/a) - 1) / f
```

The ordinary next interval is the bounded rounded `I`. At `t=S`, `R=0.90`. Successful ratings use prior D/S/R, the grade and parameterized gains, and failure uses the lapse stability model or same-day rule. For the first grade, S is the corresponding initial weight and D comes from the rating and initial-difficulty weights. All state evolution and scheduling in production delegate to the pinned adapter. The formulas explain the model and provide independent checks.

Example for a card with S=10 days, ignoring relearning steps and rounding until the final interval:

| Desired retention | Calculated days | Rounded interval |
|---:|---:|---:|
| 80% | 33.16 | 33 days |
| 85% | 19.06 | 19 days |
| 90% | 10.00 | 10 days |
| 95% | 4.03 | 4 days |

At 10, 20 and 30 elapsed days, predicted retrievability is approximately 90.0%, 84.6% and 80.9%. Same-day R is 1.0 for reviewed cards under this version's whole-day calculation. R is a probability conditional on available observations, and a target is approximate because of rounding, limits, prescribed steps and overdue behavior. Sources: [FSRS-6 equations](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm#fsrs-6), [tagged scheduling implementation](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/fsrs/scheduler.py).

## 5. Initialization of solves and imported history

Use the same idempotent `RetentionService.initialize_or_transition` method for manually entered solves, accepted imported submissions, bulk rows and corrections. Library owns effective status and provenance. Eligibility changes happen in the same library transaction. A trustworthy first solve date is an input for the metadata snapshot and historical backlog ordering. It is never a fake review instant.

```text
if effective status becomes solved and live record has no state:
    config = get_or_create_config(current_preferences.target_retention)
    card = adapter.new_card(card_id=origin_problem_uuid.int, due=server_now)
    INSERT revision_state(active, estimated, due=server_now,
        difficulty=null, stability=null, last_review=null, version=1,
        config_id, serialized card, initial_solve_at, initial_solve_precision)
    APPEND schedule_change(initialize, prior=null, resulting_state, version=1)
    INSERT due_work_occurrence(version=1, due_at=server_now,
        eligible_from_at=server_now, closed_at=null)
else if remains solved and active:
    preserve state and all evidence
else if becomes attempted or unsolved and has active state:
    suspend as described in Section 14
else if becomes solved and state suspended:
    resume preserved schedule as described in Section 14
```

| Input | Initialization |
|---|---|
| New solve now with known timestamp | Due now, estimated, initial solve timestamp and precision instant. |
| Historical solve 180 days ago | Due at import/eligibility time, estimated, and preserve date/time and precision. |
| Historical date-only solve | Normalize to midnight of the learner's import-time IANA timezone, preserve original date, timezone and granularity in source provenance. |
| Unknown solve date | Due at import time, initial solve and precision null. |
| Multiple accepted submissions | One revision state. Initial solve snapshot from earliest supported effective fact at initialization. |
| Previously solved record reimported | Preserve existing state/version. Later older evidence improves library metadata, and retain original initialization snapshot for audit. |
| Attempted or unsolved | No initial FSRS state until status becomes solved. |

An unknown or partial solve source is not evidence of poor recall. Confirmed accepted submissions and user-asserted solves both support solved eligibility according to the approved evidence rules. Neither proves an independent solve. No synthetic `review_events`, no backdated due occurrences, and no imputed D/S from platform difficulty or solve age.

## 6. Review scheduling, due queue, intervals and priority

The backend queries eligible live roots using the partial due index. A card is due when `due_at <= as_of`, and it is overdue when `due_at < as_of`. The client may start an early review explicitly. Any completed grade advances the state through the same engine. Early reviews are marked as such based on session start, excluded from due recall metrics. Closing an early occurrence still resolves its schedule opportunity according to Section 16.

Use one UTC `as_of` per query, generation or page sequence. Return `max(0, floor((as_of - due_at).total_seconds()))` in `overdue_seconds`, and count due/overdue/estimated active roots independently of page size. `sort=due` orders due time ascending then UUID. The live keyset cursor binds tenant, filters, sort, evaluation instant and ordering tuple, with bounded page size 1–100. Mutations occurring between pages can change the result, and regenerate on explicit refresh.

### 6.1 Priority policy v1

Prioritize established retention risk, ensure initial assessments progress through the planner reservation, and provide explainable reasons. For reviewed state, the prior scheduled interval is the difference between current due and last graded review when both valid (including 24/36-hour steps). On missing/invalid interval use 24 hours. Use normalized severity to distinguish a one-day overdue card scheduled every two days from one scheduled every 90 days.

```text
interval = max(86400, (due_at - last_review_at).seconds_total)
overdue = max(0, (as_of - due_at).seconds_total)
severity = overdue / interval

band = 0 if reviewed and (card.state == Relearning or severity >= 1)
       1 if reviewed otherwise
       2 if estimated

priority tuple (smaller sorts earlier):
    reviewed: (band, -severity, -carried_flag, due_at, problem_id)
    estimated: (band, 0, -carried_flag, due_at,
                solve_time_missing, known_initial_solve_at_or_sentinel, problem_id)
```

Compute carrying from relevant previous pending/deferred/skipped tasks during plan generation, and outside planning use no carry flag or the same persisted relevant lineage. A known older solve can break ties in the initial queue, prioritizing oldest known dates with unknown dates after known ones for identical eligibility time. Unknown-date records still progress via due age and reserved budget. Rational severity can be sorted deterministically with sufficient fixed precision or cross multiplication. Use explicit reason strings in `priority_reason` such as `relearning_due`, `overdue_full_interval`, `due_review`, `initial_assessment`, or a human-readable equivalent agreed in the UI, and no new enum or numeric public field needed. Include predicted recall in `revision_state` for explanation. Planner uses this ranking with Section 13 reservations rather than altering schedules.

Example at 10:00 UTC (all due):

| Card | Prior interval | Overdue | Severity | Band |
|---|---:|---:|---:|---|
| Relearning A | 1d | 0d | 0.00 | Urgent |
| Reviewed B | 2d | 3d | 1.50 | Urgent, first by severity |
| Reviewed C | 30d | 3d | 0.10 | Established |
| Estimated D | Unknown | 10d since import | — | Initial assessment, eligible for reservation |

Order by urgency, B then A then C then D except explicit initial-assessment reservation in a budgeted plan. Late practice uses actual elapsed time for the model update. No overdue multiplier is applied to stability, and skipping or delaying does not decrease D/S directly. R decays with elapsed time.

### 6.2 Concrete due-date examples

The values below are calculated from the tagged v6.3.4 source and approved v1 configuration, rounded for display. Implementation acceptance tests run these examples against the installed package without fuzzing. Every listed timestamp is the graded completion timestamp, with due computed exactly from it.

Initial assessment at `2027-01-01T10:00:00Z`, independent alternatives for a fresh card at 90% target:

| First grade | Initial D | Initial S (days) | Next due (UTC) | Model state |
|---|---:|---:|---|---|
| Again | 6.4133 | 0.2120 | Jan 2 10:00 | Review |
| Hard | 5.1122 | 1.2931 | Jan 2 10:00 | Review |
| Good | 2.1181 | 2.3065 | Jan 3 10:00 | Review |
| Easy | 1.0000 | 8.2956 | Jan 9 10:00 | Review |

A contiguous example using Good, Good, Again, Good:

| Review instant UTC | Grade | Prior R | Resulting S (days) | Next due UTC | State |
|---|---|---:|---:|---|---|
| Jan 1 10:00 | Good | null | 2.3065 | Jan 3 10:00 | Review |
| Jan 3 10:00 | Good | 0.9095 | 10.9643 | Jan 14 10:00 | Review |
| Jan 14 10:00 | Again | 0.8998 | 1.5383 | Jan 15 10:00 | Relearning |
| Jan 15 10:00 | Good | 0.9268 | 3.5539 | Jan 19 10:00 | Review |

For a lapse followed by Hard at Jan 15 10:00, the single relearning step is extended to 36 hours, due Jan 16 22:00. If overdue until Jan 17, calculate the grade with the true current instant. Neither planner deferral nor the UI can rewrite the last reviewed timestamp to the previous due date.

## 7. Revision modes

All modes start with a hidden-answer prompt. Show problem title, allowed original problem link, difficulty if available and instructions. Hide notebook approaches, prior code, complexity answers, patterns that reveal the solution, and previous feedback from the assessment view. Link to the problem statement at the platform when possible, and learner-supplied problem context can be used when unavailable. A bare problem title insufficient for recall permits skipping or opening the source manually. No generated hint or automatic code execution in MVP.

| Mode | Learner activity | Evaluation checkpoints | PRD range / default |
|---|---|---|---|
| `quick` | Recall concept and high-level algorithm verbally or in private draft | Approach, complexity, central reason it works | 2–3 min / 180 s |
| `deep` | Derive algorithm, pseudocode and correctness reasoning, and test edge cases mentally | Core derivation, complexity, invariant or recurrence, representative boundary | 5–10 min / 600 s |
| `full` | Reimplement from scratch in learner's editor or original platform, and optionally compare with personal notes after recall | Core reconstruction, edge cases, implementation quality and complexity | 15–30 min / 1800 s |

The recommendation and actual mode are separate persisted fields. The user can select any mode at start and override plan tasks via the approved plan item mutation. `ReviewStart.mode` is optional. There is no mode PATCH endpoint for sessions in the approved contract, and if the learner wants to change the actual mode on an already-open session, skip that attempt and start an explicitly chosen fresh session. Do not treat the skipped attempt as a graded event. Detailed in-session mode editing would need an approved API extension. The code they write or notes they maintain remain personal notebook data handled by existing contracts, separate from the review grade.

## 8. Adaptive mode selection and duration estimates

Use `revision.v1` deterministic recommendation policy per active root. Derive recent grade statistics from actual active-schedule lineage, most recent three graded events, and elapsed schedule interval from current state. When a merge selects one of two schedules use that chosen chain for scheduling-derived recommendations, with original histories accessible for display. Include known effective platform difficulty band as a contextual signal. Unknown difficulty is a distinct nullable value, treated neutrally.

```text
if estimated: baseline = quick
else if at least two Again grades in the most recent three,
        or three consecutive Hard grades: baseline = full
else if last grade in {Again, Hard} or card in Relearning:
        baseline = deep
else if difficulty_band == hard or scheduled_interval >= 30 days:
        baseline = deep
else if at least two latest grades are Good/Easy without assistance:
        baseline = quick
else: baseline = deep if difficulty_band == medium else quick
```

Use the most recent completed grade observations only. Missing history for a reviewed state (for example after reconciliation) is conservative: rely on chosen lineage, then state and applicable difficulty when unavailable. A very stable difficult problem recommends an occasional deeper assessment, providing richer feedback without a separate card. Thresholds are provisional, and measure mode frequency and recall outcomes.

1. Estimate baseline mode duration. If remaining automatic plan capacity fits, keep baseline.
2. If it does not fit, attempt one shorter suitable mode (full → deep → quick, deep → quick) when that mode fits the budget and the user accepts automatic recommendations. The planner can preselect the shorter actual mode with the original recommendation visible and explanatory reason. For repeated failures, prefer deferring full or offering deep, and quick can assess core recall when no deeper work fits and the learner agrees.
3. If even quick cannot fit, keep the problem in overflow. Never silently mark a failed review fixed or completed. Manual overrides persist and can exceed the initial plan only through explicit budget or estimate adjustments.

Duration estimator uses completed actual modes with non-null positive active seconds, excluding invalid timing and using the last 5 eligible observations for the same problem and mode when at least 3 exist. Otherwise use recent learner history (up to 20 analogous same-mode, same known difficulty band events, and at least 5) then mode defaults. Set estimate to median rounded up to 30 seconds and clamped to PRD mode bounds. Keep raw observed duration independently, including genuine longer sessions. These are conservative forecasts, not time limits. Estimate on the same `as_of` snapshot, and avoid per-card N+1 queries by batching latest samples and per-mode statistics. `recommended_mode` and `estimated_seconds` in `DueProblem` reflect default recommendation, and plan items carry recommended and actual mode plus estimate for actual work. Show requested manual mode/estimate distinctly.

Example. A recently failed hard problem recommends deep at 600 s. Only 240 seconds remain. A three-minute quick assessment can fit if the learner accepts the downgrade, keeping baseline deep visible. If repeated failures demand 30 minutes, a 10-minute deep review may be accepted instead, or the full session remains in overflow. A completed full review lasting 1,950 seconds records 1,950 while the next estimated full duration is bounded to 1,800.

## 9. Assistance, independent recall, skips and incomplete reviews

A session owns monotonic `hint_used` and `notes_revealed` flags. `POST /review-sessions/{id}/assistance` accepts `kind='hint'|'notes_reveal'`. Hint is explicit learner-reported assistance (including third-party hints), and return acknowledgment without generating content. Reveal returns user-owned approaches only after the transaction persists the assistance event and session flag. Use idempotency keys so a repeated request does not duplicate evidence. Multiple distinct acknowledged actions can have separate assistance events. A learner who consulted the external editorial or personal notes outside the platform reports a reveal or hint, and the platform cannot independently detect those exposures.

| Action | Session/evidence effect | Scheduler effect |
|---|---|---|
| Start | Open, and snapshot version, due, recommended/actual modes and due eligibility | None |
| Independent recall | Explicit observation on grade | Grade only on completion |
| Hint | Append assistance, and flag true | None until graded |
| Notes reveal | Append assistance, and flag true before returning approaches | None until graded |
| Skip | Terminal skipped, optional reason and valid active seconds | Due state and occurrence remain open |
| Close tab/network loss | Open until timeout or explicit skip, and re-open same session if valid | None |
| Abandonment | Terminal abandoned, observations preserved, and no inferred feedback | None |
| Superseded by another grade/merge/status correction | Terminal stale, and return conflict if attempted completion | None from stale session |

Validate grade flags under server locks (Section 12). If the learner reveals without assessing, the UI can offer Again for a failed retrieval or skip if they never attempted retrieval. A timer alone cannot produce Again. A session that reaches the estimated duration can continue or be skipped. For idle session cleanup adopt a v1 operational timeout of 24 hours since `started_at`, preserving valid assistance and recorded observations, and expire on subsequent session interactions or bounded tenant maintenance. The feature requires no additional public route or job kind. Explicitly mark `abandoned` under the normal lock order, and a stale or graded session remains terminal. Until the timeout an interrupted session can be resumed from its safe prompt and server flags. A resumed session does not have durable draft state in MVP, but the online-first client preserves input in memory where feasible.

## 10. Failure, relearning, repeated failures and lapses

A lapse means Again on an existing Review-state card, using the library's state semantics. Again on a fresh Learning card with disabled learning steps yields Review, and repeated Again in Relearning is a failed relearning attempt. Count these categories explicitly from immutable before/after card snapshots, and total Again is a broader failure count. No separate mutable lapse counter is required. Use the following transition diagram.

```mermaid
stateDiagram-v2
    [*] --> Learning: initialize unassessed
    Learning --> Review: first grade (all four)
    Review --> Review: Hard / Good / Easy
    Review --> Relearning: Again (24 hours)
    Relearning --> Relearning: Again (24h) / Hard (36h)
    Relearning --> Review: Good / Easy (FSRS days)
```

Eligibility active/suspended and initialization estimated/reviewed are orthogonal to library states, and suspension preserves the library card. An initial Again remains in Review state but is a graded failure, never a mastery classification. Under high or low retention, its calculated first interval may be larger than one day due to the model and bounds. The 24-hour mandatory step applies to lapses and failed relearning, as approved.

Suggest recovery after failure: show the learner their available notes after recording the appropriate assistance when in-session, invite them to reconstruct the core idea, correct their notebook and schedule the next independent attempt. User may grade early during a separate valid session, and completing repeated sessions immediately after viewing notes can inflate self-assessed success. UI reminds learners to wait for meaningful independent retrieval and to record any retained assistance. Due metrics and calibration report short intervals separately. The planner puts due Relearning items in its urgent band and recommends deep/full on repeated failures per Section 8. Repeated failure triggers an explanatory challenge indicator derived from history, never automatic deletion, suspension, grade substitution or additional state resetting. If the card has genuinely been solved again, an explicit independent review is still needed for updating its FSRS state. Full reimplementation mode supports remediation without adding a new mastery test in MVP.

## 11. Target retention, timezone and scheduling edge cases

### 11.1 Prospective preferences (DB03)

`PATCH /preferences` validates the target and IANA timezone and requires the approved ETag, CSRF and other preconditions. Record an immutable preference change. It affects future initializations and the next graded review of each existing card. Retention preference changes alone produce no schedule change, new occurrence or version increment in `revision_states`.

Example: Ada's card is due Jan 14 with applied target 90%. On Jan 6 she selects 95%. Until grading, `applied_target_retention=0.9`, `current_target_retention=0.95`, and Jan 14 remains the due date. On Jan 14, the adapter uses the same prior state plus the 95% config, and event stores both prior and new config IDs. If resulting stability were 10 days, the next interval for 95% would be 4 days instead of 10 days. A later target change before completing an already-open session applies the current committed preference at the review transaction's read point. Return both targets where different, and the completion replay returns its original snapshot.

### 11.2 Time representation

- Store and pass UTC-aware instants using `timestamptz`. Normalize API output to approved ISO 8601 instants. Use an injected server clock for deterministic testing. Obtain `started_at` only after base state lock, and derive `due_at_start` exactly from base due and start time. Obtain completion time after locking and validation. Review time is the session's end instant as required by migration 003. Compute actual elapsed seconds from previous review instant, and use null for initial assessments.
- UTC elapsed durations are independent of learner timezone. Whole elapsed days for FSRS follow tagged library behavior. Plan calendar dates, reporting weeks and upcoming buckets use learner IANA timezone, evaluated with half-open UTC bounds obtained from local midnight and next local midnight. DST transitions can produce 23/25-hour calendar days. If a timezone has a skipped local date, treat the skipped bucket as empty, and choose first valid instant of the date for midnight gaps and earlier fold for overlaps when resolving date boundaries. Reject invalid timezone names.
- A 24-hour lapse at `2027-03-13T14:00:00Z` is due `2027-03-14T14:00:00Z`, even if the local clock shifts by an hour in America/New_York. Timezone preference change updates grouping, future plan generation and display, while existing absolute due/start/review instants and stored plan timezone snapshots persist.
- Known date-only solves follow the integrations normalization contract. Keep local date/timezone provenance. No fabricated time for undated history. Historical age is informational, and FSRS elapsed time is from the previous genuine review only.

### 11.3 Edge-case policy

| Case | Handling |
|---|---|
| Exact due instant | Due and `overdue_seconds=0`. |
| Early session starts before due, finishes after due | `eligible_due=false` based on start snapshot, and use actual valid completion instant for FSRS. |
| Very overdue card | Use actual elapsed time, and priority severity increases, and preserve due timestamp until grade or explicit audited change. |
| Multiple reviews same UTC day | Allow distinct explicit valid sessions, and model uses same-day stability and whole-day R, and separate short-interval metric stratum. |
| System clock moves backward | Detect completion before start or last review, and roll back grading and return safe temporary scheduling failure. Retry with the same key once clock is sane. Never advance with negative elapsed time. |
| Extremely high/low retention | Validate approved range, and library bounds 1–365 days for ordinary Review intervals, and explain cap/floor and workload. |
| Suspended state with overdue due | Hidden from due/plan counts, and restoring solved eligibility preserves absolute due and creates new current opportunity. |
| No title/difficulty/notes | Prompt falls back to available approved metadata, and no inferred complexity/rating. Learner can use original link or skip. |
| Bad serialized state, unsupported engine version, nonfinite output | Fail safely with correlated diagnostic, no partial grade or auto-reset, and repair/version migration via reviewed operational process and audit. |
| Concurrent preference edit | Grade reads one committed preference snapshot. Store resulting config and current target in original result, and subsequent reads reflect latest preference. |

## 12. Session lifecycle, concurrency, idempotency and interfaces

### 12.1 Components and boundaries

```mermaid
flowchart LR
    Web[Next.js PWA] --> API[FastAPI review routes]
    API --> Sessions[Revision Session Service]
    Sessions --> Retention[Retention Service]
    Retention --> Adapter[Versioned Py-FSRS adapter]
    Sessions --> Notebook[Notebook Service]
    Retention --> Planning[Planning Service]
    Library[Library and imports] --> Retention
    Preferences[Identity and preferences] --> Sessions
    Retention --> DB[(PostgreSQL)]
    Sessions --> DB
    Planning --> DB
    Metrics[Progress and exports] --> DB
```

Use domain services in the modular Python backend and shared SQLAlchemy unit of work. The adapter is pure for explicit input config, serialized card, rating, review instant and duration. It never calls databases, reads environment time, selects modes or knows platform identities. Application code owns transaction orchestration, grades, due projection and event writes. API/worker share library eligibility logic. No additional service, broker, background FSRS job or client scheduling authority is required.

Internal contract sketches (Python domain values, not new HTTP payloads):

```python
class SchedulerAdapter:
    def new_card(self, card_id: int, due_at: Instant) -> CardSnapshot: ...
    def validate(self, card: CardSnapshot, config: Config) -> None: ...
    def retrievability(self, card: CardSnapshot, config: Config,
                       as_of: Instant) -> float | None: ...
    def review(self, card: CardSnapshot, config: Config, grade: Grade,
               reviewed_at: Instant, active_seconds: int | None) -> ScheduleResult: ...

class RetentionService:
    def initialize_or_transition(self, uow: UnitOfWork, problem: EffectiveProblem,
                                 now: Instant) -> RevisionState | None: ...
    def get_due(self, tenant: Tenant, filters: DueFilters,
                as_of: Instant, cursor: Cursor | None) -> DuePage: ...
    def propose_mode(self, evidence: RecallEvidence,
                     available_seconds: int | None) -> ModeRecommendation: ...
    def apply_grade(self, uow: UnitOfWork, session: LockedSession,
                    feedback: ReviewFeedback, now: Instant) -> ReviewCompletion: ...
```

`ScheduleResult` contains serialized updated card, D/S projections, next due, last review, library log fields necessary for reproducibility, and evaluated pre-review R when available. The `UnitOfWork` includes tenant context. Methods that accept a locked row are used only after locking and revalidating version in the surrounding transaction.

### 12.2 Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Open: start
    Open --> Open: hint / reveal / resume
    Open --> Graded: valid completion and commit
    Open --> Skipped: skip
    Open --> Abandoned: timeout
    Open --> Stale: state/version invalidated
    Graded --> [*]
    Skipped --> [*]
    Abandoned --> [*]
    Stale --> [*]
```

Server allows simultaneous open sessions for the same active problem, each referencing a base revision-state version and base due timestamp. This enables recovery across devices. A grade wins once for that version. All competing open sessions at the obsolete version become stale in the committed transaction. An invalid terminal request cannot reopen the session. The assistance event and flags are append-only/monotonic. Only an open session at current version can receive new assistance, with notes loaded under tenant authorization. Access of already-recorded response on equivalent retry follows persisted idempotency and no-store behavior.

### 12.3 Grade transaction

Use READ COMMITTED, short row-lock transactions and version checks. Adopt approved shared lock order: account active shared lock, profiles/jobs if relevant, learner problem IDs sorted, revision state, sessions sorted, plans/items sorted. Preference edit holds its own preference row and account lock. Grade reads current committed preference under this order with statement snapshot, and it records exactly that configuration. Serialize duplicate idempotency claims in the existing operation table using transaction-safe uniqueness and short waiting. Do not hold locks during remote fetches or UI interaction.

```text
complete(user, session_id, feedback, idem_key):
    authorize application session and CSRF; validate request shape
    resolve semantic request hash / equivalent idempotency replay
    BEGIN TENANT TRANSACTION
      lock account (active), problem root, revision state, affected sessions in order
      if session graded:
          compare semantic feedback with event; return original completion or 409
      if terminal: return 409 (unless equivalent terminal mutation replay)
      if timeout: mark abandoned and commit conflict
      if merged/inactive/state version differs:
          mark open session stale; commit conflict (survivor_id where applicable)
      validate grade rubric, assistance, observations, duration and base references
      now = server clock; validate monotonic temporal consistency
      read current preferences; resolve immutable scheduler config
      prior = snapshot(state, prior_config)
      result = adapter.review(prior.card, new_config, grade, now, active_seconds)
      validate result finite, time ordering and state invariants
      append review_event(base_version, resulting_version=base+1, snapshots,
                          prior/new configs, session evidence, due_at_before,
                          eligible_due=session.due_at_start, reviewed_at=now)
      update revision_state from result, initialization=reviewed, version=base+1
      close prior due occurrence as graded with event ID, closed_at=now
      insert next due occurrence with eligible_from_at=now, due=result.due
      mark session graded, ended_at=now, observations and version
      reconcile plan rows for exact prior version and mark obsolete sessions stale
      set users.activated_at once if first graded review of a recorded solve
      persist replayable original completion and idempotency result
    COMMIT
    return 200 ReviewCompletion
```

Grade consistency is enforced by migration 003: event unique by session and `(user_problem_id,base_state_version)`, resulting version increments, session/event observations match, event due after review, new state version has exactly one evidence event/change and active state has matching open due occurrence. Validate additional cross-table invariants in services, including close exactly one previous open occurrence, no surplus open occurrences, session base references, finite state and equality of serialized/projection values. Use deferred FKs/triggers so multi-table write order does not create spurious failures before commit. Plan item direct completion references matching event problem and base version, and only one plan item per event. Any error before commit rolls everything back, including flags written during grade and idempotency result. A committed stale conflict is returned only after persisting terminal status. Unauthorized objects return 404 under tenant isolation.

Concurrency example. Devices A and B open at version 7. A grades Good and commits event E7 with resulting version 8. B's grade sees stale version, returns 409 and leaves version 8 intact. A lost acknowledgment is retried with original key and returns E7's original due/result, even if another review has already advanced to version 9. An import that corrects status or a reconciliation can win first and suspend/migrate version, and the same stale handling applies. An assistance reveal racing a grade is serialized on the same state/session locks: if assistance won, the grader sees the flag and validates accordingly, and if grade won, assistance rejected as terminal. Notebook payload is returned only after committed assistance.

### 12.4 Idempotency and recovery

Use approved `idempotency_records`, keyed by user, operation (including resource path) and key. Canonicalize request fields semantically, including nullable optionals. Same key and feedback returns the original result, and changed feedback yields `409 IDEMPOTENCY_KEY_REUSED`. Concurrent in-flight equivalent operation waits briefly or returns `409 REQUEST_IN_PROGRESS` with retry guidance. Preserve the original `ReviewCompletion` snapshot even after idempotency cache expiry (approved seven-day purge). Embed immutable completion-response-specific fields that are not derivable later in `review_events.resulting_state` envelope, including original plan item link/status and both target fields as at completion. `GET /review-sessions/{id}` returns that recorded terminal result. Recover equivalent grade after expiry by event/session and feedback, and never reinterpret result using present preferences, plan or alias links. Terminal skip equivalence is recoverable from session reason/duration, and operation-level idempotency covers routine start/assistance retries within the retention window. A genuinely new session after expiry has its own base version, and graded uniqueness and checks protect state.

Use client UUID keys for start, assistance, complete and skip as in OpenAPI. For network loss, the PWA shows pending status, retains in-memory feedback and retries the same key after reconnect or reads the session. Avoid repeating grade under a new key merely because the response was lost. No protected payload in service worker cache or shared storage. Keep transactions under beta latency budget, and bounded deadlock/serialization retry preserves semantic operation key. Scheduler failures return safe 503 or appropriate approved error envelope, log correlated diagnostic, and leave the session available for retry if it was still valid.

### 12.5 HTTP contracts

All paths relative to `/api/v1`, and authenticated operations follow the existing headers, request/response shapes and error schema in `api/openapi.json`. No new public request fields.

| Route | Existing contract and behavior |
|---|---|
| GET `/reviews/due` | Filters `type=all/estimated/reviewed`, optional platform, `sort=priority/due`, cursor and limit. Returns `DueProblemPage` with backlog (`due_count`, `overdue_count`, `unassessed_due_count`). |
| GET `/reviews/history` | Filters problem, grade, mode, from/to, pagination. Combined alias history when requested via live root. Return immutable `ReviewEvent` projections. |
| GET `/reviews/upcoming` | `days` 1–90 inclusive (default 7), and local daily buckets, counts, estimated seconds, overdue count and unassessed due count. Each active due instant counted once, and separate overdue backlog. |
| POST `/review-sessions` | `ReviewStart`: `problem_id`, optional `mode`, `plan_item_id`. 201, `ReviewSession`, Location. Validate live status, plan item's current state reference, and tenant. |
| GET `/review-sessions/{id}` | Current session with safe prompt, flags and original result when graded. |
| POST `/review-sessions/{id}/assistance` | `AssistanceInput.kind`, and 200 `AssistanceResult`, approaches returned only for notes reveal. |
| POST `/review-sessions/{id}/complete` | `ReviewGrade`, and 200 `ReviewCompletion`, immutable event + resulting revision state and related plan item snapshot. |
| POST `/review-sessions/{id}/skip` | `ReviewSkip`, and 200 terminal `ReviewSession`, no graded event. |
| PATCH `/preferences` | Existing `PreferencesPatch`, checked version, and prospective target changes. |
| GET `/plans/today`, GET `/plans/{date}`, GET `/plans/{date}/overflow`, POST `/plans`, POST `/plans/{date}/regenerate`, PATCH `/plans/{date}` | Existing planner contracts for persisted daily budget, task lineage, override, overflow and regeneration. |
| GET `/progress/reviews`, GET `/dashboard` | Existing recall summary and progress fields, and nullable/coverage-aware values. |

`RevisionState` projection contains `due_at`, `last_review_at`, `initialization`, `eligibility`, `difficulty`, `stability`, `estimated_recall_probability`, `applied_target_retention`, `current_target_retention`, `version`. Unknown D/S/R and last review are null for initial cards. `ReviewSession` includes safe prompt instructions, recommended/actual mode, base state version, due-at-start flag, assistance flags, started/ended, status, version and optional original result. Internal FSRS card payload and weight vector remain server-side (export uses approved export version). `ReviewEvent` wire model includes prior/resulting versions, grade, mode, timing, recall/assistance observations, due before and after, and engine/version/policy/target used. It does not expose internal serialized card details over ordinary review calls.

Example start and completion payloads using existing field names:

```http
POST /api/v1/review-sessions
Idempotency-Key: 0ea3d950-dc84-477b-850b-8359fd61ab12
X-CSRF-Token: <token>
Content-Type: application/json

{"problem_id":"20b14d0f-d165-4c10-84b7-9835b2201806","mode":"deep"}
```

```http
POST /api/v1/review-sessions/4a54d235-1c3b-4b56-a7ae-931c745d88e4/complete
Idempotency-Key: 74957ad0-f3bb-42d9-9098-2beb2760bcff
X-CSRF-Token: <token>
Content-Type: application/json

{"grade":"good","independent_recall":true,"active_seconds":420}
```

Representative resulting state portion of a valid completion (first Good, 90%, server completion Jan 1 10:00):

```json
{
  "due_at": "2027-01-03T10:00:00Z",
  "last_review_at": "2027-01-01T10:00:00Z",
  "initialization": "reviewed",
  "eligibility": "active",
  "difficulty": 2.118104,
  "stability": 2.3065,
  "estimated_recall_probability": 1.0,
  "applied_target_retention": 0.9,
  "current_target_retention": 0.9,
  "version": 2
}
```

D is rounded here for readability. Persist full precision. Completion includes the required `event`, `revision_state`, `session_status='graded'`, nullable `plan_item_id` and `plan_item_status` as specified in OpenAPI. Return an RFC 9457 Problem response for stale session with current version/survivor if available, `409` for terminal conflicts and incompatible reuse, `422` for rubric or invalid duration, `412` for stale ETag on preference/plan mutations, `428` if required precondition missing, `401/403/404` according to the approved authorization contract, and `503` for temporary scheduler/database unavailability. Error code `STALE_REVIEW` follows the approved error example. For additional safe domain error codes align with `Problem.code` conventions during implementation. No raw library exceptions or private content in responses/logs.

## 13. Initial historical backlog and workload control

Historical batch import can produce a large immediately eligible queue. Store the true due state for all solved records in the library transaction. The budgeted planner selects manageable batches, and no artificial future due dates or fake reviews to spread work. `unassessed_due_count` includes all current active estimated roots. Display reviewed due, overdue, unassessed and estimated workload separately using existing backlog, upcoming and overflow endpoints. Track the age of the initial backlog and actual assessment rate to avoid indefinite starvation.

Budget rule (`revision.v1`) merges the approved rank and planner policy with RE-04. Use seconds and deterministic selection.

```text
available = max(0, budget - sum(completed item estimates))
reserve capacity for existing manual pending items using actual estimates
if manual work + completed allocation exceeds requested budget: conflict
remaining = available - manual_pending_estimates

if estimated due candidate exists:
    initial_reserve = max(0, floor(0.25 * remaining) - manual_initial_estimates)
else:
    initial_reserve = 0

fill urgent reviewed candidates (band 0) first, using congruent mode/estimate
remaining_after_urgent = remaining - urgent_allocated
reserved_now = min(initial_reserve, remaining_after_urgent)

if at least one quick first assessment fits reserved_now:
    choose initial candidates by priority up to reserved_now
else if estimated backlog exists and no initial assessment is already planned
        and remaining_after_urgent fits a quick assessment:
    choose at least one initial candidate (minimum-progress exception)

use remaining capacity on reviewed band 1, then other estimated candidates
fit candidates with shorter appropriate accepted mode or leave in overflow
preserve manual, completed and other terminal items; avoid duplicate roots
```

The reserve applies to automatic capacity after manual work and previously completed allocation. It is reduced by already reserved manual initial assessments. Urgent established work can exhaust it, and carry backlog into subsequent plans and clearly report capacity shortfall. When no urgent work remains and a quick assessment exceeds 25% of a small automatic budget, the minimum-progress exception allows the learner to assess one. Estimates are bounded but budgets below a single appropriate review legitimately yield empty automatic selection with overflow. Determinism requires one snapshot time, policy version and stable candidate ordering. When a candidate does not fit, consider another without removing it from due work. Never reserve time beyond budget or set an artificial new FSRS interval to achieve an estimate.

Examples using conservative quick estimate of three minutes:

| Case | Work budget | Automatic outcome |
|---|---:|---|
| 500 imported, no established due | 30 min | At least 2 first assessments via 25% reservation and remaining initial work can fill the day (up to 10 quick). |
| 500 imported, regular established reviews available | 60 min | Five initial quick assessments using 15 min reserve, and up to 45 min reviewed work. |
| 500 imported, urgent reviewed work consumes 55 min | 60 min | One quick assessment fits remaining capacity, and the rest stays visible. |
| 500 imported, urgent reviewed work consumes all time | 30 min | No automatic first review this day, and all estimated due remain, and show workload shortfall. |

A learner performing exactly five first assessments daily would need 100 active days to assess 500 imports. Additional imports or interruptions may extend this period. As established cards generate future reviews, the workload varies. Offer plan-budget overrides, manual priority selection, and honest overflow forecasts. The 25% reserve is a tuning policy, not a claim of feasible workload for every library size.

## 14. Library, platform imports, planner and UI integration

### 14.1 Library lifecycle

| Library transition or event | Retention transaction |
|---|---|
| First effective solved | Initialize card + schedule change + due occurrence (Section 5). |
| Repeat source evidence or status remains solved | Preserve card, due, history and version. |
| Explicit correction or confirmed invalidation changes effective status away from solved | Lock root and state, and suspend, increment state version and append `suspend` change, close active occurrence as `suspended`, stale open sessions, supersede pending affected tasks, and preserve card data/due/notes/history. |
| Re-solving a previously suspended record | Resume with version increment + `resume` change, and insert open occurrence with current eligibility instant and preserved due_at, and pending planner reconciliation handles any now-due work. |
| Source unavailable, profile disconnected, partial import or missing verdict | Keep effective status and schedule per approved provenance rules. |
| Provisional record becomes canonical without duplicate | Retain state and original UUID, and no synthetic grade. |
| Reconcile duplicate | Follow DB02 choice rules and transaction described below. |

Reconciliation always locks both learner records in sorted order plus their state and relevant identity, and use checked versions. If both reviewed, require explicit active schedule selection, and if only one reviewed, prefer it, and otherwise use earliest eligible due and deterministic ID tie-break. Choose the winning full card snapshot including origin card ID and config, then copy it to the canonical live survivor with incremented survivor state version and `reconcile` change documenting origin ID, selected version and snapshots. Suspend duplicate alias with its own change if applicable, close obsolete occurrences as `reconciled` and create exactly one survivor occurrence if active. Stale open sessions for both records and reconcile pending plan items. Alias histories, review event IDs and original approaches remain reachable. Never concatenate the two model review sequences to create an invented memory estimate. Derived mode and lapse statistics follow the chosen active schedule lineage, traced through `schedule_changes.details`. Full history/reporting retains original event identities. Explicit correction of the effective status can require the chosen schedule to be suspended, and respect current root status and existing DB constraint.

### 14.2 Integration flow

```mermaid
sequenceDiagram
    participant P as Platform or file import
    participant L as Library service
    participant R as Retention service
    participant D as PostgreSQL
    participant U as Learner and planner
    P->>L: normalized provenance and solve evidence
    L->>D: lock and upsert in tenant transaction
    L->>R: effective status and solve metadata
    R->>D: initialize / preserve / suspend / resume
    D-->>L: commit library and learning state together
    U->>R: query active due work and modes
    U->>D: persist daily plan within budget
    U->>R: start and grade session
    R->>D: event, state, occurrence, session and plan transaction
    D-->>U: committed result and next due
```

Codeforces signed/private retrieval and source code collection remain outside MVP, and manual/bulk imports are first-class for all three platforms. Background sync, manual additions and bulk application use common effective-status resolver. Historical accepted submissions, date precision, team participation and source provenance continue to follow `PLATFORM_INTEGRATIONS.md`. Library edits to approaches, difficulty and topic overrides can change future mode recommendations, while an already-open session keeps its mode snapshot. Review accepts no code payload, platform API call or judge dependency in its transaction. A live problem can be used even when source synchronization is down.

### 14.3 Daily plan contract

Use HLD/DB planning rules. The planner owns persistent unique `(user_id, local_date)` plans and one item per `(plan_id,user_problem_id)`, budget, timezone snapshot, manual overrides and carry links. Due query is strictly as of server now. During generation, a planner may show work due later in the same local day separately in upcoming workload, but its automatic pending queue uses due eligible work at the snapshot, and regeneration after its due time can add it if time permits. Prioritize retention over new practice in MVP.

Before plan reads or explicit regeneration, reconcile existing task validity without silently replacing manual work. If a graded event matches a directly linked pending item and state version, mark it completed and assign event ID. Other pending tasks for the same obsolete version become superseded. If a review is ad hoc and no direct plan item link, supersede obsolete tasks and account for actual review duration separately, and no fake completed-item link. A linked graded Again is a completed review attempt with a failure outcome and new due work. Its plan item can be completed even though recall failed. One event can link at most one plan item. A skip leaves due work outstanding, can mark its relevant plan item skipped, and carry unfinished work later. Carry creates a new item with lineage only when the problem remains due and eligible, and old pending becomes deferred. Do not create duplicate items when a problem lapses or is reviewed early twice on the same local day, and later review can be ad hoc if unique existing task is terminal, and remain visible in due queue. Existing completed estimate consumes that day's planned allocation, and actual spent time is shown separately.

UI exposes queue overdue/initial counts, mode recommendation and actual mode, applied/current target, next date and prior grade/history, using existing fields. Active assessment views hide answers by default and reveal only through server acknowledgment. Users can retry missed acknowledgment, return to the queue, skip, or view result. Upcoming view is a snapshot of current due instants and estimates over 1–90 days, and future reviews can create additional future workload. It is not a forecast of all later FSRS repetitions.

## 15. Persistence, immutable history and algorithm versioning

### 15.1 Baseline mapping

| Existing table | Engine use |
|---|---|
| `scheduler_configs` | Immutable algorithm/package/policy version, schema version, retention, full parameters object and unique config hash. |
| `revision_states` | Current eligibility/initialization, due/last review, D/S projections, full card envelope, initial solve metadata, version and config. |
| `review_sessions` | Session mode/assistance/timestamps/status and base schedule snapshot version, and monotonic assistance. |
| `assistance_events` | Immutable acknowledged hint/reveal actions. |
| `review_events` | Immutable one per successful grade transaction, includes grade/recall evidence, timings, mode/difficulty, prior/resulting state, config references and version increment. |
| `schedule_changes` | Initialization, suspension/resume, reconciliation and version migrations, other explicitly authorized rescheduling. No review grade. |
| `due_work_occurrences` | One open current version opportunity when active, and close on grade, suspension, reconciliation or reviewed reschedule and link qualifying graded closure. |
| `daily_plans`, `plan_items` | User-stable budget and task versions, direct event linkage and lineage. |
| `preferences`, `preference_changes` | Current four-decimal target, timezone, study budget, consent and immutable change history. |
| `idempotency_records` | Operation replay cache and request hashes under tenant context. |

The authoritative `card_state` JSONB envelope is versioned application data. Example first reviewed Good card:

```json
{
  "schema_version": 1,
  "algorithm": "fsrs-6",
  "serializer": "py-fsrs.Card.to_dict",
  "card": {
    "card_id": 1,
    "state": 2,
    "step": null,
    "stability": 2.3065,
    "difficulty": 2.118104,
    "due": "2027-01-03T10:00:00+00:00",
    "last_review": "2027-01-01T10:00:00+00:00"
  }
}
```

Illustrative ID 1 and rounded difficulty above, and actual ID derives from originating UUID and actual D is full precision. Use `State` enum values from `Card.to_dict()` and validate the numeric representation against the installed version. The illustrative snapshot uses Review=2. JSONB supports arbitrary-size numbers for UUID-derived IDs, and avoid float conversion when writing/reading. Domain parser enforces version, exact type and expected shape, D 1–10, S finite positive, correct nullable fields for estimated state, valid step index, UTC times and projection equality. Use card serialization's full precision and preserve raw original snapshot independently of derived values. An estimated card has `state=Learning`, step 0, null D/S/last review. `last_review_at`, `due_at`, D and S in the state row mirror the serialized card fields. Suspended state still preserves all these values. `revision_states.version` tracks schedule state independently of library `user_problems.version`.

`review_events.prior_state/resulting_state` are full typed point-in-time domain envelopes, including card snapshot, config ID, eligibility, initialization, due and last review, D/S, version, prior/next schedule provenance where relevant and reproducible observations such as pre-review R. Include original completion replay metadata described in Section 12.4. `schedule_changes` snapshots have the same core shape, with `details` carrying reason, origin/lineage and source metadata, and null prior on initialization. Include the new state version and effective config reference consistently. Validate envelopes with Pydantic, and JSONB table columns and current OpenAPI wire shapes require no additions for this design.

Hash the whole canonical scheduler config before insert (algorithm identifier, package version, state schema, policy, decimal retention in canonical fixed precision, exact weights and step seconds, limits, fuzzing disabled, seed strategy none, serializer identifiers). Use sorted canonical JSON and SHA-256, with stable numeric representation shared by API/worker. Resolve identical hash atomically using unique config hash and verify full equality on match. A shared config contains no user data. Keep previous configs available for historical audit. Avoid global card ID assumptions across copied schedules, and UUID/tenant problem is authoritative and adapter ID denotes lineage for optimizer/export. Scope any future optimization identity by originating schedule and owner.

### 15.2 Version upgrades and state changes

A pinned adapter supports reading and scheduling each active configured format. Deployment may upgrade application code independently from scheduling policy. For a same-model compatible package change, explicitly verify old snapshots and golden outputs first. For parameter or model revision, use a reviewed migration plan: sample and compute candidate snapshots, estimate workload changes, rehearse restore, validate compatibility, and perform bounded per-tenant operations with locks and idempotent state-version checks. If model state cannot map safely, use a documented replay of the chosen genuine review lineage with exact historical instants/grades and candidate config, or preserve old adapter until an explicit reset/assessment policy has been approved. Never fabricate missing prehistory, replay merged competing histories or mutate old events.

A migration that modifies state or due time increments its version, appends `version_migration` schedule change referencing before/after configurations, closes obsolete occurrence (`rescheduled`) and opens a current occurrence if active, stales competing sessions and reconciles plan tasks. Prefer a deployment where prior adapter remains compatible for readers and future real grades until migration verified. A target preference change under DB03 uses the current target on next grade and no such migration. Manual administrative reschedule is auditable via existing change kind `manual_reschedule` only under a separately authorized operation, and public MVP offers plan overrides, not a new direct due-date endpoint. Never edit immutable review timestamps/grades to repair production data. If rollback cannot interpret a newer state schema, use compatible binary or reviewed forward recovery, and retain prior snapshot and audit.

### 15.3 Data integrity and security

Follow migrations 001–005, forced RLS with trusted transaction-local `current_user_id`, composite tenant FKs, append-only evidence grants and restricted shared configuration. Verify tenant account active status, lock shared through mutations and exclusive for deletion, and private problems, session tokens, approaches, review data and other learner IDs never leak through errors. Explicit ownership and RLS apply to history aliases, due states, plan references and exports. Immutable evidence retained for account lifetime, subject to account deletion using approved deletion role and cascade. Export uses consistent snapshot and documented export schema. Operational logs contain correlation/error category, timing and versions with no notes, source code or unnecessary personal identifiers.

Due queue should exploit existing partial `(user_id,due_at,user_problem_id)` and estimated backlog indexes, and fetch relevant grade samples from review problem history index in batches, calculate priority in bounded SQL/domain queries, then paginate deterministically. Test query plan and memory with very large libraries. Consider measured additive index after profiling and approved forward migration, and no separate cache/database required. PostgreSQL aggregates support progress initially. Any additional immutable snapshot checks found necessary at implementation should be considered reviewed forward migrations after `005_security` rather than edits to applied migrations.

## 16. Revision metrics and evaluation

### 16.1 Learner-facing and beta metrics

Report PRD success metrics with explicit denominators, UTC/local window boundaries, mode, difficulty band, assistance, elapsed time and early/due eligibility. Use the recorded `eligible_due` flag on immutable events. Initial assessments and established reviews can both contribute to the PRD due metric, and segment them because historical first assessments can have different success rates. Activity and upcoming workload use coverage-aware library records and current active schedules. User-facing operational data needed for the feature remain available, and optional beta analytics require consent at collection and query time, and opt-out purges attributable optional derived samples per baseline. Avoid relying solely on successful users or on those who complete reviews.

| Metric | Definition / initial goal |
|---|---|
| Independent due recall | Count due graded events in window with independent_recall=true, hint_used=false, notes_revealed=false divided by all due graded events. PRD 85–90% by week 4. Null responses remain in denominator. |
| Recall response coverage | Due graded events with independent_recall non-null divided by all due graded events. Report counts and confidence intervals. |
| Model grade success | `grade in (hard,good,easy)` divided by graded events in cohort. Separate from independent recall, especially assisted Hard. |
| Due review completion | Qualifying graded closures during week divided by unique due opportunities open overdue at start or newly due in the week, per due occurrence and event rules below. Goal ≥70% among active users. |
| Recall improvement | Change in independent due recall for comparable cohorts, mode, difficulty and elapsed windows from early to later beta weeks. PRD +15 percentage points where baseline permits. |
| Revision efficiency | Median active seconds for successful recall, stratified by mode/difficulty and elapsed interval, and track total minutes per successful independent recall and timing coverage too. PRD 20% median improvement without recall deterioration. |
| First assessment progress | Reviewed distinct roots, due estimated roots, initial assessment completions/day, median time to first grade and backlog age. |
| Lapses and recovery | Review→Relearning rate per Review-state grade, Again rate by mode, Relearning retries and time from first lapse to graduating grade, and also repeated failure count. |
| Workload | Due count/estimated seconds, overdue severity distribution, planned/actual time, overflow count and minutes, budget fit, carried task age. |
| Mode effectiveness | Grade distribution, independent recall, active duration, sample size, user override rate and recommendation-to-actual transition by mode and difficulty. |
| Activation and product retention | Activation once first graded review after recorded solve, ≥60% within 24 hours of registration. Activated users with at least one review in days 22–28 / eligible activated cohort, PRD ≥25%. |
| Integrity and operational | Duplicate graded events, invalid state ratios, stale/conflict rates, idempotent replays, rollback/scheduler exceptions, p95 API/DB latency. Zero history loss or duplicate grade in acceptance scenarios. |

If denominator zero, return null/unavailable where approved schema permits and a count of zero, and UI must distinguish unavailable from zero recall rate. Recall summary uses existing counts and rate/coverage fields, and richer experimental strata may remain internal aggregate queries until a reviewed API extension. Capture timing with active_seconds when available, and discard invalid samples, retain valid zeros with proper context and report null coverage rather than treating missing durations as zero. Do not count skips or abandonment as recall failure, and report rates and unfinished opportunities separately.

### 16.2 Due work completion measurement

For report window `[start,end)` in UTC (derived from learner reporting calendar), define opportunity's first eligible due instant `max(due_at,eligible_from_at)`. Count each opportunity once if open and due at window start or first becomes eligible and due within the window. An occurrence withdrawn before reaching first eligible due instant (including early grade that closes it before due) is excluded. For due occurrences that are withdrawn after due (suspension/reconciliation/reschedule), preserve denominator eligibility and separately report withdrawal reason. For the completion numerator, require the same occurrence closed outcome `graded` and event in window, with event `eligible_due=true`. This preserves DB03/metric semantics even when an early session finishes after its due instant. An eligible occurrence closed by an early-start review is closed for schedule consistency and reported separately as an early closure, and it never invents an eligible due-recall event. Report all eligible early closures separately for transparency. A skip remains open for later completion, and carry-forward creates no new opportunity, but a graded review creates the next version's distinct opportunity. No double counting from plan duplication or regenerating tasks. Use the approved active-user definition/cohort in the progress pipeline and disclose it with the reporting window.

Example Monday–Sunday week: 20 opportunities due before Monday and still open, 30 newly eligible and due, 3 of the planned future opportunities were withdrawn before they became due (excluded from 30), 35 eligible due graded closures, 2 withdrawals after due, 13 remaining opportunities that are open or closed by early-start reviews. Five skip attempts are an example of activity within the remaining opportunities and are not a separate closure category. Denominator 50, numerator 35, completion 70%. Report the actual breakdown from occurrence/event rows, not plan item counts.

### 16.3 Model calibration and effectiveness

For reviewed cards with a previous genuine review and valid snapshot, reconstruct predicted R before the next grade using the prior algorithm/config and actual elapsed time. The same model R can be measured at completion (consistent with scheduling updates) and at session start for retrieval-test calibration, with start stored already. Pre-review R can be persisted in internal event snapshot even when UI prediction is null for unassessed states. Evaluate binary model target `y=1` for Hard/Good/Easy, `y=0` for Again to match FSRS model consumption. Evaluate independent recall in a separate outcome using unassisted observed feedback, stratified by mode, due eligibility, assistance, first/established status, elapsed interval, difficulty, retention target and algorithm version. Null independent observations remain in the product rate denominator, and use known labels and report coverage for calibration. Exclude unassessed first cards from probability scoring because no prior R exists. Report same-day samples separately given current model's whole-day behavior.

Calculate Brier score (`mean((R-y)^2)`), log loss with probabilities clipped only for metric computation (e.g. epsilon `1e-6`), ROC AUC where both labels exist, and calibration bins containing sample counts, average R and observed success. Include confidence intervals (bootstrap by learner rather than treating repeated events as independent), and temporal holdout separation for any fitted comparison. Track due completion and workload alongside predictive metrics. The official [SRS benchmark](https://github.com/open-spaced-repetition/srs-benchmark) uses memory prediction measures including log loss, AUC and binned error, and benchmark results on flashcards should inform evaluation methods, while DSA pilot provides domain-specific evidence.

An observational increase in recall or grade distribution does not by itself establish that a schedule is causally superior, particularly with changing grade habits, mode mix, budget, missed reviews or cohort attrition. Pilot experiments should predefine outcome and study duration, use comparable initial library sizes/difficulty, consider learner-level randomization if feasible and collect opt-in feedback about burden. Do not expose unapproved alternate live algorithms as learner settings. Model selection and personalized fitting wait for adequate DSA chronologically held-out samples and a reviewed rollout.

## 17. Comparison with alternate scheduling approaches

| Approach | Scheduling rule | Advantages | Limitations for DSA |
|---|---|---|---|
| Fixed intervals | Same repeat gap (e.g. every 7 days) | Simple, transparent baseline | Ignores individual recall outcomes, redundant easy reviews and neglected fragile items. |
| Fibonacci | Successful intervals 1, 2, 3, 5, 8, 13, 21, … days, and failures reset to 1 day | Expands spacing, easy to reason about | Progress based largely on streak count, little calibration or elapsed-time adaptation. |
| Fixed exponential | Successful intervals 1, 2, 4, 8, 16, 32, … days, and failures reset to 1 day | Low complexity and workload shrinkage for successful items | Rapid growth may underserve fragile knowledge, and resets can over-review mature items. |
| SM-2 | Ratings influence ease and interval multiplier | Established adaptive technique, relatively light state | Ease heuristic, lacks explicit calibrated retrievability model of FSRS. |
| Leitner | Move cards among boxes of increasing fixed review frequencies | Intuitive and accessible | Coarse intervals, weak fit with large heterogeneous problem library. |
| Half-life regression | Learn memory decay from reviewed features | Flexible trainable model | Needs useful feature coverage and appropriate training data, and extra implementation work. |
| FSRS-6 | Difficulty/stability and recall updates from grade and elapsed time, and interval solves for target | Individual problem-level estimates, explicit target and versionable predictions | Requires honest feedback and validation of defaults, same-day granularity, model transfer and time-budget issues. |
| FSRS-7 | New forgetting curve and short/long memory components | Potential better prediction and sub-day modeling | Incompatible state semantics with selected version, and migration/evaluation work. |

For simulation compare FSRS with the approved Fibonacci and exponential schedules, both capped at 365 days. For fixed sequences, first successful grade schedules the first element (1 day), and each subsequent successful grade advances one element, and Again resets to the first interval, and repeated Again uses one day. Count Hard as success for parity with model labels, record independent recall separately. Use identical initial eligibility, budget rules, mode/virtual learner costs, late handling and observation model. Include true fixed-seven-day and grade-sensitive alternatives as secondary sensitivity scenarios if useful. The [FSRS wiki](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm), [benchmark](https://github.com/open-spaced-repetition/srs-benchmark), and [SSP-MMC research](https://doi.org/10.1145/3534678.3539081) support comparisons of adaptive memory predictions and scheduling objectives. An implementation based on default flashcard model remains a hypothesis for the most efficient DSA policy.

## 18. Testing, simulation, acceptance and implementation sequence

### 18.1 Test strategy and golden vectors

Unit tests use injected clock, exact known card/config, deterministic IDs and no fuzzing. Production scheduling calls the library, and an independent equation check serves as a numerical oracle in tests. Use exact timestamps/enums/version and tolerance, e.g. `abs(D_error), abs(S_error) <= 1e-8`, against unrounded values calculated from tagged formulas. The Section 6 examples are rounded presentation vectors. Assert semantic state serialization roundtrip for each state, and verify adapter purity and absence of implicit timestamps when explicit ones given. Check `fsrs==6.3.4`, wheel hash and supported Python version in CI, then run actual library and persistence integration tests. Verify that `ReviewLog` duration is in ms, UTC tzinfo accepted and grade mapping matches enum rather than guessed integers.

| Test group | Required scenarios and pass condition |
|---|---|
| Config | Exact weight vector, legal target extremes and 80/90/95 recommended settings, 365 max, no fuzzing, no learning steps, 24h single relearning, and invalid/NaN weights and invalid targets fail validation. |
| First assessment | Fresh and historical known/unknown/date-only, and exactly one state/change/occurrence and null R, and all four grades as Section 6, reviewed after any grade. |
| Continuous review | Good→Good→Again→Good vectors, Hard in Relearning=36h, repeat Again=24h, Easy/Good graduation, and whole-day min/cap, interval rounding, stability constraints. |
| Time | Exact due instant, early start/late finish, same-day review, overdue by weeks/months, clock rollback, DST gap/fold/date boundaries, timezone change, extreme target and date precision. |
| Eligibility/import | Duplicate imports, later older evidence, unknown metadata, partial source failure, effective solve correction, resume, source team evidence, provisional reconciliation including both-reviewed explicit choice. |
| Rubric and reveal | All valid grade/observation combinations and every invalid combination, hints/reveals monotonic, assistance committed before data returned, timing bounds/null, skipping, abandonment, stale sessions. |
| Transactional failure injection | Fail between every grade write including after event before state, old occurrence closure before new, session/plan, activation/idempotency, and roll back with no orphan evidence. Commit then simulate acknowledgment loss, and replay returns original result. |
| Concurrency | Parallel start/complete, shared/different keys, equivalent/conflicting retry, assistance/grade race, import/grade race, merge/grade, preference/grade and deletion/write, and exact one event per base version, state advances once. |
| Planner | 25% reservation, urgent precedence, manual budgets, minimum-progress case, short mode fitting, zero capacity, 500/5,000 imported backlog, carry lineage, same-day unique items, failed grade linked completion, regeneration preserving manual/terminal tasks. |
| History, metrics, export | Correct alias visibility, immutable snapshot versions, replay after idempotency purge, due occurrence closure, early grade accounting, null coverage, consent, export snapshot, no historical state mutation. |
| RLS/privacy | Missing tenant context denies access, cross-user direct queries/FKs denied under app/worker roles, note reveal only same user, protected responses no-store, deletion cascades. |
| API | Existing OpenAPI request/response and error envelope validation, headers/ETags/idempotency, filters/cursors, due/history/upcoming, session and planner flows, preference and metrics routes. |
| Upgrade | Config lookup/dedup across workers, serialize/deserialize all versions, migration preserves event lineage, closes/reopens correct occurrences and invalidates stale sessions, repeat migration idempotent. |

Use migration tests in `backend/migrations/tests/tenant_and_review.sql` as an existing foundation. Add service integration cases for invariants not enforced by the initial DB triggers, notably state/card equality and one current open opportunity, distinct evidence versions across review and schedule changes, timestamp/duration validation and terminal snapshot replay. Test with non-owner API/worker roles and actual PostgreSQL transaction behavior, and SQLite substitutes miss deferred triggers, RLS and lock semantics. Validate a complete manual and each platform import-to-review path, using authorized fixtures for remote behavior. Use property-based test cases with random legal ratings and elapsed times to assert finite stable state, D range, positive intervals, due>=reviewed_at and deterministic identical-input outputs, and avoid asserting strict interval increase on every successful grade or monotonic ordering across grades when steps, rounding and prior state interact.

### 18.2 Simulation plan

A simulation harness runs without live learner data or production writes. Generate seeded, heterogeneous learners and problem cards, independent latent memory curves and costs, allowing outcomes from known difficulty, individual recall ability, elapsed time, interference, mode and practice. Use at least two synthetic memory models (power-law and exponential/half-life) and sensitivity ranges of parameters and self-report noise to avoid preselecting a truth identical to FSRS. Distinguish learning improvement and assessment failure. Use identical initial problem populations and per-learner day budgets across scheduling algorithms, common random numbers where comparable, and independently evaluate delayed held-out recall probes that do not change the simulated scheduler state. This reduces bias from each scheduler selecting different review times. Simulate skips, missed days, deadline differences and assisted reviews. Treat 90% retention as a target, not an assumed success probability.

| Scenario | Proposed workload / duration |
|---|---|
| Typical beta learner | 100/250 solved cards, 30/60 min per day, 90 and 180 days |
| Heavy historical import | 500/1,000/5,000 backlog, 15/30/60 min budgets, 180 days |
| New steady practice | 1–5 new solves/day plus reviewed backlog, 180 days |
| Disruption | Miss 7–14 days, later resume, mixed difficulty and mode costs |
| Calibration/noise | Grade misclassification, external unscheduled practice, varying hint rates and same-day repeat behavior |
| Target sensitivity | 80%, 90%, 95% on FSRS with equivalent fixed comparison policies |

Pseudocode:

```text
for seed and scenario:
    generate learner populations, latent memory, solves and study availability
    for algorithm in FSRS, Fibonacci, Exponential:
        clone scenario and use same budgets, grade rubric and mode-cost assumptions
        for each simulated day and review instant:
            activate incoming solves; determine due candidates
            select plan with common priority/reservation and budget policy
            for each selected task while capacity remains:
                simulate actual recall, assistance, feedback and active duration
                update latent memory and scheduler using that algorithm
            record backlog and planned/actual work
        evaluate independent delayed probes at common dates
        calculate recall, time, workload, calibration and uncertainty
compare paired learner-level distributions with intervals and sensitivity plots
```

Separate simulator's learner model from scheduler models. Vary the cost of quick/deep/full and whether full episodes yield greater latent memory gains, because DSA mode effects are unresolved. Report independent probe recall, total review minutes, successes per hour, percent overdue, time to initial assessment, budget violations, lapses, grade distribution and calibration. Compare time efficiency at comparable retention and retention at comparable time. CI smoke simulations use small seeds, and larger runs on development/staging measure stability across seeds. Synthetic superiority alone is not release acceptance evidence for actual learners. Predefine pilot comparisons, sample-size/uncertainty approach and observation window after a baseline cohort is measured. RE-06's benchmark remains an implementation and beta evaluation deliverable.

### 18.3 Implementation and release acceptance gates

| Gate | Acceptance condition |
|---|---|
| Engine dependency | Pinned wheel resolves in CI, hash and metadata checked, tagged behavior and serialization validated, golden vectors pass with fuzzing off. |
| State consistency | Every live solved root has exactly one active current state and matching open occurrence, and all versions linked to one immutable grade or change, and zero double grades or partial commits in race/failure scenarios. |
| Review UX | Learner performs all three modes, and prompt hides notebook, hints recorded, notes reveal committed, grade persists due and history, skip leaves schedule intact, offline/lost-response recovery works. |
| Scheduling | Prospective targets, UTC/DST, early/overdue, lapse/relearning and repeated failures conform to this design and OpenAPI. No synthetic review history on import. |
| Planner | Automatic allocation within budget, urgent-first plus initial reservation, overflow and manual carry/override behavior, and all due roots visible despite limited plan capacity. |
| Integrity/security | RLS and object-level checks, immutable review history, export/delete/account race acceptance, note privacy and no-store, and no cross-user data access. |
| Performance | At approved beta envelope (1,000 registered users, 200 daily active, 50 concurrent, up to 500k user-problems, 6k review events/day and concurrent import scenario up to 48k periodic jobs/day subject to source limits), ordinary dashboard/review API p95 <500 ms. Load due queries, grade, imports and plans concurrently. |
| Observability and recovery | Monitor scheduling errors, due/backlog, latency, DB and idempotency conflicts. Verify managed backup restoration with HLD RPO ≤1h, RTO ≤4h. Measure 99.5% monthly availability after beta begins. |
| Evaluation | Seeded simulations implemented and reproducible, and pilot captures consented independent recall, coverage, duration, workload and calibration metrics with cohort assumptions. PRD outcome goals are empirical beta hypotheses. |

### 18.4 Implementation sequence

| Phase | Deliverable / dependency |
|---|---|
| R1 — Adapter qualification | Pin library/config, run source-derived golden tests, enforce typed JSON envelopes and validate target bounds. |
| R2 — Eligibility and state persistence | Integrate library status transitions, import initialization, config hashing, changes/occurrences, suspension/resume and reconciliation. Requires migration 001–003 and 005 roles/RLS. |
| R3 — Graded session service | Start, safe prompt, assistance, skip/abandon/stale, transactional grade, idempotent result, activation and recovery. Requires R1/R2 plus migration 004 idempotency. |
| R4 — Due and progress reads | Indexed due priority, upcoming, history, state/probability projections, calibration capture and consistency tests. |
| R5 — Adaptive modes and planner integration | Mode/duration policy, first-review reservation, daily budget/carry, plan state reconciliation and overflow. Coordinate remaining detailed planner design. |
| R6 — PWA experience | Review flow, assistance feedback, override, retry, due and history, target change display, progress. Validate exact OpenAPI contracts with integration tests. |
| R7 — Simulation and readiness | Compare approved scheduling strategies, characterize workload and sensitivity, run concurrency, load, RLS, erasure and restore gates, and instrument consented beta measures. |

These are logical implementation work packages, reusable within the project's subsequent Phase 1 plan. They do not start implementation before the remaining Phase 0 decisions are complete. Use phased deployment and compatible state readers for future policy revisions.

## 19. Future concept mastery and mastery tests

Phase 2 (FR-11, FR-21) introduces concept/pattern mappings and independently measured transfer. Problem-level FSRS can provide attributable recall evidence including grade, independent/assisted status, difficulty, mode, elapsed time, timing coverage and review/version provenance. Model estimates may be informative but R/S/D alone are insufficient for measuring transferable mastery. Keep the original concept taxonomy and provisional PRD mastery weights (independent solving 30%, recall accuracy 25%, unseen problem performance 25%, efficiency 10%, difficulty-adjusted time 10%) as the future design starting point, with evidence thresholds and normalization validated separately.

```mermaid
flowchart LR
    Rev[Immutable problem review event] --> Evidence[Concept evidence service - Phase 2]
    Solve[Attributed independent solve evidence] --> Evidence
    Test[Independent unseen-problem assessment] --> Evidence
    Map[Versioned problem-concept mapping] --> Evidence
    Evidence --> Mastery[Concept mastery with coverage and uncertainty]
    Mastery --> Recommendations[Recommendations and advanced planner]
```

Suggested extension boundaries:

- Introduce versioned problem-to-concept associations and separate concept mastery observations, referencing source problem/event identity and original review mode. Distinguish reported evidence, verified acceptance, unassessed, uncertainty and transfer outcomes. Avoid double-counting one graded event if multiple concepts are attached without an explicit weighting policy.
- Mastery test is a fourth revision-like assessment of a genuinely unseen related problem (PRD estimate 20–40 min), with evidence of novelty and independently attempted solving. Give it its own lifecycle/result and link to concepts. If the task becomes solved, initialize its own problem FSRS card under the usual eligibility policy. Its result is never silently counted as recall of the source problem.
- Evaluate concept-level scheduling separately only if useful, with its own card identity, grade rubric, model configuration, event history and calibration. Existing problem-level cards preserve their histories and target preferences. Any future concept card, unseen assessment mode, mastery result or algorithm configuration exposed publicly requires reviewed additive migration/API extension.
- Use event-based boundaries and versioned DTOs to enable future recommendations and concepts without introducing Phase 2 tables, online judge, AI dependence or concept master scores in MVP. Phase 3 semantic/graph/AI capabilities use explicitly consented learner data and provide reviewable outputs.

## 20. Design consistency verification and readiness

| Approved source | Verification |
|---|---|
| `PRD.md` | FR-03/06/07/08/09/10/13: solved eligibility, all three modes/time ranges, grades, default 90%, historical batch, independent recall, history/export, daily budget and workload, retention-first planning supported. FR-11/21 and Phase 2/3 deferred appropriately. Section 9 metrics preserved. |
| `HLD.md` | Approved Python modular monolith, Py-FSRS behind an internal interface, PostgreSQL authoritative state + immutable history, online-first PWA, shared domain services, UTC storage, per-learner isolation, beta envelope and recovery targets preserved. |
| `DATABASE_API_DESIGN.md` | DB02 reconciliation, DB03 prospective retention, DB06 version-bound concurrent sessions, DB07 persistent planner, Section 4.4 grading and initialization, Section 4.5 planning, Section 5 atomic grade and API conventions followed. Tuning falls within described policy decisions. |
| `PLATFORM_INTEGRATIONS.md` | Historical solves initialized in same transaction with trustworthy date metadata, and repeat import preserves schedule, explicit corrected solve states suspend/resume, missing evidence cannot cause downgrade, and integration adapters never grade. Provider coverage and permissions unchanged. |
| `001_identity.sql` | User/preference defaults, four-decimal retention, timezone, immutable preference audit, activation and deletion. |
| `002_library.sql` | Learner-private root status, provenance and solve precision, stable problem identity and alias handling, notebook and submissions private. |
| `003_retention_planning.sql` | State/config, event/version evidence, due opportunities, mode/grade/status enums, assistance monotonicity, plan uniqueness and deferred ownership consistency satisfy required persistence. Service-level validation noted where SQL cannot enforce all domain behavior. |
| `004_jobs.sql` | Reuse existing idempotency records and library import transactions. No new grading job type. |
| `005_security.sql` | Tenant RLS and roles, immutable history grants, authorized deletion, narrow access retained. |
| `api/openapi.json` | Existing preferences, review/due/history/upcoming, session/start/assistance/complete/skip, plan and progress endpoints, fields, mode/grade enums and status/header/error conventions preserved. No new public endpoint or schema field. |

A few contract implications warrant explicit implementation review. The UI's recommended 80–95% range is guidance inside the wider approved API range `(0,1)` with four decimals, and the backend validates the broader contract. Initial cards have null estimated probability even though the library returns zero without prior memory state. A first Again with steps disabled becomes library Review, while learner feedback records failure. A single 24-hour relearning step yields 36 hours on Hard. Grade completion snapshots persist original response metadata in existing versioned JSONB to support replay after cache purge. Plan uniqueness allows ad hoc subsequent reviews on a day when an existing terminal task already occupies the unique problem slot. These decisions use the current physical and public contracts. Any later schema constraint enhancement or performance index must be applied via a reviewed forward migration after `005_security`.

| Design exit criterion | Status |
|---|---|
| RE-01 through RE-06 approval | Complete, explicit product owner approval |
| All 19 requested retention design areas | Complete, Sections 1–19 |
| Official FSRS documentation, release and tagged source behavior checked, and research reviewed | Complete at source-verification level |
| Schema and API compatibility | Complete at design review level, and existing contracts preserved |
| Numerical examples and state transitions | Complete with source-derived calculations, pinned wheel verification pending implementation |
| Runtime implementation, integration/staging acceptance, simulations and beta findings | Pending R1–R7 |
| Remaining detailed planning and UX flows, deployment/provider choices, project build plan | Pending as applicable to Phase 0 |

**05 — Retention and FSRS Revision Engine is finalized at the design level. Ready to proceed to the next project design activity, the detailed daily planning and workload allocation design (recommended next activity), followed by remaining key UX and implementation planning.** The project remains in Phase 0 discovery and design. Phase 1 MVP implementation begins when the remaining design and key UX decisions are agreed. Source verification and formula examples have been completed, and executing the pinned dependency, service implementation, simulations, data consistency tests, staging load/recovery and beta effectiveness gates remain pending. No approved baseline artifact, migration or OpenAPI file was changed for this specification.

## References

1. Open Spaced Repetition, [Py-FSRS package 6.3.4](https://pypi.org/project/fsrs/6.3.4/) and [official releases](https://github.com/open-spaced-repetition/py-fsrs/releases).
2. Open Spaced Repetition, version-tagged [scheduler implementation](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/fsrs/scheduler.py), [Card implementation](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/fsrs/card.py), [package metadata](https://github.com/open-spaced-repetition/py-fsrs/blob/v6.3.4/pyproject.toml).
3. Open Spaced Repetition, [FSRS algorithm history and equations](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm), [ABC of FSRS](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/ABC-of-FSRS) and [SRS benchmark](https://github.com/open-spaced-repetition/srs-benchmark).
4. Junyao Ye, Jingyong Su and Yilong Cao (2022), *A Stochastic Shortest Path Algorithm for Optimizing Spaced Repetition Scheduling*, ACM KDD, [DOI 10.1145/3534678.3539081](https://doi.org/10.1145/3534678.3539081), and [research repository](https://github.com/maimemo/SSP-MMC).
5. Nicholas J. Cepeda et al. (2006), *Distributed practice in verbal recall tasks: A review and quantitative synthesis*, Psychological Bulletin, [PubMed](https://pubmed.ncbi.nlm.nih.gov/16719566/), DOI 10.1037/0033-2909.132.3.354.
6. Steven C. Pan and Timothy C. Rickard (2018), *Transfer of test-enhanced learning: Meta-analytic review and synthesis*, Psychological Bulletin, [full paper](https://pdf.retrievalpractice.org/transfer/Pan_Rickard_2018.pdf).
