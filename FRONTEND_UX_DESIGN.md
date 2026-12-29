# DSA Mastery Platform — Frontend & UX Design

**Version 1.0 — Finalized design specification**  
**Activity 09 — Frontend & UX Design**  
**Approval:** Ayan approved UX-01–UX-16 and Visual Direction A (Study Workspace).  
**Status:** Design complete. Implementation, accessibility conformance testing and beta validation remain implementation gates.  
**Next design activity:** Activity 10 — Deployment & Infrastructure.

This specification governs the responsive Next.js PWA. It builds on the approved [PRD](PRD.md), [HLD](HLD.md), [database/API design](DATABASE_API_DESIGN.md), [platform integrations](PLATFORM_INTEGRATIONS.md), [retention engine](RETENTION_ENGINE.md), [concept mastery engine](CONCEPT_MASTERY_ENGINE.md), [AI/recommendation engine](AI_RECOMMENDATION_ENGINE.md), [daily planning engine](DAILY_PLANNING_ENGINE.md), [PostgreSQL migrations](backend/migrations/README.md), and [OpenAPI contract](api/openapi.json). The current migration SQL and OpenAPI are the executable MVP baseline. All Phase 2–3 contracts below reference proposed additive designs from the relevant engine documents.

## 0. Approved design decisions

The [approval review](ux-design/APPROVAL.md) records alternatives and initial mockups. Its historical review language is superseded by this approval. The [visual concept prototype](ux-design/visual-concepts.html) is a companion high-fidelity reference containing sample data and all three reviewed directions. Direction A is authoritative for implementation.

| ID | Approved choice | Considered alternative and trade-off | Engineering consequence | Phase |
|---|---|---|---|---|
| UX-01 | Today-first action dashboard with separate Progress | Analytics-first favors trends before action | Prioritize plan, queue and one next action | 1–3 |
| UX-02 | Sidebar, tablet rail, labeled mobile bottom navigation | Hamburger-only reduces navigation visibility | Shared navigation manifest, focused route layout | 1–3 |
| UX-03 | Study Workspace (A), adaptive themes | Technical Console offers higher density; Paper Notebook favors reflective reading | Semantic tokens, consistent accessible contrasts | 1 |
| UX-04 | Progressive skippable onboarding and first-review activation | Comprehensive questionnaire delays practice | Managed OIDC, server preferences, derived activation | 1–2 |
| UX-05 | Table/card library, URL filters, cursor navigation | Infinite cards complicate scanning/reconciliation | Responsive row/card adapters and URL state | 1 |
| UX-06 | Concealed single-problem review, explicit grading | Split-pane solution view risks exposure | Separate prompt, assistance, and committed feedback | 1 |
| UX-07 | Ordered time-budget planner with visible overflow | Calendar-first implies exact durations | Retention-first list, later mixed calendar | 1–2 |
| UX-08 | Separate semantics and provenance | Single traffic-light score conflates evidence | Text and icon status, nullable measurements | 1–3 |
| UX-09 | Next.js App Router Server Components and interactive client islands using TanStack Query | Pure SPA delays first content; server-only interaction complicates jobs | Request-scoped secure reads, typed API, targeted refresh | 1 |
| UX-10 | Explicit meaningful saves, authoritative mutation acknowledgments | Frequent autosave creates concurrency and privacy complexity | Memory drafts, ETags, idempotency and explicit recovery | 1 |
| UX-11 | Online-first PWA safe public shell | Durable offline data adds sensitive persistence and scheduling conflicts | Public asset allowlist and no-store protected traffic | 1; offline later |
| UX-12 | Fixed dashboard priority and contextual disclosure | Free-form drag layout adds complexity | Consistent accessible defaults and optional safe local display preference | 1; advanced later |
| UX-13 | Evidence-first concept lists and concealed assessment | Graph-first is difficult to navigate; visible test target biases transfer | Separate safe test routes, accessible graph alternatives | 2–3 |
| UX-14 | Native semantics plus tested accessible headless primitives | Full UI suite constrains design; custom complex primitives raise accessibility risk | Token-based components and accessibility tests | 1 |
| UX-15 | Self-hosted Inter and IBM Plex Mono; textarea and lazy code preview | Rich editor increases bundle and keyboard complexity | Structured notebook, read-only highlighting | 1 |
| UX-16 | Clear analytics, labeled tables, restrained charts | Streak-focused charts can bias goals | Evidence/denominator-aware visuals, no invented metrics | 1–3 |

## A. Experience strategy and information architecture (requirements 1–10)

### A1. Product objectives

Support four learner decisions, ordered by the next meaningful action.

| Question | Phase 1 answer | Phase 2 and later |
|---|---|---|
| What should I study today? | Time-budgeted due review plan, overflow and reasons | Mixed practice, prerequisite and deadline-aware allocations |
| Which problems should I revise? | FSRS due queue, overdue reason, mode recommendation and manual override | Same independent scheduler, richer practice alternatives |
| Which concepts have I mastered and where am I weak? | Recorded topic coverage and recall history | Assessed mastery, weaknesses, confidence, transfer and evidence gaps |
| How effective is my progress? | Measured independent recall, eligible due completion, active time, coverage | Transfer performance, mastery efficiency, goal coverage, weekly actions |

Preserve effortful recall, learner agency, truthful data provenance and explicit uncertainty. Give each screen one primary task, retain consistent labels, reveal complex details on demand, enable keyboard and touch use, and report the authoritative result. Avoid dark patterns, imposed daily streaks and gamified pressure. Prioritize clarity of the next action, actual learning outcomes and transfer over raw completion counts. Established principles include visibility of status, error prevention, recognition rather than memory, user control and progressive disclosure (R1–R2). The chosen layout and review staging are product hypotheses (J4).

| Persona / level | Primary context | First and recurring use cases | Design implication |
|---|---|---|---|
| Placement student, beginner/intermediate | Learning patterns, 30–90 minutes per day, bulk history often incomplete | Add own solves, initial quick recall, review before classes, later diagnostic practice | Contextual explanations, guided initial assessment, unassessed labeling |
| Working software engineer, intermediate/advanced | Short evening or commute sessions, variable budget | Open Today, fit a short queue, resume interrupted reviews, later interview goal | Prominent time budget, lower interaction cost, recovery on mobile |
| Competitive programmer, advanced | Large Codeforces history and many overlapping patterns | Public sync, filter by native rating, reconcile imports, deeper review | Dense table, stable filters, coverage and provenance detail |
| New DSA practitioner | Few or no solved records | Enter first solved problem, learn recall rubric, review | Empty account activation path; Phase 2 recommendations to support new practice |

### A2. Sitemap and navigation

```mermaid
flowchart TD
  P[Public welcome / sign-in] --> O[Onboarding]
  O --> T[Today /]
  T --> Q[Review queue /reviews]
  T --> PL[Plan /plan]
  T --> L[Library /library]
  T --> PR[Progress /progress]
  T --> S[Settings /settings]
  Q --> FS[Focused session /review/session-id]
  PL --> FS
  L --> D[Problem detail /library/id]
  D --> N[Notebook /approaches]
  D --> H[Submissions / review history / sources]
  D --> RC[Reconciliation]
  S --> I[Connections /settings/connections]
  I --> IM[Import /imports]
  IM --> JB[Import results /imports/job-id]
  S --> PF[Preferences and theme]
  S --> AC[Privacy / exports / deletion]
  PR --> WH[Workload and recall history]
  T --> C2[Concepts — Phase 2]
  C2 --> CE[Concept evidence / prerequisites]
  C2 --> RE[Recommendations — Phase 2]
  RE --> PE[Practice episodes / mastery tests — Phase 2]
  PL --> PE
  PR --> WR[Weekly reports / goals — Phase 2]
  C2 --> KG[Advanced graph — Phase 3]
  D --> AI[Consent-based analysis — Phase 3]
```

Primary destinations are Today, Review, Library, Plan and Progress. On desktop, show a 216–240px labeled sidebar and optional collapse; account/settings at the bottom. Tablet (768–1023px) uses a 68–80px rail with visible short labels and tooltips supplementing accessible names, expanded drawer on demand. Mobile (<768px) has Today, Review, Library, Plan and More; More opens an accessible sheet/menu with Progress, Connections, Import, Account, Preferences and, in Phase 2, Concepts, Practice and Goals. Desktop adds Concepts and Practice as Phase 2 primary sections while reports/goals stay contextual. Header contains page title/breadcrumb when useful, connection status only when meaningful, and job activity link. Routes remain accessible by deep link, including filtered list and specific job. Links provide stable URLs; actions are buttons. Keep review session and assessment in dedicated focus layout with title, remaining task context (no concealed metadata), exit and accessible assistance. A persistent navigation badge may show authoritative due count; avoid badge repetition.

```mermaid
flowchart LR
  D[Desktop sidebar] --> A[Shared route manifest]
  TB[Tablet rail / drawer] --> A
  M[Mobile bottom bar / More] --> A
  A --> T[Today]
  A --> Q[Review]
  A --> L[Library]
  A --> P[Plan]
  A --> R[Progress]
  A --> S[Settings and imports]
  Q --> F[Focused review layout]
  P --> F
  F -->|Return after acknowledgment or leave| Q
```

Progressive disclosure: show due count, next task, time and source freshness up front; open a labeled "Why this review?" panel for reasons, and Progress for history. Display novice explanation for grades and target retention inline, with expert shortcuts opt-in and discoverable. Keep frequently used filters and budget visible. Use a first-session checklist with dismissible contextual help, no forced product tour. Phase-gated navigation is absent until the corresponding backend contract is negotiated. Direct access to a gated screen returns a clear unavailable state and route back.

### A3. Learner journey

```mermaid
flowchart LR
  S[Registration via provider] --> P[Timezone / budget / retention]
  P --> B{History available?}
  B -->|Codeforces| C[Connect and sync]
  B -->|CSV or JSON| I[Preview then submit]
  B -->|Manual or first solve| M[Create problem]
  C --> L[Inspect library and coverage]
  I --> L
  M --> L
  L --> D[Today: due queue and plan]
  D --> R[Recall without answers]
  R --> G[Grade and committed next due]
  G --> H[History and progress]
  H --> D
  H -->|Phase 2| K[Mastery evidence]
  K --> U[Unfamiliar practice or test]
  U --> V[Independent checkpoint and feedback]
  V --> K
```

An activated learner adds/imports a solved problem and completes a first committed review. Returner sees today's plan and a direct resume link when known; after review, one next-task action and optional receipt details. Explain backlog without shame. A learner on a shared device can sign out and see a public page. Regular study flows progress from reviewing to later assessing independent transfer; onboarding experience level and interview goals become persisted planning inputs only when Phase 2 supports them.

### A4. Screen inventory

Route patterns below are frontend URLs; API paths are in J2. Phase flags protect future screens and lazy modules.

| ID | Screen / route | Phase | Primary action and component family |
|---|---|---|---|
| S01 | Public welcome, /sign-in | 1 | Managed sign-in or registration; AuthCard |
| S02 | Auth return/error /auth-result | 1 | Continue or retry safe provider flow; StatusPanel |
| S03 | /onboarding/preferences | 1 | Save defaults/custom values; StepForm |
| S04 | /onboarding/history | 1 | Connect, import or add manually; SourceCard |
| S05 | /onboarding/first-review | 1 | Start first available assessment; ActivationCard |
| S06 | /today (root redirects) | 1 | Start/resume next study task; PlanSummary |
| S07 | /reviews | 1 | Inspect due queue, choose mode; ReviewRow |
| S08 | /review/[sessionId] | 1 | Active recall (quick/deep/full/initial); RecallWorkspace |
| S09 | /review/[sessionId]/result | 1 | Committed next due, continue; ReviewReceipt |
| S10 | /reviews/history | 1 | Inspect history; ReviewTable |
| S11 | /reviews/upcoming | 1 | Inspect scheduled workload; WorkloadChart |
| S12 | /plan and /plan/[date] | 1 | Generate or edit current day, view past; PlanBoard |
| S13 | /plan/[date]/overflow | 1 | Inspect excluded due items; OverflowList |
| S14 | /library | 1 | Search/filter, add; ProblemTable / cards |
| S15 | /library/new | 1 | Create problem; ProblemForm |
| S16 | /library/[id] | 1 | Inspect/edit metadata; ProblemHeader / MetadataPanel |
| S17 | /library/[id]/approaches | 1 | Add/select approach; ApproachEditor |
| S18 | /library/[id]/submissions | 1 | Inspect/add authorized submission facts; SubmissionTable |
| S19 | /library/[id]/history | 1 | Review history for record; ReviewTable |
| S20 | /library/[id]/sources | 1 | Inspect provenance; EvidenceList |
| S21 | /library/[id]/reconcile | 1 | Resolve identity, fields and schedule choice; ReconcileWizard |
| S22 | /settings/connections | 1 | Connect/disconnect/refresh; SourceCard |
| S23 | /imports and /imports/new | 1 | Upload CSV/JSON and track history; FileForm |
| S24 | /imports/preview/[uploadId] | 1 | Inspect preview and submit valid rows; PreviewTable |
| S25 | /imports/[jobId] | 1 | Job result, rows, retry/cancel; JobStatus |
| S26 | /progress | 1 | Explore weekly activity, recall and coverage; MetricCard |
| S27 | /settings/profile | 1 | Change display name, provider account actions; SettingsForm |
| S28 | /settings/preferences | 1 | Timezone, retention, budget, appearance; SettingsForm |
| S29 | /settings/privacy | 1 | Beta telemetry preference, consent details, deletion entry |
| S30 | /settings/exports | 1 | Request/download export; JobStatus |
| S31 | /settings/delete and /deletion-status | 1 | Confirm deletion, private receipt; ConfirmDialog |
| S32 | /offline and route error/not-found boundaries | 1 | Reconnect/retry; OfflinePanel |
| S33 | /concepts | 2 | Taxonomy, coverage, weak/unassessed leaves |
| S34 | /concepts/[id] | 2 | Evidence, trend, prerequisites and suggested action |
| S35 | /practice | 2 | Ranked practice, feedback and acceptance |
| S36 | /practice/[episodeId] | 2 | Independent unfamiliar attempt |
| S37 | /assessment/[testId] | 2 | Safe assignment, novelty, checkpoint, aid |
| S38 | /assessment/[testId]/result | 2 | Transfer rubric, evidence and remediation |
| S39 | /plan/calendar and /plan/versions | 2 | Weekly availability, window fit, mixed plan versions |
| S40 | /goals and /goals/[id] | 2 | Experience/role, target date, readiness |
| S41 | /mistakes | 2 | Journal and recurring difficulties |
| S42 | /progress/weekly | 2 | Weekly report and next actions |
| S43 | /concepts/graph | 3 | Advanced accessible graph and prerequisites |
| S44 | /practice/semantic | 3 | Authorized semantic discovery |
| S45 | /library/[id]/analysis | 3 | AI consent, proposal review and correction |
| S46 | Adaptive tutoring, AI interviewer, extension onboarding, native app and learned optimization | Later | Separate design and release approval |

Settings sections and screen routes use stable names. Phase 1 does not persist experience or interview date; Phase 2 onboarding inserts an optional Goal & Experience step backed by its approved successor contracts. Phase 1 notebook mistakes are fields in approaches, while dedicated journal and recurring-analysis experience is Phase 2.

## B. Design system and accessibility (11–20)

### B1. Identity, typography and layout

Study Workspace uses purposeful indigo actions, slate ink, cool-gray surfaces, restrained borders and teal success. The wordmark is DSA Mastery with a small monogram. Display a compact nav, a spacious review pane and dense data tables. No decorative visual noise or redundant labels. Use self-hosted Inter (fallback system-ui, sans-serif); IBM Plex Mono (fallback ui-monospace) for code, IDs and optional time stamps. Use 16px base body/1.5, 14px table and supporting/1.5, 12px metadata/1.5, 20px H3, 24px H2 and 32px H1 desktop (28 mobile), with semantic headings independent of visual size. Use tabular numerals for time/metrics. Reading max 74ch, focus workspace 800px, content max 1280px. Spacing scale 4/8/12/16/20/24/32/40/48/64px, 12px card radius, 8px controls, 6px status badge, subtle elevations for overlays only.

| Viewport | Grid | Interaction |
|---|---|---|
| 320–479px | 4 columns, 16px margins, 12px gap | Single stack; labeled cards instead of wide tables; bottom nav plus safe-area inset |
| 480–767px | 4 columns, 20px margin, 16 gap | Two metric cards if text fits; forms remain single column |
| 768–1023px | 8 columns, 24px margin, 20 gap | Compact rail, two panels where available |
| ≥1024px | 12 columns, 32px margin, 24 gap | Sidebar; 8/4 dashboard split; primary action at start |
| ≥1440px | 12 columns in max-width region | More whitespace; limit reading width |

