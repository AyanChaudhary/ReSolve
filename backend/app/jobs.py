"""Job commands shared by API, scheduler and workers."""

import json
import os
import re
from uuid import uuid4

from .account import enqueue
from .library import one
from .records import check, coverage
from .security import require, sql
from .views import shape

ACTIVE = ("queued", "retry_wait", "running")
PROFILE = "select *,display_handle as handle, (select job_id from profile_sync_guards where profile_id=linked_profiles.id) as sync_id from linked_profiles where user_id=current_user_id()"
JOB = """select *,case when safe_error_code is not null then jsonb_build_object('code',safe_error_code,'message',coalesce(safe_error_detail,'Check the run details.')) end as error,
 case when finished_at is null then greatest(3,ceil(extract(epoch from available_at-now()))::int) end poll_after_seconds from jobs where user_id=current_user_id()"""


def job(c, jid):
    return shape("Job", one(c, JOB + " and id=:id", id=jid))


def run(c, row):
    return dict(
        shape("ImportRun", row),
        job=job(c, row["job_id"]),
        progress={
            k: row["rows_" + k] for k in ("seen", "applied", "duplicates", "rejected")
        },
    )


def capabilities(p):
    auto = p == "codeforces" and (
        os.getenv("APP_ENV") == "local" or os.getenv("CODEFORCES_ENABLED") == "true"
    )
    fields = coverage(p, auto=auto)["fields"]
    fields.update(
        title="available",
        url="available",
        topics="partial",
        difficulty="partial",
        submissions="partial",
        rating="partial" if auto else "unavailable",
    )
    fields.update(
        profile_validation="available",
        identity="available",
        verdict="partial",
        submitted_at="available",
        language="available",
        solve_date="partial",
    )
    if not auto:
        fields = {k: "unavailable" for k in fields}
    return {
        "platform": p,
        "contract_version": p + ".v1",
        "access_modes": ["manual", "public_api"] if auto else ["manual"],
        "fields": fields,
        "history_scope": "partial" if auto else "none",
        "automatic_sync_available": auto,
        "manual_import_formats": ["csv", "json"],
        "nominal_sync_interval_seconds": 1800 if auto else None,
    }


def schedule(c, row, manual=False):
    pid = row["id"]
    require(
        capabilities(row["platform"])["automatic_sync_available"]
        and row["access_mode"] == "public_api"
        and row["status"] == "active",
        409,
        "ACCESS_MODE_UNAVAILABLE",
    )
    active = sql(
        c, "select job_id from profile_sync_guards where profile_id=:pid", pid=pid
    ).scalar()
    if active:
        return job(c, active)
    if manual:
        wait = sql(
            c,
            """select ceil(extract(epoch from max(created_at)+interval '5 minutes'-now()))::int from import_runs where profile_id=:pid and profile_epoch=:epoch""",
            pid=pid,
            epoch=row["credential_epoch"],
        ).scalar()
        require(
            not wait or wait <= 0, 429, "REFRESH_COOLDOWN", retry_after_seconds=wait
        )
    require(
        row["coverage"].get("reason")
        not in ("PROFILE_NOT_FOUND", "PROFILE_CHANGED", "ACCESS_MODE_UNAVAILABLE"),
        409,
        "RECONNECT_REQUIRED",
    )
    j = enqueue(c, "sync", uuid4())
    sql(
        c,
        """insert into import_runs(user_id,job_id,profile_id,platform,input_kind,profile_epoch,coverage,contract_version)
 values(current_user_id(),:jid,:pid,'codeforces','automatic',:epoch,cast(:cov as jsonb),'codeforces.v1')""",
        jid=j["id"],
        pid=pid,
        epoch=row["credential_epoch"],
        cov=json.dumps(row["coverage"]),
    )
    sql(
        c,
        "insert into profile_sync_guards(user_id,profile_id,job_id) values(current_user_id(),:pid,:jid)",
        pid=pid,
        jid=j["id"],
    )
    sql(
        c,
        "update linked_profiles set next_sync_at=now()+(1620+random()*360)*interval '1 second',version=version+1 where id=:pid",
        pid=pid,
    )
    return j


def connect(c, b):
    p, mode, h = b["platform"], b["access_mode"], b["handle"].strip()
    check(mode in capabilities(p)["access_modes"], "ACCESS_MODE_UNAVAILABLE")
    check(re.fullmatch("[a-zA-Z0-9_-]{1,64}", h), "INVALID_HANDLE")
    row = (
        sql(
            c,
            """insert into linked_profiles as l(user_id,platform,normalized_handle,display_handle,access_mode,coverage)
 values(current_user_id(),:p,:key,:handle,:mode,cast(:cov as jsonb)) on conflict(user_id,platform,normalized_handle)
 do update set status='active',access_mode=excluded.access_mode,credential_epoch=l.credential_epoch+1,
 display_handle=excluded.display_handle,coverage=excluded.coverage,checkpoint=null,last_success_at=null,last_attempt_at=null,rating=null,rating_observed_at=null,version=l.version+1 where l.status='disconnected' returning *""",
            p=p,
            key=h.lower(),
            handle=h,
            mode=mode,
            cov=json.dumps(coverage(p, auto=mode == "public_api")),
        )
        .mappings()
        .first()
    )
    require(row, 409, "PROFILE_EXISTS")
    initial = schedule(c, row) if mode == "public_api" else None
    return dict(
        shape("Profile", one(c, PROFILE + " and id=:id", id=row["id"])),
        initial_sync_job=initial,
    )


