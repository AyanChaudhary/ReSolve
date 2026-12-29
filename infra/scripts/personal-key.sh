#!/bin/sh
set -eu
umask 077
test -f .env.local
if grep -q '^LOCAL_KEY_DIGEST=' .env.local || test -e .env.personal-key; then
 echo 'Existing key configuration left unchanged.'
 exit 0
fi
openssl rand -hex 24 > .env.personal-key
digest=$(tr -d '\n' <.env.personal-key | openssl dgst -sha256 | awk '{print $NF}')
printf '\nLOCAL_KEY_DIGEST=%s\n' "$digest" >>.env.local
echo 'Key created. Copy it with pbcopy < .env.personal-key'
