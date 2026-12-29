"""revision.v1. All mutations run under the authenticated learner transaction."""

import hmac
import json
import math
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from statistics import median
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi.encoders import jsonable_encoder
from fsrs import Card, Rating, Scheduler

from . import backlog as backlog_ranking
from . import eligibility, views
from .library import one
from .security import encode, mac, require, sql

BOUNDS = {"quick": (120, 180), "deep": (300, 600), "full": (900, 1800)}
PROMPT = {
    "quick": "Recall the approach, why it works and its complexity.",
    "deep": "Derive the algorithm and invariant. Check complexity and boundary cases.",
    "full": "Implement from scratch in your editor. Test edge cases and explain complexity.",
}


def scheduler(target):
    return Scheduler(
        desired_retention=float(target),
        learning_steps=(),
        relearning_steps=(timedelta(days=1),),
        maximum_interval=365,
        enable_fuzzing=False,
    )


def revision(row, now):
    state = views.shape("RevisionState", row)
    state["estimated_recall_probability"] = (
        scheduler(row["applied_target_retention"]).get_card_retrievability(
            Card.from_dict(row["card_state"]), now
        )
        if row["last_review_at"]
        else None
    )
    return state


def mode_for(row, grades, band):
    if not row["last_review_at"]:
        return "quick"
    if grades.count("again") >= 2 or grades == ["hard"] * 3:
        return "full"
    if (
        grades[:1] in (["again"], ["hard"])
        or row["card_state"]["state"] == 3
        or band == "hard"
        or row["due_at"] - row["last_review_at"] >= timedelta(days=30)
    ):
        return "deep"
    if len(grades) >= 2 and all(g in ("good", "easy") for g in grades[:2]):
        return "quick"
    return "deep" if band == "medium" else "quick"


def estimate(samples, pid, mode, band):
    low, high = BOUNDS[mode]
    times = samples[pid, mode][:5]
    if len(times) < 3:
        times = samples[band, mode][:20] if band else []
        if len(times) < 5:
            return high
    return max(low, min(high, 30 * math.ceil(median(times) / 30)))


def context(c):
    pref = one(c, "select *,clock_timestamp() as instant from preferences")
    pref["zone"] = ZoneInfo(pref["timezone"])
    pref["today"] = pref["instant"].astimezone(pref["zone"]).date()
    return pref


def candidates(c, p, pid=None, until=None):
    now = p["instant"]
    samples = defaultdict(list)
    grades = {}
    for e in sql(
        c,
        "select user_problem_id,actual_mode,difficulty_band,active_seconds,grade,resulting_state_version from review_events order by reviewed_at desc,id desc",
    ):
        grades[e.user_problem_id, e.resulting_state_version] = e.grade
        if e.active_seconds:
            for key in (e.user_problem_id, e.difficulty_band):
                samples[key, e.actual_mode].append(e.active_seconds)
    changes = {
        (x.user_problem_id, x.resulting_state_version): (
            UUID(x.details["origin"]),
            x.details["selected_version"],
        )
        for x in sql(c, "select * from schedule_changes where kind!='initialize'")
        if x.details.get("origin")
    }
    rows = []
    for r in sql(
        c,
        """select r.*,s.target_retention applied_target_retention,b.resolved,b.id,b.platform,b.external_id,b.status,b.verification,b.first_solved_at,b.solve_date_precision,b.updated_at problem_updated,b.version problem_version
 from revision_states r join scheduler_configs s on s.id=r.config_id join ("""
        + views.BASE_QUERY
        + """) b on b.id=r.user_problem_id where r.eligibility='active' and """
        + ("r.user_problem_id=:pid" if pid else "r.due_at<=:end"),
        pid=pid,
        end=until or now,
    ).mappings():
        key = (r["id"], r["version"])
        recent = []
        seen = set()
        while key not in seen and len(recent) < 3:
            seen.add(key)
            if key in grades:
                recent.append(grades[key])
                key = (key[0], key[1] - 1)
            elif key in changes:
                key = changes[key]
            else:
                break
        problem = views.summary(
            dict(r, updated_at=r["problem_updated"], version=r["problem_version"])
        )
        band = (problem["difficulty"]["value"] or {}).get("band")
        mode = mode_for(r, recent, band)
        times = {m: estimate(samples, r["id"], m, band) for m in BOUNDS}
        late = max(0, (now - r["due_at"]).total_seconds())
        initial = not r["last_review_at"]
        severity = (
            0
            if initial
            else late / max(86400, (r["due_at"] - r["last_review_at"]).total_seconds())
        )
        reason = (
            "initial_assessment"
            if initial
            else "relearning_due"
            if r["card_state"]["state"] == 3
            else "overdue_full_interval"
            if severity >= 1
            else "due_review"
        )
        rank = 2 if initial else int(reason == "due_review")
        problem.update(
            revision_state=revision(
                dict(r, current_target_retention=p["target_retention"]), now
            ),
            recommended_mode=mode,
            estimated_seconds=times[mode],
            priority_reason=reason,
            overdue_seconds=int(late),
        )
        rows.append(
            dict(
                problem,
                times=times,
                priority=(
                    rank,
                    -severity,
                    0,
                    r["due_at"],
                    (r["initial_solve_at"] or datetime.max.replace(tzinfo=UTC))
                    if initial
                    else now,
                    r["id"],
                ),
            )
        )
    return sorted(rows, key=lambda a: a["priority"])


