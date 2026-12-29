# DSA Mastery Platform — Platform Integration Design

**Version 1.0 — Approved MVP integration baseline**  
**Status:** Finalized. Ayan approved PI-01 through PI-06 in the Platform Integrations design discussion.  
**Provider discovery:** December 24, 2026  
**Dependencies:** [PRD.md](PRD.md), [HLD.md](HLD.md), [DATABASE_API_DESIGN.md](DATABASE_API_DESIGN.md), [PostgreSQL migrations](backend/migrations/README.md), [OpenAPI contract](api/openapi.json).

## 1. Scope and approved decisions

Deliver the three-platform import-to-revision experience in FR-02, FR-03, FR-04, FR-05, FR-06, FR-08 and FR-09. Codeforces automatic sync is the first integration. All three sources support manual entry and CSV/JSON bulk import. The FastAPI application and Python workers share domain services within the approved modular monolith. PostgreSQL is authoritative for learner records, profiles, checkpoints, coverage and jobs. The Next.js PWA reads integration state through the existing `/api/v1` API.

| Decision | Trade-off considered | Approved outcome |
| --- | --- | --- |
| PI-01 | Automatic connectivity increases convenience but depends on provider permission and supported access. | Codeforces public API first. LeetCode and CodeChef manual/bulk at launch, authorized connectivity gated by verified access. |
| PI-02 | Aggressive matching reduces duplicate friction but can conflate distinct problems, submissions or learner evidence. | Platform-scoped problem identity, conservative submission deduplication, explicit provenance and independently represented verification. |
| PI-03 | Full rescans consume provider capacity; a strict high-water mark misses changed verdicts and offset drift. | Incremental retrieval with overlap, transactional checkpoints and periodic reconciliation of older records. |
| PI-04 | Fixed polling offers predictable intervals while provider quotas and backfills constrain achievable freshness. | Nominal 30-minute cadence with global rate coordination, fair scheduling, jitter and adaptive deferral. |
| PI-05 | Source-specific file templates can mirror provider exports; a common contract simplifies learner workflows and testing. | Versioned CSV and JSON layouts, common validation/merge pipeline, source-specific identities and asynchronous application after preview. |
| PI-06 | Authenticated retrieval can increase coverage but adds credential, consent and permission management. | Credential-free Codeforces sync for MVP. Future authorized modes require documented consent, security and provider permission. |

MVP integration scope excludes online judging, automatic source code retrieval, proprietary problem statements/editorials, inferred cross-platform equivalence, browser extensions, concept mastery computation and AI analysis. The existing notebook accepts learner-supplied authorized code and notes. Phase 2 can consume attributable evidence; it must distinguish observed accepted submissions, team participation and explicitly recorded independent solving.

## 2. Provider discovery and capability contracts

### 2.1 Official source findings

| Provider | Evidence and feasibility | Launch decision |
| --- | --- | --- |
| Codeforces | Documented public JSON API, anonymous access, sorted submission pages and optional public metadata. Signed API requests can access permitted private data. `user.status` documentation also describes an own-account-only `includeSources` option. | Public API plus manual/bulk. Omit signed requests and source retrieval from MVP. |
| LeetCode | Official terms restrict automated extraction and site reverse engineering. Official help describes access to submission history and previously submitted code through the user interface. No supported third-party integration API or submission bulk export was established in this discovery. | Manual/bulk from learner-authorized records. Authorized automation remains disabled pending explicit documented access. |
| CodeChef | Current terms prohibit scraping and tracking others' personal information. An official historical staff reply distinguishes a restricted developer API from website-internal endpoints and describes requesting access. The linked developer portal could not be accessed during discovery. Current credentials, endpoints, data scopes and rate limits are unconfirmed. | Manual/bulk. Investigate an authorized developer agreement when access can be established. |

Official sources reviewed on December 24, 2026:

