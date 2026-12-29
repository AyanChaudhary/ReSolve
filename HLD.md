# DSA Mastery Platform — High-Level System Design

**Version:** 1.0 — Finalized architecture baseline  
**Status:** Finalized. Ayan approved A01–A10 and the beta infrastructure targets.  
**Product baseline:** [PRD.md](PRD.md), version 1.0  
**Scope:** MVP, with extension points for later phases

## 1. Design objectives

Deliver the complete import-to-revision workflow as a responsive, browser-first PWA. The system must preserve personal learning records through source failures and repeated imports, give learners a reliable due date and history after each graded review, and fit revision into a daily study budget.

The PRD establishes FSRS, configurable 90% initial target retention, three MVP revision modes, three-platform launch coverage, and retention-first planning. Phase 2 adds mastery, transfer tests and rule-based recommendations. Phase 3 introduces semantic retrieval, concept graph relationships and optional AI analysis. These release boundaries drive the design.

All high-level architecture decisions in Section 9 are approved, including the beta infrastructure targets. Database schema, API contracts, FSRS initialization parameters, provider selection and source-specific coverage contracts are detailed-design follow-ups.

## 2. Architecture overview

```mermaid
flowchart TB
    U[Learner] -->|HTTPS| W[Next.js PWA]
    W -->|Same-origin API requests| A[FastAPI modular monolith]
    A <-->|Identity verification| IDP[Managed identity provider]
    A --> DB[(PostgreSQL)]
    A -->|Persist work| DB
    S[Periodic scheduler] -->|Enqueue eligible jobs| DB
    DB -->|Lease jobs| B[Background workers]
    B -->|Apply results and update status| DB
    B -->|Authorized API access| CF[Codeforces]
    B -.->|Conditional authorized access| LC[LeetCode]
    B -.->|Conditional authorized access| CC[CodeChef]
    A -->|Structured logs and metrics| O[Observability]
    B --> O
    S --> O
```

### 2.1 Runtime components

| Component | Approved technology or direction | Responsibility |
|---|---|---|
| Web client | Next.js, React, TypeScript, responsive PWA | Registration and sign-in UI, library, dashboard, notebook, reviews, planner and import status. |
| Authentication | Managed identity provider, internal user identities and application sessions | Account authentication and recovery, identity verification, session lifecycle and application access control. |
| Application API | Python, FastAPI, SQLAlchemy | Authorization, domain operations, validation, transaction boundaries, JSON responses and OpenAPI contract. |
| Durable data | PostgreSQL | User state, problem identity, provenance, submissions, notes, revision state and history, plans and durable jobs. |
| Retention engine | Py-FSRS behind an internal Python interface | Versioned scheduling operations and state initialization, with application-specific review eligibility and grading rules. |
| Work execution | Python worker using the same application modules | Source synchronization, bulk imports, export and deletion jobs where needed. |
| Periodic scheduler | Scheduled process or managed cron | Identify due synchronization jobs subject to cadence, source capability and rate limits. |
| Deployment | Dockerized services, managed PostgreSQL | Independently run and scale the web frontend, API and worker using a single backend codebase. |

The browser accesses an HTTPS origin with routing to Next.js and `/api` to FastAPI. The frontend owns interaction and presentation. FastAPI owns authoritative application and learning state. The worker uses the same domain services as the API so imports and user actions follow consistent invariants.

## 3. Backend module boundaries

The backend is a modular monolith. Modules own their domain rules and data access. Cross-module operations use explicit application interfaces and shared database transactions where appropriate.

| Module | Owns | Principal consumers |
|---|---|---|
| Identity and preferences | Internal user identity, linked identity provider, timezone, retention target, time budget and privacy preferences | All user-facing modules |
| Integration and import | Source adapters, linked profiles, source capabilities, job lifecycle, cursors, normalization, row validation and coverage | Library, dashboard |
| Problem library | Platform identity, per-user problem status, verification, provenance, submissions and searchable metadata | Dashboard, notebook, retention, planning |
| Notebook | User-authored approaches, alternatives, code, complexity, observations, mistakes and edge cases | Library, revision sessions, export |
| Retention | Review eligibility, FSRS wrapper, initial state, current schedule and review events | Revision, planner, dashboard |
| Revision sessions | Hidden-answer state, mode recommendation and override, recall feedback, hints/reveals and session lifecycle | Retention, planner, metrics |
| Planning | Time budget, persisted daily plan, task selection and carry-forward | Revision, dashboard |
| Progress and data ownership | Read models, history, exports, deletion coordination and beta metrics | Web client and operations |

Dependencies flow from application services to domain modules and infrastructure interfaces. Platform-specific logic remains inside adapters. FSRS remains inside retention. Planning reads due work and mode duration estimates through a domain interface. Dashboard queries use authoritative aggregates and source-coverage metadata.

## 4. Data architecture

### 4.1 Conceptual data model

