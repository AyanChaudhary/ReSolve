"""Replay the owner's append-only assessment ledger alongside FSRS evidence."""

import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import median

from . import backlog, retention, views
from .challenges import BANK
from .security import require, sql

WEIGHTS = {"I": 0.30, "R": 0.25, "U": 0.25, "E": 0.10, "T": 0.10}


def project(rows):
    mass = Counter()
    points = Counter()
    sizes = Counter()
    seen = {}
    samples = []
    for row in sorted(rows, key=lambda r: -r["age"]):
        family, age = row["family"], row["age"]
        key = (family, "R" in row["values"])
        if key in seen and seen[key] - age < 1:
            continue
        seen[key] = age
        weighted = {}
        for k, x in row["values"].items():
            if x is None:
                continue
            w = row["q"] * 2 ** (-age / (90 if k == "R" else 120))
            if k == "T":
                w *= 0.7
            sizes[family, k] += w
            weighted[k] = w
        if weighted:
            samples.append((row, weighted))
    support = Counter()
    transfer = {}
    failed = float("inf")
    recent = False
    for row, weights in samples:
        f = row["family"]
        age = row["age"]
        values = row["values"]
        peak = 0
        for k, w in weights.items():
            w = w * 1.5 / max(1.5, sizes[f, k])
            peak = max(peak, w)
            points[k] += w * values[k]
            mass[k] += w
        support[f] += peak
        if "I" in weights and row["q"] >= 0.70:
            recent |= age <= 180
            if values["I"] < 1:
                failed = min(failed, age)
            elif (
                age <= 120
                and (values.get("U") or 0) >= 0.85
                and row["q"] >= 0.75
                and row.get("test")
            ):
                transfer[f] = age
    parts = {k: points[k] / mass[k] for k in WEIGHTS if mass[k] >= 0.25}
    coverage = sum(WEIGHTS[k] for k in parts)
    score = (
        100 * sum(WEIGHTS[k] * v for k, v in parts.items()) / coverage
        if coverage
        else None
    )
    b = sum(min(1.5, w) for w in support.values())
    d = sum(w >= 0.25 for w in support.values())
    confidence = 100 * (0.5 * min(1, b / 6) + 0.3 * min(1, d / 4) + 0.2 * coverage)
    gaps = [
        label
        for ok, label in [
            (b >= 2, "More recent evidence"),
            (d >= 3, "Three distinct families"),
            (coverage >= 0.55, "55% component coverage"),
            ("R" in parts, "A recall review"),
            (recent and "I" in parts, "A recent independent attempt"),
        ]
        if not ok
    ]
    level = "Not yet assessed"
    if not gaps:
        level = (
            "Beginner"
            if score < 40
            else "Developing"
            if score < 60
            else "Proficient"
            if score < 80
            else "Advanced"
        )
        if (
            score >= 90
            and confidence >= 75
            and parts.get("U", 0) >= 0.85
            and parts["I"] >= 0.8
            and d >= 4
            and b >= 4
            and len(transfer) >= 2
            and failed > min(transfer.values())
        ):
            level = "Mastered"
    return {
        "level": level,
        "score": None if gaps else round(score, 1),
        "estimate": round(score, 1) if score is not None else None,
        "confidence": round(confidence, 1),
        "coverage": round(100 * coverage),
        "families": d,
        "transfer": len(transfer),
        "gaps": gaps,
        "components": {k: round(v * 100, 1) for k, v in parts.items()},
    }


def duration(skill, idx):
    # Curated task estimates in seconds, independent of provider rating scales.
    return (
        60
        * {
            "Arrays": [20, 25, 30, 20],
            "Hashing": [25, 30, 20, 20],
            "Two pointers": [25, 25, 20, 25],
            "Sliding window": [30, 25, 20, 25],
            "Binary search": [20, 30, 25, 30],
            "Linked lists": [20, 35, 30, 25],
            "Stacks": [20, 30, 20, 25],
            "Trees": [30, 25, 30, 20],
            "Graphs": [35, 30, 25, 30],
            "Dynamic programming": [25, 25, 30, 40],
            "Greedy": [25, 25, 20, 30],
            "Heaps": [25, 25, 30, 35],
        }[skill][idx]
    )


