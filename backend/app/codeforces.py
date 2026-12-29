"""Public Codeforces v1 only. One global permit covers both approved methods."""

import itertools
import math
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from uuid import uuid4

import httpx

from .records import check, clean, external, loads
from .security import sql


class Failure(Exception):
    def __init__(self, code, delay=0):
        self.code, self.delay = code, delay


def acquire(engine):
    token = uuid4()
    with engine.begin() as c:
        row = sql(
            c,
            """update provider_rate_state set holder=:token,expires_at=clock_timestamp()+interval '65 seconds',
  next_permitted_at=clock_timestamp()+interval '2.2 seconds',version=version+1 where platform='codeforces'
  and greatest(next_permitted_at,blocked_until,expires_at)<=clock_timestamp() returning holder""",
            token=token,
        ).first()
        if not row:
            delay = sql(
                c,
                "select ceil(extract(epoch from greatest(next_permitted_at,blocked_until,case when holder is not null then now()+interval '3 seconds' end)-now())) from provider_rate_state",
            ).scalar_one()
            raise Failure("QUOTA_WAIT", max(1, int(delay)))
    return token


def release(engine, token, err):
    with engine.begin() as c:
        row = sql(
            c,
            """update provider_rate_state set holder=null,expires_at=null,version=version+1,
  next_permitted_at=greatest(next_permitted_at,clock_timestamp()+interval '2.2 seconds'),
  failures=case when :failed then failures+1 else 0 end,
  blocked_until=greatest(blocked_until,clock_timestamp()+interval '1 second'*
  greatest(:delay,case when :failed and failures>=4 then least(1800,60*power(2,least(5,failures-4))) else 0 end))
  where holder=:token and expires_at>clock_timestamp()""",
            token=token,
            failed=bool(
                err
                and err.code in ("PROVIDER_UNAVAILABLE", "PROVIDER_RESPONSE_INVALID")
            ),
            delay=err.delay if err else 0,
        )
        if not row.rowcount:
            raise Failure("QUOTA_WAIT", 5)


def retry_after(v):
    try:
        return max(60, int(v))
    except (ValueError, TypeError):
        try:
            return max(
                60, math.ceil(parsedate_to_datetime(v).timestamp() - time.time())
            )
        except (ValueError, TypeError, OverflowError):
            return 60


def fetch(method, params):
    check(method in ("user.info", "user.status"))
    deadline = time.monotonic() + 30
    with httpx.stream(
        "GET",
        "https://codeforces.com/api/" + method,
        params=params,
        timeout=httpx.Timeout(20, connect=5),
        trust_env=False,
        follow_redirects=False,
        headers={"Accept-Encoding": "identity"},
    ) as response:
        delay = retry_after(response.headers.get("retry-after"))
        if response.status_code == 429:
            raise Failure("PROVIDER_RATE_LIMITED", delay)
        if response.status_code >= 500:
            raise Failure(
                "PROVIDER_UNAVAILABLE",
                delay if "retry-after" in response.headers else 0,
            )
        if response.status_code in (401, 403):
            raise Failure("ACCESS_MODE_UNAVAILABLE")
        check(
            response.status_code in (200, 400)
            and response.headers.get("content-encoding", "identity") == "identity"
        )
        buf = bytearray()
        for part in response.iter_bytes(65536):
            check(time.monotonic() < deadline and len(buf) + len(part) <= 8388608)
            buf.extend(part)
        doc = loads(buf.decode())
        check(isinstance(doc, dict))
        if doc.get("status") == "FAILED":
            msg = str(doc.get("comment", "")).lower()
            if "limit" in msg:
                raise Failure("PROVIDER_RATE_LIMITED", delay)
            if "not found" in msg and "handle" in msg:
                raise Failure("PROFILE_NOT_FOUND")
            raise Failure("PROVIDER_UNAVAILABLE")
        check(
            response.status_code == 200
            and doc.get("status") == "OK"
            and isinstance(doc.get("result"), list)
        )
        return doc["result"]


