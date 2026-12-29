# Activity 09 — Frontend & UX decision review

**Status:** UX-01–UX-16 and Visual Direction A approved by Ayan. Historical pre-approval review; the finalized authority is [FRONTEND_UX_DESIGN.md](../FRONTEND_UX_DESIGN.md).  
**Working design:** DSA Mastery Platform, Study Workspace.  
**Review artifact:** [Interactive responsive visual concepts](visual-concepts.html), using fictional records and dates. The preview is a design artifact only.

## 1. Recommended experience

A focused workspace for students preparing for placements, working engineers managing a short daily budget, and competitive programmers reviewing familiar techniques. Existing practitioners can begin with their history. A learner with no prior history can enter a solved problem and complete a first assessment. Advanced learners can work directly from a filtered queue or library.

The main dashboard answers what to do next with one primary action, a daily budget and honest overflow. Review mode conceals previous solutions. Progress reports separate recorded activity, self-reported recall, provider-confirmed solves, and estimated retention. Phase 2 adds evidence-backed concept mastery, unfamiliar assessment and practice selection.

### Proposed visual directions

| Direction | Visual character | Advantages and trade-offs |
|---|---|---|
| A — Study Workspace (recommended) | Slate ink, cool neutral background, indigo action, teal success, restrained 10–12px corners, sans-serif UI and monospace code | Spacious study surfaces combined with compact tables. Moderate density; requires a responsive table/card design. |
| B — Technical Console | Graphite surfaces, cobalt action, sharp edges, compact monospace metadata | Efficient for heavy competitive-programming histories, but greater visual density and more demanding long reading sessions. |
| C — Paper Notebook | Warm ivory, deep forest action, editorial display headings, larger reading line height | Welcoming for notes and reflection; less compact for scanning hundreds of problems. |

All directions support light/dark/system, semantic tokens, visible focus, accessible contrast, and color-independent statuses. The preview allows selecting each direction, changing screens and testing light/dark presentation. Responsive behavior can be inspected by narrowing the window or choosing Mobile preview.

## 2. Decision register for approval

