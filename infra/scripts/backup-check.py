"""Offline cryptographic round trip through the actual age binary. No cloud access."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock
from datetime import datetime, UTC
import os, json, hashlib
import backup

with TemporaryDirectory() as directory:
    key = Path(directory) / "key"
    subprocess.run(
        ["age-keygen", "-o", str(key)], check=True, stderr=subprocess.DEVNULL
    )
    recipient = subprocess.check_output(
        ["age-keygen", "-y", str(key)], text=True
    ).strip()
    objects = {}
    client = MagicMock()
    client.upload_file.side_effect = lambda path, bucket, key, ExtraArgs: (
        objects.update({key: Path(path).read_bytes()})
    )
    client.put_object.side_effect = lambda Bucket, Key, Body, **kwargs: objects.update(
        {Key: Body}
    )
    client.get_paginator.return_value.paginate.return_value = [
        {
            "Versions": [
                {
                    "IsLatest": True,
                    "Key": "example",
                    "VersionId": "1",
                    "Size": 2,
                    "ETag": "test",
                }
            ]
        }
    ]
    db = MagicMock()
    db.execute.return_value.fetchone.side_effect = [
        (datetime.now(UTC), "snapshot", "010_minimum_rating"),
        (1,),
        (2,),
        (3,),
        (4,),
    ]

    def fixture(command, stdout, check):
        assert command == ["pg_dump", "-Fc", "--snapshot=snapshot"]
        stdout.write(b"Synthetic fixture")

    with (
        patch.dict(
            os.environ,
            PGSSLMODE="verify-full",
            BACKUP_INGEST_BUCKET="ingest",
            ARTIFACT_BUCKET="private",
            RECOVERY_BUCKET="recovery",
            BACKUP_KMS_KEY="fixture",
            BACKUP_AGE_RECIPIENT=recipient,
        ),
        patch.object(backup.boto3, "client", return_value=client),
        patch.object(backup.psycopg, "connect") as connect,
        patch.object(backup, "run", side_effect=fixture),
    ):
        connect.return_value.__enter__.return_value = db
        backup.main()
    manifest = next(k for k in objects if k.endswith("manifest.json"))
    prefix = manifest.removesuffix("manifest.json")
    for name, digest in json.loads(objects[manifest])["files"].items():
        payload = objects[prefix + name]
        assert hashlib.sha256(payload).hexdigest() == digest
        output = subprocess.check_output(["age", "-d", "-i", str(key)], input=payload)
        assert (
            output == b"Synthetic fixture"
            if name == "postgres.age"
            else json.loads(output)["Key"] == "example"
        )
    print(
        "age encryption, checksums and decryption passed with synthetic dump and mocked S3"
    )