def backlog(rows, p):
    return {
        "due_count": len(rows),
        "overdue_count": sum(
            x["due_at"].astimezone(p["zone"]).date() < p["today"] for x in rows
        ),
        "unassessed_due_count": sum(x["initialization"] == "estimated" for x in rows),
    }


def paginate(r, rows, p):
    q = dict(r.query_params)
    limit = int(q.pop("limit", 50))
    cursor = q.pop("cursor", None)

    def token(i):
        return (
            str(i)
            + "."
            + encode(
                mac(
                    "CSRF_KEY",
                    json.dumps([str(r.state.uid), r.url.path, q, i], sort_keys=True),
                )
            )
        )

    i = int(cursor.split(".")[0]) if cursor else 0
    require(
        not cursor or (i >= 0 and hmac.compare_digest(cursor, token(i))),
        400,
        "INVALID_CURSOR",
    )
    return {
        "items": [views.shape("DueProblem", x) for x in rows[i : i + limit]],
        "next_cursor": token(i + limit) if len(rows) > i + limit else None,
        "backlog": backlog(rows, p),
    }


def history(c, r):
    query = "select e.*,e.resulting_state->'completion'->'event' as payload from review_events e where true"
    params = {}
    if r.query_params.get("source") == "codeforces":
        query += " and e.resulting_state->'completion'->'event'->>'source'='codeforces'"
    for name, expr in [
        ("grade", "grade="),
        ("mode", "actual_mode="),
        ("from", "reviewed_at>="),
        ("to", "reviewed_at<"),
    ]:
        if name in r.query_params:
            v = r.query_params[name]
            if name in ("from", "to"):
                v = datetime.fromisoformat(v)
                require(v.tzinfo, 422, "INVALID_TIME")
            query += " and " + expr + ":q" + name
            params["q" + name] = v
    if "problem_id" in r.query_params:
        query += " and user_problem_id in (select id from user_problems where id=:pid or merged_into_id=:pid)"
        params["pid"] = UUID(r.query_params["problem_id"])
    return views.page(c, r, query, params, "reviewed_at", True, lambda x: x["payload"])


def session(c, s):
    row = one(c, "select * from user_problems where id=:pid", pid=s["user_problem_id"])
    data = views.summary(
        one(
            c,
            views.BASE_QUERY + " and u.id=:pid",
            pid=row["merged_into_id"] or row["id"],
        )
    )
    prompt = {k: data[k]["value"] for k in ("title", "difficulty", "url")}
    prompt.update(mode=s["actual_mode"], instructions=PROMPT[s["actual_mode"]])
    return dict(
        views.shape("ReviewSession", s),
        problem_id=s["user_problem_id"],
        prompt=prompt,
        result=sql(
            c,
            "select resulting_state->'completion' from review_events where session_id=:sid",
            sid=s["id"],
        ).scalar(),
    )


def reconcile(c, s, event, p):
    linked = None
    for item in sql(
        c,
        """update plan_items set status=case when id=:linked then :status else 'superseded' end,completed_event_id=case when id=:linked then cast(:eid as uuid) end,version=version+1 where user_problem_id=:pid and scheduled_state_version=:v and status='pending' and (id=:linked or :graded) returning id,plan_id,status""",
        linked=s["plan_item_id"],
        status="completed" if event else "skipped",
        eid=event,
        pid=s["user_problem_id"],
        v=s["base_state_version"],
        graded=bool(event),
    ):
        sql(c, "update daily_plans set version=version+1 where id=:id", id=item.plan_id)
        if item.id == s["plan_item_id"]:
            linked = item
    return linked


