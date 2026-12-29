#!/bin/sh
# Never accepts a target URL. A new isolated Compose project and volume per run.
set -eu
project="dsa-load-$(openssl rand -hex 8)"
stack() {
 docker compose --env-file .env.local -p "$project" -f compose.yaml -f infra/verify.yaml "$@"
}
trap 'stack down --volumes' EXIT
stack up -d --wait --wait-timeout 120 api
stack exec -T db psql -X -U local_schema_admin -d dsa -v ON_ERROR_STOP=1 <<'SQL'
SET search_path=dsa,pg_catalog;
INSERT INTO users(id) SELECT ('aaaaaaaa-0000-4000-8000-'||lpad(n::text,12,'0'))::uuid FROM generate_series(1,1000) n;
INSERT INTO preferences(user_id) SELECT id FROM users;
DO $$
BEGIN
 FOR batch IN 0..49 LOOP
 INSERT INTO user_problems(user_id,platform,provisional_label,status,verification)
 SELECT id,'leetcode','Fixture '||n,'attempted','user_asserted'
 FROM (SELECT id FROM users ORDER BY id OFFSET batch*20 LIMIT 20) u CROSS JOIN generate_series(1,500) n;
 COMMIT;
 END LOOP;
END $$;
ANALYZE;
SELECT count(*) AS owned_records FROM user_problems;
SQL
stack exec -T -e PYTHONPATH=/srv api python - < infra/scripts/beta-load.py
docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' $(stack ps -q api db)
