"""Generate a Render Blueprint as JSON-compatible YAML from release digests."""

import argparse
import json
import re


def generate(env, owner, origin, digests):
    if (
        env not in ("staging", "production")
        or not re.fullmatch("[a-z0-9-]+", owner)
        or not re.fullmatch(r"https://[a-z0-9.-]+", origin)
    ):
        raise ValueError("Invalid deployment identity")
    if len(digests) != 3 or not all(
        re.fullmatch("sha256:[0-9a-f]{64}", d) for d in digests
    ):
        raise ValueError("Three immutable digests required")
    prefix = "dsa-" + env + "-"
    services = []

    def add(name, kind, image, secrets, command=None, schedule=None, **values):
        repo = ["web", "backend", "ops"][image]
        variables = {"APP_ENV": env, **values}
        service = {
            "name": prefix + name,
            "type": kind,
            "region": "singapore",
            "runtime": "image",
            "plan": "1c-2g" if kind == "pserv" else "0.5c-512mb",
            "image": {
                "url": f"ghcr.io/{owner}/dsa-{repo}@{digests[image]}",
                "creds": "ghcr-read",
            },
            "envVars": [{"key": k, "value": v} for k, v in variables.items()]
            + [{"key": k, "sync": False} for k in secrets.split()],
        }
        if schedule:
            service["schedule"] = schedule
        else:
            service["maxShutdownDelaySeconds"] = 90
        if command:
            service["dockerCommand"] = command
        if kind == "web":
            service["healthCheckPath"] = "/health/ready"
        services.append(service)

    aws = " AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY AWS_DEFAULT_REGION "
    storage = aws + " ARTIFACT_BUCKET RECOVERY_BUCKET "
    ledger = " LEDGER_BUCKET LEDGER_KMS_KEY DELETION_LEDGER_HMAC_KEY "
    dispatch = " DSA_DISPATCH_DATABASE_URL "
    db = dispatch + " DSA_WORKER_DATABASE_URL "
    runner = "python -m backend.app.operations "
    add(
        "web",
        "web",
        0,
        "API_GATEWAY_SECRET API_INTERNAL_ORIGIN",
        APP_ORIGIN=origin,
        NODE_EXTRA_CA_CERTS="/etc/secrets/internal-ca.pem",
    )
    add(
        "api",
        "pserv",
        1,
        storage
        + ledger
        + "ARTIFACT_KMS_KEY API_GATEWAY_SECRET DSA_API_DATABASE_URL DSA_IDENTITY_DATABASE_URL DSA_DELETION_DATABASE_URL AUTH0_ISSUER AUTH0_CLIENT_ID AUTH0_CLIENT_SECRET CSRF_KEY SESSION_DIGEST_KEY OIDC_TRANSACTION_KEY",
        "python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 10000 --no-access-log --no-proxy-headers --ssl-certfile /etc/secrets/api.pem --ssl-keyfile /etc/secrets/api.key",
        APP_ORIGIN=origin,
        CODEFORCES_ENABLED="false",
        AUTH0_CALLBACK_URL=origin + "/api/v1/auth/callback",
    )
    add(
        "jobs",
        "worker",
        1,
        db + storage + "ARTIFACT_KMS_KEY",
        runner + "jobs",
        CODEFORCES_ENABLED="false",
    )
    add(
        "deletion",
        "worker",
        1,
        dispatch
        + storage
        + ledger
        + "DSA_DELETION_DATABASE_URL AUTH0_ISSUER AUTH0_MANAGEMENT_CLIENT_ID AUTH0_MANAGEMENT_CLIENT_SECRET AUTH0_MGMT_AUDIENCE",
        runner + "deletion",
    )
    add(
        "discovery",
        "cron",
        1,
        db + storage,
        runner + "discover",
        "* * * * *",
        CODEFORCES_ENABLED="false",
    )
    add(
        "sweep",
        "cron",
        1,
        "DSA_WORKER_DATABASE_URL " + storage,
        runner + "sweep",
        "17 * * * *",
    )
    add(
        "backup",
        "cron",
        2,
        storage
        + "PGHOST PGDATABASE PGUSER PGPASSWORD BACKUP_INGEST_BUCKET BACKUP_KMS_KEY BACKUP_AGE_RECIPIENT",
        "python /srv/backup.py",
        "*/30 * * * *",
        PGSSLMODE="verify-full",
        PGSSLROOTCERT="/etc/secrets/pg-ca.pem",
    )
    return {
        "services": services,
        "databases": [
            {
                "name": prefix + "db",
                "region": "singapore",
                "plan": "1c-2g",
                "postgresMajorVersion": "17",
                "diskSizeGB": 20,
                "storageAutoscalingEnabled": False,
                "ipAllowList": [],
            }
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("env", "owner", "origin", "web", "backend", "ops"):
        parser.add_argument(arg)
    args = parser.parse_args()
    print(
        json.dumps(
            generate(
                args.env, args.owner, args.origin, [args.web, args.backend, args.ops]
            ),
            indent=2,
        )
    )
