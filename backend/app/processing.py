"""Leased import execution. No network or file parsing inside batch transactions."""

import csv
import hashlib
import json
import random
from contextlib import contextmanager
from datetime import UTC, datetime
from uuid import uuid4

from . import codeforces, jobs, library, records, retention, storage
from .codeforces import Failure
from .security import bind, sql


class Lost(Exception):
    pass


def claim(dispatch, kind):
    token = uuid4()
    with dispatch.begin() as c:
        # Serialize admission only, never processing. Bound global and per-owner parallelism.
        sql(c, "select pg_advisory_xact_lock(hashtext(:kind))", kind=kind)
        if sql(
            c,
            "select count(*) from jobs where kind=:kind and status='running' and lease_expires_at>clock_timestamp()",
            kind=kind,
        ).scalar() >= (1 if kind == "sync" else 4):
            return
        row = sql(
            c,
            """select id,user_id,attempt,max_attempts,started_at from jobs j where kind=:kind and
   ((status in ('queued','retry_wait') and available_at<=now()) or (status='running' and lease_expires_at<=now()))
   and not exists(select 1 from jobs active where active.user_id=j.user_id and active.kind=j.kind and active.status='running' and active.lease_expires_at>now())
   order by available_at,id limit 1 for update skip locked""",
            kind=kind,
        ).first()
        if not row:
            return
        sql(
            c,
            """update jobs set status='running',attempt=least(attempt+1,max_attempts),started_at=clock_timestamp(),lease_token=:token,
   lease_expires_at=clock_timestamp()+interval '120 seconds',version=version+1 where id=:id""",
            token=token,
            id=row.id,
        )
    return row, token


@contextmanager
def batch(engine, row, token):
    with engine.begin() as c:
        bind(c, row.user_id)
        if not sql(
            c,
            "select id from users where id=current_user_id() and status='active' for update",
        ).scalar():
            raise Lost()
        j = sql(
            c,
            "select * from jobs where id=:id and lease_token=:token and lease_expires_at>clock_timestamp() for update",
            id=row.id,
            token=token,
        ).first()
        if not j:
            raise Lost()
        run = sql(
            c, "select * from import_runs where job_id=:id for update", id=j.id
        ).one()
        profile = None
        if run.profile_id:
            profile = sql(
                c,
                """select p.*,coalesce((checkpoint->>'metadata_at')::timestamptz<now()-interval '1 day',true) metadata_due,
   coalesce((checkpoint->>'full_at')::timestamptz<now()-interval '7 days',true) full_due
   from linked_profiles p join profile_sync_guards g on g.profile_id=p.id where p.id=:pid and g.job_id=:jid
   and credential_epoch=:epoch and status='active' and access_mode='public_api' and platform='codeforces' for update""",
                pid=run.profile_id,
                jid=j.id,
                epoch=run.profile_epoch,
            ).first()
        if j.cancel_requested_at or (run.profile_id and not profile):
            jobs.finish(c, j.id, "canceled", "JOB_CANCELED")
            audit(c, j, "canceled")
        else:
            yield c, run, profile
            if sql(
                c, "select clock_timestamp()>=:expires", expires=j.lease_expires_at
            ).scalar():
                raise Lost()
            updated = sql(
                c, "select status,safe_error_code from jobs where id=:id", id=j.id
            ).one()
            if updated.status == "running":
                sql(
                    c,
                    "update jobs set lease_expires_at=clock_timestamp()+interval '120 seconds' where id=:id and lease_token=:token",
                    id=j.id,
                    token=token,
                )
            else:
                audit(c, j, updated.status, updated.safe_error_code)
            return
    raise Lost()


def audit(c, j, outcome=None, code=None):
    sql(
        c,
        """insert into job_attempts(user_id,job_id,attempt,started_at,ended_at,outcome,safe_error_code)
 values(current_user_id(),:id,:n,:started,case when :ended then clock_timestamp() end,:outcome,:code)
 on conflict(job_id,attempt) do update set ended_at=excluded.ended_at,outcome=excluded.outcome,safe_error_code=excluded.safe_error_code""",
        id=j.id,
        n=j.attempt,
        started=j.started_at,
        ended=bool(outcome),
        outcome=outcome,
        code=code,
    )


def checkpoint(c, jid, cp, cov):
    sql(
        c,
        "update import_runs set checkpoint=cast(:cp as jsonb),coverage=cast(:cov as jsonb),version=version+1 where job_id=:jid",
        jid=jid,
        cp=json.dumps(cp),
        cov=json.dumps(cov),
    )


def defer(c, jid, delay=0, code=None, consume=False):
    sql(
        c,
        """update jobs set status='retry_wait',lease_token=null,lease_expires_at=null,available_at=clock_timestamp()+:delay*interval '1 second',
 max_attempts=case when :consume then max_attempts else attempt+5 end,safe_error_code=:code,
 safe_error_detail=:msg,version=version+1 where id=:jid""",
        delay=delay,
        consume=consume,
        jid=jid,
        code=code,
        msg="Retry scheduled. Existing history is retained." if code else None,
    )


