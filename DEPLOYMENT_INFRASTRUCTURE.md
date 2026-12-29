# DSA Mastery Platform — Deployment & Infrastructure

**Activity 10 | Version 1.0 | 25 December 2026 | Finalized design**

**Approval:** Ayan approved INF-01–INF-24 and the balanced MVP configuration in Activity 10. This specification records that approval and the implementation gates. Production resources have not been provisioned or benchmarked. USD estimates are dated planning figures, exclusive of tax and promotional credits.

## 1. Scope, objectives and architecture baseline

Deliver a secure, recoverable, online-first learning product operated by one developer. Preserve the modular monolith and shared domain services; deploy web, API and worker independently. Manage the database and hosting platform, automate repeatable operations, use private network paths, minimize data collection, and scale according to measured demand. Prefer portable OCI images, SQL, OIDC, S3-compatible interfaces and OpenTelemetry. Architectural authority remains with the approved PRD, HLD, domain designs, SQL migrations and OpenAPI. Infrastructure choices cannot change a learning rule, source permission, schema constraint or API response.

| Approved beta envelope | Design and acceptance target |
|---|---|
| Registered / daily active / concurrent interactive learners | 1,000 / 200 / 50 |
| User-problem rows | 500,000 |
| Daily review events | 6,000 |
| Ordinary dashboard/revision API p95 | < 500 ms |
| Monthly availability | 99.5% |
| Eligible automatic sync success | ≥ 95% |
| RPO / RTO | ≤ 1 hour / ≤ 4 hours |

MVP implements Next.js App Router, React, strict TypeScript, responsive PWA, Python FastAPI, SQLAlchemy/Alembic, PostgreSQL 17 (approved compatibility floor 16), pinned Py-FSRS, PostgreSQL-backed durable jobs and managed OIDC. Phase 2 adds evidence/mastery, transfer tests, deterministic recommendations and mixed planning through additive migrations and domain modules. Phase 3 adds opt-in AI, semantic retrieval with pgvector, relational concept relationships, and separately bounded inference workers. No live AI provider, graph database, Redis dependency or Kubernetes for MVP.

## 2. Approved decisions and alternatives

The following are approved decisions, with initial engineering consequences and incremental costs. Dollar values refer to Section 11; overlapping costs are counted once in the budget.

| ID | Choice and rationale | Alternatives and engineering implications | Cost/month; release |
|---|---|---|---|
| INF-01 | Render managed application platform; low maintenance and predictable compute | Railway usage-metered containers; Fly.io Machines require more placement/proxy configuration; AWS ECS/RDS requires IAM/network/load balancing. OCI images retained. | $0 workspace baseline + service meters; MVP |
| INF-02 | Singapore primary, subject to confirmed target audience and residency; co-locate web/API/worker/DB | Frankfurt or US if audience or lawful residency requires; region change creates new resources and data cutover | Included in selected rates, verify regional egress; MVP |
| INF-03 | Separate OCI web, API and worker; one backend codebase | Single combined container couples releases and capacity; distributed microservices add consistency and operations | $39 compute initially; MVP |
| INF-04 | Public Next.js ingress proxy to private FastAPI on same origin | Separate public API or paid gateway requires additional security/routing; deploy controlled proxy with streaming | Included in web; MVP |
| INF-05 | Managed PostgreSQL 17, initially 1 CPU/2 GB and 20 GB | Fly MPG, Neon, AWS RDS; RLS, role creation, pooling, extensions and restores must validate on chosen tier | $46; MVP |
| INF-06 | PostgreSQL queue + managed cron discovery; shared transactional handlers | Embedded scheduler or Celery/Redis; alternative needs lease/fencing and migration design | $1–3 discovery + worker included; MVP |
| INF-07 | Cloudflare DNS, edge protection and allowlisted CDN paths; Render TLS | Render edge cache can also serve static files; no dynamic cache; test default origin alias | $0 at baseline plus domain; MVP |
| INF-08 | Auth0 B2C managed OIDC + database application sessions | Cognito integrates AWS; Clerk offers managed flows, OIDC suitability and pricing need validation. Identity abstraction and issuer/subject portability | $0 within free allowance; MVP |
| INF-09 | Regional Amazon S3 private artifacts and independent recovery bucket | R2 cheaper egress, location hints not guaranteed; PostgreSQL blob storage increases DB backup/IO | Metered $3–12 estimate; MVP |
| INF-10 | Paid PITR, independent encrypted recovery copies, tested restoration | HA protects instance outage; cross-region replicated backups/standby raise recurring spend. Require verified RPO/RTO | Included PITR + independent storage/cron; MVP |
| INF-11 | Separate database logins, forced RLS, narrow dispatch and deletion roles | Single broad login breaks isolation; managed platform must support role/grant and safe restore | Included; MVP |
| INF-12 | Per-service platform secrets, independent environment credentials | Vault/cloud secret manager adds setup and recurring costs; use platform access control and rotation | Included; MVP |
| INF-13 | Docker Compose local parity | Native installation increases environment drift; use same major PostgreSQL and runtime versions | $0 local; MVP |
| INF-14 | Render Blueprint YAML plus versioned external service provisioning instructions | Terraform/OpenTofu useful for multi-provider drift/state, Pulumi programmatic alternative; adopt as complexity warrants | $0 tooling, engineering time; MVP |
| INF-15 | GitHub Actions + GHCR immutable image digests | Render build pipelines/ECR; preserve portable CI and registry access controls | $0 within applicable quotas; MVP |
| INF-16 | Separate staging/production, immutable image promotion after explicit approval | Shared network/data or automatic prod deploy introduces exposure/release risk | $30–45 baseline staging compute assumption; MVP |
| INF-17 | Sentry errors, Grafana Cloud OTel metrics/traces/logs and provider metrics | Datadog or CloudWatch with higher cost/config; free quotas and redaction first | $0 initially, reserve for growth; MVP |
| INF-18 | Rolling application releases with additive migrations, explicit prod promotion | Blue-green/canary require extra capacity and traffic controls; readiness/liveness and rollback verify | Temporary deploy overlap, budget headroom; MVP |
| INF-19 | Scale API/web and worker separately on measured demand | Vertical scaling where CPU/memory/query bottleneck dominates; enforce connection and provider quotas | Incremental per instance; MVP onward |
| INF-20 | Enable PostgreSQL same-region HA/read replica when justified | Start HA for stricter availability or independent DR; read replicas serve lag-tolerant reads only | HA adds equivalent DB compute/storage, $46 initially; growth |
| INF-21 | Redis when measured caching or queue contention warrants | Continue indexed SQL and local request-scoped cache; durable job transport change requires reviewed correctness | From $10 Render key value; growth |
| INF-22 | Extend modular monolith for mastery and deterministic recommendations | Separate scoring service requires network/data coordination; isolate heavy projections by process first | Incremental worker/DB capacity; Phase 2 |
| INF-23 | pgvector, versioned embeddings and bounded AI worker | Dedicated vector DB/model host only after benchmark; consent, provenance, cost limits | Usage-dependent; Phase 3 |
| INF-24 | Evaluate multi-region failover and service extraction against measured requirements | Single-region active service and independent recovery copies initially; active-active adds conflicts | Quote and benchmark; growth |

### 2.1 Provider and service comparison

Official pricing/capability references are in Section 14. Costs are indicative as checked 25 December 2026; dynamic regional quotes and account eligibility must be checked before chargeable creation.

| Hosting | Frontend, API, worker and networking | PostgreSQL and operations | Indicative starting cost / assessment |
|---|---|---|---|
| Render | Paid Docker web/private/worker $7 at 512 MB; $25 at 2 GB; managed TLS, cron, internal network; HTTP health checks web, TCP private | Paid PITR, 100 DB connections on proposed $40 2 GB compute, $0.30/GB storage; Hobby 3-day recovery, Pro 7-day | $85 fixed three processes + 20 GB DB before cron, traffic and storage; approved |
| Railway | Containers, private networking, usage billing; persistent workers; dynamic spending | Postgres template volumes with snapshots and pgBackRest PITR feature, verify HA/maintenance/role responsibilities | Model CPU/RAM, egress and volume/WAL usage against plan minimum; risk of variable bills |
| Fly.io | Durable Machines, private WireGuard networking and edge proxy; more operational placement configuration | MPG Basic $38 + $0.28/GB, 1 GB w/ HA, backup/pooling/PITR per pricing; Starter $72/2 GB; Singapore available | Basic + 20 GB = $43.60 DB, plus three machines, regional network and storage; viable migration path |
| Vercel | Native Next.js frontend, CDN/WAF; Pro $20 base and usage | Need selected always-on API, worker, private data path and compatible routing; split platforms add cross-network security/egress | Useful frontend alternative with independent backend costs |
| AWS | ECS/Fargate or EC2, ALB, CloudFront, Route 53, EventBridge and IAM | RDS PostgreSQL automated backup, Multi-AZ, regional configuration and cross-region backup options | Price with regional calculator, including NAT/endpoints, LB and logs; high operational setup for solo beta |
| Single VPS | Docker Compose, Caddy/Nginx, manual firewall/patch/restart | External managed DB still possible; local DB requires replication, WAL archive and restore ownership | Lightsail VPS from low single-digit USD/month, excludes secure production DB and operations; local/pilot only |

Managed database selection additionally considers Neon (Launch usage pricing $0.106/CU-hour + $0.35/GB-month; e.g. average 0.25 CU ×730h +20GB = $26.35, before restore-history/other usage; pooled/direct endpoints and potential wake latency, verify private network and paid recovery window) and RDS (mature role/extension support subject to managed restrictions, regional VPC and backups, more networking and cost). Render integrates the approved application topology. Free DB tiers and sleeping services are limited dev/pilot resources; they cannot serve the beta recovery and availability objectives.

Identity selection: Auth0 supports regular web-app OIDC, social sign-in/recovery, user management, exports and deletion; free tier up to 25k MAU as published, basic attack protection and quota limits. Separate tenants/config and verify regional availability, multiple tenant constraints, support, MFA and recovery, rate limits, identity deletion/linking and user export. Cognito User Pools supports OIDC with AWS regional control; Lite/Essentials examples include 10k direct/social MAU free, then Essentials $0.015/MAU (federated SAML/OIDC, SMS, email and advanced features have separate prices). Clerk provides hosted sign-in and identity APIs, Hobby 50k monthly retained users (MRU, distinct usage measure), Pro $20/month annual billing with extra features and excess MRU fees; evaluate issuer/subject, server-side session architecture, export/deletion and pricing before switching. Self-hosted Keycloak adds patching, credentials, database and incident obligations. No password storage in DSA.

Storage: S3 provides regional buckets, IAM policies, lifecycle, signed requests and encryption; R2 Standard publishes $0.015/GB-month and no internet egress fee, location hints are best effort, jurisdiction constraints must fit. Choose S3 for primary Singapore and an independent approved secondary region/account backup. Monitoring: use Sentry Developer (one seat, free errors/traces subject to quotas), Grafana Cloud free limits (~14-day retention, quotas verify), Render metrics/logs; paid Sentry Team $29 and paid Grafana based on usage. Datadog and CloudWatch have usage-based billing and broader operational features, revisit when incident/retention needs justify. IaC: Blueprint is native and concise; Terraform official Render provider/OpenTofu offer multi-cloud state/planning subject to provider compatibility; Pulumi adds language runtime. Registry: GHCR/private scoped pull token integrates Actions, AWS ECR offers IAM/replication but extra account setup, Docker Hub has pull-rate and private policy limits. Check billing for private packages, retention and actions before promotion.

## 3. Production topology and network

```mermaid
flowchart TB
  B[Browser / installed PWA] -->|HTTPS app.example.com| CF[Cloudflare DNS / edge WAF / static allowlist]
  CF -->|Full strict TLS| RI[Render public ingress / load balancer]
  RI --> WEB[Next.js stateless web and API reverse proxy]
  subgraph SG[Singapore primary — isolated production workspace]
    WEB -->|Private hostname /api/v1; TLS as below| API[FastAPI private service]
    API -->|TLS :5432 scoped logins| DB[(Managed PostgreSQL 17)]
    WORKER[Independent Python worker] -->|Scoped logins| DB
    CRON[Discovery / maintenance cron] -->|Narrow dispatch & tenant roles| DB
    MIG[Approved migration runner] -->|Schema owner only| DB
    BACK[Backup cron] -->|Restricted snapshot export| DB
  end
  API <-->|OIDC HTTPS| ID[Auth0 production tenant]
  WORKER -->|Authorized HTTPS| PROVIDER[Codeforces API]
  API -->|Authenticated S3 requests| S3[(Private Singapore artifacts)]
  WORKER --> S3
  BACK -->|Encrypted snapshot + manifest| BS[(S3 Singapore recovery ingest)]
  BS -->|Verified independent copy| DR[(Independent backup account/region)]
  WORKER -->|Deletion coordination| LEDGER[(Restricted deletion suppression ledger)]
  DB --> PITR[(Managed same-region PITR)]
  WEB --> MON[Redacted telemetry / external uptime]
  API --> MON
  WORKER --> MON
  CRON --> MON
  DB --> MON
```

```mermaid
flowchart LR
  Pub[Public internet] --> Edge[Cloudflare / Render TLS :443]
  Edge --> Web[Next.js :10000]
  subgraph Prod[Production private network]
    Web -->|Fixed private service address :10000| API[FastAPI]
    API -->|5432 internal TLS| DB[DB]
    Worker -->|5432 internal TLS| DB
    Cron -->|5432 internal TLS| DB
    Migration -->|5432 temporary scoped credential| DB
  end
  subgraph Stage[Separate staging network and identities]
    SW[Staging web / private API / worker] --> SD[(Synthetic DB)]
  end
  API -->|443 approved destinations| Auth[Auth0]
  Worker -->|443 fixed provider and S3 endpoints| Ext[External services]
  Web -.->|Sanitized TLS telemetry| Obs[Observability]
```

Render private services have no public endpoint; worker and cron initiate outbound only. Each environment is isolated via separate workspaces under Hobby; prove workspace private DNS/network boundaries with cross-environment negative tests. If account limits prevent multiple workspaces or isolation, use the approved Pro isolated environments feature (+$25/month). External PostgreSQL connections disabled with empty IP allowlist; administrative access through a scoped internal job/shell, audit and remove temporary credentials. Do not open DB or private API publicly. Render internal DB TLS with `sslmode=require` (provider currently documents internal self-signed certificates without verify-full support); private network + unique credentials + tested encryption compensate for this limitation. Use strict certificate verification for all internet connections.

Private HTTP proxy traffic stays in the isolated provider network. For sensitive internal hops, prefer TLS on FastAPI using a deployment-managed private CA and hostname verification in proxy and probes; if platform health/transport supports only TCP use internal TLS termination at the API container and TCP health check, verify before launch. If internal TLS cannot be supported, explicitly assess the managed private transport guarantee and require security gate approval. Frontend request API origin fixed environment value; no arbitrary upstream/SSRF. Drop incoming spoofable forwarding headers at proxy; reconstruct trusted canonical scheme/host and request ID, enforce allowed Host and Origin in API independent of client headers. Private API requires authenticated session/ownership on every user request and a separately scoped gateway authentication secret for proxy-only ingress (server-injected header stripped from public requests). Next server-side fetch also injects that credential, passes only necessary cookies/headers, no direct DB. Proxy token is additional transport authorization; it cannot identify a learner.

### 3.0 Network request sequence

```mermaid
sequenceDiagram
    participant B as Browser
    participant E as Cloudflare / Render ingress
    participant W as Next proxy
    participant A as Private FastAPI
    participant D as PostgreSQL
    B->>E: HTTPS /api/v1/reviews/due
    E->>W: Cache bypass, canonical host, TLS
    W->>A: Fixed internal origin, scoped gateway auth, cookie
    A->>D: Resolve session, verify active user
    A->>D: Begin scoped transaction; set verified tenant context
    D-->>A: Owner rows only
    A-->>W: Contract response, private no-store
    W-->>E: Preserve status and security headers
    E-->>B: HTTPS response, no public cache
```