| ID | Recommended choice | Alternative and trade-off | Rationale and engineering implication | Release |
|---|---|---|---|---|
| UX-01 | Action-first Today dashboard, separate Progress | Analytics-first dashboard makes trend exploration immediate; additional scanning before studying | Put next action and budget first; details and forecasts one click away; no mastery claims during MVP. | 1–3 |
| UX-02 | Sidebar desktop, compact rail tablet, Today / Review / Library / Plan / More bottom navigation mobile | Hamburger-only preserves space but hides high-frequency routes; tabs across top compete with content | Use persistent labeled destinations and route-aware active states; Progress/Settings in More mobile; suppress chrome during focused review with visible exit. | 1–3 |
| UX-03 | Direction A, adaptive theme | B supports high-density technical work; C emphasizes notebook reading | Tokenize typography, surface, border, action and status; theme preference remains local and contains no sensitive records. | 1 |
| UX-04 | Brief progressive onboarding with skip/resume and first review CTA | Mandatory comprehensive questionnaire gathers context but delays activation | Managed OIDC; choose timezone/target retention/budget, connect/import or manually add; use persisted preferences and server-observed work for progress. Phase 2 goals/experience/deadline fields require additive contracts. | 1–2 |
| UX-05 | Unified library table desktop, labeled cards mobile; URL-driven filters and cursor pagination | Infinite grid browsing comfortable for catalog discovery but difficult for reconciliation and resuming exact work | Explicit sort, filter chips, load next; full detail tabs, provenance available beside each field. No pervasive notebook/submission prefetch. | 1 |
| UX-06 | Focused single-problem review with stage-specific prompts and explicit self-assessment | Split-pane answer and recall or flashcard-style instantaneous reveal reduces effort and risks accidental assistance | Separate prompt entry from assistance and grading; record before reveal; require acknowledgment before advancement. Grade helper and independent observation display; model is entirely server-owned. | 1 |
| UX-07 | Plan in ordered list with editable time budget, visible estimates and overflow | Calendar-first timeline appears predictable but implies time precision and introduces mobile complexity | MVP due-review plan, explicit regeneration, manual overrides and defer. Time window calendar, explicit locks and mixed activities added through planning.v2. | 1–2 |
| UX-08 | Separate retention, difficulty, mastery, provenance and evidence semantics | Unified red/amber/green score simplifies display but merges different constructs | Icons, text and semantic token namespaces; insufficient evidence distinct from weak; recall estimates labeled with target and observation denominators. | 1–3 |
| UX-09 | App Router server components for secure initial reads; client islands, TanStack Query for interactive server state | Fully client-rendered SPA simplifies single-cache setup but delays initial content; exclusively server actions complicate polling and interactive review | Request-scoped server reads of FastAPI under same origin; no sensitive cache; client polling, mutation control and targeted invalidation. Generated OpenAPI types with a narrow typed fetch adapter. | 1 |
| UX-10 | Explicit save for substantial notebook edits/plan changes and acknowledged review actions; selective reversible optimistic chrome | Autosave every keystroke reduces perceived work but increases concurrency and retention/privacy risk; optimistic grading obscures authoritative FSRS outcomes | Form draft in memory, dirty navigation protection; ETags, compare-and-resolve UI and original-key retry. Server decides review completion, import rows and plan version. | 1 |
| UX-11 | Online-first installable PWA with public shell caching | Offline note/review storage enables unreliable-network study but adds local sensitive records, encryption/lifecycle and reconciliation | No service-worker caching of authenticated content, no local write queue, memory-only interrupted inputs and reconnect retry. Preserve HLD A07. | 1; offline capability later |
| UX-12 | Informative fixed dashboard widget order in MVP, contextual collapses; personalization after measured demand | Free-form draggable dashboard adds complexity, preference persistence, accessibility and responsive layout cost | Prioritize current work across devices. Allow accessible optional local display preferences; saved layouts proposed later only if needed. | 1; advanced later |
| UX-13 | Phase 2 evidence-first concept list/tree and guided transfer assessment; Phase 3 graph and semantic explanations | Graph-first discovery is visually engaging but hard to scan and navigate accessibly; visible test target biases assessment | Score/coverage/confidence separate, safe opaque assignment, familiarity and independent checkpoint before assistance, accessible list alternative; no test metadata in plan/URLs/caches. | 2–3 |
| UX-14 | Native HTML first, accessible headless primitives for composite interactions; CSS custom properties and responsive CSS | Full UI framework accelerates implementation but imposes styling/patterns; fully handcrafted complex widgets raise accessibility risk | Choose tested dialog/menu primitives and keyboard behavior; Storybook/component tests; pin versions and validate with assistive technologies. | 1 |
| UX-15 | Self-hosted sans (Inter/System fallback) and IBM Plex Mono code; lazy read-only highlighting/textarea | Always-loaded rich editor gives more coding convenience but high bundle, keyboard and mobile cost | MVP uses structured notebook fields and code textarea with opt-in preview; no external judge; evaluate richer editor later. | 1 |
| UX-16 | Accessible operational analytics with clear text summaries and data tables, minimal charts | Chart-heavy gamification may skew attention toward solved counts/streaks | Weekly activity bar chart, upcoming workload bars, review trend only with sufficient observations; no fabricated completion, coverage, or mastery. | 1–3 |

## 3. Critical screen concepts

| Screen | Primary outcome | Key behavior and mobile pattern |
|---|---|---|
| Sign in / onboarding | First graded review | Provider-hosted authentication, 2–3 short steps with return to settings, manual import equally prominent and successful activation based on committed review. |
| Today | Choose the next meaningful task | Start/resume review, remaining budget, queue count/overflow, source freshness. Below fold show recorded activity and links to Progress. |
| Due review queue | Understand what to revise | Priority reason, estimated minutes, overdue vs initial assessment; choose mode before session start. Mobile cards with text reason. |
| Focused review | Recall independently then grade | Hide notebook/solution, prompt for approach/complexity or implementation, pause/leave safely, explicit assistance warning and grade rubric; mobile vertically stacked controls. |
| Completion | Understand recorded outcome and next due | Show committed event, independent observation, actual mode and next review from server; distinguish snapshot from current state on later visit. |
| Planner | Fit retention work to available time | Ordered items with actual mode, manual override, estimate, budget, overflow and carry. Keyboard move actions on mobile and desktop. |
| Library / notebook | Find and maintain a learning record | Filter and cursor navigation; source-specific metadata, notes, multiple approaches, code, submission and review history on detail routes. |
| Integrations / import | Bring authorized records into library | Codeforces public API; LC/CC CSV/JSON or manual. Preview validation, explicit apply, durable job status, failures and reconciliation. |
| Progress | Evaluate learning efficiency | Eligible due recall numerator/denominator, response coverage, recorded solves by verification, estimated scheduled workload. |
| Mastery (Phase 2) | Identify evidence-supported next actions | Evidence level, confidence and coverage; unassessed concepts; safe practice and test pathways. |

