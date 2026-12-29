import json
import os
import time
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from backend.app import security, worker
from backend.app.main import app
from backend.app.security import BASE, SESSION, bind, pool, sql

ORIGIN = os.environ["APP_ORIGIN"]
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class Security(unittest.TestCase):
    def setUp(self):
        self.assertEqual(os.environ["AUTH0_ISSUER"], "https://test.invalid/")
        security.limits.clear()
        self.client = self.enterContext(
            TestClient(app, base_url="https://localhost:3000", follow_redirects=False)
        )
        self.client.headers["origin"] = ORIGIN
        self.client.headers["host"] = "localhost:3000"
        self.dispatch = pool("DISPATCH")
        self.worker = pool("WORKER")
        self.addCleanup(self.dispatch.dispose)
        self.addCleanup(self.worker.dispose)

    def login(self, sub, **overrides):
        r = self.client.get(BASE + "/auth/login")
        self.assertEqual(r.status_code, 302, r.text)
        query = parse_qs(urlparse(r.headers["location"]).query)
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.tx = self.client.cookies["dsa_oidc"]
        self.params = {"code": "example", "state": query["state"][0]}
        now = int(time.time())
        claims = {
            "iss": "https://test.invalid/",
            "sub": sub,
            "aud": "synthetic",
            "iat": now,
            "auth_time": now,
            "exp": now + 60,
            "nonce": query["nonce"][0],
            "email": "same@example.org",
            "email_verified": True,
        }
        claims.update(overrides)

        def exchange(url, data, **kwargs):
            self.assertEqual(
                security.encode(security.sha(data["code_verifier"])),
                query["code_challenge"][0],
            )
            return httpx.Response(
                200,
                request=httpx.Request("POST", url),
                json={
                    "id_token": jwt.encode(
                        claims, KEY, algorithm="RS256", headers={"kid": "test"}
                    )
                },
            )

        jwk = dict(
            json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key())), kid="test"
        )
        with (
            patch.object(httpx, "post", exchange),
            patch.object(
                httpx,
                "get",
                return_value=httpx.Response(
                    200,
                    request=httpx.Request("GET", "https://test.invalid"),
                    json={"keys": [jwk]},
                ),
            ),
        ):
            result = self.client.get(BASE + "/auth/callback", params=self.params)
        if overrides:
            return result
        self.assertEqual(result.status_code, 303, result.text)
        for flag in ("HttpOnly", "Secure", "SameSite=lax", "Path=/"):
            self.assertIn(flag, result.headers["set-cookie"])
        me = self.client.get(BASE + "/me")
        self.assertEqual(me.status_code, 200, me.text)
        self.assertEqual(me.headers["cache-control"], "no-store")
        self.client.headers["x-csrf-token"] = me.headers["x-csrf-token"]
        return me.json()["id"]

    def test_opt_in_local_demo(self):
        from backend.app.identity import local_demo_enabled

        with patch.dict(os.environ, {"AUTH0_ISSUER": "", "LOCAL_DEMO_LOGIN": "true"}):
            self.assertTrue(local_demo_enabled())
            response = self.client.get(BASE + "/auth/login")
            self.assertEqual(response.status_code, 303)
            self.assertIn(
                response.headers["location"], ("/onboarding/preferences", "/today")
            )
            me = self.client.get(BASE + "/me")
            self.assertEqual(me.status_code, 200)
            self.assertEqual(me.json()["email"], "learner@local-demo.invalid")
            with patch.dict(os.environ, {"APP_ENV": "staging"}):
                self.assertFalse(local_demo_enabled())
            with patch.dict(os.environ, {"LOCAL_DEMO_LOGIN": "false"}):
                self.assertEqual(self.client.get(BASE + "/auth/login").status_code, 503)
        self.assertFalse(local_demo_enabled())

    def test_role_guard(self):
        with patch.dict(
            os.environ,
            {"DSA_API_DATABASE_URL": os.environ["DSA_IDENTITY_DATABASE_URL"]},
        ):
            wrong = pool("API")
            self.addCleanup(wrong.dispose)
            with self.assertRaisesRegex(RuntimeError, "Unsafe database role"):
                wrong.connect()

    def test_bad_state_and_headers(self):
        c = self.client
        c.get(BASE + "/auth/login")
        with patch.object(httpx, "post") as exchange:
            self.assertEqual(
                c.get(
                    BASE + "/auth/callback",
                    params={"code": "dummy", "state": security.random_token()},
                ).status_code,
                400,
            )
            exchange.assert_not_called()
        self.login("headers")
        for name in ("origin", "x-csrf-token"):
            value = c.headers.pop(name)
            self.assertEqual(c.post(BASE + "/auth/logout").status_code, 403)
            c.headers[name] = value
        self.assertEqual(
            c.get(
                BASE + "/me", headers={"x-forwarded-host": "evil.invalid"}
            ).status_code,
            403,
        )
        self.assertEqual(
            c.get(
                BASE + "/me", headers={"Authorization": "Bearer invalid"}
            ).status_code,
            401,
        )
        self.assertEqual(
            c.patch(BASE + "/me", json={"display_name": "x"}).status_code, 428
        )

    def test_oidc(self):
        for url in ("//evil.example", "https://evil.example", "/a/../api", "/\\evil"):
            self.assertEqual(
                self.client.get(
                    BASE + "/auth/login", params={"return_to": url}
                ).status_code,
                400,
            )
        for overrides in (
            {"nonce": "wrong"},
            {"email_verified": False},
            {"exp": 1},
            {"iss": "https://unexpected.invalid/"},
            {"aud": "bad"},
            {"azp": "bad"},
        ):
            self.assertEqual(self.login("reject", **overrides).status_code, 400)
        self.assertEqual(self.client.get(BASE + "/auth/login").status_code, 429)
        security.limits.clear()
        self.login("replay")
        self.client.cookies.set("dsa_oidc", self.tx)
        self.assertEqual(
            self.client.get(BASE + "/auth/callback", params=self.params).status_code,
            400,
        )

    def test_session(self):
        c = self.client
        self.assertEqual(c.get(BASE + "/me").status_code, 401)
        uid = self.login("sessions")
        raw = c.cookies[SESSION]
        self.assertEqual(self.login("sessions"), uid)
        current = c.cookies[SESSION]
        self.assertNotEqual(current, raw)
        for headers in ({"origin": "https://evil.invalid"}, {"x-csrf-token": "bad"}):
            self.assertEqual(
                c.post(BASE + "/auth/logout", headers=headers).status_code, 403
            )
        self.assertEqual(c.post(BASE + "/auth/logout").status_code, 204)
        for value in (raw, current):
            self.assertEqual(
                c.get(
                    BASE + "/me", headers={"Cookie": "dsa_session=" + value}
                ).status_code,
                401,
            )
        for change in (
            "last_seen_at=now()-interval '25 hours'",
            "created_at=now()-interval '8 days',expires_at=now()-interval '1 day'",
        ):
            self.login("sessions")
            with app.state.engine.begin() as conn:
                bind(conn, uid)
                sql(conn, "update app_sessions set " + change)
            self.assertEqual(c.get(BASE + "/me").status_code, 401)

    def test_tenants(self):
        c = self.client
        uid = self.login("owner" + str(uuid4()))
        for invalid in (
            {},
            {"timezone": "Mars/Test"},
            {"target_retention": 0.99999},
            {"beta_metrics_enabled": 1},
            {"user_id": uid},
        ):
            self.assertEqual(
                c.patch(BASE + "/preferences", json=invalid).status_code, 422
            )
        headers = {"if-match": '"1"'}
        self.assertEqual(
            c.patch(
                BASE + "/preferences",
                json={"timezone": "Asia/Kolkata"},
                headers=headers,
            ).status_code,
            200,
        )
        self.assertEqual(
            c.patch(
                BASE + "/preferences", json={"timezone": "UTC"}, headers=headers
            ).status_code,
            412,
        )
        self.assertEqual(
            c.patch(
                BASE + "/me", json={"display_name": "Owner"}, headers=headers
            ).status_code,
            200,
        )
        c.headers["Idempotency-Key"] = str(uuid4())

        def create():
            res = c.post(BASE + "/exports", json={"format": "json_v1"})
            self.assertEqual(res.status_code, 202, res.text)
            return res.json()

        result = create()
        self.assertEqual(create(), result)
        path = BASE + "/exports/" + result["export_id"]
        self.assertEqual(c.get(path + "/download").status_code, 409)
        self.assertTrue(worker.tick(self.dispatch, self.worker, "export"))
        doc = c.get(path + "/download")
        self.assertEqual(doc.status_code, 200, doc.text)
        self.assertEqual(doc.json()["user"]["id"], uid)
        self.assertNotIn("token_digest", doc.text)
        with app.state.engine.begin() as conn:
            bind(conn, uid)
            self.assertEqual(
                sql(conn, "select count(*) from preference_changes").scalar(), 1
            )
            sql(conn, "update exports set expires_at=now()-interval '1 second'")
        self.assertEqual(c.get(path + "/download").status_code, 410)
        worker.expire(self.dispatch, self.worker)
        with self.assertRaises(FileNotFoundError):
            worker.storage.read(uid + "/" + result["export_id"] + ".json")
        other = self.login("other" + str(uuid4()))
        self.assertNotEqual(uid, other)
        self.assertEqual(c.get(BASE + "/preferences").json()["timezone"], "UTC")
        for suffix in ("", "/download"):
            self.assertEqual(c.get(path + suffix).status_code, 404)
        self.assertEqual(c.get(BASE + "/exports").json()["items"], [])
        with app.state.engine.begin() as conn:
            self.assertEqual(sql(conn, "select count(*) from users").scalar(), 0)
            bind(conn, other)
            self.assertEqual(
                sql(
                    conn,
                    "update preferences set timezone='UTC' where user_id=:uid",
                    uid=uid,
                ).rowcount,
                0,
            )

    def test_deletion(self):
        c = self.client
        uid = self.login("delete" + str(uuid4()))
        c.headers["Idempotency-Key"] = str(uuid4())

        def delete():
            return c.request("DELETE", BASE + "/account", json={"confirm": True})

        recent = c.cookies["dsa_recent"]
        c.cookies.delete("dsa_recent")
        self.assertEqual(delete().status_code, 403)
        c.cookies.set("dsa_recent", recent)
        with patch.object(worker.storage, "record", side_effect=OSError):
            self.assertEqual(delete().status_code, 503)
        self.assertEqual(c.get(BASE + "/me").status_code, 200)
        result = delete()
        self.assertEqual(result.status_code, 202, result.text)
        self.assertEqual(c.get(BASE + "/me").status_code, 401)
        status = BASE + "/account/deletion-status"
        self.assertEqual(c.get(status).status_code, 401)
        c.headers["Authorization"] = "Bearer " + result.json()["status_receipt"]
        self.assertEqual(c.get(status).json(), {"status": "accepted"})
        with patch.object(worker, "remove_identity") as remove:
            self.assertTrue(
                worker.tick(self.dispatch, app.state.receipts, "account_delete")
            )
            remove.assert_called_once()
        self.assertEqual(c.get(status).json(), {"status": "completed"})
        with app.state.engine.begin() as conn:
            bind(conn, uid)
            self.assertEqual(sql(conn, "select count(*) from users").scalar(), 0)

    def test_interrupted_acceptance(self):
        c = self.client
        self.login("interrupted" + str(uuid4()))
        c.headers["Idempotency-Key"] = str(uuid4())
        with patch.object(worker.storage, "record", side_effect=[None, OSError()]):
            result = c.request("DELETE", BASE + "/account", json={"confirm": True})
        self.assertEqual(result.status_code, 503)
        self.assertEqual(c.get(BASE + "/me").status_code, 401)
        with (
            patch.object(worker, "remove_identity"),
            patch.object(worker.storage, "record") as record,
        ):
            self.assertTrue(
                worker.tick(self.dispatch, app.state.receipts, "account_delete")
            )
            self.assertEqual(
                [call.args[1] for call in record.call_args_list],
                ["accepted", "completed"],
            )