- Codeforces [API overview](https://codeforces.com/apiHelp), [methods](https://codeforces.com/apiHelp/methods), [object definitions](https://codeforces.com/apiHelp/objects).
- LeetCode [Terms of Service](https://leetcode.com/terms/), [Help Center: Start your Coding Practice](https://support.leetcode.com/hc/en-us/articles/360012016874-Start-your-Coding-Practice), [FAQ](https://leetcode.com/faq/), [Privacy Policy](https://leetcode.com/privacy/).
- CodeChef [Terms of Services, Section 14](https://www.codechef.com/terms), [FAQ](https://www.codechef.com/faq), [About CodeChef](https://www.codechef.com/aboutus), [official staff API clarification (2019)](https://discuss.codechef.com/t/codechef-api-not-working/40806), [historical developer portal](https://developers.codechef.com/).

Discovery confirms the documented Codeforces mechanism and the two other providers' restrictions. Live endpoint behavior, public history limits, field availability and practical throughput remain staging test gates. A public profile or website-internal request observed through developer tools does not establish permission for third-party automation. The availability of user data through a website also does not establish permission to replicate its catalog. An import accepts records users are authorized to supply, including personal learning records they enter themselves. The platform does not depend on a native export from LeetCode or CodeChef.

### 2.2 MVP coverage contract

`GET /platforms` returns adapter-defined `PlatformCapability` objects, with `contract_version` initially `codeforces.v1`, `leetcode.v1`, or `codechef.v1`. Capability fields describe the automatic access mechanism; manual coverage is described by each import's observations. Reevaluate capabilities when provider policies or API behavior change.

| Field | Codeforces public API | LeetCode manual | CodeChef manual |
| --- | --- | --- | --- |
| `access_modes` | `public_api`, `manual` | `manual` | `manual` |
| `automatic_sync_available` | true | false | false |
| `nominal_sync_interval_seconds` | 1800 | null | null |
| `manual_import_formats` | csv, json | csv, json | csv, json |
| `history_scope` capability | partial (public accessible scope) | none (automatic) | none (automatic) |
| Public profile validation | available | unavailable | unavailable |
| Submission ID, timestamp, verdict, language | available/partial | user supplied | user supplied |
| Title and canonical link | available/partial | user supplied | user supplied |
| Problem difficulty, topics | partial | user supplied | user supplied |
| Problem patterns | unavailable | user supplied | user supplied |
| Current rating | partial (unrated users may lack rating) | unavailable automatically | unavailable automatically |
| Source code | unavailable in MVP automatic mode | optional user supplied | optional user supplied |
| Complete account-wide history | unknown | unknown | unknown |

The public API uses `user.info` for requested handles and current rating, `user.status` with `from` and `count` for submissions, and `problemset.problems` for permitted canonical metadata enrichment when useful. The submission's embedded Problem object is the primary metadata source. `user.rating` supports contest rating history if later needed; current MVP ratings use `linked_profiles.rating` and its observation timestamp, avoiding unnecessary requests or a new history schema. Do not fetch unrelated personal fields returned by `user.info`. Keep only the necessary handle and rating information. If public sharing/storage rights for a metadata field are uncertain, omit that field pending clarification.

The capability response describes known supported access. Each profile and import returns actual `Coverage`: `contract_version`, `fields`, `history_scope`, `history_from`, `history_to`, `observed_at`, `reason`. Use stable field keys `identity`, `title`, `url`, `difficulty`, `topics`, `patterns`, `submissions`, `verdict`, `submitted_at`, `language`, `source_code`, `rating`, `solve_date`. Field values are `available`, `partial`, `unavailable`, `unknown`. In a manual import these reflect supplied observations with user attribution. `complete` requires a confirmed exhaustive declared scope; traversing the Codeforces API to the end is partial account-wide coverage because inaccessible and changing records may exist. Empty successful results are valid observations, with null history bounds if no dated records exist. Missing data never implies a zero solve count, zero rating or unsolved problem.

### 2.3 Enabling future authorized access

Keep a provider authorization record including official documentation or written permission, allowed endpoints, scopes, quotas, data retention/reuse terms, revocation, credential lifecycle, supported account regions and verified pagination. Validate sample data using consenting test accounts. Add an authorization callback only after provider support is established, with state validation and replay/CSRF protection. Use `credential_ref`, `credential_epoch`, `source_account_id` and `authorization_url` where appropriate. Enable `authorized` access and automatic sync only through the adapter capability configuration after acceptance tests. Disable a mode promptly when permission changes. Preserve imported personal learning records subject to applicable retention and user deletion rights.

## 3. Architecture and contracts

```mermaid
flowchart TD
    UI[Next.js PWA] --> API[FastAPI integration resources]
    API --> INT[Integration application service]
    INT --> CAP[Adapter registry and capability contracts]
    INT --> Q[(PostgreSQL jobs and sync guards)]
    S[Periodic discovery] --> Q
    Q --> W[Python background worker]
    W --> CAP
    CAP --> CF[Codeforces public adapter]
    CAP --> LC[LeetCode import adapter]
    CAP --> CC[CodeChef import adapter]
    CF --> LIMIT[Shared provider request coordinator]
    LIMIT --> HTTP[Codeforces documented API]
    W --> FILE[CSV and JSON reader]
    FILE --> N[Typed validation and normalization]
    CF --> N
    LC --> N
    CC --> N
    N --> MERGE[Library and evidence merge service]
    MERGE --> RET[Retention eligibility service]
    MERGE --> DB[(PostgreSQL user records)]
    RET --> DB
    INT --> DB
```

Suggested backend module boundaries under the existing application codebase, with exact package layout settled in implementation:

| Module | Responsibility |
| --- | --- |
| `integrations.contracts` | Pydantic/typed domain inputs, capabilities, coverage, normalized facts, checkpoint and classified provider errors |
| `integrations.adapters` | Registry and one adapter per supported platform, including identity parsing and mappings |
| `integrations.sync` | Profile validation, sync planning, bounded fetch and checkpoint orchestration |
| `integrations.imports` | Versioned file readers, validation, preview, artifact lifecycle and row orchestration |
| `integrations.rate_limit` | Provider-wide request permits, cooldowns and safe HTTP client |
| Library and retention services | Evidence resolution, canonical metadata, private overrides, eligibility/revision initialization and reconciliation |
| Job service | Durable enqueue, leases, fencing, retry, cancellation, recovery and status |

The adapter is deterministic for normalization, has no direct database write permission through its interface, and does not own FSRS or user status resolution. The application service provides explicit tenant and profile context. Network interfaces are separate from pure normalization so unit tests need no provider access.

### 3.1 Shared Python interface

The following is a design signature, to be implemented with typed structures and validated JSON serialization.

```python
class PlatformAdapter(Protocol):
    def get_capabilities(self) -> PlatformCapability: ...
    def normalize_handle(self, handle: str) -> NormalizedHandle: ...
    def normalize_problem_identity(self, raw: ProblemInput) -> IdentityResult: ...
    def normalize_problem(self, raw: ProblemInput, context: ObservationContext) -> ProblemFact: ...
    def normalize_submission(self, raw: SubmissionInput, context: ObservationContext) -> SubmissionFact: ...
    def classify_error(self, failure: ProviderFailure) -> ClassifiedError: ...

class SyncAdapter(PlatformAdapter, Protocol):
    async def validate_profile(self, profile: ProfileContext) -> ProfileObservation: ...
    async def fetch_profile_metadata(self, profile: ProfileContext) -> ProfileObservation: ...
    async def fetch_submissions(self, profile: ProfileContext, page: PageRequest) -> SubmissionPage: ...
```

`ManualImportAdapter` behavior is supplied by the platform's base normalization functions invoked on user-provided inputs. Registry resolution checks `access_mode` against current capabilities before returning a `SyncAdapter`. Provider HTTP requests pass through the shared coordinator even on retries. Adapters receive an approved credential reference only for an enabled authenticated mode. The `ProfileContext` includes profile UUID, normalized/display handle, access mode, source account ID when verified and credential epoch. Context never originates from a user-controlled `user_id`.

| Type | Required contract |
| --- | --- |
| `IdentityResult` | platform, normalized external ID or null, canonical URL or null, provisional label or null, identity confidence/reconciliation reason |
| `ProblemFact` | identity result, typed observed fields and status/solve evidence when supplied, origin, verification basis, source key and contract version |
| `SubmissionFact` | problem identity, account/remote scope, remote ID or null, dedup key, nullable verdict/time/language/code, field provenance and participation details |
| `ObservationContext` | verified tenant/job/profile scope, access mode, origin, observed time, contract version |
| `PageRequest` | adapter-owned typed cursor, bounded request size, fetch/scan purpose |
| `SubmissionPage` | normalized/raw bounded records, next adapter cursor, coverage delta, end-of-scope flag, observation time; malformed records fully accounted for before checkpoint advance |
| `ClassifiedError` | stable safe code/message, retryability, retry earliest time, authorization/capability action and coverage implications |

The shared import service accepts a bounded batch of normalized facts with row keys. It returns applied, duplicate, rejected or needs-reconciliation results, consistent with `ImportRow`. Adapters and readers can reject or flag individual ambiguous rows before merge; all attempted records are accounted for. Auto-pagination cursor semantics remain adapter-private. API collection pagination retains the approved opaque signed keyset cursors.

## 4. Identity normalization and field mappings

### 4.1 Profiles and problems

| Platform | Handle strategy | Normalized external problem ID | Examples |
| --- | --- | --- | --- |
| Codeforces | Trim, validate documented handle character set; use case-insensitive handle key and provider-returned casing when available. | Positive contest ID and uppercase problem index when reliable. Preserve contest identity across alternate supported URL forms. | `1899:A`, `1900:D2` |
| LeetCode | Trim; retain supplied casing for display; use lower-case key for confirmed case-insensitive ASCII handle conventions. Treat ambiguous identities conservatively. | Normalized lower-case problem slug from the supported `leetcode.com/problems/<slug>/` path. Slug is a current URL identity that may change. | `two-sum` |
| CodeChef | Trim; validate permitted ASCII handle syntax, retain display value; normalize case for confirmed case-insensitive handle conventions. | Uppercase problem code from an unambiguous supported practice/contest problem path. | `FLOW001` |

The exact supported handle grammars and URL variants should be exercised against official test records before release. Use conservative bounded character sets (letters, digits, `_`, `-` for handles) with adapter-specific rules; reject whitespace inside identifiers, control characters and any unsupported path/host parameters. Generic manual labels allow Unicode text. Do not silently change meaningful case or collapse distinct provider accounts when provider semantics are unconfirmed. On public Codeforces profile validation use the provider-returned handle as display value; if it differs by more than casing from the requested identity, ask for confirmation before changing account association. A handle change or relink to another account clears account-bound checkpoints, increments `credential_epoch` and starts validation/backfill. A provider's resolved handle is not proof the learner owns that account.

Codeforces problem IDs use the embedded `problem.contestId` and `problem.index`. Submission `contestId` is supporting context, not a substitute when embedded identity is ambiguous. Normalize supported `/contest/<id>/problem/<index>` and `/problemset/problem/<id>/<index>` to the same identity. Keep Gym links distinct in URL rendering where established; a known contest ID/index still uses the documented contest identity. A named problemset without reliable contest identity remains a private provisional entry until a documented stable namespace/equivalence is established. For CodeChef keep the problem code consistent across practice and contest links only if the code reliably identifies the same problem; hold ambiguous contextual variants for reconciliation. LeetCode numeric IDs alone remain provisional unless a trustworthy mapping to the slug or a future immutable identifier exists. Do not infer matches from titles or cross-platform similarities.

Validate absolute HTTPS links by exact allowlisted provider hosts and path shapes. Normalize harmless trailing slashes and remove approved display/query fragments; reject URL userinfo, unsupported origins/ports, encoded path-separator ambiguity and unsafe schemes. Store links as display/navigation data, never as remote fetch endpoints. If explicit ID and URL disagree, flag `IDENTITY_MISMATCH`. Reliable identity creates or resolves `problem_identities`; user-supplied metadata stays in private facts/overrides even when identity itself is shared. An unidentifiable problem requires title/private label or valid platform URL and remains provisional. Do not auto-merge provisional records with known canonical records solely on title.

### 4.2 Codeforces mapping

| Source field | Domain mapping |
| --- | --- |
| `problem.contestId`, `problem.index` | Normalized problem identity |
| `problem.name`, supported URL | Canonical title/link when permitted |
| `problem.rating` | Difficulty `{source_scale: "codeforces_rating", source_value: integer, band: null}` initially |
| `problem.tags` | Topics with source attribution; empty observed list distinct from missing field |
| `id` | Decimal string external submission ID |
| `creationTimeSeconds` | UTC instant, ISO 8601 when exposed to API |
| `programmingLanguage` | Source language string; optional separately normalized label in provenance |
| `verdict` | Normalized explicit verdict; preserve raw source verdict in evidence |
| `author.members`, `author.participantType`, `author.teamId` | Validate membership against requested account where provided; record only relevant participation/team indicator, never unrelated members' personal details |
| `user.info.rating` | Nullable current profile rating, timestamp when observed |

Difficulty uses the existing API `Difficulty` shape (`source_scale`, `source_value`, `band`). Codeforces numeric ratings remain native with `band=null` until a versioned calibration is tested. LeetCode user-reported easy/medium/hard may use `source_scale=leetcode_label`, `source_value` matching the user value and band if valid. CodeChef reported numeric rating uses `source_scale=codechef_rating`, nullable band. Unknown ratings/fields remain null. User-defined patterns are private. Raw times/memory/points, if useful and permitted, fit bounded typed source facts; they are not required analytics metrics for MVP.

### 4.3 Verdict, evidence and timestamps

| Provider verdict | Normalized verdict | Evidence |
| --- | --- | --- |
| `OK` | `accepted` | Accepted observation; beware preliminary contest judging and later rejudge |
| `TESTING`, `SUBMITTED` | `pending` | Submission occurred, final outcome unknown |
| `COMPILATION_ERROR` | `compilation_error` | Attempted |
| `WRONG_ANSWER`, `PARTIAL` | `wrong_answer`, `partial` respectively | Attempted; partial points are insufficient for accepted proof |
| `RUNTIME_ERROR`, `TIME_LIMIT_EXCEEDED`, `MEMORY_LIMIT_EXCEEDED`, `IDLENESS_LIMIT_EXCEEDED` | `runtime_error`, `time_limit`, `memory_limit`, `idleness_limit` | Attempted |
| Other documented failed/rejected variants | `failed` or `rejected`, retain raw value | Observed submission; determine reliability from provider semantics |
| Absent/future unknown verdict | null, retain raw value if allowed | Submission observed; status remains uncertain; no acceptance inference |

An accepted submission establishes solve evidence when the returned account association is reliable. Team submissions can be accepted evidence for that profile with team provenance; do not infer individual implementation or independent recall. Preliminary/pending records are revisited. A later explicitly changed verdict for the same submission updates the current projection and retains previous source observations. If other accepted submissions remain, the problem stays solved. If reliable source evidence explicitly revokes the only accepted evidence, recompute the effective evidence and flag conflict/eligibility review according to the user's active correction and approved library rules. No downgrade based on disappearance, truncation, rate limit, or missing verdict. Preserve all existing graded history and apply the existing retention suspension/eligibility transition transaction when a deliberate correction or confirmed invalidation changes effective solved status. Never create `unsolved` evidence from lack of a remote submission. `unsolved` is a user-entered planned problem state.

Convert all known source instants to UTC. For date-only solve facts preserve `solve_date_precision=date`, normalize to midnight in the learner's IANA timezone at import and retain original local date/timezone in provenance. Invalid or future solve times are rejected (small clock skew allowance for remote instants only). A timestamp identifies occurrence, while `observed_at` records when the fact was obtained. Never fabricate a date for an unknown historical solve. A known `first_solved_at` is the earliest supported accepted occurrence in available effective facts, not proof of the actual earliest solve ever. Disclose coverage; later discovery of older accepted evidence updates date metadata without replaying review history or resetting an existing schedule.

## 5. Codeforces synchronization design

### 5.1 Connection, scheduling and initial validation

`POST /profiles` with `platform=codeforces`, `access_mode=public_api`, handle and required idempotency/CSRF establishes a profile and enqueues initial sync in one tenant transaction. Validate syntax immediately, remote existence asynchronously via `user.info`. `Profile.status=active` indicates the connection has been requested and permitted, with job/coverage indicating ongoing validation; it does not assert successful retrieval. Invalid handle is a terminal job error with correction guidance; prevent recurring retries for a definitively invalid profile until reconnect/correction. Permit unlink and reconnect using checked versions and epoch. Manual mode may record a handle without making remote calls or scheduling work. Disconnected or manual profiles have null `next_sync_at`.

The periodic scheduler selects due active eligible profiles using `next_sync_at`, with capability checks and bounded candidate selection. The isolated dispatch role discovers IDs only, then tenant-context application service locks account/profile and acquires the existing `profile_sync_guards` slot with enqueue. Logical keys identify cadence slot or explicit request; retries retain the same job and import run. Advance nominal schedule atomically with enqueue, making the next due time jittered and rate-aware. Coalesce overlapping refresh requests with current jobs; valid requests may queue under provider capacity. An explicit refresh uses the same lease, rate and checkpoint rules.

### 5.2 Checkpoint structures

Use versioned typed JSONB in existing checkpoint columns. `linked_profiles.checkpoint` stores only the last completed scan boundary plus resumable historical/reconciliation position if applicable. `import_runs.checkpoint` stores in-progress state; the logical job owns a single profile epoch. Integers representing Codeforces submission IDs are serialized as decimal strings and compared numerically. Example shape (illustrative IDs):

```json
{
  "version": 1,
  "contract_version": "codeforces.v1",
  "profile_epoch": 1,
  "head_id": "3000",
  "history_backfill_complete": false,
  "last_reconciliation_at": null,
  "pending_submission_ids": ["2999"],
  "backfill_anchor": "2501"
}
```

```json
{
  "version": 1,
  "phase": "backfill",
  "prior_head_id": null,
  "scan_head_id": "3000",
  "last_durable_anchor_id": "2501",
  "offset_hint": 401,
  "page_size": 500,
  "overlap": 100,
  "end_of_scope": false,
  "pending_submission_ids": ["2999"],
  "pages_committed": 1
}
```

Bound pending ID lists and cursor size; the existing submissions table is authoritative for pending/affected submissions. If a pending ID cannot be represented in the cursor it remains discoverable by querying the user's profile-scoped pending submissions. Store rate state separately from learner checkpoints. A contract version or profile epoch mismatch invalidates a cursor; restart safely from current public head with deduplication.

### 5.3 Initial backfill

Use `user.status?handle=<validated-handle>&from=1&count=500`. Codeforces documents one-based offset paging sorted by decreasing submission ID. Page size 500, overlap 100 and a maximum of 5 provider pages per work quantum are initial tuning parameters subject to staging response size and quota measurements. Validate response envelope (`status`, `result`, optional `comment`) and strict bounds/schema before applying.

1. Capture the maximum ID in the first successful page as the scan head. Import all available observations in short database batches (default up to 100 records), including attempts and unknown verdicts.
2. Within each transaction apply evidence, update counters/row results and the durable sub-page progress. Store the page boundary only after every record in that page is applied, duplicate or explicitly rejected/reconciliation-pending. If a process crashes mid-page, repeat the page and consult durable row keys; counters cannot double count.
3. Request the next offset with page overlap. Retain the last durable ID as an anchor. Require overlap/anchor continuity and descending ID ordering; identical duplicate IDs with inconsistent payloads trigger reconciliation rather than silently skipping records.
4. If the anchor is missing due to concurrent head inserts, visibility changes or provider instability, re-anchor via overlapping pages near the previous offset, moving backward/forward in bounded steps. If continuity cannot be established, restart from head or mark the scan incomplete with the persisted last safe boundary. Never trust an offset alone across a retry. Re-fetch from head after a long pause to catch intervening new IDs, then resume old history via the anchor. Provider visibility changes can make an exact uninterrupted snapshot impossible; record that scope is partial.
5. A short/empty page is a candidate end; confirm using the contiguous scan and a final head recheck for arrivals or changed recent verdicts. If new arrivals exceed the bounded overlap, schedule another head pass rather than claiming an exhaustive snapshot. An empty first page is a successful observation with no dated bounds.
6. Publish the completed head checkpoint only after the corresponding contiguous head scan is committed. Maintain separate backfill progress until the older-history boundary completes. Initial backfill can yield with `retry_wait` or a supported continuation state between work quanta, with guard and checkpoint retained. A normal work-budget yield is not a failed attempt and must not exhaust retry budget. If the physical job implementation cannot distinguish yields from failed claims, use bounded continuation jobs with atomically transferred guard and durable scan position, keeping one active profile sync and explicit partial coverage.

A historical import initializes solved problems with estimated initial review eligibility in the same transaction, using trustworthy solve dates where available. The retention service exposes the backlog and planner batches initial reviews according to the study budget. The synchronization module never grades a review or sets FSRS parameters.

### 5.4 Incremental and reconciliation scans

For each nominal refresh fetch from offset 1, capture `scan_head_id`, and scan until the previously successful head is reached and a bounded overlap (initially 100 recent records) has been reread. Apply changed snapshots, including verdict transitions for existing IDs. Advance `head_id` to the maximum appropriately covered ID only when the boundary and recent overlap are processed and continuity checked. If the previous head does not appear within a bounded scan, continue safely in a later quantum or perform a broader rescan and mark coverage partial. Do not advance the successful head past an unresolved gap. Persist new/changed records independently of the boundary so crash recovery is replay-safe.

Reconciliation work uses available quota to revisit older pages, initially rotating older history at a weekly per-profile target and giving priority to pending/contested verdicts. A recent overlap may not capture very late rejudges, so the slower scan reduces this risk without claiming perfect historical consistency. Retrieving a different explicit final verdict is a new source observation; a missing submission is a coverage change. If a reconciliation sees an unexpectedly lower result count, retain history and report reduced scope. After a fresh successful head retrieval, schedule continued backfill/reconciliation as capacity permits. Manual refreshes use the same incrementality; they cannot force unbounded scans.

The provider returns offset pagination without a documented snapshot token or `since_id`, so the algorithm is best-effort, conservative and replayable. Coverage records both the observed time interval and known holes via safe `reason` values. A full scan reaching an endpoint's current end still does not prove every lifetime account submission was visible. Long gaps or unstable ordered results must show partial/unknown coverage rather than fabricated completeness. Pagination invariants are tested with simulated movement and exact deduplication checks.

### 5.5 Rate limit and fairness

The documented Codeforces maximum is one request per two seconds. Apply a conservative provider-wide start spacing of 2.2 seconds initially across all processes, endpoints, retries and metadata fetches. This is an internal ceiling until the documented quota scope is explicitly established; never distribute traffic across identities or egress routes to evade limits. Respect provider-specific throttling and any `Retry-After` header.

| Capacity calculation | Result |
| --- | --- |
| Published theoretical throughput | 0.5 requests/s; 43,200 requests/day; 900 requests/30 min |
| Initial 2.2 s spacing | ~0.455 requests/s; ~39,272/day; ~818/30 min |
| Approved HLD scenario | 1,000 profiles x 48 syncs/day = 48,000 jobs/day before additional calls |
| Earliest ideal cycle, 1,000 profiles, 1 call each at 2.2 s | ~36.7 minutes |
| Same with average 2 calls | ~73.3 minutes |

These are ideal ceilings. Provider latency, retries, paging and fairness further reduce throughput. A 30-minute target across all 1,000 profiles cannot be guaranteed even at the published limit. For an initial pilot, 600 profiles using one call every 30 minutes consume about 28,800 calls/day (roughly 73% of the conservative budget), leaving capacity for metadata, retries and backfills; adjust pilot admission and cadence based on measured calls per sync. Metadata is initially refreshed daily and on first connection, with bounded `user.info` batching if permitted. Public problemset enrichment is optional and cached with a daily refresh target if needed; embedded problem data avoids one request per problem. Do not poll ratings when no rating is available more often than metadata cadence.

Use a provider coordinator with persisted `next_permitted_at` and `blocked_until`, keyed by platform and permitted quota scope, using database time and row-level synchronization. The current migration head does not have a rate state relation. Add a narrowly scoped additive migration at implementation if this design is selected, e.g. `provider_rate_state(platform, quota_scope, next_permitted_at, blocked_until, version)` with no personal identifiers, unique provider/scope and narrowly granted coordinator permissions. Use short atomic permit acquisition, one in-flight dispatch slot with expiry/fencing or a single coordinated dispatcher, and ensure a paused/stale worker cannot start a delayed request after ownership has moved. Every provider HTTP start consumes a permit; retries and errors never refund it. No remote I/O inside a library transaction. A crashed holder may waste a slot; correctness and provider compliance take precedence. Coordinator unavailable means defer requests. In-process counters alone are insufficient for multiple workers.

Schedule overdue head updates fairly by age, avoid starvation from one prolific profile or backfill, and allow a bounded priority boost for interactive refresh and first connection. Reserve initial budget classes (70% head/interactive, 20% backfill/reconciliation, 10% metadata/retry with borrowing when classes are idle); tune empirically while respecting the global cap. Apply jitter to nominal scheduling (initial ±10% spread, clamped to provider backoff), a per-profile manual refresh cooldown (initial 5 minutes from accepted refresh when no active job exists), per-account request admission limits and bounded work quantum. An active job coalesces refresh first. A throttled new request returns `429` with `Retry-After` and `retry_after_seconds`; a queued refresh returns `202` and exposes estimated scheduling through job/profile times. Workers compute deferral from shared quota and cooldown rather than spin or hold leases while waiting. Backoff and queue age adapt `next_sync_at` without treating deferral as provider success.

## 6. Manual and bulk import contract v1

Manual problem creation, correction and submission entry use the existing `/problems`, `/problems/{id}` and `/problems/{id}/submissions` contracts. Bulk import uses `POST /imports/preview` multipart `platform`, `format` (`csv` or `json`) and `file`; `POST /imports` accepts `upload_id` with `apply_valid_rows=true`. Each upload contains one platform. The submit freezes validated input and digest. Profile association is optional and must be owned/compatible when available; the current bulk HTTP contract selects platform rather than an account. A manually supplied account or submission identifier does not establish authentic account ownership.

### 6.1 CSV template

UTF-8 (optional BOM), RFC 4180-style comma-separated header and quoted cells, LF or CRLF. Contract v1 uses `schema_version` column with value `1` (omitted for simple v1 templates); optional columns may be omitted. Reject duplicate or unrecognized non-versioned headers. CSV uses flattened optional submission and approach fields; typed arrays and difficulty objects are JSON text within quoted cells. Empty cells mean omitted/unknown, not an intentional override.

```csv
schema_version,external_id,title,status,solved_at,topics
1,two-sum,Two Sum,solved,2026-12-01,"[""arrays"",""hash table""]"
1,valid-parentheses,Valid Parentheses,attempted,,"[""stack""]"
```

### 6.2 JSON template

Use a JSON object with `schema_version: 1`, `platform`, `rows`. Require `platform` to match upload platform. Optional null values represent unknowns; omit absent optional values; reject duplicate JSON object keys and unknown keys. A simple v1 row has the same logical fields as the CSV layout. Nested `difficulty`, `topics`, `patterns` are native JSON; optional submission and approach fields use the common flat names so readers converge on the same normalized row type.

```json
{
  "schema_version": 1,
  "platform": "leetcode",
  "rows": [
    {
      "client_row_id": "781c4a8c-5b4b-45ac-a73b-13d2bc6738be",
      "external_id": "two-sum",
      "url": "https://leetcode.com/problems/two-sum/",
      "title": "Two Sum",
      "status": "solved",
      "solved_at": "2026-12-01",
      "difficulty": {"source_scale": "leetcode_label", "source_value": "easy", "band": "easy"},
      "topics": ["arrays", "hash table"],
      "approach_label": "Hash map approach",
      "approach_explanation": "Store previously visited values."
    },
    {"external_id": "valid-parentheses", "status": "attempted"}
  ]
}
```

### 6.3 Row fields and validation

| Field(s) | Requirement and validation |
| --- | --- |
| `schema_version`, `platform` | CSV optional v1 marker/platform; JSON wrapper required; row-level platform if present must match upload. Reject unsupported versions. |
| `client_row_id` | Optional UUID. When supplied, stable submission row identifier scoped to user's platform and row purpose. |
| `external_id`, `title`, `url` | At least one valid identity/label/link. Use adapter normalization. Title max 512 characters; identifier max 128; URL max 2048. Ambiguous identity may become provisional; contradictory ID and URL need correction. |
| `status` | Required exact `solved`, `attempted`, `unsolved`. Only solved can carry `solved_at`. |
| `solved_at` | Optional ISO date or timezone-bearing ISO-8601 date-time. Preserve precision; reject impossible dates and future occurrence. Null permitted. |
| `difficulty` | Optional object conforming to API `Difficulty`; provider native value and nullable band. Reject nonfinite numbers and unsupported values. |
| `topics`, `patterns` | Optional arrays of trimmed nonblank strings. Deduplicate exact normalized tags, max 100 entries each and 100 characters per tag; preserve original user text for attribution as needed. |
| `submission_id`, `submission_verdict`, `submission_time`, `language`, `source_code` | Optional single submission per row. Time is an offset-bearing ISO instant; verdict normalized to supported vocabulary or retained user text with unknown mapping. Max ID 128, language 100, verdict 100 characters. Limit code to 128 KiB UTF-8. If any submission data is present, require submission ID, stable client row ID or a conservative fingerprint using row content; report ambiguous identity. User-entered accepted submission can contribute user-asserted solved evidence, with a warning if it conflicts with the stated status. Do not store a fabricated submission when all fields absent. |
| `approach_kind`, `approach_label`, `approach_explanation`, `approach_code`, `approach_language`, `time_complexity`, `space_complexity`, `observations`, `mistakes`, `edge_cases` | Optional single private approach. Default `original` and label `Imported approach` when content exists; `alternative` allowed. Label max 256, language max 100, complexity max 256, text fields max 32 KiB each, code max 128 KiB. Require at least one substantive approach field if approach kind/label only supplied. Preserve existing original as specified in merge rules. |

Limits are initial configurable implementation defaults, to be load-tested. Maximum 10 MiB uploaded bytes and 10,000 data rows, plus bounded JSON depth (initial 16) and parser memory. Reject unsupported files including archives, invalid UTF-8, NUL/control characters in identifiers, malformed quoted CSV and unsafe structural inputs. Allow valid newlines in notes and code. Use streaming/bounded readers and reject oversized input before allocating it; title, tag and code strings are inert escaped text. CSV file formats do not execute spreadsheet formulas; escape any formula-like exported cells when exporting CSV. Do not accept provider passwords, cookies, credentials, third-party protected content or commands as part of a row. Unknown fields are rejected with specific validation feedback, and users can correct data through supported APIs.

One row represents a problem observation and optionally one submission and one approach. Multiple submissions for the same problem use multiple rows with distinct submission identities. Repeated rows may reference the same canonical problem without duplicating its library entry. A platform ID/URL confidently resolving an existing record uses that record. A title-only record uses stable client identity or an exact scoped content identity for repeated import and is otherwise provisional; no fuzzy matching. Unknown status is represented through the available evidence/verification, while the required effective status remains the approved three-state enum.

### 6.4 Preview, application and retry

1. Validate authentication, CSRF, capability and file bounds. Save encrypted private artifact through an opaque reference and store digest, size, format, platform, contract version and row count in `import_uploads`. Staged bytes and preview expire after the baseline proposed 24 hours, except accepted in-progress imports retain required bytes until terminal status.
2. Parse/validate all bounded rows and compare identities/dedup keys with the user's current library. Preview performs no library writes. Return `ImportPreview` totals, safe warnings and bounded `sample_rows` (initial 50). Total `valid` includes valid duplicate/reconciliation candidates and `invalid` is disjoint; duplicate/reconciliation are subcounts of valid, not additional rows. A structurally unreadable document returns a request validation error rather than misleading row totals.
3. Submit requires `apply_valid_rows=true`, same tenant and unexpired artifact. Freeze content digest and normalized contract version, bind the existing upload to one job and import run in the transaction, return `202`. Repeated submission of the same upload resolves the same job. Recheck actual input digest and version before parsing in worker. A changed artifact is terminal, with user guidance to preview again.
4. Worker revalidates the normalized rows against current state and processes bounded chunks. Preview results are advisory because library state may change. The existing unique constraints and locks resolve races. Persist a result for each row, including invalid and ambiguous rows. `needs_reconciliation` may identify an existing or provisional private record; no unsafe implicit merge. If a worker deliberately leaves a row unapplied pending user choice, expose the candidate through the library reconciliation workflow and classify job outcome accordingly. For rows creating a provisional record, report that record for user-assisted linking.
5. `row_number` is 1-based data record ordinal (CSV header excluded, multiline CSV cells count as one record), not physical line number. `row_key` identifies this job's physical record, e.g. `bulk:v1:42`; stable cross-job content/client keys are separate. Duplicate input lines are counted separately as seen, but produce one durable domain observation. The job's `seen` count equals unique processed row results. Reconciliation-pending is a separate outcome and can account for the difference between seen and the OpenAPI applied/duplicates/rejected counts; expose detailed remaining outcomes through `/imports/{job_id}/rows`.
6. Retry an accepted partial/failed import only when remaining work is recoverable and artifact is available. Resume from last committed physical row/batch; verify digest again and replay safely. A row with immutable terminal diagnostics does not need processing again merely because the job retried. Correct rejected records by editing or uploading a corrected file. Purge temporary input on expiry/erasure and follow the baseline 7-day temporary result/idempotency and proposed 30-day detailed diagnostics policies, preserving domain facts and submission keys beyond those windows. An explicit retry after expiry returns `409 IMPORT_INPUT_UNAVAILABLE`.

## 7. Deduplication, provenance and merge transaction

### 7.1 Identity and idempotency keys

| Level | Key or constraint | Effect |
| --- | --- | --- |
| Shared problem | `UNIQUE(platform,external_id)` | One canonical identity across tenants for a reliable platform identity |
| Learner problem | Partial unique `(user_id,problem_id)` for live identified records | One live learner record per known platform problem |
| Source observation | `UNIQUE(user_id,origin,source_key)` | Replay of same observation is a no-op; changed facts retained |
| Submission | `UNIQUE(user_id,platform,dedup_key)` | One current projection per reliable submission identity |
| Import result | `UNIQUE(import_job_id,row_key)` | Exact batch retry does not inflate progress |
| Automatic profile sync | `profile_sync_guards.profile_id` plus unique job key | One nonterminal sync per profile |
| HTTP mutation | Existing `idempotency_records` user, operation, key and request hash | Same retry returns original operation result; mismatched request conflict |

Encode compound keys with unambiguous length-delimited components or hash canonical versioned JSON, never unsafe string concatenation. Use SHA-256 on canonical normalized UTF-8 JSON (sorted object keys, explicit null semantics, normalized IDs and dates; preserve meaningful user content). Do not include wall-clock observation timestamps in semantic replay fingerprints. Keep algorithm version stable and migrate/reconcile safely on future key changes.

For Codeforces submissions with reliable remote ID, use `cf:submission:<decimal-id>` within the user's platform namespace because the provider identifies submissions by their unique ID. Validate associated problem/account scope; team submissions linked through more than one of the learner's profiles deduplicate the submission projection while retaining distinct profile-scoped observations. Source keys include profile UUID/account scope, remote ID and normalized observation fingerprint; canonical problems use their platform ID and field observation fingerprint where needed. For LeetCode/CodeChef manual IDs, include a verified account namespace only when available; otherwise isolate asserted external IDs in a manual namespace plus relevant problem/account context, and reconcile with an automatic source ID only when trustworthy identity is established. Do not allow a user-asserted ID to overwrite a conflicting genuinely retrieved submission. When a source-confirmed ID definitively matches the manual submission, attach source provenance and update source-owned fields while preserving learner-entered code and original evidence.

For missing or untrusted remote IDs use `client_row_id` when supplied and scoped consistently to problem/submission purpose. Otherwise derive stable content fingerprint from identity, asserted verdict, timestamp, language and optional code/content digest. Repeated identical complete imports deduplicate. A weak fingerprint without sufficient distinguishing evidence may represent multiple real attempts; retain it as a separate explicit occurrence when user supplies a new stable client row ID, and request reconciliation if ambiguous. Do not assume all submissions of the same problem on one date are one submission. A manual problem observation with no submission does not create one. For title-only rows the exact user-scoped content/client key can identify an idempotent repeat of the same provisional record; similar titles cannot establish identity. `source_key` for user/manual/bulk includes stable normalized observation identity/content hash, with upload-run provenance on the first occurrence and row results on later replays. Changes to manual status use immutable evidence and the approved explicit correction path.

Automatic row key identifies submission and normalized source snapshot so overlapping page duplicates cannot inflate counters; a new verdict snapshot can create a new result in the same job. `seen` denotes uniquely processed observation rows, not total provider items fetched including repeats. Raw request count and fetch record count remain operational telemetry. Import-run `rows_seen` and outcome counters advance with successful insertion of row result, never unconditionally. For user-supplied approach imports key the approach observation and preserve private original approach; a repeated exact observation is a no-op. If a different imported approach would overwrite the existing original, create a labeled alternative with attribution or request user choice on an actual conflict; never overwrite personal notebook content. Keep repeated alternatives deduplicated using same normalized observation key under the learner problem lock.

### 7.2 Provenance schemas

Use existing typed/versioned JSONB fields `source_records.facts`, `submissions.field_provenance` and `canonical_fields`. The factual payload records only permitted necessary attributes, rather than retaining an entire provider response. Example `source_records.facts` shape:

```json
{
  "schema_version": 1,
  "platform": "codeforces",
  "external_problem_id": "1899:A",
  "external_submission_id": "3000",
  "status": "solved",
  "verification_basis": "public_api_accepted_submission",
  "account_ownership": "user_asserted",
  "verdict_raw": "OK",
  "participation": {"type": "PRACTICE", "team": false},
  "solve_date_precision": "instant",
  "fields": {
    "verdict": {"value": "accepted", "availability": "available", "verification": "source_confirmed", "observed_at": "2026-12-24T10:00:00Z"},
    "source_code": {"value": null, "availability": "unavailable", "verification": null, "observed_at": "2026-12-24T10:00:00Z"}
  }
}
```

The enclosing record has `origin`, `source_key`, `contract_version`, `linked_profile_id`, `import_run_id`, `observed_at`, `occurred_at` and `user_problem_id`. The above `fields` use the OpenAPI `FieldObservation` shape; avoid duplicating source code in observation payloads or logs. Keep private code in user-controlled submission or approach fields. Remote identity changes, verdict changes and explicit user assertions create distinct immutable source records. Current projection updates only from reliable newer/source-owned facts, preserving attribution and older facts; use deterministic freshness ordering if late retries return older observations. Unknown/unavailable facts do not erase earlier reliable values or explicit overrides. `canonical_fields.availability` uses its approved `observed/unavailable/unknown` vocabulary, mapped to API coverage values at read time. Only authorized public canonical metadata writes use the worker role. Manual data remains in user-private source facts/overrides.

### 7.3 Atomic merge and status resolution

Follow the approved lock ordering in `DATABASE_API_DESIGN.md` (account, profile/job, sorted learner problem IDs, revision state, sessions, plans). Lock canonical identity and candidate rows consistently. In a short transaction:

1. Establish trusted tenant context using transaction-local `set_config('dsa.user_id',...)`, check active account under shared lock, lease token/expiry, job cancellation and profile epoch/status/guard. For API manual actions verify ownership, optimistic version and operation idempotency instead of a lease.
2. Resolve canonical identity and live user problem, using unique indexes and conflict-safe inserts; a reliable identity creates one private record per tenant. A possible match to an unresolved provisional record surfaces reconciliation. Re-read after uniqueness conflicts under lock.
3. Upsert permitted canonical fields; append distinct source facts. Upsert submission projection by dedup identity with field-level provenance. A remote submission tied to an inconsistent problem/account association is a conflict, not an automatic move. Store row-specific safe error or reconciliation candidate.
4. Resolve private display fields using explicit user overrides, known prior source/manual facts and canonical defaults. Derive effective status from reliable accepted evidence, observed attempts and explicit corrections. Keep active user status correction until cleared, report `conflicting` with competing facts, and never downgrade a solve based on missing/partial coverage. `source_confirmed` refers to the observed verdict/account association, while public handle ownership remains asserted. Manual/bulk solve claims are `user_asserted`, even when a manually entered ID resembles a provider record. `unknown` denotes insufficient reliable status evidence. Conflicting observations do not create independent solve metrics.
5. Transition to eligible solved state atomically initializes or restores retention state and a due occurrence per baseline. Preserve existing card state, due date, graded history, notes and plan overrides on replay or metadata update. A genuinely resolved eligibility change uses shared retention behavior and audit. Reconciliation of two live records follows the approved library protocol, including explicit schedule choice when both have graded history. Keep aliases and immutable events reachable through survivor; never merge schedules by replaying combined review histories.
6. Persist `import_row_results`, progress counters, checkpoint and relevant coverage together. Commit; return stable IDs. Roll back the entire batch on unhandled failure. Use savepoints for expected row-level validation/constraint failures where safe, or prevalidate before the transaction. Retry deadlocks with the same row keys and checkpoint, avoiding double counts.

Races between manual correction, bulk import, source sync and review completion must resolve against freshly locked state. Source merge never clears a user override or updates immutable review events. Canonical metadata updates refresh library search projections through bounded fan-out on eligible existing mechanism; reads resolve fresh canonical fields where required. If separate durable fan-out work becomes necessary, add a migration/contract deliberately; the current job kind constraint contains only `sync`, `bulk_import`, `export`, `account_delete`.

## 8. Durable execution, retries and recovery

Use the approved PostgreSQL queue abstraction and `jobs`, `import_runs`, `job_attempts`, `job_actions`, `profile_sync_guards`, not a parallel transport as an integration dependency. An established SQL-backed queue library is preferred if it can satisfy the lease and transaction requirements; acceptance is gated by crash and redelivery tests. The logical lifecycle in the current SQL/OpenAPI is:

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running: claim lease
    retry_wait --> running: available and claimed
    running --> retry_wait: deferred or retryable failure
    running --> succeeded: planned scope processed
    running --> partial: retained work and unresolved remainder
    running --> failed: terminal error without useful committed work
    queued --> canceled: cancel
    retry_wait --> canceled: cancel
    running --> canceled: fence and stop
    failed --> queued: eligible explicit retry
    partial --> queued: eligible explicit retry
```

`partial` is a terminal outcome, not a substitute for active backfill. Use a continuation strategy consistent with Section 5.3 while work remains scheduled within a logical sync; expose job progress and profile coverage. Job status `succeeded` describes completion of the planned retrieval, which can have partial source coverage; an automatic job with a successfully retrieved public page is not evidence of exhaustive account history. Mixed valid and rejected bulk rows produce `partial`; all rejected rows produce `failed`, with row feedback. All duplicate valid rows can produce `succeeded` since input is processed. A canceled job preserves committed data and reports coverage to date; subsequent new refresh can resume valid checkpoint state without rerunning user-erased or disconnected work.

### 8.1 Claim, lease and transaction boundaries

- Atomic claim uses `FOR UPDATE SKIP LOCKED` on eligible queued/retry-wait jobs, sets `running`, `attempt`, random lease token, lease expiry and started time. Use the isolated dispatch role's narrow grants for job claim/discovery; record attempts via trusted tenant worker context. Recovery detects claims without a corresponding attempt record and safely repairs audit. Domain writes always run as `dsa_worker` with verified tenant context.
- Initial lease 120 seconds, heartbeat 30 seconds where necessary; network connect/read timeout initially 5/20 seconds, total response deadline 30 seconds, bounded bytes and bounded batches. Tune under staging load. Request permit and network calls occur outside data mutation transactions. No long database locks while waiting for the provider.
- Before every batch and terminal update, verify the exact lease token, unexpired lease, job/profile state, profile epoch and no account deletion/cancel request. Expired leases receive a new random token on recovery. Stale worker may have made a request but cannot commit. Lease-based fencing is mandatory for every checkpoint, counters, rating, coverage and `last_success_at` update.
- Guard is acquired atomically with job creation and released atomically with terminal state. Reaper recovers expired leases and orphan guards transactionally, never releases an active replacement guard. Check row locks and references to prevent races. Cancellation of a queued/retry-wait job is immediate; running cancellation sets `cancel_requested_at` and worker stops between bounded operations. Account deletion or profile disconnect invalidates work using account status and epoch, including in-flight response commits.
- Use normal work quantum of up to 5 pages or 30 seconds of active work excluding global provider wait, whichever comes first. Job budget/yield must preserve guard and checkpoint and not consume failure retry allowance; current `attempt` counts claims, so implementation must either budget separate claim allowances for continuation and bump safely before yielding, or transfer a continuation job atomically under guard with logical linkage. Record actual provider failures separately in typed checkpoint/attempt audit and bound both processing work and failure cycles. Choose and prove the physical queue continuation mechanism during LLD; do not silently treat successful batch yields as failed attempts.

### 8.2 Failure classification and policies

Proposed operational defaults: up to five consecutive failed execution attempts for transient source/file/storage operations per logical recovery cycle; exponential backoff from 30 seconds, cap 30 minutes, full jitter with provider minimum retry delay; reset consecutive failure budget only after durable progress. Global quota deferral/ordinary continuation does not burn failure budget. Periodic scheduling also applies source-level backoff/circuit state, initially open after five consecutive provider-wide transient failures in a short interval, allow a single probe after 60 seconds or provider delay, increase cooldown if repeated failures. For longer outages reduce polling; no aggressive retries on each profile.

| Error code | Cause | Action | User-facing guidance |
| --- | --- | --- | --- |
| `PROVIDER_RATE_LIMITED` | HTTP 429 or Codeforces `FAILED` with call limit comment | Set shared blocked time; defer, honor provider retry; coalesce | Rate limited, retry scheduled at displayed time |
| `PROVIDER_UNAVAILABLE` | Timeout, DNS/TLS/network transient failure, HTTP 5xx | Bounded retry/backoff, shared circuit | Provider temporarily unavailable; existing history retained |
| `PROVIDER_RESPONSE_INVALID` | Invalid JSON/envelope/schema, unexpected ordering, oversized response | Retry bounded transient case; pause contract-breaking source, mark coverage uncertain | Unable to read provider response; retry later |
| `HISTORY_GAP` | Lost pagination anchor, cursor drift or newer-than-budget arrivals | Resume safe anchor/restart head and partial coverage | More history may be available; synchronization incomplete |
| `PROFILE_NOT_FOUND` | Confirmed invalid/unknown handle | Terminal; suspend automatic scheduling for this profile until corrected | Check profile handle and reconnect |
| `PROFILE_CHANGED` | Epoch/access/handle mismatch | Fence/cancel old job; explicit retry returns 409 | Refresh or connect the updated profile |
| `AUTHORIZATION_REQUIRED` | Future authorized token revoked/expired, permission denied | Set reauthorization-required, stop until permitted reconnect | Reconnect authorized account |
| `ACCESS_MODE_UNAVAILABLE` | Capability disabled or restricted provider | Fail fast; reject auto-sync request with 409/422 as contract appropriate | Manual/CSV/JSON import available |
| `INVALID_IMPORT_FORMAT` | File/version/header/encoding invalid | Reject preview or terminal artifact validation | Correct format and upload again |
| `ROW_INVALID` / `IDENTITY_MISMATCH` | Invalid data, contradictions or unsupported fields | Reject row with safe code/message; preserve valid rows | Correct highlighted row fields |
| `NEEDS_RECONCILIATION` | Ambiguous match/conflicting identity | Record candidate and route to reconciliation | Choose correct problem in library |
| `IMPORT_INPUT_UNAVAILABLE` | Expired/unavailable/digest mismatch upload | Terminal or retry 409; require new preview | Upload file again |
| `JOB_CANCELED` | User cancellation/disconnect/deletion or obsolete job | Stop new work, retain committed records unless account erasure | Import canceled; see retained progress |
| `INTERNAL_TRANSIENT` | Retryable DB/artifact failure | Roll back batch, retry same checkpoint with bounded backoff | Temporary issue; retry scheduled |

HTTP errors distinguish invalid input, state conflict, authorization, ownership and provider capacity using existing RFC 9457 `Problem` envelope (`code`, `request_id`, optional `field_errors`, `retry_after_seconds`). Job/row errors use existing `{code,message}`. Never expose raw provider exception/comment, upstream body, credentials, code snippets or another tenant's identifiers. A Provider `FAILED` response may arrive with HTTP 200; classify from validated status and safe known comment categories. Do not retry a confirmed access prohibition via another endpoint. Unrecognized provider failures are initially safe unknown/transient with bounded retries and contract investigation; they cannot result in fake success or coverage advancement.

### 8.3 Retry and failure recovery

Terminal failure after committed useful facts is `partial` at exhausted/recoverable boundary with error and committed results. Failure before committing useful work is `failed`, unless all observed rows simply duplicate valid facts and planned retrieval succeeded. Explicit retry checks ownership, terminal status, remaining recoverable work, access/epoch, artifact, guard and quotas. Acquire the guard and requeue the same logical job with its durable checkpoint and row results; increase bounded attempt allowance and append `job_actions.retry`. A concurrent automatic refresh may acquire the guard first; in that case coalesce or return conflict with current job information, avoiding simultaneous jobs. On a crash between provider fetch and transaction, restart at last committed cursor. On a crash after commit and before acknowledgement, replay deduplicates row results. On timeout with unknown DB commit outcome, re-read durable row/checkpoint state. After an outage, resume with jitter and fair quota; avoid burst catch-up of missed cadence slots. Test backup/restore and deletion suppression as approved HLD/DB gates before beta.

## 9. User-visible coverage, freshness and integration APIs

Existing API schemas and routes are sufficient for MVP without a breaking change. Use `GET /platforms` for capabilities, profile `coverage` and rating observation for actual retrieval, `GET /imports/{job_id}` and `/rows` for job progress, `/jobs/{id}` for poll/retry/cancel and `/problems/{id}/sources`/`submissions` for evidence. The profile creation endpoint returns `201` and the initial job when automatic; refresh/import submit return `202`, Location and safe polling hints. Use `poll_after_seconds` initially 2–5 seconds while active, slower/retry-aware while deferred. Stop polling terminal jobs. Respect existing signed collection cursors, idempotency, no-store cache headers and ETags on profile mutation. The frontend must distinguish source capability, connection state, job state, verification and coverage; none alone determines the others.

| UI state | Derivation and display |
| --- | --- |
| Awaiting initial sync | Active public profile, no successful retrieval, initial job queued/running/retry-wait |
| Syncing / importing | Active job plus committed counters and per-row feedback. Unknown total on remote history; avoid false percentage. |
| Up to date within target | Last successful head observation within nominal interval, coverage label shown |
| Delayed by quota or queue | `retry_wait`/next available time or age beyond target, safe reason and next scheduled time |
| Partial history | `coverage.history_scope=partial` or `unknown`, known bounds and safe reason; show if backfill is ongoing |
| Error with retained data | Last attempted job failed/partial, previous last success continues to display, error and retry advice |
| Manual history | Manual mode, last recorded import time/coverage, automatic refresh unavailable |
| Disconnected | Connection disabled; imported records remain under user's control, next sync null |
| Reauthorization required | Authorized mode later; explicit reconnect workflow, no background retries until authorization |

`last_attempt_at` records actual attempt time, excluding simple quota-only waiting; `last_success_at` advances upon successful contiguous planned head retrieval and commit. Distinguish partial account history from incomplete latest head scan: the former can have fresh `last_success_at`, the latter retains earlier last success and exposes current partial progress. `rating_observed_at` separately timestamps a successful rating observation; absence/unrated is represented by null only when reliably observed, provider failure retains last known value and age. `Coverage.observed_at` timestamps actual field/history observations. `history_from/to` are observed date bounds (not evidence of continuity or lifetime exhaustiveness). Dashboard aggregates use live learner problems, source-confirmed versus user-recorded counts, observed activity/time windows, nullable unavailable ratings and data coverage. A count of recorded solves remains meaningful even if overall source history is incomplete. Display the distinction prominently. For manual bulk rows with unknown date, omit them from dated activity counts while still counting recorded solves.

Suggested metrics: provider requests by method/outcome, permit wait/cooldown, average/p95 calls per head sync, periodic and interactive job age, head freshness distribution (p50/p95 and proportion older than 30/60 minutes), backlog age, history completion by accessible scope, retry/cancel/partial rates, invalid rows, dedup hit rate, checkpoint regressions, lease recoveries, job/interactive DB latency and reconciliation reversal count. Measure eligible automatic job success (HLD target at least 95%) separately from coverage, deliberate cancellation and quota deferral; report denominator, period, completed jobs and outstanding/stale profiles to avoid survivor bias. Keep request/job correlation IDs, no raw profile handles in global telemetry. Monitor ordinary dashboard/review API p95 under 500 ms within approved test envelope, provider outages and queue pressure independent of interactive availability.

## 10. Security, privacy and provider terms

- Public sync begins only for an explicitly connected profile. A learner asserts their relationship to the handle; communicate that provider data can be public and handle association is not verified ownership. Import only necessary learning data for that user's requested source. Avoid collecting contact details, real names, unrelated users/party members or additional public profile information. No unrestricted third-party data collection or impersonation features.
- Use official fixed HTTPS API origin, documented methods and encoded validated parameters, TLS verification, bounded redirects (prefer disallow external redirects), timeouts and response size limits. No server-side fetch of user-entered URLs, website-internal endpoints, unofficial aggregators, scraped pages, browser/session tokens, proxy rotation or rate-limit evasion. Recheck source terms and permission before launch, periodically (proposed quarterly) and whenever provider behavior/policies change. A capability can be disabled independently of library availability.
- No source credential collection in MVP. Future approved authorization uses least privilege, encrypted secrets/secret manager references, separate access context, redacted logs, revocation and epoch fencing. No raw passwords/cookies/API secrets in imports, UI, URLs/logs or job payloads. Signed Codeforces source retrieval is explicitly deferred by PI-06.
- Application authorization plus forced RLS and composite ownership FKs under `dsa_api`, `dsa_worker`, `dsa_dispatch`, `dsa_deletion` and isolated identity role from migration `005_security`. Use trusted transaction-local tenant context, verify owning profile/upload/job/request, enforce account active shared lock and narrow per-role grants. Dispatch only discovers/claims allowed metadata; it must not read notes or submission code. An additive coordinator schema receives narrowly scoped grants without granting general RLS bypass.
- Canonical identity and eligible public metadata can be shared; user-provided title, solve status, corrections, code, approaches, source observations, review/plan state and linked profiles are private. User-uploaded code/text are inert, sanitized/escaped in the UI and never executed. Respect copyright and provider terms; link to original problems, accept only user-controlled authorized personal notes/code and authorized shared metadata. Avoid storing or redistributing premium question statements, editorials or third-party solutions. Never send learner code or profile data to AI services as part of MVP.
- Protect artifacts with encryption, private storage refs and per-request authorization. Enforce request size, row, parser complexity, per-user job and refresh budgets. Expire abandoned uploads and temporary row diagnostics/idempotency records according to the database baseline. User exports include attributable learning records and available timestamps/verification; respect erasure of uploaded code, jobs, profile data and dependent private records. Disconnect cancels automatic work, revokes future credentials and retains imported personal records. Account deletion fences concurrent work and erases personal data, temporary artifacts and secrets using approved deletion/backup controls. Shared metadata may remain where it holds no personal data.

## 11. Test strategy and acceptance gates

Use synthetic fixtures and explicitly authorized test-account observations; pin provider contract fixtures with retrieval date and parser version. Unit and property tests run offline, HTTP contract tests use a fake provider, integration/concurrency tests use PostgreSQL and real roles. A small, rate-limited staging smoke test against documented Codeforces endpoints verifies current live behavior. No automated permission probes against LeetCode/CodeChef internal APIs. Their manual workflows undergo the same contract and end-to-end tests.

| Area | Representative acceptance fixtures |
| --- | --- |
| Access/capability | Codeforces active public mode; unsupported authorized/public mode rejected for other providers; manual modes do not schedule sync; handle ownership labels; invalid handle action |
| Identity | Alternate Codeforces paths normalize same ID; distinct indexes and named/problemset ambiguity; slug normalization and changed slug reconciliation; CodeChef case/contest variants; ID/URL disagreement; title-only provisional; cross-platform identical titles stay separate |
| Submission dedup | Same remote ID twice; multiple real attempts at same timestamp; manual same client row repeated; same ID on conflicting problem; team submission through two profiles; explicit changed verdict snapshots |
| Verdicts/dates | `OK`, failed, missing/future verdict, pending-to-accepted, explicit rejudge; multiple accepted submissions; missing/unknown dates; UTC offset, date-only timezone/DST, earlier accepted discovery; no downgrade on missing provider result |
| Pagination | Zero results, short page, exact-size page, overlap duplicates, inserts at head, removed/hidden anchor, moving offset, mid-page crash, changed verdict inside overlap, pending older than overlap, partial historical backfill, bounded restart, old contract version. Verify all accessible fixture IDs processed without silent cursor gap and no count inflation. |
| Rate coordination | Two workers and overlapping schedulers, provider `FAILED` at HTTP 200 with rate comment, HTTP 429 Retry-After, permit crash/expiry, request delay/stale permit, circuit recovery, interactive fairness and starvation prevention; assert recorded request starts respect configured spacing |
| Manual import | Valid CSV/JSON equivalence, BOM and quoted multiline cells, malformed headers/JSON, duplicate keys, oversized file/rows/fields, unknown values, mixed platforms, partially valid rows, repeated whole upload, expired artifact, concurrent preview/apply mutation, submission and approach attribution, row diagnostics without private code |
| Library integrity | Source update with private metadata overrides, accepted replay preserves notebook/due/history, initial solved creates exactly one due occurrence, conflict and status clear, duplicate originals preserved as alternatives, both-reviewed reconciliation requires explicit choice |
| Job recovery | Crash before fetch/batch/ack, expired lease takeover, stale worker commit rejected, retry and guard collision, continuation and bounded failures, cancel before/during network, disconnect/reconnect epoch, account deletion race, partial terminal diagnostics, explicit retry resumes recoverable remainder |
| Tenant/security | Cross-tenant access to profiles, jobs, uploads, source/submissions, private artifacts and code denied under actual service roles; missing tenant context denied; dispatcher limited to columns; injection/URL allowlist/SSRF tests; storage expiry and deletion |
| UI and API | Existing OpenAPI schema conformance, preview and row pagination, refresh coalescing/429 retry hints, previous success after failure, partial coverage even on successful job, delayed freshness, rating unknown and no history; complete import → initial review flow for each source |
| Capacity/recovery | Fake-provider load with 1,000 profiles and 500,000 records; interactive 50 concurrent users; verify quota compliance and realistic age/freshness, queue DB contention, ordinary API latency, managed PostgreSQL restore/RPO/RTO per HLD |

Do not assert full-history or 30-minute universal capacity from a simulated pass. Live staging verifies method field semantics, real page sizes/limits, public data visibility and API response categories. Record the measured pilot capacity and adjust operational admission/scheduling. Exit criteria for integration implementation include all three import flows, working Codeforces automatic connection and refresh, idempotent repeated import, accurate coverage/errors and independent user data isolation. Keep CI verification independent of external provider availability. Provider terms/access reviews and beta operational gates remain release prerequisites.

## 12. Implementation sequence and schema/API traceability

| Milestone | Deliverables and exit condition |
| --- | --- |
| I1 — Contracts | Typed adapters, identity normalization, capability registry, coverage and error schemas; fixtures for all platforms. Existing API definition retained. |
| I2 — Shared persistence | Library merge, provenance, submission dedup and provisional reconciliation using migration 002; transactional solved eligibility integrated with retention service (migration 003). PostgreSQL/RLS invariants pass. |
| I3 — Manual ingestion | Format v1 readers, preview, frozen artifact, submit and bounded merge with row feedback, recovery and expiry (migration 004). All three platforms usable manually. |
| I4 — Codeforces adapter | Official public endpoints, safe HTTP, pending/verdict mapping, initial page and incremental checkpoints. Offline contract tests plus rate-limited staging probe pass. |
| I5 — Durable automatic sync | Scheduler, shared permit state, guard, leases/fencing, continuation, retries and disconnect/deletion recovery. Select compatible queue implementation and additive coordination migration/grants when required. Concurrent tests pass. |
| I6 — API/PWA integration | Profile capability/connect/refresh, bulk preview/status/retry/cancel, library source evidence and dashboard freshness/coverage; existing OpenAPI response conformance. |
| I7 — Beta preparation | Queue/provider load tests, security and erasure tests, measured pilot quota/cadence, operational metrics and recovery runbook; end-to-end import → review for all three platforms. |

Codeforces is the only required automatic adapter and its public API contract is the first remote integration implemented. I2/I3 establish reusable ingest correctness before extensive remote backfill testing; I4 can be developed against the normalized interface concurrently when repository implementation structure permits. Provider authorization for LeetCode and CodeChef is an optional capability expansion and does not gate the approved three-platform manual/bulk MVP. No vendor-specific access is silently substituted for missing permission.

| Existing artifact | Integration contract use |
| --- | --- |
| `001_identity.sql` | Account status, preferences and user timezone, trusted tenant identity |
| `002_library.sql` | `linked_profiles`, `problem_identities`, `canonical_fields`, `user_problems`, `source_records`, `submissions`, `approaches`, ownership constraints |
| `003_retention_planning.sql` | Atomic initialization/eligibility transitions, immutable review history, due occurrences and plan consistency |
| `004_jobs.sql` | `jobs`, `import_runs`, `import_uploads`, `import_row_results`, `job_attempts`, `job_actions`, `profile_sync_guards` and idempotency |
| `005_security.sql` | Forced RLS, narrow dispatch and worker roles, canonical write restrictions |
| `api/openapi.json` | `/platforms`, `/profiles`, `/imports`, `/jobs`, `/problems`, source/submission/reconciliation endpoints, `Coverage`, `PlatformCapability`, `ImportRun`, `ImportRow`, `Job` |

No baseline migration or OpenAPI mutation is required to approve this specification. The shared provider limiter physical coordination state and queue continuation mechanic are explicit implementation/LLD work. If additive schema is selected for provider state or durable continuation, make a reviewed forward migration after `005_security`, preserve existing contracts and add tests for grants, multi-worker rate coordination, recovery, deletion and schema compatibility. Validate all versioned JSONB formats through Pydantic/application services. Any future authorization callback and genuinely new job types require explicit API/schema additions and permission verification. Keep existing approved schemas as the source of truth for public wire shapes.

## 13. Design completion and next phase readiness

| Gate | Status |
| --- | --- |
| PRD, HLD, database/API baseline and migrations reviewed | Complete |
| Current official provider discovery and constraints documented | Complete for MVP design; LeetCode/CodeChef authorized access unconfirmed and disabled |
| PI-01 through PI-06 | Approved by Ayan |
| Adapter, normalized identity, import, synchronization, coverage, security and recovery specifications | Finalized |
| Automated adapter and live provider validation | Pending implementation/staging |
| PostgreSQL queue continuation/limiter, credential-free provider integration and role testing | Pending implementation/staging |
| Adaptive scheduler library, initialization and mode/grading detailed design | Pending next detailed-design activity |
| UX flows, build plan, provider/hosting selection and other Phase 0 exit criteria | Pending as applicable under approved baselines |

**04 — Platform Integrations is complete at the design level. Ready to proceed to the next project design activity, the detailed retention/FSRS and revision engine design.** This is still PRD Phase 0 (discovery and design). The project enters Phase 1 MVP implementation when remaining detailed design and key UX flows are agreed, with implementation and staging gates tracked. The integration specification does not establish production deployment readiness or authorize unverified provider automation. No live API integration, migration change or runtime acceptance tests were performed as part of this document design activity.
