# Local feature and verification report

The app runs at [localhost:3000](http://localhost:3000). See [personal setup and import instructions](README.md#personal-use-on-this-mac). The latest development pass extends the local MVP. **The full roadmap remains open.** No public release, production database, external registration, or live learner data import was performed.

## Baseline and local decisions

The source of truth is the [PRD](PRD.md), the [baseline cross-reference](BASELINE_TRACE.md), approved designs including [Direction A](ux-design/APPROVAL.md), and [handoff through Chat 18](CHAT_18_HANDOFF.md). Discovery located ChatGPT project conversation 00 and 14 prior local Codex conversations including the combined MVP milestones. Prior outputs and handoffs informed the work. The earlier test counts and migration revisions describe those earlier builds. This is not an assertion that every historical tool trace was reproduced.

The application still uses the Next.js same-origin gateway, FastAPI modular monolith, PostgreSQL, existing authentication and tenant context, FSRS 6.3.4, and separate worker roles. [Migration 007](backend/migrations/sql/007_mastery.sql) adds shared read-only skills and tenant-owned append-only learning events. The API role cannot edit or delete evidence in place. The worker includes it in [exports](backend/app/worker.py). Account deletion cascades to learning events. [OpenAPI](api/openapi.json) retains the v1 URL and previous operations, with additive local routes and regenerated [TypeScript types](frontend/src/api/generated/schema.ts). Mastery writes use the existing CSRF, owner lock, If-Match and idempotency mechanisms.

The private workspace is a local development option under the existing demo gate. It uses a separate subject, random 192-bit bearer key and server-side digest. The key is in a mode-600 ignored file on this Mac. Anyone who can read the key can access that workspace. This does not provide hosted identity recovery or protect against an administrator of this Mac. Keep personal records out of the shared demo. Auth0 configuration disables both local logins.

## Feature status

| Area | Implemented and available locally | Remaining limits |
|---|---|---|
| MVP | Library, notebook, reconciliation, manual entry, CSV and JSON previews and jobs, three review modes, FSRS history and queue, Today, planner, dashboard, offline fallback, exports, deletion, privacy controls. Optional beta summary uses recorded activity over 28 days. | No hosted authentication or live provider certification. No multi-user beta analytics warehouse. Accessibility testing samples specific screens. |
| [Mastery](http://localhost:3000/mastery) | [Scoring and evidence](backend/app/mastery.py) use independent solving, recall, transfer, efficiency and time at 30/25/25/10/10. Includes freshness, family caps, availability, separate confidence, assessment and transfer gates, domain summaries, seven-day change, and evidence withdrawal. | One primary skill per problem. A tag match is provisional. Domain means require all leaves. Full alternative-approach attribution, cross-provider clone resolution and calibrated difficulty/time cohorts remain open. |
| [Tests](http://localhost:3000/mastery/practice) | [48 original prompts](backend/app/challenges.py), four per skill. Opening consumes the variation. Skips and unfamiliarity are separate. Assistance can preserve an incomplete independent checkpoint. Reference strategy appears after completion or deliberate reveal. | Self-reported rubric, no arbitrary code execution or independent judge. The catalog is finite. Equivalence to problems seen elsewhere depends on honest attestation. First exposure without prior work does not grant transfer. |
| Recommendations | Skill ranking uses gaps, uncertainty, prerequisites, goal urgency, recent work, mistake recurrence, carry and expected minutes. Unfinished library problems use status, skill and available difficulty. Seven-day dismissal, ranked inputs at plan and assessment time, and outcome history. | Provisional coefficients. No separate impression pipeline, full run replay service, calibrated challenge model or randomized relevance experiment. |
| [Planning](http://localhost:3000/plan) | Retention allocation runs first. Remaining time funds diverse practice. Includes manual allocations, recurring weekly minute budgets, rest days, yesterday’s unfinished practice, automatic recalculation, plan snapshots and forecast. | The practice portion is a projection plus saved selections. No contiguous time-window solver, durable cross-tab activity clock or complete history of every intervening plan state. |
| [Analytics](http://localhost:3000/mastery/insights) | Twelve Monday-based weeks of solves, confirmation, reviews, independent recall, transfer, skips, recorded time, unknown dates and skill coverage. Seven-day due counts and study budgets. | Forecast uses scheduled due dates. It does not simulate later learner outcomes. Timing is partial when omitted, paused or the tab closes. |
| [Journal](http://localhost:3000/mastery/journal) and [interview](http://localhost:3000/mastery/interview) | Linked mistakes, corrective actions, recurrence counts, resolution, role, deadline, target skills and weekly attempt goals. | Single current goal. No validated employer curriculum or claim of interview readiness. |
| [AI coach](http://localhost:3000/mastery/coach) | [Local Qwen and MiniLM](backend/app/intelligence.py). Explicit per-request consent, bounded input, structured output, common secret-pattern rejection, independent-assessment lockout, editable notebook save. MiniLM compares the query with skill descriptions and surfaces related tests and mapped practice. | Exact in-memory similarity across the curated skills. No pgvector problem index, private corpus, external model routing, leased inference jobs or provider governance pipeline. The local request is synchronous outside the database transaction. Model advice can be wrong. |
| [Graph](http://localhost:3000/mastery/graph) | Twelve PostgreSQL skill nodes grouped by domain with navigable prerequisite and dependent edges, objectives, per-learner coverage and linked library problems. | Single prerequisite per skill. Multi-edge ontology, taxonomy publishing workflow, and richer alternative strategy paths remain open. |

The detailed designs propose more resource-specific contracts than this local implementation exposes. The new UI uses a consolidated owner projection and commands under `/mastery`. The initial design numbers are engineering defaults. No prospective educational validation has been performed. Phase 4 in [the roadmap](PRD.md#10-product-roadmap) is conditional on demand and feasibility. Native clients, extension capture, AI mock interviews and shared accountability remain unimplemented.

## Verification

| Check | Local result |
|---|---|
| Fresh upgrade from 004, repeat migration, rollback-only SQL, tenant, cookie, origin, request and outage checks | Passed on head 007. The functional run completed 47 Python tests in 3.704 seconds, excluding Compose startup. |
| WebKit and axe-core | Passed authenticated library editing, stale notebook recovery, CSV jobs on all three sources, planner overflow, all three review modes, offline fallback, mapping, graded and assisted test, journal, interview goal, weekly calendar and trends. Axe reported no violations in the sampled Today, focus, Progress, mastery overview and weekly report states. |
| Actual local models | WebKit obtained Qwen feedback and saved edited notes. MiniLM returned semantic matches. Consent reset after the request. A separate check of 12 authored queries placed the intended skill first 10 times and within the first three all 12 times. The two first-choice misses were two pointers and stacks. This small check is not a relevance benchmark on learner data. |
| Evidence replay and taxonomy | 1,000 seeded histories passed ordering, range, aging and single-family checks. All 12 skills have acyclic prerequisite paths. The 48 titles were unique and every prompt had a reference strategy. |
| Local identity and recovery | Invalid key refused, valid private login opened Today and Mastery, sign-out removed the session. Local dump/restore preserved 13 learning events and the linked review. Restored tenant isolation passed with 29 forced-RLS tables. An offline age encryption, checksum and decryption check passed with synthetic data and mocked S3. |
| Static checks | Swagger Parser validated 60 paths. Generated-client consistency, strict TypeScript, Ruff for the application and test suite, both blueprint tests, and the pinned API and web builds passed. |
| Local workload | Two runs of 1,000 synthetic accounts, 500,000 problem rows, 200 active learners in groups of 50, six rounds. Both completed 18,000 requests each including 6,000 grades per run with no HTTP failures. Mastery p95 measured 389.8 ms before narrowing the projection and 188.6 ms on the final build. Final dashboard p95 was 186.3 ms, due queue 154.6 ms and grade completion 172.8 ms. Other local tests ran concurrently, so this is not a controlled comparison. This trial exercises the API directly and excludes gateway latency, real providers, AI and long evidence histories. |

The first combined browser run reached the account rate limit. Independent synthetic learners now cover the three journeys under the original limits. Subsequent fixes addressed a task selector, a prerequisite penalty on learners who already had target experience, and consent reset. The final integrated tests include those changes.

See [captured local checks](infra/evidence/mastery-local.txt). Synthetic tests use disposable Compose projects. Personal sign-in was exercised with an empty private account. No actual provider history was read. The load test is a separate direct-loopback trial, independent of the functional browser test.

Reproduce the main checks from the repository root with the dedicated Colima context and the existing ignored environment. The UI harness requires Playwright, WebKit and axe-core as described in the [README](README.md#verify). Set NODE_PATH to the directory containing both packages. The AI browser checks require the two local models and a running loopback Ollama server.

```sh
export DOCKER_CONTEXT=colima-dsa
docker compose --env-file .env.local build api web
npm --prefix frontend run generate -- --check
npm --prefix frontend run typecheck
sh infra/scripts/verify.sh
DSA_TEST_LOCAL_AI=1 sh infra/scripts/browser-check.sh
sh infra/scripts/restore-drill.sh
sh infra/scripts/staging-check.sh
sh infra/scripts/beta-load.sh
sh "Start ReSolve.command"
docker compose --env-file .env.local exec -T api python - < infra/scripts/mastery-evaluation.py
node infra/scripts/personal-check.cjs
```

Production blockers from the [prior readiness review](MVP_PRODUCTION_READINESS.md) still apply. In particular, live provider permissions, hosted identity, independent backup recovery, dependency findings and deployment approvals remain separate. No production resources were provisioned.