```mermaid
erDiagram
    USER ||--|| PREFERENCES : configures
    USER ||--o{ LINKED_PROFILE : connects
    USER ||--o{ USER_PROBLEM : owns
    PROBLEM_IDENTITY |o--o{ USER_PROBLEM : identifies
    LINKED_PROFILE |o--o{ IMPORT_JOB : synchronizes
    USER ||--o{ IMPORT_JOB : requests
    USER_PROBLEM ||--o{ SOURCE_RECORD : has
    USER_PROBLEM ||--o{ SUBMISSION : records
    USER_PROBLEM ||--o{ APPROACH : documents
    USER_PROBLEM ||--o| REVISION_STATE : schedules
    USER_PROBLEM ||--o{ SCHEDULE_CHANGE : adjusts
    USER_PROBLEM ||--o{ REVIEW_SESSION : attempts
    REVIEW_SESSION ||--o| REVIEW_EVENT : completes
    USER ||--o{ DAILY_PLAN : creates
    DAILY_PLAN ||--o{ PLAN_ITEM : contains
    USER_PROBLEM ||--o{ PLAN_ITEM : references
```

| Logical entity | Important invariants |
|---|---|
| Problem identity | Platform and normalized stable external identity are unique. Shared metadata is limited to eligible source-provided fields. |
| User problem | Unique `(user_id, problem_id)` for identified problems; provisional private records may await identity reconciliation. Solved/attempted/unsolved, verification, user corrections and missing field indicators are independently represented. |
| Source record | Source, observed time, remote identifier, coverage, field provenance and source-specific verification. Manual data retains user attribution. |
| Submission | User-scoped external submission identifier where available, status and timestamps. Unknown histories are represented explicitly. |
| Approach | User-owned notes/code, complexity, observations and edge cases. Multiple approaches per problem. |
| Revision state | One current scheduler state per eligible or previously scheduled user problem, including due timestamp, difficulty, stability, scheduler version and initialization status. |
| Review session | Mode, timing, answer reveal, hint and independent-recall observations, and completion/skip state. |
| Review event | Append-only graded outcome, prior and resulting scheduler state, grade, date, next date, model version and target retention used. |
| Schedule change | Auditable state changes caused by retention preference updates or other explicit rescheduling operations outside graded reviews. |
| Daily plan/item | Unique daily plan per learner-local date, budget, task estimate, status, order and manual override. |
| Import job | User, source/profile when relevant, attempt count, lifecycle, progress, cursors, error details and deduplication key. |

Keep only canonical problem identity and authorized public metadata shared. User-added descriptions, notes, submissions, solves and reviews are tenant-scoped. Manual entries without a reliable external identity can remain private and provisional, with user-assisted reconciliation when a dependable match is available. Cross-platform problems retain separate identities in the MVP.

Use indexes on platform identity, user/problem, user/due time, user/local plan date, job availability/status and external submission ID. Start library search with PostgreSQL full-text or indexed text matching, plus structured filters.

### 4.2 Consistency and ownership

- Source operations are idempotent, with database uniqueness enforcing identity and submission deduplication. Imported updates merge source-owned attributes without erasing user notes, corrections or review history.
- A newly solved problem creates its initial revision state in the same transaction as its eligibility transition. Repeat imports preserve existing scheduling state.
- Review completion locks the current revision state, verifies session ownership and status, appends one event, updates the state and marks the session complete in one transaction. Session/completion idempotency keys prevent duplicate grading during network retries.
- A skipped or abandoned session can be retained for measurement without advancing FSRS. Only an explicitly graded review advances the FSRS review history. Solved problems qualify for automatic revision by default; attempted and unsolved problems remain in the library.
- A plan item marks completion when its linked review succeeds. Retries preserve completion and manual adjustments. Reconcile an already-reviewed problem before presenting the same task from another session.
- Timestamps are stored in UTC. Due queue, reporting weeks and plan dates are calculated with learner IANA timezone. Specify behavior for timezone changes and daylight-saving transitions in LLD.
- Account deletion coordinates cancellation of jobs and removal of user-owned records. Shared platform metadata can remain when it contains no user data. Define backup expiry, export retention and deletion completion semantics before beta.

## 5. Critical workflows

### 5.1 Profile synchronization and bulk import

```mermaid
sequenceDiagram
    participant U as Learner
    participant API as API
    participant DB as PostgreSQL
    participant W as Worker
    participant P as Platform adapter
    U->>API: Connect profile or request refresh
    API->>DB: Validate ownership and enqueue unique job
    API-->>U: Accepted and job status
    W->>DB: Claim eligible job with lease
    W->>P: Fetch permitted page or batch
    P-->>W: Records and coverage
    W->>DB: Normalize, upsert, initialize eligible reviews, checkpoint
    W->>DB: Record success, partial success or retryable failure
    U->>API: Read status and library
    API-->>U: Records, freshness, coverage and errors
```

Adapter contract includes source identity normalization, permitted access methods, available record fields, pagination/checkpoint behavior, error classification and documented rate constraints. Capability information drives the frontend's current connection/import options.

