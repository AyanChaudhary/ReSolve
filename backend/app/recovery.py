"""Offline restore only. Keep traffic and workers disabled until verification."""

import json
import os
from pathlib import Path
from uuid import UUID

from . import storage
from .security import bind, pool, sql


def entries():
    if storage.LOCAL:
        for path in Path("/data/ledger").glob("*/*.json"):
            yield path.parent.name, path.stem, json.loads(path.read_bytes())
    else:
        bucket = os.environ["LEDGER_BUCKET"]
        client = storage.s3()
        for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket):
            for item in page.get("Contents", []):
                key = item["Key"]
                rid, filename = key.split("/")
                yield (
                    rid,
                    filename.removesuffix(".json"),
                    json.loads(
                        client.get_object(Bucket=bucket, Key=key)["Body"].read()
                    ),
                )


def suppress(deletion, records):
    # Accepted intents must come from the independent ledger, never from the restored DB alone.
    requests = {}
    for rid, state, payload in records:
        payload = dict(payload)
        if payload.pop("state", state) != state:
            raise RuntimeError("Ledger key and payload disagree")
        if state not in ("proposed", "accepted", "completed") or payload[
            "request_id"
        ] != str(UUID(rid)):
            raise RuntimeError("Invalid ledger record")
        prior, states = requests.setdefault(rid, (payload, set()))
        if prior != payload:
            raise RuntimeError("Inconsistent ledger")
        states.add(state)
    if any("accepted" not in states for _, states in requests.values()):
        raise RuntimeError(
            "Unconfirmed proposal requires reconciliation before restore"
        )
    for rid, (payload, states) in requests.items():
        uid = UUID(payload["user_id"])
        with deletion.begin() as c:
            bind(c, uid)
            subjects = sql(
                c, "select issuer,subject from identities where user_id=:uid", uid=uid
            ).all()
            if subjects and storage.intent(uid, rid, subjects) != payload:
                raise RuntimeError("Restored identity mismatch")
            if "completed" not in states:
                raise RuntimeError("Resume interrupted provider cleanup in quarantine")
            storage.purge(uid)
            sql(c, "delete from users where id=:uid", uid=uid)
            sql(
                c,
                "update deletion_receipts set status='completed' where request_id=:rid",
                rid=rid,
            )
    return len(requests)


if __name__ == "__main__":
    if os.getenv("RESTORE_QUARANTINE") != "confirmed" or not os.environ.get(
        "EXPECTED_LEDGER_REQUESTS"
    ):
        raise RuntimeError("Offline restore and independent inventory required")
    records = list(entries())
    if len({r[0] for r in records}) != int(os.environ["EXPECTED_LEDGER_REQUESTS"]):
        raise RuntimeError("Ledger inventory mismatch")
    print("Reconciled requests", suppress(pool("DELETION"), records))
