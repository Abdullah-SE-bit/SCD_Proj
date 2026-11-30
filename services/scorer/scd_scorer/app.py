"""M10 scorer: POST /score. 200 is a dimension score, 422 an abstention, 503 no model (API-009)."""

import os
import time
from typing import Any

from scd_scorer import model, scoring
from scd_scorer.base import Service
from scd_scorer.trace import Tracer

service = Service("scorer", "M10")
ask: scoring.Ask = model.hosted(os.environ.get("TOOLS_URL") or "http://tools:8000")
tracer = Tracer("scorer")  # sends only when TRACE_URL is set


@service.route("POST", "/score")
def score(request: dict[str, Any]) -> tuple[int, Any]:
    started = time.monotonic()
    status, answer = judge(request)
    if status != 400:  # a refused request names no dimension to record
        rubric = request["body"]["rubric"]
        tracer.record(request["run_id"], "tool_call", "score",
                      {"dimension": rubric["dimension"], "rubric_version": rubric["version"]}, answer,
                      started=started, error=answer.get("error") if status == 503 else None)
    return status, answer


def judge(request: dict[str, Any]) -> tuple[int, Any]:
    try:
        return 200, scoring.score(request["body"], ask, request["run_id"])
    except scoring.BadRequest as error:
        return 400, {"error": str(error)}
    except scoring.Abstain as error:
        return 422, {"abstain": True, "dimension": request["body"]["rubric"]["dimension"], "reason": str(error)}
    except scoring.Unavailable as error:
        return 503, {"error": str(error)}


if __name__ == "__main__":
    service.run()
