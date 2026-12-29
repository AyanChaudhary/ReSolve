"""Ingest only. Verification in the recovery account is a separate operation."""

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from subprocess import PIPE, Popen, run
from tempfile import TemporaryDirectory
from uuid import uuid4

import boto3
import psycopg


def main():
    env = os.environ
    if env["PGSSLMODE"] != "verify-full":
        raise RuntimeError("Verified database TLS required")
    client = boto3.client("s3")
    bucket = env["BACKUP_INGEST_BUCKET"]
    if bucket in (env["ARTIFACT_BUCKET"], env["RECOVERY_BUCKET"]):
        raise RuntimeError("Separate backup bucket required")
    with TemporaryDirectory() as tmp, psycopg.connect("") as db:
        db.execute("set transaction isolation level repeatable read, read only")
        db.execute("set local row_security=off")
        stamp, snapshot, head = db.execute(
            "select transaction_timestamp(),pg_export_snapshot(),version_num from public.alembic_version"
        ).fetchone()
        if head != "010_minimum_rating":
            raise RuntimeError("Unknown revision")
        counts = {
            table: db.execute(f"select count(*) from dsa.{table}").fetchone()[0]
            for table in ("users", "user_problems", "review_events", "daily_plans")
        }
        prefix = (
            ("daily" if stamp.hour == 0 and stamp.minute < 30 else "frequent")
            + "/"
            + stamp.strftime("%Y%m%dT%H%M%SZ")
            + "-"
            + str(uuid4())
            + "/"
        )
        metadata = {
            "source_time": stamp.isoformat(),
            "head": head,
            "counts": counts,
            "files": {},
        }
        recipient = env["BACKUP_AGE_RECIPIENT"]

        def store(name, command=None):
            path = Path(tmp) / name
            with path.open("wb") as out:
                with Popen(["age", "-r", recipient], stdin=PIPE, stdout=out) as proc:
                    if command:
                        run(command, stdout=proc.stdin, check=True)
                    else:
                        for page in client.get_paginator(
                            "list_object_versions"
                        ).paginate(Bucket=env["ARTIFACT_BUCKET"]):
                            for row in page.get("Versions", []):
                                if row["IsLatest"]:
                                    proc.stdin.write(
                                        (
                                            json.dumps(
                                                {
                                                    k: row[k]
                                                    for k in (
                                                        "Key",
                                                        "VersionId",
                                                        "Size",
                                                        "ETag",
                                                    )
                                                }
                                            )
                                            + "\n"
                                        ).encode()
                                    )
                if proc.returncode:
                    raise RuntimeError("Encryption failed")
            with path.open("rb") as data:
                metadata["files"][name] = hashlib.file_digest(
                    data, "sha256"
                ).hexdigest()
            client.upload_file(str(path), bucket, prefix + name, ExtraArgs=encryption)
            path.unlink()

        encryption = {
            "ServerSideEncryption": "aws:kms",
            "SSEKMSKeyId": env["BACKUP_KMS_KEY"],
        }
        store("postgres.age", ["pg_dump", "-Fc", "--snapshot=" + snapshot])
        store("inventory.age")
        client.put_object(
            Bucket=bucket,
            Key=prefix + "manifest.json",
            Body=json.dumps(metadata).encode(),
            **encryption,
        )
        print(
            json.dumps(
                {
                    "event": "backup_ingested",
                    "source_time": stamp.isoformat(),
                    "seconds": (datetime.now(UTC) - stamp).total_seconds(),
                }
            )
        )


if __name__ == "__main__":
    main()
