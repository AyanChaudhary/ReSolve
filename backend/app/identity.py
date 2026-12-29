import hmac
import os
import re
import time
from threading import Lock
from urllib.parse import urlencode
from uuid import uuid4

import httpx
import jwt
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse, Response

from .security import (
    BASE,
    SESSION,
    TOKEN,
    Denied,
    bind,
    cookie,
    csrf,
    digest,
    encode,
    mac,
    random_token,
    require,
    sha,
    sql,
    tenant,
)

router = APIRouter(prefix=BASE + "/auth")
transactions = {}
mutex = Lock()
keys = {}
refreshed = -1000.0
LOCAL_DEMO_ISSUER = "https://local-demo.invalid/"
LOCAL_DEMO_SUBJECT = "local-demo"


def local_demo_enabled():
    return (
        os.getenv("APP_ENV") == "local"
        and os.getenv("APP_ORIGIN") == "http://localhost:3000"
        and os.getenv("LOCAL_DEMO_LOGIN") == "true"
        and not os.getenv("AUTH0_ISSUER")
    )


def configure():
    origin = os.environ["APP_ORIGIN"]
    local = os.getenv("APP_ENV") == "local" and origin == "http://localhost:3000"
    if not local and not re.fullmatch(r"https://[a-z0-9.-]+(?::[0-9]+)?", origin):
        raise ValueError("Invalid application origin")
    secrets = {
        os.environ[k]
        for k in (
            "SESSION_DIGEST_KEY",
            "CSRF_KEY",
            "OIDC_TRANSACTION_KEY",
            "DELETION_LEDGER_HMAC_KEY",
        )
    }
    if len(secrets) != 4 or min(map(len, secrets)) < 32:
        raise ValueError("Independent keys required")
    if os.getenv("APP_ENV") != "local":
        gateway = os.environ["API_GATEWAY_SECRET"]
        if len(gateway) < 32 or gateway in secrets:
            raise ValueError("Independent gateway secret required")
    if os.getenv("APP_ENV") == "personal" and not os.getenv("PERSONAL_AUTH0_SUBJECT", "").startswith("auth0|"):
        raise ValueError("Verified personal identity required")
    issuer = os.getenv("AUTH0_ISSUER")
    if local and not issuer:
        return
    if not (
        re.fullmatch(r"https://[a-z0-9.-]+/", issuer or "")
        and os.getenv("AUTH0_CLIENT_ID")
        and os.getenv("AUTH0_CLIENT_SECRET")
        and os.getenv("AUTH0_CALLBACK_URL") == origin + BASE + "/auth/callback"
    ):
        raise ValueError("Invalid Auth0 configuration")


@router.get("/login")
def login(r: Request, return_to: str | None = None):
    require(
        not return_to
        or re.fullmatch(r"/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]*", return_to)
        and "//" not in return_to
        and not return_to.startswith("/api/"),
        400,
        "INVALID_RETURN",
    )
    issuer = os.getenv("AUTH0_ISSUER")
    if local_demo_enabled():
        return issue_session(
            r,
            LOCAL_DEMO_ISSUER,
            {
                "sub": LOCAL_DEMO_SUBJECT,
                "email": "learner@local-demo.invalid",
                "auth_time": int(time.time()),
            },
            return_to,
        )
    require(issuer, 503, "LOGIN_UNAVAILABLE")
    state, nonce, verifier, handle = [random_token() for _ in range(4)]
    now = time.monotonic()
    with mutex:
        while transactions and next(iter(transactions.values()))[0] <= now:
            transactions.pop(next(iter(transactions)))
        require(len(transactions) < 5000, 503, "LOGIN_BUSY")
        transactions[mac("OIDC_TRANSACTION_KEY", handle)] = (
            now + 600,
            state,
            nonce,
            verifier,
            return_to,
        )
    params = {
        "client_id": os.environ["AUTH0_CLIENT_ID"],
        "redirect_uri": os.environ["AUTH0_CALLBACK_URL"],
        "response_type": "code",
        "scope": "openid profile email",
        "state": state,
        "nonce": nonce,
        "code_challenge": encode(sha(verifier)),
        "code_challenge_method": "S256",
        "prompt": "login",
        "max_age": 0,
    }
    response = RedirectResponse(issuer + "authorize?" + urlencode(params), 302)
    cookie(response, "dsa_oidc", handle, 600)
    return response