### 3.1 Request routing and DNS

Register domain, registrar MFA/lock/renewal, Cloudflare DNS CNAME to Render domain per provider verification, TLS Full (strict), Render-managed origin certificate renewal and Cloudflare browser certificate; HTTP 301/308 redirect to HTTPS with no secrets in query. Set canonical `APP_ORIGIN=https://app.example.com`; staging uses different hostname and credentials. Login callbacks and redirects exact allowlists. Reject unrecognized hosts including default *.onrender.com for app traffic (health probe exception with minimal response); test direct origin bypass and document remaining direct-origin DDoS risk. Do not assume CDN WAF alone protects Render ingress. Enable provider ingress protections and require application authentication, rate limits and host checks; investigate provider-origin ACL or mTLS on growth if direct-origin attack persists.

| Route | Destination / behavior | Cache |
|---|---|---|
| /, public sign-in and offline page | Next public route, safe content | Only explicit public static shell and versioned assets |
| /app and protected UI/RSC | Next dynamic server components, server-only private API origin | private, no-store; no ISR/shared cache |
| /api/v1/* including auth, files, errors | Next ingress proxy to unchanged FastAPI paths | private, no-store, bypass CDN and SW |
| /_next/static/*, versioned icons/fonts | Next published immutable public bytes | immutable, max-age=31536000; only safe types and successful GET/HEAD |
| /sw.js, manifest | Next release control files | no-cache/must-revalidate; SW scope limited to app origin |
| /health/live and /health/ready | Minimal health response; public probe no diagnostics | no-store |

Use a dedicated server-side Next ingress route handler or small reverse-proxy middleware bundled in the web container (fixed /api prefix, preserve path/query/method, multiple Set-Cookie, ETag, Location safe relative, Cache-Control and streaming download/multipart). Reject encoded path traversal, oversized requests, invalid Host, unsupported methods and untrusted hop-by-hop headers; preserve CSRF, If-Match, Idempotency-Key and receipt Authorization header. No implicit retries of state-changing requests. Avoid generic proxy body buffering; apply timeout and upload ceilings aligned to approved import limits (see §4). Support request IDs, abort downstream on client disconnect, bounded concurrency. Validate all API operations with contract proxy tests. Next redirects use configured canonical URL, no attacker-controlled absolute upstream. Cloudflare cache rule default bypass, explicit allow for only hashed static prefix and public assets; bypass cookies/authorization, /api, RSC, personalized routes, errors and downloads. Render edge cache disabled initially to avoid double policy. Test two-account and direct-origin responses with real browser, curl and Cache Storage; disable CDN rules immediately on any leak.

### 3.2 Inventory and ownership

Solo developer is accountable for all resources; provider performs managed service maintenance. Separate service identities below prevent cross-environment privilege inheritance.

| Service | Initial production | Access and owner duties |
|---|---|---|
| Cloudflare / registrar | Single domain, free baseline | Developer admin MFA; DNS, TLS, WAF and expiration |
| Render web | 0.5 CPU / 512 MB, 1 replica | public TLS via ingress, API gateway credential only; developer release |
| FastAPI private | 1 CPU / 2 GB, 1 replica | API/identity sessions and tenant role; approved isolated deletion receipt credential only where needed |
| Worker | 0.5 CPU / 512 MB, 1 replica | dispatcher, worker and distinct deletion handler credentials; outbound provider/S3; developer queue health |
| Discovery cron | 0.5 CPU / 512 MB, every minute | discovery role and enqueue tenant context; no private code reads for scanning |
| Maintenance/backup | Separate approved scoped cron job(s) | expiry cleanup and snapshot export; backup credentials never supplied to runtime API/web |
| PostgreSQL | 1 CPU / 2 GB, 20 GB, 100 connections | managed patch/PITR; developer schema grants/queries/restore testing |
| Auth0 | Separate environment regular web applications/tenants | identity admin and narrow management client for deletion; provider handles authentication |
| S3 | private artifact, backup and ledger buckets/prefixes under distinct identities | lifecycle, encryption, backup isolation, developer recovery |
| GH Actions/GHCR | signed-in developer, least privileges | CI, immutable images, release manifest and production operator approval |
| Sentry/Grafana | distinct prod/staging projects | redacted telemetry, quota, alert contacts, developer incident response |

Use one persistent API process initially (async endpoints with bounded blocking executor or synchronous SQLAlchemy pool) and bounded background concurrency; no runtime persistent disks. Store files temporarily in constrained per-process scratch, delete after request, worker crash recovery via artifact ref. Uvicorn listens on configured port, UTC system clock synced by platform. Next memory pressure (image optimization/SSR) is a first scaling consideration. Build images in CI, not on production RAM.

### 3.3 Health and shutdown

Public web HTTP /health/live proves process responsive; /health/ready checks API readiness with short timeout during deployment, while static public shell may remain available on API outage. FastAPI private service Render TCP health checks only (per docs); internal /health/ready additionally probes DB `SELECT 1` through normal role, compatible migration revision and essential configuration with deadline, external synthetic checks exercise the full route. Liveness avoids dependency-driven restart loops. Mark unavailable and alert if readiness fails even with TCP healthy; promotion waits for in-network HTTPS application probe. Worker heartbeat and progress metric emitted every 30 s; stale >2 min alert; detect dead polling when eligible jobs wait. Cron tracks last successful discovery, backup separately. No secrets or tenant details in health payloads.

Set shutdown delay 90 s (Render supports 1–300 s). SIGTERM stops accepting new tasks/requests, drains short transactions, worker stops claiming, finishes bounded batch or releases/requeues with exact lease token where safe; canceled network work cannot commit. Timeout leaves lease recoverable; never acknowledge a job without committed state. Connection pool dispose on exit, web request draining and old assets compatible through rollout. Use restart on process failure, not unbounded local state. Load test CPU exhaustion, OOM, SIGTERM during review/worker commit and restart.

## 4. Durable background processing and provider operations

Keep the current schema: jobs kinds sync, bulk_import, export, account_delete, statuses queued/running/retry_wait/succeeded/partial/failed/canceled; import_runs checkpoint, job_attempts, job_actions, profile_sync_guards, existing idempotency. Scheduler every minute queries eligible due profiles by indexed next_sync_at via dsa_dispatch (only narrow routing fields). Enqueue using tenant-scoped transaction, account/profile validation, one active guard and unique logical slot; periodic jitter deterministic per profile, honor PI policy and cooldown/quotas. Overlap harmless; managed cron single-run guarantee is convenience, database uniqueness is authority. Scheduler runs bounded pages, commits checkpoints, no catch-up storm after outages. Discovery uses time-based due eligibility and does not create every missed slot. No global nightly review scheduling; due queue is derived from authoritative state and UTC instants; plans generated on explicit learner intent per DB/DP.

Worker loop polls with jitter 0.5–2 s under work, backs off to 5 s idle, capped batch; atomically claim with FOR UPDATE SKIP LOCKED and random lease token, initial lease 120 s, 30 s heartbeat from PI design. Dispatch claim and worker attempt audit recover if crash occurs between transactions. Use separate tenant context to apply work. Bind exact token, timestamp, job state, profile epoch, guard, cancel status and active user check before every batch/checkpoint/terminal commit. Network outside locks; provider connect/read 5/20 s, total 30 s, bounded response size. Work quantum ≤5 pages or 30 seconds active excluding shared permit wait; continuation preserves checkpoint/guard and accounts for claim vs failure allowance per PI. Bounded exponential retry with jitter, Retry-After and persistent shared provider throttle; no retries on permanent forbidden/private errors, no rate evasion. Lease reaper compares replacement token, expired attempts, guards and ownership; resume from committed cursor; replay deduplicates facts and rows. Explicit retry requeues same logical job/guard where eligible and records action; cancellation fences. Partial is terminal with committed useful progress; successful scoped job may still represent partial source coverage. Do not advance last_success_at for failed retrieval or fabricate coverage.

Start 2 concurrent I/O jobs per worker (test up to 4); prevent bulk/export head-of-line blocking via fair per-kind execution slots and bounded queues, prioritize deletion and interactive refresh without starvation. Separate worker process/pool for heavy bulk/export if queue age or RSS grows. Codeforces automatic only, 30-minute nominal cadence; LeetCode and CodeChef manual/bulk at MVP. Respect approved provider shared cap and manual refresh cooldown, account/profile ownership, fixed official HTTPS URL, approved methods, conservative rate limit and pagination (see PI-01–06). Codeforces publishes a maximum of 1 request per 2 seconds; the approved initial shared spacing is 2.2 seconds (~39,272 calls/day, ~818 per 30 min), before pagination and retries. At max 48,000 jobs/day = 0.556/s before page requests/retries and quota constraints. At 1–5 calls/job, average 0.56–2.78 calls/s; verify shared provider limits and eligible-profile count; if quota bound, defer and expose freshness, never multiply requests with additional workers. Even one call per every one of 1,000 eligible profiles cannot fit a 30-minute slot at the initial shared spacing; measure eligibility and pagination mix and publish actual freshness/deferral, preserving the eligible-success target and permitted quota. User-provided code/notes never executed, imports are validated CSV/JSON, no user URL fetch, schema and initial PI bounds of 10 MiB uploaded bytes, 10,000 data rows and JSON depth 16, with bounded parser memory/timeouts, stream bounded file and strict encoding. Use exact contract limits in gateway, parser, S3 and tests; no zip decompression or executable upload. Limit large exports with streaming and snapshot consistency.

Periodic maintenance uses separate commands with scoped tenant context, expiry/delete guards, no new MVP job kind: stale sessions and idempotency, artifact expiry, job diagnostic cleanup, lease reaper, provider permit refresh, backup and deletion ledger reconciliation. Keep immutable review/schedule history and domain references; do not remove jobs with referenced import/exports. Proposed diagnostics detailed log retention 30 days (provider log plan may shorten; archive sanitized aggregates if needed), import row results/idempotency payload 7 days, preserve stable review terminal outcome and dedup invariants. Existing SQL has no provider rate coordination table, and no generic maintenance jobs; choose narrowly scoped reviewed additive migration if persistent shared token-bucket needs table, or supported PostgreSQL advisory/state coordination with durable cooldown, before public beta. Validate queue library matches schema, no parallel broker at MVP. Run scheduler disabled in restored/staging unless synthetic integration capability enabled.

## 5. Database infrastructure and storage

### 5.1 Sizing and pools

Provision managed PostgreSQL 17, 1 CPU / 2 GB RAM / 20 GB expandable storage. Start with 100 connections cap documented for selected plan; confirm provider-reserved connections and exact usable count. Use separate SQLAlchemy pools per role with `pool_pre_ping`, `pool_timeout=2–5s`, `pool_recycle` below network idle policy, `max_overflow=0` initially. Ordinary transactions short, READ COMMITTED, bound parameters and UTC. Reserve capacity for concurrent old/new replicas, backups and admin; do not allocate all slots to apps.

| Connection source | Per instance cap | Stable / rolling max |
|---|---:|---:|
| API tenant pool + identity + receipt (8+3+2) | 13 | 13 / 26 |
| Worker tenant + dispatch + deletion (4+2+2) | 8 | 8 / 16 |
| Discovery and maintenance combined | 4 | 4 / 8 |
| Backup + migrator + probes/tools | 6 | 6 / 6 |
| Reserved admin/provider/headroom | 25 | 25 / 25 |
| **Budget** | | **56 / 81** |

Web has zero database connections. Recalculate on each replica increase, and include provider system usage; pool waits p95 <50 ms target, >70% usable connections triggers optimization. SQLAlchemy transaction rollback/reset on check-in and fresh `set_config('dsa.user_id', :verified_user_id, true)` immediately after begin. Verify identity/dispatch separate pools never inherited tenant context or unsafe role switching. Transaction pooler (PgBouncer) only after measured need; confirm SQLAlchemy psycopg prepared statement compatibility (disable if needed), transaction-local variables, advisory locks, migration DDL via direct connection; no session-persistent tenant state. Never circumvent RLS to improve performance.

Sizing model assumptions: 500k user-problem roots at ~2–5 KB including indexes/provenance gives 1–2.5 GB; submissions, approaches/code and source facts may add ~3–8 GB depending on actual payload; 6k review/day × 365 × ~1–3 KB including snapshots/indexes gives ~2.2–6.6 GB/year, plus schedules, plans, jobs/attempts, WAL/temp/autovacuum. These are sensitivity estimates and exclude unusually large notebooks or import bursts; measure `pg_total_relation_size`, sample bytes and growth. 20 GB start with alert at 65% and expansion at projection to 80% within 30 days, reserve maintenance/WAL capacity. No partitioning before evidence; use approved partial indexes and EXPLAIN ANALYZE on synthetic DB, monitor pg_stat_statements availability, IO, autovacuum/dead tuples and locks. Tune queries (N+1, batching/keyset pagination), retention cleanup, increase RAM/CPU then HA and read replicas. Only eventual/stale-tolerant aggregate reads on replicas; authoritative dashboard where freshness required, live due/grade, session, deletion, planning, source checkpoint use primary. Monitor lag; route to primary when replica unavailable. Read scaling cannot bypass tenant RLS.

### 5.2 Roles and migration deployment

Run existing `backend/migrations/provision_roles.sql` once with authorized administrator. Alembic revisions 001_identity, 002_library, 003_retention_planning, 004_jobs, 005_security are forward-only, migration transaction per revision. Version table public.alembic_version, domain schema dsa. Establish offline-capable IaC provisioning of role logins and privileges with runtime secrets injected separately. Managed provider default user is not runtime schema owner. Create independent LOGIN roles with NOSUPERUSER/NOBYPASSRLS, grant only required NOLOGIN group role; no GRANT to PUBLIC or membership among runtime roles. Admin and schema owner credentials only in controlled migration/restore tasks. Test managed Postgres administrative authority to create roles, grant membership, own schema and set FORCE RLS; provider-superuser restrictions are launch gate.

| Group role (baseline SQL) | Boundary |
|---|---|
| dsa_api | Authenticated scoped access, no mutable immutable-history permission |
| dsa_identity | Isolated lookup/creation and app session auth; issuer/sub and digest lookup allowed only for identity |
| dsa_worker | Tenant-domain imports/checkpoints/jobs, shared authorized canonical writes |
| dsa_dispatch | Cross-tenant narrow job/profiles metadata and claim columns, no full learning content |
| dsa_deletion | Dedicated deletion receipt and physical account cascade under trusted context |
| migration/admin | DDL and provisioning only, audited short-lived access |
| backup operator | Isolated snapshot/export authority; managed exporter or audited narrowly scoped backup login with complete-row access only as provider permits; never runtime |

All RLS tables forced, missing verified context fail closed, same-owner composite FKs, route/body ownership and 404, no runtime role switching. Identity and deletion use narrow functions/handler paths and separate pools. Validate existing precise grants against actual identity create, session lookup, expiry and revocation, dispatch claim/recovery, account deletion and backup operations. A role/grant gap becomes reviewed new migration after 005 with regression tests. Do not edit executed baseline SQL.

Deployment order: verify backup and existing revision, acquire single migration lock on dedicated PostgreSQL direct connection with lock lifetime spanning Alembic run (or controlled exclusive deploy orchestration + DB lock), run role provisioning only when needed, Alembic upgrade head, check head and smoke on test fixtures. Migration runner uses pinned candidate image and separate role, no auto migration on process startup. CI verifies from blank and representative prior schema, same major/extension provider syntax, tenant_and_review.sql rollback smoke with admin permitted to assume roles, contract generated client. Use expand-contract: add nullable/new fields or tables first, backfill batches (separate safe script), verify old/new compatibility, switch reads/writes, drop only later reviewed migration after old clients/images retired and backup. CREATE INDEX CONCURRENTLY requires explicit Alembic transaction boundary and separate failure handling; set lock_timeout/statement_timeout per migration to avoid service lockout. Failed transactional revision rolls back; inspect revision and logs, correct and retry; completed prior revisions remain. Never downgrade destructive 001–005, rollback app to compatible previous digest or forward-fix. Snapshot isolation/backup check before irreversible changes; user-facing maintenance notice if unavoidable.

### 5.3 Backup, PITR and regional disaster recovery

Render paid PITR continuous same-region with Horizon 3 days Hobby / 7 days Pro; restoration creates separate instance, no original deletion. Provider recovery window does not guarantee regional survival or measured lag. Send encrypted snapshots first to a dedicated private S3 recovery-ingest bucket in Singapore, then copy to a separate AWS account/approved secondary region (Tokyo or other approved locality; if data residency prohibits cross-border, choose approved in-country regional strategy and document residual regional risk). Schedule backup snapshot every 30 minutes, target completion including independent copy <20 minutes, alert latest verified snapshot source timestamp age >45 min, critical >60 min. A successful copy means checksum, schema head, object key inventory, source snapshot time and completed manifest persisted independently. Rolling frequent copies 24 hours (48), one daily retained 30 days inclusive, max age 30 days. Expire the ingest copy quickly (e.g. 24 hours after verified replication) and count only an independently verified secondary-region copy toward the regional recovery objective. Use S3 replication or an idempotent copy task with destination checksum/manifest confirmation; cross-region transfer and replication lag are measured, not assumed. Managed PITR retains its own 3-day window. Restore test monthly and before beta/major migrations; quarterly timed regional exercise. Verify retention provider deletion semantics, encryption and API limits. Do not assume cron guarantee prevents gaps; if snapshot age approaches 1 h, alert and rerun safely within capacity; if sustained impossible or load interference, adopt supported logical CDC/WAL/managed regional recovery or change DB provider/tier prior to beta; no silent RPO downgrade.

A provider-compatible `pg_dump -Fc` from a consistent snapshot with complete data (including FORCE RLS tables) runs on separate backup identity with direct internal DB TLS and constrained CPU/IO; never use a runtime RLS account or `--enable-row-security` partial export. Render managed admin is restricted; prove full dump of every tenant and all schemas or use provider logical exporter with verified freshness. If managed provider cannot supply complete consistent export within 30-minute cadence, escalate to supported replication/backup path or alternative approved/provider review. Credentials for full-row reading are sensitive, isolated in backup cron with no API or CI access; log only counts/checksums, not data. Use pg client 17 or compatible later as confirmed, dump roles separately as a reviewed role/grant manifest, no raw passwords. Include schema, migration version, config IDs, sequence/constraints, immutable history, and current object manifest. Encrypt before upload using versioned backup encryption key with recoverable separate access, S3 SSE-KMS/SSE-S3 layered as appropriate. Key recovery and deletion tested; no plaintext durable scratch, stream or encrypted temp and shred/delete on failure. Store independent deletion ledger and reconcile before any recovered traffic. Use backup IAM create-only where feasible, read/restore via break-glass; separate operator policy and short-lived credentials if supported, prevent accidental delete, lifecycle expiry. Never delete managed DB while its only PITR is needed.

RPO measured from latest recoverable committed business state at failure (source snapshot timestamp, not copy upload); RTO from user-visible outage detection to safe restored service with data/tenant checks. Sample recovery budget: detection/triage 15 min, choose target/setup 30 min, DB restore 90 min, suppression/reconcile 45 min, app deploy/smoke and DNS 45 min = 225 min (15 min spare). These are targets, not observed provider timings. For cold regional failover keep IaC/digests, external registry/access keys, separate backup, DNS, object manifests, and runbook reachable outside primary region. No active second region at beta. If regional restore cannot meet target, fund standby or choose provider supporting cross-region recovery before launch; validate availability impact.

### 5.4 Object storage and deletion lifecycle

Use S3 private primary region bucket for imports/exports, distinct backup and deletion-ledger account/buckets, Block Public Access at account and bucket, Object Ownership bucket-owner enforced, TLS required bucket policy, encryption at rest with S3 managed keys for temporary data; restricted KMS for independent backups/ledger if justified. Per-environment IAM principals, opaque random keys scoped to environment/account identifier (never learner handle or file name), no directory listing for public, checksums/digests, type/size before processing. Store only opaque artifact_ref, sha256 and size/expiry per schema. Worker and API authenticate to S3; browser uploads/exports use same-origin approved API (stream to/from S3); no public URLs or redirects away from approved private download route. Presigned URLs are supported for future internal transfers (short ≤60 s, scope object/verb, never log, check state on issue, revoke via deletion/key rotation); do not hand browser a signed bypass for current API. If future direct upload/download approved, enforce permission and expiry/revocation implications in API contract. Avoid CORS on private bucket, no public list, cache-control no-store/attachment, safe filename and media type.

Accepted import bytes retained until terminal job; upload preview and export bytes expire 24 h as database proposal. Worker purges after domain expiry or account delete, clears artifact_ref where supported while retaining metadata; use S3 lifecycle as backstop with longer cutoff only after ensuring no active accepted imports lost (e.g. stage temporary preview key with 2-day TTL, accepted job input prefix protected until terminal, sweeper retries and alerts >48h stale). Export expiration API returns 410 as contract. Active object backups: do not back up ephemeral import/export bytes as permanent history; regional DB restore can have expired/missing artifact refs, reconcile pending jobs to safe failures/reupload after validating absence, never falsely declare ready. If in-flight input durability is required with regional outage, copy encrypted active input to separate region with identical lifecycle and deletion hooks, measure lag; gate chosen behavior with PRD recovery and approved contracts. Source facts and reviews already committed persist via DB backups. Expired temporary bytes and stale multipart uploads cleaned; enforce deletion of all versions when versioning enabled, use lifecycle for noncurrent versions and no public access.

Account deletion workflow: explicit confirmation/recent auth, revoke all app sessions and mark deleting transactionally, reject in-flight writes by active-account lock; disallow new jobs, cancel/fence pending/running work, purge all user-specific primary and recovery artifact object versions, remove provider credentials/linkage and Auth0 identity as required, erase active DB via scoped dsa_deletion cascade, finalize coarse opaque receipt only after active cleanup and identity action. Durable minimal independent suppression ledger records accepted deletion intent and completion, keyed to immutable internal user ID and necessary issuer/sub digest (HMAC, restricted key; include enough to purge reintroduced identities). Ledger retains through max backup lifetime + 7-day buffer (37 days after completion, longer for unresolved or legal hold explicitly reviewed); no code/notes/email. Write durable accepted intent before destructive steps and ensure restore replay cannot resurrect deleting account. DB+S3 atomicity requires idempotent coordination: store proposed intent independently, confirm via committed request/status or durable acceptance record; do not erase unconfirmed proposed intents; fail closed for ambiguous restored IDs pending reconciliation. Require independent accepted deletion record before returning acceptance (if DB committed but ledger write interrupted, account already blocked and API retry/reconciler finishes; retain intent and do not grant access). Cross-store race, lost response, recovery receipt and orphan artifacts tests required. Backups age out ≤30 days (PITR 3 days); cannot selectively edit managed snapshots, restrict access and reapply deletion/consent ledger before recovered system serves, revocation also reissued by invalidating all restored sessions and identity caches. Proposed receipt expiry 7 days after completion. Legal/privacy requirements reviewed for actual audience before launch, publish active-store vs backup retention, opt-out and export policy; no physical erasure promise beyond verified expiry.

## 6. Authentication, application and infrastructure security

### 6.1 OIDC and session design

```mermaid
sequenceDiagram
    participant B as Browser
    participant W as Next public proxy
    participant A as FastAPI private
    participant I as Auth0
    participant D as PostgreSQL
    B->>W: GET /api/v1/auth/login?return_to=...
    W->>A: Fixed upstream, canonical origin
    A->>A: Create short-lived state, nonce, PKCE and safe return
    A-->>B: 302 to Auth0 authorization via W
    B->>I: Sign in / recovery
    I-->>B: HTTPS redirect to exact callback with code/state
    B->>W: GET /api/v1/auth/callback
    W->>A: Forward callback
    A->>I: Redeem code, PKCE, client auth
    I-->>A: ID token
    A->>A: Verify signature, issuer, audience, nonce, expiry and state
    A->>D: Lookup immutable issuer+subject / create user and session digest
    A-->>B: Set-Cookie dsa_session, 303 relative app path
    B->>W: GET /api/v1/me (session)
    W->>A: Forward session
    A->>D: Active session and identity lookup
    A-->>B: Private no-store profile + CSRF bootstrap (proposed header)
    B->>W: POST review with X-CSRF-Token and Idempotency-Key
    W->>A: Forward authenticated mutation
    A->>D: Tenant transaction with RLS and domain invariants
    A-->>B: Acknowledged result, no-store
```

Configure confidential Auth0 regular web application, authorization code + S256 PKCE, random state/nonce/verifier stored in short-lived encrypted/authenticated HttpOnly Secure SameSite=Lax transaction cookie (≤10 min) or server-side equivalent; bind to exact callback, consume once, clear on success/failure. Verify signature against pinned issuer discovery/JWKS with bounded key refresh, allowed algorithm, aud/azp, exp/iat and nonce, never trust arbitrary token URLs. Auth0 handles credential enrollment/recovery/email, require verified identity where appropriate, validate accessible recovery and MFA options; recommend owner/admin phishing-resistant MFA. Use internal immutable user ID, unique issuer+subject, never link by ambiguous email or coding handle; require verified dual reauth before linking, preserve data identity in provider migration. No browser provider tokens stored/persisted. Minimize user metadata and scopes openid/profile/email as needed, no unnecessary refresh tokens; authenticate deletion management client separately, rotate scoped secret. Provider logout is optional separate interaction; app logout always revokes locally first.

Cookie exact approved name `dsa_session`, host-only (no Domain), Path=/, Secure, HttpOnly, SameSite=Lax for callback/navigation, strong random 256-bit opaque token; store keyed digest or SHA-256 of high entropy value and CSRF digest; never raw tokens in DB/logs. Proposed session idle expiry 24 hours and absolute 7 days, recent auth ≤10 min for deletion, verify provider auth_time/forced prompt, bind session freshness with approved implementation storage/signing and review migration if needed. Refresh/rotation on login, privilege/link changes and CSRF compromise, revoke previous token; server checks expiry, revoked_at, active account on every request. Session deletion/login race uses account lock and status; revoke local sessions immediately on logout, compromise/deletion and all restored DB sessions. Client clears memory queries, aborts authenticated requests, refresh/revalidate on back/visibility; cross-tab only generic signal. No bearer for ordinary API; deletion receipt route only uses approved opaque bearer, hash and expiration, no URL/storage/log.

CSRF bootstrap implementation proposal (compatible additive transport, contract review gate): authenticated `GET /api/v1/me` includes `X-CSRF-Token` response header, private no-store. Generate raw deterministic high-entropy per-session token via HMAC(session token with distinct CSRF key and version) or equivalent recoverable server-side issuance, store only digest in app_sessions; compare constant-time digest on mutation, invalidate with session/key rotation, multiple tabs share session token. Header obtainable via same-origin JS after authenticated request; server component may pass only token via per-request private bootstrap, no HTML shared cache. Contract currently lacks response bootstrap metadata; document additive header in OpenAPI and generated client via approved implementation review before release. Memory only. Require `Origin` exact canonical configured HTTPS origin for every cookie-authenticated state-changing browser request and `X-CSRF-Token`, deny missing/invalid (careful framework Origin behavior tested); keep callback state/nonce protection separately. CORS disabled for cross-origin learner traffic, no wildcard credential CORS. Reject spoofed forwarded host/scheme; only known internal proxy can supply canonical forwarding. Return approved error types and 401/403/404 semantics. Session secrets and OIDC codes never log query strings.

### 6.2 Security control inventory

| Surface | Control and verification |
|---|---|
| Provider account access | Passkeys/MFA, separate workspace/environment, protected actions, minimum admin seats, emergency recovery codes in password manager, audit login/role changes |
| Service secrets | Per-service runtime environment variables or mounted secret files; never NEXT_PUBLIC, Git, Docker layers, CI artifacts, logs or chat; no shared master DSN; sprint/monthly rotation review and immediate incident rotation |
| Access/credential rotation | Create second credential, deploy consumers, verify old/new overlap and revoke old; session/CSRF key rotation planned global logout if required; rotate provider client and backup keys carefully preserve old backup decrypt |
| Network | API private, DB public disabled, only approved external HTTPS endpoints DNS/TLS; provider firewall/WAF and app canonical host; no remote shell exposed; verify cross-env denial and origin bypass |
| API rate limits | Edge coarse IP challenge/rate controls where plan supports, app auth/path limits by verified user + IP, shared DB-backed quotas for refresh/import/delete/export and provider coordination. Initial proposed general 120 req/min/user, stricter login 10/min/IP, mutation burst 20/min/user, import/export quotas per contract and measured UX; allow bounded polling per PI (2–5 s). No indiscriminate blocking of 50 concurrent users behind one NAT. Return 429 Retry-After, redacted metrics; tune test, prevent rate-limiter DB DoS. IP derived trusted proxy only; retention minimal |
| Abuse / DDoS | Cloudflare free network protection/available WAF rules, challenge suspicious public traffic, body size/time/concurrency limits and circuit breakers; test direct provider alias. Advanced rate/WAF/log controls may require plan upgrade; budget on actual abuse |
| CSP and headers | Start report-only in staging, enforce `default-src 'self'; script-src 'self' 'nonce-<per-request>'; style-src 'self' 'nonce-<per-request>'; connect-src 'self'; img-src 'self' data:; font-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self' <auth-origin>` (adapt exact Next runtime/nonces/styles and approved origins); Auth0 redirects top-level, no third-party script by default. HSTS max-age after domain validation, nosniff, strict-origin-when-cross-origin or no-referrer on auth/files, Permissions-Policy disable unused camera/mic/location; COOP as compatible with redirects; no dangerous HTML, escape code and sanitize markdown if added |
| Supply chain | Lock npm/pip versions and base image digest, npm audit/OSV/pip-audit + Trivy image/config/SBOM, GitHub dependency alerts/secret scan or gitleaks, pin actions immutable commit SHAs, no privileged PR secrets, non-root final container, read-only root where provider supports, no privileged sockets/host mounts; gate known exploitable critical/high issues with documented exception/expiry |
| Data handling | Data classification public canonical metadata vs private learning facts/code/notes/records vs secrets; no execution of user code or arbitrary fetch, safe rendering, row ownership, encrypted transport/storage/backups, bounded files, minimal support access. Source adapter fixed official endpoints, narrow scopes, never browser sessions/tokens. No unauthorized scrape or export of provider secrets |
| Privacy/telemetry | No code, notes, auth/session/CSRF/receipt tokens, raw handles, email, path identifiers, full URL/query, payloads, SQL bind values or assessment answer content in telemetry. Disable replay/screenshots and auto PII/attachment collection, redact before sink, allowlist event fields and sanitized routes. Optional beta metrics consent at collection/query, opt-out purges attributable derived samples; separate Phase 3 consent/revocation/purge. Document retention, region/subprocessors, export and deletion; review actual jurisdiction obligations before launch |
| Audit | Append security events for sign-in outcome, session revoke, failed auth/CSRF, authorization denial, privileged access, role/secret changes, deploy manifest, export/delete request, backup/restore and ledger replay. Log safe request ID and coarse category, restricted access, short retention; append-only where feasible, provider activity export where plan supports. Audit generated snapshots/versioned domain events remain governed by baseline |

Run security reviews quarterly and after major change, monthly dependency patches, emergency fix for exploited flaw. Threat scenarios: IDOR and pooled context leak, forged OIDC/CSRF/origin/cache leak, stale lease, upload injection, SSRF, credential leak, resource exhaustion, compromised developer token, regional data loss and deleted-account resurrection; tests must demonstrate prevention/detection and runbook. External provider credential is encrypted/isolated and least scope; MVP Codeforces public API uses no learner credential; if provider credentials introduced, enforce access capability and encrypted reference rather than raw persistent logs. Disable integration independently without deleting existing record history.

## 7. Development, environment isolation and reproducibility

Local uses same PostgreSQL major and two frontend/backend containers with developer hot reload optional, worker and periodic discovery command, synthetic users/profiles/facts (including 500k row performance generator), deterministic FSRS config and stub Auth0/provider responses in test. Real OIDC separate dev tenant and redirect/localhost; secure cookie on local HTTPS via dev certificate or explicitly local-only non-Secure mode disabled in staging/prod. Never seed production, never copy real user DB into normal dev/stage. Use isolated disposable DB for migrations/tenant tests, fixed synthetic fixtures, generated API types and mock failure conditions. Tests exercise real PostgreSQL for RLS, locks, transaction and lease.

| Environment | Isolation / release | Resources |
|---|---|---|
| Local | .env.local ignored; synthetic fixtures; no prod secrets | Compose PostgreSQL 17, web/API/worker/cron command; local object-store emulator or test S3 |
| CI | Ephemeral PostgreSQL service, local fake providers, no prod deploy or secrets on PR | Fresh migration chain + previous-version fixtures, contract, unit/integration/E2E |
| Staging | Dedicated Render workspace/network or Pro isolated env; separate DNS, DB, Auth0 tenant, bucket and monitoring | Smaller paid services (same ports, health and schema); scale to beta-equivalent for benchmark/restore drill; provider sync stub or explicitly permitted test accounts |
| Production | Separate workspace, private API/DB; least privilege, real data only after all gates | Balanced paid resources, production tenancy, independent backups/ledger |
| Recovery | Isolated temporary workspace/project/network; deny public exposure, workers/scheduler off initially | Restored data restricted to incident owner, scrub ledger, validate before cutover, terminate after retention |

Developer access via MFA-protected platform console, scoped CI and SSH/shell only as provider authorizes; audit sessions; no broad permanent inbound firewall exception. Use password manager for emergency access, rotate/disable expired scoped credentials, restrict production deploy to operator. IaC Blueprint versioned per environment, automatic prod synchronization disabled, proposed changes reviewed and actual config reconciled; external S3/Auth0/DNS provision via versioned scripts/checklists with drift checks (Terraform/OpenTofu later when multiple resources need declarative ownership). IaC state/plan secrets never committed; remote encrypted locked state if adopted. Provider workspace/region/compute version/backup parameters checked before deploy. Application settings validate at startup with Pydantic Settings/typed TS env; canonical origins exact, required secrets presence and no placeholders, numeric bounds, env-specific DB/issuer/bucket, immutable build/schema compatibility, fail closed when production insecure config. Separate `NEXT_PUBLIC_APP_ORIGIN` only public metadata; internal upstream and tokens server-only.

### 7.1 Configuration and secret inventory

Names below are representative deployment contracts, existing migration `DSA_DATABASE_URL` preserved for runner. Use scoped secret injection and environment-specific values; no credential samples beyond placeholders.

| Setting | Consumers | Classification / requirement |
|---|---|---|
| APP_ENV, APP_ORIGIN, API_INTERNAL_ORIGIN, PORT, BUILD_SHA, EXPECTED_SCHEMA_RANGE | web/API/worker as appropriate | env name, canonical public origin, fixed private service hostname, version and port; nonsecret, validate |
| API_GATEWAY_SECRET, INTERNAL_CA_PEM, API_TLS_CERT/KEY | web/API; private CA distribution | secret auth and TLS private key; trusted CA public config, separate environment |
| DSA_API_DATABASE_URL, DSA_IDENTITY_DATABASE_URL, DSA_RECEIPT_DATABASE_URL | API authorized handlers | secret separate SQLAlchemy URLs and group grants |
| DSA_WORKER_DATABASE_URL, DSA_DISPATCH_DATABASE_URL, DSA_DELETION_DATABASE_URL | worker/cron restricted handlers | secret unique login per role; discovery has tenant enqueue credential, no broad dispatch grants |
| DSA_DATABASE_URL, DSA_ADMIN_DSN | migration/provisioning only | restricted runner, role creation credential never runtime |
| BACKUP_DATABASE_URL, BACKUP_KMS_KEY_ID, BACKUP_ENCRYPTION_KEY_REF | backup/restore | restricted full export path, KMS permission scope; key IDs nonsecret |
| AUTH0_ISSUER, AUTH0_CLIENT_ID, AUTH0_CLIENT_SECRET, AUTH0_CALLBACK_URL, AUTH0_LOGOUT_URL | API identity | issuer/client ID/URL config; secret only server; exact environment tenant |
| AUTH0_MANAGEMENT_CLIENT_ID/SECRET, AUTH0_MGMT_AUDIENCE | deletion isolated handler | minimal scope; separate management application, rotate/revoke |
| SESSION_DIGEST_KEY, CSRF_KEY, OIDC_TRANSACTION_KEY, DELETION_LEDGER_HMAC_KEY | specific API/deletion | distinct versioned secrets, rotate and recover ledger key |
| SESSION_IDLE_SECONDS, SESSION_MAX_SECONDS, RECENT_AUTH_SECONDS | API | proposed bounds per §6 and approved implementation review |
| AWS_REGION, ARTIFACT_BUCKET, BACKUP_BUCKET, LEDGER_BUCKET, STORAGE_ENDPOINT | worker/API/backup/deletion appropriate | private regional config; environment allowlist and TLS |
| AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY or short-lived credentials | separate storage identities per service | secret scoped IAM prefix and operation, no root keys; rotate, prefer federation when provider supports |
| FSRS_ENGINE_VERSION, FSRS_POLICY_VERSION, JOB_LEASE_SECONDS, JOB_HEARTBEAT_SECONDS, WORKER_CONCURRENCY, DISCOVERY_INTERVAL | backend/worker | pinned config; FSRS state/config authoritative DB not env override; 120/30 and bounds |
| PROVIDER_BASE_URL, SOURCE_CAPABILITY_FLAGS, GLOBAL_PROVIDER_RATE_POLICY, CONNECT_TIMEOUT, READ_TIMEOUT | worker/cron | official allowlist, shared persistent rate control, do not embed arbitrary user URLs |
| OTEL_EXPORTER_OTLP_ENDPOINT / OTEL headers, SENTRY_DSN | services | sink endpoints, credentials secret; browser DSN only if authorized client ingestion, quotas/redaction |
| APP_FEATURE_FLAGS, RELEASE_ENV, LOG_LEVEL | services | MVP release default flags, no phase activation without reviewed migration/contract |
| GHCR_PULL_TOKEN, RENDER_DEPLOY_TOKEN/HOOK, RENDER_SERVICE_IDS | controlled deploy owner/runner | read-only registry pull, scoped stage/prod deploy, no secrets PR; revoke on incident |

### 7.2 Repository structure and representative local configuration

Existing approved design artifacts and migrations remain authoritative. Project implementation structure proposed:

```text
frontend/                  # Next.js, generated OpenAPI client, PWA, Dockerfile
backend/                   # FastAPI app, worker, scheduler, pyproject/lock
  migrations/              # existing Alembic revisions and smoke tests
  Dockerfile
api/openapi.json            # existing approved contract
infra/
  render/staging.yaml
  render/production.yaml
  external/                # IAM, buckets, Auth0, DNS provision and drift checklist
  scripts/                 # migrate, deploy, backup, restore, smoke, load
.github/workflows/ci.yml
.github/workflows/promote.yml
compose.yaml
.env.example                # names/nonsecret placeholders only
DEPLOYMENT_INFRASTRUCTURE.md
```

Illustrative Dockerfiles use supported major versions (exact base image digests and locked dependency files selected in implementation). They are embedded design templates, prospective paths/commands are not yet present. Install dependency-lock with hashes, include migration prerequisites, no secret build arguments, scan final images, generate SBOM. Use same backend image with command override.

```dockerfile
# frontend/Dockerfile (Next configured output: standalone)
FROM node:24-bookworm-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:24-bookworm-slim AS runtime
WORKDIR /app
ENV NODE_ENV=production PORT=10000 HOSTNAME=0.0.0.0
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
COPY --from=build --chown=node:node /app/public ./public
USER node
EXPOSE 10000
CMD ["node","server.js"]
```

```dockerfile
# backend/Dockerfile (build context backend/)
FROM python:3.13-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN groupadd --system dsa && useradd --system --gid dsa --home /srv dsa
COPY requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY --chown=dsa:dsa . ./backend
USER dsa
EXPOSE 10000
CMD ["python","-m","uvicorn","backend.app.main:app","--host","0.0.0.0","--port","10000"]
# Worker override: python -m backend.app.worker
# Discovery: python -m backend.app.scheduler discover
# Migrate (repo root /srv): python -m alembic -c backend/alembic.ini upgrade head
```

Node/Python major choices are representative and subject to supported framework/Py-FSRS compatibility; build with pinned supported patch/digest. TLS API startup uses provider-specific validated cert configuration (Uvicorn ssl-certfile/keyfile) and fixed private URL when enabled. Use .dockerignore for .git, .env*, caches, tests/fixtures with secrets, exports and local data.

```yaml
# compose.yaml (local only; bootstrap SQL login grants with explicit local script)
services:
  db:
    image: postgres:17
    environment:
      POSTGRES_DB: dsa
      POSTGRES_USER: local_schema_admin
      POSTGRES_PASSWORD: local_only_change_me
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports: ["127.0.0.1:5433:5432"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U local_schema_admin -d dsa"]
      interval: 5s
      timeout: 3s
      retries: 12
  migrate:
    build: ./backend
    env_file: .env.local.migrate
    command: ["python","-m","alembic","-c","backend/alembic.ini","upgrade","head"]
    depends_on:
      db: {condition: service_healthy}
  api:
    build: ./backend
    env_file: .env.local.api
    depends_on:
      migrate: {condition: service_completed_successfully}
    expose: ["10000"]
  worker:
    build: ./backend
    env_file: .env.local.worker
    command: ["python","-m","backend.app.worker"]
    depends_on:
      migrate: {condition: service_completed_successfully}
  discovery:
    build: ./backend
    profiles: ["scheduler"]
    env_file: .env.local.discovery
    command: ["python","-m","backend.app.scheduler","loop"]
    depends_on:
      migrate: {condition: service_completed_successfully}
  web:
    build: ./frontend
    environment:
      APP_ENV: local
      API_INTERNAL_ORIGIN: http://api:10000
      APP_ORIGIN: http://localhost:3000
    env_file: .env.local.web
    ports: ["127.0.0.1:3000:10000"]
    depends_on: [api]
volumes:
  pgdata:
```

Before running migrate on a fresh local DB, start db and execute role SQL plus local dedicated logins using `psql` and scoped bootstrap script; then `docker compose up --build` with local env files (for local migration DSN use owner, for app use individual group roles). A developer local password literal is only for disposable loopback DB; production must fail if placeholder. Local storage use isolated emulator/test bucket; production egress/proxy TLS settings validated in staging.

### 7.3 Representative Render Blueprint

Use explicit Image URLs/digests and external token integration. Illustrative syntax references current Blueprint fields; validate actual IDs, private service TLS, cron fields, database IP restrictions, registry credentials and project features through plan/API before provisioning. Digest updates bundled into approved release manifest. Production auto-sync/deploy disabled in provider controls. Do not inject provider default DB connectionString to runtime logins; use individually created URLs.

```yaml
services:
  - type: web
    name: dsa-prod-web
    runtime: image
    region: singapore
    plan: 0.5c-512mb
    image:
      url: ghcr.io/owner/dsa-web@sha256:<web-image-digest>
      creds: ghcr-read
    healthCheckPath: /health/ready
    maxShutdownDelaySeconds: 90
    envVars:
      - key: APP_ENV
        value: production
      - key: APP_ORIGIN
        value: https://app.example.com
      - key: API_INTERNAL_ORIGIN
        sync: false
      - key: API_GATEWAY_SECRET
        sync: false
  - type: pserv
    name: dsa-prod-api
    runtime: image
    region: singapore
    plan: 1c-2g
    image:
      url: ghcr.io/owner/dsa-backend@sha256:<backend-image-digest>
      creds: ghcr-read
    maxShutdownDelaySeconds: 90
    envVars:
      - key: DSA_API_DATABASE_URL
        sync: false
      - key: DSA_IDENTITY_DATABASE_URL
        sync: false
      - key: API_GATEWAY_SECRET
        sync: false
  - type: worker
    name: dsa-prod-worker
    runtime: image
    region: singapore
    plan: 0.5c-512mb
    image:
      url: ghcr.io/owner/dsa-backend@sha256:<backend-image-digest>
      creds: ghcr-read
    dockerCommand: python -m backend.app.worker
    maxShutdownDelaySeconds: 90
    envVars:
      - key: DSA_WORKER_DATABASE_URL
        sync: false
      - key: DSA_DISPATCH_DATABASE_URL
        sync: false
  - type: cron
    name: dsa-prod-discovery
    runtime: image
    region: singapore
    plan: 0.5c-512mb
    schedule: "* * * * *"
    image:
      url: ghcr.io/owner/dsa-backend@sha256:<backend-image-digest>
      creds: ghcr-read
    dockerCommand: python -m backend.app.scheduler discover
    envVars:
      - key: DSA_DISPATCH_DATABASE_URL
        sync: false
      - key: DSA_WORKER_DATABASE_URL
        sync: false
  - type: cron
    name: dsa-prod-backup
    runtime: image
    region: singapore
    plan: 0.5c-512mb
    schedule: "*/30 * * * *"
    image:
      url: ghcr.io/owner/dsa-ops@sha256:<ops-image-digest>
      creds: ghcr-read
    dockerCommand: python -m backend.ops.backup
    envVars:
      - key: BACKUP_DATABASE_URL
        sync: false
      - key: BACKUP_BUCKET
        sync: false
      - key: BACKUP_ENCRYPTION_KEY_REF
        sync: false
      - key: AWS_ACCESS_KEY_ID
        sync: false
      - key: AWS_SECRET_ACCESS_KEY
        sync: false
