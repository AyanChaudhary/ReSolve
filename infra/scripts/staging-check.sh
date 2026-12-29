#!/bin/sh
set -eu
project="dsa-private-$(openssl rand -hex 8)"
TEST_PKI=$(mktemp -d "$PWD/.env-test.XXXXXX")
TEST_GATEWAY=$(openssl rand -hex 32)
export TEST_PKI TEST_GATEWAY
stack() {
 docker compose --env-file .env.local -p "$project" -f compose.yaml -f infra/verify.yaml -f infra/staging-test.yaml "$@"
}
cleanup() {
 stack down --volumes
 for file in cert.pem key.pem; do
  if [ -f "$TEST_PKI/$file" ]; then unlink "$TEST_PKI/$file"; fi
 done
 rmdir "$TEST_PKI"
}
trap cleanup EXIT
openssl req -newkey rsa:2048 -nodes -x509 -days 1 -subj /CN=api -addext subjectAltName=DNS:api -keyout "$TEST_PKI/key.pem" -out "$TEST_PKI/cert.pem" 2>/dev/null
chmod 444 "$TEST_PKI/key.pem" "$TEST_PKI/cert.pem"
stack up -d --wait --wait-timeout 90
stack exec -T web node --input-type=module <<'JS'
import assert from "node:assert/strict";
import http from "node:http";
const direct=await fetch("https://api:10000/api/v1/me");
assert.equal(direct.status,403);
function get(host) {
 return new Promise((resolve,reject)=>{
  http.get("http://127.0.0.1:10000/api/v1/me",{headers:{host,"x-dsa-gateway":"untrusted"}},res=>{
   res.resume();
   resolve(res.statusCode);
  }).on("error",reject);
 });
}
assert.equal(await get("learn.invalid"),401);
assert.equal(await get("wrong.invalid"),403);
console.log("Verified private TLS, direct request denial, gateway secret replacement and Host checks");
JS
stack exec -T api python - <<'PY'
from backend.app.jobs import capabilities
from backend.app.operations import main
assert not capabilities("codeforces")["automatic_sync_available"]
main("discover")
print("Provider disabled and empty discovery cycle passed")
PY
