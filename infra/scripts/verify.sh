#!/bin/sh
set -eu

# A unique Compose project keeps smoke fixtures and cleanup off the development DB.
project="dsa-check-$(openssl rand -hex 8)"
stack() {
    docker compose --env-file .env.local -p "$project" -f compose.yaml -f infra/verify.yaml "$@"
}
sql() {
    stack exec -T db psql -X -v ON_ERROR_STOP=1 -U local_schema_admin -d dsa -At "$@"
}
trap 'stack down --volumes' EXIT

stack up -d --wait db
stack run --rm --no-deps provision
stack run --rm --no-deps migrate python -m alembic -c backend/alembic.ini upgrade 004_jobs
test "$(sql -c 'SELECT version_num FROM public.alembic_version')" = 004_jobs
sql -c "INSERT INTO dsa.users(id) VALUES ('11111111-1111-4111-8111-111111111111')"

stack up -d --wait --wait-timeout 90
test "$(sql -c 'SELECT version_num FROM public.alembic_version')" = 010_minimum_rating
test "$(sql -c "SELECT count(*) FROM pg_tables WHERE schemaname='dsa'")" = 35
test "$(sql -c "SELECT count(*) FROM pg_roles WHERE rolname IN
  ('local_owner','local_api','local_identity','local_dispatch','local_worker','local_deletion')
  AND rolcanlogin AND NOT rolsuper AND NOT rolbypassrls")" = 6
sql < backend/migrations/tests/tenant_and_review.sql
test "$(sql -c 'SELECT id FROM dsa.users')" = 11111111-1111-4111-8111-111111111111

stack run --rm --no-deps migrate
stack exec -T api python -c 'from importlib.metadata import version; assert version("fsrs") == "6.3.4"'
stack exec -T api python -m unittest -v backend.tests.test_security backend.tests.test_library backend.tests.test_learning backend.tests.test_mastery
stack exec -T web node --input-type=module < infra/scripts/security-smoke.mjs
stack stop api
stack exec -T web node --input-type=module <<'JS'
import assert from "node:assert/strict";
for (const [path, status] of [["live", 200], ["ready", 503]]) {
  const response = await fetch("http://127.0.0.1:10000/health/" + path);
  assert.equal(response.status, status);
  assert.match(response.headers.get("cache-control"), /no-store/);
}
JS
stack up -d --wait --wait-timeout 90
echo "M1, M2 and M3 migration, security, isolation and recovery checks passed."
