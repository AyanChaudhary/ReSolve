#!/bin/sh
set -eu
umask 077
test -f .env.local || { echo "Create .env.local first with sh infra/scripts/local-env.sh" >&2; exit 1; }
for key in SESSION_DIGEST_KEY CSRF_KEY OIDC_TRANSACTION_KEY DELETION_LEDGER_HMAC_KEY; do
    if ! grep -q "^${key}=" .env.local; then
        value="$(openssl rand -hex 32)"
        printf '\n%s=%s\n' "$key" "$value" >> .env.local
    fi
done
