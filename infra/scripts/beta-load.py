"""Synthetic local API exercise. No tokens or record data in output."""

import asyncio
from collections import Counter, defaultdict
import os
import time
from uuid import UUID, uuid4
import httpx
from backend.app import security as sec, eligibility

assert (
    os.environ["APP_ENV"] == "local"
    and os.environ["AUTH0_ISSUER"] == "https://test.invalid/"
)
api = sec.pool("API")
identity = sec.pool("IDENTITY")
learners = []
for n in range(1, 201):
    uid = UUID(f"aaaaaaaa-0000-4000-8000-{n:012}")
    token = sec.random_token()
    with identity.begin() as c:
        sec.bind(c, uid)
        sec.sql(
            c,
            "insert into app_sessions(user_id,token_digest,csrf_secret_digest,expires_at) values(:uid,:token,:csrf,now()+interval '1 day')",
            uid=uid,
            token=sec.digest(token),
            csrf=sec.sha(sec.csrf(token)),
        )
    with api.begin() as c:
        sec.bind(c, uid)
        pids = (
            sec.sql(c, "select id from user_problems order by id limit 30")
            .scalars()
            .all()
        )
        for pid in pids:
            sec.sql(
                c, "update user_problems set status='solved' where id=:pid", pid=pid
            )
            eligibility.transition(c, pid)
    learners.append((token, pids))
print("prepared", len(learners), "active learners, 6000 eligible problems")
times = defaultdict(list)
statuses = Counter()


async def batch(client, entry, offset):
    token, pids = entry
    headers = {
        "host": "localhost:3000",
        "origin": "http://localhost:3000",
        "cookie": sec.SESSION + "=" + token,
        "x-csrf-token": sec.csrf(token),
    }

    async def request(path, body=None):
        t = time.monotonic()
        try:
            r = await client.request(
                "POST" if body else "GET",
                sec.BASE + path,
                headers={**headers, "idempotency-key": str(uuid4())},
                json=body,
            )
            status = r.status_code
        except httpx.HTTPError:
            status = 0
        group = "/complete" if path.endswith("/complete") else path
        times[group].append((time.monotonic() - t) * 1000)
        statuses[group, status] += 1
        if 200 <= status < 300:
            return r.json()

    for path in ["/me", "/problems?limit=20", "/reviews/due", "/dashboard", "/mastery/summary"]:
        await request(path)
    for pid in pids[offset : offset + 5]:
        s = await request("/review-sessions", dict(problem_id=str(pid)))
        if s:
            await request(
                "/review-sessions/" + s["id"] + "/complete",
                dict(grade="good", independent_recall=True),
            )


async def run():
    async with httpx.AsyncClient(
        base_url="http://127.0.0.1:10000", timeout=30, trust_env=False
    ) as client:
        for offset in range(0, 30, 5):
            start = time.monotonic()
            for i in range(0, 200, 50):
                await asyncio.gather(
                    *(batch(client, x, offset) for x in learners[i : i + 50])
                )
            print(
                "round",
                offset // 5 + 1,
                round(time.monotonic() - start, 2),
                "s",
                dict(statuses),
            )
            # Keep the real 20-write/minute limiter enabled.
            if offset < 25:
                await asyncio.sleep(max(0, 31 - (time.monotonic() - start)))
    for path, values in times.items():
        print(
            path,
            len(values),
            "p50/p95/p99 ms",
            *[
                round(sorted(values)[int(len(values) * p)], 1)
                for p in (0.5, 0.95, 0.99)
            ],
        )
    if statuses["/complete", 200] != 6000 or any(
        status >= 400 or not status for _, status in statuses
    ):
        raise SystemExit("Load errors")


asyncio.run(run())
