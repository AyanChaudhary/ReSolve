# Chat 12 security handoff

## Running the implementation

Use the [local startup and verification commands](README.md). Existing M1 checkouts can add only missing keys with `sh infra/scripts/upgrade-local-keys.sh`. Retain the independent session, CSRF, transaction and ledger keys. Do not rotate the ledger key without a recovery plan for earlier records.

For interactive development, configure an isolated Auth0 regular web application with Universal Login, registration, email verification, recovery, RS256 and client secret POST. Register the exact callback `http://localhost:3000/api/v1/auth/callback`. The Compose origin is `http://localhost:3000`. Use a browser supporting Secure cookies on localhost. All remote environments require HTTPS. The login always prompts for authentication, including when returning to deletion settings. Logout revokes the current local session. It leaves Auth0 SSO management with the provider.

Add these variables to the ignored local environment or a secret manager. Keep the management application separate, restricted to deleting users in the isolated tenant.

| Variables | Consumer |
| --- | --- |
| `AUTH0_ISSUER` | API and deletion worker. Exact HTTPS issuer with trailing slash |
| `AUTH0_CLIENT_ID`, `AUTH0_CLIENT_SECRET`, `AUTH0_CALLBACK_URL` | API. Compose supplies the local callback |
| `AUTH0_MANAGEMENT_CLIENT_ID`, `AUTH0_MANAGEMENT_CLIENT_SECRET`, `AUTH0_MGMT_AUDIENCE` | Deletion worker only. Use the Management API audience for that tenant |
| `APP_ORIGIN`, `API_INTERNAL_ORIGIN` | Canonical browser origin and fixed private API destination. Only the web server uses the latter |
| `ARTIFACT_BUCKET`, `RECOVERY_BUCKET`, `LEDGER_BUCKET` | Outside local Compose, use separate private, versioned buckets, KMS permissions and scoped AWS credentials. Restrict API to artifact reads and intent writes. Only purge workers need version deletion on artifact buckets |

The local API and workers use independent artifact and ledger volumes. Local ledger storage shares a Docker host with the DB and provides no independent disaster recovery. Use synthetic data only. Missing management credentials prevent provider cleanup. Do not start a real deletion drill without them. The worker issues an actual provider deletion outside the mocked suite.

## Contract and boundaries

* Migrations 001–005 are unchanged. The web gateway allowlists implemented routes and forwards only selected cookies and headers. Production ingress must overwrite untrusted forwarding headers before enabling `TRUST_INGRESS_CLIENT_IP=true`. Without that setting the anonymous limiter groups traffic under one proxy. Disable query logging at every hop.
* Keep one API process. One-time OIDC state, nonce and verifier expire after ten minutes in its memory. A restart invalidates pending logins. The opaque cookie contains only a handle. Use a shared atomic store before scaling out. The session cookie lasts seven days, with a server-side 24-hour idle limit. The separate recent-auth cookie binds provider authentication time to that session for up to ten minutes.
* For new tenant routes, use the function-scoped dependency in [account.py](backend/app/account.py). The verified session supplies the internal ID. Acquire the account lock first, keep SQL in the same transaction, and retain explicit resource ownership checks plus forced RLS. Application role checks reject a swapped service login. Use a new transaction and verified job owner for worker access.
* `GET /api/v1/me` returns the proposed additive `X-CSRF-Token` response header. The OpenAPI file and generated client include it. Review this change before release. Send it from memory on mutations with exact Origin. Use strong quoted versions on PATCH. Preferences affect future work and preserve existing schedules. Display names are limited to 120 printable characters. The initial export quota is five per rolling day.
* Only the display theme persists in browser storage. Private pages render a generic loading state before authenticated fetches. No service worker is installed. Onboarding saves or skips preferences. Source import and first-review steps explain the upcoming features. The later library and review modules must supply those actions and record activation after a graded review.
* Export snapshots include the contract collections and referenced global records. The worker buffers the snapshot in memory. Benchmark large histories and move to bounded streaming before beta. Downloads require an active session and expire after 24 hours.
* Deletion records a proposed intent before DB commit, revokes sessions, fences work and blocks login. Acceptance requires a separate confirmed ledger write. A worker can resume from the committed job after interruption. The receipt is displayed once, stored as a digest and sent only as a bearer to the status route. A lost response can lose the receipt. Do not restore access to recover it. Failed jobs after five attempts need operator reconciliation. Reconcile completion markers with database commit status before treating cleanup as final.

## Verification and Chat 13

Run `sh infra/scripts/verify.sh` after building both images. This uses an unpublished ephemeral Compose stack, disables background polling and invokes worker ticks explicitly. The signed-token suite mocks Auth0 transport and management deletion. No test login route exists. The two expected simulated storage outages log only the request ID and exception class.

| Check | Evidence |
| --- | --- |
| OIDC, verified identity, nonce, state, replay, PKCE, issuer, audience, expiry, safe redirects, rotation and throttling | [Integration tests](backend/tests/test_security.py) |
| Origin, CSRF, logout, recent authentication, idle and absolute expiry, stale edits, consent history, same-email separation, cross-tenant access, export expiry and interrupted deletion | [Integration tests](backend/tests/test_security.py) |
| 004 to 005 upgrade, absent context, write isolation, role permissions, recovery and repeat migration | [Compose verification](infra/scripts/verify.sh) and [SQL tests](backend/migrations/tests/tenant_and_review.sql) |
| Gateway host and Origin rejection, secure cookies, callback failure, no-store private SSR shell and security headers | [Gateway smoke checks](infra/scripts/security-smoke.mjs) |

Chat 13 can build on the local API and worker foundations. Before remote release verify the live Auth0 login, signup, recovery, reauthentication and deletion flows, browser back/visibility and cross-tab behavior, ingress TLS and logging, AWS version purge and independent recovery ledger replay. Restore in quarantine, invalidate all restored sessions by rotating the session and CSRF keys, reconcile proposed records and reapply confirmed deletions before enabling traffic. The M3 job and storage milestone owns full recovery automation, credential cleanup adapters, lifecycle enforcement, concurrency and failure drills.
