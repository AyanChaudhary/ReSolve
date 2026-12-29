"""Private library operations. Caller holds the active account lock."""

import json
from uuid import uuid4

from .eligibility import transition
from .records import (
    FIELDS,
    check,
    fingerprint,
    instant,
    link,
    metadata,
)
from .security import require, sql


def one(c, q, **params):
    row = sql(c, q, **params).mappings().first()
    require(row, 404, "NOT_FOUND")
    return dict(row)


def owned(c, pid):
    p = one(
        c,
        "select * from user_problems where id=:id and user_id=current_user_id() for update",
        id=pid,
    )
    require(
        not p["merged_into_id"],
        409,
        "MERGED_RESOURCE",
        survivor_id=str(p["merged_into_id"]),
    )
    return p


def identity(c, p, x):
    if not x:
        return None
    sql(
        c,
        "insert into problem_identities(platform,external_id) values(:p,:x) on conflict do nothing",
        p=p,
        x=x,
    )
    return sql(
        c,
        "select id from problem_identities where platform=:p and external_id=:x",
        p=p,
        x=x,
    ).scalar_one()


def facts(b, source=False):
    return {
        k: {
            "value": v,
            "availability": "available" if v is not None else "unknown",
            "verification": "source_confirmed" if source else "user_asserted",
        }
        for k, v in b.items()
        if k not in ("submission", "source_code", "approach")
    }


def observe(c, pid, b, key, origin, profile, job):
    f = facts(b, origin == "source")
    if "submission" in b:
        f.update(facts(b["submission"], origin == "source"))
    if "approach" in b:
        f.update(facts({"approach_digest": fingerprint(b["approach"])}))
    return sql(
        c,
        """insert into source_records(user_id,user_problem_id,origin,source_key,facts,observed_at,occurred_at,contract_version,linked_profile_id,import_run_id)
 values(current_user_id(),:id,:origin,:key,cast(:facts as jsonb),clock_timestamp(),:at,:version,:profile,:job)
 on conflict do nothing returning id""",
        id=pid,
        origin=origin,
        key=key,
        facts=json.dumps(f),
        at=b.get("solved_at")
        if b.get("status") == "solved" and origin != "source"
        else b.get("submission", {}).get("submitted_at"),
        version=b["platform"] + ".v1",
        profile=profile,
        job=job,
    ).scalar()


def original(c, pid):
    return sql(
        c,
        "select id from approaches where user_problem_id=:id and kind='original'",
        id=pid,
    ).scalar()


def add_approach(c, pid, b, imported=False):
    b = b.copy()
    if b["kind"] == "original" and original(c, pid):
        require(imported, 409, "ORIGINAL_EXISTS")
        b["kind"] = "alternative"
    # Column names come only from validated ApproachInput.
    cols = ",".join(b)
    vals = ",".join(":" + k for k in b)
    return one(
        c,
        f"""insert into approaches(user_id,user_problem_id,{cols}) values(current_user_id(),:pid,{vals}) returning *""",
        pid=pid,
        **b,
    )


def submission(c, pid, p, s, origin, profile=None, client=None):
    remote = origin == "source"
    ext = s.get("external_submission_id")
    discriminator = ext or client or s.get("client_row_id") or s
    key = (
        "cf:submission:" + ext
        if remote
        else fingerprint(["manual", str(pid), discriminator])
    )
    keys = [key]
    if not remote:
        keys.extend(
            fingerprint(["manual", str(alias), discriminator])
            for alias in sql(
                c, "select id from user_problems where merged_into_id=:id", id=pid
            ).scalars()
        )
    old = (
        sql(
            c,
            "select * from submissions where platform=:p and dedup_key=any(:keys) order by created_at,id limit 1",
            p=p,
            keys=keys,
        )
        .mappings()
        .first()
    )
    if old and old["user_problem_id"] != pid:
        raise ValueError("NEEDS_RECONCILIATION")
    fields = {
        k: s.get(k)
        for k in (
            "external_submission_id",
            "verdict",
            "submitted_at",
            "language",
            "source_code",
        )
    }
    if not remote and (fields["verdict"] or "").lower() in ("ok", "ac", "accepted"):
        fields["verdict"] = "accepted"
    if (
        old
        and remote
        and old["verdict"] == fields["verdict"]
        and old["language"] == fields["language"]
        and old["submitted_at"].isoformat() == fields["submitted_at"]
    ):
        return dict(old)
    if old and not remote:
        for k, v in fields.items():
            if k == "submitted_at" and v:
                from datetime import datetime

                v = datetime.fromisoformat(v)
            check(v is None or v == old[k], "NEEDS_RECONCILIATION")
        return dict(old)
    if (
        old
        and fields["verdict"] in (None, "pending")
        and old["verdict"] not in (None, "pending")
    ):
        fields["verdict"] = old["verdict"]
    return one(
        c,
        """insert into submissions(user_id,user_problem_id,platform,linked_profile_id,dedup_key,origin,verification,field_provenance,
 external_submission_id,verdict,submitted_at,language,source_code) values(current_user_id(),:pid,:p,:profile,:key,:origin,:verification,cast(:facts as jsonb),:external_submission_id,:verdict,:submitted_at,:language,:source_code)
 on conflict(user_id,platform,dedup_key) do update set verdict=excluded.verdict,language=coalesce(excluded.language,submissions.language),
 submitted_at=coalesce(excluded.submitted_at,submissions.submitted_at),field_provenance=excluded.field_provenance,version=submissions.version+1 returning *""",
        pid=pid,
        p=p,
        profile=profile,
        key=key,
        origin=origin,
        verification="source_confirmed" if remote else "user_asserted",
        facts=json.dumps(facts(fields, remote)),
        **fields,
    )


