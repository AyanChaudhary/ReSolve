#!/bin/sh
set -eu
project="dsa-drill-$(openssl rand -hex 8)"
stack() {
 docker compose --env-file .env.local -p "$project" -f compose.yaml -f infra/verify.yaml "$@"
}
trap 'stack down --volumes' EXIT
stack up -d --wait --wait-timeout 120 api
stack exec -T api python -m unittest backend.tests.test_learning.Learning.test_plan backend.tests.test_mastery.Mastery.test_history
stack stop api
stack exec -T db sh -eu <<'DRILL'
export PGUSER=local_schema_admin
start=$(date +%s)
pg_dump -Fc -d dsa -f /tmp/synthetic.dump
pg_restore --list /tmp/synthetic.dump >/dev/null
createdb restored
pg_restore --exit-on-error -d restored /tmp/synthetic.dump
for database in dsa restored; do
 psql -X -v ON_ERROR_STOP=1 -At -d "$database" >"/tmp/$database.counts" <<'SQL'
select version_num from public.alembic_version;
select count(*) from dsa.users;
select count(*) from dsa.review_events;
select count(*) from dsa.plan_items where status='completed';
select count(*) from dsa.learning_events;
select count(*) from pg_class where relnamespace='dsa'::regnamespace and relforcerowsecurity;
SQL
done
test "$(cat /tmp/dsa.counts)" = "$(cat /tmp/restored.counts)"
test "$(sed -n 3p /tmp/restored.counts)" = 1
test "$(sed -n 5p /tmp/restored.counts)" -gt 0
psql -X -v ON_ERROR_STOP=1 -d restored <<'SQL'
update dsa.app_sessions set revoked_at=now();
set role local_api;
do $$ begin
 if exists(select from dsa.review_events) or exists(select from dsa.learning_events) then raise exception 'RLS mismatch'; end if;
end $$;
SQL
cat /tmp/restored.counts
echo "Local synthetic restore and RLS check passed in $(($(date +%s)-start)) seconds"
DRILL
