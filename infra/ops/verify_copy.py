"""Run only in the independent recovery account with read-only access."""

import hashlib
import json
import os
import sys
from datetime import UTC, datetime

import boto3


def verify(client, bucket, prefix):
    if not prefix.endswith("/") or prefix.split("/")[0] not in ("frequent", "daily"):
        raise ValueError("Invalid prefix")

    def read(key):
        return client.get_object(Bucket=bucket, Key=prefix + key)["Body"]

    manifest = json.loads(read("manifest.json").read())
    if manifest["head"] not in ("007_mastery", "008_backlog", "009_daily_limit", "010_minimum_rating") or set(manifest["files"]) != {
        "postgres.age",
        "inventory.age",
    }:
        raise RuntimeError("Invalid inventory")
    for filename, expected in manifest["files"].items():
        digest = hashlib.sha256()
        for chunk in read(filename).iter_chunks(1024 * 1024):
            digest.update(chunk)
        if digest.hexdigest() != expected:
            raise RuntimeError("Copy mismatch")
    age = (
        datetime.now(UTC) - datetime.fromisoformat(manifest["source_time"])
    ).total_seconds()
    print(json.dumps({"event": "replica_verified", "source_age_seconds": age}))
    if not 0 <= age <= 2700:
        raise RuntimeError("Snapshot freshness alarm")


if __name__ == "__main__":
    verify(boto3.client("s3"), os.environ["INDEPENDENT_RESTORE_BUCKET"], sys.argv[1])