Implement the Codeforces adapter first using its documented API. Codeforces automatic synchronization is part of the MVP, and manual/bulk workflows are available for all three sources. The intended periodic freshness target is 30 minutes for eligible profiles. Rate limits, queue capacity, jitter, provider backoff and user-initiated refresh deduplication can defer work. LeetCode and CodeChef support manual and bulk import at launch, expanding to authorized connectivity when discovery confirms availability. Manual and bulk import use the same normalization and merge pipeline as automated synchronization, with a preview and row-level feedback where appropriate.

Use bounded batches and transactional checkpoints. A failure in a later page retains committed records. Record last successful sync, partial progress, unavailable data and safe error details. Avoid assuming source history or code availability. Workers must honor profile disconnection and account deletion before applying results.

### 5.2 Daily plan and due queue

1. Determine learner-local date and effective study budget.
2. Read current due/overdue eligible problems and unfinished tasks from previous dates.
3. Estimate durations for quick recall (2–3 min), deep recall (5–10 min) and full reimplementation (15–30 min), using mode, difficulty and observed recall history where available.
4. Recommend mode and prioritize retention, with due time, overdue severity and FSRS state as candidate ordering inputs. Define and test exact ranking during LLD.
5. Select tasks within the available budget, preserve manual edits and expose remaining backlog and overflow.
6. Persist task order, recommended/overridden mode and estimates. Reconcile completed reviews and carry incomplete tasks forward without duplicating them.

Historical imported solves enter an initial-review backlog with estimated memory state and available solve dates. The planner limits the initial daily selection within the time budget while exposing all remaining unassessed solves. FSRS is applied as review feedback arrives. Target retention changes require an explicit rescheduling policy and tests before beta.

### 5.3 Review completion

```mermaid
sequenceDiagram
    participant U as Learner
    participant API as Revision API
    participant R as Retention engine
    participant DB as PostgreSQL
    U->>API: Start review with chosen mode
    API->>DB: Create session and read problem context
    API-->>U: Problem prompt and recall controls
    opt User reveals notes or uses hint
        U->>API: Record assistance / request reveal
        API->>DB: Persist assistance event
        API-->>U: Authorized notes when requested
    end
    U->>API: Submit grade and recall feedback
    API->>DB: Begin transaction and lock revision state
    API->>R: Apply grade with elapsed time and target
    R-->>API: Next schedule and model state
    API->>DB: Append review event, update state and session, commit
    API-->>U: Next due date and updated result
```

Grade definitions follow the PRD's Again, Hard, Good and Easy rubric. Record independent recall, assistance/reveal, active duration and actual mode separately from grade. Notes are hidden by default and excluded from the initial review payload. Explicit reveals retrieve notes while recording the action. Full revision allows the learner to reimplement using their own workflow and record feedback; no code execution service is required for MVP.

The scheduling interface receives prior state, review instant, grade, model and target retention, and returns the new state. New accounts default to a configurable 90% target retention, and estimated recall probability is derived from the current FSRS memory state and elapsed time. Keep version and configuration with review events. Validate supported FSRS initialization, parameter change behavior, historical handling and recall quality against the PRD's fixed-schedule baseline during discovery and beta.

### 5.4 Dashboard and progress

Ordinary dashboard reads query PostgreSQL with user-scoped indexes. Return counts with their verification and coverage, weekly activity, topics, due queue/backlog and ratings whenever available. Expose upcoming workload and review history. Derive counts from deduplicated data, retaining distinction between recorded and verified solves. Add derived summaries if measurements indicate expensive queries.

## 6. API and frontend contracts

Representative resource groups establish integration boundaries under `/api/v1`; names and payloads remain provisional until API design.

| Resource group | Actions |
|---|---|
| `/me`, `/preferences` | Profile, timezone, target recall, study budget and privacy preferences |
| `/profiles`, `/imports` | Connect/disconnect, import preview and submit, refresh, capability and job status |
| `/problems`, `/problems/{id}/approaches` | Search/filter, add/edit, details, submissions and notebook |
| `/dashboard`, `/progress` | Coverage, verified/recorded counts, activity, ratings, workload and history |
| `/reviews`, `/review-sessions` | Due queue, create session, assistance/reveal, grade, skip and history |
| `/plans` | Daily plan, time budget, reorder/override, carry-forward and task state |
| `/exports`, `/account` | Export user records and request deletion |

Use typed JSON, pagination, structured errors, resource-level authorization and idempotency tokens for mutations that can be retried. Background actions return an accepted job identifier and support polling. Validate write inputs and include optimistic concurrency/versioning where simultaneous edits could overwrite user data.

The PWA is primarily connected. A manifest, responsive shell, touch/keyboard accessibility and safe static-asset caching satisfy the first release approach. Protected data and notes use appropriate cache controls. Review completion depends on acknowledged server persistence, so the UI displays a recoverable failure when connectivity is interrupted. Durable offline review synchronization is an optional later capability requiring conflict rules and encrypted/local-data lifecycle considerations.

