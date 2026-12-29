import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import time
from collections import OrderedDict
from http import HTTPStatus
from threading import Lock
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, event, text

BASE = "/api/v1"
SESSION = "dsa_session"
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
log = logging.getLogger("uvicorn.error")
limits = OrderedDict()
lock = Lock()


class Denied(Exception):
    def __init__(self, status, code, **details):
        self.details = details
        self.status, self.code = status, code


def require(ok, status=403, code="FORBIDDEN", **details):
    if not ok:
        raise Denied(status, code, **details)


def problem(r, status, code, **details):
    if status == 429:
        details.setdefault("retry_after_seconds", 60)
    return JSONResponse(
        {
            "type": "urn:dsa:error:" + code,
            "title": HTTPStatus(status).phrase,
            "status": status,
            "code": code,
            "request_id": r.state.request_id,
            **details,
        },
        status,
        media_type="application/problem+json",
        headers={"Retry-After": str(details.get("retry_after_seconds", 60))}
        if status in (429, 503)
        else {},
    )


def quota(key, maximum):
    minute = int(time.monotonic() / 60)
    with lock:
        old, count = limits.pop(key, (minute, 0))
        count = count + 1 if old == minute else 1
        limits[key] = (minute, count)
        if len(limits) > 20000:
            limits.popitem(last=False)
    require(count <= maximum, 429, "RATE_LIMITED")


async def guard(r: Request, call_next):
    if r.url.path in ("/health/live", "/health/ready"):
        return await call_next(r)
    started = time.monotonic()
    r.state.request_id = str(uuid4())
    try:
        if os.getenv("APP_ENV") != "local":
            require(
                hmac.compare_digest(
                    r.headers.get("x-dsa-gateway", "").encode(),
                    os.environ["API_GATEWAY_SECRET"].encode(),
                )
            )
        for name in (
            "x-dsa-gateway",
            "origin",
            "authorization",
            "cookie",
            "x-csrf-token",
            "if-match",
            "idempotency-key",
            "content-type",
            "host",
        ):
            require(len(r.headers.getlist(name)) <= 1, 400, "DUPLICATE_HEADER")
        personal = os.getenv("APP_ENV") == "personal"
        expected_host = (
            (os.getenv("API_PUBLIC_HOST") or os.environ["RENDER_EXTERNAL_HOSTNAME"])
            if personal and (os.getenv("API_PUBLIC_HOST") or os.getenv("RENDER_EXTERNAL_HOSTNAME"))
            else os.environ["APP_ORIGIN"].split("//")[1]
        )
        require(r.headers.get("host") == expected_host)
        require(
            personal or not any(
                k in r.headers
                for k in ("forwarded", "x-forwarded-host", "x-forwarded-proto")
            )
        )
        require(
            len(r.query_params) == len(r.query_params.multi_items()),
            400,
            "DUPLICATE_PARAMETER",
        )
        if r.method != "GET":
            require(
                r.headers.get("origin") == os.environ["APP_ORIGIN"],
                403,
                "INVALID_ORIGIN",
            )
            preview = r.url.path == BASE + "/imports/preview"
            library = r.url.path.startswith(BASE + "/problems")
            media = r.headers.get("content-type", "").split(";")[0].lower()
            maximum = 10551296 if preview else 1048576 if library else 16384
            chunks = []
            size = 0
            async for chunk in r.stream():
                size += len(chunk)
                require(
                    size <= maximum,
                    413 if library or preview else 400,
                    "BODY_TOO_LARGE",
                )
                chunks.append(chunk)
            r._body = b"".join(chunks)
            if preview:
                require(media == "multipart/form-data", 415, "MULTIPART_REQUIRED")
            elif r.url.path != BASE + "/auth/logout" and (
                size
                or r.method != "DELETE"
                and not r.url.path.endswith(("/refresh", "/cancel", "/retry"))
            ):
                require(media == "application/json", 400, "JSON_REQUIRED")
        if r.url.path != BASE + "/account/deletion-status":
            require("authorization" not in r.headers, 401, "SESSION_REQUIRED")
        if r.url.path.startswith(BASE + "/auth/") or r.url.path.endswith(
            "/deletion-status"
        ):
            quota((r.url.path, r.headers.get("x-dsa-client", "proxy")), 10)
        async with r.app.state.admission:
            response = await call_next(r)
        runner = getattr(r.app.state, "personal_jobs", None)
        if runner and getattr(r.state, "uid", None) and response.status_code < 400:
            runner.request(immediate=r.method != "GET")
    except Denied as e:
        response = problem(r, e.status, e.code, **e.details)
    except Exception as e:  # noqa: BLE001 - keep provider and DB details out of logs
        log.error("request=%s failure=%s", r.state.request_id, type(e).__name__)
        response = problem(r, 503, "UNAVAILABLE")
    if r.url.path == BASE + "/auth/callback":
        cookie(response, "dsa_oidc", "", 0)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Request-ID": r.state.request_id,
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
        }
    )
    route = getattr(r.scope.get("route"), "name", "unknown")
    log.info(
        json.dumps(
            {
                "request_id": r.state.request_id,
                "action": route,
                "status": response.status_code,
                "duration_ms": round((time.monotonic() - started) * 1000, 2),
            }
        )
    )
    return response