def attempt(data, prior, reference=1500):
    if not data["novel"]:
        return {}
    c, a, v = data["correct"], data["reason"], data["adapt"]
    i = 1 if c == a == 1 else 0.6 if a == 1 and c == 0.5 else 0.25 if a else 0
    result = {"I": i}
    if prior:
        result["U"] = 0.5 * c + 0.3 * a + 0.2 * v
    if i == 1:
        if "time_cost" in data and "space_cost" in data:
            result["E"] = 0.7 * data["time_cost"] + 0.3 * data["space_cost"]
        if data.get("seconds") and data.get("tracked"):
            result["T"] = max(0, min(1, (2 - data["seconds"] / reference) / 1.25))
    return result


def state(c, automatic=False):
    p = retention.context(c)
    today = p["today"]
    instant = p["instant"]

    def day(t):
        return t.astimezone(p["zone"]).date()

    def age(t):
        return max(0, (instant - t).total_seconds() / 86400)

    nodes = {
        x.slug: dict(x._mapping)
        for x in sql(c, "select * from concept_nodes order by slug")
    }
    events = list(sql(c, "select * from learning_events order by seq"))
    mapped = {}
    history = []
    entries = {}
    active = goal = schedule = None
    exposed = set()
    dismissed = set()
    evidence = defaultdict(list)
    withdrawn = {e.payload["id"] for e in events if e.kind == "withdraw"}
    weeks = defaultdict(Counter)
    spent = 0
    calendar = []
    carry = []
    unknown_dates = 0
    practiced = set()
    versions = []
    start_reasons = []
    metrics = None
    if p["beta_metrics_enabled"]:
        created = sql(c, "select created_at from users").scalar_one()
        metrics = {
            "activated": False,
            "retained": False if age(created) >= 28 else None,
            "eligible": 0,
            "recalled": 0,
            "responded": 0,
            "hints": 0,
            "median": None,
            "syncs": 0,
            "successful": 0,
        }
        successful_times = []
        for job in sql(
            c,
            "select status,created_at from jobs where kind='sync' and status in ('succeeded','failed')",
        ):
            if age(job.created_at) <= 28:
                metrics["syncs"] += 1
                metrics["successful"] += int(job.status == "succeeded")

    def week(t):
        return weeks[day(t) - timedelta(days=day(t).weekday())]

    for e in events:
        b = e.payload
        uid = str(e.id)
        if e.kind == "schedule" and "version" in b:
            versions.append(
                {
                    k: b[k]
                    for k in (
                        "date",
                        "version",
                        "budget",
                        "skills",
                        "automatic",
                        "reserved",
                    )
                }
            )
        if e.kind == "calendar":
            calendar = b["minutes"]
        if e.kind == "schedule" and b["date"] == str(today - timedelta(days=1)):
            carry = list(b["skills"])
        if e.kind == "map":
            mapped[b["problem"]] = b["skill"]
        if e.kind == "goal":
            goal = b
        if e.kind == "mistake":
            entries[uid] = dict(b, id=uid, date=day(e.created_at), resolved=False)
        if e.kind == "resolve":
            entries[b["id"]]["resolved"] = True
        if e.kind == "dismiss" and age(e.created_at) < 7:
            dismissed.add(b["skill"])
        if e.kind == "schedule" and b["date"] == str(today) and not b.get("snapshot"):
            schedule = None if b.get("automatic") else list(b["skills"])
        if e.kind == "start":
            skill = b["skill"]
            idx = b["index"]
            name, prompt, _ = BANK[skill][idx]
            start_reasons = b.get("why", [])
            exposed.add((skill, idx))
            active = {
                "id": uid,
                "skill": skill,
                "index": idx,
                "title": name,
                "prompt": prompt,
                "duration": duration(skill, idx),
                "started": e.created_at,
                "helped": False,
            }
        if e.kind == "help":
            if "values" in b:
                active["checkpoint"] = b["values"]
            active.update(helped=True, hint=BANK[active["skill"]][active["index"]][2])
        if e.kind in ("skip", "finish", "practice"):
            item = {
                "id": uid,
                "date": day(e.created_at),
                "kind": e.kind,
                "skill": b["skill"],
                "values": b.get("values", {}),
                "withdrawn": uid in withdrawn,
                "seconds": b.get("seconds", 0),
                "note": b.get("note", ""),
            }
            if e.kind != "practice":
                item.update(
                    title=active["title"],
                    why=start_reasons,
                    answer=BANK[active["skill"]][active["index"]][2],
                    assisted=b.get("assisted", active["helped"]),
                )
                active = None
            else:
                item.update(title=b["title"])
            history.append(item)
            if b["skill"] in carry:
                carry.remove(b["skill"])
            if e.kind == "practice" and age(e.created_at) < 7:
                practiced.add(b["problem"])
            if item["date"] == today:
                spent += item["seconds"]
                if schedule and b["skill"] in schedule:
                    schedule.remove(b["skill"])
            if uid in withdrawn or e.kind == "skip":
                continue
            week(e.created_at)["attempts"] += 1
            week(e.created_at)["seconds"] += item["seconds"]
            vs = item["values"]
            if "U" in vs:
                week(e.created_at)["novel"] += 1
                week(e.created_at)["passed"] += int(vs["U"] >= 0.85 and vs["I"] == 1)
            evidence[b["skill"]].append(
                {
                    "age": age(e.created_at),
                    "family": b["family"],
                    "values": vs,
                    "q": b["q"],
                    "test": e.kind == "finish",
                }
            )
    library = {}
    aliases = {
        "array": "Arrays",
        "hash table": "Hashing",
        "hash map": "Hashing",
        "stack": "Stacks",
        "graph": "Graphs",
        "tree": "Trees",
        "binary tree": "Trees",
        "linked list": "Linked lists",
        "dp": "Dynamic programming",
        "heap": "Heaps",
        "bfs": "Graphs",
        "two-pointers": "Two pointers",
        **{s.lower(): s for s in nodes},
    }
    synced = {str(pid) for pid in sql(c, retention.SYNCED).scalars()}
    exposure = Counter()
    forecast = Counter()
    # Project only the fields used here. Keep the library owner's merge and
    # precedence semantics without materializing every source DTO or code field.
    query = (
        """select id::text,platform,status,verification,first_solved_at,due_at,
         coalesce(resolved#>>'{title,value}',external_id,provisional_label,'Untitled') title,
         resolved#>>'{difficulty,value,source_value}' rating,
         resolved#>'{patterns,value}' patterns,resolved#>'{topics,value}' topics,
         coalesce(resolved#>>'{difficulty,value,band}','unrated') difficulty
         from ("""
        + views.BASE_QUERY
        + """) roots order by updated_at desc,id"""
    )
    for row in sql(c, query):
        pid = row.id
        tags = (row.patterns or []) + (row.topics or [])
        skill = mapped.get(
            pid, next((aliases[t.lower()] for t in tags if t.lower() in aliases), None)
        )
        library[pid] = {
            "id": pid,
            "title": row.title,
            "synced": row.id in synced,
            "tags": tags,
            "solved_at": row.first_solved_at.isoformat() if row.first_solved_at else None,
            "due_at": row.due_at.isoformat() if row.due_at else None,
            "rating": row.rating,
            "recommendable": row.platform != "codeforces"
            or backlog.recommendable_rating(row.rating, p["minimum_problem_rating"]),
            "skill": skill,
            "status": row.status,
            "platform": row.platform,
            "confirmed": pid in mapped,
            "difficulty": row.difficulty,
        }
        if skill and row.status != "unsolved":
            exposure[skill] += 1
        if row.status == "solved":
            if row.first_solved_at:
                w = week(row.first_solved_at)
                w["solves"] += 1
                w["confirmed"] += int(row.verification == "source_confirmed")
            else:
                unknown_dates += 1
        if row.due_at:
            forecast[max(today, day(row.due_at))] += 1
    for t in sql(
        c, "select ended_at from review_sessions where status='skipped'"
    ).scalars():
        if t:
            week(t)["skips"] += 1
    for r in sql(
        c,
        "select user_problem_id,reviewed_at,grade,eligible_due,independent_recall,hint_used,notes_revealed,active_seconds,actual_mode from review_events order by reviewed_at,id",
    ):
        if metrics:
            since = (r.reviewed_at - created).total_seconds() / 86400
            if 0 <= since < 1:
                metrics["activated"] = True
            if 21 <= since < 28 and metrics["retained"] is not None:
                metrics["retained"] = True
            if r.eligible_due and age(r.reviewed_at) <= 28:
                metrics["eligible"] += 1
                metrics["responded"] += int(r.independent_recall is not None)
                metrics["recalled"] += int(r.independent_recall is True)
                metrics["hints"] += int(r.hint_used or r.notes_revealed)
                if r.independent_recall and r.active_seconds:
                    successful_times.append(r.active_seconds)
        w = week(r.reviewed_at)
        w["reviews"] += 1
        w["seconds"] += r.active_seconds or 0
        w["due"] += int(r.eligible_due)
        w["recalled"] += int(r.eligible_due and r.independent_recall is True)
        skill = library.get(str(r.user_problem_id), {}).get("skill")
        if not skill:
            continue
        value = {
            "again": 0,
            "hard": 0.5 if r.independent_recall else 0.25,
            "good": 0.85,
            "easy": 1,
        }[r.grade]
        q = {"quick": 0.60, "deep": 0.75, "full": 0.8}[r.actual_mode] * (
            0.7 if r.independent_recall is None else 1
        )
        evidence[skill].append(
            {
                "age": age(r.reviewed_at),
                "family": str(r.user_problem_id),
                "values": {"R": value},
                "q": q * (1 if str(r.user_problem_id) in mapped else 0.8),
            }
        )
    if metrics and successful_times:
        metrics["median"] = median(successful_times)
    if goal:
        goal["days"] = (date.fromisoformat(goal["deadline"]) - today).days
    plan = (
        sql(c, "select * from daily_plans where local_date=:day", day=today)
        .mappings()
        .first()
    )
    budget = plan["budget_seconds"] if plan else p["study_budget_seconds"]
    if not plan and calendar:
        budget = calendar[today.weekday()] * 60
    reserved = sql(
        c,
        "select coalesce(sum(estimated_seconds) filter(where status='pending'),0) pending, coalesce(sum(estimated_seconds) filter(where status='completed'),0) done from plan_items where plan_id=:pid",
        pid=plan["id"] if plan else None,
    ).one()
    actual = sql(
        c,
        "select coalesce(sum(active_seconds),0) from review_sessions where (ended_at at time zone :tz)::date=:day",
        tz=p["timezone"],
        day=today,
    ).scalar()
    free = max(0, budget - reserved.pending - max(actual, reserved.done) - spent)
    mistakes = Counter(e["skill"] for e in entries.values() if not e["resolved"])
    for skill, node in nodes.items():
        rows = evidence[skill]
        node.update(
            project(rows),
            exposure=exposure[skill],
            remaining=sum((skill, i) not in exposed for i in range(len(BANK[skill]))),
        )
        node["duration"] = (
            duration(skill, len(BANK[skill]) - node["remaining"])
            if node["remaining"]
            else 0
        )
        old = project([dict(r, age=r["age"] - 7) for r in rows if r["age"] >= 7])
        node["previous"] = old["score"]
        target = goal and goal["days"] >= 0 and skill in goal["skills"]
        uncertainty = 1 - node["confidence"] / 100
        weak = (100 - node["score"]) / 100 if node["score"] is not None else 0
        need = 1 if not rows else min(1, min(r["age"] for r in rows) / 14)
        prerequisite = node["prerequisite"]
        blocked = prerequisite and not (
            exposure[prerequisite]
            or evidence[prerequisite]
            or exposure[skill]
            or evidence[skill]
        )
        node["priority"] = round(
            (
                0.35 * weak
                + 0.25 * uncertainty
                + 0.15 * need
                + 0.15 * (skill in carry)
                + 0.1 * min(2, mistakes[skill])
                + 0.1 * bool(exposure[skill])
                + (0.3 + 7 / (14 + goal["days"]) if target else 0)
                - 0.2 * bool(blocked)
            )
            / max(1, node["duration"] / 60),
            6,
        )
        node["why"] = [
            label
            for ok, label in [
                (target, "Interview focus"),
                (skill in carry, "Unfinished yesterday"),
                (mistakes[skill], "Open mistake"),
                (weak > 0.4, "Strengthen a weak area"),
                (node["score"] is None, "Collect diagnostic evidence"),
                (exposure[skill], "Build on your library"),
                (need == 1, "Fresh assessment due"),
                (blocked, "Consider " + str(prerequisite) + " first"),
            ]
            if ok
        ] or ["Check transfer"]
    ranked = sorted(
        (s for s in nodes if s not in dismissed and nodes[s]["remaining"]),
        key=lambda s: (-nodes[s]["priority"], s),
    )
    # Interleave across skill domains and reserve each activity exactly once.
    chosen = []
    left = free
    if automatic:
        schedule = None
    candidates = list(ranked if schedule is None else schedule)
    suggestions = []
    for s in ranked + [s for s in nodes if s not in ranked and s not in dismissed]:
        candidates_for_skill = [
            v
            for v in library.values()
            if v["skill"] == s and v["status"] != "solved"
            and v["id"] not in practiced and v["recommendable"]
        ]
        target = (
            "easy"
            if (nodes[s]["score"] or 0) < 40
            else "hard"
            if nodes[s]["score"] >= 80
            else "medium"
        )
        if candidates_for_skill:
            best = min(
                candidates_for_skill,
                key=lambda v: (
                    v["difficulty"] != target,
                    v["status"] != "unsolved",
                    v["id"],
                ),
            )
            suggestions.append(best["id"])
    if schedule is None:
        first = []
        domains = set()
        for s in candidates:
            if nodes[s]["domain"] not in domains:
                first.append(s)
                domains.add(nodes[s]["domain"])
        candidates = first + [s for s in candidates if s not in first]
    for skill in candidates:
        if (
            nodes[skill]["remaining"]
            and nodes[skill]["duration"] <= left
            and plan
            and not any(
                h["skill"] == skill and h["date"] == today and h["kind"] == "finish"
                for h in history
            )
        ):
            left -= nodes[skill]["duration"]
            chosen.append(skill)
    domains = []
    for domain in sorted({n["domain"] for n in nodes.values()}):
        leaves = [n for n in nodes.values() if n["domain"] == domain]
        assessed = [n["score"] for n in leaves if n["score"] is not None]
        domains.append(
            {
                "name": domain,
                "assessed": len(assessed),
                "total": len(leaves),
                "score": round(sum(assessed) / len(assessed), 1)
                if len(assessed) == len(leaves)
                else None,
            }
        )
    monday = today - timedelta(days=today.weekday())
    return {
        "version": events[-1].seq + 1 if events else 1,
        "today": today,
        "suggestions": suggestions,
        "unknownDates": unknown_dates,
        "versions": versions[::-1][:20],
        "domains": domains,
        "metrics": metrics,
        "calendar": calendar or [p["study_budget_seconds"] // 60] * 7,
        "skills": list(nodes.values()),
        "library": list(library.values()),
        "active": active,
        "goal": goal,
        "mistakes": list(reversed(entries.values())),
        "history": history[::-1],
        "ranked": ranked,
        "plan": {
            "generated": bool(plan),
            "budget": budget,
            "free": free,
            "skills": chosen,
            "spent": spent,
            "left": left,
            "carry": carry,
            "manual": schedule is not None,
        },
        "forecast": [
            {
                "date": today + timedelta(days=i),
                "budget": budget
                if not i
                else calendar[(today.weekday() + i) % 7] * 60
                if calendar
                else p["study_budget_seconds"],
                "count": forecast[today + timedelta(days=i)],
            }
            for i in range(7)
        ],
        "weeks": [
            dict(
                start=monday - timedelta(weeks=i), **weeks[monday - timedelta(weeks=i)]
            )
            for i in range(12)
        ],
    }


def execute(c, r, op, b):
    data = state(c)
    if op == "mastery_summary":
        return data
    from .routes import match

    match(r, data)
    kind = op.removeprefix("learn_")
    nodes = {n["slug"]: n for n in data["skills"]}
    skill = b.get("skill")
    problem = next((x for x in data["library"] if x["id"] == b.get("problem")), None)
    if "problem" in b:
        require(problem, 404, "PROBLEM_NOT_FOUND")
    if "skill" in b:
        require(skill in nodes, 422, "INVALID_SKILL")
    if "skills" in b:
        require(all(k in nodes for k in b["skills"]), 422, "INVALID_SKILL")
    active = data["active"]
    if kind == "start":
        require(not active, 409, "ASSESSMENT_OPEN")
        require(nodes[skill]["remaining"], 409, "NO_ELIGIBLE_CANDIDATE")
        b["index"] = len(BANK[skill]) - nodes[skill]["remaining"]
        b.update(
            why=nodes[skill]["why"],
            ranking=data["ranked"],
            features=nodes[skill],
            release="recommendation.v1",
            planned=skill in data["plan"]["skills"],
            prior=bool(
                nodes[skill]["exposure"]
                or any(
                    h["skill"] == skill and h["kind"] != "skip" and not h["withdrawn"]
                    for h in data["history"]
                )
            ),
        )
    if kind in ("finish", "skip", "help"):
        require(active and active["id"] == b["id"], 409, "ASSESSMENT_CLOSED")
        skill = b["skill"] = active["skill"]
        prior = (
            sql(
                c,
                "select payload from learning_events where id=:id and kind='start'",
                id=active["id"],
            )
            .scalar_one()
            .get("prior", False)
        )
        if kind == "help":
            require(not active["helped"], 409, "ALREADY_REVEALED")
            if "checkpoint" in b:
                checkpoint = b["checkpoint"]
                require(
                    checkpoint["correct"] < 1, 422, "FINALIZE_CORRECT_ATTEMPT_FIRST"
                )
                values = attempt(checkpoint, prior)
                if "U" in values:
                    values["U"] = min(0.6, values["U"])
                b["values"] = values
        if kind == "finish":
            elapsed = (
                retention.context(c)["instant"] - active["started"]
            ).total_seconds()
            require(b.get("seconds", 0) <= elapsed + 2, 422, "INVALID_ACTIVE_TIME")
            assisted = active["helped"] or b["assisted"]
            b["assisted"] = assisted
            b.update(
                values=active.get("checkpoint", {})
                if assisted
                else attempt(b, prior, active["duration"]),
                q=0.75,
                family=active["title"],
            )
    if kind == "calendar":
        require(sum(b["minutes"]) > 0, 422, "EMPTY_WEEK")
    if kind == "practice":
        require(problem["skill"] == skill, 409, "MAPPING_CHANGED")
        b.update(
            values={"I": b["independent"]},
            family=b["problem"],
            q=0.7,
            title=problem["title"],
        )
    if kind == "resolve":
        require(
            any(x["id"] == b["id"] and not x["resolved"] for x in data["mistakes"]),
            409,
            "MISTAKE_CLOSED",
        )
    if kind == "withdraw":
        require(
            any(x["id"] == b["id"] and not x["withdrawn"] for x in data["history"]),
            409,
            "INVALID_ATTEMPT",
        )
    if kind == "schedule":
        require(
            data["plan"]["generated"]
            and sum(nodes[s]["duration"] for s in b["skills"]) <= data["plan"]["free"]
            and not any(
                h["date"] == data["today"]
                and h["kind"] == "finish"
                and h["skill"] in b["skills"]
                for h in data["history"]
            )
            and all(nodes[s]["remaining"] for s in b["skills"]),
            409,
            "INSUFFICIENT_CAPACITY",
        )
        if b.get("automatic"):
            b["skills"] = state(c, automatic=True)["plan"]["skills"]
        b.update(plan_snapshot(data, b["skills"], b.get("automatic", False)))
    if kind == "goal":
        date.fromisoformat(b["deadline"])
    require("\\u0000" not in json.dumps(b), 422, "INVALID_TEXT")
    return {
        "id": sql(
            c,
            "insert into learning_events(user_id,kind,payload) values(current_user_id(),:kind,cast(:body as jsonb)) returning id",
            kind=kind,
            body=json.dumps(b),
        ).scalar_one()
    }


def plan_snapshot(data, skills, automatic):
    plan = data["plan"]
    return {
        "date": str(data["today"]),
        "version": 1 if not data["versions"] else data["versions"][0]["version"] + 1,
        "budget": plan["budget"],
        "reserved": plan["budget"] - plan["free"],
        "skills": skills,
        "automatic": automatic,
        "ranking": data["ranked"],
        "features": {
            n["slug"]: [n["priority"], n["duration"], n["why"]] for n in data["skills"]
        },
        "release": "recommendation.v1",
    }


def capture_plan(c):
    data = state(c)
    record = plan_snapshot(data, data["plan"]["skills"], not data["plan"]["manual"])
    record["snapshot"] = True
    sql(
        c,
        "insert into learning_events(user_id,kind,payload) values(current_user_id(),'schedule',cast(:body as jsonb))",
        body=json.dumps(record),
    )
