# PostgreSQL migrations

This is the executable MVP baseline for [DATABASE_API_DESIGN.md](../../DATABASE_API_DESIGN.md), [PRD.md](../../PRD.md) and [HLD.md](../../HLD.md). The API contract is [api/openapi.json](../../api/openapi.json). PostgreSQL 16+ is the intended compatible baseline; the deployment version must be confirmed with the selected managed database.

## Migration sequence

| Revision | Contents |
| --- | --- |
| 001_identity | User identity, preferences, sessions and audit |
| 002_library | Shared canonical identity, permitted metadata and owner-scoped learning records |
| 003_retention_planning | Versioned FSRS state, immutable review events, schedules, sessions, due opportunities and plans |
| 004_jobs | Durable jobs, import checkpoints, sync guards, exports, deletion receipts and idempotency |
| 005_security | Forced RLS, tenant-context policies, distinct service-role grants and timestamp triggers |
| 006_coordination | Single global Codeforces rate coordinator and expiry-only owner discovery for dispatcher |
| 007_mastery | Versioned concept nodes and append-only learning events with forced tenant isolation, owner export access and cascade deletion |

The SQL files are executed by the Alembic revisions inside the migration transaction. Migrations are forward-only because reversing the baseline would destroy user data. For a failed migration, roll back its transaction, correct the cause and rerun. Disaster recovery uses a verified database backup and forward repair migration.

## Run on a fresh development or staging database

1. Install migration dependencies in an isolated Python environment.

   ```sh
   python -m venv .venv
   source .venv/bin/activate
   python -m pip install -r backend/requirements-migrations.txt
   ```

2. Using a database administrator connection, provision the five NOLOGIN service group roles once.

   ```sh
   psql "$DSA_ADMIN_DSN" -v ON_ERROR_STOP=1 -f backend/migrations/provision_roles.sql
   ```

   Create separate deployment-managed login roles and grant each the appropriate group role. API, worker, identity, dispatch and deletion services must use isolated credentials. The migration login owns the schema and must have the authority to create the schema and grant privileges. Runtime logins must have neither schema ownership nor superuser/BYPASSRLS privileges.

3. Set `DSA_DATABASE_URL` securely in the environment to the migration login's SQLAlchemy PostgreSQL URL (driver `postgresql+psycopg`). Run from the repository root.

   ```sh
   python -m alembic -c backend/alembic.ini upgrade head
   python -m alembic -c backend/alembic.ini current
   ```

   The current head is `007_mastery`. The database records migration version in `public.alembic_version` and domain tables in schema `dsa`.

4. On a disposable database, run the rollback-only smoke test using an administrator authorized to assume the service roles.

   ```sh
   psql "$DSA_ADMIN_DSN" -v ON_ERROR_STOP=1 -f backend/migrations/tests/tenant_and_review.sql
   ```

## Runtime integration contracts

After verifying user authentication or claiming a tenant job, open a transaction and set the tenant context using a bound parameter, e.g. execute `SELECT set_config('dsa.user_id', :verified_user_id, true)` through SQLAlchemy. The context must come from trusted application identity or a verified job, never directly from a request body. Configure SQLAlchemy models with schema `dsa`. All tenant mutations must hold the required locks, validate account status, and increment resource versions explicitly. RLS provides an additional ownership boundary.

Service roles:

- `dsa_api` handles authenticated, tenant-scoped application operations.
- `dsa_worker` handles authorized source ingest, job batches and tenant-private artifact operations.
- `dsa_identity` performs isolated authentication lookup and account provisioning.
- `dsa_dispatch` can discover and claim job rows using narrow column grants. Domain writes occur in a separate tenant-scoped worker transaction.
- `dsa_deletion` operates the isolated receipt lookup and account-erasure coordination. A successful physical user deletion cascades through the tenant data.

Runtime implementation still needs the provider-backed identity flows, job lease fencing and rate coordination, account deletion/recovery coordination, artifact lifecycle, source normalization, Py-FSRS version/serialization, domain transaction services and Pydantic/FastAPI models. The schema permits known/unknown source and review fields and does not seed a fabricated FSRS configuration. The versioned JSONB shapes require application validation. Upload bytes can be purged while preserving the upload metadata referenced by completed import jobs. The retention policy and backup deletion suppression ledger are deployment launch gates documented in the design.

## Verification completed

- The five SQL revisions applied in order in an isolated PostgreSQL-compatible PGlite environment.
- The complete Alembic chain ran on a fresh temporary PostgreSQL 19 beta server, reached `005_security (head)`, and a repeated upgrade succeeded. The test database contained 32 domain tables.
- The tenant/review smoke test passed in both environments. It checks duplicate live identities, atomic graded review state/evidence, immutable review grants, cross-tenant reads and foreign keys, missing tenant context, and tenant-scoped account cascade.
- The OpenAPI 3.1 contract passed Swagger Parser validation; all 58 design routes were accounted for, with 70 component schemas.

Tested Alembic 1.20.1, SQLAlchemy 2.1.10 and psycopg 3.3.11. The actual managed PostgreSQL version, service-login grants, concurrent workload, provider-specific contracts and recovery objectives need staging validation before beta. No production database was modified.

## Next design activity

Proceed to **04 — Platform Integrations**. Establish the Codeforces adapter contract, authorized source capabilities and manual/bulk import formats for all three platforms. Document stable external identities, verified solve/submission evidence, pagination/checkpoint semantics, rate limits, coverage, error classification and idempotent merge fixtures. Use those findings to refine the adapter-specific JSON contracts within this migration/API baseline.
