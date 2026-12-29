"""Shared v1 import and manual-entry validation. No network access."""

import csv
import io
import json
import math
import re
from datetime import UTC, date, datetime
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator, FormatChecker

from .security import sha

SPEC = json.loads(
    (Path(__file__).resolve().parents[2] / "api/openapi.json").read_text()
)
SCHEMAS = SPEC["components"]["schemas"]
PLATFORMS = ("codeforces", "leetcode", "codechef")
FIELDS = ("title", "url", "difficulty", "topics", "patterns")
SUB = {
    "submission_id": "external_submission_id",
    "submission_time": "submitted_at",
    "submission_verdict": "verdict",
    "language": "language",
    "source_code": "source_code",
}
APP = {
    (
        "approach_" + k
        if k in ("kind", "label", "language", "code", "explanation")
        else k
    ): k
    for k in SCHEMAS["ApproachInput"]["properties"]
}
COLUMNS = (
    set(SCHEMAS["ProblemCreate"]["properties"])
    | set(SUB)
    | set(APP)
    | {"schema_version", "client_row_id"}
)


def check(ok, code="ROW_INVALID"):
    if not ok:
        raise ValueError(code)


formats = FormatChecker()


@formats.checks("date-time", raises=(ValueError, OverflowError))
def datetime_format(v):
    return not isinstance(v, str) or bool(
        re.fullmatch(
            r"\d{4}-\d\d-\d\d[Tt]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)", v
        )
        and datetime.fromisoformat(v).tzinfo
    )


@lru_cache
def validator(name):
    schema = {"components": SPEC["components"], "$ref": "#/components/schemas/" + name}
    return Draft202012Validator(schema, format_checker=formats)


def validate(name, obj):
    check(validator(name).is_valid(obj), "INVALID_" + name.upper())


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), "DUPLICATE_KEY")
    return result


def bounded(v, d=0):
    check(d <= 16)
    if isinstance(v, str):
        check("\0" not in v and len(v.encode()) <= 524288)
    elif isinstance(v, dict):
        for k, x in v.items():
            bounded(k, d + 1)
            bounded(x, d + 1)
    elif isinstance(v, list):
        for x in v:
            bounded(x, d + 1)
    elif isinstance(v, float):
        check(math.isfinite(v))
    return v


def loads(s):
    return bounded(json.loads(s, object_pairs_hook=unique))


def fingerprint(v):
    return sha(
        json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False)
    ).hex()


def parse(data, fmt, platform):
    check(len(data) <= 10485760)
    s = data.decode("utf-8-sig")
    if fmt == "json":
        doc = loads(s)
        check(
            isinstance(doc, dict)
            and set(doc) == {"schema_version", "platform", "rows"}
            and type(doc["schema_version"]) is int
            and doc["schema_version"] == 1
            and doc["platform"] == platform
        )
        rows = doc["rows"]
    else:
        csv.field_size_limit(524288)
        reader = csv.reader(io.StringIO(s, newline=""), strict=True)
        header = next(reader, [])
        check(header and len(header) == len(set(header)) and set(header) <= COLUMNS)
        rows = []
        for cells in reader:
            check(len(rows) < 10000 and len(cells) <= len(header) + 1)
            row = {k: v for k, v in zip(header, cells) if v != ""}
            try:
                for k in ("topics", "patterns", "difficulty", "schema_version"):
                    if k in row:
                        row[k] = loads(row[k])
            except (ValueError, RecursionError):
                row = None
            rows.append(row if len(cells) == len(header) else None)
    check(isinstance(rows, list) and 0 < len(rows) <= 10000)
    return rows


def clean(v, n):
    check(isinstance(v, str) and v.strip() and len(v) <= n and v.isprintable())
    return v.strip()


def external(p, v):
    v = clean(v, 128)
    if p == "codeforces":
        check(re.fullmatch(r"[1-9][0-9]{0,11}:[A-Za-z0-9]{1,12}", v), "INVALID_ID")
        return v.upper()
    if p == "leetcode":
        check(re.fullmatch("[a-zA-Z0-9]+(-[a-zA-Z0-9]+)*", v), "INVALID_ID")
        return None if v.isdigit() else v.lower()
    check(re.fullmatch("[A-Za-z0-9_]+", v), "INVALID_ID")
    return v.upper()


def link(p, url):
    u = urlsplit(clean(url, 2048))
    check(
        u.scheme == "https"
        and u.netloc.lower() in (p + ".com", "www." + p + ".com")
        and not u.query
        and not u.fragment,
        "INVALID_URL",
    )
    path = u.path.rstrip("/")
    if p == "codeforces":
        m = re.fullmatch(
            r"/(?:problemset/problem/([0-9]+)/|(?:contest|gym)/([0-9]+)/problem/)([A-Za-z0-9]+)",
            path,
        )
        check(m, "INVALID_URL")
        return external(p, (m[1] or m[2]) + ":" + m[3])
    check(
        re.fullmatch(
            (r"(?:/[a-zA-Z0-9_]+)?" if p == "codechef" else "")
            + r"/problems/[a-zA-Z0-9_-]+",
            path,
        ),
        "INVALID_URL",
    )
    return external(p, path.split("/")[-1])


