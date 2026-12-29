"""Private artifacts and an independent append-only intent ledger."""

import json
import os
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

from .security import mac

LOCAL = os.getenv("APP_ENV") == "local"


@lru_cache
def s3():
    import boto3

    return boto3.client("s3")


def put(key, data, ledger=False):
    if LOCAL:
        path = Path("/data/ledger" if ledger else "/data/artifacts") / key
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    else:
        bucket = os.environ["LEDGER_BUCKET" if ledger else "ARTIFACT_BUCKET"]
        s3().put_object(
            Bucket=bucket,
            Key=key,
            Body=data,
            ServerSideEncryption="aws:kms",
            SSEKMSKeyId=os.environ["LEDGER_KMS_KEY" if ledger else "ARTIFACT_KMS_KEY"],
        )


def read(key):
    if LOCAL:
        return (Path("/data/artifacts") / key).read_bytes()
    return s3().get_object(Bucket=os.environ["ARTIFACT_BUCKET"], Key=key)["Body"].read()


def purge(uid, artifact=""):
    prefix = f"{uid}/{artifact}"
    if LOCAL:
        for path in (Path("/data/artifacts") / str(uid)).glob(artifact or "*"):
            path.unlink(missing_ok=True)
        return
    for bucket in (os.environ["ARTIFACT_BUCKET"], os.environ["RECOVERY_BUCKET"]):
        for page in (
            s3()
            .get_paginator("list_object_versions")
            .paginate(Bucket=bucket, Prefix=prefix)
        ):
            for entry in page.get("Versions", []) + page.get("DeleteMarkers", []):
                if artifact and entry["Key"] != prefix:
                    continue
                s3().delete_object(
                    Bucket=bucket, Key=entry["Key"], VersionId=entry["VersionId"]
                )


def intent(uid, rid, subjects):
    return {
        "user_id": str(uid),
        "request_id": str(rid),
        "subjects": sorted(
            mac("DELETION_LEDGER_HMAC_KEY", issuer + "\0" + subject).hex()
            for issuer, subject in subjects
        ),
    }


def record(data, state):
    put(
        data["request_id"] + "/" + state + ".json",
        json.dumps(dict(**data, state=state)).encode(),
        True,
    )


def aged_artifacts():
    """List opaque artifact keys old enough for orphan reconciliation."""
    from datetime import UTC, datetime, timedelta

    cutoff = datetime.now(UTC) - timedelta(days=1)
    if LOCAL:
        root = Path("/data/artifacts")
        for path in root.glob("*/*"):
            if path.is_file() and path.stat().st_mtime < cutoff.timestamp():
                yield str(path.relative_to(root))
        return
    for bucket in (os.environ["ARTIFACT_BUCKET"], os.environ["RECOVERY_BUCKET"]):
        for page in s3().get_paginator("list_object_versions").paginate(Bucket=bucket):
            for entry in page.get("Versions", []):
                if entry["LastModified"] < cutoff:
                    yield entry["Key"]
