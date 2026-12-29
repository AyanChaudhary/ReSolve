import hashlib
import json
from contextlib import contextmanager
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import available_timezones

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import storage
from .identity import clear, fresh
from .security import (
    BASE,
    SESSION,
    TOKEN,
    csrf,
    encode,
    mac,
    random_token,
    require,
    sha,
    sql,
    tenant,
)

router = APIRouter(prefix=BASE)
db = Depends(tenant, scope="function")
USER = "id,display_name,email,created_at,version"
PREF = "timezone,target_retention,study_budget_seconds,beta_metrics_enabled,struggle_weight,topic_weight,difficulty_weight,daily_review_limit,minimum_problem_rating,version"
zones = available_timezones()


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Profile(Body):
    display_name: str | None = Field(max_length=120)

    @field_validator("display_name")
    @classmethod
    def clean(cls, v):
        if v is None:
            return None
        if not v.strip() or not v.isprintable():
            raise ValueError()
        return v.strip()


WEIGHTS = ("struggle_weight", "topic_weight", "difficulty_weight")


class Preferences(Body):
    minimum_problem_rating: int = Field(default=1200, ge=0, le=100000)
    daily_review_limit: int = Field(default=8, ge=1, le=50)
    struggle_weight: int = Field(default=40, ge=0, le=100)
    topic_weight: int = Field(default=35, ge=0, le=100)
    difficulty_weight: int = Field(default=25, ge=0, le=100)
    timezone: str = "UTC"
    study_budget_seconds: int = Field(default=1800, ge=60, le=86400)
    target_retention: float = Field(default=0.9, gt=0, lt=1, multiple_of=0.0001)
    beta_metrics_enabled: bool = False

    @model_validator(mode="after")
    def validate_patch(self):
        if not self.model_fields_set or self.timezone not in zones:
            raise ValueError()
        return self


def get(c, prefs=False):
    return dict(
        sql(
            c,
            ("select " + PREF + " from preferences")
            if prefs
            else ("select " + USER + " from users"),
        )
        .mappings()
        .one()
    )


def versioned(data, response):
    response.headers["ETag"] = f'"{data["version"]}"'
    return jsonable_encoder(data)


def patch(r, c, body, response):
    prefs = isinstance(body, Preferences)
    old = get(c, prefs)
    tag = r.headers.get("if-match")
    require(tag, 428, "PRECONDITION_REQUIRED")
    require(tag == f'"{old["version"]}"', 412, "VERSION_CONFLICT")
    changes = {
        k: v
        for k, v in body.model_dump(exclude_unset=True).items()
        if v != jsonable_encoder(old[k])
    }
    if prefs:
        require(any((old | changes)[k] for k in WEIGHTS), 422, "ZERO_WEIGHTS")
    if changes:
        table = "preferences" if prefs else "users"
        assignments = ",".join(f"{k}=:{k}" for k in changes)
        owner = "user_id" if prefs else "id"
        sql(
            c,
            f"update {table} set {assignments},version=version+1 where {owner}=current_user_id()",
            **changes,
        )
        if prefs:
            sql(
                c,
                """insert into preference_changes(user_id,changed_fields,previous_values,resulting_values)
                values(current_user_id(),cast(:fields as jsonb),cast(:old as jsonb),cast(:new as jsonb))""",
                fields=json.dumps(list(changes)),
                old=json.dumps(jsonable_encoder({k: old[k] for k in changes})),
                new=json.dumps(changes),
            )
    return versioned(get(c, prefs), response)


@router.get("/me")
def me(r: Request, response: Response, c=db):
    response.headers["X-CSRF-Token"] = csrf(r.cookies[SESSION])
    return versioned(get(c), response)


@router.patch("/me")
def edit_me(r: Request, body: Profile, response: Response, c=db):
    return patch(r, c, body, response)


@router.get("/preferences")
def preferences(response: Response, c=db):
    return versioned(get(c, True), response)


@router.patch("/preferences")
def edit_preferences(r: Request, body: Preferences, response: Response, c=db):
    return patch(r, c, body, response)


class ExportCreate(Body):
    format: Literal["json_v1"]


class Delete(Body):
    confirm: bool = Field(strict=True)

    @field_validator("confirm")
    @classmethod
    def confirmed(cls, v):
        if not v:
            raise ValueError()
        return v


def enqueue(c, kind, key):
    return dict(
        sql(
            c,
            """insert into jobs(user_id,kind,logical_key,max_attempts)
        values(current_user_id(),:kind,:key,5) returning id,kind,status,attempt,available_at,
        started_at,finished_at,cancel_requested_at,null as error,3 as poll_after_seconds""",
            kind=kind,
            key=str(key),
        )
        .mappings()
        .one()
    )


def remember(c, op, key, body, payload):
    sql(
        c,
        """insert into idempotency_records(user_id,operation,key,request_hash,response_status,response_payload,expires_at)
        values(current_user_id(),:op,:key,:digest,202,cast(:payload as jsonb),now()+interval '7 days')""",
        op=op,
        key=str(key),
        digest=sha(body.model_dump_json()),
        payload=json.dumps(jsonable_encoder(payload)),
    )