def apply_rows(c, run, items, start, cp, cov):
    auto = bool(run.profile_id)
    for n, row in enumerate(items, start + 1):
        key = "cf:v1:" + records.fingerprint(row) if auto else f"bulk:v1:{n}"
        if sql(
            c,
            "select 1 from import_row_results where import_job_id=:id and row_key=:key",
            id=run.job_id,
            key=key,
        ).scalar():
            continue
        err = {}
        pid = None
        try:
            b = row if auto else records.normalize(row, run.platform, cp["zone"])
            with c.begin_nested():
                pid, outcome = library.apply(
                    c, b, "source" if auto else "bulk", run.profile_id, run.job_id
                )
            for k in records.FIELDS:
                if k in b:
                    cov["fields"][k] = "partial"
            if b.get("external_id"):
                cov["fields"]["identity"] = "partial"
            if b.get("submission"):
                cov["fields"]["submissions"] = "partial"
                for k in ("language", "submitted_at", "verdict", "source_code"):
                    if b["submission"].get(k):
                        cov["fields"][k] = "partial"
            stamp = b.get("solved_at") or b.get("submission", {}).get("submitted_at")
            if stamp:
                if b["status"] == "solved":
                    cov["fields"]["solve_date"] = "partial"
                cov["history_from"] = min(cov.get("history_from") or stamp, stamp)
                cov["history_to"] = max(cov.get("history_to") or stamp, stamp)
            if outcome == "needs_reconciliation":
                err = {
                    "code": "NEEDS_RECONCILIATION",
                    "message": "Link the provisional record to its platform ID.",
                }
        except (ValueError, OverflowError, TypeError) as exc:
            outcome = "rejected"
            err = records.row_error(exc)
        sql(
            c,
            """insert into import_row_results(user_id,import_job_id,row_key,row_number,outcome,user_problem_id,error_code,safe_message)
  values(current_user_id(),:jid,:key,:n,:outcome,:pid,:code,:msg)""",
            jid=run.job_id,
            key=key,
            n=None if auto else n,
            outcome=outcome,
            pid=pid,
            code=err.get("code"),
            msg=err.get("message"),
        )
        sql(
            c,
            """update import_runs set rows_seen=rows_seen+1,rows_applied=rows_applied+:a,rows_duplicates=rows_duplicates+:d,rows_rejected=rows_rejected+:r where job_id=:jid""",
            jid=run.job_id,
            a=int(outcome == "applied"),
            d=int(outcome == "duplicate"),
            r=int(outcome == "rejected"),
        )
    cov.update(
        observed_at=datetime.now(UTC).isoformat(),
        history_scope="partial",
        reason="Public history only" if auto else "User-provided rows only",
    )


def complete(c, jid):
    r = sql(c, "select * from import_runs where job_id=:jid", jid=jid).one()
    status = "succeeded"
    if r.rows_seen > r.rows_applied + r.rows_duplicates:
        status = "failed" if r.rows_rejected == r.rows_seen else "partial"
    jobs.finish(c, jid, status, "ROW_INVALID" if r.rows_rejected else None)


def bulk(ctx, run, upload):
    try:
        if upload.artifact_ref != f"{run.user_id}/{run.upload_id}.upload":
            raise Failure("IMPORT_INPUT_UNAVAILABLE")
        data = storage.read(upload.artifact_ref)
        if (
            hashlib.sha256(data).digest() != upload.content_digest
            or run.contract_version != run.platform + ".v1"
        ):
            raise Failure("IMPORT_INPUT_UNAVAILABLE")
        rows = records.parse(data, upload.format, run.platform)
    except (FileNotFoundError, ValueError, csv.Error, RecursionError):
        raise Failure("IMPORT_INPUT_UNAVAILABLE") from None
    for start in range(run.rows_seen, min(len(rows), run.rows_seen + 500), 100):
        with batch(*ctx) as (c, r, _):
            cp = r.checkpoint
            apply_rows(c, r, rows[start : start + 100], start, cp, r.coverage)
            cp.update(failures=0, row=min(start + 100, len(rows)))
            checkpoint(c, r.job_id, cp, r.coverage)
            if start + 100 >= len(rows):
                complete(c, r.job_id)
            elif start + 100 >= run.rows_seen + 500:
                defer(c, r.job_id)


