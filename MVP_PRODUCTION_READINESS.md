# DSA Mastery Platform · MVP production readiness

**Decision — HOLD controlled public beta.** The integrated learning workflow runs locally. The local performance target passed for the measured routes. Container advisories, provider authorization, live identity and storage, full accessibility, managed recovery, cost and operational gates remain open. No production release, paid provisioning, registry push, public DNS change or third-party learner import was performed.

## Baseline and scope

This assessment carries forward the approved [PRD](PRD.md), [architecture](HLD.md), [database and API](DATABASE_API_DESIGN.md), [integrations](PLATFORM_INTEGRATIONS.md), [retention](RETENTION_ENGINE.md), [planning](DAILY_PLANNING_ENGINE.md), [UX](FRONTEND_UX_DESIGN.md), [Direction A approval](ux-design/APPROVAL.md), [visual concepts](ux-design/visual-concepts.html), [deployment](DEPLOYMENT_INFRASTRUCTURE.md), [security](SECURITY_M2.md) and [Chat 13 handoff](CHAT_13_HANDOFF.md). The workspace contained finalized files and no prior Git commits. The [continuity index](BASELINE_TRACE.md) maps all 13 preceding Codex project conversations to their finalized artifacts. Their completion summaries were cross-checked against current code and test results. [Concept mastery](CONCEPT_MASTERY_ENGINE.md), [AI recommendations](AI_RECOMMENDATION_ENGINE.md), advanced assessment and other P1–P3 requirements remain outside MVP.

The handoff chain covers [retention](CHAT_14_HANDOFF.md), [planning](CHAT_15_HANDOFF.md), [frontend](CHAT_16_HANDOFF.md), [verification](CHAT_17_HANDOFF.md) and [operations](CHAT_18_HANDOFF.md). The existing migration chain already contains the required learning tables, checks, indexes, RLS policies and grants. The release remains at 006_coordination. [OpenAPI v1](api/openapi.json) validated with Swagger Parser across 44 paths. Generated [frontend schema](frontend/src/api/generated/schema.ts) matched the contract. No new wire fields or database migration were needed.

## P0 requirements and acceptance evidence

“Implemented” indicates local code and representative evidence. External acceptance remains conditional where stated. [Regression log](infra/evidence/regression.txt), [learning tests](backend/tests/test_learning.py), [security tests](backend/tests/test_security.py), [integration tests](backend/tests/test_library.py) and [WebKit journeys](infra/scripts/browser-check.cjs) identify the individual checks.

