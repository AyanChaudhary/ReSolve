import unittest
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

from fsrs import Card, Rating

from backend.app import backlog
from backend.app.retention import scheduler
from backend.tests import test_library


class DailyAllocation(unittest.TestCase):
    def test_allocation_adapts_to_review_demand(self):
        now = datetime(2027, 1, 1, tzinfo=UTC)
        prefs = dict(today=now.date(), zone=UTC, struggle_weight=40,
                     topic_weight=35, difficulty_weight=25)

        def queue(recent, due, older, used=0, daily_limit=8, **handled):
            ids = list(range(recent + due + older))
            recent_ids = set(ids[:recent])
            reviewed = set(ids[recent:recent + due])
            last_accepted = {
                i: now - timedelta(hours=i) if i in recent_ids
                else now - timedelta(days=30+i)
                for i in ids
            }
            rows = [
                dict(id=i, due_at=now, first_solved_at=last_accepted[i])
                for i in ids
            ]
            records = [
                SimpleNamespace(pid=i, rating=1400, tags=["dp"], misses=i % 6,
                                last_submitted_at=last_accepted[i])
                for i in ids
            ]
            result = backlog.select(rows, records, dict(prefs, daily_review_limit=daily_limit), reviewed, recent_ids,
                                    last_accepted, used, **handled)
            self.assertEqual(len({x["id"] for x in result}), len(result))
            self.assertLessEqual(len(result), max(0, daily_limit - used))
            return result

        def counts(rows):
            return (
                sum(x["priority_reason"] == "recent_solve" for x in rows),
                sum(x.get("backlog_slot") == "urgency" for x in rows),
                sum(x.get("backlog_slot") in ("coverage", "priority") for x in rows),
            )

        self.assertEqual(counts(queue(4, 0, 20)), (4, 0, 4))
        self.assertEqual(counts(queue(10, 10, 20)), (1, 6, 1))
        self.assertEqual(counts(queue(0, 10, 20)), (0, 7, 1))
        self.assertEqual(counts(queue(0, 0, 20)), (0, 0, 8))
        self.assertEqual(counts(queue(10, 0, 20)), (7, 0, 1))
        self.assertEqual(counts(queue(1, 2, 1)), (1, 2, 1))
        self.assertEqual(counts(queue(10, 10, 20, used=7)), (0, 0, 1))
        self.assertEqual(queue(10, 10, 20, used=7)[0]["backlog_slot"], "coverage")
        self.assertEqual(counts(queue(10, 10, 20, used=2, coverage_done=True,
                                      recent_done=True)), (0, 6, 0))
        self.assertEqual(queue(10, 10, 20, used=8), [])
        self.assertEqual(queue(0, 0, 20)[-1]["id"], 19)
        self.assertEqual(counts(queue(4, 3, 20, daily_limit=12)), (4, 3, 5))
        self.assertEqual(queue(4, 3, 20, daily_limit=4, used=6), [])
        self.assertEqual(counts(queue(4, 3, 20, daily_limit=1)), (0, 0, 1))
        self.assertEqual(counts(queue(4, 3, 20, daily_limit=1,
                                      last_category="coverage")), (0, 1, 0))
        self.assertEqual(counts(queue(4, 3, 20, daily_limit=1,
                                      last_category="urgency")), (1, 0, 0))
        self.assertEqual(counts(queue(4, 3, 20, daily_limit=2,
                                      last_active_category="recent")), (0, 1, 1))
        self.assertEqual(counts(queue(4, 3, 20, daily_limit=2,
                                      last_active_category="urgency")), (1, 0, 1))


