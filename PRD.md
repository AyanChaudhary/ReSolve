# DSA Mastery Platform — Product Requirements Document

**Version 1.0 — Finalized product baseline**  
**Source:** Project chat [00](https://chatgpt.com/c/6b2d3484-f93c-83ec-b638-e887c1bcd62d)  
**Status:** Finalized. Product owner decisions and delegated product choices are recorded in Section 12.
**Working title:** DSA Mastery Platform

## 1. Product vision — Approved

Help DSA practitioners retain knowledge and optimize their preparation through personalized revision and intelligent practice, with long-term conceptual mastery as the ultimate goal.

**Primary focus:** Retention — help learners remember and independently recall what they have already learned.

**Long-term goal:** Mastery — help learners apply retained knowledge to unfamiliar problems independently.

The platform combines progress from multiple coding websites with adaptive revision, concept mastery tracking, problem recommendations and personalized study plans.

The product should answer three questions each day:

- What should I revise today?
- What new problems should I solve?
- Which concepts do I need to strengthen?

The long-term goal is to maximize concepts mastered per hour of practice. Ayan's own need for an optimal revision schedule provides the initial use case. The project should develop into a production-quality application that other learners can use.

## 2. Target audience — Approved

| Segment | Need |
| --- | --- |
| Students preparing for placements | Retain common patterns and improve interview readiness |
| Software engineers preparing for interviews | Manage revision around limited study time and deadlines |
| Competitive programmers | Identify weaknesses and improve performance on unfamiliar problems |

**Primary audience:** Existing DSA practitioners preparing for placements or software engineering interviews, including students and working engineers.

**Secondary audience:** Competitive programmers seeking to retain advanced patterns and strengthen algorithmic intuition.

All three segments share the need to retain previously learned concepts.

## 3. Core experience

The first six steps form the MVP workflow. Mastery evidence, weakness analysis and recommendations arrive in Phase 2.

1. Connect coding profiles or import a problem history.
2. Inspect imported records and resolve missing details.
3. Open the daily revision queue and study plan.
4. Recall the approach, complexity and edge cases with previous answers hidden.
5. Record revision performance, optionally completing a full implementation.
6. Update the next revision date and review history. Once Phase 2 launches, update mastery evidence as well.
7. Review progress. In Phase 2, review weaknesses and suggestions for further practice.

## 4. Functional requirements

P0 is required for MVP launch. P1 is the Phase 2 intelligence expansion. P2 is Phase 3 AI and knowledge graph expansion. P3 covers later product expansion.

| ID | Capability | Priority | Required behavior and acceptance criteria |
| --- | --- | --- | --- |
| FR-01 | Account and preferences | P0 | Register/sign in, set timezone and retention preference, manage connected profiles and personal data. |
| FR-02 | Platform integrations | P0 | Support Codeforces, LeetCode and CodeChef at launch through authorized synchronization or manual/bulk import. Show sync status, latest successful update, coverage and errors. |
| FR-03 | Unified problem library — approved | P0 | Include solved, attempted and unsolved problems. Store platform, ID, title, URL, difficulty, topics, patterns, available submission history, solution notes/code, complexities, observations, mistakes, edge cases and revision history. Support search, filtering, editing and manual addition. Deduplicate by platform and problem identity, preserve provenance and distinguish unknown fields. Only solved problems are eligible for adaptive revision by default. |
| FR-04 | Manual entry/import | P0 | Allow users to add and correct problem records, import available history and clearly label user-supplied information. |
| FR-05 | Dashboard | P0 | Display verified/recorded solved counts, weekly activity, topic distribution, revision backlog and available ratings. Avoid treating unavailable data as zero or estimates as confirmed counts. |
| FR-06 | Revision scheduling | P0 | Automatically schedule solved problems with FSRS, starting at a configurable 90% target retention. Use Again, Hard, Good and Easy recall grades to update intervals and prioritize due and overdue reviews. Record review date, outcome, next date and model state. |
| FR-07 | Revision session | P0 | Present due problems with prior solution hidden by default. Support active recall and feedback grades. Record whether recall was independent, hints were used or notes were revealed. Allow the learner to reveal notes, skip a session or record completion. |
| FR-08 | Solution notebook | P0 | Store approaches, code supplied by users, key observations, complexity and edge cases with editable notes. Track original and alternative approaches separately. |
| FR-09 | Progress and portability | P0 | Show revision history and upcoming workload. Export user records and reviews in a documented format. |
| FR-10 | Adaptive revision modes | P0 | Support quick recall, deep recall and full reimplementation. Recommend a mode based on difficulty, recall history and available study time. Allow manual override. |
| FR-21 | Mastery tests | P1 | Add unseen related problems as a fourth revision mode. Record transfer performance separately from recall of the original problem. |
| FR-11 | Concept mastery | P1 | Track evidence per fine-grained concept/pattern and show mastery with evidence coverage and uncertainty. Distinguish unassessed from weak concepts. |
| FR-12 | Smart recommendation | P1 | Recommend unfamiliar or representative problems based on weak concepts, prerequisites, novelty, difficulty, recency and similarity. Explain recommendations. |
| FR-13 | Basic daily planner | P0 | Let users select a study time budget or enter a custom duration. Prioritize due reviews, dynamically allocate time, carry unfinished tasks forward, expose backlog and allow manual changes. |
| FR-22 | Intelligent daily planner | P1 | Extend daily plans with concept mastery, weak-topic practice and new problem recommendations. Explain the allocation. |
| FR-14 | Mistake journal | P1 | Log recurring reasoning and implementation mistakes, link to problems and support review of recurring issues. |
| FR-15 | Interview countdown | P1 | Adapt the plan to target dates, available time and skill gaps. |
| FR-16 | AI solution analysis | P2 | Analyze user-authorized code for approach, complexity, alternatives and mistakes; identify uncertainties and let users correct conclusions. |
| FR-17 | Knowledge graph | P2 | Model concepts, relationships, prerequisite edges and problem mappings; use these to explain gaps and guide review or recommendation. |
| FR-18 | AI interviewer | P3 | Run mock interviews with progressive hints, reasoning evaluation and actionable feedback. |
| FR-19 | Browser extension | P3 | Capture accepted submissions and optional revision feedback with user authorization; report integration failures. |
| FR-20 | Accountability | P3 | Support optional shared goals and reminders, with controls for visibility and participation. Evaluate leaderboards using user demand. |
| FR-23 | Semantic recommendations | P2 | Use embeddings and concept graph relationships to improve candidate selection. Measure relevance and duplicate avoidance against rule-based ranking. |
| FR-24 | Weekly progress report | P1 | Summarize new solves, revisions completed, recall trends, concept coverage and suggested next actions. Label incomplete source coverage. |

### Platform integration scope — Approved

All three platforms are supported at launch. Codeforces uses its documented API. LeetCode and CodeChef use authorized access when available and manual or bulk import otherwise. Independent adapters, background synchronization where supported, deduplication, sync status and error handling are required.

Implement the Codeforces adapter first and support all three sources through automated or manual workflows at launch. Verify coverage and authorized access to LeetCode and CodeChef during discovery. Their terms restrict scraping or automated access, so integration depends on permitted access. Manual entry and bulk import are first-class workflows. Full histories, source code and account-specific records must be treated as unavailable until they are actually obtained through authorized means. Sources: [Codeforces API](https://codeforces.com/apiHelp), [LeetCode terms](https://leetcode.com/terms/), [CodeChef terms](https://www.codechef.com/terms).

Each source has a documented coverage contract, sync cadence, error handling, deduplication rules and user-visible freshness. Begin with a 30-minute sync target for eligible sources, constrained by provider rate limits, queue load and backoff. Also expose a user-initiated refresh within those limits. Preserve imported records if an integration fails.

## 5. Four intelligence engines

### Retention — when to revise

Use FSRS as the approved core scheduling method. Track difficulty, memory stability, estimated recall probability, review outcomes and due dates. Begin with a configurable target of 90% recall. This is a scheduler setting and an estimated probability. Measured recall may differ. Test the adaptation to coding tasks against fixed Fibonacci/exponential schedules. Initialize historical solves with an initial review due, using the known solve date when available. Mark the starting memory state as estimated until the learner provides review feedback. Batch large historical imports into a manageable initial review queue, preserving the remaining unassessed backlog.

| Revision mode | Activity | Estimated time | Release |
| --- | --- | --- | --- |
| Quick recall | Recall the approach and complexity | 2–3 min | MVP |
| Deep recall | Derive the algorithm and edge cases | 5–10 min | MVP |
| Full revision | Implement from scratch | 15–30 min | MVP |
| Mastery test | Attempt a previously unseen related problem | 20–40 min | Phase 2 |

Automatically recommend a revision mode based on recall history, problem difficulty and available study time. Users can override the recommendation. Mastery tests provide evidence for the mastery engine. For FSRS grading, Again means the core approach could not be recalled, Hard means substantial effort or limited prompting was required, Good means independent recall with ordinary effort, and Easy means fluent independent recall. Showing an answer or skipping a review is recorded explicitly. Skips do not advance scheduler history. Use unseen tests as separate mastery evidence rather than silently counting them as reviews of the original problem.

### Mastery — what the learner understands

Phase 2 introduces a hierarchy of concepts and patterns. Track evidence from recall, independent solves and unfamiliar problems. Approved provisional starting weights are independent solving 30%, recall accuracy 25%, unseen-problem performance 25%, efficiency 10% and difficulty-adjusted time 10%. Mark concepts with insufficient evidence as **Not Yet Assessed**. Refine the provisional weights using real user data. Normalization and minimum evidence thresholds require validation.

### Recommendation — what to solve next

Phase 2 initially ranks candidates using explicit rules based on concept weakness, prerequisites, difficulty progression, novelty, similarity and user goals. Introduce semantic embeddings and the concept knowledge graph later. Prefer representative problems across different variations, and explain why each was selected. Use interleaving across topics and transfer tests to evaluate whether learning generalizes.

### Planning — how to use study time

MVP produces a plan within the user's available study budget using due reviews, durations and carry-forward tasks. Phase 2 extends planning with concept mastery, new problem recommendations and interview deadlines. Prioritize retention and dynamically allocate time between due revisions, weak concept practice and new problems. Account for duration, upcoming interview dates, goals, mastery, backlog and previous performance. Carry unfinished tasks forward, explain allocations and allow manual customization.

### AI role

Use deterministic scheduling and explicit scoring rules initially. Consider embeddings for semantic similarity and LLMs for interpreting solutions, hints and mock interviews. AI outputs should be reviewable and never silently count a solve or override review history.

## 6. Differentiation — Approved positioning

Intelligent retention is our primary competitive advantage, supported by efficient revision modes and pattern-based practice. Measurable conceptual mastery is the long-term differentiator, supported by transfer testing, personalized planning and future AI and knowledge graph capabilities.

| Differentiator | User value |
| --- | --- |
| Adaptive spaced repetition with active recall | Focus on problems approaching forgetting |
| Granular concept mastery | Understand skill gaps beyond aggregate solved counts |
| Representative pattern-based revision | Reduce redundant practice while preserving coverage |
| Transfer tests | Measure ability to apply a pattern to new problems |
| Knowledge graph | Explain prerequisites and relationships |
| Time-aware planning | Fit revision and learning into realistic schedules |
| AI solution analysis | Derive actionable feedback from actual reasoning and code |

Chat 00 identified Codolio, Recall, LeetSRS, DSA Prep, Revise and DSABuddy as products to compare. This is a historical competitor shortlist. Product capabilities and differentiation claims require current validation before external use.

## 7. Non-functional requirements — Approved quality goals

| Area | Requirement / initial target |
| --- | --- |
| Reliability | Idempotent imports; retries with backoff; retain valid records through partial source failure. |
| Correctness | Preserve source attribution, deduplication and review history. Repeated sync must not increase counts incorrectly. |
| Performance | Initial target p95 under 500 ms for ordinary dashboard and revision API calls under agreed beta load. Run remote synchronization asynchronously. |
| Availability | Initial target 99.5% monthly service availability after beta measurement begins. |
| Security | HTTPS, protected authentication, tenant isolation, secrets management and least privilege for platform access. |
| Privacy and portability | User control over stored code, linked profiles, exports, deletion and AI processing; no exposure of other users' records. |
| Accessibility | Responsive desktop/mobile layouts, keyboard navigation, readable text and accessible review controls. |
| Time correctness | Store timestamps consistently and compute due dates according to learner timezone. |
| Observability | Monitor import success, background jobs, API latency and review scheduling errors. |
| Maintainability | Modular engine boundaries, versioned scheduling/scoring logic and integration adapters. |
| Scalability | Support growth in active users and background workloads. |

The quality goals are approved. Refine measurable service targets, load assumptions, scalability objectives and reference devices during system design.

## 8. MVP and scope boundaries — Approved

The MVP is a responsive browser-first PWA for the complete import-to-revision workflow.

| In scope | Delivery outcome |
| --- | --- |
| Account and preferences | Sign in, manage profiles and timezone, set target recall and study budget. |
| Three-platform support | Codeforces automatic sync, LeetCode and CodeChef authorized integrations when available, manual or bulk imports for all. |
| Problem library and dashboard | Search, filter, inspect and edit records across platforms, with accurate coverage labels. |
| Adaptive retention | FSRS scheduling, due queue, review history, recall feedback and workload management. |
| Revision modes | Quick recall, deep recall and full revision, with recommendations and overrides. |
| Solution notebook | Record approaches, code, complexity, mistakes and observations. |
| Basic daily planner | Retention-first time allocation, backlog visibility, carry-forward and customization. |
| Data ownership | Export, account deletion and separation of user records. |

Phase 2 delivers concept mastery, mastery tests, smart recommendations, advanced planning, mistake analysis and interview preparation. Phase 3 adds embeddings, semantic recommendation improvements, the concept knowledge graph and AI solution analysis. The AI interviewer, browser extension, native apps and accountability features are later expansion.

The initial product links users to existing problem-solving platforms and supports their own authorized notes/code. Full online judge infrastructure, native apps, social competition and a proprietary question catalog are outside the MVP. The beta is free. Pricing decisions can follow evidence of sustained user value.

### MVP acceptance criteria

- A new user can register, connect Codeforces or enter problems from any of the three supported sources, inspect coverage and complete a first review.
- Importing the same accepted problem twice produces one library record and preserves existing user notes and review history.
- A learner can schedule, perform and grade each of the three MVP review modes and see the resulting due date and history.
- A daily plan fits the time budget, prioritizes retention and exposes unfinished tasks and overflow. Manual overrides persist.
- The application distinguishes solved, attempted and unsolved states from separately recorded verification status and missing fields. Failed imports preserve existing valid data.
- A user can access, export and delete their own stored data. Another user's records are inaccessible.
- Beta metrics can be collected with appropriate user controls and defined measurement windows.

## 9. Success metrics — Initial beta targets

**Primary success metric: independent recall success rate.** Measure the share of eligible due reviews where users report recalling the approach independently before revealing notes or receiving substantial hints. Track eligible reviews, response coverage, mode and elapsed time separately. The long-term success metric is transfer performance on previously unseen problems.

Use the following targets to guide beta decisions. They are starting hypotheses, subject to a measured initial baseline and cohort size.

| Metric | Definition | Initial target |
| --- | --- | --- |
| Independent recall | Eligible graded due reviews reporting independent recall without hints or revealed solutions / all eligible graded due reviews | 85–90% by week 4 |
| Recall improvement | Change in independent recall for comparable due reviews from early to later beta weeks | +15 percentage points, where baseline permits |
| Revision efficiency | Median active review time per successfully recalled problem across comparable difficulty and modes | 20% reduction, without deterioration in recall |
| Activation | New users adding/importing a solved problem and completing a first review / new registered users | ≥60% within 24 hours |
| Review completion | Due reviews finished / due reviews scheduled in a reporting week | ≥70% among active users |
| Week 4 retention | Activated users completing at least one review during days 22–28 / eligible activated cohort | ≥25% |
| Sync reliability | Successful eligible automatic jobs / attempted eligible automatic jobs, excluding canceled jobs | ≥95% |
| Import data integrity | Duplicate confirmed solve records and lost review records in release acceptance scenarios | Zero |
| Unseen transfer performance | Independent correct solves on unfamiliar related problems / attempted transfer tests | Phase 2 baseline, then measured improvement |

Instrument timestamps, source, review mode, outcome, independent recall, hint/reveal status and active duration. Measure recall by time since last review and review mode to reduce bias from mixing easy and hard tasks. Track the number of overdue, skipped and ungraded reviews alongside recall success. Respect user privacy and consent. Small beta samples are directional. Evaluate results over an initial four-week beta cohort, report uncertainty, and refine targets with evidence before public launch.

## 10. Product roadmap

| Phase | Deliverables | Exit outcome |
| --- | --- | --- |
| 0 — Discovery and design | Validate integration access, detail FSRS initialization/ratings, HLD, LLD, database schema, API contracts and key UX flows | Feasible source coverage and agreed architecture |
| 1 — MVP | Responsive PWA, three-platform support, manual/bulk import, problem library, dashboard, notebook, three adaptive revision modes, FSRS and basic planner | End-to-end retention workflow meets acceptance criteria and beta starts |
| 2 — Mastery and recommendations | Hierarchical mastery, fourth revision mode (mastery tests), rule-based recommendations, advanced planner, mistake journal, weekly progress and interview countdown | Learners receive evidence-based practice guidance and transfer performance can be measured |
| 3 — AI and graph | Semantic embeddings, concept knowledge graph, AI-assisted solution analysis and richer recommendation explanations | Validate relevance and feedback quality against earlier approaches |
| 4 — Expansion | Permission-based browser extension, AI mock interviewer, native mobile app and optional accountability | Prioritize based on demonstrated demand, integration feasibility and cost |

Release sequencing is dependency-based. Define dates, staffing and effort estimates after system design. Continue production reliability, usability research, metric reviews and user feedback across all phases.

## 11. Technical direction for system design

From chat 00: responsive Next.js/React/TypeScript with PWA support, Python/FastAPI, PostgreSQL/SQLAlchemy, Py-FSRS, scheduled background sync and Docker. A modular monolith provides the initial structure. Consider pgvector, LangGraph, Redis, Celery, cloud or local LLMs and graph-specific storage when feature and scale requirements justify them. Detailed architecture belongs in the subsequent design discussion.

## 12. Decision register

The product owner approved the major requirements individually and delegated final decisions on the remaining scope, success metrics and roadmap. Explicit approvals are distinguished from decisions made under that delegation. Implementation details and numeric service levels remain subject to refinement during system design and beta measurement.

| ID | Decision | Agreed outcome | Status |
| --- | --- | --- | --- |
| D01 | Product vision | Retention is the primary focus; conceptual mastery is the long-term goal | Approved by Ayan |
| D02 | Primary audience | Students and software engineers preparing for interviews; competitive programmers as secondary audience | Approved by Ayan |
| D03 | Client | Responsive browser-first PWA | Approved by Ayan |
| D04 | MVP | Responsive web app, 3 platforms, library/dashboard, FSRS, 3 revision modes, notebook and basic planner; mastery and recommendations in Phase 2 | Approved by Ayan |
| D05 | Launch platform coverage | All three platforms; automatic Codeforces sync, authorized LeetCode/CodeChef integration when available, manual or partial imports otherwise | Approved by Ayan |
| D12 | Problem library | Include solved, attempted and unsolved problems; default adaptive revision eligibility is solved only | Approved by Ayan |
| D06 | Revision method | FSRS with configurable 90% starting retention, automatic scheduling of newly solved problems, four recall grades and prioritization of due/overdue reviews | Approved by Ayan |
| D13 | Revision modes | Quick recall, deep recall, full revision and mastery test; automatic selection with manual override | Approved by Ayan |
| D14 | Mastery engine | Hierarchical concept tracking; provisional weights 30/25/25/10/10; insufficient evidence marked Not Yet Assessed | Approved by Ayan |
| D15 | Recommendation engine | Rule-based ranking initially; embeddings and concept knowledge graph later; explain each recommendation | Approved by Ayan |
| D16 | Planning engine | Dynamic time allocation, retention priority, carry-forward tasks and manual customization | Approved by Ayan |
| D17 | Non-functional requirements | Approve quality goals; refine measurable performance, availability and scalability targets during system design | Approved by Ayan |
| D07 | Product differentiation | Intelligent retention as primary competitive advantage; conceptual mastery as long-term differentiator | Approved by Ayan |
| D08 | AI scope | Solution analysis and similarity in Phase 3; mock interviews later | Finalized under delegation |
| D09 | Success metrics | Independent recall primary; transfer performance long term; beta target table and measurement definitions in Section 9 | Finalized under delegation |
| D10 | Business model | Free beta; assess pricing after validating ongoing user value | Finalized under delegation |
| D11 | Data ownership | Account-controlled import, export and deletion; optional AI processing | Finalized under delegation |
| D18 | Delivery roadmap | Scope and acceptance gates by phase in Sections 8 and 10 | Finalized under delegation |
| D19 | Initial scheduling details | Historical backlog initialization, grade definitions and sync frequency refined in design | Finalized under delegation |

## 13. Risks and design questions

- Source access and history completeness differ. Validate integration feasibility and provide manual fallback.
- FSRS recall ratings may conflate recognition, reasoning and implementation. Establish feedback definitions and evaluate learning outcomes.
- Self-reported scores and broad tags can distort mastery estimates. Track evidence type and confidence.
- Problem similarity can over-select familiar variants. Combine prerequisite coverage with unseen transfer tests.
- AI assessments can misinterpret code and expose sensitive information. Require user-authorized inputs, reviewable outputs and scoped data.
- The breadth of planned intelligence features may delay a useful MVP. Maintain the approved MVP and evaluate later features against demonstrated learner value.