Use container queries for card internals, CSS grid/flex for layout; media queries 480/768/1024/1440 for shell. At 320 CSS px or 400% zoom, main content reflows. Only intrinsically two-dimensional tables/code may use a named scrollable region with text alternatives and labeled controls; ordinary tables switch to cards. Sticky chrome must never obscure focus, inputs, errors or grade buttons. Honor safe-area insets and dynamic viewport units with fallback. Touch controls target 44x44 CSS px product default, minimum WCAG 2.5.8 24x24 with its exceptions. No interaction depends solely on gestures, hover, drag or device orientation.

### B2. Design tokens

Define semantic variables at root and overrides on [data-theme=dark]. Raw palette is private to tokens; components consume semantic roles. System uses prefers-color-scheme; explicit user preference wins and may persist locally as only non-sensitive UI preference. Apply preference before first paint with an approved nonce/bootstrap and color-scheme; observe changes for system mode. Avoid theme-dependent hydration markup.

```css
:root {
  color-scheme: light;
  --font-ui: Inter, system-ui, sans-serif;
  --font-code: "IBM Plex Mono", ui-monospace, monospace;
  --text-xs: .75rem; --text-sm: .875rem; --text-base: 1rem;
  --text-h3: 1.25rem; --text-h2: 1.5rem; --text-h1: 2rem;
  --leading: 1.5;
  --space-1: 4px; --space-2: 8px; --space-3: 12px;
  --space-4: 16px; --space-5: 20px; --space-6: 24px;
  --space-8: 32px; --space-10: 40px; --space-12: 48px; --space-16: 64px;
  --radius-card: 12px; --radius-control: 8px; --radius-badge: 6px;
  --bg: #f5f7fb; --surface: #ffffff; --ink: #1f2937; --muted: #526278;
  --border: #dee4ed; --control-border: #78869a;
  --action: #4338ca; --action-text: #ffffff; --action-soft: #eef0ff;
  --focus: #4338ca;
  --success: #08776a; --success-bg: #e4f6f1;
  --warning: #92500a; --warning-bg: #fff4df;
  --danger: #b42338; --danger-bg: #fce9ec;
  --neutral: #526278; --neutral-bg: #edf1f6;
  --info: #2456a5; --info-bg: #e8f0ff;
  --overlay: rgb(15 23 42 / 55%);
  --shadow-panel: 0 6px 24px rgb(15 23 42 / 12%);
  --motion-fast: 120ms; --motion-normal: 180ms;
  --retention-due: var(--warning); --retention-overdue: var(--danger);
  --retention-unassessed: var(--neutral); --retention-reviewed: var(--success);
  --difficulty-easy: var(--success); --difficulty-medium: var(--warning);
  --difficulty-hard: var(--danger); --difficulty-unknown: var(--neutral);
  --mastery-unassessed: var(--neutral); --mastery-beginner: var(--info);
  --mastery-developing: var(--info); --mastery-proficient: var(--success);
  --mastery-advanced: var(--action); --mastery-mastered: var(--success);
}
[data-theme="dark"] {
  color-scheme: dark;
  --bg: #121a26; --surface: #1d2938; --ink: #e8eef7; --muted: #b0c0d4;
  --border: #3c4b61; --control-border: #8496ad;
  --action: #b9b6ff; --action-text: #121a26; --action-soft: #313353;
  --focus: #b9b6ff; --success: #74dfc2; --success-bg: #173c38;
  --warning: #f5c675; --warning-bg: #49391d;
  --danger: #fda4b0; --danger-bg: #4e2937;
  --neutral: #b0c0d4; --neutral-bg: #29394b;
  --info: #9bc0ff; --info-bg: #203b61;
  --overlay: rgb(0 0 0 / 65%); --shadow-panel: 0 6px 24px rgb(0 0 0 / 40%);
}
:focus-visible { outline: 2px solid var(--focus); outline-offset: 3px; }
@media (prefers-reduced-motion: reduce) {
  :root { --motion-fast: 0ms; --motion-normal: 0ms; }
  html { scroll-behavior: auto; }
}
```

Status color always paired with explicit text/icon, not used as a rank by itself. Distinguish due, overdue, unassessed and reviewed. Native difficulty band and FSRS memory difficulty are separately labeled (no normalized bar in MVP unless band available). Mastery level names use CM: Not Yet Assessed, Beginner, Developing, Proficient, Advanced, Mastered; include scale, confidence and evidence. Activity states pending, active, completed, skipped, deferred, stale use distinct icon/text; completion and success are separate. Source badges source-confirmed, user-asserted, unknown, conflicting are provenance, not difficulty. Chart series use solid/dashed/pattern, direct labels and legend. Focus contrast ≥3:1 relative to adjacent surface; decorative border may be subtle, use control-border for input boundaries; verify hover, disabled and forced-colors styles separately. Check text 4.5:1 normal, 3:1 large; essential graphics/nontext 3:1. Token contrast spot checks and caveats in J6.

### B3. Reusable components and interaction contract

| Component | Anatomy / variants | States and behavior |
|---|---|---|
| Button/Link | Primary solid, secondary outline, tertiary text, destructive solid/outline, icon+accessible name; sm/md/lg | Idle, hover, focus, pressed, pending, disabled; pending retains label+spinner, blocks duplicate submissions; actual link semantics for navigation |
| Field/TextInput/Select/TextArea | Visible label, helper, value, optional/required, validation message; tokens | Dirty, valid, invalid, disabled, readonly, submitting; autocomplete for identity; preserve invalid value; aria-describedby and aria-invalid |
| Checkbox/RadioGroup/Switch | Native controls or proven accessible primitives, group legend | Use grade radio group, theme selector, permissions; switch for persistent preference with accessible name/state |
| Dialog/ConfirmDialog/Sheet | Heading, body, cancel/confirm footer; desktop modal/mobile dialog sheet | Focus initial safe target, contain focus, Esc closes if safe, restore invoker. Destructive action explicit; pending outcome and error remain visible |
| Menu/Popover/Tooltip | Label and item list, supplementary tooltip | Menu keyboard per APG; tooltip available by keyboard/touch and dismissible; important information inline |
| Tabs/Disclosure | Buttons with aria-expanded or proper tab roles | URL route links for page tabs; keyboard arrow only for true tab widgets; no hover-only |
| Card/MetricCard/PlanSummary | Heading, primary value and labeled unit, period, coverage, link | Empty, skeleton, partial, stale, error, ready; null shown as “Unavailable” or “Not yet assessed” |
| Badge/StatusPill | Icon + text; grade, source, difficulty, review, mastery, job status | Full name and reason where needed; static unless actually clickable |
| Table/ProblemTable/ReviewTable | Semantic header/scope, sortable column button, captions, cursor next/previous stack | Loading, no results, error, partial data; mobile cards with label/value; no aria-grid unless complex grid behavior implemented |
| FilterBar/Combobox | Search, active filters, clear, sort, mobile filter sheet | Debounce 250ms proposal, abort superseded GET, reset cursor on change, protect typed query from race |
| JobStatus | Status, counters, time, safe error, retry/cancel | Queued, running, retry_wait, succeeded, partial, failed, canceled; indeterminate when total unknown |
| Notification | Inline status/banner/toast, action link | Nonurgent polite live region; errors assertive sparingly; actionable errors persist, toasts never sole copy of grade/result |
| Skeleton / EmptyState / ErrorPanel | Stable geometry, text alternative, retry/CTA | aria-busy for loading region; no false zero; retry specific failed widget |
| CodeBlock/CodeEditor | Language label, plain text textarea, lazy highlighted read-only code, copy | Escaped code, keyboard/tab insertion optional with explicit escape, wrap or scroll; no execution |
| ReviewRow/ModeSelector/RecallWorkspace | Title, due reason, mode, estimate, separate recommended/actual; concealed prompt, grade radios | No notebook/topics/solution payload before logged reveal; stage actions in F |
| PlanBoard/PlanItem/OverflowList | Time totals, order, reason, actual mode, carry/manual/terminal state | Keyboard Move up/down alongside optional drag; explicit edit/save, protect terminal state and conflict |
| EvidenceList/Provenance/SourceCard | Source, observed date, value, coverage, verification; expandable evidence | Distinguish unknown/partial/unavailable; no metadata leakage in assessment |
| Chart/Heatmap | Figure title, period, direct labels, values and table view | Null gap, uncertainty, accessible alternative; no animation required |
| FileForm/PreviewTable | Labeled file input, platform, format, totals and row detail | Validation, cancel, retry, applied/duplicate/rejected/reconciliation |
| StepForm/ActivationCard | Short stages, progress, Save and continue/Later | Preserve navigation and saved server prefs; no invented persisted onboarding state |

### B4. Accessibility implementation and design standards

Target WCAG 2.2 AA across page states and device widths [R3–R4]. Native HTML labels, landmarks, heading hierarchy, skip-to-content, aria-current, form autocomplete, accessible names for icon controls and a visible focus ring. Focus route heading after navigation where appropriate, restore row opener after dialog, focus error summary after invalid submit and link to each invalid field. Keep focus during background updates. Use aria-live polite for acknowledged import counters and review saved; reduce repeated announcements. No flashing or automatic time limit due to estimate; actual server timeout is disclosed with recovery. Respect reduced motion, no drag-only order controls (2.5.7), full keyboard path, no focus trap outside dialog, minimum targets, contrast, zoom, reflow, text spacing, status announcements (4.1.3), consistent help (3.2.6), redundant entry (3.3.7), accessible authentication (3.3.8) including provider sign-in evaluation and password manager/paste support where applicable. Grade labels read independent rationale. Chart summaries are text/semantic tables and all series distinguishable without color. Test screen reader/keyboard/touch/zoom/motion/forced-colors. Use accessible alternatives for upload/drop zone, chart tooltips and graph exploration.

## C. Identity, onboarding and accounts (21–29)

### C1. Authentication and activation

Public sign-in page offers “Continue to sign in or create an account” to GET /api/v1/auth/login with validated relative return_to. Managed provider handles credentials, enrollment, verification, recovery, linking and MFA according to chosen provider. FastAPI verifies callback, maps issuer+subject to immutable user ID, sets secure HTTP-only SameSite session cookie and 303 safe app redirect. Never accept coding handle as identity. First entry checks /me and /preferences, offers progressive setup and derives empty account from authoritative dashboard/library. Returning learner goes to Today or valid intended route. Provider choice and exact recent-auth/CSRF bootstrap remain implementation dependencies, HLD A06. Provider errors show safe message with restart and preserve only safe same-site return path.

Step 1 preferences: timezone suggested from Intl resolved IANA timezone, confirm; defaults 1800 seconds/day, 0.90 target. Suggested retention range 80–95%; server validates supported bounds. Budget positive integer seconds (60–86400), use presets 15/30/60/90 min and custom, inclusive validation; display unit and explain estimates. Persist PATCH preferences with ETag. Retention target applies prospectively on next grading; show current versus applied setting if different, no immediate reshuffle. Locale defaults from browser; time zone is explicit preference. Phase 2 adds optional self-reported experience/goal, role curriculum, target date, weekly time preferences, multiple windows through proposed contracts; explain these guide recommendations and never prove skill. In MVP if asking learner goals/experience would be useful, defer input or simply explain future options. No unsupported preference fields.

Step 2 source or manual start: show three SourceCards driven by GET /platforms. Each explains available mode, covered fields, permitted history, last update, privacy. Codeforces connect public handle and next sync, no API keys; manual entry/import also available. LeetCode and CodeChef manual and CSV/JSON available; offer authorized connect only if capability explicitly enables it. No scraping/credential sharing or assumption of native export. Connect uses POST profiles, return authorized URL only if permitted and safely validated; initial job displayed; learner can continue while running. Disconnect confirms records remain, DELETE profile with If-Match. Show status and retained data on error. See C2.

Step 3 first assessment: if live solved item due, offer "Start first review" via due queue/session owner. If no solved items, guide to add solved record with minimal title/ID-or-label/platform/status, or import. Attempted/unsolved records remain visible, no false adaptive eligibility. Historical unknown date remains null, initialization estimated, not a memory estimate. Learner can skip onboarding and return from empty dashboard, and saved values derive from server. Intro grade help can be dismissed without affecting assessment. Activation when first recorded solve receives committed review; telemetry event after authoritative result only.

```mermaid
stateDiagram-v2
  [*] --> Public
  Public --> Provider: sign in or register
  Provider --> Authenticated: callback success
  Provider --> Public: cancellation / failure
  Authenticated --> Setup: new or empty account
  Authenticated --> Today: returning
  Setup --> Preferences
  Preferences --> History
  History --> Today: import / add / skip
  Today --> FirstReview: eligible solve
  FirstReview --> Today: committed grade
  Authenticated --> Public: expiry / logout
  Today --> Public: expiry / deletion / logout
```

### C2. Connection/import workflow

| State | UI and recovery |
|---|---|
| Capability unavailable / manual | Explain source access, provide manual entry and CSV/JSON template. No disabled fake Connect button. |
| Connected / awaiting | Public account handle, permitted coverage, queued status and latest committed data. |
| Queued / running | Poll safe job; show counts seen/applied/duplicates/rejected and indeterminate total for remote unknown. |
| Fresh | last_success_at and coverage separately; target 30 min for eligible automatic sync, subject to quota. |
| Partial / backfill | Known field/history scope, observed bounds and timestamps, latest update and backfill. History dates are observed bounds, continuity unknown. |
| Retry_wait / delayed | Safe reason and available_at, respect Retry-After; allow manual refresh only within provider rules. |
| Failed / canceled / partial | Retain successful records, prior last success; targeted retry eligible recoverable rows/job; cancel request may be pending; no rollback of already committed records. |
| Disconnected / reauthorization | Retained records and coverage; reconnect only supported capability; authorized flow later. |

Import screens: choose platform, CSV or JSON; download versioned documented template packaged from approved format. Provide platform, stable external_id or private label/URL, required status and optional date, difficulty, topics/patterns, submission/approach fields. Use documented UTC/date precision; unknown remains unknown. Show proposed 10 MiB/10,000 row constraints after backend verification; validate file type/size locally and untrusted rows on server. POST /imports/preview multipart with key, result totals sample rows/warnings/upload_id/expiry, no library writes. Review valid/invalid/duplicates/reconciliation including row safe details. Correct file and re-preview; explicit apply_valid_rows true with upload_id and key. 202 job Location; import result /rows cursor and outcome filter; show partial committed data, reconciliation route and retry. Upload preview response is held in memory; on refresh if preview cannot be recovered through MVP read contract, explain select/re-preview (never silently apply). Do not store file/payload in browser storage. Distinguish duplicates of same stable provider identity from manually provisional collisions and same-topic cross-platform problems. No auto merge across providers. Preserve notes and histories. User can inspect source record conflicts and choose schedule in E5.

### C3. Settings and data ownership

- Profile: display name and safe provider identity info via /me, edit with ETag; sign out POST /auth/logout + CSRF. Provider-specific recovery/link/unlink through managed provider, never raw credentials in PWA.
- Preferences: timezone, retention, study budget, appearance (safe local UI preference), beta_metrics_enabled with explanatory scope. No additional backend personal profile fields in MVP. Phase 2 goal/experience APIs, Phase 3 AI purpose consent controls.
- Privacy: describe managed identity, connection coverage and personally supplied notes/code, account-scoped access, opt-in beta measurement, export and deletion; use clear consent language; avoid hidden metadata to telemetry.
- Export: select JSON v1, submit and poll job then list ready artifacts, size / expiry and same-origin authenticated download. Pending 409, expired 410 -> request new export; no cache. Use backend snapshot with evidence/status distinction. Never include secrets. 
- Delete: irreversible confirmation dialog from settings, show record erasure, job cancellation, provider cleanup/unlink, documented backup aging; requires recent login and explicit confirm:true, operation key. 202 deletion acceptance revokes sessions immediately. Present opaque receipt once, optionally copy with explicit action; keep bearer in memory and allow user paste in receipt screen, no query string/localStorage/log. GET /account/deletion-status bearer coarse accepted/processing/completed/expired only. On lost response do not issue repeated destructive requests blindly; present safe provider reauth/status recovery support, clarify receipt may be unavailable. After acceptance clear private cache, drafts, session and redirect public receipt screen; no identity details. Backup suppression/recovery retention is infrastructure gate.

## D. Dashboard and learning overview (30–38)

### D1. Widget hierarchy and responsive behavior

Today uses server-authoritative dashboard and current-day plan summary; lazily fetch independent detail cards. Initial display as below. The code prototype contains the representative polished layout. Use the full plan response to show plan items, fetch safe problem summary for displayed rows only (bounded parallel requests, no notes). GET /plans/today 404 PLAN_NOT_GENERATED is a meaningful empty state. Do not create automatically in GET, prefetch or page render; user chooses Generate plan with current budget.

