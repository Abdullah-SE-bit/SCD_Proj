"""The models behind one function, ask(messages, run_id) -> (reply, model name): the fine-tuned model M10's model
server serves, and the hosted model it falls back to, reached through M5 so the key stays there (M10-004, FT-008)."""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from scd_scorer import scoring
from scd_scorer.base import log
from scd_scorer.scoring import Ask, Unavailable
from scd_scorer.trace import Tracer

MAX_TOKENS = 2000  # a reasoning model spends most of it before the answer starts
# One wait and one repeat: one question, with M5's own waits, fits the 150 s the validators give a score. A score
# asked twice (an invalid first reply) can take about 300 s; the validators then report the dimension unavailable.
MAX_WAIT_SECONDS = 30.0
SERVED_MAX_TOKENS = 400  # the fine-tuned model answers with one short JSON object
# The model server answers one request at a time, so a score may wait behind five others. This leaves the fallback
# 20 s of the 150 s the validators give a score.
SERVED_TIMEOUT = 130.0
Send = Callable[[str, dict[str, Any], str], tuple[int, dict[str, Any]]]


def http_post(url: str, body: dict[str, Any], run_id: str, timeout: float = 60) -> tuple[int, dict[str, Any]]:
    if not url.startswith(("http://", "https://")):
        raise Unavailable("the tool layer address starts with http:// or https://")
    headers = {"Content-Type": "application/json", "X-Run-Id": run_id}
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:  # nosec B310
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, {}
    except (OSError, ValueError) as error:
        raise Unavailable(f"{url.split('/')[2]} unreachable: {type(error).__name__}") from None


def served_post(url: str, body: dict[str, Any], run_id: str) -> tuple[int, dict[str, Any]]:
    return http_post(url, body, run_id, SERVED_TIMEOUT)


def served(base: str, tracer: Tracer, send: Send = served_post) -> Ask:
    """The model server's OpenAI-style chat route. Its calls are traced here; M5 traces the hosted ones."""
    url = base.rstrip("/") + "/v1/chat/completions"

    def ask(messages: list[dict[str, str]], run_id: str) -> tuple[str, str]:
        started = time.monotonic()
        status, answer = send(url, {"messages": messages, "max_tokens": SERVED_MAX_TOKENS, "temperature": 0}, run_id)
        try:
            content, name = answer["choices"][0]["message"]["content"], str(answer["model"])
            if status != 200 or not isinstance(content, str):
                raise Unavailable(f"the model server answered {status}")
        except (KeyError, IndexError, TypeError):
            raise Unavailable(f"the model server answered {status}") from None
        used = answer.get("usage") or {}
        tracer.record(run_id, "llm_call", "model-server", {"messages": messages}, {"content": content},
                      started=started, tokens_in=used.get("prompt_tokens") or 0,
                      tokens_out=used.get("completion_tokens") or 0, model=name)
        return content, name

    return ask


def own_abstention(reply: str, dimension: str) -> bool:
    try:
        scoring.read(reply, dimension, set())
    except scoring.Abstain:
        return True
    except ValueError:
        pass
    return False


def with_fallback(body: dict[str, Any], first: Ask, fallback: Ask, run_id: str, tracer: Tracer) -> dict[str, Any]:
    """The served model's score. The hosted model scores instead, and this is logged, when the served one cannot be
    reached or its reply is still invalid after one retry. The served model's own abstention stands."""
    replies: list[str] = []

    def tried(messages: list[dict[str, str]], run: str) -> tuple[str, str]:
        reply, name = first(messages, run)
        replies.append(reply)
        return reply, name

    try:
        return scoring.score(body, tried, run_id)
    except Unavailable as error:
        why = str(error)
    except scoring.Abstain:
        if not replies or own_abstention(replies[-1], body["rubric"]["dimension"]):
            raise
        why = "the reply was invalid twice"
    asked = {"dimension": body["rubric"]["dimension"]}
    log(service="scorer", run_id=run_id, event="fallback", reason=why, **asked)
    tracer.record(run_id, "tool_call", "fallback", asked, {"reason": why})  # not a decision: nothing to replay
    return scoring.score(body, fallback, run_id)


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