ROOT = "(select id from user_problems where id=:pid or merged_into_id=:pid)"


def resolve(c, pid, chosen=None):
    p = owned(c, pid)
    evidence = sql(
        c,
        f"""select facts->'status'->>'value' as status,occurred_at as at,id,origin,
 case when facts ? 'local_date' then 'date' else 'instant' end as precision from source_records where user_problem_id in {ROOT}
 and origin!='source' and facts ? 'status' and not facts ? 'correction'
 union all select case when verdict='accepted' then 'solved' else 'attempted' end,submitted_at,null,origin,'instant'
 from submissions where user_problem_id=:pid order by at nulls last""",
        pid=pid,
    ).all()
    solves = [x for x in evidence if x.status == "solved"]
    actual = (
        "solved"
        if solves
        else (
            "attempted"
            if any(x.status == "attempted" for x in evidence)
            else "unsolved"
        )
    )
    status = p["user_asserted_status"] or actual
    verified = any(x.origin == "source" and x.status == status for x in evidence)
    verification = "source_confirmed" if verified else "user_asserted"
    if (
        status != actual
        or (
            not p["user_asserted_status"]
            and any(
                x.origin != "source" and x.status != actual
                for x in evidence
                if x.id is not None
            )
            and any(x.status == "solved" and x.id is None for x in evidence)
        )
        or (
            status != "solved"
            and sql(
                c,
                f"select exists(select 1 from source_records where user_problem_id in {ROOT} and origin='source' and facts->'status'->>'value'='solved')",
                pid=pid,
            ).scalar()
        )
    ):
        verification = "conflicting"
    if (
        status == "attempted"
        and not p["user_asserted_status"]
        and all(x.origin == "source" for x in evidence)
        and not sql(
            c,
            "select 1 from submissions where user_problem_id=:pid and verdict is not null limit 1",
            pid=pid,
        ).scalar()
    ):
        verification = "unknown"
    first = solves[0] if solves else None
    at = first.at if first else None
    precision = first.precision if at else None
    sid = first.id if first else None
    if (
        sid
        and not sql(
            c,
            "select 1 from source_records where id=:id and user_problem_id=:pid",
            id=sid,
            pid=pid,
        ).scalar()
    ):
        sid = None
    if "_date" in p["overrides"]:
        d = p["overrides"]["_date"]
        at, precision, sid = d["value"], d["precision"], d["id"]
    if status != "solved":
        at = precision = sid = None
    sql(
        c,
        """update user_problems set status=:status,verification=:v,first_solved_at=:at,solve_date_precision=:precision,solve_source_record_id=:sid,version=version+1 where id=:pid""",
        status=status,
        v=verification,
        at=at,
        precision=precision,
        sid=sid,
        pid=pid,
    )
    transition(c, pid, chosen)
    refresh_search(c, pid)


def refresh_search(c, pid):
    from .views import BASE_QUERY

    sql(
        c,
        """update user_problems set search_document=to_tsvector('simple',concat_ws(' ',v.external_id,v.platform,
 v.resolved#>>'{title,value}',v.resolved#>>'{topics,value}',v.resolved#>>'{patterns,value}'))
 from ("""
        + BASE_QUERY
        + " and u.id=:pid) v where user_problems.id=:pid",
        pid=pid,
    )