| Requirement | Implementation and evidence | Limits before release |
|---|---|---|
| FR-01 Account, registration and preferences | Existing managed login, onboarding, prospective retention, timezone, capacity, consent, export and deletion. Signed synthetic OIDC, session, Origin, CSRF, profile and deletion tests passed. | Real Auth0 signup, reauthentication, recovery and management deletion unverified. |
| FR-02 Integrations | Manual and file paths for Codeforces, LeetCode and CodeChef. Codeforces-only public adapter, shared permit and mocked moving-page/rejudge tests. | Hosted auto-sync defaults off. Obtain provider and metadata clearance, test authorized live history, cadence, quotas and fairness. No scraping or live sync claims. |
| FR-03 Library | Search, filters, detail, provenance, merged-root history, explicit conflict and schedule selection. Tenant and reviewed-merge checks passed. | Benchmark complex search and merging under concurrent real-size imports. |
| FR-04 Manual entry and import | Versioned writes, CSV/JSON preview, worker checkpoints, duplicate handling, invalid rows, cancellation and retry. Browser import to graded review passed. | Maximum-file resource profile, source drift and a full process-kill matrix remain open. |
| FR-05 Dashboard | Recorded and confirmed counts, active coverage, available rating, current local Monday–Sunday activity, topics, due work and plan. Unknown solve dates are separate. | Multiple profiles on a platform use the latest successful active profile for its displayed coverage. Verify multi-profile semantics. |
| FR-06 Scheduling | Py-FSRS 6.3.4, versioned configs, estimated import initialization, prospective target, immutable grade snapshots, due occurrences, priority, lapse and relearning. Numerical and parallel-grade tests passed. | No fit claim for real learners. Exercise old schema adapters, exhaustive clock/race faults and long-history costs. |
| FR-07 Sessions | Safe prompts, hint and note acknowledgement, skip, timeout, grade constraints, stale competitors and idempotent receipt recovery. Tested transaction rollback after event write. | Verify every interruption point and multi-device recovery. Draft and retry state are tab-local. |
| FR-08 Notebook | Original and alternate approaches, notes, complexity and code. WebKit preserved an explicit draft choice during an edit conflict. | Human review of large snippets, assistive navigation and reveal semantics remains open. |
| FR-09 Progress and portability | History, upcoming calendar, mode and difficulty metrics, recorded activity, JSON export and deletion. Null responses stay in the independent recall denominator. | No measured beta cohorts or optional derived analytics pipeline. Verify production object version deletion and full-size exports. |
| FR-10 Modes | Quick, Deep and Full prompts, repeated-failure escalation, bounded median durations and manual override. All three modes exercised at API level. | Automatic allocation retains the baseline when it cannot obtain shortening consent. Learners may explicitly select shorter work. Browser coverage does not span every mode and grade. |
| FR-13 Planner | User budget, urgent priority, 25% initial reservation, minimum progress, carry links, locked and manual choices, overflow, date lookup, atomic linked completion and ad hoc supersession. Race, timezone and budget tests passed. | Historical items retain snapshots but overflow uses live due work. Signed offset pages can shift under concurrent updates. More DST, interrupted session and carry cases need validation. |

## Verification and measured capacity

The final disposable PostgreSQL 17 run passed 36 Python tests in 2.802 seconds plus SQL integrity, migration, repeat migration, role isolation, gateway and API outage recovery checks. Injection failures in the log were expected. Missing tenant context, cross-user access, expired sessions and unauthorized assistance were rejected. The signed synthetic test issuer does not bypass runtime authentication. The account lock, version preconditions, tenant binding and deferred consistency checks remain active. Simultaneous conflicting grades produced one event and one conflict. Configuration and activation are committed with the grade.

Strict TypeScript, generated schema check, Ruff, production Docker builds and WebKit passed. The browser suite checked desktop, 375px and 768px states, an import worker, budget reduction and overflow, regeneration, hidden answers, grading, progress, offline fallback and history after reconnect. Only /offline.html was present in Cache Storage. Axe found no violations in the tested WCAG A/AA rules on Today, the focus view and Progress. Enter activation passed with explicit focus. Initial WebKit Tab traversal, screen readers, installation, other browsers and the complete UX acceptance matrix remain unverified.

The first 50-client attempt returned connection-pool timeouts. Admission now permits 12 requests into the thread-backed application at once. Tenant, identity and receipt pools use 8, 3 and 2 connections. The dashboard resolves metadata only for solved records. [First successful rerun](infra/evidence/beta-local.txt) and [final backend rerun](infra/evidence/beta-final.txt) each passed 16,800 HTTP calls with no errors. The second set of measurements follows.

| Direct API operation | Calls | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|
| Account | 1,200 | 63.5 | 124.1 | 150.1 |
| Library, first 20 | 1,200 | 83.5 | 113.2 | 127.1 |
| Due queue | 1,200 | 110.5 | 142.9 | 153.8 |
| Dashboard | 1,200 | 134.6 | 168.4 | 182.3 |
| Start review | 6,000 | 126.6 | 156.2 | 200.8 |
| Complete review | 6,000 | 131.0 | 160.7 | 231.6 |

[Harness](infra/scripts/beta-load.sh) on macOS/Colima, 3 CPUs, 4.79 GiB, Python 3.13.18. Each run seeded 1,000 registered synthetic accounts with 500 records each. Each of 200 active learners had 30 eligible problems. Six compressed rounds of groups of 50 concurrent learners produced 6,000 first reviews. End-of-run samples showed API memory 79.64 MiB at 11.66% CPU and DB memory 259.5 MiB at 1.40% CPU. Peak resource consumption was not measured. Local p95 was below 500 ms for these routes. This does not establish hosted SLOs or 24-hour behavior. Public network, long histories, large solved backlogs, imports, exports, concurrent workers and above-target stress need staging tests.

