import base64
import hmac
import json

from .library import ROOT, one
from .records import FIELDS, SCHEMAS, coverage, fingerprint
from .security import encode, mac, require, sql


def shape(name, row):
    return {k: row[k] for k in SCHEMAS[name]["properties"] if k in row}


def page(c, r, query, params, order="id", desc=False, convert=dict):
    q = dict(r.query_params)
    cursor = q.pop("cursor", None)
    limit = int(q.pop("limit", 50))
    binding = fingerprint([str(r.state.uid), r.url.path, q])
    args = dict(params, take=limit + 1)
    condition = ""
    if cursor:
        try:
            data, sig = cursor.split(".")
            require(
                hmac.compare_digest(
                    sig, encode(mac("CSRF_KEY", "cursor:" + binding + data))
                ),
                400,
                "INVALID_CURSOR",
            )
            args["last"], args["tie"] = json.loads(
                base64.urlsafe_b64decode(data + "===")
            )
        except (ValueError, TypeError):
            require(False, 400, "INVALID_CURSOR")
        condition = "where (sort_key,id) " + ("<" if desc else ">") + " (:last,:tie)"
    direction = "desc" if desc else "asc"
    rows = (
        sql(
            c,
            f"""select * from (select src.*,({order}) as sort_key from ({query}) src) paged {condition}
 order by sort_key {direction},id {direction} limit :take""",
            **args,
        )
        .mappings()
        .all()
    )
    next_cursor = None
    if len(rows) > limit:
        rows = rows[:limit]
        data = encode(
            json.dumps([str(rows[-1]["sort_key"]), str(rows[-1]["id"])]).encode()
        )
        next_cursor = data + "." + encode(mac("CSRF_KEY", "cursor:" + binding + data))
    return {
        "items": [
            convert({k: v for k, v in x.items() if k != "sort_key"}) for x in rows
        ],
        "next_cursor": next_cursor,
    }


# Use live private observations plus public defaults. A null override intentionally hides a field.
BASE_QUERY = """select u.*,i.external_id,r.due_at,r.initialization,
 coalesce(cf.fields,'{}') || coalesce(m.fields,'{}') || u.overrides as resolved
 from user_problems u left join problem_identities i on i.id=u.problem_id
 left join revision_states r on r.user_problem_id=u.id and r.eligibility='active'
 left join lateral (select jsonb_object_agg(field,jsonb_build_object('origin','canonical','value',value,'observed_at',observed_at)) fields from canonical_fields where problem_id=u.problem_id and availability='observed') cf on true
 left join lateral (select jsonb_object_agg(k,jsonb_build_object('value',v->'value','origin',case when origin='source' then 'source' else 'manual' end,'observed_at',observed_at) order by observed_at,s.id) fields
 from source_records s cross join lateral jsonb_each(s.facts) f(k,v)
 where s.user_problem_id in (select id from user_problems where id=u.id or merged_into_id=u.id)
 and k in ('title','url','difficulty','topics','patterns') and v->>'availability'='available' and not s.facts ? 'correction') m on true
 where u.user_id=current_user_id() and u.merged_into_id is null"""


def summary(row):
    data = shape("ProblemSummary", row)
    for k in FIELDS:
        field = row["resolved"].get(k, {})
        value = field.get("value")
        data[k] = {
            "value": value,
            "availability": "available" if value is not None else "unknown",
            "origin": field.get("origin", "override" if field else "unknown"),
            "observed_at": field.get("observed_at"),
        }
    return data


def listing(c, r):
    q = r.query_params
    where = ["true"]
    params = {}
    for k, expr in {
        "platform": "platform",
        "status": "status",
        "verification": "verification",
        "difficulty_band": "resolved#>>'{difficulty,value,band}'",
        "topic": "resolved#>'{topics,value}' ?",
        "pattern": "resolved#>'{patterns,value}' ?",
    }.items():
        if k in q:
            where.append(expr + (" " if expr.endswith("?") else "=") + ":" + k)
            params[k] = q[k]
    if "due" in q:
        where.append("coalesce(due_at<=now(),false)=:due")
        params["due"] = q["due"] == "true"
    if q.get("q"):
        where.append(
            """strpos(lower(concat_ws(' ',platform,external_id,resolved#>>'{title,value}',resolved#>>'{topics,value}',resolved#>>'{patterns,value}')),lower(:term))>0"""
        )
        params["term"] = q["q"]
    sort = q.get("sort", "updated")
    order = {
        "updated": "updated_at",
        "title": "lower(coalesce(resolved#>>'{title,value}',external_id,provisional_label,''))",
        "due": "coalesce(due_at,'infinity'::timestamptz)::text",
    }[sort]
    return page(
        c,
        r,
        "select * from (" + BASE_QUERY + ") b where " + " and ".join(where),
        params,
        order,
        sort == "updated",
        summary,
    )


def detail(c, pid):
    row = one(c, BASE_QUERY + " and u.id=:pid", pid=pid)
    data = summary(row)
    rev = (
        sql(
            c,
            """select r.*,s.target_retention applied_target_retention,p.target_retention current_target_retention,null estimated_recall_probability
 from revision_states r join scheduler_configs s on s.id=r.config_id join preferences p on p.user_id=r.user_id where user_problem_id=:pid""",
            pid=pid,
        )
        .mappings()
        .first()
    )
    from .retention import revision

    conflicts = []
    for key, values, origins in sql(
        c,
        f"""select k,jsonb_agg(v->'value' order by observed_at),array_agg(origin order by observed_at)
 from source_records cross join lateral jsonb_each(facts) f(k,v) where user_problem_id in {ROOT}
 and k in ('status','title','difficulty','topics','patterns','url') and v->>'availability'='available'
 group by k having count(distinct v->'value')>1""",
        pid=pid,
    ):
        conflicts.append({"field": key, "values": values, "origins": origins})
    count, lo, hi = sql(
        c,
        "select count(*),min(submitted_at),max(submitted_at) from submissions where user_problem_id=:pid",
        pid=pid,
    ).one()
    cov = coverage(row["platform"], "Recorded observations only", "partial")
    cov.update(
        history_from=lo,
        history_to=hi,
        observed_at=sql(
            c,
            f"select max(observed_at) from source_records where user_problem_id in {ROOT}",
            pid=pid,
        ).scalar(),
    )
    cov["fields"].update({k: data[k]["availability"] for k in FIELDS})
    cov["fields"]["submissions"] = "partial" if count else "unknown"
    if row["external_id"]:
        cov["fields"]["identity"] = "available"
    if data["first_solved_at"]:
        cov["fields"]["solve_date"] = "partial"
    if count:
        present = one(
            c,
            """select bool_or(language is not null) as language,bool_or(verdict is not null) as verdict,
  bool_or(submitted_at is not null) as submitted_at,bool_or(source_code is not null) as source_code
  from submissions where user_problem_id=:pid""",
            pid=pid,
        )
        cov["fields"].update(
            {k: "partial" if v else "unavailable" for k, v in present.items()}
        )
    return dict(
        data,
        revision_state=revision(rev, sql(c, "select clock_timestamp()").scalar_one())
        if rev
        else None,
        coverage=cov,
        field_conflicts=conflicts,
        submission_count=count,
        approach_count=sql(
            c, "select count(*) from approaches where user_problem_id=:pid", pid=pid
        ).scalar(),
    )