databases:
  - name: dsa-prod-db
    region: singapore
    plan: 1c-2g
    postgresMajorVersion: "17"
    diskSizeGB: 20
    storageAutoscalingEnabled: false
    ipAllowList: []
```

Additional scoped backup/maintenance cron and migration one-off service configured via separate reviewed Blueprint block/approved job pattern. Backup cron uses dedicated backend/ops image including PostgreSQL client and S3 SDK, schedule `*/30 * * * *`, separate credentials and independent copy target. Maintenance daily sweep and frequent lease recovery supplement worker reclamation; no new unapproved domain jobs. All inventory settings in §7.1 required by appropriate consumer and checked at startup. Stage uses cloned template with dedicated workspace, hostnames, synthetic database and separate secret references; never copy production credentials. External provisioning checklist: create IAM roles/users/policies, S3 buckets with Block Public Access, encrypted backup/ledger and lifecycle; configure Auth0 OIDC application and exact redirects/management client; DNS/TLS and path allowlist; telemetry projects/sinks and alerts; configure GHCR pull credentials and release controls; verify drift after each release. No cloud bill incurred by this document.

## 8. CI/CD and release management

```mermaid
sequenceDiagram
    participant D as Developer
    participant G as GitHub Actions
    participant R as GHCR
    participant S as Staging
    participant P as Production
    D->>G: PR / protected main commit
    G->>G: Lint, types, unit, contract, DB and security tests
    G->>R: Build/scan/publish immutable SHA images on trusted main
    G->>S: Deploy candidate migrations and images
    S-->>G: Smoke, E2E, integrity, security and performance results
    G-->>D: Release manifest with digests and schema compatibility
    D->>P: Explicit production approval / manual promotion
    P->>P: Verify backup, migrate with exclusive lock
    P->>P: Roll API, worker/cron, then Next ingress
    P-->>D: Health, smoke and observation
    alt regressions
      D->>P: Restore compatible prior images / forward repair
    end