## 7. Deployment, scalability and resilience

### 7.1 Initial topology

```mermaid
flowchart TB
    I[Internet] --> E[HTTPS ingress / routing]
    E --> FE[Next.js web instance]
    E --> API[FastAPI instance]
    API --> DB[(Managed PostgreSQL)]
    Q[Periodic scheduler] --> DB
    W[Worker instance] --> DB
    W --> X[Authorized external APIs]
    DB --> BK[Encrypted backups]
    FE --> M[Logs and monitoring]
    API --> M
    W --> M
    Q --> M
```

Initial deployment uses separately containerized web, API and worker processes developed in one repository and provisioned with Docker for local environments. Production database is a managed PostgreSQL service with private access, encryption and backups. Select cloud and region after budget, data residency and access needs are agreed. Application replicas may be added independently. The periodic scheduler uses a distributed job-uniqueness mechanism to tolerate overlapping invocations.

### 7.2 Durable jobs

Use a durable PostgreSQL-backed queue for MVP with a transport-independent job service. Jobs record a unique logical key, attempt number, available time, lease expiry and terminal status. Claim jobs atomically using row-level locking such as `SKIP LOCKED`; perform network work outside a database transaction. A lease token fences stale workers from updating job state and committing results after reassignment. Retry transient failures with bounded exponential backoff and jitter, honor provider limits and keep terminal diagnostics. Source upserts remain idempotent because job execution may occur more than once. Track queue age and depth, job latency and provider throttling. Rate-limit shared provider access across worker instances using persistent shared coordination or a provider-specific concurrency cap.

### 7.3 Approved beta design envelope and service targets

The approved initial design envelope defines assumptions for load testing. The service targets are baseline beta objectives, with actual performance and capacity to be measured.

| Parameter | Approved test envelope |
|---|---:|
| Registered learners | 1,000 |
| Daily active learners | 200 |
| Concurrent interactive learners | 50 |
| Stored user-problem records | 500,000 (illustrative 500 per registered learner) |
| Graded reviews per active learner per day | 30 |
| Eligible automatic profiles | Up to 1,000 in the scenario |
| Target sync cadence | 30 minutes, subject to source limits |

The scenario implies approximately 6,000 review events/day and 48,000 periodic profile jobs/day (about 0.56 jobs/second on average before retries), potentially much more source traffic if history requires multiple pages. Large imports and synchronized scheduling bursts matter more than averages. Jitter, incremental cursors where source capabilities allow, rate-limit budgeting, per-source work limits and realistic provider tests are required. An earlier pilot can use fewer active profiles while evaluating achievable freshness.

| Approved service objective | Initial target |
|---|---:|
| Ordinary dashboard and revision API p95 | < 500 ms |
| Monthly service availability | 99.5% |
| Eligible automatic sync job success | ≥ 95% |
| Recovery point objective (RPO) | ≤ 1 hour |
| Recovery time objective (RTO) | ≤ 4 hours |

Load-test dashboard, due queue, review completion and concurrent imports with realistic data sizes. The PRD's initial targets are p95 under 500 ms for ordinary dashboard and revision APIs under agreed beta load and 99.5% monthly service availability after measurement begins. Measure availability and latency with defined request classes and windows. Monitor achieved sync freshness separately from job success (PRD target ≥95% eligible automatic job success). Set recovery objectives through backup/restore testing; the approved targets are RPO ≤1 hour and RTO ≤4 hours, with managed-backup capabilities and recovery procedures to be verified. Continuous recovery or sufficiently frequent backups should support the recovery point target. A full recovery event may affect the monthly availability target.

Scale API replicas for interactive load and worker pools for queue delay. Adjust connection pools and query indexes based on measured saturation. Consider a dedicated queue when job volume, delivery features or database contention justify it. More specialized data stores require evidence of relational storage limitations.

## 8. Security, privacy, observability and measurement

- Require HTTPS and secure, HTTP-only session cookies; apply CSRF protection on state-changing browser requests. Authentication establishes internal user identity. The backend verifies authentication and resource ownership for every user-scoped request, including jobs, exports and notebook access.
- Use least privilege for the application and database roles. Store service secrets and authorized platform credentials in a secrets manager or encrypted credential storage. Limit scope, support revocation and exclude credentials from logs.
- Restrict uploaded file size, parse expected formats safely and validate provider identifiers and URLs against supported platform patterns. Sanitize rendered notes and protect against injection. Apply request and job limits, especially refreshes and bulk imports.
- User code, notes, submission details and export files remain private. Apply retention/expiry to temporary artifacts. Collect beta metrics with documented user controls and minimal personal data. Phase 3 AI requests require user-authorized inputs and explicit processing controls.
- Track structured logs with correlation/job IDs and redacted errors, API p95/error rate, database latency and resource saturation, queue depth/age, import successes and failures, last-sync freshness, scheduling failures and backup status. Alert on sustained deviations and verify restoration procedures.
- Persist measurement-relevant review observations in the operational model, with restricted aggregates for analytics. Capture activation, eligible due reviews, independent recall, mode, hint/reveal status, active duration, skips/ungraded outcomes, overdue count, difficulty, review elapsed interval and completion time. Define cohorts/windows and coverage using PRD Section 9. Track review events separately from operational telemetry so logs are unnecessary for reconstructing learning history.
- Accessibility acceptance includes keyboard-operable review grades and reveal controls, labeled forms, responsive layouts and clear status feedback.

