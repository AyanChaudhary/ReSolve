"""M3 HTTP adapter driven by the approved OpenAPI operations."""

import csv
import hashlib
import json
from uuid import UUID, uuid4

from fastapi import APIRouter, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from . import jobs, storage, views
from . import library as lib
from . import records as rec
from .account import db
from .merge import reconcile
from .security import BASE, require, sql

router = APIRouter(prefix=BASE)


def preview(c, r, b, data):
    p = b["platform"]
    zone = sql(c, "select timezone from preferences").scalar_one()
    rows = rec.parse(data, b["format"], p)
    results = []
    seen = set()
    known = set(
        sql(
            c, "select source_key from source_records where origin in ('bulk','manual')"
        ).scalars()
    )
    existing = dict(
        sql(
            c,
            "select i.external_id,u.id from user_problems u join problem_identities i on i.id=u.problem_id where u.platform=:p and merged_into_id is null",
            p=p,
        ).all()
    )
    warnings = set()
    for i, row in enumerate(rows, 1):
        err = None
        target = None
        try:
            item = rec.normalize(row, p, zone)
            key = rec.fingerprint(["None", item])
            outcome = (
                "duplicate"
                if key in known or key in seen
                else "applied"
                if item["external_id"]
                else "needs_reconciliation"
            )
            target = existing.get(item["external_id"])
            if target and outcome == "applied":
                warnings.add(
                    "Matching platform IDs update existing records. Private overrides are preserved."
                )
            seen.add(key)
            if (
                item.get("submission", {}).get("verdict", "").lower()
                in ("ok", "ac", "accepted")
                and item["status"] != "solved"
            ):
                warnings.add("An accepted submission may change the recorded status.")
        except (ValueError, OverflowError, TypeError) as exc:
            outcome = "rejected"
            err = rec.row_error(exc)
        results.append(
            {
                "row_number": i,
                "row_key": f"bulk:v1:{i}",
                "outcome": outcome,
                "user_problem_id": target,
                "error": err,
            }
        )

    def count(k):
        return sum(v["outcome"] == k for v in results)

    invalid = count("rejected")
    totals = {
        "rows": len(rows),
        "valid": len(rows) - invalid,
        "invalid": invalid,
        "duplicates": count("duplicate"),
        "needs_reconciliation": count("needs_reconciliation"),
    }
    uid = uuid4()
    ref = f"{r.state.uid}/{uid}.upload"
    expiry = sql(
        c,
        """insert into import_uploads(id,user_id,platform,format,content_digest,artifact_ref,byte_size,row_count,preview_summary,expires_at)
 values(:id,current_user_id(),:p,:fmt,:digest,:ref,:size,:n,cast(:summary as jsonb),now()+interval '24 hours') returning expires_at""",
        id=uid,
        p=p,
        fmt=b["format"],
        digest=hashlib.sha256(data).digest(),
        ref=ref,
        size=len(data),
        n=len(rows),
        summary=json.dumps({"zone": zone, "totals": totals}),
    ).scalar_one()
    storage.put(ref, data)
    return {
        "upload_id": uid,
        "platform": p,
        "expires_at": expiry,
        "totals": totals,
        "sample_rows": results[:50],
        "warnings": sorted(warnings),
    }


def match(r, row):
    tag = r.headers.get("if-match")
    require(tag, 428, "PRECONDITION_REQUIRED")
    require(
        tag == f'"{row["version"]}"',
        412,
        "VERSION_CONFLICT",
        current_version=row["version"],
    )


def collection(c, r, query, keys, convert, params=None, order="id", desc=False):
    params = params or {}
    for k in keys:
        if k in r.query_params:
            query += " and " + ("facts ? " if k == "field" else k + "=") + ":" + k
            params[k] = r.query_params[k]
    return views.page(c, r, query, params, order, desc, convert)


