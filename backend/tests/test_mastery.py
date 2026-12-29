import unittest
from unittest.mock import patch
from uuid import uuid4

from backend.app import intelligence, mastery
from backend.tests import test_library


class Mastery(unittest.TestCase):
    setUp = test_library.Library.setUp
    login = test_library.Library.login
    call = test_library.Library.call

    def summary(self):
        return self.call("/mastery/summary")

    def command(self, name, body, status=200):
        return self.call(
            "/mastery/" + name, body, status, version=self.summary()["version"]
        )

    def test_scoring(self):
        rows = [
            {
                "age": i,
                "values": {"I": 1, "U": 1, "T": 1, "E": 1},
                "family": i,
                "q": 0.75,
                "test": True,
            }
            for i in range(6)
        ]
        self.assertIsNone(mastery.project(rows)["score"])
        rows.append({"age": 0, "values": {"R": 1}, "family": 8, "q": 0.8})
        self.assertEqual(mastery.project(rows)["level"], "Mastered")
        self.assertEqual(mastery.project(rows * 5), mastery.project(rows))
        self.assertIsNone(mastery.project([dict(r, age=900) for r in rows])["score"])
        self.assertEqual(
            mastery.project([dict(r, test=False) for r in rows])["level"], "Advanced"
        )

    def test_history(self):
        self.login(str(uuid4()))
        problem = self.call(
            "/problems",
            {
                "platform": "leetcode",
                "external_id": "signal",
                "status": "solved",
                "topics": ["Array"],
            },
            201,
        )["id"]
        self.assertEqual(self.summary()["library"][0]["skill"], "Arrays")
        self.command("map", {"problem": problem, "skill": "Hashing"})
        self.command(
            "practice",
            {
                "problem": problem,
                "skill": "Hashing",
                "independent": 0.6,
                "note": "Found the invariant",
            },
        )
        self.command(
            "goal",
            {
                "skills": ["Hashing"],
                "role": "SWE",
                "deadline": "2030-02-01",
                "weekly": 3,
            },
        )
        self.assertEqual(self.summary()["ranked"][0], "Hashing")
        self.call("/plans", {"budget_seconds": 5400}, 201)
        self.command("schedule", {"skills": ["Hashing"]})
        self.assertEqual(self.summary()["plan"]["skills"], ["Hashing"])
        a = self.command("start", {"skill": "Hashing"})
        self.assertNotIn("answer", self.summary()["active"])
        self.command("start", {"skill": "Arrays"}, 409)
        self.command(
            "finish",
            {
                "id": a["id"],
                "correct": 1,
                "reason": 1,
                "adapt": 0.5,
                "novel": True,
                "assisted": False,
                "note": "Count previous x minus d",
            },
        )
        h = self.summary()["history"][0]
        self.assertEqual(h["values"]["U"], 0.9)
        self.command("withdraw", {"id": h["id"]})
        self.assertTrue(self.summary()["history"][0]["withdrawn"])
        entry = self.command(
            "mistake",
            {
                "skill": "Hashing",
                "problem": problem,
                "category": "Reasoning",
                "note": "Wrong order",
                "fix": "Count first",
            },
        )
        self.command("resolve", entry)
        self.assertTrue(self.summary()["mistakes"][0]["resolved"])
        self.login(str(uuid4()))
        self.assertFalse(self.summary()["history"])
        self.command("map", {"problem": problem, "skill": "Hashing"}, 404)

    def test_assistance(self):
        self.login(str(uuid4()))
        for i in range(4):
            key = self.command("start", {"skill": "Graphs"})
            self.assertEqual(self.summary()["active"]["index"], i)
            if i:
                self.command("skip", key)
            else:
                self.command("help", key)
                self.command(
                    "finish",
                    dict(
                        **key,
                        correct=1,
                        reason=1,
                        adapt=1,
                        novel=True,
                        assisted=False,
                        note="Used help",
                    ),
                )
                self.assertEqual(self.summary()["history"][0]["values"], {})
        self.command("start", {"skill": "Graphs"}, 409)
        self.call("/mastery/dismiss", {"skill": "Arrays"}, 412, version=1)

    def test_ai(self):
        self.login(str(uuid4()))
        body = {"purpose": "similarity", "text": "hash map", "consent": True}
        self.call("/intelligence", dict(body, consent=False), 422)
        with patch.object(
            intelligence,
            "invoke",
            side_effect=lambda path, b: {
                "embeddings": [[0.01] * 384 for _ in b["input"]]
            },
        ):
            self.assertEqual(len(self.call("/intelligence", body)["matches"]), 3)
        self.command("start", {"skill": "Trees"})
        self.call("/intelligence", body, 409)

    def test_calendar_and_practice_selection(self):
        self.login(str(uuid4()))
        pid = self.call(
            "/problems",
            {
                "platform": "codechef",
                "external_id": "PRACTICE1",
                "title": "Ledger",
                "status": "unsolved",
                "topics": ["Hashing"],
            },
            201,
        )["id"]
        self.assertEqual(self.summary()["suggestions"], [pid])
        self.command("calendar", {"minutes": [0] * 7}, 422)
        self.command("calendar", {"minutes": [40] * 7})
        plan = self.call("/plans", {}, 201)
        self.assertEqual(plan["budget_seconds"], 2400)
        data = self.summary()
        self.assertLessEqual(data["plan"]["left"], 1200)
        self.command("schedule", {"skills": ["Graphs", "Trees"]}, 409)
        self.command("schedule", {"skills": ["Graphs"]})
        self.assertEqual(self.summary()["plan"]["left"], 300)
        self.command("schedule", {"skills": [], "automatic": True})
        self.assertFalse(self.summary()["plan"]["manual"])
        self.command(
            "practice",
            {
                "problem": pid,
                "skill": "Hashing",
                "note": "Re-derived",
                "independent": 1,
            },
        )
        self.assertFalse(self.summary()["suggestions"])

    def test_replay_isolation_and_limits(self):
        self.login(str(uuid4()))
        key = str(uuid4())
        body = {"skill": "Arrays"}
        start = self.call("/mastery/start", body, key=key, version=1)
        self.assertEqual(self.call("/mastery/start", body, key=key, version=1), start)
        self.call("/mastery/start", {"skill": "Graphs"}, 409, key=key, version=1)
        self.command(
            "finish",
            dict(
                **start,
                correct=1,
                reason=1,
                adapt=1,
                novel=True,
                assisted=False,
                note="Trace",
                seconds=900,
            ),
            422,
        )
        self.command(
            "finish",
            dict(
                **start,
                correct=1,
                reason=1,
                adapt=1,
                novel=True,
                assisted=False,
                note="Trace",
            ),
        )
        self.assertEqual(self.summary()["history"][0]["values"], {"I": 1})

    def test_private_workspace(self):
        import os

        from backend.app.security import BASE, sha

        path = BASE + "/auth/private"
        token = "a" * 48
        self.assertEqual(self.client.post(path, json={"key": token}).status_code, 404)
        with patch.dict(
            os.environ,
            {
                "LOCAL_DEMO_LOGIN": "true",
                "AUTH0_ISSUER": "",
                "LOCAL_KEY_DIGEST": sha(token).hex(),
            },
        ):
            self.assertEqual(
                self.client.post(path, json={"key": "b" * 48}).status_code, 403
            )
            self.assertEqual(
                self.client.post(
                    path,
                    json={"key": token},
                    headers={"Origin": "https://foreign.example"},
                ).status_code,
                403,
            )
            self.assertEqual(
                self.client.post(path, json={"key": token}).status_code, 303
            )
            me = self.client.get(BASE + "/me").json()
            self.assertEqual(me["email"], "private@local-demo.invalid")
            self.client.get(BASE + "/auth/login")
            self.assertNotEqual(self.client.get(BASE + "/me").json()["id"], me["id"])

    def test_checkpoint_and_metrics(self):
        self.login(str(uuid4()))
        self.assertIsNone(self.summary()["metrics"])
        self.call(
            "/preferences", {"beta_metrics_enabled": True}, method="PATCH", version=1
        )
        self.assertEqual(self.summary()["metrics"]["eligible"], 0)
        self.call("/plans", {}, 201)
        self.assertEqual(self.summary()["versions"][0]["version"], 1)
        key = self.command("start", {"skill": "Arrays"})
        self.command(
            "help",
            dict(
                **key,
                checkpoint={
                    "correct": 0.5,
                    "adapt": 0.5,
                    "reason": 1,
                    "novel": True,
                    "note": "Unfinished",
                },
            ),
        )
        self.command(
            "finish",
            dict(
                **key,
                correct=1,
                reason=1,
                adapt=1,
                novel=True,
                assisted=True,
                note="Now solved",
            ),
        )
        self.assertEqual(self.summary()["history"][0]["values"], {"I": 0.6})
        self.call(
            "/preferences", {"beta_metrics_enabled": False}, method="PATCH", version=2
        )
        self.assertIsNone(self.summary()["metrics"])

    def test_familiar_and_export(self):
        from backend.app import worker
        from backend.app.security import BASE

        self.login(str(uuid4()))
        key = self.command("start", {"skill": "Hashing"})
        self.command(
            "finish",
            dict(
                **key,
                correct=1,
                reason=1,
                adapt=1,
                novel=False,
                assisted=False,
                note="Familiar",
            ),
        )
        self.assertFalse(self.summary()["history"][0]["values"])
        export = self.call("/exports", {"format": "json_v1"}, 202)
        worker.tick(self.dispatch, self.worker, "export")
        download = self.client.get(
            BASE + "/exports/" + export["export_id"] + "/download"
        ).json()
        self.assertEqual(
            sorted(e["kind"] for e in download["learning_events"]), ["finish", "start"]
        )

    def test_modes_and_real_recall(self):
        self.login(str(uuid4()))
        for i, mode in enumerate(["quick", "deep", "full"]):
            pid = self.call(
                "/problems",
                {
                    "platform": "leetcode",
                    "external_id": f"case-{i}",
                    "status": "solved",
                    "topics": ["Array"],
                },
                201,
            )["id"]
            session = self.call(
                "/review-sessions", {"problem_id": pid, "mode": mode}, 201
            )
            self.assertEqual(session["actual_mode"], mode)
            self.call(
                "/review-sessions/" + session["id"] + "/complete",
                {"grade": "good", "independent_recall": True},
            )
        arrays = next(x for x in self.summary()["skills"] if x["slug"] == "Arrays")
        self.assertEqual(arrays["components"], {"R": 85})
        self.assertIsNone(arrays["score"])
