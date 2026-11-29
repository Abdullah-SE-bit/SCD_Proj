"""What a student sees of a run (USR-003): the orchestrator's state, the calls M13 traced for it and what they spent.

Nothing is decided here; the verdict card is passed on as the orchestrator built it.
"""

import json
import time
from collections.abc import Callable, Iterator
from typing import Any

from scd_gateway.upstream import Client, Unavailable

# Of a trace record the student sees what ran and what it cost, never what went into it or came out.
SHOWN = ("agent", "kind", "tool", "ts", "latency_ms", "cost_usd", "model", "error", "cache_hit")
MAX_CALLS = 200
ENDS = ("done", "stopped", "failed", "clarify", "await_approval")  # the run is over or waits for the student
POLL_SECONDS, MAX_POLLS = 1.0, 900

View = Callable[[], tuple[int, dict[str, Any]]]


def traced(agentops: Client, run_id: str) -> dict[str, Any]:
    """The run's calls and spend. Both are None when M13 cannot say: unknown spend is not zero spend."""
    try:
        status, records = agentops("GET", f"/runs/{run_id}/trace")
    except Unavailable:
        status, records = 503, []
    if status == 404:  # nothing has been traced yet
        status, records = 200, []
    if status != 200 or not isinstance(records, list):
        return {"calls": None, "spend": None}
    records = sorted(records, key=lambda r: r["ts"])
    model = [r for r in records if r["kind"] == "llm_call"]
    return {"calls": [{**{k: r[k] for k in SHOWN}, "tokens": r["tokens_in"] + r["tokens_out"]}
                      for r in records[-MAX_CALLS:]],
            "spend": {"tokens": sum(r["tokens_in"] + r["tokens_out"] for r in model),
                      "cost_usd": round(sum(r["cost_usd"] for r in model), 6), "model_calls": len(model)}}


def event(name: str, body: Any) -> str:
    return f"event: {name}\ndata: {json.dumps(body)}\n\n"


def events(view: View, sleep: Callable[[float], None] = time.sleep, polls: int = MAX_POLLS) -> Iterator[str]:
    """Server-sent events: `progress` on every change, a comment while nothing changes, `lost` if the run is gone.

    After the run ends it is read once more, because trace records arrive a moment after the work.
    """
    last, ending = None, False
    for _ in range(polls):
        status, body = view()
        if status != 200:
            yield event("lost", body)
            return
        if body != last:
            last = body
            yield event("progress", body)
        elif not ending:
            yield ": waiting\n\n"  # also how a client that has gone away is noticed
        if ending:
            return
        ending = body["state"] in ENDS
        sleep(POLL_SECONDS)