## 9. Architectural decisions for discussion

Ayan approved A01–A10 and the beta infrastructure targets. The alternatives and implications preserve the rationale for the approved architecture.

| ID | Decision | Approved option | Alternative and trade-offs |
|---|---|---|---|
| A01 | Backend decomposition — Approved | Modular monolith with separately running API and worker | Microservices offer independent release and failure boundaries, but add network calls, distributed consistency and operational overhead. The monolith facilitates atomic import/review updates and small-team development. Extract modules if deployment independence or scale becomes measurable. |
| A02 | Stack — Approved | Next.js/React/TypeScript, FastAPI/Python, PostgreSQL/SQLAlchemy, Py-FSRS | An all-TypeScript backend simplifies language/tooling, while Python aligns with Py-FSRS and future intelligence experiments. The PRD's technical direction aligns with the approved stack. |
| A03 | Job orchestration — Approved | Durable PostgreSQL queue and periodic scheduler initially, with a transport-independent interface for possible Celery migration | Redis/Celery provide established worker orchestration, retry and routing primitives at the cost of another service and cross-store consistency. A SQL queue must implement lease recovery, fencing, rate coordination and monitoring correctly. An established SQL-backed queue library may reduce that burden after compatibility review. |
| A04 | Data model — Approved | Shared canonical platform identity with private learner records and relational history | Fully user-specific records simplify isolation and manual correction, while shared identity reduces repetitive source metadata and supports consistent analytics and future recommendations. Shared data requires careful control over provenance and writes. |
| A05 | Scheduler state — Approved | Persist current FSRS state plus immutable graded review events | Recompute from events on each read for maximum derivability at higher latency and version complexity, or store latest state alone for lower storage with weaker auditability. Combining the two supports fast due queries and reproducible history, with transactional updates and modest storage overhead. |
| A06 | Authentication — Approved | Managed identity provider using OIDC or equivalent, backed by internal user IDs and secure session handling | Self-managed credentials reduce provider dependencies and may reduce direct cost, but require password storage, recovery, abuse handling and security maintenance. Managed identity adds recurring cost and provider dependency. Provider choice remains open. |
| A07 | PWA connectivity — Approved | Connected review writes and limited safe shell caching | Full offline-first support enables reviews without connectivity but requires local private data, sync queues, cross-device conflict handling and deterministic scheduling reconciliation. Connected MVP has simpler correctness guarantees and a smaller security surface. |
| A08 | Source freshness — Approved | Incremental authorized periodic imports plus user refresh and first-class manual/bulk import | Synchronous provider fetches offer immediate feedback but expose interactive latency to third-party failures and quota limits. Asynchronous imports preserve responsiveness with eventual freshness and visible job status. Provider discovery determines available incremental mechanisms. |
| A09 | Hosting — Approved | Managed relational database, containerized application services in a single initial region | A single self-managed VPS lowers direct beta spend while increasing maintenance, backup and recovery duties. Multi-region hosting improves geographic resilience but increases costs and data coordination. Managed single-region hosting balances operations and deployment simplicity subject to budget. |
| A10 | Search and analytics — Approved | PostgreSQL search, relational aggregates and operational metric capture | A separate search engine or analytics warehouse offers specialized querying at higher operational cost, data duplication and privacy management burden. Introduce if query performance or analytical workloads warrant it. |

All architecture decisions are finalized. Source coverage, detailed FSRS behavior, service configuration and operational validation are implementation-design follow-ups.

### 9.1 Job orchestration decision — Approved

| Consideration | PostgreSQL-backed queue | Celery with Redis |
|---|---|---|
| Enqueue durability | Job creation can commit atomically with profile/import changes. | Publish across PostgreSQL and Redis; use a transactional outbox or equivalent reconciliation for durable dispatch. |
| Execution and recovery | Requires reliable job claiming, leases, retry policies, fencing and terminal status. Prefer a maintained compatible library where feasible. | Celery provides task execution, retry and worker management primitives. Configure acknowledgment/redelivery and Redis persistence; application operations remain idempotent. |
| Periodic work | A periodic scheduler finds due profiles and inserts deduplicated jobs, with future execution timestamps persisted in PostgreSQL. | Celery Beat can trigger periodic discovery of due profiles. Maintain a single active Beat schedule and deduplicate jobs at the application level. |
| Operational load | Fewer infrastructure services; frequent claims, updates and purges share database resources with interactive requests. | Broker resources scale independently, with additional hosting, monitoring, connection and recovery concerns. |
| Application status | Import progress, coverage, checkpoints and errors live naturally in the relational model. | Keep the authoritative import job record in PostgreSQL; queue task status complements it. |
| Workload evolution | Suitable candidate for bounded sync/import work if load tests support it. | Rich task routing, worker pools and orchestration become valuable for more diverse and high-volume work. |

