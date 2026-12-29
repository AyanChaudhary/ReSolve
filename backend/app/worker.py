"""Independent job processes. Discover only job identifiers with dispatch privileges."""

import hashlib
import logging
import os
import random
import time
from urllib.parse import quote

import httpx

from . import processing, storage
from .account import PREF, USER
from .security import bind, pool, sql

TABLES = [
    "linked_profiles",
    "user_problems",
    "source_records",
    "submissions",
    "approaches",
    "revision_states",
    "review_sessions",
    "assistance_events",
    "review_events",
    "learning_events",
    "schedule_changes",
    "daily_plans",
    "plan_items",
    "due_work_occurrences",
]


def snapshot(c):
    # One statement snapshot, including only referenced global rows.
    fields = [
        "'schema_version','json_v1'",
        "'exported_at',now()",
        f"'user',(select row_to_json(u) from (select {USER} from users) u)",
        f"'preferences',(select row_to_json(p) from (select {PREF} from preferences) p)",
    ]
    sources = {name: name for name in TABLES}
    sources[
        "canonical_references"
    ] = """(select i.*,(select jsonb_agg(f) from canonical_fields f
        where f.problem_id=i.id) as fields from problem_identities i
        where i.id in (select problem_id from user_problems))"""
    sources["scheduler_configs"] = """(select * from scheduler_configs where id in (
        select config_id from revision_states union select config_id from review_events
        union select prior_config_id from review_events union select prior_config_id from schedule_changes
        union select resulting_config_id from schedule_changes))"""
    for name, source in sources.items():
        fields.append(f"""'{name}',(select coalesce(jsonb_agg(to_jsonb(t)-'credential_ref'-'checkpoint'-'search_document'),'[]')
            from {source} t)""")
    return (
        sql(c, "select cast(jsonb_build_object(" + ",".join(fields) + ") as text)")
        .scalar_one()
        .encode()
    )


def export(worker, uid, jid, lease):
    with worker.begin() as c:
        bind(c, uid)
        eid = sql(c, "select id from exports where job_id=:id", id=jid).scalar_one()
        data = snapshot(c)
    key = f"{uid}/{eid}.json"
    with worker.begin() as c:
        bind(c, uid)
        if not sql(c, "select id from users where status='active' for update").scalar():
            return
        if not sql(
            c,
            "select id from jobs where id=:job and lease_token=:lease and lease_expires_at>clock_timestamp() for update",
            job=jid,
            lease=lease,
        ).scalar():
            return
        storage.put(key, data)
        sql(
            c,
            """update exports set status='ready',artifact_ref=:key,sha256=:digest,byte_size=:size,
            expires_at=now()+interval '24 hours',version=version+1 where id=:id""",
            id=eid,
            key=key,
            digest=hashlib.sha256(data).digest(),
            size=len(data),
        )
        if not sql(
            c,
            """update jobs set status='succeeded',finished_at=now(),lease_token=null,
            lease_expires_at=null,version=version+1 where id=:id and lease_token=:lease and lease_expires_at>clock_timestamp()""",
            id=jid,
            lease=lease,
        ).rowcount:
            raise RuntimeError("Lost lease")
        sql(
            c,
            "update job_attempts set ended_at=clock_timestamp(),outcome='succeeded' where job_id=:id and ended_at is null",
            id=jid,
        )


def remove_identity(issuer, subject):
    from .identity import LOCAL_DEMO_ISSUER, LOCAL_DEMO_SUBJECT, local_demo_enabled

    if (
        local_demo_enabled()
        and issuer == LOCAL_DEMO_ISSUER
        and subject in (LOCAL_DEMO_SUBJECT, "private-local")
    ):
        return
    if issuer != os.environ["AUTH0_ISSUER"]:
        raise ValueError("Unexpected issuer")
    token = httpx.post(
        issuer + "oauth/token",
        json={
            "grant_type": "client_credentials",
            "audience": os.environ["AUTH0_MGMT_AUDIENCE"],
            "client_id": os.environ["AUTH0_MANAGEMENT_CLIENT_ID"],
            "client_secret": os.environ["AUTH0_MANAGEMENT_CLIENT_SECRET"],
        },
        timeout=5,
        trust_env=False,
    )
    token.raise_for_status()
    result = httpx.delete(
        issuer + "api/v2/users/" + quote(subject, safe=""),
        headers={"Authorization": "Bearer " + token.json()["access_token"]},
        timeout=5,
        trust_env=False,
    )
    if result.status_code != 404:
        result.raise_for_status()


