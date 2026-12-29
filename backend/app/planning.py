"""Current-day commands and read-only reporting over revision.v1."""

from collections import Counter
from datetime import date, timedelta
from statistics import median
from uuid import UUID, uuid4

from . import records, views
from . import retention as re
from .security import require, sql


def items(c, plan):
    return [
        dict(i)
        for i in sql(
            c,
            """select i.*,e.active_seconds,exists(select 1 from review_sessions s where s.plan_item_id=i.id and s.status='open' and s.started_at>now()-interval '24 hours') as locked
 from plan_items i left join review_events e on e.id=i.completed_event_id where i.plan_id=:id order by i.position""",
            id=plan["id"],
        ).mappings()
    ]


def used(tasks, status):
    return sum(i["estimated_seconds"] for i in tasks if i["status"] == status)


def represent(c, plan, rows):
    tasks = items(c, plan)
    pending = used(tasks, "pending")
    done = used(tasks, "completed")
    selected = {i["user_problem_id"] for i in tasks if i["status"] == "pending"}
    overflow = [x for x in rows if x["id"] not in selected]
    return dict(
        views.shape("PlanSummary", plan),
        completed_estimated_seconds=done,
        pending_estimated_seconds=pending,
        remaining_budget_seconds=max(0, plan["budget_seconds"] - done - pending),
        actual_completed_seconds=sum(i["active_seconds"] or 0 for i in tasks),
        overflow={
            "count": len(overflow),
            "estimated_seconds": sum(x["estimated_seconds"] for x in overflow),
        },
        unassessed_backlog_count=sum(x["initialization"] == "estimated" for x in rows),
        items=[
            dict(views.shape("PlanItem", i), problem_id=i["user_problem_id"])
            for i in tasks
        ],
    ), overflow


