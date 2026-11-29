"""Send trace records to M13 without ever slowing or failing the work being traced (ARC-006, OPS-001).

Copied into every service; tests/unit/test_trace.py keeps the copies identical. TRACE_URL turns sending on. Records
wait in a bounded queue that a background thread empties; when it is full or M13 is unreachable, records are dropped
and counted. Secrets are removed before anything leaves the process.
"""

import datetime
import json
import os
import queue
import re
import secrets
import threading
import time
import urllib.request
from collections.abc import Callable
from typing import Any

SECRET = re.compile(r"password|secret|authorization|api[-_]?key|(^|_)token$|^hash$|cookie", re.I)
MAX_FIELD = 200_000  # characters of JSON; a larger value is replaced by a note and cannot be replayed
QUEUE = 1000


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: "<redacted>" if SECRET.search(str(k)) else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


def bounded(value: Any) -> Any:
    text = json.dumps(redact(value), default=str)
    return json.loads(text) if len(text) <= MAX_FIELD else {"truncated": True, "characters": len(text)}


def post(url: str, record: dict[str, Any]) -> None:
    request = urllib.request.Request(url, json.dumps(record).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=3) as reply:  # nosec B310
        reply.read()


class Tracer:
    def __init__(self, agent: str, url: str | None = None,
                 send: Callable[[str, dict[str, Any]], None] = post) -> None:
        base = url if url is not None else os.environ.get("TRACE_URL", "")
        self.agent, self.send = agent, send
        self.url = base.rstrip("/") + "/trace" if base else ""
        self.queue: queue.Queue[dict[str, Any]] = queue.Queue(QUEUE)
        self.dropped = 0
        self.worker: threading.Thread | None = None
        self.lock = threading.Lock()

    def record(self, run_id: str, kind: str, tool: str | None = None, input: Any = None, output: Any = None, *,
               started: float | None = None, tokens_in: int = 0, tokens_out: int = 0, cost_usd: float = 0.0,
               retries: int = 0, model: str | None = None, cache_hit: bool = False, error: str | None = None,
               parent_step: int | None = None) -> int:
        """Queue one record and return its step id, which a following step may name as its parent.

        `started` is a time.monotonic() value taken before the step. Never raises.
        """
        step_id = secrets.randbits(48)  # unique without asking anyone, so services need no shared counter
        if not self.url:
            return step_id
        try:
            document = {
                "run_id": re.sub(r"[^A-Za-z0-9_-]", "_", run_id)[:80] or "unknown", "step_id": step_id,
                "parent_step": parent_step, "agent": self.agent, "kind": kind, "tool": tool, "input": bounded(input),
                "output": bounded(output), "tokens_in": max(0, int(tokens_in)),
                "tokens_out": max(0, int(tokens_out)), "cost_usd": max(0.0, float(cost_usd)),
                "latency_ms": round((time.monotonic() - started) * 1000, 1) if started is not None else 0.0,
                "retries": retries, "model": model, "cache_hit": cache_hit, "error": error,
                "ts": datetime.datetime.now(datetime.UTC).isoformat(timespec="microseconds"),
            }
            self.queue.put_nowait(document)
            self._start()
        except Exception:  # tracing must never break the traced work
            self.dropped += 1
        return step_id

    def _start(self) -> None:
        with self.lock:
            if self.worker is None or not self.worker.is_alive():
                self.worker = threading.Thread(target=self._drain, daemon=True)
                self.worker.start()

    def _drain(self) -> None:
        while True:
            document = self.queue.get()
            try:
                self.send(self.url, document)
            except Exception:
                self.dropped += 1
            finally:
                self.queue.task_done()

    def flush(self, seconds: float = 5.0) -> bool:
        """Wait until everything queued has been handled; for jobs that are about to exit."""
        deadline = time.monotonic() + seconds
        while self.queue.unfinished_tasks:
            if time.monotonic() > deadline:
                return False
            time.sleep(0.01)
        return True