def complete(c, s, b, p, source=None):
    now = p["instant"]
    pid = s["user_problem_id"]
    sid = s["id"]
    grade = b["grade"]
    independent = b["independent_recall"]
    seconds = b.get("active_seconds")
    assisted = s["hint_used"] or s["notes_revealed"]
    require(
        not (
            (assisted and (independent or grade in ("good", "easy")))
            or (grade == "again" and independent)
            or (grade in ("good", "easy") and independent is False)
        ),
        422,
        "INVALID_RECALL",
    )
    old = one(
        c,
        "select * from revision_states where user_problem_id=:pid and eligibility='active' for update",
        pid=pid,
    )
    require(
        old["version"] == s["base_state_version"]
        and (not old["last_review_at"] or now >= old["last_review_at"]),
        409,
        "STALE_SESSION",
    )
    target = p["target_retention"]
    config = eligibility.config(c)
    card, log = scheduler(target).review_card(
        Card.from_dict(old["card_state"]),
        Rating[grade.title()],
        now,
        None if seconds is None else seconds * 1000,
    )
    eid = uuid4()
    item = reconcile(c, s, eid, p)
    new = one(
        c,
        """update revision_states set initialization='reviewed',last_review_at=:now,due_at=:due,version=version+1,config_id=:cfg,difficulty=:d,stability=:st,card_state=cast(:card as jsonb) where user_problem_id=:pid returning *""",
        pid=pid,
        now=now,
        due=card.due,
        cfg=config,
        d=card.difficulty,
        st=card.stability,
        card=json.dumps(card.to_dict()),
    )
    prompt = session(c, s)["prompt"]
    event = dict(
        views.shape("ReviewEvent", s),
        id=eid,
        session_id=sid,
        problem_id=pid,
        grade=grade,
        reviewed_at=now,
        active_seconds=seconds,
        independent_recall=independent,
        eligible_due=s["due_at_start"],
        difficulty_band=(prompt["difficulty"] or {}).get("band"),
        elapsed_since_review_seconds=int((now - old["last_review_at"]).total_seconds())
        if old["last_review_at"]
        else None,
        due_at_before=old["due_at"],
        resulting_due_at=card.due,
        prior_state_version=old["version"],
        resulting_state_version=new["version"],
        model={
            "engine": "fsrs",
            "engine_version": "6.3.4",
            "policy_version": "revision.v1",
            "target_retention": target,
        },
    )
    if source:
        event.update(source, problem_title=prompt["title"] or "Codeforces problem")
    result = {
        "event": event,
        "revision_state": revision(
            dict(new, applied_target_retention=target, current_target_retention=target),
            now,
        ),
        "session_status": "graded",
        "plan_item_id": item.id if item else None,
        "plan_item_status": item.status if item else None,
    }

    def dump(x):
        return json.dumps(jsonable_encoder(x))

    sql(
        c,
        """insert into review_events(id,user_id,user_problem_id,session_id,config_id,prior_config_id,reviewed_at,grade,recommended_mode,actual_mode,due_at_before,eligible_due,independent_recall,hint_used,notes_revealed,active_seconds,difficulty_band,elapsed_since_review_seconds,resulting_due_at,prior_state,resulting_state,base_state_version,resulting_state_version)
 values(:id,current_user_id(),:problem_id,:session_id,:cfg,:prior_cfg,:reviewed_at,:grade,:recommended_mode,:actual_mode,:due_at_before,:eligible_due,:independent_recall,:hint_used,:notes_revealed,:active_seconds,:difficulty_band,:elapsed_since_review_seconds,:resulting_due_at,cast(:prior as jsonb),cast(:result as jsonb),:prior_state_version,:resulting_state_version)""",
        **event,
        cfg=config,
        prior_cfg=old["config_id"],
        prior=dump(old),
        result=dump(dict(new, completion=result, review_log=log.to_dict())),
    )
    sql(
        c,
        "update due_work_occurrences set closed_at=:now,outcome='graded',completed_event_id=:eid where user_problem_id=:pid and closed_at is null",
        pid=pid,
        eid=eid,
        now=now,
    )
    sql(
        c,
        "insert into due_work_occurrences(user_id,user_problem_id,state_version,due_at,eligible_from_at) values(current_user_id(),:pid,:v,:due,:now)",
        pid=pid,
        v=new["version"],
        due=card.due,
        now=now,
    )
    sql(
        c,
        "update review_sessions set status='graded',ended_at=:now,version=version+1,independent_recall=:obs,active_seconds=:sec where id=:sid",
        sid=sid,
        now=now,
        obs=independent,
        sec=seconds,
    )
    sql(
        c,
        "update review_sessions set status='stale',ended_at=greatest(:now,started_at),version=version+1 where user_problem_id=:pid and status='open'",
        pid=pid,
        now=now,
    )
    sql(
        c,
        "update users set activated_at=:now,version=version+1 where activated_at is null",
        now=now,
    )
    return result