The approved beta test envelope implies about 48,000 periodic jobs/day at 1,000 eligible profiles and a 30-minute cadence, before provider pagination, manual requests and retries. This is roughly 0.56 jobs/second on average. Bursts and rate limits may dominate, so both alternatives need jitter, bounded import batches, source-specific concurrency controls, fair scheduling and load tests. Protect interactive review and dashboard latency by measuring database saturation, job age and sync freshness. Neither option changes the need for durable checkpoints, idempotent upserts and per-profile synchronization coordination.

**Approved decision (Ayan):** start with a PostgreSQL-backed queue and separate worker process, preferably using an established library that satisfies the job lifecycle requirements. Evaluate the candidate in LLD with crash recovery, duplicate dispatch, redelivery, job cancellation and concurrent import tests. Revisit Celery with Redis if library evaluation reveals excessive custom reliability work or if measured queue contention/routing requirements justify its operational cost. The application's job service and import handlers should remain independent of the transport so Celery remains a possible future migration.

References: [PostgreSQL SELECT locking options](https://www.postgresql.org/docs/current/sql-select.html), [Celery tasks](https://docs.celeryq.dev/en/stable/userguide/tasks.html), [Celery Redis transport](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html), [Celery periodic tasks](https://docs.celeryq.dev/en/stable/userguide/periodic-tasks.html).

### 9.2 Problem data model — Approved

Consider two relational models. One stores every problem, metadata and learning record under each learner. It has straightforward ownership and allows per-user corrections, but repeats platform metadata and makes future concept mappings and recommendations harder to maintain. The second uses a shared platform identity and eligible public metadata, with independent, tenant-scoped learning records. It provides consistent identity and metadata reuse at the cost of explicit ownership and merging rules.

For example, two users who import the same Codeforces problem share one canonical platform identity. Each gets their own library record, solve status, verification/provenance, submission history, notes, revision state and review history. A learner's edit of their display title or topic tags is an override of their own record. Canonical updates originate from permitted source data; a user correction cannot overwrite another learner's data. The shared identity is unique per platform and stable external problem ID. Identical titles or URLs across platforms alone cannot establish equivalence. An incomplete manual entry can remain provisional and private; reconciliation requires a dependable platform identifier and preserves the learner's notes and study history, with explicit handling for conflicting histories specified in LLD.

Separate observed source facts, user assertions and user overrides. Track field-level availability and provenance where needed, with status (solved, attempted, unsolved) independent of verification. Once solved, create one revision state transactionally. Later changes to source coverage have no effect on existing confirmed learning records. For an explicit correction to eligibility, suspend automatic scheduling while retaining prior reviews and state for later reconciliation.

**Approved A04 (Ayan):** shared canonical identity and permitted metadata, with separate learner-owned problem, submission, notebook and revision records. PostgreSQL foreign keys and uniqueness protect identity and integrity. All user-scoped access is subject to backend ownership checks, with database isolation controls evaluated during detailed design. Consider a global problem-to-concept mapping in Phase 2, with individual mastery evidence attached to learners.

### 9.3 FSRS state and review history — Approved

| Option | Benefits | Costs and limitations |
|---|---|---|
| Latest state only | Simple and fast due queue lookup, minimal storage | Loses historical outcomes, undermining the PRD's review history, recall measurement, export and scheduler audit requirements. |
| Append-only review log, reconstruct state as needed | Strong history and full replay potential | Requires reading many events for current state. Replay also depends on initialization, elapsed time, version, parameter changes and any recorded rescheduling events. Indexed due queues would need a materialized state or equivalent read model. |
| Current scheduler state plus append-only review history | Efficient indexed due queries, complete attributable history and transactional consistency | Stores additional state and requires both records to be updated atomically. Historical snapshots and versioning require retention planning. |

**Approved A05 (Ayan):** one current FSRS snapshot per eligible or previously scheduled learner-problem and an append-only event for each successfully graded review, retained for the life of the account and subject to deletion rights. The current snapshot includes a due timestamp, estimated/initialized status, version and library-supported scheduler state. Persist each review's event identity, time, grade, recall observations, mode, prior/resulting scheduler state or equivalent reproducible snapshot, and model version/configuration reference. Record preference-driven or manual scheduling changes separately whenever they alter the state without a graded review. Exact fields depend on the validated Py-FSRS version.

On successful review, use one database transaction to check session/idempotency, lock and validate the current snapshot, compute the updated state, append the review event, persist the new snapshot and complete the session/task. Repeating an identical completion returns the original result, while a stale competing review requires reconciliation. Skips and assistance interactions update the session record without creating a graded review event. A user-initiated target retention change uses a separately specified deterministic rescheduling policy and audit event. Imported solve dates are provenance-bearing estimates for initialization, never fabricated graded review events.

For the approved beta test workload (6,000 reviews/day), the event history is roughly 180,000 records over 30 days at that sustained rate. This is a sizing assumption to validate using realistic event payloads, indexes and query plans. A state snapshot supports due-queue access through a user and due-time index while events provide analytics and audit history. Replaying all prior reviews on every due query would increase processing with each learner's history. Validate any future replay, scheduler-version migration and retention changes against known input/output fixtures, preserving the original review evidence and scheduling results.

### 9.4 Authentication — Approved

| Option | Benefits | Costs and limitations |
|---|---|---|
| Managed identity provider | Outsources credential storage, login/recovery flows and provider security operations; offers a path to social sign-in and account security capabilities. | Recurring cost may grow, external availability becomes a login dependency and migration/account linking require care. |
| Self-hosted identity service | Greater deployment control and portability with established identity software. | Own hosting, patching, administration, email delivery, monitoring and recovery. |
| Application-managed credentials | Full control of application authentication and account flows. | Application must implement and operate secure credential storage, verification, password recovery, session revocation and abuse protection. |

**Approved A06 (Ayan):** use a managed identity provider supporting OIDC or an equivalent standards-based integration. Select the provider during implementation design after comparing beta pricing, supported sign-in and recovery, account linking, export/deletion, data regions, and operational limits. Map issuer/subject to an internal immutable user ID; email remains a mutable identity attribute. The backend maintains application authorization and ownership, verifies login through a secure server-side identity flow, and uses secure HTTP-only session cookies for browser requests, with CSRF protection and session expiry/revocation. Keep provider-specific code in the identity module. Connected coding profiles are separate application resources; a coding handle by itself cannot establish account identity or grant access to private platform records. Deletion includes revocation of application sessions, cancellation of jobs, erasure of personal records and coordinated deletion or unlinking at the identity provider according to its capabilities.

### 9.5 PWA connectivity — Approved

| Option | Benefits | Costs and limitations |
|---|---|---|
| Online-first PWA with static shell caching | Straightforward server-authoritative review state, small local data footprint, installability and a predictable MVP. | Internet connection required for fetching user records and confirming review progress. |
| Offline read/cache with online writes | Useful when temporarily disconnected and viewing downloaded content. | Sensitive data may persist on shared devices. Cached due dates and plans need freshness indicators and lifecycle cleanup. |
| Offline-first with queued mutations | Learners can complete sessions without connectivity. | Requires persistent private local storage, durable synchronization, stale-state and multi-device conflict resolution, timestamp/FSRS reconciliation and additional tests. |

**Approved A07 (Ayan):** online-first PWA with safe static shell caching and explicit connection status. Keep review completion, imports, notebook edits and planner changes dependent on backend acknowledgment. If connectivity drops during an open session, preserve current input in memory where feasible, show an actionable retry, and resend the same idempotency key. If a response is lost after server commit, resolve the existing session result. Configure service-worker and HTTP caching so sensitive user records and authenticated API responses do not enter shared caches. An offline page can identify unavailable features and reconnect. Reassess offline reads or review queues based on learner feedback, especially users with unreliable connectivity.

### 9.6 Deployment architecture — Approved

| Option | Benefits | Costs and limitations |
|---|---|---|
| Single self-managed VPS | Potentially low financial cost, direct control of runtime and network. | Own OS/service patching, database durability, monitoring, backup/restore and failure recovery. A single host can interrupt every service. |
| Managed application hosting and managed PostgreSQL | Independent deployment and resource allocation for web, API and persistent worker; managed database maintenance/backups. | Recurring service costs and provider-specific networking, scaling, and execution limits. Region-level outages remain possible. |
| Function-oriented serverless with managed data | Automatic request scaling and usage-based pricing can benefit irregular web/API traffic. | Cold starts, connection management and request/execution limits need validation; durable periodic jobs and long import processing require appropriate external execution. |
| Multi-region/highly distributed cloud architecture | Greater availability options and geographic reach. | Additional replication, failover, networking, data residency and data consistency complexity and cost. |

**Approved A09 (Ayan):** one initial region, using managed PostgreSQL and container-capable application hosting for Next.js, FastAPI and a long-running background worker. Run periodic job discovery via a managed scheduler or singleton process. Use same-origin HTTPS routing, private database connectivity where supported, least-privilege credentials and centralized logs and metrics. Maintain independent resource and deployment boundaries for web/API/worker, a staging environment before beta and repeatable schema migrations. Establish backup retention and validate a restore before collecting real user data. Health checks, restart policies and database recovery capabilities support the approved beta availability target, whose measured beta performance may justify replicas or additional redundancy.

The hosting provider and footprint remain open until monthly operating budget, target learner region, managed database recovery capabilities, worker execution limits and deployment workflow are agreed. Compare realistic costs including persistent worker, database, backups, egress, identity provider and monitoring as a package. Initial single-region hosting is a topology decision; exact platform and service tiers are separate implementation decisions.

### 9.7 Stack, source freshness, query infrastructure and beta targets — Approved

- **Approved A02 — Application stack:** adopt the PRD's technical direction (Next.js, React, TypeScript, FastAPI, Python, PostgreSQL, SQLAlchemy and Py-FSRS) with versioned API contracts and shared backend domain code. An all-TypeScript stack would simplify the language/tooling mix; the approved Python backend integrates the selected FSRS implementation and aligns with later intelligence needs. Select supported library versions and validate the FSRS interface during detailed design.
- **Approved A08 — Source freshness:** adopt asynchronous synchronization, target a 30-minute cadence for eligible sources, and allow rate-limited user refresh. Use authorized incremental retrieval where supported, bounded batching otherwise, plus manual/bulk workflows for all platforms. Visible job status and coverage are part of the user experience. Immediate synchronous refresh would couple interactive requests to remote latency and availability. Provider discovery confirms actual coverage, access and freshness before launch; the HLD defines the behavior under partial or delayed data.
- **Approved A10 — Search and analytics:** use PostgreSQL indexes, text search and SQL aggregates, with authoritative learning events for beta metrics. Specialized search/analytics infrastructure can offer stronger horizontal scaling and richer query features, with extra data synchronization, operations and privacy controls. Verify realistic library search performance and aggregated dashboard queries before adding another store. Full-text search relevance and indexes belong in detailed design.
- **Approved beta envelope and service targets:** use Section 7.3 as the initial test design, including 1,000 registered users, 200 daily active learners, 50 concurrent learners, up to 500,000 user-problem records and 6,000 review events/day. The 48,000 periodic jobs/day figure is a maximum scenario for 1,000 eligible profiles and the nominal 30-minute cadence, constrained by source limits. Use the PRD targets of API p95 <500 ms, 99.5% monthly availability after beta measurement and ≥95% eligible automatic sync job success. The approved RPO is ≤1 hour (potential data loss window after disaster) and RTO is ≤4 hours (recovery duration). The stricter recovery point target protects core review history. Validate backup capabilities and restore before launch; track actual service performance rather than treating the targets as measured guarantees.

The HLD is finalized as the architecture baseline. The next project chat is `03 — Database & API Design`. That design stage will derive the database schema, constraints, migrations and API contracts from the PRD and HLD. Hosting/identity provider selections, permitted source coverage validation, detailed FSRS behavior and load/recovery verification remain explicit implementation-design items.

## 10. Future evolution

| Phase | Extension |
|---|---|
| 2 | Add concept hierarchy, problem-concept mappings and evidence records. Derive mastery with explicit scoring and confidence; record unseen transfer tests independently of FSRS reviews. Introduce rule-based recommendation module and extend planning with weak-topic practice and interview deadlines. Implement weekly reports and mistake journal. |
| 3 | Evaluate pgvector and embedding pipelines before adopting dedicated vector infrastructure. Model prerequisite and concept relationships relationally initially and evaluate graph-specific storage when traversal/query requirements justify it. Add scoped AI analysis jobs with user consent and reviewable outputs. |
| 4 | Add client/API integrations for extension, native apps, mock interviews and accountability as demand and permissions justify. |

Stable user/problem IDs, provenance, versioned review events and module interfaces give later intelligence modules access to attributable evidence while preserving MVP history. Capture explicit event types during Phase 2 for independent solving and unseen transfer performance.

## 11. Requirements traceability and design exit criteria

| PRD capability | Architecture coverage | MVP verification |
|---|---|---|
| FR-01, FR-02, FR-04 | Identity, preferences, adapters, import jobs | Register, link/import any launch source, inspect freshness and coverage, retry failures. |
| FR-03, FR-08 | Library, canonical identity, personal records and notebook | Solved/attempted/unsolved states, deduplication, correction, preserved approaches, provenance and private access. |
| FR-05, FR-09 | Dashboard, progress, data ownership | Verified versus recorded metrics, unknown data, upcoming workload, history, export and deletion. |
| FR-06, FR-07, FR-10 | FSRS engine, sessions and versioned review events | Three modes, override, hidden notes, grade/skip/reveal, idempotent completion and next due date. |
| FR-13 | Persisted daily planner | Budget fit, retention priority, overflow, carry-forward and manual override preservation. |
| PRD Sections 7–9 | Operations, security, accessibility and instrumentation | Tenant isolation, retry integrity, responsive UI, time correctness, load test and privacy-controlled beta measurements. |

Before implementation design is complete, validate permitted source data, limits and import contracts; specify schema, constraints, migrations, API payloads and key UX states; define FSRS initialization, grading, target changes and concurrency tests; confirm deployment budget and verify the approved beta workload and recovery targets. The MVP implementation must demonstrate the PRD's import-to-revision acceptance workflow before beta launch.
