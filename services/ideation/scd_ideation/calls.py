"""What M8 asks of others: the hosted model through M5, niches from M7, evidence from M6, claim checks from M12."""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from scd_ideation.base import log

MAX_TOKENS = 2000  # the model's reasoning counts towards this; M5 allows at most 2048
TIMEOUT = {"llm": 55, "search": 60, "niches": 30, "check": 120}  # M5 and M12 may wait out a rate limit
# A debate can wait longer for the model than M5 does, which a student's scoring request cannot.
MAX_WAITS, MAX_WAIT_SECONDS = 4, 300.0

Send = Callable[[str, str, Any, str, float], tuple[int, Any]]  # method, url, body, run id, timeout
Check = Callable[[Any], Any]


class Unavailable(Exception):
    """A service M8 needs cannot answer; the debate stops instead of going on without it."""


def send_http(method: str, url: str, body: Any, run_id: str, timeout: float) -> tuple[int, Any]:
    if not url.startswith(("http://", "https://")):
        raise ValueError("a service address starts with http:// or https://")
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json", "X-Run-Id": run_id}
    request = urllib.request.Request(url, data, headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:  # nosec B310
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, None


def pause_asked(answer: Any) -> float | None:
    """The seconds a refused model call says to wait, if it says."""
    try:
        seconds = float(answer["retry_after"])
    except (KeyError, TypeError, ValueError):
        return None
    return max(seconds, 1.0) if 0 <= seconds <= MAX_WAIT_SECONDS else None


class Others:
    def __init__(self, tools: str, analyst: str, kb: str, critic: str, send: Send = send_http,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.urls = {"llm": tools.rstrip("/") + "/llm", "niches": analyst.rstrip("/") + "/niches",
                     "search": kb.rstrip("/") + "/search", "check": critic.rstrip("/") + "/check"}
        self.send, self.sleep = send, sleep

    def call(self, name: str, body: Any, run_id: str, method: str = "POST") -> Any:
        waited = 0.0
        for attempt in range(MAX_WAITS + 1):
            try:
                status, answer = self.send(method, self.urls[name], body, run_id, TIMEOUT[name])
            except (OSError, ValueError) as error:
                raise Unavailable(f"{name} is unreachable ({type(error).__name__})") from None
            if status == 200:
                return answer
            pause = pause_asked(answer) if name == "llm" and status == 502 else None
            if pause is None or attempt == MAX_WAITS or waited + pause > MAX_WAIT_SECONDS:
                break
            log(service="ideation", run_id=run_id, event="waiting_for_model", seconds=pause)
            self.sleep(pause)
            waited += pause
        raise Unavailable(f"{name} answered {status}")

    def niches(self, run_id: str) -> dict[str, Any]:
        """M7's niche map: `as_of` and `niches`."""
        return dict(self.call("niches", None, run_id, "GET"))

    def search(self, text: str, run_id: str) -> list[dict[str, str]]:
        return list(self.call("search", {"query": text[:500]}, run_id))

    def supported(self, claims: list[dict[str, Any]], evidence: list[dict[str, str]], run_id: str) -> set[str]:
        """The claim ids M12 finds supported by their evidence."""
        answer = self.call("check", {"claims": claims, "evidence": evidence}, run_id)
        return {result["claim_id"] for result in answer["results"] if result["supported"] is True}

    def ask(self, system: str, data: dict[str, Any], check: Check, run_id: str) -> Any:
        """One role's answer: JSON that passes `check`, asked a second time if it does not. Never a made-up one."""
        first = [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(data)}]
        sent = first
        for attempt in (1, 2):
            reply = self.call("llm", {"messages": sent, "max_tokens": MAX_TOKENS, "temperature": 0.7 if attempt == 1
                                      else 0, "json": True, "run_id": run_id}, run_id)
            try:
                text = str(reply["content"]).strip()
                if text.startswith("```"):
                    text = text.strip("`").removeprefix("json")
                return check(json.loads(text))
            except (ValueError, KeyError, TypeError) as error:
                log(service="ideation", run_id=run_id, attempt=attempt, refused=str(error)[:200])
                sent = [*first, {"role": "user", "content": f"The previous reply was refused: {str(error)[:200]}. "
                                                            "Reply again with one valid JSON object."}]
        raise Unavailable("the model gave no valid answer in 2 attempts")
