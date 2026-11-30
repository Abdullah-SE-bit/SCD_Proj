"""POST /llm: the hosted model through M5, so the key stays here and no other module needs the internet.

Providers are OpenAI-compatible: Groq by default, Google for Gemini models. Each has its own key, and
the model's name decides which is used, so a key is never sent to the other provider. Every call is counted against a
budget per run and per day, reserved before the call so parallel callers cannot overshoot. The answer is untrusted
data for the caller.
When the provider's rate limit refuses a call and says how long to wait, M5 waits and asks again, a bounded number of
times, so callers that arrive together are not turned away.

The day's count is kept in the file BUDGET_FILE names, so a restart does not hand out a new day's budget. Without the
setting it is in memory only.

ponytail: one JSON file, no lock between processes (one replica; two overlap briefly during a rolling update); run
budgets stay in memory. Use a shared store if M5 is scaled.
"""

import contextlib
import datetime
import json
import logging
import math
import os
import re
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import SplitResult, urlsplit

from scd_tools import policy, runs, transport

DEFAULT_BASE = "https://api.groq.com/openai/v1"
PROVIDERS = ("api.groq.com",)  # the hosts HOSTED_LLM_BASE_URL may name
GOOGLE_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"  # fixed: no setting redirects this key
GOOGLE_MODELS = "gemini-"  # name prefix
MAX_OUTPUT, MAX_PROMPT_CHARS = 2048, 60_000
RETRY_OUTPUT = 4096  # the allowance of the one repeat after a cut-off JSON answer; callers still ask for MAX_OUTPUT
CONFIG = runs.load()
RUN_CAP, DAY_CAP = CONFIG["hard"]["tokens"], CONFIG["per_day"]["tokens"]
PRICE = CONFIG["price_usd_per_1k_tokens"]
ROLES = ("system", "user", "assistant")
# A caller may name one of these instead of the configured model. Both providers list limits per model (2026-11-30).
# qwen is a preview model on Groq. The project's own daily budget covers all models together.
MODELS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b",
          "gemini-3.5-flash-lite", "gemini-3.1-flash-lite")
# One call's waits for the provider's rate limit. The scorer gives M5 60 seconds, so the waits stay below that.
MAX_TRIES, MAX_WAIT_SECONDS = 6, 40.0


class Invalid(ValueError):
    pass


class Unavailable(Exception):
    """No provider is configured."""


class OverBudget(Exception):
    pass


class ProviderError(Exception):
    def __init__(self, message: str, retry_after: str | None = None, status: int | None = None) -> None:
        super().__init__(message)
        self.retry_after, self.status = retry_after, status


def asked_wait(reply: Any) -> str | None:
    """How long a refusal says to wait: the retry-after header, or for Google a retryDelay in the body, rounded down
    there, so a second is added. Only this number leaves the body."""
    header = reply.headers.get("retry-after")
    if header or reply.status != 429:
        return header
    found = re.search(rb'"retryDelay"\s*:\s*"(\d{1,9})(?:\.\d+)?s"', reply.body)
    return str(int(found[1]) + 1) if found else None


def pause_for(error: ProviderError) -> float | None:
    """Seconds to wait before asking again, only for a rate limit that names them."""
    try:
        seconds = float(error.retry_after or "")
    except ValueError:
        return None
    return max(seconds, 1.0) if error.status == 429 and math.isfinite(seconds) and seconds >= 0 else None