def signing_key(issuer, kid):
    global keys, refreshed
    with mutex_keys:
        age = time.monotonic() - refreshed
        if age >= 600 or (kid not in keys and age >= 30):
            result = httpx.get(
                issuer + ".well-known/jwks.json", timeout=4, trust_env=False
            )
            result.raise_for_status()
            keys = {
                k["kid"]: jwt.PyJWK.from_dict(k, algorithm="RS256").key
                for k in result.json()["keys"]
                if k.get("kty") == "RSA"
                and k.get("use", "sig") == "sig"
                and k.get("alg", "RS256") == "RS256"
            }
            refreshed = time.monotonic()
        require(kid in keys, 400, "INVALID_IDENTITY")
        return keys[kid]


mutex_keys = Lock()


def exchange(code, nonce, verifier):
    issuer, client = os.environ["AUTH0_ISSUER"], os.environ["AUTH0_CLIENT_ID"]
    result = httpx.post(
        issuer + "oauth/token",
        data={
            "client_id": client,
            "client_secret": os.environ["AUTH0_CLIENT_SECRET"],
            "code": code,
            "code_verifier": verifier,
            "grant_type": "authorization_code",
            "redirect_uri": os.environ["AUTH0_CALLBACK_URL"],
        },
        timeout=5,
        trust_env=False,
    )
    if result.status_code == 400:
        raise Denied(400, "INVALID_CODE")
    result.raise_for_status()
    try:
        token = result.json()["id_token"]
        header = jwt.get_unverified_header(token)
        require(
            header["alg"] == "RS256" and isinstance(header["kid"], str),
            400,
            "INVALID_IDENTITY",
        )
        claims = jwt.decode(
            token,
            signing_key(issuer, header["kid"]),
            algorithms=["RS256"],
            issuer=issuer,
            audience=client,
            options={"require": ["exp", "iat", "sub", "auth_time", "nonce"]},
        )
        auth = claims["auth_time"]
        require(
            claims.get("azp", client) == client
            and (
                not isinstance(claims["aud"], list)
                or len(claims["aud"]) == 1
                or "azp" in claims
            )
            and claims["nonce"] == nonce
            and claims["sub"]
            and type(auth) is int
            and time.time() - 600 <= auth <= claims["iat"]
            and claims.get("email_verified") is True
            and isinstance(claims.get("email"), str)
            and claims["email"],
            400,
            "INVALID_IDENTITY",
        )
        return issuer, claims
    except (jwt.PyJWTError, ValueError, KeyError, TypeError):
        raise Denied(400, "INVALID_IDENTITY") from None


@router.get("/callback")
def callback(r: Request, code: str = "", state: str = "", error: str | None = None):
    with mutex:
        tx = transactions.pop(
            mac("OIDC_TRANSACTION_KEY", r.cookies.get("dsa_oidc", "")), None
        )
    require(
        tx
        and tx[0] > time.monotonic()
        and TOKEN.fullmatch(state)
        and hmac.compare_digest(tx[1], state)
        and code
        and not error,
        400,
        "INVALID_TRANSACTION",
    )
    issuer, claims = exchange(code, tx[2], tx[3])
    return issue_session(r, issuer, claims, tx[4])


