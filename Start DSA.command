#!/bin/sh
# Local development only. Uses the dedicated Colima context and existing volume.
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export DOCKER_CONTEXT=colima-dsa
if ! docker info >/dev/null 2>&1; then
    colima start --profile dsa --activate=false
fi
if ! test -f .env.local; then
    sh infra/scripts/local-env.sh
    printf '\nLOCAL_DEMO_LOGIN=true\n' >>.env.local
fi
if grep -q '^LOCAL_DEMO_LOGIN=true$' .env.local; then
    sh infra/scripts/personal-key.sh
fi
if command -v ollama >/dev/null 2>&1 && ! curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
    OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:11434 nohup ollama serve </dev/null >/dev/null 2>&1 &
fi
docker compose --env-file .env.local up -d --wait --wait-timeout 120
curl -fsS http://localhost:3000/health/ready
printf '\nOpen http://localhost:3000/sign-in\n'
if test -f .env.personal-key; then
    echo "Copy your private key with pbcopy < .env.personal-key from this folder."
fi