def instant(v, zone=None):
    if v is None:
        return None
    if zone and re.fullmatch(r"\d{4}-\d\d-\d\d", v):
        t = datetime.combine(date.fromisoformat(v), datetime.min.time(), ZoneInfo(zone))
    else:
        check(re.match(r"\d{4}-\d\d-\d\d[Tt]", v), "INVALID_TIME")
        t = datetime.fromisoformat(v)
    check(t.tzinfo and t <= datetime.now(UTC), "INVALID_TIME")
    return t.astimezone(UTC).isoformat()


def metadata(p, b):
    for k, v in b.items():
        if v is None:
            continue
        if k == "title":
            b[k] = clean(v, 512)
        if k == "url":
            link(p, v)
        if k in ("topics", "patterns"):
            check(len(v) <= 100)
            b[k] = list(dict.fromkeys(clean(t, 100) for t in v))
        if k == "difficulty":
            clean(v["source_scale"], 100)
            if v["source_scale"] == "leetcode_label":
                check(
                    p == "leetcode"
                    and v["source_value"] in ("easy", "medium", "hard")
                    and v["band"] in (None, v["source_value"])
                )
            if v["source_scale"] in ("codeforces_rating", "codechef_rating"):
                check(
                    v["source_scale"] == p + "_rating"
                    and type(v["source_value"]) is int
                    and v["source_value"] > 0
                )
            if isinstance(v["source_value"], str):
                clean(v["source_value"], 100)
            else:
                check(abs(v["source_value"]) < 1000000)
    return b


def approach(a):
    validate("ApproachInput" if "kind" in a and "label" in a else "ApproachPatch", a)
    for k, v in a.items():
        if v is None:
            continue
        if k in ("language", "label", "time_complexity", "space_complexity"):
            a[k] = clean(v, 100 if k == "language" else 256)
        else:
            check(len(v.encode()) <= (131072 if k == "code" else 32768))
    return a


def submission(s):
    validate("SubmissionInput", s)
    check(any(v for k, v in s.items() if k != "client_row_id"))
    for k in ("external_submission_id", "verdict", "language"):
        if s.get(k) is not None:
            s[k] = clean(s[k], 128 if k == "external_submission_id" else 100)
    if s.get("submitted_at"):
        s["submitted_at"] = instant(s["submitted_at"])
    check(len((s.get("source_code") or "").encode()) <= 131072)
    return s


def normalize(row, p, zone):
    check(isinstance(row, dict) and set(row) <= COLUMNS, "UNKNOWN_COLUMN")
    check(
        row.get("platform", p) == p
        and type(row.get("schema_version", 1)) is int
        and row.get("schema_version", 1) == 1,
        "INVALID_PLATFORM_OR_VERSION",
    )
    row = {k: v for k, v in bounded(row).items() if v is not None}
    b = {k: v for k, v in row.items() if k in SCHEMAS["ProblemCreate"]["properties"]}
    b["platform"] = p
    validate("ProblemCreate", b)
    metadata(p, b)
    id1 = external(p, b["external_id"]) if "external_id" in b else None
    id2 = link(p, b["url"]) if "url" in b else None
    check(not (id1 and id2 and id1 != id2), "IDENTITY_MISMATCH")
    b["external_id"] = id1 or id2
    check(b["external_id"] or b.get("title") or b.get("url"), "LABEL_REQUIRED")
    if "solved_at" in b:
        check(b["status"] == "solved", "SOLVE_STATUS_REQUIRED")
        if len(b["solved_at"]) == 10:
            b.update(local_date=b["solved_at"], timezone=zone)
        b["solved_at"] = instant(b["solved_at"], zone)
    if "client_row_id" in row:
        validate("SubmissionInput", {"client_row_id": row["client_row_id"]})
        b["client_row_id"] = row["client_row_id"]
    s = {v: row[k] for k, v in SUB.items() if k in row}
    if s:
        b["submission"] = submission(s)
    a = {v: row[k] for k, v in APP.items() if k in row}
    if a:
        check(
            any(
                str(v).strip()
                for k, v in a.items()
                if k not in ("label", "kind", "language")
            ),
            "EMPTY_APPROACH",
        )
        a.setdefault("label", "Imported approach")
        a.setdefault("kind", "original")
        b["approach"] = approach(a)
    return b


def coverage(p, reason="Not yet observed", scope="none", auto=False):
    return {
        "contract_version": p + ".v1",
        "fields": {
            k: (
                "unavailable"
                if auto and k in ("patterns", "source_code")
                else "unknown"
            )
            for k in (
                *FIELDS,
                "identity",
                "submissions",
                "verdict",
                "submitted_at",
                "language",
                "source_code",
                "rating",
                "solve_date",
            )
        },
        "history_scope": scope,
        "history_from": None,
        "history_to": None,
        "observed_at": None,
        "reason": reason,
    }


def row_error(exc):
    code = str(exc)
    if not re.fullmatch("[A-Z_]{3,50}", code):
        code = "ROW_INVALID"
    return {
        "code": code,
        "message": {
            "IDENTITY_MISMATCH": "Use a matching URL and problem ID.",
            "NEEDS_RECONCILIATION": "Check submission identity before importing.",
            "UNKNOWN_COLUMN": "Remove unsupported fields.",
            "INVALID_TIME": "Use a past date or an instant with an offset.",
        }.get(code, "Check the row fields and upload a corrected file."),
    }
