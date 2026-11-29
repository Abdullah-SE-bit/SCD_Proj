"""The model behind one function, ask(messages, run_id) -> (reply, model name). Today it is the hosted model, reached
through M5 so the key stays there; M10's served model replaces `hosted` later without touching the scoring."""

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from scd_scorer.scoring import Ask, Unavailable

MAX_TOKENS = 2000  # a reasoning model spends most of it before the answer starts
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
        return error.code, {}
    except (OSError, ValueError) as error:
        raise Unavailable(f"tool layer unreachable: {type(error).__name__}") from None


def hosted(base: str, send: Send = http_post) -> Ask:
    url = base.rstrip("/") + "/llm"

    def ask(messages: list[dict[str, str]], run_id: str) -> tuple[str, str]:
        status, answer = send(url, {"messages": messages, "max_tokens": MAX_TOKENS, "temperature": 0, "json": True,
                                    "run_id": run_id}, run_id)
        if status != 200 or not isinstance(answer.get("content"), str):
            raise Unavailable(f"the model route answered {status}")
        return answer["content"], str(answer.get("model") or "")

    return ask