### Example journey

```mermaid
flowchart LR
  A[Managed identity] --> B[Preferences]
  B --> C{Add history}
  C -->|Codeforces| D[Connect and poll sync]
  C -->|CSV / JSON| E[Preview and apply]
  C -->|Manual| F[Create solved record]
  D --> G[Today]
  E --> G
  F --> G
  G --> H[Due queue or daily plan]
  H --> I[Focused recall]
  I --> J[Committed grade receipt]
  J --> G
  J --> K[Progress]
  K --> L[Concept evidence and practice — Phase 2]
```

## 4. Boundaries already established by the approved design

- HLD A02/A06/A07 establish Next.js, React, TypeScript, managed identity, same-origin FastAPI, secure HTTP-only session and CSRF, online-first behavior.
- OpenAPI MVP is /api/v1 with cursor pagination, strong ETags/If-Match, idempotent work keys and safe problem errors. No new endpoints or schema fields are assumed. Product preferences include timezone, target_retention, study_budget_seconds and beta_metrics_enabled. A concrete CSRF token bootstrap and chosen provider flow need implementation agreement.
- Integration capability controls available actions. Public Codeforces automatic sync is supported; current LeetCode/CodeChef access is manual or bulk, authorized automation conditional.
- A review always starts via POST /review-sessions. A reveal uses POST /review-sessions/{id}/assistance before notes appear. Assistance permits Again or Hard only, with independent_recall false or null. Good/Easy require independence if observed. Skips never grade or advance FSRS. Lost acknowledgment uses same operation key and GET session recovery.
- FSRS estimates are unavailable for unassessed history, and target retention (default 90%, suggested 80–95%) is a setting. Schedule is prospective on target change. Historical estimates and priority are owned by RE; urgent established reviews take precedence and first assessments get the approved reservation when possible.
- MVP Plan uses /plans, /plans/{date}, /plans/{date}/regenerate and /plans/{date}/overflow. Retain manual overrides, versions, completed work and provenance. Explicit lock/unlock, multi-window optimization, weekly reports, goal and deadline settings, and mixed activity are Phase 2 additive contracts, as documented in DP.
- CM/AR evidence, utility, rank and task outcomes are owned server-side. Hide unfamiliar test candidate/title/target/URL before authorized start, record exposure, confirm familiarity, preserve independence and avoid accidental metadata leakage. A test never advances the source problem's FSRS schedule.
- Notebook notes/code and export artifacts are protected. Login and logout follow chosen managed identity; export/deletion use existing jobs and receipt endpoints. Source statements preserve provenance and valid records on partial failure.

## 5. Research and evaluation basis

Established practices: clear system status, error recovery, user control and restrained disclosure; standards-compliant accessible content; server/client component boundaries; no-store authenticated data and safe public static caching; Core Web Vitals as experience measures. Product hypotheses include Today-first ordering, mobile tab prominence, the shape of review staging, preference defaults, the action labeling and initial widget density. Evaluate these with realistic usability sessions, including keyboard and screen reader tasks, 320px reflow, interruptions, 500-record history, partial imports, high backlog and exhausted study budget.

- [Nielsen Norman Group, 10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/)
- [Nielsen Norman Group, progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)
- [W3C, WCAG 2.2](https://www.w3.org/TR/WCAG22/) — AA objective, including 4.5:1 normal text, 3:1 large text/nontext where applicable, 24 CSS px pointer target criteria, visible unobscured focus, reflow and accessible authentication.
- [Next.js, fetching data](https://nextjs.org/docs/app/getting-started/fetching-data)
- [Next.js production checklist](https://nextjs.org/docs/app/guides/production-checklist)
- [Next.js PWA guide](https://nextjs.org/docs/app/guides/progressive-web-apps)
- [Web Vitals](https://web.dev/articles/vitals) — p75 LCP ≤2.5s, INP ≤200ms and CLS ≤0.1, separately mobile and desktop.
- [OWASP CSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html)

## 6. Approval request

Approve UX-01 through UX-16 as recommended, or specify the decision IDs to change. Select visual direction A, B or C. Approval permits drafting the finalized FRONTEND_UX_DESIGN.md with comprehensive screen inventory, IA/sitemap, critical desktop/mobile wireframes, high-fidelity references, component and state matrices, exact API mappings, architecture, test and milestone requirements, and baseline verification. Activity 09 remains pending approval and final consistency review.