def cookie(response, name, value, age):
    response.set_cookie(
        name, value, max_age=age, secure=True, httponly=True, samesite="lax", path="/"
    )


def random_token():
    return secrets.token_urlsafe(32)


def mac(key, value):
    return hmac.digest(os.environ[key].encode(), value.encode(), "sha256")


def encode(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def digest(token):
    return mac("SESSION_DIGEST_KEY", token)


def csrf(token):
    return encode(mac("CSRF_KEY", "v1:" + token))


def sha(value):
    return hashlib.sha256(value.encode()).digest()


def pool(role, size=1):
    engine = create_engine(
        os.environ[f"DSA_{role}_DATABASE_URL"],
        pool_size=size,
        max_overflow=0,
        pool_timeout=2,
        pool_pre_ping=True,
        pool_recycle=900,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 10 if os.getenv("APP_ENV") == "personal" else 2,
            "options": "-c statement_timeout=12000 -c search_path=pg_catalog,dsa"
            if os.getenv("APP_ENV") == "personal"
            else "-c statement_timeout=3000 -c search_path=pg_catalog,dsa",
        },
    )

    @event.listens_for(engine, "connect")
    def check_role(connection, record):
        with connection.cursor() as cursor:
            cursor.execute(
                """select not rolsuper and not rolbypassrls and not rolcreaterole
                and pg_has_role(current_user,%s,'USAGE')
                and (select count(*) from pg_roles where rolname in
                ('dsa_api','dsa_identity','dsa_deletion','dsa_dispatch','dsa_worker')
                and pg_has_role(current_user,oid,'MEMBER'))=1
                and current_setting('row_security')='on'
                and dsa.current_user_id() is null
                from pg_roles where rolname=current_user""",
                ("dsa_" + role.lower(),),
            )
            if cursor.fetchone() != (True,):
                raise RuntimeError("Unsafe database role")
        connection.rollback()

    return engine


def sql(c, query, **params):
    return c.execute(text(query), params)


def bind(c, uid):
    sql(c, "select set_config('dsa.user_id',:uid,true)", uid=str(uid))


def tenant(r: Request):
    raw = r.cookies.get(SESSION, "")
    require(TOKEN.fullmatch(raw), 401, "SESSION_REQUIRED")
    key = digest(raw)
    with r.app.state.identity.begin() as c:
        uid = sql(
            c, "select user_id from app_sessions where token_digest=:key", key=key
        ).scalar()
    require(uid, 401, "SESSION_REQUIRED")
    with r.app.state.engine.begin() as c:
        bind(c, uid)
        require(
            sql(
                c,
                "select id from users where id=current_user_id() and status='active' for update",
            ).scalar()
            == uid,
            401,
            "SESSION_REQUIRED",
        )
        row = sql(
            c,
            """update app_sessions set last_seen_at=now()
            where token_digest=:key and revoked_at is null and expires_at>clock_timestamp()
            and coalesce(last_seen_at,created_at)>clock_timestamp()-interval '24 hours'
            returning id,csrf_secret_digest""",
            key=key,
        ).first()
        require(
            row and hmac.compare_digest(row.csrf_secret_digest, sha(csrf(raw))),
            401,
            "SESSION_REQUIRED",
        )
        quota((uid, "all"), 120)
        if r.method != "GET":
            quota((uid, "write"), 20)
            require(
                hmac.compare_digest(
                    row.csrf_secret_digest, sha(r.headers.get("x-csrf-token", ""))
                ),
                403,
                "INVALID_CSRF",
            )
        r.state.uid, r.state.sid = uid, row.id
        yield c