def issue_session(r, issuer, claims, return_to):
    raw = random_token()
    with r.app.state.identity.begin() as c:
        sub = claims["sub"]
        if os.getenv("APP_ENV") == "personal":
            require(sub == os.environ["PERSONAL_AUTH0_SUBJECT"], 403, "ACCOUNT_UNAVAILABLE")
        sql(
            c,
            "select pg_advisory_xact_lock(hashtextextended(:key,0))",
            key=issuer + sub,
        )
        uid = sql(
            c,
            "select user_id from identities where issuer=:i and subject=:s",
            i=issuer,
            s=sub,
        ).scalar()
        # Revoke the browser's previous session even on account switch.
        previous = digest(r.cookies.get(SESSION, ""))
        prior_uid = sql(
            c, "select user_id from app_sessions where token_digest=:key", key=previous
        ).scalar()
        if prior_uid and prior_uid != uid:
            bind(c, prior_uid)
            sql(
                c,
                "update app_sessions set revoked_at=now() where token_digest=:key and revoked_at is null",
                key=previous,
            )
        new = uid is None
        uid = uid or uuid4()
        bind(c, uid)
        if new:
            sql(
                c,
                "insert into users(id,email) values(:id,:email)",
                id=uid,
                email=claims["email"],
            )
            sql(
                c,
                "insert into identities(user_id,issuer,subject) values(:id,:i,:s)",
                id=uid,
                i=issuer,
                s=sub,
            )
            sql(c, "insert into preferences(user_id) values(:id)", id=uid)
        else:
            require(
                sql(c, "select id from users where status='active' for update").scalar()
                == uid,
                400,
                "ACCOUNT_UNAVAILABLE",
            )
            sql(
                c,
                "update users set email=:email,version=version+1 where id=current_user_id() and email is distinct from :email",
                email=claims["email"],
            )
        sql(
            c,
            """update app_sessions set revoked_at=now() where user_id=:uid
            and token_digest=:key and revoked_at is null""",
            uid=uid,
            key=digest(r.cookies.get(SESSION, "")),
        )
        sql(
            c,
            """insert into app_sessions(user_id,token_digest,csrf_secret_digest,expires_at)
            values(:id,:key,:csrf,now()+interval '7 days')""",
            id=uid,
            key=digest(raw),
            csrf=sha(csrf(raw)),
        )
    destination = "/today" if issuer == LOCAL_DEMO_ISSUER else "/settings/profile"
    if new:
        destination = "/onboarding/preferences"
    response = RedirectResponse(return_to or destination, 303)
    cookie(response, SESSION, raw, 604800)
    stamp = str(claims["auth_time"])
    cookie(
        response,
        "dsa_recent",
        stamp + "." + encode(mac("OIDC_TRANSACTION_KEY", raw + stamp)),
        600,
    )
    return response


def fresh(r):
    stamp, _, signature = r.cookies.get("dsa_recent", "").partition(".")
    require(
        re.fullmatch("[0-9]{10}", stamp)
        and TOKEN.fullmatch(signature)
        and hmac.compare_digest(
            signature, encode(mac("OIDC_TRANSACTION_KEY", r.cookies[SESSION] + stamp))
        )
        and 0 <= time.time() - int(stamp) <= 600,
        403,
        "RECENT_AUTH_REQUIRED",
    )


def clear(response):
    for name in (SESSION, "dsa_recent", "dsa_oidc"):
        cookie(response, name, "", 0)
    response.headers["Clear-Site-Data"] = '"cache", "storage"'
    return response


session_db = Depends(tenant, scope="function")


@router.post("/logout")
def logout(r: Request, c=session_db):
    sql(c, "update app_sessions set revoked_at=now() where id=:id", id=r.state.sid)
    return clear(Response(status_code=204))


@router.post("/private")
def private_login(r: Request, body: dict):
    """Local-only personal account, unlocked with a random Mac-local key."""
    expected = os.getenv("LOCAL_KEY_DIGEST", "")
    token = body.get("key")
    require(local_demo_enabled() and len(expected) == 64, 404, "UNAVAILABLE")
    require(
        set(body) == {"key"}
        and isinstance(token, str)
        and re.fullmatch("[0-9a-f]{48}", token)
        and hmac.compare_digest(sha(token).hex(), expected),
        403,
        "INVALID_KEY",
    )
    return issue_session(
        r,
        LOCAL_DEMO_ISSUER,
        {
            "sub": "private-local",
            "email": "private@local-demo.invalid",
            "auth_time": int(time.time()),
        },
        "/today",
    )
