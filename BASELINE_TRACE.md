# Project continuity through Chat 18

Each row identifies a prior project conversation by its Codex title and the associated local authority. Earlier roadmap suggestions are superseded by the finalized numbered artifacts. The current README incorporates the foundation instructions. This index is a cross-reference, not a historical reproduction of the original files.

| Chat | Project conversation | Primary artifact | Decision or gate carried forward |
|---|---|---|---|
| 1 | 01 — Product Requirements | [PRD.md](PRD.md) | P0 requirements and beta hypotheses |
| 2 | 02 — System Architecture | [HLD.md](HLD.md) | Modular monolith and PostgreSQL queue |
| 3 | 03 — Database & API Design | [DATABASE_API_DESIGN.md](DATABASE_API_DESIGN.md) | OpenAPI v1, tenant binding, original 001–005 migration chain |
| 4 | 04 — Platform Integrations | [PLATFORM_INTEGRATIONS.md](PLATFORM_INTEGRATIONS.md) | Three platforms and restricted automatic coverage |
| 5 | 05 — Revision & Retention Engine | [RETENTION_ENGINE.md](RETENTION_ENGINE.md) | RE-01–06. Pinned runtime availability gap closed by executing FSRS 6.3.4 |
| 6 | 06 — Concept Mastery Engine | [CONCEPT_MASTERY_ENGINE.md](CONCEPT_MASTERY_ENGINE.md) | Phase 2 boundary preserved |
| 7 | 07 — AI & Recommendation Engine | [AI_RECOMMENDATION_ENGINE.md](AI_RECOMMENDATION_ENGINE.md) | Advanced recommendation and calibration deferred |
| 8 | 08 — Daily Planning & Study Optimization Engine | [DAILY_PLANNING_ENGINE.md](DAILY_PLANNING_ENGINE.md) | DP decisions, explicit daily allocation and overrides |
| 9 | 09 — Frontend & UX Design | [FRONTEND_UX_DESIGN.md](FRONTEND_UX_DESIGN.md) | UX-01–16, Direction A and the ux-design approval record |
| 10 | 10 — Deployment & Infrastructure Design | [DEPLOYMENT_INFRASTRUCTURE.md](DEPLOYMENT_INFRASTRUCTURE.md) | INF-01–24, cost assumptions and regional recovery gates |
| 11 | M1 — Project Foundation complete ✅ | [README.md](README.md) | Local foundation, generated client, Docker and db checks |
| 12 | Authentication and security foundation | [SECURITY_M2.md](SECURITY_M2.md) | Signed OIDC and seven security tests carried into regression |
| 13 | Implement MVP problem library | [CHAT_13_HANDOFF.md](CHAT_13_HANDOFF.md) | 24-test baseline, migration 006, data integration gates and lease recovery |

See also [API contract](api/openapi.json), [migration history](backend/migrations/README.md), [visual approval](ux-design/APPROVAL.md), [responsive concepts](ux-design/visual-concepts.html), [current verification](infra/evidence/regression.txt) and [release matrix](MVP_PRODUCTION_READINESS.md). The [workspace manifest](infra/evidence/workspace.sha256) records the resulting files for later handoffs. It establishes current file identity only. There was no initial Git commit to compare.