def allocate(rows, capacity, manual_initial, headroom):
    remaining = min(capacity, headroom)
    chosen = {}

    def take(band, limit, first=False):
        nonlocal remaining
        for x in rows:
            if min(limit, remaining) < 120:
                break
            if x["priority"][0] != band or x["id"] in chosen:
                continue
            mode = x["recommended_mode"]
            cost = x["times"][mode]
            if cost > min(limit, remaining):
                continue
            chosen[x["id"]] = x
            remaining -= cost
            limit -= cost
            if first:
                break

    take(0, remaining)
    n = len(chosen)
    take(2, max(0, capacity // 4 - manual_initial))
    if not manual_initial and len(chosen) == n:
        take(2, remaining, True)
    take(1, remaining)
    take(2, remaining)
    return chosen.values()


def new(x, carry=None):
    return {
        "id": uuid4(),
        "user_problem_id": x["id"],
        "scheduled_state_version": x["revision_state"]["version"],
        "due_at_snapshot": x["due_at"],
        "recommended_mode": x["recommended_mode"],
        "actual_mode": x["recommended_mode"],
        "estimated_seconds": x["estimated_seconds"],
        "status": "pending",
        "manual_override": False,
        "carried_from_id": carry,
        "reason": x["priority_reason"],
        "locked": False,
    }


def edit(tasks, changes, due):
    seen = set()
    for change in changes:
        action = change.get("action")
        if action == "add":
            pid = UUID(change["problem_id"])
            require(
                pid in due and not any(i["user_problem_id"] == pid for i in tasks),
                409,
                "INVALID_ADD",
            )
            task = new(due[pid])
            tasks.append(task)
        else:
            task = next((i for i in tasks if str(i["id"]) == change["item_id"]), None)
            require(
                task
                and not task["locked"]
                and task["status"]
                in (("skipped", "deferred") if action == "restore" else ("pending",)),
                409,
                "INVALID_ITEM",
            )
        pid = task["user_problem_id"]
        require(
            pid not in seen
            and pid in due
            and due[pid]["revision_state"]["version"]
            == task["scheduled_state_version"],
            409,
            "STALE_ITEM",
        )
        seen.add(pid)
        task.update(
            status={"skip": "skipped", "defer": "deferred"}.get(action, "pending"),
            manual_override=True,
            reason="MANUAL_OVERRIDE",
        )
        if "actual_mode" in change:
            task["actual_mode"] = change["actual_mode"]
            task["estimated_seconds"] = due[pid]["times"][task["actual_mode"]]
        if "estimated_seconds" in change:
            require(change["estimated_seconds"] <= 86400, 409, "INVALID_ESTIMATE")
            task["estimated_seconds"] = change["estimated_seconds"]
        if "position" in change:
            require(change["position"] < len(tasks), 409, "INVALID_POSITION")
            tasks.remove(task)
            tasks.insert(change["position"], task)


def generate(c, p, plan, tasks, due, budget):
    carry = {
        i.user_problem_id: i
        for i in sql(
            c,
            """select distinct on(i.user_problem_id) i.* from plan_items i join daily_plans d on d.id=i.plan_id where d.local_date<:day and i.status in ('pending','deferred','skipped') and not exists(select 1 from review_sessions s where s.plan_item_id=i.id and s.status='open' and s.started_at>now()-interval '24 hours') order by i.user_problem_id,d.local_date desc""",
            day=p["today"],
        )
        if i.user_problem_id in due
        and due[i.user_problem_id]["revision_state"]["version"]
        == i.scheduled_state_version
    }
    reusable = {}
    for i in tasks:
        if (
            not i["manual_override"]
            and not i["locked"]
            and (i["status"] == "pending" or i["reason"] == "AUTO_REALLOCATED")
        ):
            i.update(status="deferred", reason="AUTO_REALLOCATED")
            reusable[i["user_problem_id"]] = i
    protected = {i["user_problem_id"] for i in tasks} - reusable.keys()
    rows = [x for k, x in due.items() if k not in protected]

    def priority(x):
        rank, severity, _, *rest = x["priority"]
        return (rank, severity, -int(x["id"] in carry), *rest)

    rows.sort(key=priority)
    reserved = used(tasks, "pending")
    manual = sum(
        i["estimated_seconds"]
        for i in tasks
        if i["status"] == "pending"
        and due.get(i["user_problem_id"], {}).get("initialization") == "estimated"
    )
    actual = sql(
        c,
        "select coalesce(sum(active_seconds),0) from review_sessions where (ended_at at time zone :tz)::date=:day",
        tz=p["timezone"],
        day=p["today"],
    ).scalar_one()
    spent = sql(
        c,
        "select coalesce(sum((payload->>'seconds')::int),0) from learning_events where kind='finish' and (created_at at time zone :tz)::date=:day",
        tz=p["timezone"],
        day=p["today"],
    ).scalar_one()
    for x in allocate(
        rows,
        budget - reserved - used(tasks, "completed") - spent,
        manual,
        budget - reserved - actual - spent,
    ):
        pid = x["id"]
        if pid in reusable:
            i = reusable[pid]
            i.update(
                status="pending",
                actual_mode=x["recommended_mode"],
                recommended_mode=x["recommended_mode"],
                estimated_seconds=x["estimated_seconds"],
                reason=x["priority_reason"],
            )
        else:
            previous = carry.get(pid)
            tasks.append(new(x, previous.id if previous else None))
            if previous and previous.status == "pending":
                sql(
                    c,
                    "update plan_items set status='deferred',version=version+1 where id=:id",
                    id=previous.id,
                )
                sql(
                    c,
                    "update daily_plans set version=version+1 where id=:id",
                    id=previous.plan_id,
                )


def plans(c, r, op, b, p, rows):
    from .routes import match

    day = date.fromisoformat(
        r.path_params.get("date") or (b or {}).get("local_date") or str(p["today"])
    )
    plan = (
        sql(c, "select * from daily_plans where local_date=:day", day=day)
        .mappings()
        .first()
    )
    if r.method == "GET":
        require(plan, 404, "PLAN_NOT_GENERATED")
        result, overflow = represent(c, plan, rows)
        return re.paginate(r, overflow, p) if op == "list_plan_overflow" else result
    require(day == p["today"], 409, "NOT_TODAY")
    budget = b.get(
        "budget_seconds", plan["budget_seconds"] if plan else p["study_budget_seconds"]
    )
    if not plan and "budget_seconds" not in b:
        calendar = sql(
            c,
            "select payload from learning_events where kind='calendar' order by seq desc limit 1",
        ).scalar()
        if calendar:
            budget = calendar["minutes"][day.weekday()] * 60
            require(budget, 409, "REST_DAY_SET_EXPLICIT_BUDGET")
    if op == "create_plan":
        if plan:
            require(budget == plan["budget_seconds"], 409, "PLAN_EXISTS")
            return represent(c, plan, rows)[0]
        plan = (
            sql(
                c,
                "insert into daily_plans(user_id,local_date,timezone,budget_seconds,budget_overridden,policy_version) values(current_user_id(),:day,:tz,:budget,:override,'revision.v1') returning *",
                day=day,
                tz=p["timezone"],
                budget=budget,
                override="budget_seconds" in b,
            )
            .mappings()
            .one()
        )
        r.state.created = True
    else:
        require(plan, 404, "PLAN_NOT_GENERATED")
        match(r, plan)
        plan = (
            sql(
                c,
                "update daily_plans set version=version+1,budget_seconds=:budget,budget_overridden=budget_overridden or :override where id=:id returning *",
                id=plan["id"],
                budget=budget,
                override="budget_seconds" in b,
            )
            .mappings()
            .one()
        )
    tasks = items(c, plan)
    before = {i["id"]: i.copy() for i in tasks}
    due = {x["id"]: x for x in rows}
    if op == "update_plan":
        edit(tasks, b.get("item_changes", []), due)
    else:
        generate(c, p, plan, tasks, due, budget)
    require(
        used(tasks, "completed") + used(tasks, "pending") <= budget,
        409,
        "BUDGET_EXCEEDED",
    )
    for pos, i in enumerate(tasks):
        i["position"] = pos
        if before.get(i["id"]) == i:
            continue
        sql(
            c,
            """insert into plan_items as t(id,user_id,plan_id,user_problem_id,scheduled_state_version,due_at_snapshot,recommended_mode,actual_mode,estimated_seconds,position,status,manual_override,carried_from_id,reason)
 values(:id,current_user_id(),:plan,:user_problem_id,:scheduled_state_version,:due_at_snapshot,:recommended_mode,:actual_mode,:estimated_seconds,:position,:status,:manual_override,:carried_from_id,:reason)
 on conflict(id) do update set version=t.version+1,recommended_mode=:recommended_mode,actual_mode=:actual_mode,estimated_seconds=:estimated_seconds,position=:position,status=:status,manual_override=:manual_override,reason=:reason""",
            plan=plan["id"],
            **i,
        )
    from .mastery import capture_plan

    capture_plan(c)
    return represent(c, plan, rows)[0]


def facts(c):
    # Resolve metadata only for solved records. Attempted/unsolved need counts only.
    return (
        sql(
            c,
            """select status,verification,first_solved_at,platform,resolved from ("""
            + views.BASE_QUERY
            + """ and u.status='solved') solved
        union all select status,verification,first_solved_at,platform,'{}'::jsonb from user_problems where status<>'solved' and merged_into_id is null""",
        )
        .mappings()
        .all()
    )


def activity(c, p, start, end, library):
    days = {
        start + timedelta(days=i): {
            "recorded_solves": 0,
            "source_confirmed_solves": 0,
            "graded_reviews": 0,
            "skips": 0,
        }
        for i in range((end - start).days + 1)
    }
    unknown = 0
    for x in library:
        if x["status"] != "solved":
            continue
        if not x["first_solved_at"]:
            unknown += 1
            continue
        d = x["first_solved_at"].astimezone(p["zone"]).date()
        if d in days:
            days[d]["recorded_solves"] += 1
            days[d]["source_confirmed_solves"] += int(
                x["verification"] == "source_confirmed"
            )
    for day, status, n in sql(
        c,
        "select (ended_at at time zone :tz)::date,status,count(*) from review_sessions where status in ('graded','skipped') group by 1,2",
        tz=p["timezone"],
    ):
        if day in days:
            days[day]["skips" if status == "skipped" else "graded_reviews"] = n
    return {
        "from": start,
        "to": end,
        "timezone": p["timezone"],
        "unknown_solve_date_count": unknown,
        "coverage": records.coverage(
            "activity", "Recorded work only. Provider history may be incomplete."
        ),
        "buckets": [dict(date=d, **v) for d, v in days.items()],
    }


def counts(rows):
    eligible = [x for x in rows if x.eligible_due]
    n = len(eligible)
    success = sum(x.independent_recall is True for x in eligible)
    observed = sum(x.independent_recall is not None for x in eligible)
    times = [
        x.active_seconds
        for x in rows
        if x.status == "graded" and x.active_seconds is not None
    ]
    return {
        "eligible_graded_count": n,
        "independent_success_count": success,
        "independent_response_count": observed,
        "independent_recall_rate": success / n if n else None,
        "response_coverage": observed / n if n else None,
        "graded_count": sum(x.status == "graded" for x in rows),
        "skipped_count": sum(x.status == "skipped" for x in rows),
        "ungraded_count": sum(x.status not in ("graded", "skipped") for x in rows),
        "median_active_seconds": median(times) if times else None,
    }


def execute(c, r, op, b):
    p = re.context(c)
    today = p["today"]
    if op in ("get_activity", "get_recall_summary"):
        q = r.query_params
        start, end = [date.fromisoformat(q[k]) for k in ("from", "to")]
        require(0 <= (end - start).days < 90, 422, "INVALID_RANGE")
        if op == "get_activity":
            return activity(c, p, start, end, facts(c))
        rows = [
            x
            for x in sql(
                c,
                """select s.*,e.eligible_due,e.difficulty_band from review_sessions s left join review_events e on e.session_id=s.id where (coalesce(s.ended_at,s.started_at) at time zone :tz)::date between :start and :end""",
                tz=p["timezone"],
                start=start,
                end=end,
            )
            if q.get("mode", x.actual_mode) == x.actual_mode
        ]
        return dict(
            counts(rows),
            **{"from": start, "to": end},
            timezone=p["timezone"],
            mode_breakdown=[
                dict(mode=m, **counts([x for x in rows if x.actual_mode == m]))
                for m in re.BOUNDS
            ],
            difficulty_breakdown=[
                dict(
                    difficulty_band=d,
                    **counts([x for x in rows if x.difficulty_band == d]),
                )
                for d in ("easy", "medium", "hard", None)
            ],
        )
    rows = re.candidates(c, p)
    if op != "get_dashboard":
        return plans(c, r, op, b, p, rows)
    library = facts(c)
    solved = [x for x in library if x["status"] == "solved"]
    v = Counter(x["verification"] for x in solved)
    topics = Counter()
    confirmed = Counter()
    untagged = 0
    for x in solved:
        tags = set((x["resolved"].get("topics") or {}).get("value") or [])
        topics.update(tags)
        untagged += int(not tags)
        if x["verification"] == "source_confirmed":
            confirmed.update(tags)
    profiles = {
        x.platform: x
        for x in sql(
            c,
            "select * from linked_profiles where status='active' order by last_success_at nulls first",
        )
    }
    coverage = []
    for platform in sorted(records.PLATFORMS):
        profile = profiles.get(platform)
        coverage.append(
            dict(
                platform=platform,
                stored_solved_count=sum(x["platform"] == platform for x in solved),
                coverage=profile.coverage if profile else records.coverage(platform),
                **{
                    k: getattr(profile, k, None)
                    for k in ("last_success_at", "rating", "rating_observed_at")
                },
            )
        )
    plan = (
        sql(c, "select * from daily_plans where local_date=:day", day=today)
        .mappings()
        .first()
    )
    monday = today - timedelta(days=today.weekday())
    weekly = activity(c, p, monday, monday + timedelta(days=6), library)
    return {
        "solved": {
            "recorded": len(solved),
            "source_confirmed": v["source_confirmed"],
            "user_asserted": v["user_asserted"],
            "unknown_verification": v["unknown"],
            "conflicting": v["conflicting"],
        },
        "attempted_count": sum(x["status"] == "attempted" for x in library),
        "unsolved_count": sum(x["status"] == "unsolved" for x in library),
        "unknown_solve_date_count": weekly["unknown_solve_date_count"],
        "weekly_activity": weekly,
        "source_coverage": coverage,
        "topic_distribution": [
            {
                "topic": t,
                "recorded_solved_count": topics[t],
                "source_confirmed_count": confirmed[t],
            }
            for t in sorted(topics)
        ],
        "untagged_count": untagged,
        "revision": dict(
            re.backlog(rows, p),
            upcoming_count=sql(
                c,
                "select count(*) from revision_states where eligibility='active' and due_at>:t and due_at<=:end",
                t=p["instant"],
                end=p["instant"] + timedelta(days=7),
            ).scalar_one(),
        ),
        "today_plan_summary": views.shape("PlanSummary", represent(c, plan, rows)[0])
        if plan
        else None,
    }