| Priority/widget | Data and behavior | Mobile arrangement |
|---|---|---|
| 1 Next action and plan summary | Active/resumable session when known, otherwise next valid pending item or highest due queue; primary button starts correct owner action. Show budget, completed estimated, pending estimated, remaining, actual completed time. | First full-width card |
| 2 Today task preview | Top 3–4 plan rows with title, mode, reason, minutes and manual/carry; if no plan generate, if no due action show next upcoming review/add solved record. | Stacked rows, Plan link |
| 3 Workload | due_count, overdue_count, unassessed_due_count, upcoming_count; distinguish whole queue vs overflow; due includes unassessed, so don't sum categories. Upcoming buckets current known schedule. | Compact metric tiles |
| 4 Independent recall | GET /progress/reviews period and mode breakdown. numerator/eligible denominator, response coverage, skips/ungraded, timing if available. Label self-reported. | Single metric with details link |
| 5 Library coverage | recorded solves with source_confirmed, user_asserted, unknown_verification, conflicting; attempted/unsolved separate; stored count per source. | Summary and source list |
| 6 Recent learning activity | Current local week, recorded dated solves, verified dated solves, graded reviews, skips. Unknown dates count below chart; no fabricated dated activity. | Chart plus table disclosure |
| 7 Topics and source status | Topic recorded count, confirmed count, untagged, native rating observed date, actual field/history coverage. Tags overlap; no sum-as-total. | Progress > Coverage |
| 8 Phase 2 mastery/actions | Assessed leaves, mastered count, confidence/coverage, weak vs insufficient evidence, safe next actions and interview countdown if goal configured. | After current tasks, prominent Concepts path |

MVP users can expand/collapse secondary information and safe local display preference if needed; consistent priority is fixed. No saved draggable dashboard layouts until evidence supports an additive preference contract. On wide screen plan gets 8 columns, workload/coverage right 4. Mobile uses next action, task preview, workload, recall, coverage, activity, topics in meaningful order. Preserve DOM order and avoid visual reading order mismatch. Skeletons approximate size. Empty account shows Add solved problem/Connect/Import; no due queue says nothing currently due, provides upcoming dates; unknown source rating shows Unavailable, manual history has last import and explicit no automatic coverage. Partial widget failure isolate retry, retain prior data as stale with timestamp if in memory; never show stale outcome as confirmed mutation. Use source freshness distinct from fetch timing. Session expired goes to sign-in with safe return. 

### D2. Analytics

Progress route period selector local date range max 90 days; modes and breakdowns if supported. Default current learner-local week. Use grouped bars for daily activity, line or points for comparable recall periods only with denominators and gaps, workload stacked or grouped bars distinguishing scheduled counts and estimated minutes on separate units. Chart caption states selected time window, data source, measurement as of/freshness, number of eligible reviews and unknown observations. Null rates with zero denominator show “Not enough reviews”; 0 of positive denominator shows 0%. Independent recall rate = successful independently reported eligible graded due reviews / all eligible graded due reviews; response coverage = independent observation replies / eligible graded due reviews, display separately. If graded count is higher (early/non-due reviews), label it. Reveal details include mode/difficulty comparisons and median active seconds where available; missing timing excluded and described. Historical dates unknown contribute to recorded solves but omitted from dated totals. No analytics charts imply mastery in MVP; planned workload is current schedule projection, not prediction of future grades. Phase 2 compare assessed score only same comparable model/version, emphasize confidence and corrections; show evidence freshness.

## E. Problem library and notebook (39–49)

### E1. Library navigation and data

Desktop table columns Title + source ID, platform, status, verification, provider difficulty native value plus normalized band when known, topics, next review and updated date (as responsive space permits). Primary title link to detail; row action menu for edit, start review only if eligible and reconciliation. Mobile card provides title, source, status, verification, difficulty and due label. Never infer verified from status. A solved user assertion may schedule; a confirmed accepted submission can establish source confirmation. Topics/patterns are available in library but hidden in recall. Label unavailable field as unknown/unavailable according to ResolvedField.availability and origin.
 
Filters reflect supported q, platform, status, verification, difficulty_band, topic, pattern, due, sort updated/title/due in URL (avoid sensitive free text exposure in analytics/logs; if free-text query may contain private notes, restrict to title/ID and suppress logging/referrer). Cursor and limit opaque, default 50 up to 100. Search debounce aborts previous query. Reset paging on filter/sort change. Next/Previous via ephemeral cursor stack; current page can change while source sync applies, show updated data, no exact total unless API provides one. No arbitrary page jump or static total; load more is accessible with focus preserved. Empty filter state explains filters and clear action. Search result stale on mutation invalidation; open detail via stable ID; 409 MERGED_RESOURCE navigate explicitly to survivor_id and show merged history. 409 PROBLEM_EXISTS offer existing record instead of creating duplicate.

### E2. Detail and creation

Header title, platform, stable/provisional identity, source link, solved status/verification, native difficulty, metadata freshness, due/initialization. Tabs Overview, Notebook, Submissions, Reviews, Sources (route links). Overview shows fields and provenance (canonical/source/manual/override/unknown), observed timestamp, conflicts and count of stored submissions/approaches with coverage. Source link validated http(s) approved provider and external safety rel=noopener/noreferrer. If link missing label unavailable; do not fetch protected statements. Create form platform, external ID or title/URL private provisional, required status, optional solved date precision, difficulty, topics/patterns. Manual assertions labeled. Edit metadata uses PATCH overrides, allowed typed values, clear override to restore underlying resolved fact, clear_status_override distinct from status. Can't edit canonical identity through normal PATCH; use reconciliation. If change solved status impacts schedule, confirmation explains backend update/suspension and retained review evidence; invalidate due, dashboard, problem and plan after committed update. No UI creates client-side schedule.

### E3. Personal notebook

Approaches list and detail with kind original/alternative, label, explanation, code, language, time and space complexity, observations, mistakes, edge cases. One original association according to server rules, multiple alternatives individually. Form groups Reasoning, Implementation, Complexity, Mistakes/edge cases; save explicitly rather than per keystroke. Draft in component memory; before leaving prompt when dirty, offer stay/discard/save (save requires online ack). On large code textarea, accessible label, line wrap toggle, copy saved snippet with explicit feedback, optional read-only lazy syntax highlight using escaped text. Language selection from supported values or learner label per contract, fallback plain text. No execution or judge. Save response ETag and invalidate approach list/count. Delete approach confirmed with If-Match and no history fabrication; review event retains original observation. If stale, get current record, compare changed fields with local draft, preserve unsaved text, allow choose field values and resubmit new If-Match. Discard and reload explicit.

### E4. Evidence and history

Submissions list verdict, timestamp, language, source provenance, verification and available code only on explicit tab load. POST manual submission fields supported by contract, user supplied remains assertion; ensure no source code requested automatically. Unknown available historical totals treated as stored count. Review history uses /reviews/history problem_id, grade/mode and dates, shows grade, due eligibility, independent observation, hint/reveal, recommended vs actual mode, duration, reviewed/next due and model config details. Null is unanswered/unknown, never inferred. Use recall trend from actual independent reviews with denominator; scheduler estimates clearly “Estimated recall”, null until first graded review, applied/current target distinction. History includes merged aliases with lineage. Source tab uses observed_at and occurred_at dates, typed observations and manual override labels; distinguish source freshness and known dates.

### E5. Reconciliation and sync

Open preview GET /problems/{id}/reconciliation?external_id=... for provisional same-provider candidate. Show source identity and candidate version. Two-column compare desktop, labeled stacked cards mobile: field conflicts with explicit per-field choices, original approach choices, both schedule candidates' due/init/graded count and versions; chosen schedule explicitly required when server indicates. Preserve historical events and explain selected live FSRS state carries forward without merging model values. User confirms after preview; POST reconciliation with If-Match, key, candidate_version, chosen_schedule_problem_id, field_choices, original_approach_id when applicable. On stale version or unavailable candidate, reload preview and require re-confirmation; never repeat with changed payload under old key. On success navigate survivor, refresh aliases, plan/due/metadata, show retained history. An import row requiring reconciliation links here; if no valid candidate or mismatch, guide correct external identity. Imports, jobs and platform coverage in C2; failed sync cannot erase valid records.

## F. Retention and revision UX (50–63)

### F1. Due queue and selection

/Reviews uses server due order sort=priority default (alternative due), filter type all/estimated/reviewed, platform and cursor. Row title, source, due date/time or first assessment, overdue duration and priority_reason, recommended mode and estimated seconds. Review count, overdue count and unassessed count from server backlog. Explain urgent established reviews and 25% automatic assessment reserve when possible. Initial history remains due but unassessed until explicit grade. No artificial schedule spreading, no client priority computation. Start modal shows mode recommendation, estimated minutes and override quick/deep/full. Why recommendation text based on safe server fields/reason and documented engine policy, avoid asserting unavailable detail. Planner can propose shortened mode where capacity fits and learner accepts; show recommendation and actual chosen mode separately. Override at start (POST review-sessions optional mode), plan override separately via Plan PATCH. No in-session mode PATCH: if open and wants a change, explicit skip then fresh start. Skipped state leaves due unchanged.

### F2. Focus workflow and concealment

```mermaid
flowchart TD
  A[Due queue or plan] --> B[Choose mode]
  B -->|Start with UUID key| C[Owner creates session]
  C --> D[Prompt only: title, URL, difficulty, instructions]
  D --> E[Recall or reimplement privately]
  E --> F{Assistance?}
  F -->|No| G[Independent observation and grade]
  F -->|Hint / reveal| H[Acknowledge assistance consequences]
  H --> I[Record assistance server-side]
  I -->|Reveal response only| J[Personal approaches shown]
  I -->|Hint reported| K[Assistance badge]
  J --> K
  K --> G
  G --> L[Submit same operation key / pending]
  L -->|Committed| M[Receipt: grade, actual mode, resulting due]
  L -->|Response uncertain| N[Read session / retry same key]
  N --> M
  N -->|Open valid| L
  L -->|Stale or conflict| O[Refresh queue / explain]
  D -->|Skip| P[Skip acknowledged; no grade]
  M --> Q[Next task or Today]
```

Focus route fetches only GET /review-sessions/{id} after POST start. No notebook, submission, topic/pattern tag revealing approach, source metadata, past grade, earlier feedback, code or explanations in HTML/RSC payload, prefetch, cached data, links' accessible names or analytics. Clear related sensitive query observers and avoid prefetch on focus navigation. Prompt uses only approved fields; source platform link opens safe external tab, warning to read problem statement only; outside assistance is learner reported. Scratchpad local memory (no persistent notes or background writes) with mode-specific prompts. User may enter nothing for verbal recall, and active duration optional. No AI or generated hints in MVP. “Record hint used” is explicit self-report, not a hint generator. “Reveal my notes” confirms this records assistance and disables Good/Easy/independent true, encourages completing independent recall first; POST assistance kind notes_reveal with key, never display notes until acknowledgment. Returned approaches empty means no saved notes. Display irreversible assistance state on reload; a recovered notes reveal retry uses same key, or explicit new reveal if needed and permitted. No reveal shortcut accidentally triggered. In Phase 2 assessment, additional checkpoint policy applies (H).

| Mode | Prompt and interaction | Estimate, learner feedback |
|---|---|---|
| Quick recall | Recall algorithm, complexity and central reason it works; private scratchpad optional | 2–3 min, default 180s |
| Deep recall | Derive algorithm/pseudocode, invariant/recurrence, complexity and representative edge case | 5–10 min, default 600s |
| Full revision | Reimplement from scratch in external editor/platform or memory scratchpad, think through tests and complexity | 15–30 min, default 1800s; no judge; optional after-grade notebook edit |
| Initial assessment | Same quick/deep/full prompt chosen; context “first assessment, historical solve” shown in queue/start, no fabricated recall percentage | Quick default, grade initializes assessed state; unassessed backlog remains visible |

Mode estimate is forecast, not completion deadline. Timer optional, active only while learner chooses engaged session; pause on explicit leave, visibility loss, external editor may require explicit active-time adjustment/reported timing where permitted. Avoid counting paused hidden duration automatically; if unknown active_seconds=null. Validate nonnegative integer within server elapsed ceiling plus 2s; server time authoritative. Mode range is estimate, actual can exceed. Open session expiration is 24 hours since started_at (see F4; backend validates), disclose on recovery where known.

### F3. Grade, independence and committed next review

Grade selection uses radio group with rubric, explicit independent observation yes/no/prefer not answer (nullable). Default no selection; no keyboard shortcut grades without confirmation. Grade submit enabled only valid combination, one request pending. If user reported notes/hints, preserve monotonic flags, provide assistance-limited choices.

| Grade | Rubric | No hint/reveal | Hint/reveal |
|---|---|---|---|
| Again | Core approach could not be recalled | independent false or null | false or null |
| Hard | Substantial effort or limited prompting | true/false/null consistent with actual observation; report outside assistance separately | false or null |
| Good | Independent recall with ordinary effort | true or null | unavailable |
| Easy | Fluent independent recall | true or null | unavailable |

Feedback payload grade, independent_recall and optional active_seconds, same key for retries. Do not estimate grade intervals on client; authoritative response event, revision_state snapshot, result status and plan linkage. Receipt displays grade, observation source self-report, hint/reveal, actual/recommended mode, duration if available, committed resulting due date/time localized, model target used and next action. Explain “Your next due date was scheduled from this review and your applied retention target.” If changed target after receipt, distinguish applied vs current; current schedule GET problem/queue may have advanced. Replayed completion snapshot remains historical. “Saved” only after commit or recovered terminal result; invalidate dashboard, current plan, due/upcoming, problem/review history and recall analytics. No score for ungraded skip. Completion of linked item from server event, other pending tasks reconciled by owner. A review with notes revealed before completion cannot claim independent even if earlier recall occurred, conservative MVP rule.

### F4. Session states and recovery

```mermaid
stateDiagram-v2
  [*] --> Opening
  Opening --> Open: owner ack
  Opening --> Unknown: response lost
  Open --> Open: acknowledged hint/reveal
  Open --> Pending: submit grade
  Open --> Leaving: pause/exit
  Leaving --> Open: resume same valid id
  Open --> Skipped: acknowledged skip
  Pending --> Graded: owner commit
  Pending --> Unknown: timeout/network
  Unknown --> Pending: same key and unchanged feedback
  Unknown --> Graded: recover receipt via GET session
  Unknown --> Open: owner says still open
  Open --> Stale: competing grade/merge/state change
  Pending --> Stale: conflict
  Open --> Abandoned: server expiration
  Graded --> [*]
  Skipped --> [*]
  Stale --> [*]
  Abandoned --> [*]
```

Client state Pending/Unknown/Leaving are UI states, not extra database/API enums. Backend session states open, graded, skipped, abandoned, stale. On pause/leave keep active session open, warn memory-only scratchpad may be lost on navigation/reload, offer return to same session ID. Existing route and any currently open in-memory session can resume across navigation; after reload use URL/history/deep link. MVP has no list-open-sessions API or durable local private storage; if route lost, use due item to start fresh with owner concurrency rules and explain earlier attempt may remain open until expiry. Do not mark abandoned client-side. Skip with optional reason/duration and key, await ack; no advance schedule. Session opens can coexist against the same base version; first committed grade wins, competing sessions become stale. If response lost after commit GET session returns original event, retry same key with frozen payload or same-session terminal equivalence. No new idempotency key for uncertain mutation; changed grade after committed conflict requires new deliberate session if eligible. If key/session start response lost and no id known, retry exact same key while retained; if reloaded with key lost, no durable client queue, show recovery by queue/status and start only as explicit new action. Backend uniqueness prevents multiple grades per state version. 

| Condition | User copy and action |
|---|---|
| Network lost before/during grade | “Connection lost. Your review has not been confirmed.” Keep payload in memory, retry same key or check session on reconnect. |
| REQUEST_IN_PROGRESS | “Saving is still in progress”; wait/recheck with same key. |
| STALE_REVIEW / competing session | “This problem’s schedule changed on another device. Your feedback was not applied.” Refresh current state and offer new eligible session; no merge of grades. |
| REVIEW_ALREADY_GRADED | Show committed receipt if retrievable, explain conflicting selection. |
| INVALID_RECALL_GRADE | Put error adjacent to invalid radio/group, keep draft; update flags from owner session if needed. |
| 401 | Show session expired, retain only memory while reauth feasible, avoid credential storage; after sign-in verify identity and refetch owner state. |
| Timeout / abandoned | Explain session expired; no grade, offer eligible new session and refresh queue. |
| Merge/unsolved/suspended | Resolve survivor or explain ineligible; refetch due and plan. |
| Repeat failures | Show supportive recommendation for deep/full assessment, derive from engine policy, explain relearning due, encourage revisit reasoning/edge cases, optionally note remediation after grade. No punitive streak, false completion or artificial postponement. |

### F5. History and forecast

Upcoming workload uses GET /reviews/upcoming days 1–90, current learner timezone, daily counts and estimated_seconds, overdue/unassessed separately. MVP known scheduled workload as-of read, forecast changes after grade/import/timezone. Chart text/table and raw counts, minutes separated; no long-horizon invented FSRS probability curve. Optional per-problem estimated recall where provided; no estimate for unassessed. Phase 2 planning forecasts separately scenario projections and ranges, not fixed promises. Review history filters and timestamp/grade detail in E4.