```

PR pipeline unprivileged: checkout pinned SHA actions, dependency install lock, frontend TypeScript strict `tsc --noEmit`, lint, unit/UI/accessibility tests, Next production build; backend ruff, formatting check/mypy or pyright, pytest unit/property and integration, static analysis, real Postgres 17 migration fresh/prior schema, repeat upgrade, RLS role smoke, OpenAPI 3.1 schema validation and route/operation comparison to approved file, generate TypeScript client and fail diff, check breaking changes (oasdiff or equivalent). API implementation generated contract must match authoritative baseline except explicitly reviewed additive headers/extensions. Validate auth/CSRF, review idempotency/stale conflict, note reveal acknowledgment, provider normalization/manual/bulk, worker crash/lease recovery, deletion and PWA cache tests. Security scan npm/pip, gitleaks, IaC, image Trivy/SBOM; block critical unresolved findings, review high with owner/time-bound exception. Pin actions to immutable reviewed SHAs and minimize permissions. CI artifacts only synthetic/redacted, short retention.

Main trusted pipeline builds web and backend images once, tag git SHA and release version, store digest, provenance/SBOM, schema version, migration and test report. Use private GHCR with read-only pull token in Render; no `latest` or mutable tag promotion. Restrict registry push to trusted main Actions job using GITHUB_TOKEN packages:write, deploy pull separate. Retain at least last 5 compatible release digests + current stage/prod and recovery manifests for 30 days or longest backup, protect from GC. Use deterministic lockfiles and base image digest updates via PR. Platform repo auto-deploy off to avoid bypassing approval. Staging auto-promotes on successful main build, migration first, real same-origin smoke, synthetic OIDC and fixtures, no real provider calls unless authorized. On failure stop and retain prior release.

Production manual approval required by user-approved decision INF-16. For solo private repo, GitHub Free/Pro plan nuances mean required-reviewer gate may not be available (GitHub docs specify limitations); use separate owner-operated Render manual deployment or workflow_dispatch from protected main with signed/verified manifest, production credential accessible only to manual operator or protected environment where supported. No automated production token in PR/staging CI. On supported plan enforce environment reviewers and branch protection; if same person sole owner, explicitly recorded operator signoff is the manual gate. Never claim automated independent reviewer.

```yaml
# .github/workflows/ci.yml — illustrative, replace action placeholders with reviewed SHAs
name: verify-and-stage
"on":
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  checks:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:17
        env:
          POSTGRES_USER: ci_admin
          POSTGRES_PASSWORD: ci_synthetic
          POSTGRES_DB: dsa_test
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U ci_admin -d dsa_test"
          --health-interval 5s --health-timeout 3s --health-retries 10
    steps:
      - uses: actions/checkout@<reviewed-commit-sha>
      - uses: actions/setup-node@<reviewed-commit-sha>
        with:
          node-version: "24"
      - uses: actions/setup-python@<reviewed-commit-sha>
        with:
          python-version: "3.13"
      - run: |
          npm ci --prefix frontend
          npm run typecheck --prefix frontend
          npm run lint --prefix frontend
          npm test --prefix frontend
          npm run build --prefix frontend
      - run: |
          python -m pip install --require-hashes -r backend/requirements.lock
          python -m ruff check backend
          python -m pytest backend/tests
          infra/scripts/test-migrations-and-contract.sh
          infra/scripts/security-checks.sh
        env:
          DSA_TEST_ADMIN_DSN: postgresql://ci_admin:ci_synthetic@localhost:5432/dsa_test
  publish:
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    needs: checks
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    outputs:
      manifest: ${{ steps.publish.outputs.manifest }}
    steps:
      - uses: actions/checkout@<reviewed-commit-sha>
      - id: publish
        run: infra/scripts/build-scan-publish.sh
        env:
          REGISTRY_TOKEN: ${{ secrets.GITHUB_TOKEN }}
  stage:
    needs: publish
    runs-on: ubuntu-latest
    concurrency: {group: dsa-staging, cancel-in-progress: false}
    steps:
      - uses: actions/checkout@<reviewed-commit-sha>
      - run: infra/scripts/deploy-and-smoke.sh staging
        env:
          RELEASE_MANIFEST: ${{ needs.publish.outputs.manifest }}
          STAGING_DEPLOY_TOKEN: ${{ secrets.STAGING_DEPLOY_TOKEN }}
