"""M5 tool layer: the single controlled way out to the internet (M05-001, ARC-007)."""

import time
from typing import Any

from scd_tools import fetch, limits, llm, policy, runs
from scd_tools.base import Request, Service
from scd_tools.trace import Tracer

service = Service("tools", "M5")
fetcher = fetch.Fetcher()
caps = runs.RunCaps(llm.CONFIG["hard"]["pages"], llm.CONFIG["hard"]["cost_usd"])
proxy = llm.Proxy(caps=caps)
tracer = Tracer("tools")


def traced(request: Request, kind: str, tool: str, asked: Any, status: int, answer: Any, started: float) -> None:
    """One record per call, with the answer so a run can be replayed (OPS-002)."""
    usage = (answer.get("usage") or {}) if kind == "llm_call" and status == 200 else {}
    run_id = asked.get("run_id") if isinstance(asked.get("run_id"), str) and asked.get("run_id") else request["run_id"]
    tracer.record(run_id, kind, tool, asked, answer, started=started, model=answer.get("model"),
                  tokens_in=usage.get("prompt_tokens") or 0, tokens_out=usage.get("completion_tokens") or 0,
                  cost_usd=answer.get("cost_usd") or 0.0,
                  cache_hit=bool(answer.get("cached")), error=None if status == 200 else str(answer.get("error")))


@service.route("POST", "/fetch")
def post_fetch(request: Request) -> tuple[int, Any]:
    started = time.monotonic()
    status, answer = fetched(request["body"], request["run_id"])
    traced(request, "tool_call", "fetch", request["body"], status, answer, started)
    return status, answer


def fetched(body: dict[str, Any], run_id: str) -> tuple[int, Any]:
    try:
        caps.check(run_id, "pages", 1)
        answer = fetcher.fetch(body.get("url"), body.get("method", "GET"), body.get("payload"))
        if not answer.get("cached"):
            caps.add(run_id, "pages", 1)  # a cached answer costs no page
        return 200, answer
    except runs.Exhausted as error:
        return 429, {"error": str(error), "budget_exceeded": True}
    except policy.Refused as error:
        return 403, {"error": str(error)}
    except limits.RateLimited as error:
        return 429, {"error": str(error), "retry_after": error.retry_after}
    except fetch.Upstream as error:
        return 502, {"error": str(error)}


@service.route("POST", "/llm")
def post_llm(request: Request) -> tuple[int, Any]:
    started = time.monotonic()
    status, answer = completed(request)
    traced(request, "llm_call", "chat", request["body"], status, answer, started)
    return status, answer


def completed(request: Request) -> tuple[int, Any]:
    try:
        return 200, proxy.complete(request["body"], request["run_id"])
    except llm.Invalid as error:
        return 400, {"error": str(error)}
    except llm.OverBudget as error:
        return 429, {"error": str(error), "budget_exceeded": True}
    except llm.Unavailable as error:
        return 503, {"error": str(error)}
    except llm.ProviderError as error:
        return 502, {"error": str(error), "retry_after": error.retry_after}


if __name__ == "__main__":
    service.run()
