#!/bin/sh
set -eu
project="dsa-browser-$(openssl rand -hex 8)"
tmp=$(mktemp -d)
stack() {
    docker compose --env-file .env.local -p "$project" -f compose.yaml -f infra/verify.yaml -f infra/browser.yaml "$@"
}
trap 'stack down --volumes; unlink "$tmp/key.pem"; unlink "$tmp/cert.pem"; rmdir "$tmp"' EXIT
openssl req -newkey rsa:2048 -nodes -x509 -days 1 -subj /CN=localhost -keyout "$tmp/key.pem" -out "$tmp/cert.pem" 2>/dev/null
stack up -d --wait --wait-timeout 90
stack exec -T api python - <<'PY' | node infra/scripts/browser-check.cjs "$tmp"
import os
os.environ.update(APP_ORIGIN="http://localhost:3000",AUTH0_CALLBACK_URL="http://localhost:3000/api/v1/auth/callback")
from backend.tests.test_security import Security, SESSION
for identity in ("browser-fixture","mastery-fixture","modes-fixture","design-fixture"):
    test=Security()
    try:
        test.setUp()
        test.login(identity)
        print(test.client.cookies[SESSION])
    finally:
        test.doCleanups()
PY