class Budget:
    def __init__(self, run_cap: int, day_cap: int, today: Any = None, store: str | None = None) -> None:
        self.run_cap, self.day_cap = run_cap, day_cap
        self.store = Path(store) if store else None
        self.today = today or (lambda: datetime.datetime.now(datetime.UTC).date())
        self.day, self.day_used = self.today(), 0
        self.runs: dict[str, int] = {}
        self.lock = threading.Lock()

    def reserve(self, run_id: str, tokens: int) -> None:
        with self.lock:
            if self.today() != self.day:
                self.day, self.day_used, self.runs = self.today(), 0, {}
            self._load()
            if self.runs.get(run_id, 0) + tokens > self.run_cap:
                raise OverBudget(f"run token budget of {self.run_cap} would be exceeded")
            if self.day_used + tokens > self.day_cap:
                raise OverBudget(f"daily token budget of {self.day_cap} would be exceeded")
            self.day_used += tokens
            try:
                self._save()
            except OSError:
                self.day_used -= tokens
                raise OverBudget("the daily token count cannot be saved") from None
            self.runs[run_id] = self.runs.get(run_id, 0) + tokens

    def settle(self, run_id: str, reserved: int, used: int) -> int:
        """Replace a reservation with what the call really used."""
        with self.lock:
            self.runs[run_id] = max(0, self.runs.get(run_id, 0) - reserved + used)
            self._load()
            self.day_used = max(0, self.day_used - reserved + used)
            try:
                self._save()
            except OSError:  # the answer is already paid for; the file still counts the reservation
                logging.getLogger(__name__).error("the daily token count was not saved")
            return self.runs[run_id]

    def _load(self) -> None:
        """Take the day's count from the file. A file that cannot be read counts as a spent day, then is replaced."""
        if self.store is None:
            return
        try:
            saved = json.loads(self.store.read_text("utf-8"))
            day, tokens = str(saved["day"]), int(saved["tokens"])
            if tokens < 0:
                raise ValueError("negative count")
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError):
            logging.getLogger(__name__).error("the daily token count is unreadable; today counts as spent")
            self.day_used = self.day_cap
            with contextlib.suppress(OSError):
                self._save()
            return
        self.day_used = tokens if day == str(self.day) else 0

    def _save(self) -> None:
        if self.store is None:
            return
        new = self.store.with_name(self.store.name + ".new")
        new.write_text(json.dumps({"day": str(self.day), "tokens": self.day_used}), "utf-8")
        new.replace(self.store)



def check_request(body: dict[str, Any]) -> dict[str, Any]:
    messages = body.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= 50 or not all(
            isinstance(m, dict) and m.get("role") in ROLES and isinstance(m.get("content"), str) for m in messages):
        raise Invalid("messages must be a list of role and content")
    if sum(len(m["content"]) for m in messages) > MAX_PROMPT_CHARS:
        raise Invalid(f"messages exceed {MAX_PROMPT_CHARS} characters")
    max_tokens = body.get("max_tokens", 512)
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= MAX_OUTPUT:
        raise Invalid(f"max_tokens must be 1 to {MAX_OUTPUT}")
    temperature = body.get("temperature", 0)
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not 0 <= temperature <= 2:
        raise Invalid("temperature must be 0 to 2")
    request: dict[str, Any] = {"messages": [{"role": m["role"], "content": m["content"]} for m in messages],
                               "max_tokens": max_tokens, "temperature": temperature}
    if body.get("json") is True:
        request["response_format"] = {"type": "json_object"}
    if body.get("model") is not None:
        if body["model"] not in MODELS:
            raise Invalid(f"model must be one of {', '.join(MODELS)}")
        request["model"] = body["model"]
    return request