def sync(ctx, run, profile):
    cp = run.checkpoint or {"version": 1, "profile_epoch": run.profile_epoch}
    if (
        cp.get("version") != 1
        or cp.get("profile_epoch", run.profile_epoch) != run.profile_epoch
    ):
        cp = {"version": 1, "profile_epoch": run.profile_epoch}
    prev = profile.checkpoint or {}
    if prev.get("profile_epoch") != run.profile_epoch or prev.get("version") != 1:
        prev = {}
    result = codeforces.request(ctx[0], profile, cp)
    if isinstance(result, dict):
        with batch(*ctx) as (c, r, p):
            cp.update(validated=True, failures=0)
            sql(
                c,
                """update linked_profiles set display_handle=:name,rating=:rating,rating_observed_at=now(),last_attempt_at=now(),version=version+1 where id=:id""",
                id=p.id,
                name=result["handle"],
                rating=result["rating"],
            )
            r.coverage["fields"]["rating"] = (
                "available" if result["rating"] is not None else "unavailable"
            )
            checkpoint(c, r.job_id, cp, r.coverage)
            defer(c, r.job_id, 3)
        return
    ids = [v["submission"]["external_submission_id"] for v in result]
    for i in range(0, max(1, len(result)), 100):
        with batch(*ctx) as (c, r, p):
            cov = r.coverage
            apply_rows(c, r, result[i : i + 100], i, cp, cov)
            done = False
            if not cp.get("restarted"):
                cp["failures"] = 0
            if i + 100 >= len(result):
                prior = prev.get("head_id")
                if cp.get("confirm"):
                    if (cp.get("head") and cp["head"] not in ids) or (
                        not cp.get("head") and len(ids) == 500
                    ):
                        raise Failure("HISTORY_GAP")
                    done = True
                else:
                    if not cp.get("head"):
                        cp["head"] = ids[0] if ids else None
                    if prior in ids:
                        cp["reached"] = True
                    if (
                        prior
                        and cp.get("reached")
                        and not p.full_due
                        and not cp.get("restarted")
                        and (
                            prior not in ids
                            or ids.index(prior) + 100 <= len(ids)
                            or len(ids) < 500
                        )
                    ):
                        done = True
                    elif len(ids) < 500:
                        if prior and not cp.get("reached"):
                            raise Failure("HISTORY_GAP")
                        cp.update(confirm=True, anchor=None, offset=1)
                    else:
                        cp.update(anchor=ids[-1], offset=cp.get("offset", 1) + 400)
                if not done:
                    defer(c, r.job_id, 3)
            checkpoint(c, r.job_id, cp, cov)
            sql(
                c,
                "update linked_profiles set coverage=cast(:cov as jsonb),last_attempt_at=now(),version=version+1 where id=:id",
                id=p.id,
                cov=json.dumps(cov),
            )
            if done:
                now = datetime.now(UTC).isoformat()
                published = {
                    "version": 1,
                    "profile_epoch": r.profile_epoch,
                    "head_id": ids[0] if cp.get("confirm") and ids else cp["head"],
                    "full_at": now if cp.get("confirm") else prev.get("full_at"),
                    "metadata_at": now
                    if cp.get("validated")
                    else prev.get("metadata_at"),
                }
                sql(
                    c,
                    "update linked_profiles set checkpoint=cast(:cp as jsonb),last_success_at=now() where id=:id",
                    cp=json.dumps(published),
                    id=p.id,
                )
                # A complete, valid sync has all the preceding attempts needed
                # to infer recall. Apply FSRS and the checkpoint atomically.
                if not sql(c, "select rows_rejected from import_runs where job_id=:id",
                           id=r.job_id).scalar_one():
                    retention.apply_codeforces_reviews(c, p.id)
                complete(c, r.job_id)


def fail(ctx, exc):
    with batch(*ctx) as (c, r, p):
        cp = r.checkpoint or {}
        code = exc.code
        if code in ("QUOTA_WAIT", "PROVIDER_RATE_LIMITED"):
            defer(c, r.job_id, exc.delay, code)
            return
        n = cp.get("failures", 0) + 1
        if code == "HISTORY_GAP":
            cp = {
                "version": 1,
                "validated": cp.get("validated", False),
                "restarted": True,
            }
        cp["failures"] = n
        cov = r.coverage
        cov["reason"] = code
        checkpoint(c, r.job_id, cp, cov)
        terminal = code in (
            "IMPORT_INPUT_UNAVAILABLE",
            "PROFILE_NOT_FOUND",
            "PROFILE_CHANGED",
            "ACCESS_MODE_UNAVAILABLE",
        )
        if p:
            sql(
                c,
                """update linked_profiles set coverage=cast(:cov as jsonb),last_attempt_at=now(),version=version+1,
   next_sync_at=case when :stop then null else next_sync_at end where id=:id""",
                cov=json.dumps(cov),
                stop=terminal,
                id=p.id,
            )
        if terminal or n >= 5:
            jobs.finish(c, r.job_id, "partial" if r.rows_seen else "failed", code)
        else:
            defer(
                c,
                r.job_id,
                max(exc.delay, random.uniform(1, min(1800, 30 * 2 ** (n - 1)))),
                code,
                True,
            )