## Supply chain and deployment

npm production audit and pip-audit reported no known vulnerabilities for the checked dependency manifests. Trivy 0.69.3 identified bundled installer advisories. Runtime npm and pip were removed. Rebuilt image scans still reported the following package findings. Counts can overlap across images. They require remediation or a reviewed applicability assessment. Re-scan the exact candidate digests after any changes.

| Image | High | Critical | Evidence |
|---|---:|---:|---|
| API and worker | 53 | 0 | [Debian findings](infra/evidence/dsa-fixed-scan.log.txt) |
| Next.js | 11 | 1 | [Includes zlib1g CVE-2023-45853](infra/evidence/dsa-web-scan.log.txt) |
| Backup | 68 | 0 | [Ops findings](infra/evidence/dsa-ops-scan.log.txt) |

The image gate fails on high or critical advisories. A scanner disposition such as will_not_fix is not release approval. The [workflow](.github/workflows/verify.yml) has been parsed locally. GitHub Actions execution, GHCR publication, signing and provenance, remote deployment and promotion have not occurred. The [runbook](infra/OPERATIONS.md) identifies service commands, per-service keys, access boundaries, alerts, deployment order and stop conditions. [Blueprint generation](infra/blueprint.py) passed two local tests. Five private [bucket configurations](infra/storage.py) passed structural checks. Provider-side validation, IAM and replication binding, metrics ingestion, tracing, Sentry, on-call delivery and service rollback remain open.

A [local private gateway rehearsal](infra/evidence/private-gateway.txt) initially returned 503 because TLS used the public Host for the private connection. Setting the HTTPS server name to the private target fixed it. Direct gateway bypass, bad Host and client-supplied internal headers were checked with a temporary certificate. An empty discovery cycle passed with Codeforces disabled. WebKit passed again after the fix. This rehearsal ran locally with stage-like settings.

### Cost and recovery

Using the approved deployment document's assumptions, the $95–116 monthly production model includes one worker. A separate deletion worker adds $7 to isolate management credentials. The resulting planning estimate is **$102–123 per month** before excess transfer, cron, key management, telemetry or plan changes. The $130 production ceiling is unverified. The staging generator mirrors production sizing and could exceed the earlier $30–45 staging assumption. Approve cost and size before provisioning. No new spend was authorized or incurred by these changes.

The [synthetic restore](infra/evidence/restore.txt) took one second for one learner, one graded review and one completed task on the same host. Revision, counts, forced RLS and denial without tenant context passed. Stored ledger replay now compares the immutable evidence after checking the state against its key. Real age encryption with a temporary key, hashes and decryption passed with a synthetic dump stream and mocked S3. No actual cross-region backup, managed PITR, independently verified inventory or destructive rollback was attempted. RPO ≤1 hour and RTO ≤4 hours remain unproven. The required drill must measure recoverable source time and safe reopening, including identity cleanup, deletion replay, artifact recovery, session invalidation, workers and DNS.

## Release gates

1. Resolve or formally disposition all image findings. Verify exact immutable candidate digests, protected CI and rollback compatibility.
2. Approve a scoped staging budget, repository and provider access. Establish isolated staging, enable only authorized integrations and verify real identity, TLS, edge routing, private database privileges and least-privilege storage.
3. Verify object version purge, replication, retention limits and independently enumerated deletion suppression. Pass a timed managed restore and rollback exercise.
4. Complete representative staging load, sustained overload, worker fault and large-file testing, full browser/accessibility checks and alert delivery with named operators.
5. Review actual charges, consent and privacy behavior, provider compliance and remaining defects. Record approval before any production change or public admission.

Until those gates close, use synthetic data in isolated environments only.