# A successful external re-solve can update an already reviewed FSRS card.
# Run after the sync has applied the entire new history (including failures).
def apply_codeforces_reviews(c, profile_id):
    p = context(c)
    accepted = sql(c, """
        select sub.external_submission_id, sub.submitted_at,
               coalesce(u.merged_into_id,u.id) as pid
        from submissions sub
        join user_problems u on u.id=sub.user_problem_id
        join revision_states r on r.user_problem_id=coalesce(u.merged_into_id,u.id)
        where sub.linked_profile_id=:profile and sub.origin='source'
          and sub.platform='codeforces' and sub.verdict='accepted'
          and sub.external_submission_id is not null
          and r.eligibility='active' and r.last_review_at is not null
          and sub.submitted_at>r.last_review_at and sub.submitted_at<=:now
          and not exists (
            select 1 from review_events e
            where e.resulting_state->'completion'->'event'->>'codeforces_submission_id'
                  = sub.external_submission_id
          )
        order by sub.submitted_at, cast(sub.external_submission_id as numeric)
    """, profile=profile_id, now=p["instant"]).all()

    for submission in accepted:
        old = one(c, """
            select r.*, occurrence.eligible_from_at
            from revision_states r join due_work_occurrences occurrence
              on occurrence.user_problem_id=r.user_problem_id
              and occurrence.state_version=r.version and occurrence.closed_at is null
            where r.user_problem_id=:pid and r.eligibility='active' for update of r
        """, pid=submission.pid)
        at = submission.submitted_at
        if at <= old["last_review_at"] or at < old["eligible_from_at"]:
            continue
        last_source = sql(c, """
            select resulting_state->'completion'->'event'->>'source'
            from review_events
            where user_problem_id=:pid and reviewed_at=:at
        """, pid=submission.pid, at=old["last_review_at"]).scalar()
        # Closely spaced acceptances are often retries of the same solution.
        if last_source == "codeforces" and at - old["last_review_at"] < timedelta(minutes=30):
            continue
        failures = sql(c, """
            select count(*) from submissions sub
            join user_problems u on u.id=sub.user_problem_id
            where coalesce(u.merged_into_id,u.id)=:pid and sub.linked_profile_id=:profile
              and sub.origin='source' and sub.submitted_at>:since
              and (sub.submitted_at<:at or (sub.submitted_at=:at
                   and cast(sub.external_submission_id as numeric)<cast(:submission as numeric)))
              and sub.verdict in ('wrong_answer','time_limit','memory_limit',
                                  'runtime_error','idleness_limit','partial')
        """, pid=submission.pid, profile=profile_id, since=old["last_review_at"], at=at, submission=submission.external_submission_id).scalar_one()
        s = one(c, """
            insert into review_sessions(user_id,user_problem_id,base_state_version,
                base_due_at,due_at_start,recommended_mode,actual_mode,started_at)
            values(current_user_id(),:pid,:version,:due,:eligible,'full','full',:at)
            returning *
        """, pid=submission.pid, version=old["version"], due=old["due_at"],
            eligible=old["due_at"] <= at, at=at)
        complete(c, s, {"grade": "hard" if failures else "good", "independent_recall": None},
                 dict(p, instant=at), source={
                     "source": "codeforces",
                     "codeforces_submission_id": submission.external_submission_id,
                     "failed_attempts": failures,
                 })


# Only include accepted submissions from currently linked public accounts.
SYNCED = """select coalesce(u.merged_into_id,u.id) from submissions sub
 join user_problems u on u.id=sub.user_problem_id
 join linked_profiles lp on lp.id=sub.linked_profile_id
 where lp.platform='codeforces' and lp.status='active' and lp.access_mode='public_api'
 and sub.origin='source' and sub.verdict='accepted'"""