def process(engine, row, token):
    ctx = engine, row, token
    try:
        with batch(*ctx) as (c, r, p):
            j = sql(c, "select * from jobs where id=:id", id=row.id).one()
            if row.attempt and row.attempt < row.max_attempts:
                sql(
                    c,
                    """insert into job_attempts(user_id,job_id,attempt,started_at,ended_at,outcome)
    values(current_user_id(),:id,:n,:start,clock_timestamp(),'lost') on conflict(job_id,attempt) do update set ended_at=clock_timestamp(),outcome='lost' where job_attempts.ended_at is null""",
                    id=row.id,
                    n=row.attempt,
                    start=row.started_at,
                )
            audit(c, j)
            if row.attempt >= row.max_attempts:
                jobs.finish(
                    c, j.id, "partial" if r.rows_seen else "failed", "RETRY_LIMIT"
                )
                return
            if not p:
                upload = sql(
                    c, "select * from import_uploads where id=:id", id=r.upload_id
                ).one()
        if p:
            sync(ctx, r, p)
        else:
            bulk(ctx, r, upload)
    except Lost:
        return
    except Exception as e:  # noqa: BLE001 - retry boundaries sanitize database and storage errors
        import logging

        logging.getLogger(__name__).warning("Run deferred %s", type(e).__name__)
        try:
            fail(ctx, e if isinstance(e, Failure) else Failure("INTERNAL_TRANSIENT"))
        except Lost:
            return


def maintain(dispatch, engine):
    with dispatch.begin() as c:
        due = sql(
            c,
            """select user_id,id from linked_profiles where status='active' and platform='codeforces'
  and access_mode='public_api' and next_sync_at<=now() order by next_sync_at limit 100""",
        ).all()
        owners = (
            sql(
                c,
                """select user_id from import_uploads union select user_id from idempotency_records
  union select user_id from jobs where kind='sync' and finished_at>now()-interval '1 hour'
  union select user_id from jobs where finished_at<now()-interval '30 days' and kind in ('sync','bulk_import')""",
            )
            .scalars()
            .all()
        )
    for uid, pid in due:
        with engine.begin() as c:
            bind(c, uid)
            if not sql(
                c, "select id from users where status='active' for update skip locked"
            ).scalar():
                continue
            p = (
                sql(
                    c,
                    jobs.PROFILE
                    + " and id=:id and next_sync_at<=now() and status='active' for update",
                    id=pid,
                )
                .mappings()
                .first()
            )
            if p and jobs.capabilities(p["platform"])["automatic_sync_available"]:
                jobs.schedule(c, p)
                sql(
                    c,
                    "update linked_profiles set next_sync_at=now()+interval '5 minutes' where id=:pid and next_sync_at<=now()",
                    pid=pid,
                )
    for uid in owners:
        with engine.begin() as c:
            bind(c, uid)
            if not sql(
                c, "select id from users where status='active' for update skip locked"
            ).scalar():
                continue
            for row in sql(
                c,
                """select id,artifact_ref from import_uploads u where expires_at<=now() and artifact_ref is not null
    and not exists(select 1 from jobs where id=u.submitted_job_id and finished_at is null) limit 25 for update""",
            ).all():
                storage.purge(uid, f"{row.id}.upload")
                sql(
                    c,
                    "update import_uploads set artifact_ref=null,version=version+1 where id=:id",
                    id=row.id,
                )
            sql(
                c,
                "delete from profile_sync_guards g using jobs j where g.job_id=j.id and j.finished_at is not null",
            )
            sql(
                c,
                """update job_attempts a set ended_at=clock_timestamp(),outcome=j.status from jobs j
                where j.id=a.job_id and j.finished_at is not null and a.ended_at is null""",
            )
            sql(c, "delete from idempotency_records where expires_at<=now()")
            sql(
                c,
                "delete from import_row_results where import_job_id in (select id from jobs where finished_at<now()-interval '30 days')",
            )


def sweep_orphans(engine):
    """Recover a put followed by process death or a rolled-back DB transaction."""
    from uuid import UUID

    for key in storage.aged_artifacts():
        try:
            owner, filename = key.split("/")
            uid = UUID(owner)
            stem, suffix = filename.split(".")
            if (
                str(UUID(stem)) != stem
                or str(uid) != owner
                or suffix not in ("upload", "json")
            ):
                continue
        except ValueError:
            continue
        with engine.begin() as c:
            bind(c, uid)
            sql(c, "select id from users where id=:uid for update", uid=uid)
            if not sql(
                c,
                """select 1 from import_uploads where artifact_ref=:key
             union all select 1 from exports where artifact_ref=:key""",
                key=key,
            ).first():
                storage.purge(uid, filename)
