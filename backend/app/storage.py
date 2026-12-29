"""Private artifacts and an independent append-only intent ledger."""

import json
import os
from functools import lru_cache
from pathlib import Path
from tempfile import NamedTemporaryFile

from .security import mac

LOCAL = os.getenv("APP_ENV") == "local"
PERSONAL = os.getenv("APP_ENV") == "personal"


@lru_cache
def s3():
    import boto3

    if PERSONAL:
        from botocore.config import Config
        return boto3.client(
            "s3", endpoint_url=os.environ["AWS_ENDPOINT_URL_S3"],
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )
    return boto3.client("s3")


def crypt(key, data, decrypt=False):
    """Authenticate personal-host objects independently of the storage backend."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    cipher = AESGCM(bytes.fromhex(os.environ["STORAGE_ENCRYPTION_KEY"]))
    if decrypt:
        return cipher.decrypt(data[:12], data[12:], key.encode())
    nonce = os.urandom(12)
    return nonce + cipher.encrypt(nonce, data, key.encode())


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
    elif PERSONAL:
        bucket = os.environ["LEDGER_BUCKET" if ledger else "ARTIFACT_BUCKET"]
        s3().put_object(Bucket=bucket, Key=key, Body=crypt(bucket + "/" + key, data))
    else:
        bucket = os.environ["LEDGER_BUCKET" if ledger else "ARTIFACT_BUCKET"]
        s3().put_object(
            Bucket=bucket,
            Key=key,
            Body=data,
            ServerSideEncryption="aws:kms",
            SSEKMSKeyId=os.environ["LEDGER_KMS_KEY" if ledger else "ARTIFACT_KMS_KEY"],
        )


def read(key, ledger=False):
    if LOCAL:
        return (Path("/data/ledger" if ledger else "/data/artifacts") / key).read_bytes()
    bucket = os.environ["LEDGER_BUCKET" if ledger else "ARTIFACT_BUCKET"]
    data = s3().get_object(Bucket=bucket, Key=key)["Body"].read()
    return crypt(bucket + "/" + key, data, decrypt=True) if PERSONAL else data


def purge(uid, artifact=""):
    prefix = f"{uid}/{artifact}"
    if LOCAL:
        for path in (Path("/data/artifacts") / str(uid)).glob(artifact or "*"):
            path.unlink(missing_ok=True)
        return
    if PERSONAL:
        bucket = os.environ["ARTIFACT_BUCKET"]
        if artifact:
            s3().delete_object(Bucket=bucket, Key=prefix)
        else:
            for page in s3().get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
                for entry in page.get("Contents", []):
                    s3().delete_object(Bucket=bucket, Key=entry["Key"])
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
    if PERSONAL:
        for page in s3().get_paginator("list_objects_v2").paginate(Bucket=os.environ["ARTIFACT_BUCKET"]):
            for entry in page.get("Contents", []):
                if entry["LastModified"] < cutoff:
                    yield entry["Key"]
        return
    for bucket in (os.environ["ARTIFACT_BUCKET"], os.environ["RECOVERY_BUCKET"]):
        for page in s3().get_paginator("list_object_versions").paginate(Bucket=bucket):
            for entry in page.get("Versions", []):
                if entry["LastModified"] < cutoff:
                    yield entry["Key"]