def execute(c, r, op, b, file):
    if op.startswith(("mastery_", "learn_")):
        from . import mastery

        return mastery.execute(c, r, op, b)
    q = r.query_params
    ids = r.path_params
    pid = ids.get("id") or ids.get("job_id")
    if r.url.path.startswith(BASE + "/review"):
        from . import retention

        return retention.execute(c, r, op, b)
    if r.url.path.startswith(
        (BASE + "/plans", BASE + "/dashboard", BASE + "/progress")
    ):
        from . import planning

        return planning.execute(c, r, op, b)
    if op == "list_platforms":
        return [jobs.capabilities(p) for p in rec.PLATFORMS]
    if op == "list_profiles":
        return collection(
            c,
            r,
            jobs.PROFILE,
            ["platform", "status"],
            lambda row: views.shape("Profile", row),
        )
    if op == "connect_profile":
        return jobs.connect(c, b)
    if op in ("get_profile", "disconnect_profile", "refresh_profile"):
        row = lib.one(c, jobs.PROFILE + " and id=:id for update", id=pid)
        if op == "get_profile":
            return views.shape("Profile", row)
        if op == "refresh_profile":
            return jobs.schedule(c, row, True)
        match(r, row)
        return jobs.disconnect(c, pid)
    if op == "preview_import":
        return preview(c, r, b, file)
    if op == "submit_import":
        return jobs.submit(c, b["upload_id"])
    if op == "get_job":
        return jobs.job(c, pid)
    if op in ("retry_job", "cancel_job"):
        return jobs.action(c, pid, op.split("_")[0])
    if op == "list_imports":
        return collection(
            c,
            r,
            "select r.*,r.job_id as id from import_runs r join jobs j on r.job_id=j.id where true",
            ["platform", "status"],
            lambda row: jobs.run(c, row),
            order="created_at",
            desc=True,
        )
    if op in ("get_import", "list_import_rows"):
        run = lib.one(c, "select * from import_runs where job_id=:id", id=pid)
        if op == "get_import":
            return jobs.run(c, run)
        return collection(
            c,
            r,
            """select *,case when error_code is not null then jsonb_build_object('code',error_code,'message',safe_message) end as error from import_row_results where import_job_id=:id""",
            ["outcome"],
            lambda row: views.shape("ImportRow", row),
            {"id": pid},
            "coalesce(row_number,0)",
        )
    if op == "list_problems":
        return views.listing(c, r)
    if op == "create_problem":
        item = rec.normalize(
            b, b["platform"], sql(c, "select timezone from preferences").scalar()
        )
        pid, _ = lib.apply(c, item)
        return views.detail(c, pid)
    p = lib.owned(c, pid)
    if op == "get_problem":
        return views.detail(c, pid)
    if op in ("update_problem", "reconcile_problem"):
        match(r, p)
    if op == "update_problem":
        lib.correct(c, p, b)
        return views.detail(c, pid)
    if op in ("preview_reconciliation", "reconcile_problem"):
        return reconcile(c, p, q if r.method == "GET" else b, r.method == "GET")
    if op == "list_sources":
        return collection(
            c,
            r,
            "select * from source_records where user_problem_id in " + lib.ROOT,
            ["origin", "field"],
            lambda row: views.shape("SourceRecord", row),
            {"pid": pid},
            "observed_at",
            True,
        )
    if op == "list_submissions":
        return collection(
            c,
            r,
            "select * from submissions where user_problem_id=:pid",
            ["verdict"],
            lambda row: views.shape("Submission", row),
            {"pid": pid},
            "coalesce(submitted_at,'-infinity'::timestamptz)::text",
            True,
        )
    if op == "create_submission":
        s = lib.submission(c, pid, p["platform"], rec.submission(b), "manual")
        lib.observe(
            c,
            pid,
            {"platform": p["platform"], "submission": b},
            rec.fingerprint([str(pid), b]),
            "manual",
            None,
            None,
        )
        lib.resolve(c, pid)
        return views.shape("Submission", s)
    if op == "list_approaches":
        return collection(
            c,
            r,
            "select * from approaches where user_problem_id=:pid",
            [],
            lambda row: views.shape("Approach", row),
            {"pid": pid},
        )
    if op == "create_approach":
        row = lib.add_approach(c, pid, rec.approach(b))
    else:
        aid = ids["approach_id"]
        row = lib.one(
            c,
            "select * from approaches where user_problem_id=:pid and id=:aid for update",
            pid=pid,
            aid=aid,
        )
        if op == "get_approach":
            return views.shape("Approach", row)
        match(r, row)
        if op == "delete_approach":
            sql(c, "delete from approaches where id=:aid", aid=aid)
            row = None
        else:
            rec.approach(b)
            if b.get("kind") == "original":
                require(
                    lib.original(c, pid) in (None, row["id"]), 409, "ORIGINAL_EXISTS"
                )
            fields = ",".join(k + "=:" + k for k in b)
            row = lib.one(
                c,
                f"update approaches set {fields},version=version+1 where id=:aid returning *",
                aid=aid,
                **b,
            )
    sql(c, "update user_problems set version=version+1 where id=:pid", pid=pid)
    return views.shape("Approach", row) if row else None