def apply(c, b, origin="manual", profile=None, job=None):
    p, x = b["platform"], b["external_id"]
    remote = origin == "source"
    key = fingerprint([str(profile), b])
    old = sql(
        c,
        """select coalesce(u.merged_into_id,u.id) from source_records s join user_problems u on u.id=s.user_problem_id
 where (s.origin=:origin or (s.origin in ('manual','bulk') and :origin in ('manual','bulk'))) and s.source_key=:key""",
        origin=origin,
        key=key,
    ).scalar()
    if old and not remote:
        return old, "duplicate"
    cid = identity(c, p, x)
    pid = sql(
        c,
        "select id from user_problems where problem_id=:cid and merged_into_id is null for update",
        cid=cid,
    ).scalar()
    if not cid and b.get("client_row_id"):
        pid = sql(
            c,
            """select coalesce(u.merged_into_id,u.id) from source_records s join user_problems u on u.id=s.user_problem_id
  where u.platform=:p and s.facts->'client_row_id'->>'value'=:client limit 1""",
            client=b["client_row_id"],
            p=p,
        ).scalar()
    if not pid:
        pid = sql(
            c,
            """insert into user_problems(user_id,problem_id,platform,provisional_label,status,verification)
  values(current_user_id(),:cid,:p,:label,:status,'unknown') returning id""",
            cid=cid,
            p=p,
            label=None if cid else b.get("title") or b.get("url"),
            status=b["status"],
        ).scalar_one()
    if remote:
        for k in FIELDS:
            if b.get(k) is not None and cid:
                sql(
                    c,
                    """insert into canonical_fields values(:id,:field,cast(:val as jsonb),'observed','codeforces',now(),'codeforces.v1')
    on conflict(problem_id,field) do update set value=excluded.value,observed_at=excluded.observed_at
    where canonical_fields.observed_at<=excluded.observed_at""",
                    id=cid,
                    field=k,
                    val=json.dumps(b[k]),
                )
    if b.get("submission"):
        if old and remote:
            current = sql(
                c,
                "select verdict,language,submitted_at from submissions where user_problem_id=:pid and dedup_key=:key",
                pid=pid,
                key="cf:submission:" + b["submission"]["external_submission_id"],
            ).first()
            if (
                current
                and current.verdict == b["submission"]["verdict"]
                and current.language == b["submission"]["language"]
                and current.submitted_at.isoformat() == b["submission"]["submitted_at"]
            ):
                return pid, "duplicate"
        submission(c, pid, p, b["submission"], origin, profile, b.get("client_row_id"))
    if (
        "approach" in b
        and not sql(
            c,
            f"""select 1 from source_records where user_problem_id in {ROOT}
 and facts->'approach_digest'->>'value'=:digest limit 1""",
            pid=pid,
            digest=fingerprint(b["approach"]),
        ).scalar()
    ):
        add_approach(c, pid, b["approach"], True)
    observe(c, pid, b, key, origin, profile, job)
    resolve(c, pid)
    return pid, ("duplicate" if old else "applied" if cid else "needs_reconciliation")


def correct(c, p, b):
    pid = p["id"]
    ov = p["overrides"]
    status = (
        None
        if b.get("clear_status_override")
        else b.get("status", p["user_asserted_status"])
    )
    changed = {}
    for k, item in b.get("overrides", {}).items():
        if item is None:
            ov.pop(k, None)
        else:
            value = metadata(p["platform"], {k: item["value"]})[k]
            if k == "url" and value and p["problem_id"]:
                check(
                    link(p["platform"], value)
                    == sql(
                        c,
                        "select external_id from problem_identities where id=:cid",
                        cid=p["problem_id"],
                    ).scalar(),
                    "IDENTITY_MISMATCH",
                )
            ov[k] = {
                "value": value,
                "observed_at": sql(c, "select now()").scalar().isoformat(),
            }
            changed[k] = value
    event = dict(changed, platform=p["platform"], correction=True, status=status)
    if "solved_at" in b:
        v = b["solved_at"]
        check(not v or (status or p["status"]) == "solved")
        zone = sql(c, "select timezone from preferences").scalar()
        event["solved_at"] = instant(v, zone)
        if v and len(v) == 10:
            event.update(local_date=v, timezone=zone)
    sid = observe(c, pid, event, str(uuid4()), "manual", None, None)
    if "solved_at" in b:
        ov["_date"] = {
            "value": event["solved_at"],
            "precision": ("date" if len(v) == 10 else "instant") if v else None,
            "id": str(sid),
        }
    if b.get("clear_status_override"):
        ov.pop("_date", None)
    sql(
        c,
        "update user_problems set overrides=cast(:ov as jsonb),user_asserted_status=:status where id=:id",
        id=pid,
        ov=json.dumps(ov),
        status=status,
    )
    resolve(c, pid)