def daily_reviews(c, p):
    today, zone = p["today"], p["zone"]
    start = datetime.combine(today, datetime.min.time(), zone)
    cutoff = start - timedelta(days=6)
    records = backlog_ranking.history(c)
    last_accepted = {r.pid: r.last_accepted_at for r in records}
    synced = set(last_accepted)
    minimum_rating = p["minimum_problem_rating"]
    eligible = {
        r.pid for r in records
        if backlog_ranking.recommendable_rating(r.rating, minimum_rating)
    }

    def is_recent(pid):
        stamp = last_accepted[pid]
        return stamp is not None and stamp >= cutoff

    reviewed = synced.intersection(sql(c, """
        select distinct coalesce(u.merged_into_id,u.id)
        from review_events e join user_problems u on u.id=e.user_problem_id
    """).scalars())
    coverage_done = False
    recent_done = False
    done = set()
    cooling = set()
    sessions = sql(c, """
        select coalesce(u.merged_into_id,u.id) as pid,
               s.status, s.ended_at, s.backlog_slot
        from review_sessions s join user_problems u on u.id=s.user_problem_id
        where s.due_at_start and s.status in ('graded','skipped')
          and s.ended_at>=:yesterday order by s.ended_at
    """, yesterday=start - timedelta(days=1))
    for session_row in sessions:
        pid = session_row.pid
        if pid not in eligible or pid in done:
            continue
        if session_row.ended_at < start:
            if session_row.status == "skipped":
                cooling.add(pid)
            continue
        done.add(pid)
        if session_row.backlog_slot == "coverage":
            coverage_done = True
        elif session_row.backlog_slot is None and is_recent(pid):
            recent_done = True

    rows = [
        row for row in candidates(c, p)
        if row["id"] in eligible and row["id"] not in done and row["id"] not in cooling
    ]
    daily_limit = p["daily_review_limit"]
    last_category = last_active_category = None
    if daily_limit <= 2 and eligible:
        # Selection labels survive queue refreshes and skipped days.
        prior = sql(c, """
            select case when s.backlog_slot in ('coverage','priority') then 'coverage'
                        when s.backlog_slot='urgency' then 'urgency'
                        when e.resulting_state->'completion'->'event'->>'source'='codeforces'
                            then 'urgency'
                        else 'recent' end as category
            from review_sessions s join user_problems u on u.id=s.user_problem_id
            left join review_events e on e.session_id=s.id
            where coalesce(u.merged_into_id,u.id)=any(:eligible)
              and s.due_at_start and s.status in ('graded','skipped')
              and s.ended_at is not null
            order by s.ended_at desc,s.id desc
        """, eligible=list(eligible)).scalars()
        for category in prior:
            if last_category is None:
                last_category = category
            if category != "coverage":
                last_active_category = category
                break
    selected = backlog_ranking.select(
        rows, records, p, reviewed,
        {pid for pid in eligible if is_recent(pid)},
        last_accepted, len(done),
        coverage_done=coverage_done, recent_done=recent_done,
        last_category=last_category, last_active_category=last_active_category,
    )
    return selected, {
        "reviewed_once": len(reviewed),
        "synced_total": len(synced),
        "eligible_reviewed": len(reviewed & eligible),
        "eligible_total": len(eligible),
        "minimum_problem_rating": minimum_rating,
        "daily_limit": daily_limit,
        "used_today": len(done),
    }