def finish(c, jid, status, code=None):
    sql(
        c,
        """update jobs set status=:status,lease_token=null,lease_expires_at=null,finished_at=clock_timestamp(),
 safe_error_code=:code,safe_error_detail=null,version=version+1 where id=:jid""",
        jid=jid,
        status=status,
        code=code,
    )
    sql(c, "delete from profile_sync_guards where job_id=:jid", jid=jid)
    if status == "canceled":
        sql(
            c,
            "update exports set status='failed',version=version+1 where job_id=:jid",
            jid=jid,
        )


def cancel(c, jid, force=False):
    j = job(c, jid)
    require(
        j["status"] in ACTIVE and j["kind"] != "account_delete",
        409,
        "JOB_NOT_CANCELABLE",
    )
    sql(
        c,
        "update jobs set cancel_requested_at=now(),version=version+1 where id=:jid",
        jid=jid,
    )
    if force or j["status"] != "running" or j["kind"] == "export":
        finish(c, jid, "canceled", "JOB_CANCELED")


def disconnect(c, pid):
    jid = sql(
        c, "select job_id from profile_sync_guards where profile_id=:pid", pid=pid
    ).scalar()
    if jid:
        cancel(c, jid, True)
    sql(
        c,
        """update linked_profiles set status='disconnected',credential_epoch=credential_epoch+1,next_sync_at=null,
 credential_ref=null,checkpoint=null,version=version+1 where id=:id""",
        id=pid,
    )


def action(c, jid, cmd):
    j = job(c, jid)
    if cmd == "cancel":
        cancel(c, jid)
    else:
        require(
            j["status"] in ("partial", "failed") and j["kind"] != "account_delete",
            409,
            "JOB_NOT_RETRYABLE",
        )
        if j["kind"] == "bulk_import":
            require(
                sql(
                    c,
                    "select 1 from import_uploads where submitted_job_id=:id and expires_at>now() and artifact_ref is not null",
                    id=jid,
                ).scalar(),
                409,
                "IMPORT_INPUT_UNAVAILABLE",
            )
        require(
            j["error"]
            and j["error"]["code"]
            in (
                "INTERNAL_TRANSIENT",
                "RETRY_LIMIT",
                "PROVIDER_UNAVAILABLE",
                "HISTORY_GAP",
                "PROVIDER_RESPONSE_INVALID",
            ),
            409,
            "JOB_NOT_RETRYABLE",
        )
        if j["kind"] == "sync":
            pid = sql(
                c,
                """select p.id from import_runs r join linked_profiles p on p.id=r.profile_id where job_id=:jid and p.credential_epoch=r.profile_epoch and p.status='active'
   and not exists(select 1 from import_runs newer where newer.profile_id=p.id and newer.created_at>r.created_at)""",
                jid=jid,
            ).scalar()
            require(pid, 409, "PROFILE_CHANGED")
            require(
                sql(
                    c,
                    "insert into profile_sync_guards(user_id,profile_id,job_id) values(current_user_id(),:pid,:jid) on conflict do nothing",
                    pid=pid,
                    jid=jid,
                ).rowcount,
                409,
                "SYNC_ACTIVE",
            )
        sql(
            c,
            "update exports set status='pending',version=version+1 where job_id=:jid",
            jid=jid,
        )
        sql(
            c,
            "update import_runs set checkpoint=coalesce(checkpoint,'{}')-'failures',version=version+1 where job_id=:jid",
            jid=jid,
        )
        sql(
            c,
            "update jobs set status='queued',available_at=now(),max_attempts=attempt+5,finished_at=null,safe_error_code=null,version=version+1 where id=:jid",
            jid=jid,
        )
    sql(
        c,
        "insert into job_actions(user_id,job_id,action) values(current_user_id(),:jid,:cmd)",
        jid=jid,
        cmd=cmd,
    )
    return job(c, jid)


def submit(c, uid):
    u = one(
        c,
        "select *,expires_at>now() usable from import_uploads where id=:uid for update",
        uid=uid,
    )
    if u["submitted_job_id"]:
        return job(c, u["submitted_job_id"])
    require(u["usable"] and u["artifact_ref"], 409, "IMPORT_INPUT_UNAVAILABLE")
    p = u["platform"]
    j = enqueue(c, "bulk_import", uid)
    sql(
        c,
        "update import_uploads set submitted_job_id=:jid,version=version+1 where id=:uid",
        jid=j["id"],
        uid=uid,
    )
    sql(
        c,
        """insert into import_runs(user_id,job_id,platform,input_kind,upload_id,coverage,contract_version,checkpoint)
 values(current_user_id(),:jid,:p,'manual_bulk',:uid,cast(:cov as jsonb),:version,cast(:cp as jsonb))""",
        jid=j["id"],
        p=p,
        uid=uid,
        cov=json.dumps(coverage(p)),
        version=p + ".v1",
        cp=json.dumps({"zone": u["preview_summary"]["zone"], "version": 1}),
    )
    return j