## G. Daily planning and study optimization (64–76)

### G1. MVP current-day plan

Plan header local date/timezone, budget preset/custom and manual Edit, generation state/version. GET /plans/today -> plan or PLAN_NOT_GENERATED; POST /plans with local_date default and budget_seconds creates one persistent plan, 200 equivalent on existing intent. Past dates read-only UX; unsupported future optimization reserved Phase 2. Show completed_estimated_seconds, pending_estimated_seconds, remaining_budget_seconds and actual_completed_seconds separately; budget arithmetic and overflow authoritative from API. Budget is planned capacity, actual time may exceed; do not equate actual with estimates or hide missing timing. If no plan, explain retention-first; create explicit. Plan item status, title mapped from safe owned problem metadata, order, recommended/actual_mode, estimated_seconds, manual_override, carried_from_id, reason, version, completed_event_id if relevant. Use follow-up bounded summary reads, batched response additive suggestion only if measured needed. A plan task completes via owner review grade with matching plan_item_id; no finish checkbox that fabricates outcome. Terminal items retained.

Allocation explainer: urgent established due reviews take precedence; reserve 25% of automatic study capacity for first historical assessment when possible per RE/DP, use the owner reason and actual allocation; estimated and reviewed queues visible, remaining tasks overflow. Preserve manual choices, carry lineage and existing terminal work. Mode shortening selected by owner planning policy and learner override; MVP no persisted standalone lock or calendar windows fields. Manual override acts as protected choice per DP policy; show “Manually set” and avoid calling it explicit lock. Time estimation is owner output based on recent eligible mode observations/default. Include unassessed backlog count and explain estimates may differ from actual.

### G2. Plan interactions

| Action | UI behavior and contract |
|---|---|
| Generate | Budget choice editable before POST /plans, key; show feasibility and result |
| Edit budget | Input positive seconds, display minimum/maximum and current total; PATCH /plans/{date} If-Match for budget and item changes together |
| Add eligible manual due task | Choose from due/overflow, select mode/estimate/order, PATCH action add problem_id; duplicate/unfit owner conflict. No unsolved/noneligible manual plan activity in MVP. |
| Reorder | Move up/down buttons, optional pointer drag with keyboard equivalent, one atomic PATCH position changes; mark manual override, confirm order after ack |
| Change mode / estimate | Show recommended vs actual, update allowed actual_mode/estimated_seconds fields, manual override persists; estimate distinct from actual timing |
| Defer / restore / skip | Explicit item action; due state remains open unless graded. Restore only eligible and capacity-valid; skip from plan leaves scheduler untouched |
| Start/resume | POST review-sessions with plan_item_id and chosen actual mode, link to owner outcome; active anchors protected |
| Regenerate | POST /plans/{date}/regenerate budget optional, key and ETag; explains completed/manual preserved, remaining auto work reallocated |
| Overflow | GET /plans/{date}/overflow, server count/estimate and eligible due items; explain outside today's allocation and due still present; offer adjust budget/defer/add if capacity |
| Carry-forward | Display original date/reference when available, revalidate owner due status; no duplicate completed work or silent due date change |
| Complete / interrupted | Update via grade receipt, refetch plan; time spent from owner actual. On interruption show resume/replan and explicit regeneration after budget/work change |
| Capacity conflict | Show server conflict detail and protected/minimum allocation, preserve pending edits, choose increase budget or explicitly defer movable item, refetch/retry with ETag |
| Concurrent edit | 412 compare current and local proposed changes, reapply chosen compatible intent against new version; preserve manual, active, terminal and lineage |

No automatic plan overwrite on every keystroke or focus. Multiple review sessions can occur over same day; MVP tracks owner review duration and links, does not persist study session windows, weekly availability, explicit lock/unlock, predictive calendar or automatic replan. After interruption or completion, offer “Refresh remaining plan” and owner explicit regenerate with acknowledged result. One local date per plan; on midnight or time zone change fetch new current date, prior day link as historical; do not silently reassign an active session's date. Known backlog view supports window of upcoming workload from /reviews/upcoming, no weekly budget commitments or scenario forecast in MVP. Overcapacity message suggests adjust within available choices, avoid shaming learner.

```mermaid
flowchart LR
  A[Budget / due queue] --> B[Generate plan by owner]
  B --> C[Plan plus overflow]
  C --> D[Inspect reasons / edit]
  D --> E[If-Match patch or regenerate]
  E -->|Ack| C
  E -->|Conflict| F[Reload, compare, explicitly resolve]
  F --> D
  C --> G[Start owner session]
  G --> H[Owner result]
  H --> I[Refetch plan and capacity]
  I --> C
```

### G3. Phase 2 mixed planning, forecasts and interviews

Use DP planning.v2 additive /plans/{date}/activities for unified mixed projection. Keep legacy /plans revision-only. Phase 2 client uses mixed endpoints for all mixed edits, not revision-only remaining capacity as unified headroom. Items discriminated revision/practice/diagnostic/mastery_test. Display revision nested exact PlanItem, practice intent and safe reason, opaque mastery test title only until CM authorized start. Preserve owner reference, versions, carry, manual, explicit locked status and window_id, protected active tasks. Accept recommended activity through AR/CM as appropriate, no client ranking or completion.

Weekly calendar floor plan uses rolling 7 days of advisory forecast plus per-date budget/rest day/ordered available windows from /study-calendar. Validate nonoverlapping windows/server contiguous fit for nonpreemptive test; show conflict for rest-day or shrinking window with protected work. Display current-day committed plan distinctly from future scenario forecasts. Planned, actual, execution_remaining_seconds, timing completeness and additional headroom separate. Weekly budget and projected scenarios include expected and conservative estimates, ranges/assumptions, as_of, horizon, stale indicators; use accessible bands and table values, no artificial precision. Use /study-sessions create/pause/resume/end/abandon and link existing owner activities for multiple sessions. Elapsed time is measured owner activity, not a guessed aggregate. 
User-initiated generation, optional opt-in event-triggered replanning and safe result diff with preserved manual tasks/versions. Scenario forecasting durable async when expensive, use jobs poll. Version history compare budget/order/reasons/lineage safe from test data disclosure. Explain optimizer status and objective only if public safe; no raw target/utility detail that leaks test. Fallback plan reasons from owner. Weekly report and recommendations use real evidence and ranked contract.

Interview countdown configurable target local date/timezone, role/versioned curriculum and goals, self-reported experience. Remaining days from preference timezone/goal date, display coverage and weakness/gaps, not guaranteed readiness. Show “limited capacity for goal” if owner forecasts insufficient time, assumptions and realistic choices (adjust budget, target scope/date, prioritize prerequisite/retention). Goal/deadline weights are planner/recommendation service. No frontend optimization or probability of getting job. Phase 3 semantic candidates can enrich inputs through same contract; learned study optimization later.

## H. Concept mastery and recommendations (77–90)

All H screens gated Phase 2 except Phase 3 semantic/graph/AI. CM owns concept taxonomy, mappings, scoring, evidence, tests; AR owns ranked candidate utility/feedback; DP owns allocation. No user claim directly establishes mastery score. Use proposed future contracts until implemented.

### H1. Concept exploration and evidence

Taxonomy hierarchical browse with search, filters (assessed/unassessed, levels, weak, prerequisite, goal), breadcrumbs, accessible list/tree with expandable parents and count of unique assessed leaves. Avoid double-counting leaves from alternative views. Concept details display versioned leaf title, definition, curriculum coverage, prerequisites and links, assessed score 0–100 only if eligible, separate confidence 0–100 and coverage fraction, component breakdown values/mass/availability, evidence and observed dates, level, transfer gate, reason codes, last evidence/evaluated timestamp/model version/status. “Not Yet Assessed” (null score) distinct from Beginner weak; show missing evidence and diagnostic choices. Scores levels from owner: Beginner <40, Developing [40,60), Proficient [60,80), Advanced [80,90) or high score pending gates, Mastered requires score and transfer/confidence/evidence gates (CM §8). Do not recompute score/rounding into level. Confidence/evidence ages may change despite score, show stale/pending/failed refresh and corrections; last known view clearly historical. Components independent solving 30%, recall accuracy 25%, unseen performance 25%, efficiency 10%, difficulty-adjusted time 10% initial policy. Explanation shows these weights, missing factors and distinct current score; source accepted submission isn't proof of independent solve. Support evidence correction review and refresh through CM owner. 

Coverage heatmap rows topic/leaf, cells level by evidence and direct numeric/unknown label, pattern/icon for insufficient evidence, table alternative, screen-reader filter/list. Weak concepts surface based on owner reason codes, prerequisite gap vs transfer gap vs recall gap vs insufficient evidence. Show learner action: prerequisite practice, unfamiliar variations or diagnostic, with rationale and supporting evidence. Curriculum progress unique mastered assessed leaves / goal total with assessed count; avoid naive average or claims of readiness from sparse evidence. Historical score trends compare same model/schema; note confidence and configuration shifts.

### H2. Ranked recommendations and unfamiliar practice

Recommendations run snapshot lanes due/practice; show rank, safe rationale, candidate status, estimated time/challenge, goal fit, coverage and source restrictions from owner, no invented score or reranking. Due lane uses retention service priority; practice rank uses AR calculated educational utility, novelty, prerequisite/goal/difficulty/interleaving/coverage/time factors. Explain top safe reason in plain language and expand evidence. Unknown evidence/limited coverage label; stale candidate revalidate on acceptance, show replacement and reason. No standalone client complete endpoint. Accept item with ETag and idempotency key yields ActivityLink reservation, offer start/add to plan only if owner supports and capacity. Record impression with valid view id and visible position via approved AR contract, consent/telemetry behavior follows policy; avoid duplicate impressions. Reject/dismiss/snooze/undo via feedback action, optional safe reason/comment. A dismissal affects recommendation lifecycle; it doesn't modify mastery, grade or due. Show archived history/outcomes separately. Unfamiliar practice owner start records exposure, explicit novelty and independent attempt on external platform; capture checkpoint before requesting aids, learner reports source of assistance, structured outcome/complexity/reasoning and optional owned submission reference. No invented verification; outcome is user asserted unless stored source confirms. Results may initialize FSRS for newly solved record via library owner, no scheduling change to related prior problem. 

### H3. Mastery test flow and security

```mermaid
flowchart TD
  X[Eligible safe assignment: generic assessment title / duration] --> Y[Accept and reserve]
  Y --> Z[Owner start: revalidate, record exposure, display title and URL]
  Z --> F{Unfamiliar before display?}
  F -->|Recognized or unsure of novelty| G[Record explicit familiarity / unknown per owner rules]
  G --> R[Replacement or ordinary practice]
  F -->|Attested unfamiliar| I[Independent attempt: no target hints/tags]
  I --> C[Submit independent checkpoint]
  C --> H{Assistance or finish}
  H -->|Assistance| A[Record aid and separate assisted outcome]
  H -->|Finish| O[Submit structured rubric and outcome]
  A --> O
  O --> V[Committed result / evidence refresh]
  V --> M[Review transfer / explanations / remediation]
```

Eligibility approved CM candidate policy: active accessible authorized identity, reviewed target mapping ≥.80, suitable challenge and rubric, time/prerequisite fit; exclude attempted, solved, studied, known seen or identical-family exposure. Partial source history means novelty is attested, never globally verified. User may see availability/no eligible candidate with safe reason and alternative. Reservation before display uses opaque test/activity identifiers, neutral “Practice assessment — 30 min”; no candidate ID, title, URL, topic, target, family, approach, utility explanation, tags or assessment mapping in plan, recommendation, impression, URL routing, notification, HTML/RSC, client state, network prefetch, graph or telemetry until owner-authorized disclosure. Upon start, server records display exposure and returns safe title/URL and prompt. Immediately confirm unfamiliarity before checkpoint; if recognized mark familiar terminal without scored failure and offer replacement. Unknown novelty prevents gate success and prompts ordinary practice/replacement per owner. Hide target labels/solutions during attempt. Timer estimate 20–40 min, uninterrupted window; default server expiry 24h separate. Prior independent checkpoint finalized before any prohibited aid; monotonic hint/editorial/assistant/collaboration/reveal flags. Explicit assistance and its consequences with owner acknowledgment, then record assisted result separately.

Test result shows committed correctness, rubric C (implementation/correctness), A (reasoning), V (variation transfer) each 0/.5/1 where supported. U = .50C + .30A + .20V; all three needed; independent success requires eligible novelty and finalized before aid. A failed independent checkpoint may contribute bounded U≤.6 per CM; assisted-only/no checkpoint U null. Never convert skip, abandon, familiar, stale or cancellation into automatic failed result. Independent checkpoint, final judge/source provenance, achieved concepts/mapping, alternative valid technique attribution, active time, next action and evidence refresh current/pending/stale/failed. A correct recognized/assisted result can be useful learning without claimed novel transfer. Explain unmet Mastered gates and recommend independent future variation. Initial fresh successful solve can initialize its own FSRS state via owner; source/original problem remains unchanged. Concurrency owner version, exposure and uniqueness; stale candidate/import evidence mid-test invalidates novelty, late correction versioned. Recover via exact idempotent owner action, safe session read, no new completion to bypass. 

### H4. Mistakes, weekly progress, semantic features

Mistake journal Phase 2: list/filter mistake category, date, recurring reason, linked problem and evidence source, learner note and correction, actionable next review/practice. Approach mistakes Phase 1 remain personal notebook fields; journal uses additive owner projections, no automated claim about reasoning without evidence. Weekly report shows period, known source coverage, new/recorded solves, graded due recall/response coverage, assessed/mastered unique leaves and transfer outcomes, actual time completeness, recommended next action with reason, version/freshness and corrected evidence; link task accept to owner. Interview readiness based on versioned curriculum coverage and uncertainty; honest insufficient evidence, no guarantee. 
Phase 3 semantic search uses authorized metadata, relevance/coverage explanation and filters; distinguish ranked semantic relevance from confirmed mastery. Graph view: accessible list/table of nodes, relationships, prerequisite edges with text labels, zoom/pan alternatives, no hidden assessment context; select node opens same concept detail. AI analysis on owned code via purpose-specific opt-in consent, data scope/provider notice, processing and proposal state, confidence/provenance and evidence citation; accept/correct/reject selected validated claims, revoke consent and purge jobs, review status from owner. No generation before consent, no hidden target context, deterministic fallback if unavailable; AI proposals alone don't grade, change FSRS, declare solved or bypass mastery evidence. Later adaptive tutoring and AI interviewers require separate validated policies.

## I. Frontend engineering architecture (91–105)

### I1. Application architecture and routing

```mermaid
flowchart TD
  Browser[Browser / installable PWA] -->|HTTPS same origin| Edge[Origin routing]
  Edge -->|Page, RSC, assets| Next[Next.js App Router]
  Edge -->|/api/v1| API[FastAPI application]
  Next -->|Request-scoped authenticated read| API
  Browser -->|Allowlisted public assets| SW[Service worker]
  SW --> Shell[Public shell / offline page]
  Browser --> UI[React client islands]
  UI --> Q[TanStack Query in-memory cache]
  Q -->|Typed requests / CSRF / keys / ETags| Edge
  API --> ID[Identity and ownership]
  API --> LIB[Library / integrations / jobs]
  API --> RET[Retention / review]
  API --> PLN[Planning]
  API --> PRG[Dashboard / progress]
  API --> Future[Phase 2 CM / AR / mixed planning]
  ID --> PG[(PostgreSQL)]
  LIB --> PG
  RET --> PG
  PLN --> PG
  PRG --> PG
  Future --> PG
  Worker[Durable worker] --> LIB
  Worker --> Future
```

Next.js, React, TypeScript strict, App Router and responsive PWA per HLD. FastAPI remains sole authorization/domain-state owner. Browser uses /api/v1 same origin; edge routes /api to FastAPI and frontend/assets to Next. Next Server Components use server-only API origin and forward only required authenticated cookie/context with no-store, validated destination and TLS/network protections per infrastructure design. No direct PostgreSQL, backend identity logic, FSRS state updates or duplicate business models in Next. App Router provides public, authenticated shell and focused layouts. As approved, server components default for route data and secure initial rendering; use client islands for filters, form controls, active timer, review workspaces, query polling, charts, theme, optimistic presentation and modal. Avoid a global use-client shell except small providers. Explicit dynamic/no-store protected routes and API; do not opt in to shared caching, static generation or ISR for private content. Request-scoped dedup only. Do not use Server Actions as alternate public domain mutations; client requests typed directly to FastAPI. RSC may compose independent initial reads and Suspense, section boundaries protect partial failures. No Server Component fetch of private notebook/review concealed fields unless relevant route; disable Next prefetch on sensitive links and focused assessments. Public pages/assets static; offline public page. Select supported pinned Next/React versions and verify exact dynamic/cache mode at implementation; no dependency on experimental Next caching/offline features.