def handle(c, r, spec, b, file):
    try:
        for k, v in r.path_params.items():
            if k == "date":
                continue
            UUID(v)
        allowed = {
            p["name"]: p for p in spec.get("parameters", []) if p["in"] == "query"
        }
        rec.check(set(r.query_params) <= set(allowed))
        for k, p in allowed.items():
            v = r.query_params.get(k)
            rec.check(v or not p["required"])
            if v is not None:
                rec.check(len(v) <= 4096 and "\0" not in v)
                if "enum" in p["schema"]:
                    rec.check(v in p["schema"]["enum"])
                if k == "limit":
                    rec.check(1 <= int(v) <= 100)
                if k == "due":
                    rec.check(v in ("true", "false"))
        status = int(next(iter(spec["responses"])))
        op = spec["operationId"]
        if "requestBody" in spec:
            name = next(iter(spec["requestBody"]["content"].values()))["schema"][
                "$ref"
            ].split("/")[-1]
            rec.validate(name, b)
            if name in ("ReviewGrade", "ReviewSkip"):
                b.setdefault("active_seconds", None)
        else:
            rec.check(b is None)
        old = None
        if r.method == "POST":
            key = str(UUID(r.headers.get("idempotency-key", "")))
            digest = bytes.fromhex(rec.fingerprint([b, r.headers.get("if-match")]))
            route = r.url.path
            old = sql(
                c,
                "select request_hash,response_payload,response_status from idempotency_records where operation=:route and key=:key",
                route=route,
                key=key,
            ).first()
            if old:
                require(old.request_hash == digest, 409, "IDEMPOTENCY_KEY_REUSED")
        payload = old.response_payload if old else execute(c, r, op, b, file)
        if isinstance(payload, Response):
            return payload
        if op == "mastery_summary":
            from pydantic_core import to_json

            return Response(
                to_json(payload),
                200,
                media_type="application/json",
                headers={"ETag": f'"{payload["version"]}"'},
            )
        payload = jsonable_encoder(payload)
        if old:
            status = old.response_status
        elif getattr(r.state, "created", False):
            status = 201
        if r.method == "POST" and not old:
            sql(
                c,
                """insert into idempotency_records(user_id,operation,key,request_hash,response_status,response_payload,expires_at)
   values(current_user_id(),:route,:key,:digest,:status,cast(:payload as jsonb),now()+interval '7 days')""",
                route=route,
                key=key,
                digest=digest,
                status=status,
                payload=json.dumps(payload),
            )
        if status == 204:
            return Response(status_code=204)
        headers = {}
        if "ETag" in spec["responses"][str(status)].get("headers", {}):
            headers["ETag"] = f'"{payload["version"]}"'
        if status in (201, 202):
            headers["Location"] = (
                BASE + "/jobs/" + payload["id"]
                if status == 202
                else r.url.path
                + "/"
                + str(payload.get("id") or payload.get("upload_id"))
            )
        if op == "create_plan" and status == 201:
            headers["Location"] = BASE + "/plans/" + payload["local_date"]
        return JSONResponse(payload, status, headers)
    except (ValueError, TypeError, OverflowError, csv.Error, RecursionError) as exc:
        require(
            False,
            422,
            "INVALID_IMPORT_FORMAT" if file is not None else rec.row_error(exc)["code"],
        )


def adapter(spec):
    async def endpoint(r: Request, c=db):
        data = b = None
        if spec["operationId"] == "preview_import":
            async with r.form(max_files=1, max_fields=2, max_part_size=1024) as form:
                require(
                    set(form) == {"platform", "format", "file"}
                    and isinstance(form["file"], UploadFile),
                    422,
                    "INVALID_IMPORT_FORMAT",
                )
                data = await form["file"].read(10485761)
                require(len(data) <= 10485760, 413, "BODY_TOO_LARGE")
                b = {
                    "platform": form["platform"],
                    "format": form["format"],
                    "file": hashlib.sha256(data).hexdigest(),
                }
        elif await r.body():
            try:
                b = rec.loads(await r.body())
            except (ValueError, RecursionError):
                require(False, 400, "INVALID_JSON")
        return await run_in_threadpool(handle, c, r, spec, b, data)

    return endpoint


for path, ops in rec.SPEC["paths"].items():
    if path.split("/")[1] in {
        "mastery",
        "plans",
        "dashboard",
        "progress",
        "reviews",
        "review-sessions",
        "profiles",
        "platforms",
        "problems",
        "imports",
        "jobs",
    }:
        for verb, spec in ops.items():
            router.add_api_route(
                path, adapter(spec), methods=[verb.upper()], name=spec["operationId"]
            )
