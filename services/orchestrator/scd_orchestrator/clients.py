"""Calls to the other services, each with a time limit and a bounded number of retries (M03-002, CMN-001)."""

import http.client
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

Send = Callable[[str, str, bytes | None, dict[str, str], float], tuple[int, Any]]


class Unavailable(Exception):
    pass


def send_http(method: str, url: str, data: bytes | None, headers: dict[str, str], timeout: float) -> tuple[int, Any]:
    if not url.startswith(("http://", "https://")):
        raise ValueError("a service address starts with http:// or https://")
    request = urllib.request.Request(url, data, headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:  # nosec B310
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, {}


class Client:
    def __init__(self, base: str, timeout: float, retries: int = 2, send: Send = send_http,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.base = base.rstrip("/")
        self.timeout, self.retries, self.send, self.sleep = timeout, retries, send, sleep

    def __call__(self, path: str, body: Any = None, run_id: str = "", method: str = "POST") -> tuple[int, Any]:
        """(status, answer) for anything below 500. Unreachable, too slow or 5xx is tried again, then Unavailable."""
        data = None if body is None else json.dumps(body).encode()
        headers = {"Content-Type": "application/json", "X-Run-Id": run_id}
        why = ""
        for attempt in range(self.retries + 1):
            if attempt:
                self.sleep(0.5 * 2 ** (attempt - 1))
            try:
                status, answer = self.send(method, self.base + path, data, headers, self.timeout)
            except (OSError, ValueError, http.client.HTTPException) as error:
                why = type(error).__name__
                continue
            if status < 500:
                return status, answer
            why = f"status {status}"
        raise Unavailable(f"{why} after {self.retries + 1} attempts")