Example project structure (route groups don't change URLs).

```text
frontend/
  app/
    layout.tsx                  # metadata, fonts, theme
    manifest.ts
    (public)/
      sign-in/page.tsx
      auth-result/page.tsx
      offline/page.tsx
      deletion-status/page.tsx
    (app)/
      layout.tsx                # authenticated guard + navigation
      today/page.tsx
      onboarding/[step]/page.tsx
      reviews/page.tsx
      reviews/history/page.tsx
      reviews/upcoming/page.tsx
      plan/page.tsx
      plan/[date]/page.tsx
      plan/[date]/overflow/page.tsx
      library/page.tsx
      library/new/page.tsx
      library/[id]/page.tsx
      library/[id]/approaches/page.tsx
      library/[id]/submissions/page.tsx
      library/[id]/history/page.tsx
      library/[id]/sources/page.tsx
      library/[id]/reconcile/page.tsx
      imports/page.tsx
      imports/new/page.tsx
      imports/preview/[uploadId]/page.tsx
      imports/[jobId]/page.tsx
      progress/page.tsx
      settings/[section]/page.tsx
      loading.tsx
      error.tsx
      not-found.tsx
    (focus)/
      layout.tsx                # session guard, no notebook prefetch
      review/[sessionId]/page.tsx
      review/[sessionId]/result/page.tsx
    # Phase 2: concepts/, practice/, assessment/, goals/, mistakes/,
    # plan/calendar/, plan/versions/, progress/weekly/
  src/
    features/
      auth/        onboarding/     integrations/     imports/
      dashboard/   library/        notebook/         retention/
      planning/    progress/       account/
      # Phase 2: mastery/ recommendations/ practice/ goals/ reports/
      # Phase 3: semantic/ graph/ analysis/
    components/
      ui/          layout/         feedback/          charts/
    api/
      generated/schema.ts
      browser-client.ts
      server-client.ts
      problem-error.ts
      mutation-intent.ts
    query/
      provider.tsx keys.ts invalidation.ts
    security/
      session.ts csrf.ts safe-links.ts
    theme/
      tokens.css theme-provider.tsx
    i18n/
      messages.en.ts format.ts timezone.ts
    pwa/
      register.ts network-status.ts
  public/
    icons/ sw.js offline.html
  tests/
    component/ integration/ contract/ e2e/ accessibility/ visual/
```

Root / redirect to /today if authorized, else sign-in. Authentication checked from owner /me, server layout dynamic. Focus route also guards auth but no navigation content. Error/not-found routes distinguish 404 inaccessible from no plan. Feature modules own screen adapters, components, query keys, hooks and form schema. Shared UI primitives contain no domain scheduling. Shared typed API generation imports canonical schema. Add Phase 2/3 feature flags from negotiated capabilities/deployed contracts and gate routes, data queries and bundle; no release based solely on hidden buttons. Avoid excessive context; app providers for query, theme and ephemeral connection/auth signals only.

### I2. TypeScript interfaces and component architecture

Generate type definitions from api/openapi.json (proposed openapi-typescript or equivalent, pin generator and run reproducibly in CI; contract owner signs changes). Use generated paths, request/response schemas, enums and nullability. Runtime validate external error/response at boundaries where necessary (problem+json, untrusted file and version); client forms mirror approved shape and validate friendly, server authoritative. No handwritten replacement of domain models. Example representative view-models preserve source data, separate UI pending states.

```ts
import type { components, paths } from "@/api/generated/schema";

type GradeInput = components["schemas"]["ReviewGrade"];
type ReviewSession = components["schemas"]["ReviewSession"];
type ReviewCompletion = components["schemas"]["ReviewCompletion"];
type Plan = components["schemas"]["Plan"];
type PlanItem = components["schemas"]["PlanItem"];
type ProblemSummary = components["schemas"]["ProblemSummary"];

type DueResponse = paths["/reviews/due"]["get"]["responses"][200]["content"]["application/json"];
type ReadResult<T> = { data: T; etag?: string; fetchedAt: number };
type RemoteState<T> =
  | { kind: "loading" }
  | { kind: "ready"; data: T; fetchedAt: number }
  | { kind: "stale"; data: T; fetchedAt: number; reason: string }
  | { kind: "failed"; error: ProblemError; previous?: T };

interface ProblemError {
  type: string;
  title: string;
  status: number;
  code: string;
  request_id: string;
  detail?: string;
  field_errors?: unknown;
  current_version?: number;
  survivor_id?: string;
  retry_after_seconds?: number;
}
interface MutationIntent<T> {
  operation: string;
  key: string;
  body: Readonly<T>;
  ifMatch?: string;
}
type GradeUiState =
  | { kind: "editing"; session: ReviewSession }
  | { kind: "sending"; intent: MutationIntent<GradeInput> }
  | { kind: "uncertain"; intent: MutationIntent<GradeInput> }
  | { kind: "saved"; result: ReviewCompletion }
  | { kind: "conflict"; error: ProblemError };
interface PlanRowView {
  item: PlanItem;
  problem?: Pick<ProblemSummary, "id" | "title" | "platform">;
}
interface PlanBoardProps {
  plan: Plan;
  etag: string;
  rows: readonly PlanRowView[];
}

function createGradeIntent(sessionId: string, body: GradeInput):
  MutationIntent<GradeInput> {
  return {
    operation: `/review-sessions/${sessionId}/complete`,
    key: crypto.randomUUID(),
    body: Object.freeze({ ...body }),
  };
}

function validFeedback(session: ReviewSession, body: GradeInput): boolean {
  if (session.hint_used || session.notes_revealed) {
    return (body.grade === "again" || body.grade === "hard")
      && body.independent_recall !== true;
  }
  if (body.grade === "again") return body.independent_recall !== true;
  if (body.grade === "good" || body.grade === "easy") {
    return body.independent_recall !== false;
  }
  return true;
}
```

Example component ownership: server TodayPage reads Dashboard and Plan, passes safe initial summary to TodayClient and separate Suspense for coverage. PlanBoard receives exact Plan/ETag, presents derived formatting only. ReviewPage reads safe ReviewSession, mounts RecallWorkspace with independent draft and GradeForm, AssistanceControls with owner ack; ReviewReceipt uses outcome response. No UI-only state allowed to be persisted as new API field. Query keys scoped by current authenticated user in memory and path/parameters. Server-only module imported using server-only; client uses same-origin typed fetch. Use typed success response and check Content-Type/status, no blindly cast errors. For 204 no body; 202 Location; 201 Location. Header ETag may be unavailable on some collection responses; get individual resource before edit. Strong ETag string keep quoted as returned, never reconstruct from guessed version if header available. Request bodies exact snake_case, UUID, UTC ISO instant/local YYYY-MM-DD date, integer seconds, nullable fields and omitted PATCH distinctions. Multipart preview uses FormData without manually setting boundary. Query cursor opaque and escaped.

### I3. Authentication, CSRF, session and API behavior

Secure, HTTP-only SameSite dsa_session cookie; backend validates origin and X-CSRF-Token on every authenticated mutation, tenant authorization for all IDs/route-body references, inaccessible resource 404. No bearer or identity token in browser storage for app session. CSRF token bootstrap is implementation dependency: agreed synchronizer token delivered by same-origin private page/bootstrap under no-store (or separately approved additive contract), memory only, token rotation/session invalidation handled by backend. Exact transport/issuance must be agreed with API implementation without changing current mutation headers. Use credentials same-origin; require configured trust of reverse proxy to validate full origins, safe relative return_to, no open redirect. POST logout revokes server session before client clears cache; if response uncertain, check /me and retry appropriate logout; UI clearly shows signed-out only after confirmation or verified expiry. On auth change abort all queries/requests, clear in-memory cache, route refresh/hard navigation and remove private RSC back stack where feasible; cross-tab broadcast only generic logout/invalidation signal without records. On browser back/forward or visibility return revalidate session before rendering protected content. Never share hydration or prefetch payload across user sessions. 401 prompts sign-in with safe return; 403 CSRF refresh token/reauth when permitted, no automatic replay of ambiguous changed mutation. Recent authentication for delete. Anti-XSS via React text escaping, sanitize markdown if introduced, avoid dangerouslySetInnerHTML, syntax highlighting trusted escaped spans, external links validate, CSP nonce restrictive script/connect/frame directives; no secrets or source provider authorization tokens exposed. Provider connection scopes via backend.

### I4. State and caching policy

| State category | Owner / storage | Refresh policy |
|---|---|---|
| User, preferences, auth | Backend; request-scoped SSR and memory | On mount, auth change, explicit update; session revalidation on focus |
| Dashboard, due, plan, upcoming, history | Backend; in-memory TanStack Query | Suggested staleTime 0 for due/plan/session on focus/reconnect, 15–30s dashboard/progress, bounded gc ~5 min; immediate targeted invalidation after committed actions |
| Problem detail / metadata, sources | Backend; no-store memory only | 30s proposed and refetch on focus/sync; no prefetch notebook/submissions while in review |
| Notebook form draft | Component memory | explicit save, dirty protection; no persister or browser durable writes |
| Review session prompt / assistance / grade | Backend + memory-only active scratchpad and frozen intent | Session GET on resume, flags/ack owner; avoid generic cross-screen refetch of concealed data |
| Background job | Backend; in-memory active poll | Honor poll_after_seconds / Retry-After, 2–5s initially, backoff slower, pause hidden/offline, stop terminal |
| UI state | URL filters, local React state | Cursor reset on filters; safe theme/density preference local only |
| Phase 2/3 future data | Owner-specific query keys | freshness/version/status from owner; concealed assessment serializers and no prefetch |

HTTP Cache-Control no-store for protected responses including authentication callback, RSC, reveals, errors, export; no CDN shared cache. TanStack memory cache not persistent, request-scoped QueryClient server, new session query client; hydrate minimal permitted initial data and avoid duplicate requests. Distinguish fetched_at from provider observed_at. On active mutation, show previous confirmed values with pending indicator; never render a locally calculated new schedule/plan as saved. Selective optimistic UI only safe reversible presentation (filter, non-sensitive collapse, draft row ordering labeled unsaved), rollback draft on cancel/error and preserve original acknowledged state. For resource mutation successful response merge exact updated projection then invalidate dependent keys. Review grade ack event plus plan item identity, then invalidation. Imports/jobs update affected queries when status/counters change. Uncertain completion: use client intent key body frozen, GET session if known, same-key retry, avoid repeated action under different key. ETag 412 fetch current resource and compare conflicts; new action uses new key where required after user chooses altered payload. 428 obtain precondition before retry. Keys random UUID per logical operation, namespace by user and operation on server. Key never regenerated for same ambiguous intent. No generic auto-retries for mutating calls; only operation-specific recovery. Server tolerates replay even after idempotency cache expiry for terminal equivalent session as approved RE.

### I5. HTTP error and loading conventions

| Status / condition | UI convention |
|---|---|
| Load initial | Stable skeleton and accessible busy region; no fake data |
| Background refresh | Prior confirmed view with as-of, subtle refresh; focus retained |
| Empty result | Contextual CTA or neutral no matching data; 404 PLAN_NOT_GENERATED is create state |
| Partial response / provider coverage | Show successful sections and coverage reason; retry failed section, no inferred zero |
| 400 malformed/cursor | Reset pagination if cursor invalid, explain retry and preserve filters |
| 401 | Sign-in safely, cancel protected requests, clear cache, no leakage |
| 403 | Safe permission/CSRF action; re-auth or obtain valid token |
| 404 | Missing or inaccessible; return to collection, never reveal existence |
| 409 | Domain-specific conflicts (STALE_REVIEW, PROBLEM_EXISTS, MERGED_RESOURCE, capacity, idempotency reuse, REQUEST_IN_PROGRESS etc.); explicit recovery |
| 412 | Concurrent edit compare/reload and explicit new intent |
| 413/415 | File too large or unsupported format; template/limits and choose another |
| 422 | Map field_errors, focus summary, preserve entered value |
| 428 | Missing precondition; fetch resource, retry only deliberate valid intent |
| 429/503 | Respect Retry-After or retry_after_seconds, bounded GET retry and explicit mutation status; avoid hammering |
| Network / timeout | Action pending/uncertain; reconnect, exact intent retry / authoritative read, never false success |
| Unexpected server/validation | Safe error and request_id for support, no stack/raw code/notes |

Forms native HTML constraints plus schema derived from canonical contract; validate before submit and server errors still authoritative. Inline actionable errors and summary; never clear user input on validation failure. Use AbortController when superseding GET; aborting a mutation does not imply canceled backend. Show route-specific error boundary with retry and link out. Job poll uses returned ID from Location/body, no secret URL, three source modes. On 202 not complete: queued, running, retry_wait, terminal statuses; cancel POST sets requested, wait for terminal result. Retry eligible partial/failed uses new deliberate idempotency intent; recheck latest result after same-key uncertainty.

### I6. Online-first PWA and performance

Manifest name, short_name, id, start_url public or safe app entry, display standalone, theme/background colors, icons 192/512 and maskable, HTTPS. Install affordance only when supported; platform instructions available, no requirement to install. Service worker versioned allowlist for hashed static CSS/JS/fonts/icons and public offline page; network-first navigation with public offline fallback for failed protected navigation, never cached authenticated HTML/RSC/API/error/download. Worker intercept only approved same-origin public GET assets; bypass /api, auth routes, protected navigation, RSC requests, exports/uploads, all mutations. Cache Storage no learner data; no IndexedDB/localStorage/private service worker queue or Background Sync. Keep current input in memory while connected session open; offline banner explicit “Reconnect to save”; do not display committed grade, imports, planner/notes edits without response. On reconnect check server state and retry exact in-memory operation where safe. On app update prompt reload only when no pending mutation/draft; otherwise defer, avoid mixed asset versions. Test worker caching with two accounts, logout, back/forward, offline and route updates. Browser connectivity signal only hint; actual request result authoritative. Push notifications and durable offline reviews later.

Performance design: small server-rendered shell/first content, tree-shaken UI, dynamic import charts, code highlighter, later concept graph and AI UI; no blanket client bundles. Self-host subset fonts, preload critical regular face, no unnecessary remote image assets. Use CSS skeleton reserved size, modest transitions and no animated charts by default. Keyset pagination for 500k records design envelope, page max 100, avoid expensive front-end full aggregation; bounded summary reads and virtualize only when measured (preserve access to all rows). Abort redundant queries, dedup in-memory, avoid N+1 by reading existing safe projections where available and limit visible item metadata fetch; if staging latency fails, propose additive safe plan item title projection with API approval. Parallel independent reads, do not block entire page on optional chart. Measure Web Vitals with privacy-safe instrumentation and p75 separate mobile/desktop, baseline in J5. No sensitive labels or source data in logs.

### I7. Localization and privacy

English MVP, centralized messages by locale and stable API reason codes, use ICU-style plurals/units, Intl.DateTimeFormat and NumberFormat, no concatenating hidden labels. Set html lang and design mirror-ready logical properties; test text expansion and 12/24-hour formats. Store server UTC instants and timezone preference IANA, date-only local date without implicit UTC conversion; render learner-local date/time and optionally timezone/UTC in details; display date precision (date-only/unknown), allow locale formatting, never invent midnight or date for unknown. Midnight/day rollover and DST (nonexistent/ambiguous windows resolved by owner), profile preference change invalidates day queries; current session remains based on server versions. Countdown uses goal local dates, no client scheduling decision. 
Sensitive learning records, notes/code, plans, transfer assignments, profile and exports tenant-scoped. No raw inputs/URL query values/private code/handles/test metadata in client telemetry, error trackers, CDN logs or analytics. Use coarse event IDs, phase/surface/action/outcome/duration, beta consent, approved denominators, pseudonymous session/account linkage as appropriate to backend policy. Redact request payload and URL identifiers; only safe request correlation. No third-party analytics/AI scripts by default; explicit consent for AI analysis and provider scopes in Phase 3. No unauthorized cross-platform scrape or reproduction of problem content. Protect account deletion and export artifacts with server authorization and no-store. Source references for framework and security in J8.

## J. UX deliverables, traceability, evaluation and implementation (106–115)

### J1. Wireframes and high fidelity screen references

The [high-fidelity responsive preview](ux-design/visual-concepts.html) demonstrates ten screens in the approved Study Workspace theme and mobile viewport. It uses fictional data and navigation controls; study actions, uploads and grade submission are design representations. Direction A is approved; B/C included as reviewed alternatives. Select Desktop/Mobile and light/dark/system. The following low-fidelity wireframes establish structure for critical Phase 1 screens. Shell symbols: [Nav] desktop persistent sidebar, [Tabs] mobile bottom destinations, [Back/Exit] focused flow; accessibility reading order follows rows. Fields and actions refer to detailed C–G sections; controls in diagrams are conceptual, not API names.

```text
S01/S02 Auth / error
Desktop                                 Mobile
┌──────────────────────────────────┐    ┌──────────────────┐
│ DSA Mastery                       │    │ DSA Mastery       │
│      ┌─────────────────────┐      │    │ Sign in           │
│      │ Sign in / create     │      │    │ Continue to      │
│      │ Continue to provider│      │    │ provider [ → ]   │
│      │ help / privacy       │      │    │ Help / privacy   │
│      └─────────────────────┘      │    └──────────────────┘
└──────────────────────────────────┘

S03/S04/S05 Onboarding / activation
Desktop                                 Mobile
┌──────────────────────────────────┐    ┌──────────────────┐
│ Setup > Preferences > History     │    │ Step 1 of 3      │
│ [Timezone] [Daily budget]         │    │ Timezone [     ] │
│ [Target retention]               │    │ Budget [       ] │
│ [Later] [Save and continue]       │    │ Retention [    ] │
│                                  │    │ [Save] [Later]   │
│ Source cards CF / LC / CC         │    │ Step 2: sources  │
│ [Connect] [Import] [Manual]        │    │ CF [Connect]     │
│ First eligible solve [Review →]   │    │ LC/CC [Import]   │
└──────────────────────────────────┘    │ [Manual] [Review]│
                                        └──────────────────┘

S06 Today
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Today / date / connection  │    │ Today / date     │
│     │ ┌──────────────┬─────────┐ │    │ Next action      │
│     │ │ Next action  │ Workload│ │    │ Budget [Edit]    │
│     │ │ Budget [→]   │ Due     │ │    │ [Start review]   │
│     │ ├──────────────┼─────────┤ │    │ Up next [Plan]   │
│     │ │ Plan preview │ Recall  │ │    │ Workload/Recall  │
│     │ │ Activity     │ Coverage│ │    │ Coverage/Trend   │
│     │ └──────────────┴─────────┘ │    │ [Tabs]           │
└─────┴────────────────────────────┘    └──────────────────┘

S07 Due queue / mode selection
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Due now | backlog | filters │    │ Reviews / 6 due  │
│     │ Title | Due reason | Mode   │    │ [Filters]        │
│     │ Row     overdue   quick [→] │    │ Title · Overdue  │
│     │ Row     first     quick [→] │    │ Quick · 3 min    │
│     │ [Next]                     │    │ [Start]          │
│     │ Mode dialog [Choose] [Start]│    │ Mode [Change]    │
└─────┴────────────────────────────┘    │ [Tabs]           │
                                        └──────────────────┘

S08 Review quick / deep / full / initial
Desktop                                 Mobile
┌──────────────────────────────────┐    ┌──────────────────┐
│ ← Exit | Focus session | Pause    │    │ ← Review  Pause  │
│         Problem title / source    │    │ Problem title    │
│         Mode + instructions       │    │ Mode / prompt    │
│         [Private scratchpad]      │    │ [Scratchpad]     │
│         [Hint used] [Reveal]       │    │ Hint / Reveal    │
│         Independent? ○yes ○no ○?  │    │ Independent?     │
│         [Again Hard Good Easy]    │    │ Again | Hard     │
│         [Skip] [Submit grade]      │    │ Good  | Easy     │
└──────────────────────────────────┘    │ [Skip] [Submit]  │
                                        └──────────────────┘

S09 Review result / uncertain state
Desktop                                 Mobile
┌──────────────────────────────────┐    ┌──────────────────┐
│ Review saved / Pending / Conflict │    │ Review result    │
│ Grade / independent observation   │    │ Saved / Pending  │
│ Next due [date time] or retry     │    │ Grade, next due  │
│ Actual mode / minutes / evidence  │    │ [Details]        │
│ [Return to plan] [Next task]       │    │ [Retry / Next]   │
└──────────────────────────────────┘    └──────────────────┘

S10/S11 Review history and workload
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ History / Upcoming [Range] │    │ Reviews history  │
│     │ Workload chart + data table│    │ [Period/Filters] │
│     │ Date | Grade | Indep | Due │    │ Date/Grade/Indep  │
│     │ Row details / records      │    │ Next due / mode   │
│     │ [Filters] [Next]           │    │ [Upcoming table] │
└─────┴────────────────────────────┘    │ [Tabs]           │
                                        └──────────────────┘

S12/S13 Planner and overflow
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Plan / date [Regenerate]    │    │ Plan | [Edit]    │
│     │ Budget | plan | actual      │    │ Budget/used/time │
│     │ ┌────────────┬────────────┐ │    │ Work item [⋯]    │
│     │ │ Ordered    │ Overflow   │ │    │ Mode / estimate  │
│     │ │ item rows  │ count/time │ │    │ [Move/Defer]     │
│     │ │ [Edit]     │ [Add]      │ │    │ Overflow 2      │
│     │ └────────────┴────────────┘ │    │ [Regenerate]     │
└─────┴────────────────────────────┘    │ [Tabs]           │
                                        └──────────────────┘

S14/S15 Library / new
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Library [Add problem]       │    │ Library [+ Add]  │
│     │ [Search] [Filters] [Sort]   │    │ [Search] [Filter]│
│     │ Title Platform Status Due  │    │ Title [→]        │
│     │ Row     status source      │    │ Source/Status    │
│     │ [Previous] [Next]          │    │ Verification/Due │
│     │ New: platform/status/id    │    │ New form [Save]  │
│     │ [Cancel] [Save]            │    │ [Tabs]           │
└─────┴────────────────────────────┘    └──────────────────┘

S16/S17/S18/S19/S20 Problem, notebook, evidence
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Problem title / provenance │    │ Problem title    │
│     │ Overview|Notebook|History  │    │ [Section select] │
│     │ ┌────────────────────────┐ │    │ Approach select  │
│     │ │ Approach list / select │ │    │ Explanation      │
│     │ │ Explain | Code         │ │    │ Code / complexity│
│     │ │ Complexity / mistakes  │ │    │ Source / history │
│     │ │ [Save] [Alternative]   │ │    │ [Save/Cancel]    │
│     │ └────────────────────────┘ │    │ [Tabs]           │
└─────┴────────────────────────────┘    └──────────────────┘

S21 Reconciliation
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Resolve same-source record │    │ Resolve identity │
│     │ Provisional | candidate    │    │ Field A choices  │
│     │ Field choice controls      │    │ Field B choices  │
│     │ Schedule A | B choose one  │    │ Schedule A / B   │
│     │ Original approach choice   │    │ Original approach│
│     │ [Cancel] [Confirm merge]    │    │ [Confirm merge]  │
└─────┴────────────────────────────┘    └──────────────────┘

S22 Connections
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Connections                │    │ Connections      │
│     │ CF public handle / sync    │    │ CF status        │
│     │ Coverage | last success    │    │ [Refresh]        │
│     │ [Refresh] [Disconnect]     │    │ LC manual        │
│     │ LC manual CSV/JSON [Import]│    │ [Import]         │
│     │ CC manual CSV/JSON [Import]│    │ CC manual        │
└─────┴────────────────────────────┘    └──────────────────┘

S23/S24/S25 Imports / preview / result
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Import history [New]       │    │ Import history   │
│     │ [Source] [Format] [File]   │    │ [Source] [File]  │
│     │ Preview totals + warnings  │    │ Preview totals  │
│     │ Row | Status | Error       │    │ Row errors       │
│     │ [Re-upload] [Apply valid]  │    │ [Apply valid]    │
│     │ Job status / counts / retry│    │ Job state/retry  │
└─────┴────────────────────────────┘    └──────────────────┘

S26 Progress
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Progress [Date range]      │    │ Progress [Range] │
│     │ Independent recall + n/N   │    │ Recall n/N       │
│     │ Coverage / timing / modes  │    │ Coverage         │
│     │ Activity chart + data      │    │ Activity [Table] │
│     │ Upcoming schedule / sources│    │ Upcoming / source│
└─────┴────────────────────────────┘    │ [Tabs]           │
                                        └──────────────────┘

S27–S31 Settings / export / delete
Desktop                                 Mobile
┌─────┬────────────────────────────┐    ┌──────────────────┐
│ Nav │ Settings                   │    │ Settings         │
│     │ Profile [Edit] Sign out    │    │ Profile          │
│     │ Preferences / Theme [Save] │    │ Preferences      │
│     │ Privacy / Consent          │    │ Privacy          │
│     │ Export status [Download]   │    │ Export [Request] │
│     │ Delete account [Confirm]   │    │ Delete [Confirm] │
│     │ Receipt status (public)     │    │ Receipt status  │
└─────┴────────────────────────────┘    └──────────────────┘

S32 Offline / error
Desktop                                 Mobile
┌──────────────────────────────────┐    ┌──────────────────┐
│ Current connection unavailable    │    │ Offline          │
│ Protected content needs network   │    │ Reconnect to     │
│ [Reconnect / Retry] [Return]      │    │ continue         │
│ Current open draft if in memory   │    │ [Retry] [Return] │
└──────────────────────────────────┘    └──────────────────┘
```

Mockup screen mapping: Today S06, Review queue S07, Focused review S08, Planner S12, Library S14, Notebook S17, Onboarding S03–05, Import preview S24, Progress S26, Mastery S33–34 (Phase 2 illustrative). Refer to detailed wireframes for secondary dialogs/states and the component inventory B3. All mockup data fictional and intentionally no real notes/code/handles. Desktop/mobile both adapt through CSS; production version must pass keyboard and screen reader validation and exact screen state checks.

### J2. Screen-to-API and domain traceability

Every MVP operation in OpenAPI is mapped below. Paths relative /api/v1, exact methods; route authorization, headers, schema and semantics per generated OpenAPI. CSRF all browser mutations, key for creating/triggering review/import/jobs etc. as declared, If-Match for versioned edit/delete. Browser never invokes backend domain internals directly. DB migrations tables in last column reflect ownership, not direct frontend dependencies.

| Screen IDs | Exact operation(s) | Domain service / data ownership |
|---|---|---|
| S01–02 | GET /auth/login; GET /auth/callback; POST /auth/logout | Identity, users/identities/app_sessions |
| S02, S27 | GET /me; PATCH /me | Identity profile / users |
| S03, S28–29 | GET /preferences; PATCH /preferences | Preferences / preferences, preference_changes |
| S04, S22–23 | GET /platforms | Integration capabilities (adapter contract, no provider credentials) |
| S04, S22 | GET /profiles; POST /profiles; GET /profiles/{id}; DELETE /profiles/{id}; POST /profiles/{id}/refresh | Integrations / linked_profiles; jobs, guards, evidence |
| S23–24 | POST /imports/preview; POST /imports | Import / import_uploads, jobs, import_runs |
| S23, S25 | GET /imports; GET /imports/{job_id}; GET /imports/{job_id}/rows | Import / import_runs, import_row_results and jobs |
| S25, S22, S30 | GET /jobs/{id}; POST /jobs/{id}/cancel; POST /jobs/{id}/retry | Durable jobs, job_attempts/actions; owner policies for allowed actions |
| S14–16 | GET /problems; POST /problems; GET /problems/{id}; PATCH /problems/{id} | Library / problem_identities, canonical_fields, user_problems; solved transitions invoke retention |
| S20 | GET /problems/{id}/sources | Provenance / source_records, canonical_fields |
| S18 | GET /problems/{id}/submissions; POST /problems/{id}/submissions | Library/import evidence / submissions |
| S21 | GET /problems/{id}/reconciliation; POST /problems/{id}/reconciliation | Library + retention + planning atomic merge and schedule lineage |
| S17 | GET /problems/{id}/approaches; POST /problems/{id}/approaches; GET /problems/{id}/approaches/{approach_id}; PATCH /problems/{id}/approaches/{approach_id}; DELETE /problems/{id}/approaches/{approach_id} | Notebook / approaches |
| S05–07, S12–13 | GET /reviews/due | Retention / revision_states, due_work_occurrences, owned library |
| S10, S19 | GET /reviews/history | Retention / immutable review_events, alias lineage |
| S11, S26 | GET /reviews/upcoming | Retention / currently scheduled workload |
| S05, S07–08, S12 | POST /review-sessions; GET /review-sessions/{id} | Review owner / review_sessions, base state version and prompt |
| S08 | POST /review-sessions/{id}/assistance; POST /review-sessions/{id}/skip | Review / assistance_events, terminal skip and session flags |
| S08–09 | POST /review-sessions/{id}/complete | Retention transaction / review_events, revision_states, due_work_occurrences, plan_items |
| S06, S12 | GET /plans/today; GET /plans/{date}; POST /plans; PATCH /plans/{date}; POST /plans/{date}/regenerate | Planning / daily_plans, plan_items and versions; due service |
| S12–13 | GET /plans/{date}/overflow | Planning / eligible due excluding active plan |
| S06, S26 | GET /dashboard | Query service / source-verified and recorded counts, coverage, schedule projection |
| S26 | GET /progress/activity; GET /progress/reviews | Progress / dated solves and review event denominators |
| S30 | POST /exports; GET /exports; GET /exports/{id}; GET /exports/{id}/download | Data ownership / exports, jobs and protected snapshot |
| S31 | DELETE /account; GET /account/deletion-status | Identity/deletion / deletion_requests, receipts, tenant erasure |

Phase 2 proposed additive contract mapping. Exact future methods/routes referenced from the approved engine documents; feature remains gated until implementation/design contract tests. A dedicated mistake-journal list/correction DTO/endpoint needs additive specification if not covered by CM evidence and approved AR weekly projections; experience preferences likewise need the approved goal/calendar contract or additive profile preference field agreed before persistence. No MVP route assumed for either.

| Screen IDs | Future contract(s), relative /api/v1 | Owner |
|---|---|---|
| S33–34 | GET /concepts; GET /concepts/{id}; GET /mastery/concepts; GET /mastery/concepts/{id}; GET /mastery/concepts/{id}/history; GET /mastery/concepts/{id}/evidence; GET /mastery/gaps; GET /mastery/summary; POST /mastery/evidence/{id}/corrections; POST /mastery/rebuild | CM §20.2 |
| S16, S34 | GET /problems/{id}/concept-mappings; POST /problems/{id}/concept-mapping-corrections | CM §20.2 |
| S35 | POST /recommendations/runs; GET /recommendations/runs/{id}; GET /recommendations/runs/{id}/items; GET /recommendations/items/{id}; POST /recommendations/items/{id}/impressions; POST /recommendations/items/{id}/accept; POST /recommendations/items/{id}/feedback; GET /recommendations/history; GET /recommendations/items/{id}/outcomes | AR §15 |
| S36 | POST /practice-episodes; GET /practice-episodes/{id}; POST /practice-episodes/{id}/checkpoint; POST /practice-episodes/{id}/assistance; POST /practice-episodes/{id}/complete; POST /practice-episodes/{id}/skip | CM §20.2 |
| S37–38 | POST /mastery-tests; GET /mastery-tests; GET /mastery-tests/{id}; POST /mastery-tests/{id}/start; POST /mastery-tests/{id}/novelty; POST /mastery-tests/{id}/assistance; POST /mastery-tests/{id}/complete; POST /mastery-tests/{id}/skip; associated practice episode checkpoint | CM §20.2, AR §15 |
| S39 | GET /plans/{date}/activities; POST /plans/{date}/activities/generate; PATCH /plans/{date}/activities; GET /plans/{date}/activities/overflow; GET /plans/{date}/versions; GET /plans/{date}/versions/{version}; GET /study-calendar; PATCH /study-calendar; GET /study-calendar/{date}; PATCH /study-calendar/{date}; POST /planning/forecasts; GET /planning/forecasts/{id}; POST /study-sessions; PATCH /study-sessions/{id}; POST /study-sessions/{id}/activities | DP §12.2 |
| S40 | GET /goals; POST /goals; PATCH /goals/{id}; mixed planner and mastery summary reads | AR §15, DP §9 |
| S41 | CM evidence and correction routes, library approach mistake fields, approved mistake projections; additive journal contracts as needed | CM/AR + library |
| S42 | GET /planning/weekly-reports/{week_start}; GET /progress/weekly-recommendations; GET /mastery/summary | DP §12.2, AR §15, CM §20.2 |
| S43 | Versioned taxonomy/prerequisites and proposed Phase 3 graph-safe query projections | CM catalog + AR §11/14.2/15 |
| S44 | GET /semantic/search | AR §15 |
| S45 | POST /ai/analyses; GET /ai/analyses/{id}; POST /ai/analyses/{id}/decisions; GET /ai/consents; PATCH /ai/consents/{purpose} | AR §15; purpose-specific consent |

### J3. End-to-end learner scenarios / contract acceptance

| Learner scenario | Expected experience and authoritative proof |
|---|---|
| Placement student, 20-minute budget, no history | Managed enrollment, save local timezone, 20 min, default 90%; add solved problem even without date, get initial assessment, Good with independent=true, receipt and activation from graded event. Dashboard indicates one recorded user-asserted solve and no inferred dated activity. |
| Competitive programmer imports 2,000 Codeforces problems | Start public sync, manual records retained, queued/backfill progress, source coverage and observed bound. Same identities dedup, estimated historical backlog not hidden; plan reserves first assessments when possible after urgent reviews. |
| LeetCode/CodeChef partial CSV | Preview sample rows, duplicate/invalid/reconciliation separate; confirm valid only, see successful rows if job partial and correct failed input; existing approach/review preserved. |
| 30-minute plan with 40+ min due | Display owner budget/estimate, selected due, overflow, first-assessment reservation reason. Change budget down, protected task conflict, re-read version and explicitly defer movable item. Current due times preserved. |
| Working engineer interrupted deep review | Open on phone, leave while offline, memory draft and pending intent if still in tab. Reconnect to original session and recheck flags; submit same key, lost response recovered via GET terminal receipt. No duplicate event. |
| Two devices review/notes race | Device A commits Good, B grade against old version stale. If B reveal won before its own grade flags restrict allowed feedback; competing sessions never create second grade for state version. |
| Notebook concurrent edit | Both devices open version. A saves alternative, B stale receives 412; compare current and local draft, user chooses merge field decisions and new ETag. No hidden overwrite. |
| Provisional duplicate with two schedules | Preview same platform/identity conflicts, choose original approach and schedule, confirm versions; survivor retains both histories and chosen schedule. Old link shows redirect detail; stale preview refresh. |
| Changing retention/timezone | Save prospective target; existing dates not rewritten; UI displays current target vs applied, next owner grade uses committed current preference. Rollover fetch local date, existing plan lineage retained. |
| Learner needs export/deletion | Request export job and authenticated download, expired artifact new export. Confirm recent-auth deletion once, revoke sessions, status receipt coarse without personal data; other tenant access 404. |
| Phase 2 high recall/weak transfer | Concept has strong recall with evidence-supported transfer gap; use ranked safe unfamiliar task, no target leak, familiarity attested, independent checkpoint then aid; result distinguishes independent/assisted and source-confirmed vs assertion. Existing FSRS unchanged. |
| Phase 2 familiar test / mid-test imported exposure | Report recognized prior exposure, no failure, replacement. New prior exposure invalidates novelty according to owner; safe result correction, no fabricated mastery. |
| Phase 2 unrealistic goal with two study windows | Calendar estimates, time-zone-aware deadline coverage, contiguous windows; protected lock conflict and visible overflow; weekly advice not fixed promise; version history after explicit/opt-in replan. |
| Phase 3 consent withdrawn while AI job running | Consent purpose scope revoked through owner, pending analysis status and purge job; no unsupported score or schedule change; deterministic workflow remains. |

### J4. Testing and usability research

Engineering quality strategy (component and integration tests implement approved behavior; no claim these tests have run yet).

| Test layer | Representative acceptance cases and tooling choices |
|---|---|
| Component | React Testing Library/Vitest or supported equivalent: grade radio matrix, accessible dialog/menu, error summary, status badges, null vs zero, date formatting and responsive row/card, move buttons, theme and reduced-motion CSS; Storybook variants. |
| Contract | Generate types from canonical OpenAPI, verify generated diff, request/response examples validation, exact required headers, methods, nullability, strong ETag, errors and 202/Location. Mock with schema-conforming MSW; staging contract integration with FastAPI. CI fail drift. |
| Feature integration | Use real query client and mocked/staging API: idempotent replay frozen body, no extra grade, stale conflict, job backoff/cancel/partial, auth transition/cache clearing, import preview no writes, manual plan overrides, merge resolution. |
| Security | Cross-account unauthorized IDs and RLS, CSRF missing/invalid/origin, no-store and SW Cache Storage, private RSC prefetch/back, auth cookie, sanitized notes/code, safe provider link/return, no hidden test metadata in DOM/network/cache/telemetry. |
| Accessibility | axe-core automated per screen state and manual keyboard-only, NVDA/Firefox or Chrome, VoiceOver/Safari macOS and iOS, Android TalkBack representative, zoom 200% and 400%/320 CSS px, text spacing, target size, focus visible/not obscured, forced-colors, reduced motion, dialogs and accessible provider auth. |
| Visual regression | Playwright stable snapshots screenshots at 320/390/768/1024/1440, light/dark, loaded/empty/partial/error/stale, high text expansion, long titles; freeze fictional data/time, verify no private screenshots from production. |
| End-to-end | Playwright browser tests staging: managed provider test account/fixture, first review all modes, manual import all sources and public Codeforces fixture, grade race, uncertain network, restore plan, merge, export/delete receipt; phone/tablet keyboard flows. |
| Reliability | Simulated offline, timeout, page reload in focused review, stale multi-tab ETag, canceled job, import retry, 429 Retry-After, owner state after lost response. Verify one review event per base version and no false completion. |
| Performance | Lighthouse CI lab and privacy-safe Web Vitals RUM, cold/warm navigation, low-end reference mobile and desktop, slow network and CPU-throttled staging; measure approved beta load including concurrent imports and 500-record learner lists. |

Usability hypotheses (research grounded practices in R1–R4; product design requires empirical evaluation). Recruit initial formative 6–9 learners across three personas, including at least two mobile-first and accessible-device users; supplement focused accessibility sessions and broader beta. No claim this sample establishes statistical significance. Ask participants to complete tasks with realistic fictional history, use think-aloud, observe behavior and time/error/recovery, collect confidence/comprehension and post-task ease.

| Task / hypothesis | Design acceptance target (proposed) |
|---|---|
| New learner connects/imports or manually adds and begins first review | ≥80% formative participants identify path without help, complete within ~5 minutes excluding provider wait; understand manual vs automatic access |
| Returner identifies what to study | ≥80% find next action and due/overflow within 30 seconds; explain budget vs actual and estimated minutes |
| Independent recall workflow | ≥90% correctly identify Good/Easy and assistance consequences from scenario; no unintentional reveal; no invalid grade accepted |
| Time-constrained user adjusts budget and handles protected task conflict | ≥80% complete without facilitator, explain deferred item still due |
| Partial import, duplicate, stale edit and lost acknowledgment | ≥80% resolve or choose safe retry, describe which records/actions committed; zero duplicate grades/data loss |
| Progress interpretation | ≥80% distinguish estimated retention from measured self-reported recall, recorded vs verified solves, unknown vs zero |
| Phase 2 transfer/mastery | ≥80% distinguish unassessed and weak, understand familiarity and independence; zero exposed target fields before authorized start |

Record task success by cohort/device, errors (grade/notes leak, misunderstandings, wrong data scope) severity, time on task and short ease rating. Iterate on copy/navigation/controls before beta. Compare alternative density/layout only if evidence warrants; no forced experiments compromising independent assessment. 
PRD beta outcomes separate from UX usability targets: independent recall 85–90% by week 4, +15pp improvement where baseline permits, 20% reduction median active time per successful review without recall deterioration, activation ≥60% within 24h, due review completion ≥70% among active weekly, week-4 retention ≥25%, eligible sync success ≥95%; no duplicate/lost records acceptance. These are beta hypotheses, evaluate denominators/coverage, mode/difficulty and user consent. Transfer outcomes/mastery efficiency Phase 2. 
Usability telemetry: coarse events (setup saved, import preview/accepted job, review start and committed result, plan preview/edit conflict, study action) with timestamps/outcome category, feature release and device class; backend owner outcome metrics remain authoritative. No raw notes, code, handles, URL queries or test details. Honor beta preference and separate operational security logs under documented policy.

### J5. Production performance and release gates

| Metric / gate | Target and measurement |
|---|---|
| Core Web Vitals | p75 LCP ≤2.5s, INP ≤200ms, CLS ≤0.1, mobile/desktop separately. Field RUM when enough consented data, lab proxy before beta [R8]. |
| API and availability | HLD p95 ordinary dashboard/revision <500ms, 99.5% monthly availability beta target, ≥95% eligible auto sync success; source freshness separately. Test under 1,000 learners, 200 DAU, 50 concurrent, 500k user problems, 6k daily grades, 1,000 eligible profiles scenario. |
| Bundle | Provisional first route incremental gzipped client JS ≤180KB excluding shared framework/runtime; total initial JS ≤300KB gzipped. Measure route build and staging; graph/editor/charts lazy; review page lighter. Adjust after measurement with approved performance rationale. |
| UI latency | Proposed visible pending feedback ≤100ms after click, no duplicate submission, input responsiveness on mid-range mobile; server-ack latency measured separately. |
| Accessibility | WCAG 2.2 AA evaluation on critical states including provider auth; no unresolved critical/serious accessibility issue or known criterion violation at release. Manual audit in addition to automated results. |
| Correctness and data | 100% passing critical contract/e2e checks, zero duplicate accepted problem identity and lost/duplicated graded result in acceptance scenarios, no data leak across users or Cache Storage. |
| Offline and auth | Safe shell only, no protected data stored durably; recover lost response; allowed source coverage, expiry and deletion tested. |
| Usability | Task outcomes J4 assessed, critical errors remediated, pilot feedback on review staging and capacity conflicts. |
| Operational readiness | Staging HTTPS same-origin /api routing, CSP/CSRF, secure cookie, provider configuration, worker, monitoring, migration/restore, RPO ≤1h/RTO ≤4h as HLD. |

Implementation milestone dependencies (order; actual sprint estimates after team capacity). 
1. Foundation: pin framework/library versions, create project structure, select managed identity provider and CSRF bootstrap, configure staging same origin, generate types, design token/font/theme/primitives and accessibility harness. Requires Activity 10 environment choices and API implementation agreement.
2. Identity/data: auth/session, preferences/onboarding, profiles and Codeforces public adapter, manual entry/import preview and job status, library/provenance and notebook; first complete import flow. Dependencies migrations 001,002,004,005 and FastAPI services.
3. Retention vertical slice: due queue, start each mode, assistance, explicit grade/skip/result, immutable history and public-only PWA; test loss/concurrency and owner RE FSRS. Depends migration 003 and retention adapter; no frontend implementation of scheduler.
4. Planner/dashboard/progress: current date plan, budget/edit/regenerate/overflow, authoritative grade linkage, verified activity/freshness, export/delete. Depends owner planner, job/ownership and metrics contracts.
5. MVP stabilization: cross-device responsive/accessibility/security/contract/visual testing, pilot usability, real source coverage, workload and RUM, backup/restore/release gates. 
6. Phase 2 implementation after MVP validation: additive CM taxonomy/evidence/test and AR rank/feedback, safe practice and mixed DP, calendar/goals/reports/journal; negotiate planning.v2 and feature flags, measure outcome/evidence and test concealed serializers and versioned lineage.
7. Phase 3 after Phase 2 validity: authorized semantic/graph/AI consent and proposal workflows, calibrated evaluation, deterministic fallback. Later features explicitly scheduled separately.

### J6. Design verification and baseline consistency

The delivered document and companion visual concept define design requirements and expected tests. The MVP implementation has not been built or WCAG audited. Review the following design consistency assertions.

| Baseline | Verified design alignment |
|---|---|
| PRD FR-01–10/13, P0 | S01–32 cover account/preference, sources, library, manual import, dashboard, schedule, three review modes, notebook, progress/portability, planner; no proprietary judge/catalog. |
| PRD FR-11/12/14/15/21/22/24, P1 | S33–42 only Phase 2: concepts, test, rank, mixed planner, mistakes, reports and interview prep; future contracts additive. |
| PRD FR-16/17/23, P2; FR-18/19/20, P3 | S43–45 Phase 3; adaptive tutoring/AI interviewer/extension/native/accountability/learned optimization later. |
| HLD A02/A06/A07/A09 | Next App Router and Python API sole owner, managed OIDC, same-origin, secure cookie/CSRF, public-only PWA caching, separate deploy web/API/worker. Infrastructure design next. |
| DB/API and migrations 001–005 | Identity/preferences, source and approaches, review/plan and evidence uniqueness, job/import/export/deletion lifecycle, tenant RLS, versions/preconditions and idempotency. No schema modifications needed for MVP. |
| PLATFORM_INTEGRATIONS | Capability based UI: CF public auto plus manual, LC/CC currently manual/authorized conditional. Rows, checkpoint/freshness/coverage, dedup, retry/cancel, existing data retention. |
| RETENTION RE-01–06 | Server FSRS-6 pinned adapter; no frontend scheduling. Quick/deep/full separate actual/recommended; first assessment, urgent precedence/reserve, assistance grade constraints and terminal ack. Existing state and snapshots retained, no due alteration by skip/defer. |
| CONCEPT_MASTERY CM-01–08 | Score/confidence/coverage and evidence gates, novelty, exposure, independent checkpoint, assistance before/after, safe concealment, explicit owner evidence and corrections. No imported success = mastery. |
| AI_RECOMMENDATION AR-01–15 | Phase 2 deterministic ranked selection and explanation only, user feedback lifecycle and owner activity link. Phase 3 authorized semantic/relational graph/consent-based AI proposals, no independent owner mutation; learning optimization later. |
| DAILY_PLANNING DP-01–20 | Retention-first current day, estimates, manual override/version, overflow and carry lineage, explicit regenerate. Phase 2 mixed plan versioning, protected windows, calendar/forecast, ranking inputs, opt-in replan. No legacy mixed DTO assumptions. |
| OpenAPI | J2 maps every operation; exact methods/paths under /api/v1. Required headers and error recovery referenced I3–I5. Contract fields reflected in examples; future screens call proposed additive routes only. |

**Executed design checks.** Compared the Appendix against the original numbered activity brief: all 115 requirement texts and IDs match. Parsed the current OpenAPI JSON and compared exact HTTP method/path pairs with J2: 58/58 mapped, no missing or extra MVP operations. Checked the screen inventory sequence S01–S46, local Markdown links and balanced code fences. The visual prototype JavaScript passes syntax checking. Calculated WCAG relative-luminance contrast on 16 representative light/dark foreground/surface and semantic text pairs (minimum 4.86:1), and both control-border/surface pairs (3.70:1 light, 4.87:1 dark). These checks establish design specification coverage and token spot checks. The visual reference is a static design prototype; actual browser interaction, responsive rendering across device/zoom combinations, full accessibility conformance, latency and behavior remain implementation gates. 

### J7. Implementation dependencies and Activity 10 handoff

- Activity 10 decides hosting topology details, same-origin reverse proxy/HTTPS, private API/DB access, environment URLs, CDN no-store policy, CSP, deployment and manifest/service worker cache versioning, monitoring and CI/CD/rollback, database restores and backup/deletion suppression.
- Implementation selects managed identity provider, tests its accessible sign-in/recovery and recent-auth behavior, and agrees secure same-origin CSRF token bootstrap with backend. Existing contracts specify X-CSRF-Token and origin checks but no explicit bootstrap endpoint.
- Pin Next.js/React/TypeScript, Query, design primitive/component, OpenAPI generation and test tool versions; implement APIs/migrations in order; live Codeforces coverage/load testing and manual import template fixtures.
- Phase 2 future DTOs, experience preference, journal persistence if needed, and planning.v2 feature negotiation must be implemented/contract tested before enabling Phase 2. Phase 3 AI provider/consent, semantic retrieval, graph safe projections and evaluation require later work.
- Product research, browser/assistive tech evaluation, performance and security tests are required for production, independent of design completion.

**Design exit:** UX-01–16 and visual direction A approved; screen inventory, flows, design tokens/components, engineering, exact MVP/API mapping, additive future designs, mockups, wireframes and evaluation plan documented. Activity 09 complete at design level after J6/Appendix verification. Activity 10 is ready to begin; build/deployment will depend on implementation gates above.

### J8. Research references

| Ref | Established practice / source |
|---|---|
| R1 | System status, user control, error recovery, recognition and minimalist interfaces. [Nielsen Norman Group — 10 Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) |
| R2 | Progressively reveal secondary complexity, validate grouping with task observation. [NN/g — Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/) |
| R3 | Formal WCAG 2.2 AA requirements for accessible content, reflow, focus, target size and authentication. [W3C WCAG 2.2](https://www.w3.org/TR/WCAG22/) |
| R4 | Keyboard/focus behavior for dialogs and other composite controls. [WAI APG patterns](https://www.w3.org/WAI/ARIA/apg/patterns/), [modal dialog](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) |
| R5 | App Router server/client rendering, streaming, caching and production checks. [Next.js fetching data](https://nextjs.org/docs/app/getting-started/fetching-data), [Server and Client Components](https://nextjs.org/docs/app/getting-started/server-and-client-components), [Caching](https://nextjs.org/docs/app/getting-started/caching), [Production checklist](https://nextjs.org/docs/app/guides/production-checklist) |
| R6 | Manifest/service worker and progressive enhancement/PWA install behavior. [Next.js PWA guide](https://nextjs.org/docs/app/guides/progressive-web-apps), [MDN Service Worker API](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API) |
| R7 | Request-scoped query hydration and targeted invalidation. [TanStack Query SSR](https://tanstack.com/query/latest/docs/framework/react/guides/ssr), [Query invalidation](https://tanstack.com/query/latest/docs/framework/react/guides/query-invalidation) |
| R8 | Core Web Vitals metrics and p75 thresholds. [web.dev — Web Vitals](https://web.dev/articles/vitals) |
| R9 | CSRF synchronizer token custom header, origin checking, safe session policies. [OWASP CSRF Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) |
| R10 | Typed API description supports client/test generation. [OpenAPI Initiative](https://openapis.org/what-is-openapi/) and project [OpenAPI](api/openapi.json) |
| R11 | Authorized integration source evidence, retention/transfer educational research, ranking and daily planning research are documented in [PLATFORM_INTEGRATIONS](PLATFORM_INTEGRATIONS.md), [RETENTION_ENGINE](RETENTION_ENGINE.md), [CONCEPT_MASTERY_ENGINE](CONCEPT_MASTERY_ENGINE.md), [AI_RECOMMENDATION_ENGINE](AI_RECOMMENDATION_ENGINE.md), [DAILY_PLANNING_ENGINE](DAILY_PLANNING_ENGINE.md). |

WCAG normative standards, OWASP guidance, Next.js framework behavior, Web Vitals thresholds and established usability research are external practices. The specific product IA, design palette, mode staging, 44px controls, performance budgets, UX targets and learner copy are approved product designs or proposed measurable acceptance hypotheses. They require usability and implementation validation; engine business rules are governed by approved documents independently of UX research.

## Appendix — 115-requirement design traceability and verification

Each requested item is covered by the indicated section and cross-checked against the approved release/domain baseline. “Covered” describes design coverage, not production implementation or executed accessibility tests. Future-phase coverage records the required UX design and dependency on approved additive contracts.

| # | Requested requirement | Design evidence | Verification / boundary |
|---:|---|---|---|
| 1 | Product design philosophy, UX principles and user experience objectives | A1 | Covered — PRD §§1–3; goals and UX hypotheses separated |
| 2 | Target learner personas, experience levels and primary use cases | A1 | Covered — PRD audience; learner context and cold start |
| 3 | Complete information architecture and application sitemap | A2/A4 | Covered — HLD modules and release-gated route sitemap |
| 4 | Primary, secondary and contextual navigation | A2 | Covered — Primary/sidebar, context tabs and safe deep links |
| 5 | Desktop, tablet and mobile navigation patterns | A2/B1 | Covered — Sidebar, tablet rail, mobile tabs with More |
| 6 | End-to-end learner journeys from registration to long-term mastery | A3/C1/F/H | Covered — Registration to committed review and future mastery |
| 7 | Progressive disclosure of complex learning and scheduling information | A1/A2/D/F | Covered — Progressive disclosure; essential actions remain visible |
| 8 | Feature discoverability, cognitive load reduction and usability | A2/C1/J4 | Covered — Findable destinations/help and formative tasks |
| 9 | MVP versus Phase 2, Phase 3 and later frontend scope | A4/J6 | Covered — PRD phases and future route gates |
| 10 | Screen inventory with release-phase classification | A4 | Covered — S01–S46 inventory with phase and action |
| 11 | Visual design direction and brand identity | B1 | Covered — Approved A brand and focus workspace |
| 12 | Color palette, typography, spacing, grids and visual hierarchy | B1/B2 | Covered — Concrete fonts, colors, scale, grid and hierarchy |
| 13 | Design tokens and CSS variable architecture | B2 | Covered — Semantic CSS variables, theme overrides and motion |
| 14 | Light, dark and system-adaptive themes | B2/I4 | Covered — Light/dark/system with safe local setting |
| 15 | Reusable UI components and component variants | B3 | Covered — Reusable primitives and domain composites |
| 16 | Buttons, forms, dialogs, tables, cards, badges, tooltips and notifications | B3/B4 | Covered — Buttons, fields, dialogs, table, popover, badges, notifications |
| 17 | Data visualization standards for learning analytics | B3/D2/H1 | Covered — Chart, heatmap and table alternatives, denominators |
| 18 | Semantic colors for retention, difficulty, mastery and activity status | B2 | Covered — Independent retention, difficulty, mastery, status and provenance semantics |
| 19 | Responsive layouts, breakpoints and mobile interactions | B1/A2 | Covered — 320–1440 responsive layout and touch controls |
| 20 | Accessibility, keyboard navigation, focus management and reduced-motion support | B4/J4/J5 | Covered — WCAG AA, keyboard/focus/reduced-motion evaluation |
| 21 | Registration, login and authentication flows | C1/I3/J2 | Covered — Managed identity and exact session routes |
| 22 | First-time learner onboarding | C1 | Covered — Progressive preference, source, first review stages |
| 23 | Learning goals, experience level and interview target configuration | C1/G3/H/Phase 2 | Covered — Goals/experience/interview date via additive future contracts; MVP preference shape unchanged |
| 24 | Study-time preferences, timezone and target retention settings | C1/B2/I7 | Covered — Timezone and retention preference, suggested range, budget |
| 25 | Codeforces, LeetCode and CodeChef account connection flows | C2/E5 | Covered — Capability-based CF public and LC/CC manual flows |
| 26 | Authorized integration capabilities and manual-import onboarding | C2 | Covered — Authorized capabilities and CSV/JSON/manual path |
| 27 | Historical problem import, validation, duplicate resolution and initial-assessment backlog | C2/E5/F1 | Covered — Preview, duplicates, explicit merge and unassessed backlog |
| 28 | Account settings, privacy, consent, data export and deletion | C3/I3 | Covered — Profile, beta preference, export, account erasure, Phase 3 consent |
| 29 | First-session activation and empty-account experience | C1/D1 | Covered — Activation from first committed grade and empty account CTA |
| 30 | Main dashboard architecture and widget prioritization | D1 | Covered — Today ordered widgets and primary action |
| 31 | Daily study plan, upcoming reviews and actionable next steps | D1/G/F | Covered — Plan, queue, next review/activation |
| 32 | Retention statistics, review backlog and workload indicators | D1/D2/F5 | Covered — Backlog unassessed, overdue, workload and measured recall |
| 33 | Problem-solving history and platform coverage indicators | D1/D2/E4 | Covered — Coverage, verification and recorded history |
| 34 | Recent activity and learning progress | D1/D2 | Covered — Weekly activity and recorded learning progress |
| 35 | Learning analytics and historical trends | D2 | Covered — Periods, breakdown, trends and uncertainty |
| 36 | Phase 2 mastery overview, weak concepts and interview readiness | D1/H1/H4 | Covered — Phase 2 score/confidence/weakness/readiness |
| 37 | Empty, loading, partial-data, stale-data and error states | D1/I5/B3 | Covered — Loading, no data, partial, stale and errors |
| 38 | Dashboard customization and responsive widget behavior | D1/B1 | Covered — Fixed order, safe preference disclosure, mobile stacking |
| 39 | Unified problem library across all supported platforms | E1 | Covered — Unified library by stable source identity |
| 40 | Search, filtering, sorting and pagination | E1/I2 | Covered — Supported filters, sorting, opaque cursor |
| 41 | Problem detail page and information hierarchy | E2 | Covered — Overview hierarchy and contextual tabs |
| 42 | Problem status, metadata, difficulty and source provenance | E1/E2/E4 | Covered — Native difficulty, verification and ResolvedField provenance |
| 43 | Manual problem creation and metadata correction | E2 | Covered — Manual problem creation and typed override/correction |
| 44 | Personal notes, approaches, explanations and complexity analysis | E3 | Covered — Approach explanation, observation, mistakes, complexities |
| 45 | Code snippets and syntax highlighting | E3/B3 | Covered — Escape code, lazy highlighting, accessible textarea |
| 46 | Multiple solution approaches and notebook editing workflows | E3 | Covered — Original and alternative approaches, explicit save |
| 47 | Submission history, revision history and recall trends | E4/F5 | Covered — Submission/review facts and recall trend |
| 48 | Duplicate problem reconciliation and conflicting schedule selection | E5 | Covered — Reconciliation preview, dual schedules and versions |
| 49 | Bulk import, synchronization status and import error recovery | C2/E5/I5 | Covered — Import progress, partial result, retry/recovery |
| 50 | Due-review queue and overdue priority explanations | F1 | Covered — Due queue owner priority and overdue reason |
| 51 | Quick Recall experience | F2 | Covered — Quick recall prompt, estimates and explicit grade |
| 52 | Deep Recall experience | F2 | Covered — Deep derivation/edge case prompts |
| 53 | Full Revision experience | F2 | Covered — Full independent implementation via external editor/platform |
| 54 | Initial historical assessment experience | F1/F2/C2 | Covered — Initial history assessment, no fabricated model |
| 55 | Adaptive revision-mode recommendations and manual overrides | F1/F2/G2 | Covered — Recommendation and override before start, actual mode separate |
| 56 | Active recall interface with concealed solutions and notes | F2/I1 | Covered — Concealed notes, code, metadata and no prefetch |
| 57 | Hint, reveal and assistance interactions | F2/F3 | Covered — Monotonic recorded aid and acknowledged reveal |
| 58 | Again, Hard, Good and Easy grading experience | F3 | Covered — Again/Hard/Good/Easy and permitted grading matrix |
| 59 | Independent recall feedback and next-review explanations | F3 | Covered — Explicit independent observation and committed due receipt |
| 60 | Session interruption, resumption, skipping and completion | F4 | Covered — Leave, resume, skip and terminal results |
| 61 | Review history, upcoming workload and FSRS forecast presentation | F5/E4 | Covered — Review history and known FSRS scheduled workload |
| 62 | Concurrent review conflicts, stale sessions and lost-response recovery | F4/I4 | Covered — Concurrent grade, stale, lost response, idempotency |
| 63 | Repeated failures and learner-friendly remediation guidance | F4 | Covered — Repeated failure deeper assessment and owner relearning |
| 64 | Daily planner screen and study-budget configuration | G1/G2 | Covered — Current-day plan and budget |
| 65 | Automatic plan generation and task-allocation explanations | G1/G2 | Covered — Explicit owner generation and reasons |
| 66 | Retention-first prioritization and historical assessment reservations | G1/F1 | Covered — Urgent retention priority and possible 25% first-assessment reserve |
| 67 | Manual task addition, editing, locking, reordering, skipping and deferral | G2/G3 | Covered — MVP overrides/add/reorder/skip/defer; explicit locks Phase 2 |
| 68 | Revision overflow and carry-forward experience | G1/G2 | Covered — Overflow and carry owner lineage |
| 69 | Multiple study sessions and available time windows | G2/G3 | Covered — Multiple review sessions MVP; persisted windows/study sessions Phase 2 |
| 70 | Actual versus estimated study duration | G1/G2/F3 | Covered — Plan estimates vs owner reported actual duration |
| 71 | Dynamic replanning after completion, interruption or time-budget changes | G2/G3 | Covered — Explicit MVP regenerate and opt-in Phase 2 replan |
| 72 | Handling insufficient study capacity and protected-task conflicts | G2/G3/I5 | Covered — Capacity and protected conflict, reload/resolve |
| 73 | Weekly planning, rolling forecasts and schedule adjustments | G2/G3 | Covered — Future rolling advisory horizon and schedule adjustment |
| 74 | Phase 2 mixed-activity planner and intelligent allocation explanations | G3 | Covered — Phase 2 planning.v2 mixed discrimination and safe reasons |
| 75 | Interview countdown and deadline-aware study planning | G3/H4 | Covered — Phase 2 goal local date, curriculum and uncertainty |
| 76 | Presentation of workload uncertainty and unrealistic learning goals | G3 | Covered — Forecast assumptions/capacity and realistic goal trade-offs |
| 77 | Concept hierarchy, taxonomy and exploration experience | H1 | Covered — Versioned taxonomy, tree and prerequisites |
| 78 | Concept detail pages and supporting mastery evidence | H1 | Covered — Concept detail and supporting evidence |
| 79 | Mastery levels, scores, confidence and insufficient-evidence states | H1 | Covered — Owner levels, nullable score, confidence and gates |
| 80 | Weak-concept identification and prerequisite practice | H1 | Covered — Owner weakness vs unassessed and prerequisite |
| 81 | Concept mastery heatmaps and curriculum coverage | H1/B3 | Covered — Accessible heatmap and unique curriculum coverage |
| 82 | Deterministic problem recommendations and educational utility explanations | H2 | Covered — Owner deterministic ranked utility rationale |
| 83 | Recommendation acceptance, rejection, dismissal and feedback | H2 | Covered — Accept, dismiss, reject, undo and outcome lifecycle |
| 84 | Unfamiliar problem practice and independent attempt workflows | H2 | Covered — Unfamiliar practice episode with independent checkpoint |
| 85 | Mastery test eligibility, assignment and unfamiliarity confirmation | H3 | Covered — Owner assignment eligibility and familiarity attestation |
| 86 | Concealed assessment metadata, independent checkpoints and assistance tracking | H3/I1 | Covered — Concealed safe assignment, pre-help checkpoint and assistance |
| 87 | Mastery test results, transfer performance and remediation | H3 | Covered — Transfer rubric, evidence refresh and next action |
| 88 | Mistake journal and recurring learning difficulties | H4 | Covered — Phase 2 journal, recurring error and additive persistence |
| 89 | Weekly progress reports and personalized learning actions | H4/G3 | Covered — Phase 2 report and personalized action |
| 90 | Phase 3 semantic recommendation and knowledge graph experience | H4 | Covered — Phase 3 semantic, graph and consent controls |
| 91 | Frontend architecture consistent with the approved Next.js, React and TypeScript stack | I1 | Covered — HLD stack and same-origin API ownership |
| 92 | Application routing and layouts | A2/A4/I1 | Covered — App Router route groups, public/auth/focus layouts |
| 93 | Feature-based project and directory structure | I1 | Covered — Feature-based project structure |
| 94 | Server-side versus client-side rendering strategy | I1 | Covered — SSR and dynamic client islands, no shared private cache |
| 95 | Server state management, client state and caching | I4 | Covered — In-memory query, URL filters and draft state |
| 96 | API client architecture and generated OpenAPI types | I2/J2 | Covered — Generated OpenAPI types, correct methods, headers and errors |
| 97 | Authentication, session management and CSRF protection | I3 | Covered — Managed identity, cookie/CSRF, session and tenant authorization |
| 98 | Form validation, error handling and loading-state conventions | I4/I5 | Covered — Form validation, loading and error conventions |
| 99 | Optimistic updates, authoritative acknowledgments and rollback behavior | I4/F3 | Covered — Private draft/optimistic presentation vs explicit acknowledgment |
| 100 | Idempotency keys, ETags and concurrent-edit recovery | I2/I4/F4/G2 | Covered — UUID, ETags, compare/retry and protected owner outcomes |
| 101 | Background job polling and synchronization status | I5/C2 | Covered — Job polling, safe counters, terminal stop and backoff |
| 102 | Progressive Web App architecture and approved offline boundaries | I6 | Covered — Manifest and public-only caching, no durable offline writes |
| 103 | Frontend performance optimization, bundle management and lazy loading | I6/J5 | Covered — Bundle strategy, lazy load and beta performance |
| 104 | Frontend security, privacy and protection of sensitive learning records | I3/I7 | Covered — Privacy, tenant validation, CSP and protected cache |
| 105 | Localization, timezone handling and date/time formatting | I7 | Covered — Local time/date precision, localization and DST |
| 106 | Low-fidelity wireframes for all critical MVP screens | J1 | Covered — Paired desktop/mobile critical MVP wireframes |
| 107 | High-fidelity visual mockups for representative desktop and mobile screens | J1 | Covered — Responsive high-fidelity prototype, approved direction A |
| 108 | Detailed user flows and interaction specifications | A3/C–H/J3 | Covered — State diagrams, interactions and learner journeys |
| 109 | Component inventory with reusable design-system mappings | B3/A4 | Covered — Reusable component inventory mapped to screens |
| 110 | Screen-to-API and screen-to-domain-service traceability | J2 | Covered — All 58 current operations exact and future routes classified |
| 111 | Accessibility evaluation and WCAG 2.2 AA compliance objectives | B4/J4/J5 | Covered — WCAG 2.2 AA objective and test gate |
| 112 | Component, integration, contract, visual regression and end-to-end testing | J4 | Covered — Component, contract, integration, visual and E2E test strategy |
| 113 | Usability testing with realistic learner scenarios | J4 | Covered — Realistic tasks, measurable formative thresholds |
| 114 | Frontend performance metrics and production readiness gates | J5 | Covered — Core Web Vitals, beta targets and release gates |
| 115 | Implementation milestones, engineering dependencies and release sequencing | J5/J7 | Covered — Milestones, dependencies and sequencing |

**Coverage result:** 115/115 design requirements mapped, including MVP and explicitly deferred Phase 2/3/later functionality. No change to the approved migrations, OpenAPI or engine rules.