class Proxy:
    def __init__(self, send: Any = transport.send, resolver: policy.Resolver = policy.resolve,
                 env: dict[str, str] | None = None, budget: Budget | None = None,
                 caps: runs.RunCaps | None = None, price: dict[str, float] | None = None,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.send, self.resolver, self.sleep = send, resolver, sleep
        self.env = os.environ if env is None else env
        self.budget = budget or Budget(RUN_CAP, DAY_CAP, store=self.env.get("BUDGET_FILE"))
        self.caps = caps or runs.RunCaps(CONFIG["hard"]["pages"], CONFIG["hard"]["cost_usd"])
        self.price = price or PRICE

    def complete(self, body: dict[str, Any], run_id: str) -> dict[str, Any]:
        request = check_request(body)
        run_id = body["run_id"] if isinstance(body.get("run_id"), str) and body["run_id"] else run_id
        model = request.get("model") or self.env.get("HOSTED_LLM_MODEL", "")
        key, base = self._provider(model)
        prompt = sum(len(m["content"]) for m in request["messages"]) // 3
        reserved = self._reserve(run_id, prompt, request["max_tokens"])
        host, path = str(base.hostname), base.path.rstrip("/") + "/chat/completions"
        payload = {"model": model, **request}
        used = 0
        try:
            try:
                answer = self._patiently(host, path, key, payload)
            except ProviderError as error:
                if error.status != 400 or "response_format" not in payload:
                    raise
                # In JSON mode the provider answers 400 when the output limit cuts the answer off, and the model's
                # reasoning counts towards that limit. Asked once more with room for it; the lost answer is charged.
                used = reserved
                reserved += self._reserve(run_id, prompt, RETRY_OUTPUT)
                answer = self._patiently(host, path, key, {**payload, "max_tokens": RETRY_OUTPUT})
            content = answer["choices"][0]["message"]["content"]
            usage = answer.get("usage") or {}
            used += int(usage.get("total_tokens") or reserved - used)  # unknown usage is charged in full
        except (KeyError, IndexError, TypeError, ValueError):
            used = reserved
            raise ProviderError("the provider answer was not understood") from None
        finally:
            total = self.budget.settle(run_id, reserved, used)
        cost = (int(usage.get("prompt_tokens") or 0) * self.price["input"]
                + int(usage.get("completion_tokens") or 0) * self.price["output"]) / 1000
        self.caps.add(run_id, "cost_usd", cost)
        return {"content": content, "model": answer.get("model", model), "usage": usage, "cost_usd": round(cost, 6),
                "run_tokens_used": total, "run_tokens_cap": self.budget.run_cap}

    def _provider(self, model: str) -> tuple[str, SplitResult]:
        """The key and address that serve this model."""
        google = model.startswith(GOOGLE_MODELS)
        name = "GEMINI_API_KEY" if google else "HOSTED_LLM_API_KEY"
        key = self.env.get(name, "")
        if not key or not model:
            raise Unavailable(f"the hosted model is not configured ({name} and a model name)")
        base = urlsplit(GOOGLE_BASE if google else self.env.get("HOSTED_LLM_BASE_URL") or DEFAULT_BASE)
        if base.scheme != "https" or (not google and base.hostname not in PROVIDERS):
            raise Unavailable("the hosted model address is not an allowed provider")
        return key, base

    def _reserve(self, run_id: str, prompt: int, output: int) -> int:
        """Hold the tokens of one request against the run's and the day's budgets, before it is sent."""
        price = (prompt * self.price["input"] + output * self.price["output"]) / 1000
        try:
            self.caps.check(run_id, "cost_usd", price)
        except runs.Exhausted as error:
            raise OverBudget(str(error)) from None
        self.budget.reserve(run_id, prompt + output)
        return prompt + output

    def _patiently(self, host: str, path: str, key: str, payload: dict[str, Any]) -> dict[str, Any]:
        waited = 0.0
        for _ in range(MAX_TRIES - 1):
            try:
                return self._call(host, path, key, payload)
            except ProviderError as error:
                pause = pause_for(error)
                if pause is None or waited + pause > MAX_WAIT_SECONDS:
                    raise
                self.sleep(pause)
                waited += pause
        return self._call(host, path, key, payload)

    def _call(self, host: str, path: str, key: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                   "Accept-Encoding": "identity", "User-Agent": "idea-validator-course-project/0.1"}
        try:
            address = policy.public_address(host, self.resolver)
            reply = self.send("POST", host, address, path, headers, json.dumps(payload).encode(), 60, 2_000_000)
        except ConnectionError as error:
            raise ProviderError(str(error)) from None
        if reply.status != 200:  # the provider's body is not passed on: it may echo the request
            raise ProviderError(f"the provider answered {reply.status}", asked_wait(reply), reply.status)
        return json.loads(reply.body)
