import unittest
from datetime import UTC, datetime
from uuid import uuid4

from backend.app import records, worker
from backend.app.security import BASE, bind, sql
from backend.tests import test_security as auth


class Validation(unittest.TestCase):
    def test_formats(self):
        self.assertEqual(
            records.link("codeforces", "https://codeforces.com/contest/123/problem/a"),
            "123:A",
        )
        self.assertEqual(
            records.link("codechef", "https://www.codechef.com/ABC/problems/flow001"),
            "FLOW001",
        )
        for url in [
            "http://leetcode.com/problems/a",
            "https://evil@leetcode.com/problems/a",
            "https://leetcode.com/problems/a%2Fb",
        ]:
            with self.assertRaises(ValueError):
                records.link("leetcode", url)
        with self.assertRaises(ValueError):
            records.loads('{"id":1,"id":2}')
        self.assertEqual(
            records.parse(
                b'\xef\xbb\xbftitle,status\n"foo,bar",solved', "csv", "leetcode"
            )[0]["title"],
            "foo,bar",
        )


class Library(unittest.TestCase):
    setUp = auth.Security.setUp
    login = auth.Security.login

    def call(
        self, path, body=None, status=200, method=None, key=None, version=None, **kwargs
    ):
        headers = {"idempotency-key": str(key or uuid4())}
        if version:
            headers["if-match"] = f'"{version}"'
        method = method or ("POST" if body is not None else "GET")
        res = self.client.request(
            method, BASE + path, json=body, headers=headers, **kwargs
        )
        self.assertEqual(res.status_code, status, (path, res.text[:500]))
        if status == 204:
            return
        data = res.json()
        if status >= 400:
            records.validate("Problem", data)
        else:
            import re

            spec = next(
                ops[method.lower()]
                for k, ops in records.SPEC["paths"].items()
                if re.fullmatch(re.sub(r"{[^}]+}", "[^/]+", k), path.split("?")[0])
            )
            schema = spec["responses"][str(status)]["content"]["application/json"][
                "schema"
            ]
            if "items" in schema:
                for item in data:
                    records.validate("PlatformCapability", item)
            else:
                records.validate(schema["$ref"].split("/")[-1], data)
        return data

    def test_library(self):
        self.login(str(uuid4()))
        self.call("/platforms")
        key = uuid4()
        b = {
            "platform": "leetcode",
            "external_id": "Two-Sum",
            "title": "Two Sum",
            "topics": ["arrays"],
            "status": "solved",
            "solved_at": "2020-01-01",
        }
        d = self.call("/problems", b, 201, key=key)
        self.assertEqual(d, self.call("/problems", b, 201, key=key))
        self.call("/problems", dict(b, title="new"), 409, key=key)
        self.assertEqual(d["revision_state"]["initialization"], "estimated")
        path = "/problems/" + d["id"]
        self.call(path)
        self.assertEqual(
            len(self.call("/problems?topic=arrays&due=true&q=sum")["items"]), 1
        )
        self.call(path, {"status": "attempted"}, 412, "PATCH", version=999)
        suspended = self.call(
            path, {"status": "attempted"}, 200, "PATCH", version=d["version"]
        )
        self.assertIsNone(suspended["due_at"])
        self.assertEqual(
            self.call(
                path,
                {"clear_status_override": True},
                200,
                "PATCH",
                version=suspended["version"],
            )["due_at"],
            d["due_at"],
        )
        self.call(
            path + "/submissions", {"source_code": "private", "verdict": "AC"}, 201
        )
        self.call(path + "/submissions")
        a = self.call(
            path + "/approaches",
            {"kind": "original", "label": "first", "code": "private"},
            201,
        )
        self.call(
            path + "/approaches/" + a["id"],
            {"mistakes": "base case"},
            200,
            "PATCH",
            version=1,
        )
        self.call(path + "/sources")
        provisional = self.call(
            "/problems",
            {"platform": "leetcode", "title": "Different", "status": "attempted"},
            201,
        )
        root = "/problems/" + provisional["id"]
        preview = self.call(root + "/reconciliation?external_id=two-sum")
        self.call(
            root + "/reconciliation",
            {
                "external_id": "two-sum",
                "candidate_version": preview["candidate_version"],
                "field_choices": {
                    f["field"]: f["choices"][1] for f in preview["conflicts"]
                },
            },
            version=preview["version"],
        )
        self.assertEqual(self.call(root, status=409)["survivor_id"], d["id"])
        self.login(str(uuid4()))
        for suffix in ("", "/approaches", "/sources", "/submissions"):
            self.call(path + suffix, status=404)
        self.assertFalse(self.call("/problems")["items"])

    def upload(
        self,
        p="leetcode",
        raw=b"external_id,status,approach_code\ntwo-sum,solved,secret\ntwo-sum,solved,secret\nbad,error,\n",
    ):
        return self.call(
            "/imports/preview",
            status=201,
            method="POST",
            files={"file": ("input.csv", raw)},
            data={"platform": p, "format": "csv"},
        )

    def test_bulk(self):
        user = self.login(str(uuid4()))
        preview = self.upload()
        self.assertEqual(
            preview["totals"],
            {
                "rows": 3,
                "valid": 2,
                "invalid": 1,
                "duplicates": 1,
                "needs_reconciliation": 0,
            },
        )
        self.assertFalse(self.call("/problems")["items"])
        body = {"upload_id": preview["upload_id"], "apply_valid_rows": True}
        j = self.call("/imports", body, 202)
        self.assertEqual(j, self.call("/imports", body, 202))
        self.assertTrue(worker.tick(self.dispatch, self.worker, "bulk_import"))
        path = "/imports/" + j["id"]
        r = self.call(path)
        self.assertEqual(r["job"]["status"], "partial", r)
        self.assertEqual(
            r["progress"], {"seen": 3, "applied": 1, "duplicates": 1, "rejected": 1}
        )
        cursor = self.call(path + "/rows?limit=1")["next_cursor"]
        self.assertEqual(len(self.call(path + "/rows?cursor=" + cursor)["items"]), 2)
        self.call(path + "/rows?cursor=" + cursor + "&outcome=duplicate", status=400)
        self.call("/imports")
        self.assertEqual(self.upload()["totals"]["duplicates"], 2)
        self.login(str(uuid4()))
        self.call("/imports", body, 404)
        self.call(path, status=404)
        self.call("/jobs/" + j["id"], status=404)
        with self.worker.begin() as c:
            bind(c, user)
            sql(c, "update import_uploads set expires_at=now()")
        worker.processing.maintain(self.dispatch, self.worker)
        with self.worker.begin() as c:
            bind(c, user)
            self.assertFalse(sql(c, "select artifact_ref from import_uploads").scalar())

    def test_recovery(self):
        from concurrent.futures import ThreadPoolExecutor

        user = self.login(str(uuid4()))
        up = self.upload("codechef", b"title,status\nOne,solved\n")
        job = self.call(
            "/imports", {"upload_id": up["upload_id"], "apply_valid_rows": True}, 202
        )
        dispatch = auth.pool("DISPATCH", 2)
        self.addCleanup(dispatch.dispose)
        with ThreadPoolExecutor(2) as pool:
            results = list(
                pool.map(
                    lambda _: worker.processing.claim(dispatch, "bulk_import"),
                    range(2),
                )
            )
        self.assertEqual(results.count(None), 1)
        old = next(x for x in results if x)
        with self.worker.begin() as c:
            bind(c, user)
            sql(c, "update jobs set lease_expires_at=now()-interval '1 minute'")
        new = worker.processing.claim(self.dispatch, "bulk_import")
        worker.processing.process(self.worker, *old)
        self.assertFalse(self.call("/problems")["items"])
        worker.processing.process(self.worker, *new)
        self.assertEqual(len(self.call("/problems")["items"]), 1)
        self.assertEqual(self.call("/jobs/" + job["id"])["attempt"], 2)

    def test_sync(self):
        from unittest.mock import patch

        from backend.app import codeforces

        user = self.login(str(uuid4()))
        body = {
            "platform": "codeforces",
            "access_mode": "public_api",
            "handle": "example",
        }
        self.call("/profiles", dict(body, platform="leetcode"), 422)
        profile = self.call("/profiles", body, 201)
        path = "/profiles/" + profile["id"]
        j = profile["initial_sync_job"]
        self.assertEqual(j, self.call(path + "/refresh", status=202, method="POST"))
        source = {
            "id": 120,
            "problem": {
                "contestId": 5,
                "index": "A",
                "name": "Fixture",
                "tags": ["math"],
                "rating": 1200,
            },
            "creationTimeSeconds": 1700000000,
            "programmingLanguage": "Python",
            "verdict": "OK",
            "author": {
                "members": [{"handle": "Example"}],
                "participantType": "PRACTICE",
            },
        }

        def step(value):
            with self.worker.begin() as c:
                bind(c, user)
                sql(
                    c,
                    "update provider_rate_state set next_permitted_at=now(),blocked_until=now()",
                )
                sql(c, "update jobs set available_at=now()")
            with patch.object(codeforces, "fetch", return_value=value):
                self.assertTrue(worker.tick(self.dispatch, self.worker, "sync"))

        step([{"handle": "Example", "rating": 1400}])
        step([source])
        step([source])
        self.assertEqual(self.call("/jobs/" + j["id"])["status"], "succeeded")
        self.assertEqual(
            self.call("/problems")["items"][0]["verification"], "source_confirmed"
        )
        daily = "/reviews/due?daily=true"
        queue = self.call(daily)
        self.assertEqual((queue["reviewed_once"], queue["synced_total"]), (0, 1))
        problem = queue["items"][0]
        self.assertEqual(problem["backlog_slot"], "coverage")
        self.assertTrue(problem["last_submitted_at"].startswith("2023-11-14T22:13:20"))
        self.assertGreaterEqual(problem["priority_points"], 0)
        with self.worker.begin() as c:
            bind(c, user)
            sql(c, "update linked_profiles set next_sync_at=now()")
        worker.processing.maintain(self.dispatch, self.worker)
        latest = dict(source, id=121, creationTimeSeconds=int(datetime.now(UTC).timestamp()))
        step([latest, source])
        queue = self.call(daily)
        self.assertEqual(queue["synced_total"], 1)
        problem = queue["items"][0]
        self.assertEqual(problem["priority_reason"], "recent_solve")
        self.assertNotIn("backlog_slot", problem)
        self.assertTrue(problem["first_solved_at"].startswith("2023-11-14"))
        body = {"problem_id": problem["id"]}
        session = self.call("/review-sessions", body, 201)
        self.call("/review-sessions/" + session["id"] + "/skip", {})
        self.assertEqual(self.call(daily)["items"], [])
        self.assertEqual(self.call(daily)["used_today"], 1)
        self.assertEqual(self.call(daily)["daily_limit"], 8)
        prefs = self.call("/preferences")
        for invalid in (0, 51):
            self.call("/preferences", {"daily_review_limit": invalid}, 422,
                      method="PATCH", version=prefs["version"])
        prefs = self.call("/preferences", {"daily_review_limit": 1},
                          method="PATCH", version=prefs["version"])
        self.assertEqual(self.call("/preferences")["daily_review_limit"], 1)
        limited = self.call(daily)
        self.assertEqual((limited["daily_limit"], limited["used_today"], limited["items"]), (1, 1, []))
        self.call("/preferences", {"daily_review_limit": 8},
                  method="PATCH", version=prefs["version"])
        self.assertEqual(self.call(daily)["reviewed_once"], 0)
        session = self.call("/review-sessions", body, 201)
        self.call("/review-sessions/" + session["id"] + "/complete",
                  {"grade": "good", "independent_recall": True})
        self.assertEqual(self.call(daily)["reviewed_once"], 1)
        self.call(path + "/refresh", status=429, method="POST")
        with self.worker.begin() as c:
            bind(c, user)
            sql(c, "update linked_profiles set next_sync_at=now()")
        worker.processing.maintain(self.dispatch, self.worker)
        step([dict(latest, verdict="WRONG_ANSWER"), dict(source, verdict="WRONG_ANSWER")])
        self.assertEqual(self.call("/problems")["items"][0]["status"], "attempted")
        self.call(path, status=204, method="DELETE", version=self.call(path)["version"])
        self.call(path + "/refresh", status=409, method="POST")

    def test_automatic_codeforces_reviews(self):
        from time import sleep
        from unittest.mock import patch

        from backend.app import codeforces

        user = self.login(str(uuid4()))
        profile = self.call("/profiles", {
            "platform": "codeforces", "access_mode": "public_api", "handle": "example",
        }, 201)

        def source(sid, index, stamp, verdict="OK"):
            return {
                "id": sid, "problem": {"contestId": 5, "index": index, "name": index,
                    "tags": ["math"], "rating": {"A": 800, "B": 1200, "C": 1100}[index]},
                "creationTimeSeconds": stamp, "programmingLanguage": "Python",
                "verdict": verdict,
                "author": {"members": [{"handle": "Example"}], "participantType": "PRACTICE"},
            }

        def step(value):
            with self.worker.begin() as c:
                bind(c, user)
                sql(c, "update provider_rate_state set next_permitted_at=now(),blocked_until=now()")
                sql(c, "update jobs set available_at=now()")
            with patch.object(codeforces, "fetch", return_value=value):
                self.assertTrue(worker.tick(self.dispatch, self.worker, "sync"))

        def sync(page):
            with self.worker.begin() as c:
                bind(c, user)
                sql(c, "update linked_profiles set next_sync_at=now()")
            worker.processing.maintain(self.dispatch, self.worker)
            step(page)

        initial = [source(120, "A", 1700000000), source(119, "B", 1700000000),
                   source(118, "C", 1700000000)]
        step([{"handle": "Example", "rating": 1400}])
        step(initial)
        step(initial)
        self.assertEqual(self.call("/jobs/" + profile["initial_sync_job"]["id"])["status"], "succeeded")
        problems = {x["external_id"]: x["id"] for x in self.call("/problems")["items"]}
        daily = self.call("/reviews/due?daily=true")
        self.assertEqual((daily["synced_total"], daily["eligible_total"]), (3, 1))
        self.assertEqual([x["external_id"] for x in daily["items"]], ["5:B"])
        library = {x["id"]: x for x in self.call("/mastery/summary")["library"]}
        self.assertFalse(library[problems["5:A"]]["recommendable"])
        self.assertTrue(library[problems["5:B"]]["recommendable"])
        self.assertFalse(library[problems["5:C"]]["recommendable"])
        prefs = self.call("/preferences")
        self.assertEqual(prefs["minimum_problem_rating"], 1200)
        for invalid in (-1, 100001):
            self.call("/preferences", {"minimum_problem_rating": invalid}, 422,
                      method="PATCH", version=prefs["version"])
        prefs = self.call("/preferences", {"minimum_problem_rating": 1100},
                          method="PATCH", version=prefs["version"])
        daily = self.call("/reviews/due?daily=true")
        self.assertEqual(daily["minimum_problem_rating"], 1100)
        self.assertEqual(daily["eligible_total"], 2)
        self.assertEqual({x["external_id"] for x in daily["items"]}, {"5:B", "5:C"})
        library = {x["id"]: x for x in self.call("/mastery/summary")["library"]}
        self.assertTrue(library[problems["5:C"]]["recommendable"])
        self.assertFalse(library[problems["5:A"]]["recommendable"])
        prefs = self.call("/preferences", {"minimum_problem_rating": 1500},
                          method="PATCH", version=prefs["version"])
        self.assertEqual(self.call("/reviews/due?daily=true")["items"], [])
        prefs = self.call("/preferences", {"minimum_problem_rating": 0},
                          method="PATCH", version=prefs["version"])
        self.assertEqual(self.call("/reviews/due?daily=true")["eligible_total"], 3)
        prefs = self.call("/preferences", {"minimum_problem_rating": 1200},
                          method="PATCH", version=prefs["version"])
        for index in ("A", "B"):
            session = self.call("/review-sessions", {"problem_id": problems["5:" + index]}, 201)
            self.call("/review-sessions/" + session["id"] + "/complete",
                      {"grade": "good", "independent_recall": True})
        sleep(1.1)
        stamp = int(datetime.now(UTC).timestamp())
        failed = source(121, "A", stamp, "WRONG_ANSWER")
        sync([failed] + initial)
        history = "/reviews/history?source=codeforces"
        self.assertEqual(self.call(history)["items"], [])
        # Input order is descending, including successes after the failure.
        sleep(1.1)
        stamp = int(datetime.now(UTC).timestamp())
        page = [source(125, "A", stamp), source(124, "C", stamp),
                source(123, "B", stamp), source(122, "A", stamp), failed] + initial
        sync(page)
        auto = self.call(history)["items"]
        self.assertEqual(len(auto), 2)
        grades = {e["problem_id"]: e for e in auto}
        a, b = grades[problems["5:A"]], grades[problems["5:B"]]
        self.assertEqual((a["grade"], a["failed_attempts"], a["codeforces_submission_id"]), ("hard", 1, "122"))
        self.assertEqual((b["grade"], b["failed_attempts"]), ("good", 0))
        self.assertIsNone(a["independent_recall"])
        self.assertIsNone(b["independent_recall"])
        self.assertEqual(datetime.fromisoformat(a["reviewed_at"]).timestamp(), stamp)
        self.assertGreater(datetime.fromisoformat(a["resulting_due_at"]).timestamp(), stamp)
        daily = self.call("/reviews/due?daily=true")
        self.assertEqual((daily["reviewed_once"], daily["eligible_reviewed"]), (2, 1))
        self.assertEqual(daily["items"], [])
        sync(page)
        self.assertEqual(self.call(history)["items"], auto)

    def test_cancel_retry_and_expiry(self):
        from unittest.mock import patch

        from backend.app import storage

        user = self.login(str(uuid4()))

        def submit():
            upload = self.upload("codeforces", b"external_id,status\n12:B,solved\n")
            return self.call(
                "/imports",
                {"upload_id": upload["upload_id"], "apply_valid_rows": True},
                202,
            )["id"]

        jid = submit()
        row, token = worker.processing.claim(self.dispatch, "bulk_import")
        self.call("/jobs/" + jid + "/cancel", status=202, method="POST")
        worker.processing.process(self.worker, row, token)
        self.assertEqual(self.call("/jobs/" + jid)["status"], "canceled")
        self.assertFalse(self.call("/problems")["items"])
        jid = submit()
        with patch.object(storage, "read", side_effect=OSError):
            worker.tick(self.dispatch, self.worker, "bulk_import")
        self.assertEqual(self.call("/jobs/" + jid)["status"], "retry_wait")
        with self.worker.begin() as c:
            bind(c, user)
            sql(
                c,
                "update jobs set available_at=now(),attempt=max_attempts where id=:id",
                id=jid,
            )
        worker.tick(self.dispatch, self.worker, "bulk_import")
        self.assertEqual(self.call("/jobs/" + jid)["status"], "failed")
        self.call("/jobs/" + jid + "/retry", status=202, method="POST")
        worker.tick(self.dispatch, self.worker, "bulk_import")
        self.assertEqual(self.call("/jobs/" + jid)["status"], "succeeded")
        jid = submit()
        with patch.object(storage, "read", return_value=b"changed"):
            worker.tick(self.dispatch, self.worker, "bulk_import")
        self.assertEqual(
            self.call("/jobs/" + jid)["error"]["code"], "IMPORT_INPUT_UNAVAILABLE"
        )
        up = self.upload()
        with self.worker.begin() as c:
            bind(c, user)
            sql(
                c,
                "update import_uploads set expires_at=now() where id=:id",
                id=up["upload_id"],
            )
        self.call(
            "/imports", {"upload_id": up["upload_id"], "apply_valid_rows": True}, 409
        )

    def test_formats_and_export(self):
        import json

        self.login(str(uuid4()))
        for platform, x in zip(records.PLATFORMS, ["100:A", "two-sum", "FLOW001"]):
            data = {
                "schema_version": 1,
                "platform": platform,
                "rows": [
                    {
                        "external_id": x,
                        "status": "solved",
                        "source_code": "mine",
                        "submission_id": "2",
                        "approach_code": "notes",
                    }
                ],
            }
            upload = self.call(
                "/imports/preview",
                status=201,
                method="POST",
                files={"file": ("input.json", json.dumps(data))},
                data={"platform": platform, "format": "json"},
            )
            j = self.call(
                "/imports",
                {"upload_id": upload["upload_id"], "apply_valid_rows": True},
                202,
            )
            worker.tick(self.dispatch, self.worker, "bulk_import")
            self.assertEqual(self.call("/jobs/" + j["id"])["status"], "succeeded")
            self.call(
                "/problems",
                {
                    "platform": platform,
                    "external_id": x,
                    "title": "Title",
                    "status": "solved",
                },
                201,
            )
        self.assertEqual(len(self.call("/problems?sort=due")["items"]), 3)
        data = self.call("/exports", {"format": "json_v1"}, 202)
        worker.tick(self.dispatch, self.worker, "export")
        res = self.client.get(BASE + "/exports/" + data["export_id"] + "/download")
        self.assertEqual(len(res.json()["user_problems"]), 3)
        self.assertEqual(len(res.json()["due_work_occurrences"]), 3)
        self.assertEqual(len(res.json()["approaches"]), 3)
        self.assertEqual(res.json()["submissions"][0]["source_code"], "mine")
        self.assertNotIn("artifact_ref", res.text)

    def test_manual_modes(self):
        self.login(str(uuid4()))
        for p in records.PLATFORMS:
            d = self.call(
                "/profiles",
                {"platform": p, "handle": "manual", "access_mode": "manual"},
                201,
            )
            self.assertIsNone(d["initial_sync_job"])
            self.call("/profiles/" + d["id"] + "/refresh", status=409, method="POST")
        self.assertEqual(len(self.call("/profiles")["items"]), 3)
        self.assertFalse(self.call("/imports")["items"])
        self.call(
            "/problems",
            {
                "platform": "leetcode",
                "external_id": "slug",
                "url": "https://leetcode.com/problems/different",
                "status": "solved",
            },
            422,
        )
        self.call(
            "/problems",
            {
                "platform": "leetcode",
                "title": "no",
                "status": "solved",
                "solved_at": "2999-01-01",
            },
            422,
        )

    def test_permits(self):
        from concurrent.futures import ThreadPoolExecutor

        from backend.app import codeforces

        def permit(_):
            engine = auth.pool("WORKER")
            try:
                return codeforces.acquire(engine)
            except codeforces.Failure:
                return None
            finally:
                engine.dispose()

        with self.worker.begin() as c:
            sql(
                c,
                "update provider_rate_state set next_permitted_at=now(),blocked_until=now()",
            )
        with ThreadPoolExecutor(2) as pool:
            tokens = list(pool.map(permit, range(2)))
        self.assertEqual(tokens.count(None), 1)
        token = next(t for t in tokens if t)
        codeforces.release(
            self.worker, token, codeforces.Failure("PROVIDER_RATE_LIMITED", 90)
        )
        with self.assertRaises(codeforces.Failure) as exc:
            codeforces.acquire(self.worker)
        self.assertGreater(exc.exception.delay, 80)
        with self.worker.begin() as c:
            sql(
                c,
                "update provider_rate_state set next_permitted_at=now(),blocked_until=now()",
            )

    def test_suppression(self):
        from backend.app import recovery, storage

        subject = str(uuid4())
        uid = self.login(subject)
        rid = str(uuid4())
        intent = storage.intent(uid, rid, [("https://test.invalid/", subject)])
        entries = [(rid, "proposed", intent)]
        with self.assertRaises(RuntimeError):
            recovery.suppress(auth.app.state.receipts, entries)
        self.call("/profiles")
        for state in ("proposed", "accepted", "completed"):
            storage.record(intent, state)
        entries = [row for row in recovery.entries() if row[0] == rid]
        self.assertEqual(len(entries), 3)
        self.assertEqual(recovery.suppress(auth.app.state.receipts, entries), 1)
        self.assertEqual(recovery.suppress(auth.app.state.receipts, entries), 1)
        self.call("/profiles", status=401)

    def test_disconnect_fence(self):
        from unittest.mock import patch

        from backend.app import codeforces

        self.login(str(uuid4()))
        body = {"platform": "codeforces", "handle": "fork", "access_mode": "public_api"}
        p = self.call("/profiles", body, 201)

        def disconnect(method, params):
            self.call(
                "/profiles/" + p["id"],
                status=204,
                method="DELETE",
                version=p["version"],
            )
            return [{"handle": "fork", "rating": 2400}]

        with self.worker.begin() as c:
            sql(
                c,
                "update provider_rate_state set next_permitted_at=now(),blocked_until=now()",
            )
        with patch.object(codeforces, "fetch", side_effect=disconnect):
            worker.tick(self.dispatch, self.worker, "sync")
        self.assertIsNone(self.call("/profiles/" + p["id"])["rating"])
        self.assertEqual(
            self.call("/jobs/" + p["initial_sync_job"]["id"])["status"], "canceled"
        )
        p2 = self.call("/profiles", body, 201)
        self.assertEqual(p2["id"], p["id"])
        self.call(
            "/jobs/" + p2["initial_sync_job"]["id"] + "/cancel",
            status=202,
            method="POST",
        )

    def test_pages(self):
        from unittest.mock import patch

        from backend.app import codeforces

        uid = self.login(str(uuid4()))
        j = self.call(
            "/profiles",
            {"platform": "codeforces", "handle": "paged", "access_mode": "public_api"},
            201,
        )["initial_sync_job"]

        def item(i):
            return {
                "id": i,
                "problem": {"contestId": i, "index": "A", "name": "Fixture"},
                "creationTimeSeconds": 1700000000 + i,
                "programmingLanguage": "Python",
                "verdict": "WRONG_ANSWER",
                "author": {
                    "members": [{"handle": "paged"}],
                    "participantType": "PRACTICE",
                },
            }

        for page in [
            [{"handle": "paged"}],
            [item(i) for i in range(510, 10, -1)],
            [item(i) for i in range(111, 0, -1)],
            [item(i) for i in range(511, 11, -1)],
        ]:
            with self.worker.begin() as c:
                bind(c, uid)
                sql(
                    c,
                    "update provider_rate_state set next_permitted_at=now(),blocked_until=now()",
                )
                sql(c, "update jobs set available_at=now()")
            with patch.object(codeforces, "fetch", return_value=page):
                worker.tick(self.dispatch, self.worker, "sync")
        result = self.call("/imports/" + j["id"])
        self.assertEqual(result["job"]["status"], "succeeded", result)
        self.assertEqual(result["progress"]["seen"], 511)
        page = self.call("/problems?sort=title&limit=5")
        second = self.call("/problems?limit=5&sort=title&cursor=" + page["next_cursor"])
        self.assertFalse(
            {x["id"] for x in page["items"]} & {x["id"] for x in second["items"]}
        )

    def test_orphan_cleanup(self):
        from unittest.mock import patch

        from backend.app import storage

        uid = self.login(str(uuid4()))
        preview = self.upload()
        orphan = f"{uid}/{uuid4()}.upload"
        live = f"{uid}/{preview['upload_id']}.upload"
        storage.put(orphan, b"orphan")
        with patch.object(storage, "aged_artifacts", return_value=[orphan, live]):
            worker.processing.sweep_orphans(self.worker)
        with self.assertRaises(FileNotFoundError):
            storage.read(orphan)
        self.assertTrue(storage.read(live))

    def test_http_classification(self):
        from contextlib import nullcontext
        from unittest.mock import patch

        from backend.app import codeforces

        for status, body, expected in [
            (429, {}, "PROVIDER_RATE_LIMITED"),
            (
                200,
                {"status": "FAILED", "comment": "Call limit exceeded"},
                "PROVIDER_RATE_LIMITED",
            ),
            (
                400,
                {"status": "FAILED", "comment": "handle: not found"},
                "PROFILE_NOT_FOUND",
            ),
            (403, {}, "ACCESS_MODE_UNAVAILABLE"),
            (503, {}, "PROVIDER_UNAVAILABLE"),
        ]:
            response = auth.httpx.Response(
                status, json=body, headers={"Retry-After": "95"}
            )
            with (
                patch.object(
                    codeforces.httpx, "stream", return_value=nullcontext(response)
                ) as stream,
                self.assertRaises(codeforces.Failure) as caught,
            ):
                codeforces.fetch("user.status", {"handle": "fixture"})
            self.assertEqual(caught.exception.code, expected)
            self.assertEqual(
                stream.call_args.args[1], "https://codeforces.com/api/user.status"
            )
            self.assertFalse(stream.call_args.kwargs["follow_redirects"])
            if expected == "PROVIDER_RATE_LIMITED":
                self.assertEqual(caught.exception.delay, 95)

    def test_reviewed_merge(self):
        uid = self.login(str(uuid4()))
        body = {"platform": "codechef", "title": "Merge me", "status": "solved"}
        alias = self.call("/problems", body, 201)
        root = self.call("/problems", dict(body, external_id="MERGE"), 201)
        paths = ["/problems/" + v["id"] for v in (alias, root)]
        for path in paths:
            self.call(
                path + "/approaches",
                {"kind": "original", "label": "notes", "code": path},
                201,
            )
        with self.worker.begin() as c:
            bind(c, uid)
            sql(
                c,
                "update revision_states set initialization='reviewed',difficulty=5,stability=10,last_review_at=now()",
            )
        preview = self.call(paths[0] + "/reconciliation?external_id=MERGE")
        self.assertTrue(preview["requires_schedule_choice"])
        choice = {
            "external_id": "MERGE",
            "candidate_version": preview["candidate_version"],
            "original_approach_id": preview["original_approach_choices"][0],
        }
        self.call(paths[0] + "/reconciliation", choice, 422, version=preview["version"])
        choice["chosen_schedule_problem_id"] = alias["id"]
        result = self.call(
            paths[0] + "/reconciliation", choice, version=preview["version"]
        )
        self.assertEqual(result["approach_count"], 2)
        self.assertEqual(result["due_at"], alias["due_at"])
        self.assertEqual(
            {x["kind"] for x in self.call(paths[1] + "/approaches")["items"]},
            {"original", "alternative"},
        )
        with self.worker.begin() as c:
            bind(c, uid)
            self.assertEqual(
                sql(
                    c,
                    "select count(*) from due_work_occurrences where closed_at is null",
                ).scalar(),
                1,
            )

    def test_delete_fences_bulk(self):
        from unittest.mock import patch

        from backend.app import storage

        uid = self.login(str(uuid4()))
        up = self.upload()
        self.call(
            "/imports", {"upload_id": up["upload_id"], "apply_valid_rows": True}, 202
        )
        claim = worker.processing.claim(self.dispatch, "bulk_import")
        self.call("/account", {"confirm": True}, 202, "DELETE")
        worker.processing.process(self.worker, *claim)
        with self.worker.begin() as c:
            bind(c, uid)
            self.assertFalse(sql(c, "select id from user_problems").scalar())
        with patch.object(worker, "remove_identity"):
            worker.tick(self.dispatch, auth.app.state.receipts, "account_delete")
        with self.assertRaises(FileNotFoundError):
            storage.read(f"{uid}/{up['upload_id']}.upload")

    def test_metadata(self):
        self.login(str(uuid4()))
        d = self.call(
            "/problems",
            {
                "platform": "codeforces",
                "external_id": "123:B",
                "status": "solved",
                "title": "Title",
                "topics": ["arrays"],
            },
            201,
        )
        path = "/problems/" + d["id"]
        override = {
            "overrides": {
                "title": {"value": "Mine"},
                "topics": {"value": ["dp"]},
                "patterns": {"value": ["counting"]},
            }
        }
        v = self.call(path, override, 200, "PATCH", version=d["version"])
        self.assertEqual(v["title"]["origin"], "override")
        self.assertEqual(
            len(self.call("/problems?q=mine&topic=dp&pattern=counting")["items"]), 1
        )
        self.assertFalse(self.call("/problems?topic=arrays")["items"])
        v = self.call(
            path, {"overrides": {"title": None}}, 200, "PATCH", version=v["version"]
        )
        self.assertEqual(v["title"]["value"], "Title")
        self.call(path + "/sources?field=title&origin=manual")
        a = self.call(
            path + "/approaches",
            {"kind": "original", "label": "More", "observations": "private"},
            201,
        )
        link = path + "/approaches/" + a["id"]
        self.call(link)
        self.call(link, status=204, method="DELETE", version=a["version"])
        self.call(link, status=404)