```

```yaml
# .github/workflows/promote.yml — when protected production environment supported
name: promote-production
"on":
  workflow_dispatch:
    inputs:
      manifest_id:
        required: true
        type: string
permissions:
  contents: read
jobs:
  promote:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: production
    concurrency: {group: dsa-production, cancel-in-progress: false}
    steps:
      - uses: actions/checkout@<reviewed-commit-sha>
      - run: infra/scripts/verify-staged-manifest.sh
        env:
          MANIFEST_ID: ${{ inputs.manifest_id }}
      - run: infra/scripts/deploy-and-smoke.sh production
        env:
          MANIFEST_ID: ${{ inputs.manifest_id }}
          PRODUCTION_DEPLOY_TOKEN: ${{ secrets.PRODUCTION_DEPLOY_TOKEN }}
```

These templates deliberately reference prospective scripts and pinned-action placeholders; implementation writes and validates scripts, secure manifest storage/signing, registry permissions, deploy APIs/polling and local tests. CI migration script provisions NOLOGIN groups and dedicated test users, runs Alembic 001–005 and smoke, generates OpenAPI client, detects incompatible changes. Publish script produces manifest by digest, scans before registry update. Deploy script rejects unapproved digests/unverified stage, confirms backups, obtains exclusive release/migration lock, calls scoped Render deploy/one-off job, polls successful readiness, then rolls worker/discovery and web, captures release event and rollback target. For Hobby private repo without protected environment, production script is run manually from approved operator environment with credential stored externally, equivalent manifest checks. No secrets written to manifest or interpolated untrusted workflow inputs into shell.

### 8.1 Deployment and PWA rollout

```mermaid
sequenceDiagram
    participant O as Release operator
    participant M as Migration runner
    participant P as Managed database
    participant A as Private API
    participant W as Worker and discovery
    participant N as Next web
    O->>O: Verify staged manifest, backup and compatibility
    O->>M: Run approved digest with scoped schema credential
    M->>P: Exclusive lock, Alembic upgrade and revision check
    P-->>M: Committed compatible schema
    M-->>O: Migration success
    O->>A: Roll compatible API digest
    A-->>O: Readiness and same-origin smoke
    O->>W: Drain old process, promote worker / cron
    W-->>O: Heartbeat, queue and lease checks
    O->>N: Roll web digest
    N-->>O: Public assets and protected no-store smoke
    O->>O: Observe SLO and record outcome