def execute(c, r, op, b):
    p = context(c)
    now = p["instant"]
    q = r.query_params
    if op == "list_review_history":
        return history(c, r)
    if op == "list_due_reviews":
        if q.get("daily") == "true":
            rows, stats = daily_reviews(c, p)
            return dict(paginate(r, rows, p), **stats)
        rows = [
            x
            for x in candidates(c, p)
            if q.get("type", "all") in ("all", x["initialization"])
            and q.get("platform", x["platform"]) == x["platform"]
        ]
        if q.get("sort") == "due":
            rows.sort(key=lambda x: (x["due_at"], x["id"]))
        return paginate(r, rows, p)
    if op == "get_upcoming":
        days = int(q.get("days", 7))
        require(1 <= days <= 90, 422, "INVALID_DAYS")
        buckets = {
            p["today"] + timedelta(days=i): {"count": 0, "estimated_seconds": 0}
            for i in range(days)
        }
        rows = candidates(c, p, until=now + timedelta(days=days + 1))
        for x in rows:
            day = x["due_at"].astimezone(p["zone"]).date()
            if day in buckets:
                buckets[day]["count"] += 1
                buckets[day]["estimated_seconds"] += x["estimated_seconds"]
        counts = backlog([x for x in rows if x["due_at"] <= now], p)
        counts.pop("due_count")
        return dict(
            timezone=p["timezone"],
            buckets=[dict(date=d, **v) for d, v in buckets.items()],
            **counts,
        )
    sql(
        c,
        "update review_sessions set status='abandoned',ended_at=:now,version=version+1 where status='open' and started_at<=:cut",
        now=now,
        cut=now - timedelta(days=1),
    )
    if op == "start_review":
        rows = candidates(c, p, pid=b["problem_id"])
        require(rows, 404, "NOT_FOUND")
        x = rows[0]
        v = x["revision_state"]["version"]
        mode = x["recommended_mode"]
        item = b.get("plan_item_id")
        if item:
            mode = one(
                c,
                """select actual_mode from plan_items i join daily_plans d on d.id=i.plan_id where i.id=:item and i.user_problem_id=:pid and scheduled_state_version=:v and status='pending' and local_date=:day""",
                item=item,
                pid=x["id"],
                v=v,
                day=p["today"],
            )["actual_mode"]
        s = one(
            c,
            """insert into review_sessions(user_id,user_problem_id,plan_item_id,base_state_version,base_due_at,due_at_start,recommended_mode,actual_mode,started_at,backlog_slot)
 values(current_user_id(),:pid,:item,:v,:due,:eligible,:rec,:mode,:now,:slot) returning *""",
            slot=b.get("backlog_slot"),
            pid=x["id"],
            item=item,
            v=v,
            due=x["due_at"],
            eligible=x["due_at"] <= now,
            rec=x["recommended_mode"],
            mode=b.get("mode", mode),
            now=now,
        )
        return session(c, s)
    sid = r.path_params["id"]
    s = one(c, "select * from review_sessions where id=:sid for update", sid=sid)
    if op == "get_review_session":
        return session(c, s)
    if s["status"] == "graded" and op == "complete_review":
        result = session(c, s)["result"]
        require(
            all(
                result["event"][k] == b.get(k)
                for k in ("grade", "independent_recall", "active_seconds")
            ),
            409,
            "ALREADY_GRADED",
        )
        return result
    if (
        s["status"] == "skipped"
        and op == "skip_review"
        and s["skip_reason"] == b.get("reason")
        and s["active_seconds"] == b.get("active_seconds")
    ):
        return session(c, s)
    if s["status"] == "abandoned":
        # Commit the timeout with the conflict instead of rolling it back.
        from .security import problem

        return problem(r, 409, "SESSION_EXPIRED")
    require(s["status"] == "open" and now >= s["started_at"], 409, "SESSION_CLOSED")
    if op == "record_assistance":
        notes = b["kind"] == "notes_reveal"
        sql(
            c,
            "insert into assistance_events(user_id,session_id,kind) values(current_user_id(),:sid,:kind)",
            sid=sid,
            kind=b["kind"],
        )
        flags = one(
            c,
            "update review_sessions set notes_revealed=notes_revealed or :notes,hint_used=hint_used or not :notes,version=version+1 where id=:sid returning hint_used,notes_revealed",
            notes=notes,
            sid=sid,
        )
        return dict(
            flags,
            kind=b["kind"],
            session_id=sid,
            approaches=[
                views.shape("Approach", a)
                for a in sql(
                    c,
                    "select * from approaches where user_problem_id=:pid order by id",
                    pid=s["user_problem_id"],
                ).mappings()
            ]
            if notes
            else None,
        )
    require(
        (b.get("active_seconds") or 0)
        <= math.ceil((now - s["started_at"]).total_seconds()) + 2,
        422,
        "INVALID_DURATION",
    )
    if op == "skip_review":
        reconcile(c, s, None, p)
        return session(
            c,
            one(
                c,
                "update review_sessions set status='skipped',ended_at=:now,active_seconds=:seconds,skip_reason=:reason,version=version+1 where id=:sid returning *",
                sid=sid,
                now=now,
                seconds=b.get("active_seconds"),
                reason=b.get("reason"),
            ),
        )
    return complete(c, s, b, p)