VERDICTS = {
    "OK": "accepted",
    "TESTING": "pending",
    "SUBMITTED": "pending",
    "COMPILATION_ERROR": "compilation_error",
    "WRONG_ANSWER": "wrong_answer",
    "PARTIAL": "partial",
    "RUNTIME_ERROR": "runtime_error",
    "TIME_LIMIT_EXCEEDED": "time_limit",
    "MEMORY_LIMIT_EXCEEDED": "memory_limit",
    "IDLENESS_LIMIT_EXCEEDED": "idleness_limit",
    "FAILED": "failed",
    "REJECTED": "rejected",
    "SKIPPED": "failed",
    "CHALLENGED": "failed",
    "PRESENTATION_ERROR": "failed",
    "CRASHED": "failed",
    "SECURITY_VIOLATED": "failed",
    "INPUT_PREPARATION_CRASHED": "failed",
}


def normalize(item, handle):
    author = item["author"]
    members = author["members"]
    check(any(m["handle"].lower() == handle.lower() for m in members))
    pr = item["problem"]
    contest = pr.get("contestId")
    index = clean(pr["index"], 12).upper()
    x = (
        external("codeforces", f"{contest}:{index}")
        if type(contest) is int and contest > 0
        else None
    )
    raw = item.get("verdict")
    if raw is not None:
        clean(raw, 64)
    verdict = VERDICTS.get(raw)
    stamp = item["creationTimeSeconds"]
    check(type(stamp) is int and 0 < stamp <= time.time() + 60)
    at = datetime.fromtimestamp(stamp, UTC).isoformat()
    s = {
        "external_submission_id": str(item["id"]),
        "verdict": verdict,
        "submitted_at": at,
        "language": clean(item["programmingLanguage"], 100),
    }
    b = {
        "platform": "codeforces",
        "external_id": x,
        "title": clean(pr["name"], 512),
        "submission": s,
        "verdict_raw": raw,
        "status": "solved" if verdict == "accepted" else "attempted",
        "team": len(members) > 1 or "teamId" in author,
        "participation": clean(author["participantType"], 64),
        "account_ownership": "user_asserted",
    }
    if x:
        b["url"] = f"https://codeforces.com/problemset/problem/{contest}/{index}"
    else:
        b["client_row_id"] = "cf-provisional-" + str(item["id"])
    if "rating" in pr:
        check(type(pr["rating"]) is int and 0 < pr["rating"] < 100000)
        b["difficulty"] = {
            "source_scale": "codeforces_rating",
            "source_value": pr["rating"],
            "band": None,
        }
    if "tags" in pr:
        check(isinstance(pr["tags"], list) and len(pr["tags"]) <= 100)
        b["topics"] = [clean(tag, 100) for tag in pr["tags"]]
    return b


def request(engine, profile, cp):
    handle = profile.display_handle
    info = not cp.get("validated") and profile.metadata_due
    method = "user.info" if info else "user.status"
    params = (
        {"handles": handle}
        if info
        else {"handle": handle, "from": cp.get("offset", 1), "count": 500}
    )
    token = acquire(engine)
    err = None
    try:
        with engine.begin() as c:
            if not sql(
                c,
                "select 1 from provider_rate_state where holder=:token and expires_at>clock_timestamp()+interval '60 seconds'",
                token=token,
            ).scalar():
                raise Failure("QUOTA_WAIT", 3)
        result = fetch(method, params)
        if info:
            check(len(result) == 1)
            name = result[0]["handle"]
            if name.lower() != handle.lower():
                raise Failure("PROFILE_CHANGED")
            rating = result[0].get("rating")
            check(rating is None or type(rating) is int and abs(rating) < 100000)
            return {"handle": name, "rating": rating}
        check(len(result) <= 500)
        ids = [v["id"] for v in result]
        check(
            all(type(i) is int and i > 0 for i in ids)
            and ids == sorted(ids, reverse=True)
        )
        if cp.get("anchor") and int(cp["anchor"]) not in ids:
            raise Failure("HISTORY_GAP")
        rows = [normalize(v, handle) for v in result]
        check(
            all(
                a != b or rows[i] == rows[i + 1]
                for i, (a, b) in enumerate(itertools.pairwise(ids))
            )
        )
        return rows
    except Failure as exc:
        err = exc
        raise
    except httpx.HTTPError:
        err = Failure("PROVIDER_UNAVAILABLE")
        raise err from None
    except (
        KeyError,
        ValueError,
        TypeError,
        IndexError,
        OverflowError,
        AttributeError,
        RecursionError,
    ):
        err = Failure("PROVIDER_RESPONSE_INVALID")
        raise err from None
    finally:
        release(engine, token, err)