@router.post("/exports")
def create_export(body: ExportCreate, idempotency_key: Annotated[UUID, Header()], c=db):
    old = sql(
        c,
        "select request_hash,response_payload from idempotency_records where operation='export' and key=:key",
        key=str(idempotency_key),
    ).first()
    if old:
        require(
            old.request_hash == sha(body.model_dump_json()),
            409,
            "IDEMPOTENCY_KEY_REUSED",
        )
        payload = old.response_payload
    else:
        require(
            sql(
                c,
                "select count(*) from exports where created_at>now()-interval '1 day'",
            ).scalar()
            < 5,
            429,
            "EXPORT_LIMIT",
        )
        job = enqueue(c, "export", idempotency_key)
        eid = sql(
            c,
            """insert into exports(user_id,job_id,format_version,status)
            values(current_user_id(),:job,'json_v1','pending') returning id""",
            job=job["id"],
        ).scalar()
        payload = jsonable_encoder({"export_id": eid, "job": job})
        remember(c, "export", idempotency_key, body, payload)
    return JSONResponse(
        payload, 202, headers={"Location": BASE + "/exports/" + payload["export_id"]}
    )


EXPORTS = """select id,job_id,format_version,case when expires_at<=now() then 'expired' else status end as status,
    expires_at,byte_size,encode(sha256,'hex') as sha256,created_at from exports"""


def present(row):
    data = dict(row)
    data.pop("created_at")
    data["download_url"] = (
        BASE + "/exports/" + str(data["id"]) + "/download"
        if data["status"] == "ready"
        else None
    )
    return data


def cursor_for(uid, status, eid):
    return f"{eid}." + encode(mac("SESSION_DIGEST_KEY", f"cursor:{uid}:{status}:{eid}"))


@router.get("/exports")
def exports(
    r: Request,
    status: Literal["pending", "ready", "failed", "expired"] | None = None,
    limit: int = Query(50, ge=1, le=100),
    cursor: str | None = None,
    c=db,
):
    query = f"select * from ({EXPORTS}) e where true"
    params = {"n": limit + 1}
    if status:
        query += " and status=:status"
        params["status"] = status
    if cursor is not None:
        eid = cursor.split(".")[0]
        require(
            len(eid) == 36 and cursor == cursor_for(r.state.uid, status, eid),
            400,
            "INVALID_CURSOR",
        )
        query += (
            " and (created_at,id)<(select created_at,id from exports where id=:eid)"
        )
        params["eid"] = UUID(eid)
    rows = (
        sql(c, query + " order by created_at desc,id desc limit :n", **params)
        .mappings()
        .all()
    )
    return {
        "items": list(map(present, rows[:limit])),
        "next_cursor": cursor_for(r.state.uid, status, rows[limit - 1]["id"])
        if len(rows) > limit
        else None,
    }


@router.get("/exports/{id}")
def export(id: UUID, c=db):
    row = sql(c, EXPORTS + " where id=:id", id=id).mappings().first()
    require(row, 404, "NOT_FOUND")
    return present(row)


@router.get("/exports/{id}/download")
def download(r: Request, id: UUID, c=db):
    row = export(id, c)
    require(row["status"] != "expired", 410, "EXPIRED")
    require(row["status"] == "ready", 409, "NOT_READY")
    data = storage.read(f"{r.state.uid}/{id}.json")
    require(hashlib.sha256(data).hexdigest() == row["sha256"], 503, "UNAVAILABLE")
    return Response(
        data,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="dsa-export.json"'},
    )


@router.delete("/account")
def delete_account(
    r: Request, body: Delete, idempotency_key: Annotated[UUID, Header()]
):
    token = random_token()
    with contextmanager(tenant)(r) as c:
        fresh(r)
        sql(
            c,
            "update users set status='deleting',deletion_requested_at=now(),version=version+1 where id=current_user_id()",
        )
        sql(
            c,
            "update app_sessions set revoked_at=now() where user_id=current_user_id() and revoked_at is null",
        )
        sql(
            c,
            """update jobs set status='canceled',lease_token=null,lease_expires_at=null,
            cancel_requested_at=now(),finished_at=now(),version=version+1 where user_id=current_user_id() and status in ('queued','running','retry_wait')""",
        )
        sql(c, "delete from profile_sync_guards where user_id=current_user_id()")
        job = enqueue(c, "account_delete", idempotency_key)
        rid, at = sql(
            c,
            """insert into deletion_requests(user_id,job_id,status,provider_cleanup_state)
            values(current_user_id(),:job,'pending','pending') returning id,requested_at""",
            job=job["id"],
        ).one()
        payload = {"request_id": rid, "requested_at": at, "status": "accepted"}
        remember(c, "delete", idempotency_key, body, payload)
        with r.app.state.identity.begin() as identity:
            subjects = sql(
                identity,
                "select issuer,subject from identities where user_id=:uid",
                uid=r.state.uid,
            ).all()
        intent = storage.intent(r.state.uid, rid, subjects)
        storage.record(intent, "proposed")
        with r.app.state.receipts.begin() as receipts:
            sql(
                receipts,
                """insert into deletion_receipts(request_id,token_digest,status,expires_at)
                values(:id,:digest,'accepted',now()+interval '7 days')""",
                id=rid,
                digest=sha(token),
            )
    storage.record(intent, "accepted")
    return clear(
        JSONResponse(
            jsonable_encoder(dict(**payload, status_receipt=token)),
            202,
            headers={"Location": BASE + "/account/deletion-status"},
        )
    )


@router.get("/account/deletion-status")
def deletion_status(r: Request):
    scheme, _, token = r.headers.get("authorization", "").partition(" ")
    require(
        scheme.lower() == "bearer" and TOKEN.fullmatch(token), 401, "RECEIPT_REQUIRED"
    )
    with r.app.state.receipts.begin() as c:
        row = sql(
            c,
            "select status,expires_at<=now() as expired from deletion_receipts where token_digest=:key",
            key=sha(token),
        ).first()
        require(row, 404, "NOT_FOUND")
        require(not row.expired and row.status != "expired", 410, "EXPIRED")
        return {"status": row.status}
