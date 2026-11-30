"""M11 verdict engine service. The only module that produces verdicts (CMN-003)."""

import time
from typing import Any

from scd_verdict import api
from scd_verdict import config as rules
from scd_verdict.base import Request, Service
from scd_verdict.trace import Tracer


def ready() -> bool:
    try:
        rules.load()
    except (OSError, ValueError):
        return False
    return True


service = Service("verdict", "M11", ready=ready)
tracer = Tracer("verdict")  # sends only when TRACE_URL is set


def traced(run_id: str, tool: str, decided: dict[str, Any], started: float) -> None:
    """What the engine answered. The orchestrator records the decision with its whole input, for replay."""
    tracer.record(run_id, "tool_call", tool, {"idea_id": decided.get("idea_id"), "version": decided.get("version")},
                  {key: decided.get(key) for key in ("verdict", "score", "stability")}, started=started)


@service.route("POST", "/verdict")
def post_verdict(request: Request) -> tuple[int, Any]:
    started = time.monotonic()
    try:
        answer = api.verdict(request["body"], request["run_id"])
        traced(answer["run_id"], "verdict", answer, started)
        return 200, answer
    except rules.InvalidInput as error:
        return 400, {"error": str(error)}


@service.route("POST", "/whatif")
def post_whatif(request: Request) -> tuple[int, Any]:
    started = time.monotonic()
    try:
        answer = api.whatif(request["body"], request["run_id"])
        traced(request["run_id"], "whatif", answer, started)
        return 200, answer
    except rules.InvalidInput as error:
        return 400, {"error": str(error)}


if __name__ == "__main__":
    service.run()