class Learning(unittest.TestCase):
    setUp = test_library.Library.setUp
    login = test_library.Library.login
    call = test_library.Library.call

    def seed(self):
        self.login(str(uuid4()))
        return self.call(
            "/problems",
            {
                "platform": "leetcode",
                "external_id": "two-sum",
                "title": "Two Sum",
                "status": "solved",
            },
            201,
        )["id"]

    def test_vectors(self):
        t = datetime(2027, 1, 1, tzinfo=UTC)
        for g, d, st in zip(Rating, [1, 1, 2, 8], [0.212, 1.2931, 2.3065, 8.2956]):
            card, _ = scheduler(0.9).review_card(Card(due=t), g, t)
            self.assertEqual(card.due, t + timedelta(days=d))
            self.assertAlmostEqual(card.stability, st)
        for i in range(500):
            card, _ = scheduler(0.9).review_card(
                Card.from_dict(card.to_dict()), list(Rating)[i % 4], card.due
            )
            self.assertTrue(0 < (card.due - card.last_review).days <= 365)

    def test_review(self):
        pid = self.seed()
        self.call("/reviews/due")
        self.call("/reviews/upcoming")

        def start():
            return (
                "/review-sessions/"
                + self.call("/review-sessions", {"problem_id": pid}, 201)["id"]
            )

        a, b = start(), start()
        self.call(a + "/assistance", {"kind": "notes_reveal"})
        self.call(a + "/complete", {"grade": "good", "independent_recall": True}, 422)
        data = {"grade": "hard", "independent_recall": False}
        result = self.call(a + "/complete", data)
        self.assertEqual(result, self.call(a + "/complete", data))
        self.assertEqual(self.call(b)["status"], "stale")
        self.call(b + "/complete", data, 409)
        self.assertEqual(self.call("/reviews/history")["items"], [result["event"]])
        self.call(start() + "/skip", {})

    def test_concurrent_grades(self):
        from concurrent.futures import ThreadPoolExecutor

        from backend.app.security import BASE

        pid = self.seed()
        sessions = [
            self.call("/review-sessions", {"problem_id": pid}, 201)["id"]
            for _ in range(2)
        ]

        def grade(sid):
            return self.client.post(
                BASE + "/review-sessions/" + sid + "/complete",
                json={"grade": "again", "independent_recall": False},
                headers={"idempotency-key": str(uuid4())},
            ).status_code

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(grade, sessions)), [200, 409])
        self.assertEqual(len(self.call("/reviews/history")["items"]), 1)

    def test_plan(self):
        pid = self.seed()
        self.call("/plans/today", status=404)
        plan = self.call("/plans", {"budget_seconds": 60}, 201)
        self.assertEqual(plan["overflow"]["count"], 1)
        path = "/plans/" + plan["local_date"]
        self.call(path + "/overflow")
        plan = self.call(path + "/regenerate", {"budget_seconds": 600}, version=1)
        item = plan["items"][0]
        self.call(path, {"budget_seconds": 60}, 409, "PATCH", version=2)
        self.call(path, {"budget_seconds": 600}, 412, "PATCH", version=1)
        self.call(
            path,
            {"item_changes": [{"item_id": item["id"], "actual_mode": "deep"}]},
            method="PATCH",
            version=2,
        )
        s = self.call(
            "/review-sessions", {"problem_id": pid, "plan_item_id": item["id"]}, 201
        )
        self.assertEqual(s["actual_mode"], "deep")
        self.call(
            "/review-sessions/" + s["id"] + "/complete",
            {"grade": "good", "independent_recall": True},
        )
        self.assertEqual(self.call("/plans/today")["completed_estimated_seconds"], 600)
        self.call("/dashboard")
        for kind in ("activity", "reviews"):
            result = self.call(
                "/progress/"
                + kind
                + "?from="
                + plan["local_date"]
                + "&to="
                + plan["local_date"]
            )
        self.assertEqual(result["independent_recall_rate"], 1)

    def test_carry_and_timezone(self):
        from backend.app.security import bind, sql

        uid = self.login(str(uuid4()))
        self.call(
            "/preferences",
            {"timezone": "Pacific/Kiritimati"},
            method="PATCH",
            version=1,
        )
        pid = self.call(
            "/problems",
            {"platform": "leetcode", "title": "Carry", "status": "solved"},
            201,
        )["id"]
        plan = self.call("/plans", {}, 201)
        self.assertEqual(
            plan["local_date"],
            (datetime.now(UTC) + timedelta(hours=14)).date().isoformat(),
        )
        with self.worker.begin() as c:
            bind(c, uid)
            sql(c, "update daily_plans set local_date=local_date-1")
        new = self.call("/plans", {}, 201)
        self.assertEqual(new["items"][0]["carried_from_id"], plan["items"][0]["id"])
        self.assertEqual(new["items"][0]["problem_id"], pid)
        weekly = self.call("/dashboard")["weekly_activity"]
        self.assertEqual(datetime.fromisoformat(weekly["from"]).weekday(), 0)
        self.assertEqual(weekly["unknown_solve_date_count"], 1)

    def test_ad_hoc_and_prospective_target(self):
        pid = self.seed()
        self.call("/plans", {}, 201)
        s = self.call("/review-sessions", {"problem_id": pid, "mode": "full"}, 201)
        self.call("/preferences", {"target_retention": 0.95}, method="PATCH", version=1)
        rev = self.call("/problems/" + pid)["revision_state"]
        self.assertEqual(rev["applied_target_retention"], 0.9)
        self.assertEqual(rev["current_target_retention"], 0.95)
        path = "/review-sessions/" + s["id"] + "/complete"
        key = uuid4()
        body = {"grade": "again", "independent_recall": None}
        receipt = self.call(path, body, key=key)
        self.assertEqual(receipt, self.call(path, body, key=key))
        self.call(path, dict(body, grade="hard"), 409, key=key)
        self.assertEqual(receipt["revision_state"]["applied_target_retention"], 0.95)
        self.assertIsNone(receipt["plan_item_id"])
        plan = self.call("/plans/today")
        self.assertEqual(plan["items"][0]["status"], "superseded")
        day = plan["local_date"]
        stats = self.call("/progress/reviews?from=" + day + "&to=" + day)
        self.assertEqual(stats["response_coverage"], 0)
        self.assertEqual(stats["independent_recall_rate"], 0)

    def test_repeated_failure(self):
        t = datetime(2027, 1, 1, tzinfo=UTC)
        engine = scheduler(0.9)
        card = Card(due=t)
        for rating, hours in [
            (Rating.Good, 48),
            (Rating.Again, 24),
            (Rating.Again, 24),
            (Rating.Hard, 36),
        ]:
            t = card.due
            card, _ = engine.review_card(card, rating, t)
            self.assertEqual(card.due - t, timedelta(hours=hours))

    def test_plan_race(self):
        from concurrent.futures import ThreadPoolExecutor

        from backend.app.security import BASE

        self.seed()

        def create(_):
            return self.client.post(
                BASE + "/plans", json={}, headers={"idempotency-key": str(uuid4())}
            )

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(create, range(2)))
        self.assertEqual(sorted(r.status_code for r in results), [200, 201])
        self.assertEqual(results[0].json(), results[1].json())

    def test_grade_rollback(self):
        from unittest.mock import patch

        from backend.app.security import sql

        pid = self.seed()
        session = self.call("/review-sessions", {"problem_id": pid}, 201)

        def fault(c, query, **args):
            if "update due_work_occurrences" in query:
                raise RuntimeError("synthetic failure")
            return sql(c, query, **args)

        with patch("backend.app.retention.sql", side_effect=fault):
            self.call(
                "/review-sessions/" + session["id"] + "/complete",
                {"grade": "good", "independent_recall": True},
                503,
            )
        self.assertEqual(self.call("/reviews/history")["items"], [])
        self.assertEqual(
            self.call("/review-sessions/" + session["id"])["status"], "open"
        )
        self.assertEqual(self.call("/problems/" + pid)["revision_state"]["version"], 1)

    def test_expired_and_cross_tenant(self):
        from backend.app.security import bind, sql

        uid = self.login(str(uuid4()))
        pid = self.call(
            "/problems",
            {"title": "Private", "status": "solved", "platform": "leetcode"},
            201,
        )["id"]
        sid = self.call("/review-sessions", {"problem_id": pid}, 201)["id"]
        path = "/review-sessions/" + sid
        with self.worker.begin() as c:
            bind(c, uid)
            sql(
                c,
                "update review_sessions set started_at=now()-interval '25 hours',due_at_start=false",
            )
        self.call(
            path + "/complete", {"grade": "good", "independent_recall": True}, 409
        )
        with self.worker.begin() as c:
            bind(c, uid)
            self.assertEqual(
                sql(c, "select status from review_sessions").scalar_one(), "abandoned"
            )
        self.login(str(uuid4()))
        self.call(path, status=404)
        self.call(path + "/assistance", {"kind": "notes_reveal"}, 404)
        self.call("/review-sessions", {"problem_id": pid}, 404)

    def test_reservation(self):
        from backend.app.planning import allocate

        def candidate(i, band, cost):
            return {
                "id": i,
                "priority": (band,),
                "recommended_mode": "quick",
                "times": {"quick": cost},
            }

        ordinary = candidate(1, 1, 180)
        initial = [candidate(i, 2, 180) for i in range(2, 5002)]
        rows = [ordinary, *initial]
        self.assertEqual([x["id"] for x in allocate(rows, 180, 0, 180)], [2])
        self.assertEqual(
            [x["id"] for x in allocate([candidate(0, 0, 180), *rows], 180, 0, 180)], [0]
        )
        self.assertEqual([x["id"] for x in allocate(rows, 720, 0, 720)], [2, 1, 3, 4])
        self.assertFalse(list(allocate(rows, 720, 0, 80)))

    def test_reference_equation(self):
        t = datetime(2027, 1, 1, tzinfo=UTC)
        for target in (0.8, 0.9, 0.95):
            engine = scheduler(target)
            card, _ = engine.review_card(Card(due=t), Rating.Easy, t)
            for days in (0, 1, 5, 30, 120):
                expected = (1 + (0.9 ** (-1 / 0.1542) - 1) * days / card.stability) ** (
                    -0.1542
                )
                self.assertAlmostEqual(
                    engine.get_card_retrievability(card, t + timedelta(days=days)),
                    expected,
                    places=10,
                )
