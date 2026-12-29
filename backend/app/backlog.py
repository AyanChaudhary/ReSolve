"""Rank and allocate the daily Codeforces review workload."""

from collections import defaultdict
from statistics import median

from . import views
from .security import sql

CORE = {
    "binary search", "data structures", "dfs and similar", "dp", "dsu",
    "graphs", "greedy", "shortest paths", "trees", "two pointers",
    "strings", "sortings", "hashing", "divide and conquer",
}


def recommendable_rating(rating, minimum):
    # Unrated problems remain eligible because their difficulty is unknown.
    try:
        return rating is None or int(rating) >= minimum
    except (TypeError, ValueError):
        return True


def history(c):
    # Use only judged algorithm failures before the first successful submission.
    # Elapsed wall time can include long breaks between attempts.
    return sql(c, """
        with attempts as (
            select coalesce(u.merged_into_id, u.id) as pid, s.verdict, s.submitted_at,
                   min(s.submitted_at) filter (where s.verdict='accepted')
                   over (partition by coalesce(u.merged_into_id, u.id)) as first_ac
            from submissions s
            join user_problems u on u.id=s.user_problem_id
            join linked_profiles p on p.id=s.linked_profile_id
            where p.platform='codeforces' and p.status='active'
              and p.access_mode='public_api' and s.origin='source'
        ), solves as (
            select pid, max(submitted_at) as last_submitted_at,
                   max(submitted_at) filter (where verdict='accepted') as last_accepted_at,
                   count(*) filter (
                where submitted_at < first_ac and verdict in (
                    'wrong_answer','time_limit','memory_limit','runtime_error',
                    'idleness_limit','partial'
                )
            ) as misses
            from attempts where first_ac is not null group by pid
        )
        select pid, misses, last_submitted_at, last_accepted_at, resolved#>'{topics,value}' as tags,
               resolved#>'{difficulty,value,source_value}' as rating
        from solves join (""" + views.BASE_QUERY + """) b on b.id=solves.pid
    """).all()


def prioritize(rows, records, prefs):
    ratings = [r.rating for r in records if isinstance(r.rating, int)]
    baseline = median(ratings) if ratings else None
    by_id = {r.pid: r for r in records}
    counts = defaultdict(int)
    retries = defaultdict(int)
    for record in records:
        for tag in set(record.tags or []):
            counts[tag] += 1
            retries[tag] += int(record.misses > 0)

    def topic_points(tag):
        # Ten prior solves at 50% keep rare tags from dominating the ranking.
        retry_rate = (retries[tag] + 5) / (counts[tag] + 10)
        return 15 * (tag.lower() in CORE) + 20 * retry_rate

    struggle_weight = prefs["struggle_weight"]
    topic_weight = prefs["topic_weight"]
    difficulty_weight = prefs["difficulty_weight"]
    total = struggle_weight + topic_weight + difficulty_weight

    def rank(row):
        record = by_id.get(row["id"])
        if not record:
            return 0
        reasons = []
        tags = record.tags or []
        topic = max(tags, key=topic_points, default=None)
        importance = topic_points(topic) if topic else 10
        if topic:
            reasons.append(f"{topic} · retries on {retries[topic]} of {counts[topic]} solves")
        difficulty = 12.5
        if baseline is not None and isinstance(record.rating, int):
            difficulty = 25 * min(1, max(0, (record.rating - baseline + 400) / 800))
            reasons.append(f"Rating {record.rating} · your median {baseline:g}")
        struggle = 40 * min(1, record.misses / 5)
        reasons.append(f"{record.misses} failed before first acceptance")
        score = 100 * (
            struggle_weight * struggle / 40
            + topic_weight * importance / 35
            + difficulty_weight * difficulty / 25
        ) / total
        days = (prefs["today"] - row["due_at"].astimezone(prefs["zone"]).date()).days
        bonus = max(0, days) * 0.5
        reasons.append(f"Priority {score:.1f} + {bonus:g} for time waiting")
        row["backlog_reason"] = " · ".join(reasons)
        row["last_submitted_at"] = record.last_submitted_at
        row["priority_points"] = round(score + bonus, 1)
        return -(score + bonus)

    return sorted(rows, key=rank)


DEFAULT_DAILY_LIMIT = 8


def select(rows, records, prefs, reviewed, recent_ids, last_accepted, done_count,
           coverage_done=False, recent_done=False, last_category=None, last_active_category=None):
    """Reserve coverage and recent work, then fill from actual demand."""
    daily_limit = prefs.get("daily_review_limit", DEFAULT_DAILY_LIMIT)
    remaining = max(0, daily_limit - done_count)
    ranked = prioritize(rows, records, prefs)
    # Reviewed candidates arrive in the scheduler's urgency order.
    due = [row for row in rows if row["id"] in reviewed]
    fresh = sorted(
        (row for row in rows if row["id"] not in reviewed and row["id"] in recent_ids),
        key=lambda row: last_accepted[row["id"]],
        reverse=True,
    )
    older = [
        row for row in ranked
        if row["id"] not in reviewed and row["id"] not in recent_ids
    ]
    oldest = sorted(older, key=lambda row: (
        row["first_solved_at"] or row["due_at"], row["id"],
    ))

    picks = {}

    def take(options, slot, reason, limit=None):
        added = 0
        for row in options:
            if len(picks) >= remaining or (limit is not None and added >= limit):
                break
            if row["id"] in picks:
                continue
            selected = dict(row, priority_reason=reason)
            if slot is not None:
                selected["backlog_slot"] = slot
            picks[row["id"]] = selected
            added += 1

    # Small limits cannot reserve every category on the same day.
    # Rotate from the most recently handled category across study days.
    if daily_limit == 1:
        groups = [
            ("coverage", oldest, "oldest_unreviewed"),
            ("urgency", due, "most_urgent_review"),
            ("recent", fresh, "recent_solve"),
        ]
        names = [group[0] for group in groups]
        shift = (names.index(last_category) + 1) % len(groups) if last_category in names else 0
        for category, options, reason in groups[shift:] + groups[:shift]:
            take(options, None if category == "recent" else category, reason, limit=1)
    elif daily_limit == 2:
        if not coverage_done:
            take(oldest, "coverage", "oldest_unreviewed", limit=1)
        if last_active_category == "recent" or recent_done:
            take(due, "urgency", "most_urgent_review", limit=1)
        else:
            take(fresh, None, "recent_solve", limit=1)
    else:
        if not coverage_done:
            take(oldest, "coverage", "oldest_unreviewed", limit=1)
        if not recent_done:
            take(fresh, None, "recent_solve", limit=1)

    # Use every available slot. Overdue FSRS cards take priority over
    # additional first assessments, while spare capacity clears the backlog.
    take(due, "urgency", "most_urgent_review")
    take(fresh, None, "recent_solve")
    take(older, "priority", "weighted_priority")

    # Display recent work first, scheduled reviews next, and backlog last.
    display_order = {None: 0, "urgency": 1, "priority": 2, "coverage": 3}
    return sorted(picks.values(), key=lambda row: display_order[row.get("backlog_slot")])
