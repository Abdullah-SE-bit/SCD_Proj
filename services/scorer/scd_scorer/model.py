"""The model behind one function, ask(messages, run_id) -> (reply, model name). Today it is the hosted model, reached
through M5 so the key stays there; M10's served model replaces `hosted` later without touching the scoring."""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from scd_scorer.base import log
from scd_scorer.scoring import Ask, Unavailable

MAX_TOKENS = 2000  # a reasoning model spends most of it before the answer starts
# One wait and one repeat: one question, with M5's own waits, fits the 150 s the validators give a score. A score
# asked twice (an invalid first reply) can take about 300 s; the validators then report the dimension unavailable.
MAX_WAIT_SECONDS = 30.0
Send = Callable[[str, dict[str, Any], str], tuple[int, dict[str, Any]]]


def http_post(url: str, body: dict[str, Any], run_id: str) -> tuple[int, dict[str, Any]]:
    if not url.startswith(("http://", "https://")):
        raise Unavailable("the tool layer address starts with http:// or https://")
    headers = {"Content-Type": "application/json", "X-Run-Id": run_id}
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:  # nosec B310
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, {}
    except (OSError, ValueError) as error:
        raise Unavailable(f"tool layer unreachable: {type(error).__name__}") from None


def pause_asked(answer: Any) -> float | None:
    """The seconds a rate-limited call says to wait, if it says and the wait is short enough."""
    try:
        seconds = float(answer["retry_after"])
    except (KeyError, TypeError, ValueError):
        return None
    return max(seconds, 1.0) if 0 <= seconds <= MAX_WAIT_SECONDS else None


def hosted(base: str, send: Send = http_post, sleep: Callable[[float], None] = time.sleep) -> Ask:
    url = base.rstrip("/") + "/llm"

    def ask(messages: list[dict[str, str]], run_id: str) -> tuple[str, str]:
        body = {"messages": messages, "max_tokens": MAX_TOKENS, "temperature": 0, "json": True, "run_id": run_id}
        status, answer = send(url, body, run_id)
        pause = pause_asked(answer) if status == 502 else None
        if pause is not None:  # M5 already waited as long as it may; four scorers share one per-minute limit
            log(service="scorer", run_id=run_id, event="waiting_for_model", seconds=pause)
            sleep(pause)
            status, answer = send(url, body, run_id)
        if status != 200 or not isinstance(answer.get("content"), str):
            raise Unavailable(f"the model route answered {status}")
        return answer["content"], str(answer.get("model") or "")

    return ask