def erase(deletion, uid, jid, lease):
    with deletion.begin() as c:
        bind(c, uid)
        if not sql(
            c,
            "select id from jobs where id=:jid and lease_token=:lease and lease_expires_at>clock_timestamp() for update",
            jid=jid,
            lease=lease,
        ).scalar():
            return
        rid = sql(
            c,
            """update deletion_requests set status='processing',version=version+1
            where job_id=:job and exists(select 1 from users where status='deleting') returning id""",
            job=jid,
        ).scalar_one()
        subjects = sql(c, "select issuer,subject from identities").all()
        sql(
            c,
            "update deletion_receipts set status='processing' where request_id=:id",
            id=rid,
        )
    intent = storage.intent(uid, rid, subjects)
    storage.record(intent, "accepted")
    storage.purge(uid)
    for issuer, subject in subjects:
        remove_identity(issuer, subject)
    with deletion.begin() as c:
        bind(c, uid)
        if not sql(
            c,
            "select id from jobs where id=:job and lease_token=:lease and lease_expires_at>clock_timestamp() for update",
            job=jid,
            lease=lease,
        ).scalar():
            return
        if (
            sql(
                c, "delete from users where status='deleting' and id=:uid", uid=uid
            ).rowcount
            != 1
        ):
            raise RuntimeError()
        storage.record(intent, "completed")
        sql(
            c,
            "update deletion_receipts set status='completed',expires_at=now()+interval '7 days' where request_id=:id",
            id=rid,
        )


def tick(dispatch, worker, kind):
    if kind == "scheduler":
        processing.maintain(dispatch, worker)
        return False
    claimed = processing.claim(dispatch, kind)
    if not claimed:
        return False
    row, lease = claimed
    if kind in ("sync", "bulk_import"):
        processing.process(worker, row, lease)
        return True
    if kind not in ("export", "account_delete"):
        raise RuntimeError("Unsupported worker kind")
    if row.attempt >= row.max_attempts:
        with worker.begin() as c:
            bind(c, row.user_id)
            if (
                sql(
                    c,
                    """update jobs set status='failed',finished_at=now(),lease_token=null,lease_expires_at=null,
            safe_error_code='RETRY_LIMIT',version=version+1 where id=:id and lease_token=:token""",
                    id=row.id,
                    token=lease,
                ).rowcount
                and kind == "export"
            ):
                sql(
                    c,
                    "update exports set status='failed',version=version+1 where job_id=:id",
                    id=row.id,
                )
        return True
    with worker.begin() as c:
        bind(c, row.user_id)
        job = sql(
            c,
            "select * from jobs where id=:id and lease_token=:token and lease_expires_at>clock_timestamp()",
            id=row.id,
            token=lease,
        ).first()
        if not job:
            return True
        if kind == "export":
            processing.audit(c, job)
    try:
        (export if kind == "export" else erase)(worker, row.user_id, row.id, lease)
    except Exception:  # noqa: BLE001 - durable failure boundary, no provider payloads
        with worker.begin() as c:
            bind(c, row.user_id)
            if not sql(
                c,
                "select id from jobs where id=:id and lease_token=:token and lease_expires_at>clock_timestamp() for update",
                id=row.id,
                token=lease,
            ).scalar():
                return True
            exhausted = job.attempt >= job.max_attempts
            if exhausted:
                sql(
                    c,
                    "update jobs set status='failed',finished_at=clock_timestamp(),lease_token=null,lease_expires_at=null,safe_error_code='RETRY_LIMIT',version=version+1 where id=:id",
                    id=row.id,
                )
            else:
                processing.defer(
                    c,
                    row.id,
                    random.uniform(1, min(1800, 30 * 2 ** min(6, job.attempt - 1))),
                    "INTERNAL_TRANSIENT",
                    True,
                )
            if kind == "export":
                processing.audit(
                    c,
                    job,
                    "failed" if exhausted else "retry_wait",
                    "INTERNAL_TRANSIENT",
                )
                if exhausted:
                    sql(
                        c,
                        "update exports set status='failed',version=version+1 where job_id=:id",
                        id=row.id,
                    )
        logging.getLogger(__name__).warning("Worker failure %s", kind)
    return True


def expire(dispatch, worker):
    with dispatch.begin() as c:
        rows = sql(
            c,
            "select distinct user_id from jobs where kind='export' and status='succeeded'",
        ).all()
    for (uid,) in rows:
        with worker.begin() as c:
            bind(c, uid)
            for (eid,) in sql(
                c,
                "select id from exports where status='ready' and expires_at<=now() for update",
            ):
                storage.purge(uid, f"{eid}.json")
                sql(
                    c,
                    "update exports set status='expired',artifact_ref=null,version=version+1 where id=:id",
                    id=eid,
                )


if __name__ == "__main__":
    kind = os.environ["JOB_KIND"]
    dispatch = pool("DISPATCH")
    worker = pool("DELETION" if kind == "account_delete" else "WORKER")
    next_expiry = 0
    while True:
        try:
            if kind == "scheduler" and time.monotonic() >= next_expiry:
                next_expiry = time.monotonic() + 3600
                processing.sweep_orphans(worker)
            if kind == "export" and time.monotonic() >= next_expiry:
                expire(dispatch, worker)
                next_expiry = time.monotonic() + 60
            if not tick(dispatch, worker, kind):
                time.sleep(30 if kind == "scheduler" else 3)
        except Exception as e:  # noqa: BLE001 - keep provider and DB details out of logs
            logging.getLogger(__name__).error(
                "Job failure %s %s", kind, type(e).__name__
            )
            time.sleep(5)