```

Rolling stateless deploys minimize downtime, provider health-check behavior tested (private service TCP). Keep old/new API and worker protocol/schema compatible through deployment. Pause scheduler briefly only if required, let running jobs finish bounded work or lease recovery; no job deletion. Promote API before web if backward compatible; preserve old endpoint response contracts, stable asset availability and worker payload. For Next rolling deployment, assets hashed and immutable; retain old public assets through active client version window or serve compatible previous asset paths from CDN/public release assets only, test stale chunks; update worker script revalidate/no-cache, prompt reload when idle and no pending mutation/draft, defer activation and preserve same idempotency key for uncertain request. No background private mutation queue, no IndexedDB/localStorage private learning data. Network-first navigation; offline fallback public shell only; SW cache allowlist hashed CSS/JS/fonts/icons and public offline page, bypass every API/auth/RSC/protected navigation/error/download/mutation, purge obsolete version cache on safe activation and sign-out. Two-account, logout, offline, stale-client and rollback tests. Cache invalidation: purge explicit public asset paths if required, never cache protected API; release version in manifest and client compatibility window. Feature flags server-side environment/release classification; phase flags off until additive schema/API and gates approved. Flags default fail closed, audited changes; kill switch integration/sync/AI, never disable security or FSRS correctness. Canary/blue-green future: extra replicas/traffic splitting plus schema compatibility, shadow read benchmarks and allowlisted cohort; compare errors/p95 before expansion 5→25→100%, abort on error/latency or integrity thresholds. Render native rollback previous image capability/redeploy digest verified in stage; blue-green may require second service and routing setup, justify by error budget.

## 9. Observability, SLOs and alerts

Instrument FastAPI/SQLAlchemy, worker/cron and Next server/client with OpenTelemetry trace context over fixed trusted proxy, request/job correlation random IDs, structured JSON logs (timestamp UTC, service/env, build, severity, route template/method, safe status/code, duration, trace ID and opaque job correlation). Never use high-cardinality user/handle/job IDs as metric labels; omit private IDs/paths from sink where possible. Redact at source before stdout and OTel/Sentry; drop auth query/body, SQL parameters, cookies, notes, code, receipt, assessment and user-controlled error strings. Sentry SDK beforeSend remove PII and disable replay, uploaded source maps private with scoped token, test sample sanitization. Grafana via HTTPS OTLP exporter bounded timeout/buffer, 5–10% trace sampling (retain errors/slow where affordable without exposing content), metrics aggregated histogram/counters; log provider retention/quotas inspect, avoid duplicate billing. Dedicated uptime check from target region plus secondary probe, use public health and a synthetic account isolation with approved read-only auth/ordinary route and periodic safe synthetic grade fixture in staging, no real user actions in prod probes. Monitor Core Web Vitals p75 LCP ≤2.5s, INP ≤200ms, CLS ≤0.1 representative devices as engineering targets, browser errors, navigation time, failed SW/chunk updates, privacy-safe route labels. No analytics script by default; optional usage metrics consent.

| Signal / dashboard | Initial trigger and response |
|---|---|
| Availability (edge + application synthetic) | 2 consecutive 1-min failures across probes or sustained 5xx >2%/5min page developer; triage ingress/API/DB |
| Ordinary dashboard/revision API | p95 ≥500 ms 10 min, min 100 samples; 5xx >1% 10 min; inspect trace/query/CPU; per route template and workload; no mixing uploads |
| Throughput/CPU/RAM | sustained CPU >70% 15 min, memory >75% or OOM, event loop/thread queue pressure; tune then scale |
| Database | connections >70% usable, pool wait >50 ms p95, storage >65%, replication lag (if used), lock wait >1 s or deadlock trend, autovacuum/IO/query latency; inspect pg_stat_activity/pg_stat_statements safely |
| Worker | heartbeat >2 min, queue oldest eligible interactive >2 min, periodic due >10 min p95, expired leases or retry/failed trend; cap provider and scale by measured slots |
| Discovery and recovery | scheduler last success >3 min, backup verified snapshot age >45 min warning/>60 min critical, failed checksum/restore drill, deletion ledger pending overdue; page |
| Integrations | requests, permit wait, quota deferral, head freshness p50/p95 and >30/60 min, eligible success <95% trailing 24h with denominator; partial/retry/terminal outcomes and stale profiles, no raw handles |
| FSRS/retention correctness | duplicate grade for same session/base version, invalid state/config/interval or lost due occurrence/plan link, schedule exception, rollback and replay mismatch: any confirmed integrity violation P0 stop unsafe write path; monitor stale conflict separately as normal concurrency |
| Auth/security | 401/403/CSRF anomaly rate, origin/host violation, failed OIDC, login spikes, export/delete anomalies, admin/role/secret/config change, suspected tenant/cache leak P0; redact and audit |
| User experience | web error rate >1%, p75 vitals breached sustained by device group, failed asset/SW route, failed a11y smoke; rollback web if regression |
| Cost/quota | 50/80/100% monthly budget, unexpected egress/telemetry growth, storage or free-tier usage >80%; alert and restrict optional workload |

SLI availability monthly = successful eligible service minutes / measured minutes, synthetic end-to-end ability to reach and use interactive service; include unplanned outage and maintenance that prevents core learner workflow, document sample intervals and coverage. Corroborate valid ordinary request success ratio excluding expected user 4xx (not capacity 429), timeouts and 5xx failure. 30-day 99.5% error budget = 216 min (3h36m); 31-day 223.2 min. RTO 4h can consume/exceed monthly availability budget, track independently. Use burn-rate example page if trajectory >14.4x budget over short window and >6x sustained over longer window (adapt low traffic synthetic counts); freeze risky releases when ≥50% consumed early or exhausted, prioritize reliability. Latency p95 computed at API ingress with histogram across ordinary dashboard, due/revision GET/grade (exclude upload/export and provider I/O; disclose classes), compare individual routes and end-to-end browser separately. Load plateau acceptance p95 <500 ms, monitor rolling 5/15-minute and monthly trends, report low sample as insufficient. Sync success eligible jobs = planned eligible automatic scoped jobs with outcome succeeded / eligible attempts due for evaluation, document count, exclusions user cancellation/ineligible and outstanding deferrals; include retry/partial/failed/outstanding coverage as PI requires, avoid cohort survivor bias; target ≥95% and report 30-minute freshness separately. No claims of exhaustive source history. FSRS operational integrity uses immutable history and scheduler config/version, review event unique keys and occurrence closure, never changes retention logic or conflates model success with independent recall; beta product metrics consent and approved denominators only. RPO/RTO test report timestamp evidence, not a provider guarantee.

Dashboard groups service overview (traffic/error/latency/saturation and deploy annotations), database (size/locks/pool/IO), queue/provider (depth/status, eligible age, freshness, attempts), security and recovery (backup/ledger/restore, auth anomalies) plus frontend CWV. Alert by provider email and Grafana/Sentry to developer email/phone notification where configured; P0 immediate independent channel, P1 within 30 min during beta support coverage, acknowledge and record incident status, test channel weekly. No 24/7 staffing guarantee for individual developer; publish beta support coverage and incident contact, arrange trusted backup operator with scoped access as adoption grows. Aggregate alert silence only with recorded maintenance and expiry. Free tier telemetry drop risks addressed via quotas/alerts and fallback provider metrics/uptime. Track operational logs ~14 days on free Grafana, detailed job diagnostics 30 days DB per policy, sanitized security audit retention proposed 90 days via small restricted archive if provider retention insufficient, verify policy/limits.

## 10. Scalability, availability and failure isolation

### 10.1 Benchmark and capacity plan

Synthetic dataset includes 1,000 users, 500k root rows plus representative source facts/submissions/reviews/schedules/plans/jobs/history and heavy notebook size distribution; 200 DAU, 50 concurrent interactive sessions, 6,000 review/day, 48k nominal sync/day upper envelope, imports/exports/deletion overlap. 6k/86,400 = 0.069 reviews/s average but burst at evening/timezone changes; assume 50 interactive clients 1–2 ordinary requests/s think-time peak = 50–100 rps stress estimate, plus polling 10–25 rps for 50 active jobs at 2–5 sec. Ramp 10→25→50→75/100 concurrent, measure 30-minute plateau 50 concurrent and 2h soak, spike/rolling deploy, large imports and due queues mixed. Use k6/Locust with synthetic credentials and CSRF/idempotency, no real provider traffic for load; stub provider latency, pagination, 429/timeout, crash and duplicate delivery, separately permitted provider quota integration. Report p50/p95/p99, error/timeout, saturation/wait, row locks/deadlocks, queue age, throughput, bytes/user, pg query plans and restore durations. Test worst large library, concurrent import/review/plan, grade replay, data integrity assertions, PWA and accessibility/slow mobile. Baseline no protected cache. Gate p95 target at approved load; require grade once, no stale fenced commit, no cross-tenant data, plan/review invariants and ≥95% eligible sync success in measured representative run. Validate production-like staging briefly sized as production, no extrapolation guarantee. Repeat major releases and monthly capacity review.

Sizing: 2 worker slots × effective 2-second job processing ≈1 job/s (86,400/day theoretical) excluding provider waits/network; at 10s/job ~0.2/s (17,280/day). Actual page counts, shared quota, IO and retries dominate. At 0.556 jobs/s average and 10s active time need ~5.56 slots plus headroom; actual eligible count and provider cap dictate. Measure active slot occupancy and freshness; scale worker memory/concurrency only under permitted rate, prioritize lease/fairness. Queue DB churn 48k/day can include multiple updates/attempt rows; archive eligible diagnostics carefully, monitor table/index growth and autovacuum, never purge referenced domain history.

| Trigger (sustained, verify cause) | Action |
|---|---|
| API p95 ≥500ms at beta load, CPU >70%/15min with DB healthy | Profile, optimize then 2 GB/4 GB size or second API replica; recalculate DB slots and private load balancing |
| Web memory >75%/OOM or SSR time | Tune output/assets, increase 512 MB to 2 GB; replicas if throughput |
| Eligible jobs age >10 min p95 or heartbeat/claim pressure, provider permits available | Optimize batch/IO, worker 2 GB then additional worker with shared throttle, isolate heavy jobs |
| Shared provider quota reached or freshness degraded | Reduce demand/jitter, coalesce, truthful stale flag; scale infrastructure only if local bottleneck |
| DB CPU/IO >70%/15min or query latency/locks | EXPLAIN and indexes/pooling/backfill off-peak; upgrade RAM/CPU; consider partitioning only after evidence |
| Connections >70%, pool p95 wait >50ms | Short transactions, cap/rebalance pools, transaction pooler with compatibility tests or larger DB |
| DB space >65% or 30-day forecast >80% | Resize storage, check bloat/WAL and lifecycle, alert budget |
| Error budget burn or DB outage recovery risk, ≥2 meaningful availability incidents/quarter | Enable HA (1 CPU eligible), test failover; consider 2 web/API instances and Pro workspace autoscaling |
| Read CPU/query mix dominates, lag-tolerant analytical reads | Add read replica, keep review/session/plan authoritative on primary |
| Queue SQL contention >20% DB CPU/IO or interactive p95 persists despite tune; repeated advanced routing need | Evaluate Redis/cache first, dedicated broker only with preserved job authority/outbox/idempotency/replay/cancellation and migration review |
| Repeated regional outage or RPO/RTO exercise failure | Require stronger independent backup or regional standby/provider; revalidate DPA/residency, network, costs |
| Phase 2 scoring projection backlog or Phase 3 inference exceeds core resource budget | Isolated worker pool with quotas and separate compute; add DB capacity/pgvector indexes after benchmark |
| Spend >80% planned with sustained growth | Forecast 30/90 days, approve resize/tier; cap optional AI/telemetry and test migration |

Caching: request-scoped SSR dedup and transient in-memory query cache per learner session, public hashed assets CDN, PostgreSQL indexes/text search and aggregate queries. Never share protected HTTP/API/RSC/cache. Future Redis only evidence of hot safe shared metadata, rate coordination or specialized queue need; per-user derived cache would require versioned tenant keys, TTL, invalidation on logout/update/delete and separate security review, authoritative transactional DB retained.

### 10.2 Degradation and single points of failure

| Dependency failure | Behavior / recovery |
|---|---|
| Next or ingress | provider restart/rolling deploy, monitor public route; static offline shell may work; no offline commits |
| FastAPI | UI shows retry and pending state, no locally invented schedule; preserve in-memory request key, recover server outcome. Private health and rollback |
| PostgreSQL | return 503 with Retry-After where known, no fake success; stop worker claims; reconnect bounded jitter, restore/failover per runbook |
| Auth0 | existing active app sessions continue while DB healthy and policy allows; new login/re-auth unavailable, show safe retry; no fallback authentication bypass |
| Codeforces | circuit-break/cooldown, last valid records/coverage remain, manual/bulk for all platforms, bounded retries/stale state |
| Worker/cron | interactive operations continue; queue durable; monitor age, reaper leases, restart/defer and preserve checkpoints |
| S3 artifacts | accepted operations report Pending/503 as appropriate, existing review/notes continue; retry/reconcile digest and expiry, deletion cannot finalize prematurely |
| Telemetry | core service continues; bounded buffers drop telemetry instead of blocking, provider status and independent uptime/email fallback |
| Region/DNS/registry | single active region and single instances are beta failure domains; independent registry/backup/DNS access, cold failover with tested RTO; default origin cannot bypass auth |
| Phase 2/3 optional projection/AI | stale flags and approved deterministic fallback, no grade/eligibility mutation, consent/epoch fencing and no fabricated evidence |

Same-region HA (paid DB 1 CPU+ supported per Render docs, standby billed equivalent, async replication with possible few seconds loss) mitigates node failure, excludes whole-region outage. Replica not HA standby and not authoritative primary. Single-region initially simplest; regional migration create parallel destination network/roles, use consistent dump/PITR or replication, pause writers at cutover, reconcile ledger and source checkpoint, smoke then DNS update. OCI images, OIDC adapter and S3 artifacts portable; use schema/migration and role manifest rather than proprietary service calls in domain code. Provider issuer change requires verified linking and no account loss, restore drills prove export portability. Extract services only for demonstrated independent scale/security/release bottleneck with reviewed transactional boundaries, outbox and contracts; avoid premature distributed infrastructure. Phase 2 projection/evidence ledgers and versioned snapshots stay PostgreSQL, worker processes may separate by resource; isolate assessment hidden answers and explicit evidence audit. Phase 3 pgvector extension on managed supported Postgres (verify extension/version/index and RLS), lexical fallback plus bounded vector search; index HNSW/IVFFlat only after ANN recall vs exact and tenant filtering benchmarks, no embedding private code without consent, store model/content/config versions and purge on revoke/delete across artifacts/index, fenced worker. Dedicated GPU host unnecessary for external API unless measured inference needs justify.

## 11. Cost model and operational planning

Prices checked 25 December 2026 in USD; no promo credit reliance. Render Hobby $0, Pro $25, services 0.5c-512mb $7, 1c-2g $25, 2c-4g $85, PostgreSQL 0.5c-1g $19, 1c-2g $40, 2c-4g $75, 2c-8g $100, storage $0.30/GB. Hobby includes 5 GB outbound, Pro 25 GB, excess $0.15/GB based on published pricing; verify chargeable transfer and build minutes. Cron minimum $1/service/month, 0.5c-512mb $0.00016/minute active (verify tier). Auth0 B2C free up to 25k MAU under limits; paid starts $35 for 500 MAU with higher tier quotes. Sentry Developer free quota 5k errors as published, Team $29; Grafana free retention/quotas. GitHub private Actions/registry usage subject to account plan; monitor and set budget (free minutes/storage verify). S3 region-specific pricing verify calculator; planning $0.025/GB-month Standard, $0.005/1k PUT, $0.0004/1k GET indicative, plus egress/retrieval/KMS as applicable; these rates are approximate, not quoted Singapore tariff. R2 alternative Standard $0.015/GB-month plus operations and free internet egress, not chosen. Domain $12–24/year estimate; DNS free baseline. Taxes, email/SMS, paid auth support, independent KMS and cloud transfer overages are variable.

| Balanced production item | Calculation | Monthly USD |
|---|---|---:|
| Render workspace | Hobby | 0 |
| Web | 1 × 7 | 7 |
| FastAPI private | 1 × 25 | 25 |
| Worker | 1 × 7 | 7 |
| DB compute | 1 × 40 | 40 |
| DB storage | 20 × 0.30 | 6 |
| Discovery + backup/maintenance cron | discovery ~30s/min ×43,200min ×0.00016=3.46 if worst 30s continuously; typical 5s/min 0.58 floored $1; backup e.g. 1,440 runs × 3 min ×0.00016=0.69 floored $1; maintenance floor where separate | 2–4 |
| Auth0 | free within quota | 0 |
| S3 artifact and independent recovery | sample 2 GB dump × (48 recent +29 daily) =154 GB ×0.025=$3.85; plus artifacts 10 GB ~$0.25, ingest copy retention, requests, transfer/KMS allowance for small early workload; actual compression/growth and backup egress can dominate | 3–12 |
| Observability & CI | free limits initially | 0 |
| Domain / bandwidth / miscellaneous | sample 40GB chargeable minus 5GB ×0.15=$5.25, domain ~$1.50, additional requests/registry/transfer reserve | 5–15 |
| **Production estimate** | **85 + (2–4) + (3–12) + (5–15)** | **95–116** |

The approved $94–115 estimate included $1–3 scheduled jobs; refined backup/maintenance floors add ~$1 at each end. Budget $130/month production remains the approved target (approx $14–35 headroom), conditional on measured independent backup size/dump duration/egress. Frequent independent snapshot export may materially raise egress: Render documents an exemption for service-initiated same-region Amazon S3 traffic, so the backup cron uploads internally read database snapshots to a Singapore S3 recovery-ingest bucket, and AWS copies to the approved independent region/account. Confirm exemption for actual Singapore routing and measure AWS inter-region transfer and replication charges. At 2 GB ×48×30=2,880 GB/month, example AWS cross-region transfer sensitivity at assumed $0.02–0.09/GB is $57.60–259.20/month plus requests/replication. If uploaded directly cross-region from Render at $0.15/GB, egress would be ~$431.25 after 5GB allowance, before normal traffic. A 0.1GB compressed dump ×1,440=144 GB yields $2.88–12.96 at the illustrative AWS rates, excluding other usage. This is a material cost feasibility gate: use validated efficient incremental/managed recovery path, deduplicated differential export or provider-supported replication where feasible; if full snapshots meet RPO but exceed budget, present revised budget/provider choice to owner before beta. No weakening RPO for budget. Beginning small datasets can use full dumps; size/load cost model revisited at measured thresholds. Recovery backup storage and transfer depend on measured compressed bytes * cadence, not solely database disk. KMS $/key and API, cross-region S3 replication and restore costs validate if used; temporary restoration instance fees excluded from steady-state and included in incident reserve.

| Configuration | Compute and recurring estimate |
|---|---|
| Local/dev | Local containers $0, free separate auth/dev tooling, existing machine; cloud free DB/sleeping web only for disposable demos |
| Lean invited pilot (100 users) | 3×$7 + $19 DB + 10GB*$0.30 + $2 cron=$45; $5–25 storage/domain/usage => $50–70; same security/recovery tests before real data; DB 1GB shared needs benchmark |
| Balanced public beta (1k) | $95–116 steady-state planning, $130 budget with independent backup feasibility gate |
| Staging | 3×$7 + $19 DB + 5GB*$0.30 + $1 cron=$42.50 continuous baseline; suspend unused test services/DB only if provider supports without data-loss risk; build synthetic on demand; $30–45 estimate plus usage |
| Enhanced HA | Balanced $95–116 + standby DB $46 + Pro $25 = $166–187; budget $165–195; extra application replica/egress separately |

Scaling cost scenarios use assumption DAU 20%, concurrency 5% of registered, 500 records/user and up to 6 reviews/registered/day (beta upper). They are planning ranges, not product capacity commitments; provider sync eligibility and source limits may change workload. Costs exclude developer labor and future AI.

| Registered | Workload extrapolation (DAU / concurrent / roots / reviews/day) | Illustrative fixed compute | Planning/month |
|---:|---|---|---:|
| 100 | 20 / 5 / 50k / 600 | lean $45 + usage | $50–70 |
| 1,000 | 200 / 50 / 500k / 6k | balanced $85 + usage | $95–130 |
| 10,000 | 2k / 500 / 5M / 60k | Pro $25 + web 2×$25 + API 2×$25 + worker 2×$25 + DB 2c-4g $75 + 100GB $30 = $280; HA +$105; variable traffic/backup/monitoring | $200–600 depending utilization/tier; illustrative $280 fixed, HA/backup may exceed range |
| 100,000 | 20k / 5k / 50M / 600k | Pro $25 + web 4×$25 + API 6×$85 + workers 4×$85 + DB 4c-16g $200 + 500GB $150 + HA $350 = $1,675, plus replicas/storage/egress/monitoring/auth | $1,500–5,000+ conditional on measured usage and required auth quote |

100k registered at 20%-80% MAU implies 20k–80k MAU, Auth0 above 25k requires paid quote; do not equate registered to MAU. Throughput, data retention and storage/replication estimates scale nonlinearly; update calculator based on actual growth, effective source quota, backup mechanism and telemetry volume. Billing alerts $65/$104/$130 at 50/80/100% prod budget, separate staging cap and monthly AWS/GitHub monitoring; provider budget alerts often do not hard cap core services, avoid automatic shutdown of grade/DB/backup. Configure optional telemetry quota/sampling, artifact lifecycle, background batch rate, test stage on-demand, no unused replicas/disk. Stop optional AI/inference on spending caps with deterministic fallback. Monthly reconcile provider bills versus budget, forecast costs and approve changes; elevated budget/provider switch only with owner.

Phase 3 AI budgets: no MVP cost. Model charge formula requests × avg input/output tokens/1M × respective quoted input/output rate, embedding tokens/1M × rate, plus storage/index and worker/egress. Example planning assumption (not provider quote) 10k tasks/mo × 2k input and 0.5k output =20M input +5M output; at hypothetical $1/$4 per 1M = $40; 5M embedding tokens × $0.10/M = $0.50; add compute/vector DB. Use explicit opt-in, source rights, per-user/org daily token/request limit, global monthly proposed pilot ceiling $25–50, reserve budget atomically before call, stop optional jobs at 80/100%, timeout/retry bounded, cache only authorized versioned inputs/outputs within same owner's consent scope, invalidate on change/delete. Record actual input/output tokens and model rate per task without raw private content; compare provider official pricing before selecting any Phase 3 model, validate quality/grounding and cost per accepted result.

## 12. Operational runbooks and ownership

### 12.1 Routine deployment

1. Developer reviews main merge, green tests, SBOM/scan and stage outcome, stable digests/schema compatibility, notes and change risk. Announce maintenance if necessary.
2. Check provider status, error budget, backup timestamp/manifest and PITR, current releases, queue age, DB capacity; record previous digests and rollback compatibility.
3. Promote stage manifest manually; obtain deployment lock; run candidate database migrations under dedicated role using direct connection. Verify revision, grants, app compatibility and startup settings.
4. Roll API, verify private readiness and same-origin protected smoke, then worker and discovery (check heartbeat/lease), then Next; ensure old/new coexist; no unreviewed schema edits. Check DNS/TLS, auth callback, CSRF/header/cookie, public-only cache.
5. Smoke synthetic route/login/ordinary dashboard, authorized manual-import fixture and grade idempotency via staging before prod; in prod use restricted synthetic account with explicit monitoring cleanup, avoid real learner mutation without consent. Check error/latency, queue and DB metrics 30 minutes, annotate release and record operator/time, conclude or rollback.
6. Retain last compatible digest, update runbook and resource inventory; verify SW asset compatibility and no private caches. No destructive schema contraction in same release.

### 12.2 Rollback

Trigger on new 5xx/latency sustained, readiness failure, incorrect outcome/data or cache/security issue. Stop rollout and affected feature/worker claims if safe; do not discard jobs or replay grade. Record time/manifest and snapshot relevant redacted logs; choose prior compatible digests, deploy backend/worker with schema compatibility, then web/cron/safe asset version. If old schema incompatible, disable changed path and forward fix with reviewed migration; no destructive downgrade. Verify prior service health, session/idempotency/RLS, queue checkpoint and no duplicate grades, SW no-store and asset version; watch 30 min. Restore data only after evidence of corruption with incident approval and planned recovery; never use PITR as routine app rollback because it discards valid writes.

### 12.3 Disaster recovery (same region or regional outage)

1. Declare incident/P0, record incident onset, notify developer and users with safe maintenance status (no details), determine database/provider outage vs corruption. Fence writes by maintenance mode and revoke/disable old writer/worker/scheduler credentials/traffic where possible; prevent split brain before new activation.
2. Confirm latest safe PITR timestamp before corruption or independent verified snapshot, calculate RPO, capture deletion/consent ledger and latest manifest from independent storage. Preserve original DB; collect time/consistency evidence securely.
3. Provision isolated recovery DB/network using IaC in healthy/approved region. For same-region Render use Recovery page PITR new instance. For independent encrypted export, verify manifest/hash and decrypt in controlled recovery process, create PostgreSQL compatible version and role/group owner mapping; restore schema/data with verified admin privileges and `pg_restore --exit-on-error` (choose clean target, enforce owner/grants; use no-owner only with explicit reviewed ownership reapply), no production DB target. Revoke public access; check schema revision/head, data counts, constraint/index/RLS/grants and exact snapshot timestamp. Install extensions/config, roles from manifest, no raw credential import.
4. Keep all public ingress and workers disabled. Apply independent confirmed deletion ledger/consent revocations against restored IDs/issuer-subject, purge associated artifacts/identities, resolve ambiguous intents fail closed, invalidate all restored application sessions, rotate secrets/keys where needed. Reconcile missing/expired temporary input/export refs into approved status (user action when required) and expired/stale leases, checkpoint guard and outbox if future phases; preserve committed histories and ensure no duplicate grades. Quarantine unresolved data and fail readiness.
5. Deploy stable compatible image digests and migrate forward only if required. In-network checks: row counts/timestamps, two-tenant RLS tests on synthetic account, review history/version/occurrences and plan integrity, checkpoint/dedup, provider capability and artifact authorization; verify auth callback/CSRF secure cookies, no shared caches, recovery ledger proof. Record expected and actual RPO.
6. Ensure old primary cannot write, update internal DSNs, canonical proxy/credentials, DNS TTL (preconfigure e.g. 300s for failover), TLS/health. Re-enable API, then worker and staggered discovery; avoid catch-up bursts. Recheck source profile epoch/guard; public status clear after core smoke. Measure actual RTO from outage start. If RPO/RTO missed, record failure and capacity/provider corrective action before beta expansion; notify learners appropriately about affected data without exposure.
7. Observe 1h, compare metrics, reconcile queued jobs and user support, preserve incident evidence, rotate access, delete temporary recovery environment only after verified safe retention and owner approval. Postmortem within 48h, root cause, actions/owners/dates, update runbook and test. For region migration back, same fencing and controlled cutover, no dual writers.

### 12.4 Incident-specific playbooks

| Incident | First actions / recovery |
|---|---|
| P0 suspected tenant/cache leak, leaked credential or unsafe grading | Disable affected path and cache, preserve sanitized evidence, revoke credential/sessions immediately, investigate scope and commits, rotate, patch/retest RLS/cache/FSRS, assess notification obligations with actual jurisdiction and affected users, no raw data in incident logs |
| P1 DB saturation/pool exhaustion | Inspect safe metrics/query plans, pause heavy jobs or reduce concurrency, no unsafe index rebuild/kill, tune pool and query, resize after plan review; restore if proven data loss |
| P1 queue backlog | Check heartbeat/lease/guard and provider quotas separately, restart idle or stuck instance, recover expired lease safely, reduce/disable eligible external work via capability, retry from checkpoint, verify freshness and no duplicate rows |
| P1 OIDC failure | Provider status/JWKS/callback/config, maintain valid local sessions subject to policy, no bypass; rollback changed secrets/config |
| P1 backup stale | Check cron/credentials/storage/egress, rerun once after failure diagnosis, verify complete manifest; escalate >60min and stop risky migration/release until recovered |
| P1 S3 unavailable/deletion stuck | Stop finalize, retry scoped cleanup and verify object versions, continue DB reviews, reconcile on recovery; keep account blocked and notify receipt status |
| P2 telemetry/quota | Switch to provider monitoring, trim sampling/retention and enable safe reserve, verify alert path; preserve operational service |
| P2 DNS/TLS/PWA stale asset | Validate DNS/TLS cert and origin, purge only allowlisted asset, roll compatible web version, prompt reload, verify offline/private cache |

Severity P0 data integrity/privacy or general outage; page immediately. P1 major degraded service, prioritize within 30 minutes during staffed beta. P2 limited noncritical impact, next operational review. Developer owns incident commander, operator and communications; future second operator separates approvals. Use private incident record with timestamps, impact, evidence, user notice and corrective tasks, no learner data. External messages only via authorized operator; support and privacy response process documented before real users.

### 12.5 Maintenance schedule

| Cadence | Responsible action and evidence |
|---|---|
| Continuous / every minute | Automated uptime, queue/cron/DB/latency, SLO and security alerts; backup snapshots every 30 min |
| Daily | Developer reviews failures, backup age, provider freshness, storage, failed deletion cleanup, cost alerts |
| Weekly | Dependency/security alerts, clock/timezone health, test notification channel, inspect slow query/backlog, staging deployment and restore sample if change |
| Monthly | Timed isolated restore exercise, quota/bill and capacity forecast, artifact/ledger expiry proof, patch versions, inspect provider maintenance and error budget |
| Quarterly | Regional DR exercise, source terms/capabilities review, threat/access/IAM and key rotation review, emergency contact and data residency, runbooks |
| Every release | Review tests/contract, image digests/scans, migration/restore gate, smoke and observation, release ledger |
| Incident | Immediate triage, status and containment, recovery evidence, scoped access rotation and postmortem |

## 13. Implementation milestones, gates and baseline reconciliation

| Milestone | Dependencies / deliverables | Acceptance |
|---|---|---|
| M1 Foundation | Approved INF, repo skeleton, pinned Node/Python/FSRS, Docker Compose, role provision and migrations, generated API client | fresh/prior DB head 005, rollback-only RLS smoke, local repeatable compose, contract generation; no production data |
| M2 Identity and security | Auth0 dev/stage tenant, private network/edge proxy, cookies/CSRF bootstrap review, settings and secret scopes | exact origin, OIDC code/nonce/PKCE, login/revoke/expiry/delete recent auth, cross-tenant/role negative tests, no-store/cache and SSR/PWA tests |
| M3 Jobs and storage | Worker, queue/lease/permits/discovery, object lifecycle and independent deletion ledger, provider adapters | crash before/after commit, duplicate/retry/cancel/fence/epoch, partial results, authorized manual/bulk all three sources and Codeforces scoped auto, artifact delete and recovery suppression |
| M4 Core learning workflow | Approved API, retention planning and UX; shared DB transactions and immutable event/version | import→review→plan/dashboard, concurrent grade exactly once, FSRS fixed fixtures and prospective target, explicit due planning/timezone, safe note reveal, source preservation |
| M5 CI/CD and staging | Render IaC/CI registry and external provisioning, separate credentials, monitoring, runbooks | immutable promotion, release rollback, staged failure recovery, migration concurrency, health/notification, secure cache and deployment approval |
| M6 Reliability and economics | Production-like dataset, load/recovery, provider quotas, support/incident preparations | 1k/200/50/500k/6k envelope, p95 <500ms, sync ≥95% eligible in representative test, verified RPO≤1h/RTO≤4h including independent recovery and suppression, cost feasibility within approved budget or new approval |
| M7 Private pilot → public beta | All previous gates, owner beta release signoff, privacy/support, monitoring and source permissions | invitation phased ramp 10→100→1k, 99.5% availability measurement starts, stop expansion on SLO/integrity miss; no production signoff solely from design |

### 13.1 Production readiness checklist (open until demonstrated)

- [ ] Provision chosen region and isolated environments; validate residency, provider terms, Auth0 free quotas/login/recovery/linking/deletion, exact source permissions and operational contacts.
- [ ] Confirm managed PostgreSQL 17 role/grant/RLS, extensions, backups and full complete export capability, private TLS/network, managed patch, usable connection cap and actual plan price.
- [ ] Implement secure proxy with canonical origin, TLS validation where applicable, gateway auth, exact cookie/header/streaming, CSP, no-store and public assets only; test direct alias/default host, private route, staging isolation and two-account cache.
- [ ] Confirm CSRF response bootstrap and recent auth/session lifetime with API implementation, additive contract and generator review, session revoke and restore invalidation.
- [ ] Establish per-service IAM and rotation, scoped registry deploy and backup role, independent backup encryption and key restore, lifecycle/deletion ledger tested against recovered database and all primary/secondary object versions.
- [ ] Test durable queue library against schema, shared provider permit policy and additive migration if required, correct replay/guard/fencing/backoff and maximum permitted cadence; no unauthorized fetch.
- [ ] Verify FSRS pinned engine/config, all approved review/planner invariants, immutable events, note reveal and early/eligible semantics, optional metrics consent; test actual API/UX all required paths.
- [ ] CI/CD workflow and Blueprint templates completed and validated, dependency/container/secret scans green, immutable promotion from stage, rollback tested with old client and additive migration, production manual gate verified.
- [ ] Execute beta-capacity load and long soak, p95, worker freshness, provider quota, storage forecast/pool limit, frontend CWV/accessibility checks; fix bottlenecks.
- [ ] Execute managed PITR and independent regional restoration with deletion ledger reapplication, all user histories and tenant checks, no public recovered data prior to safe cutover, demonstrate measured RPO≤1h/RTO≤4h, encrypted backup cadence and expense validated.
- [ ] Confirm alarms/uptime/backup/queue/FSRS correctness, privacy-safe logging/audit, support contacts, budget alerts and release/incident procedures.
- [ ] Owner authorizes initial real users after prior items and privacy notice/retention/deletion policy verified, measure monthly SLO and eligible sync; production availability target only measured over actual window.

Unresolved implementation choices are bounded by these gates: final domain, regional/residency compliance, actual Render internal TLS pattern and origin protection plan, exact framework/dependency versions/base digests, role provisioning/provider capability, pool/performance, backup mechanism/egress and full regional recovery, Auth0 exact session/recent-auth/CSRF header implementation and tenant quotas, queue library/permit coordination, object retention race strategy, monitoring quotas/audit retention, CI plan limitations and script/API validation, workload and browser tests. Decisions are within approved architecture; if RPO/RTO, budget or provider restrictions require a material provider/topology change, seek owner revision of the affected decision. Phase 2/3 implementations require their own migration/API acceptance and consent/model gates.

### 13.2 Consistency verification

| Approved artifact | Infrastructure mapping and verification |
|---|---|
| [PRD.md](PRD.md) | MVP launch platforms and revision modes, retention-first priority/90% target, metrics consent and phase boundaries; §§1,4,9–10,13; no business rule change |
| [HLD.md](HLD.md) | A01–A10 modular monolith, same-origin, private cookie/CSRF, PostgreSQL jobs, PWA, single region, beta workload/SLO/RPO/RTO and scaling; §§1–12 |
| [DATABASE_API_DESIGN.md](DATABASE_API_DESIGN.md) | DB03 prospective target, DB auth/RLS/roles, migration and idempotency, /api/v1 direct private download and deletion receipt, backup suppression and retention; §§3–8,12 |
| [PLATFORM_INTEGRATIONS.md](PLATFORM_INTEGRATIONS.md) | PI-01–06 Codeforces automatic, manual/bulk all, scope/cadence/quotas, 120s lease, 30s heartbeat, checkpoint and guard, partial terminal, permitted source access; §§4,9–10 |
| [RETENTION_ENGINE.md](RETENTION_ENGINE.md) | RE-01–06 pinned Py-FSRS/version/config, immutable grade snapshots and due occurrence, no offline commits or inference scheduler, metrics and concurrency checks; §§1,5–6,9–10,13 |
| [CONCEPT_MASTERY_ENGINE.md](CONCEPT_MASTERY_ENGINE.md) | CM-01–08 Phase 2 evidence ledger/versioned snapshots, tenant-scoped additive extensions after 005, projection worker and hidden assessment data; §§1,6,10,13 |
| [AI_RECOMMENDATION_ENGINE.md](AI_RECOMMENDATION_ENGINE.md) | AR-01–15 Phase 2 deterministic ranking, Phase 3 opt-in grounded embeddings/pgvector, budgets, purge/consent epochs, no AI core grade; §§1,6,10–11 |
| [DAILY_PLANNING_ENGINE.md](DAILY_PLANNING_ENGINE.md) | DP-01–20 retention-first daily planning, explicit generation, authoritative transaction/timezone/carry and budget, no global cron mutation; §§4,5,9–10,13 |
| [FRONTEND_UX_DESIGN.md](FRONTEND_UX_DESIGN.md) | Next RSC safe private fetch, PWA static-only, trusted proxy, CSRF memory token and client cache clearing, no private assessment leaks, release/update gates; §§3,6,8–9,13 |
| [backend/migrations](backend/migrations/README.md) | 001–005 unchanged, group roles dsa_api/worker/identity/dispatch/deletion, FORCE RLS, FK and job constraints, no new MVP enum values, forward-only Alembic; §§4–5,7–8 |
| [api/openapi.json](api/openapi.json) | OpenAPI 3.1 relative /api/v1, cookie dsa_session, X-CSRF-Token, idempotency and If-Match headers, receipt bearer only, private download; gateway preserves all operations/statuses. CSRF response header proposed additive review, no baseline edits; §§3,6,8 |

Consistency is a design-level review, not execution of managed services. Existing migration README reports prior temporary PostgreSQL/PGlite and OpenAPI tests, which are retained as historical evidence; actual provider and application tests remain mandatory.

## 14. Research register (primary sources)

Checked 25 December 2026. Prices/quotas may change; validate exact regional tier, account entitlements and support at provisioning. Established provider capabilities above are cited here; sizing, rate thresholds, cost envelopes, snapshot timing and SLO achievement are platform assumptions to benchmark.

- R1 Render [pricing](https://render.com/pricing), [regions](https://render.com/docs/regions), [service types](https://render.com/docs/service-types), [private networks](https://render.com/docs/private-network), [private services](https://render.com/docs/private-services), [projects and isolation](https://render.com/docs/projects), [plan features](https://render.com/docs/platform-features-by-plan).
- R2 Render [Postgres connection/TLS](https://render.com/docs/postgresql-creating-connecting), [PITR and backups](https://render.com/docs/postgresql-backups), [HA](https://render.com/docs/postgresql-high-availability), [backup to S3](https://render.com/docs/backup-postgresql-to-s3), [health checks](https://render.com/docs/health-checks), [cron](https://render.com/docs/cronjobs), [one-off jobs](https://render.com/docs/one-off-jobs), [edge caching](https://render.com/docs/web-service-caching), [outbound bandwidth](https://render.com/docs/outbound-bandwidth), [Blueprint spec](https://render.com/docs/blueprint-spec), [Terraform provider](https://render.com/docs/terraform-provider).
- R3 [Railway plans](https://docs.railway.com/pricing/plans), [snapshots](https://docs.railway.com/volumes/backups), [PITR](https://docs.railway.com/volumes/point-in-time-recovery), [Fly pricing](https://fly.io/pricing/), [Fly Managed PostgreSQL](https://fly.io/mpg/), [Vercel pricing](https://vercel.com/pricing), [Neon pricing](https://neon.com/pricing), [AWS RDS PostgreSQL pricing](https://aws.amazon.com/rds/postgresql/pricing/), [RDS backups](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithAutomatedBackups.html), [Lightsail pricing](https://aws.amazon.com/lightsail/pricing/).
- R4 [Auth0 pricing](https://auth0.com/pricing), [tenant configuration](https://auth0.com/docs/get-started/auth0-overview/create-tenants), [Authorization Code Flow](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow/add-login-auth-code-flow), [PKCE](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow-with-pkce), [Cognito pricing](https://aws.amazon.com/cognito/pricing/), [Clerk pricing](https://clerk.com/pricing).
- R5 [S3 pricing](https://aws.amazon.com/s3/pricing/), [S3 Block Public Access](https://docs.aws.amazon.com/AmazonS3/latest/userguide/access-control-block-public-access.html), [S3 presigned requests](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html), [S3 encryption](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingEncryption.html), [S3 lifecycle](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html), [R2 pricing](https://developers.cloudflare.com/r2/pricing/), [data location](https://developers.cloudflare.com/r2/reference/data-location/).
- R6 [Cloudflare cache rules](https://developers.cloudflare.com/cache/how-to/cache-rules/), [SSL Full strict](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/full-strict/), [WAF](https://developers.cloudflare.com/waf/), [DDoS](https://developers.cloudflare.com/ddos-protection/).
- R7 [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions), [deployment environment limitations](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments), [GHCR](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry), [security hardening](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions), [Docker multi-stage builds](https://docs.docker.com/build/building/multi-stage/).
- R8 [PostgreSQL 17 RLS](https://www.postgresql.org/docs/17/ddl-rowsecurity.html), [pg_dump](https://www.postgresql.org/docs/17/app-pgdump.html), [locking](https://www.postgresql.org/docs/17/sql-select.html), [SQLAlchemy pooling](https://docs.sqlalchemy.org/en/20/core/pooling.html), [Alembic](https://alembic.sqlalchemy.org/en/latest/), [pgvector](https://github.com/pgvector/pgvector).
- R9 [OWASP CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html), [Logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html), [CSP](https://cheatsheetseries.owasp.org/cheatsheets/Content_Security_Policy_Cheat_Sheet.html), [OAuth security BCP RFC 9700](https://www.rfc-editor.org/rfc/rfc9700).
- R10 [Next.js self-hosting](https://nextjs.org/docs/app/guides/self-hosting), [PWA](https://nextjs.org/docs/app/guides/progressive-web-apps), [Core Web Vitals](https://web.dev/articles/vitals), [Codeforces API](https://codeforces.com/apiHelp), [OpenTelemetry](https://opentelemetry.io/docs/), [Grafana Cloud](https://grafana.com/products/cloud/), [Sentry pricing](https://sentry.io/pricing/).
- R11 [Terraform](https://developer.hashicorp.com/terraform/docs), [OpenTofu](https://opentofu.org/docs/), [Pulumi](https://www.pulumi.com/docs/), [Trivy](https://trivy.dev/), [k6](https://grafana.com/docs/k6/latest/).

## 15. Requirements traceability and finalization

All 115 requested requirements are covered at design level. Each requested item is mapped to its substantive specification section. The final structural audit found 24 unique decision rows, 115 sequential unique requirement rows, six Mermaid diagrams, four parseable YAML examples, and balanced code fences. The existing OpenAPI contains 44 paths and 58 operations; all 11 baseline artifact groups have a reconciliation row, and each of the five SQL revisions is present. No cloud resources or application infrastructure were created during this design. Implementation verification remains governed by §13.1; a covered design requirement is not a passed production test.

### A — Infrastructure strategy

| # | Requirement | Design coverage |
|---:|---|---|
| 1 | Infrastructure design principles and objectives | §1, §2 — objectives, portable managed architecture |
| 2 | Cloud provider and hosting platform comparison | §2.1 — comparative provider table |
| 3 | Recommended technology stack with detailed justification | §1–2 — approved stack and trade-offs |
| 4 | Managed services versus self-managed infrastructure | §2.1 — managed platform and VPS |
| 5 | Monolith deployment strategy and independent service deployment | §2 INF-03, §3.2 — independent processes |
| 6 | Regional selection, latency and data residency | §2 INF-02, §3, §5.3 — region and residency gate |
| 7 | Infrastructure requirements by release phase | §1, §10, §13 — phased resources |
| 8 | Initial beta infrastructure and long-term scalability roadmap | §3.2, §10–11 — beta inventory and roadmap |
| 9 | Vendor lock-in, portability and migration strategy | §2, §10.2 — OCI/OIDC/SQL portability and cutover |
| 10 | Infrastructure complexity and operational maintenance trade-offs | §2.1, §11–12 — complexity and operations |

### B — Production deployment

| # | Requirement | Design coverage |
|---:|---|---|
| 11 | Complete production infrastructure architecture | §3 — topology and inventory |
| 12 | Next.js frontend deployment | §3.1–3.3 — Next public web container |
| 13 | FastAPI backend deployment | §3.1–3.3 — private FastAPI |
| 14 | PostgreSQL database hosting | §5.1 — managed PostgreSQL 17 |
| 15 | Background worker deployment | §3.2, §4 — independent persistent worker |
| 16 | Scheduled jobs and periodic task discovery | §4 — one-minute discovery and maintenance |
| 17 | Durable job processing, retries and failure recovery | §4, §12.4 — leases, retries and recovery |
| 18 | Reverse proxy, load balancing and request routing | §3.1 — ingress, proxy, load balancer |
| 19 | Same-origin frontend and API routing | §3.1, §6.1 — fixed /api/v1 and canonical origin |
| 20 | DNS, custom domain, HTTPS and TLS certificates | §3.1 — registrar, DNS, TLS and renewal |
| 21 | CDN and static asset delivery | §3.1, §8.1 — static-only cache policy |
| 22 | Containerization and Docker architecture | §7.2–7.3 — OCI images and commands |
| 23 | Service health checks, readiness and graceful shutdown | §3.3 — probes, shutdown and restart |
| 24 | Infrastructure network topology and private connectivity | §3 — trust boundaries and network diagram |

### C — Database and storage

| # | Requirement | Design coverage |
|---:|---|---|
| 25 | Managed PostgreSQL provider comparison | §2.1 — managed PG alternatives |
| 26 | Database instance sizing and capacity planning | §5.1, §11 — size, growth and prices |
| 27 | PostgreSQL connection pooling and connection limits | §5.1 — pool caps incl rolling overlap |
| 28 | Alembic migration deployment strategy | §5.2, §8 — guarded forward migrations |
| 29 | Database roles, tenant isolation and least privilege | §5.2, §6.2 — five roles and FORCE RLS |
| 30 | Backup schedules and retention policies | §5.3 — PITR and backup retention |
| 31 | Point-in-time recovery and restore procedures | §5.3, §12.3 — restore validation |
| 32 | Disaster recovery and backup restoration testing | §5.3, §12.3 — exercise and cold recovery |
| 33 | Read replicas and future database scaling | §5.1, §10.2 — replicas, HA, lag |
| 34 | Object storage for imports, exports and private artifacts | §5.4 — private artifacts |
| 35 | Storage encryption, signed access and artifact expiration | §5.4 — encryption, scoped signing, expiry |
| 36 | Data deletion across active storage, backups and restored environments | §5.4, §12.3 — ledger, active deletion, restore |

### D — Authentication, security, privacy

| # | Requirement | Design coverage |
|---:|---|---|
| 37 | Managed identity provider comparison and final selection | §2.1, §6.1 — Auth0/Cognito/Clerk |
| 38 | OIDC authentication and session architecture | §6.1 — OIDC sequence and local sessions |
| 39 | Secure cookie configuration and session revocation | §6.1 — cookie and revocation |
| 40 | CSRF token provisioning and origin validation | §6.1 — CSRF bootstrap and exact origin |
| 41 | Secrets management and credential rotation | §6.2, §7.1 — secrets and rotation |
| 42 | Infrastructure IAM and service authorization | §5.2, §6.2, §7.1 — IAM and service scopes |
| 43 | Network security and firewall configuration | §3, §6.2 — private network and firewall |
| 44 | API rate limiting and abuse prevention | §4, §6.2 — per-user/edge/provider controls |
| 45 | DDoS protection and web application firewall considerations | §3.1, §6.2 — DDoS/WAF and origin |
| 46 | Security headers, CSP and browser security | §6.2 — CSP and headers |
| 47 | Dependency, container and vulnerability scanning | §6.2, §8 — dependency/image/security checks |
| 48 | Secure handling of user code, notes and learning records | §5.4, §6.2 — private code/notes/records |
| 49 | Provider integration security and external API credentials | §4, §6.2 — fixed authorized providers |
| 50 | Incident response, security auditing and privacy requirements | §6.2, §12.4–12.5 — audit and incidents |

### E — Development and IaC

| # | Requirement | Design coverage |
|---:|---|---|
| 51 | Local development environment architecture | §7, §7.2 — local architecture |
| 52 | Development, staging and production environment isolation | §7 — four environments and recovery isolation |
| 53 | Docker Compose configuration for local services | §7.2 — Compose example |
| 54 | Environment variable management and configuration validation | §7.1 — configuration and validation |
| 55 | Infrastructure as Code technology comparison and selection | §2 INF-14, §2.1, §7 — IaC alternatives |
| 56 | Infrastructure provisioning and configuration management | §7.3 — Blueprint and external provision |
| 57 | Test databases, seed data and synthetic learner accounts | §7, §10.1 — synthetic fixtures |
| 58 | Environment parity and reproducibility | §7, §8 — versioned images and parity |
| 59 | Repository and infrastructure directory structure | §7.2 — directories |
| 60 | Secure developer access to deployment environments | §6.2, §7 — MFA/scoped access |

### F — CI/CD

| # | Requirement | Design coverage |
|---:|---|---|
| 61 | GitHub Actions or equivalent CI/CD architecture | §8 — pipeline diagram |
| 62 | Frontend and backend build pipelines | §8 — frontend/backend CI |
| 63 | Type checking, linting and automated testing | §8 — type/lint/unit/integration |
| 64 | OpenAPI contract validation and generated client verification | §8, §13.2 — OpenAPI generation and validation |
| 65 | Database migration validation and deployment ordering | §5.2, §8 — migration checks and order |
| 66 | Container image building, versioning and registry selection | §7.2, §8 — immutable OCI/GHCR |
| 67 | Automated staging deployments | §8 — staging auto deploy |
| 68 | Production deployment approval and promotion workflows | §8 — explicit release gate |
| 69 | Rolling, blue-green and canary deployment strategies | §8.1 — rolling, blue-green and canary |
| 70 | Deployment rollback and database migration compatibility | §8.1, §12.2 — compatible rollback |
| 71 | Feature flags, release gates and phased rollouts | §8.1 — flag and release gates |
| 72 | PWA service worker updates and cache invalidation | §3.1, §8.1 — SW versions and safe cache |

### G — Observability

| # | Requirement | Design coverage |
|---:|---|---|
| 73 | Centralized structured logging architecture | §9 — structured logs |
| 74 | Application performance monitoring and distributed tracing | §9 — OpenTelemetry APM |
| 75 | Frontend error tracking and Core Web Vitals monitoring | §9 — Sentry and CWV |
| 76 | API latency, throughput and error-rate monitoring | §9 — API histograms and alerts |
| 77 | Database performance and connection monitoring | §5.1, §9 — DB and pools |
| 78 | Worker, job queue and scheduling monitoring | §4, §9 — queue/worker age and heartbeat |
| 79 | Integration freshness, provider failures and rate limits | §4, §9 — source freshness and quota |
| 80 | FSRS scheduling and review correctness indicators | §9, §13 — FSRS correctness and integrity |
| 81 | Security and authentication monitoring | §6.2, §9 — auth/security metrics |
| 82 | Dashboards, alerts and notification channels | §9 — dashboards and paging |
| 83 | Service-level indicators, objectives and error budgets | §9 — SLI/SLO and burn budget |
| 84 | Incident management and operational runbooks | §12 — operations and response |

### H — Scalability and recovery

| # | Requirement | Design coverage |
|---:|---|---|
| 85 | Infrastructure requirements for the approved beta workload | §1, §10.1 — workload sizing |
| 86 | Load testing, benchmarking and capacity estimation | §10.1 — load model/stress and acceptance |
| 87 | Horizontal and vertical scaling strategies | §10.1 — independent resize/replicas |
| 88 | Worker concurrency and background workload scaling | §4, §10.1 — slots and permit bounds |
| 89 | Database bottleneck detection and mitigation | §5.1, §10.1 — DB perf and mitigation |
| 90 | Caching strategy and future Redis adoption | §10.1 — Redis triggers and cache limits |
| 91 | Graceful degradation during dependency failures | §10.2 — dependency degradation |
| 92 | Deployment and infrastructure single points of failure | §3, §10.2 — single failure domains |
| 93 | Disaster recovery architecture and failover procedures | §5.3, §12.3 — cold failover |
| 94 | Recovery Time Objective (RTO) and Recovery Point Objective (RPO) | §5.3, §9, §12.3 — RPO/RTO targets and evidence |
| 95 | Phase 2 and Phase 3 infrastructure expansion | §1, §10.2 — Phase 2/3 resource expansion |
| 96 | Future AI workloads, embeddings and pgvector infrastructure | §10.2, §11 — pgvector and AI jobs |

### I — Cost and operations

| # | Requirement | Design coverage |
|---:|---|---|
| 97 | Itemized monthly infrastructure cost estimates | §11 — production itemized cost |
| 98 | Free-tier and low-cost deployment options | §2.1, §11 — low-cost and free options |
| 99 | Recommended infrastructure for development, beta and production | §11 — stage/dev/beta/HA |
| 100 | Cost projections for 100, 1,000, 10,000 and 100,000 registered learners | §11 — four learner scenarios |
| 101 | Cost of database, storage, bandwidth, monitoring and background workers | §11 — storage/egress/observability/worker meters |
| 102 | Future AI inference and embedding cost controls | §11 — AI formula and caps |
| 103 | Budget alerts and resource spending limits | §11 — budget controls |
| 104 | Infrastructure migration and scaling triggers | §10.1, §11 — scaling/migration triggers |
| 105 | Operational responsibilities and maintenance schedules | §12.5 — responsibilities and schedule |

### J — Deliverables and evaluation

| # | Requirement | Design coverage |
|---:|---|---|
| 106 | Complete infrastructure topology diagram | §3 — production topology |
| 107 | Network, authentication, deployment and CI/CD sequence diagrams | §3, §6.1, §8 — network, auth and release diagrams |
| 108 | Infrastructure service inventory and ownership matrix | §3.2 — service ownership matrix |
| 109 | Environment configuration and secrets inventory | §7.1 — config and secrets inventory |
| 110 | Representative Dockerfiles and Docker Compose configuration | §7.2 — two Dockerfiles and Compose |
| 111 | Representative CI/CD workflow and Infrastructure as Code structure | §7.3, §8 — IaC and two workflows |
| 112 | Deployment, rollback and disaster recovery runbooks | §12.1–12.3 — deployment/rollback/DR |
| 113 | Security, reliability and production readiness checklists | §6.2, §13.1 — security/reliability readiness |
| 114 | Implementation milestones, dependencies and acceptance criteria | §13 — milestones/dependencies/acceptance |
| 115 | Infrastructure consistency verification against all approved project artifacts | §13.2 — baseline artifact reconciliation |

### Design exit decision

**Activity 10 — Deployment & Infrastructure is complete.** INF-01–INF-24 and the balanced configuration were approved, all 115 requirements have design coverage, and the topology, security boundaries, release path, operational dependencies and recovery procedures are specified. The project is **ready to transition into MVP implementation** with Milestone M1. Public beta production readiness remains contingent on executed tests and the open gates in §13.1, particularly identity/CSRF, provider permissions, capacity, complete independent backup cost and measured RPO/RTO, restored deletion suppression, and real availability measurement.
