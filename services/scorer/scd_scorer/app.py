"""M10 scorer: POST /score. 200 is a dimension score, 422 an abstention, 503 no model (API-009)."""

import os
from typing import Any

from scd_scorer import model, scoring
from scd_scorer.base import Service

service = Service("scorer", "M10")
ask: scoring.Ask = model.hosted(os.environ.get("TOOLS_URL") or "http://tools:8000")


@service.route("POST", "/score")
def score(request: dict[str, Any]) -> tuple[int, Any]:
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
