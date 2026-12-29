"""Process durable jobs on demand in a sleeping, single-instance personal host."""

import logging
import threading
import time

from . import processing, worker
from .security import pool

log = logging.getLogger(__name__)


class PersonalJobs:
    def __init__(self):
        self.pending = threading.Event()
        self.stopping = threading.Event()
        self.lock = threading.Lock()
        self.last_requested = -float("inf")
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def request(self, immediate=False):
        with self.lock:
            now = time.monotonic()
            if immediate or now - self.last_requested >= 15:
                self.last_requested = now
                self.pending.set()

    def close(self):
        self.stopping.set()
        self.pending.set()
        self.thread.join(timeout=5)

    def run(self):
        dispatch, jobs, deletion = pool("DISPATCH"), pool("WORKER"), pool("DELETION")
        last_maintenance = -float("inf")
        last_sweep = -float("inf")
        try:
            while not self.stopping.is_set():
                self.pending.wait()
                self.pending.clear()
                if self.stopping.is_set():
                    break
                try:
                    now = time.monotonic()
                    if now - last_maintenance >= 60:
                        processing.maintain(dispatch, jobs)
                        worker.expire(dispatch, jobs)
                        last_maintenance = now
                    if now - last_sweep >= 3600:
                        processing.sweep_orphans(jobs)
                        last_sweep = now
                    # Continue draining while work is ready. The original
                    # database leases and checkpoints protect interrupted jobs.
                    while not self.stopping.is_set():
                        worked = False
                        for kind in ("sync", "bulk_import", "export", "account_delete"):
                            engine = deletion if kind == "account_delete" else jobs
                            worked = worker.tick(dispatch, engine, kind) or worked
                        if not worked:
                            break
                except Exception as exc:
                    log.warning("Personal worker deferred: %s", type(exc).__name__)
        finally:
            dispatch.dispose()
            jobs.dispose()
            deletion.dispose()
