"""Render service commands. The deletion service runs with separate credentials."""

import json
import os
import signal
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import processing, worker
from .security import pool


def serve(kinds):
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    dispatch = pool("DISPATCH", 2)
    db = pool("DELETION" if kinds == ["account_delete"] else "WORKER", len(kinds))

    def consume(kind):
        heartbeat = 0
        while not stop.is_set():
            try:
                if time.monotonic() >= heartbeat:
                    print(json.dumps({"heartbeat": kind}), flush=True)
                    heartbeat = time.monotonic() + 30
                if not worker.tick(dispatch, db, kind):
                    stop.wait(3)
            except Exception as exc:  # noqa: BLE001 - supervise independent queues without logging private payloads
                print(
                    json.dumps({"worker": kind, "error": type(exc).__name__}),
                    flush=True,
                )
                stop.wait(5)

    with ThreadPoolExecutor(max_workers=len(kinds)) as executor:
        list(executor.map(consume, kinds))


def main(command):
    if command == "jobs":
        serve(
            ["bulk_import", "export"]
            + (["sync"] if os.getenv("CODEFORCES_ENABLED") == "true" else [])
        )
    elif command == "deletion":
        serve(["account_delete"])
    elif command == "discover":
        dispatch, db = pool("DISPATCH"), pool("WORKER")
        processing.maintain(dispatch, db)
        worker.expire(dispatch, db)
    elif command == "sweep":
        processing.sweep_orphans(pool("WORKER"))
    else:
        raise ValueError("Unknown service command")


if __name__ == "__main__":
    main(sys.argv[1])
