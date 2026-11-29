"""M12 critic: POST /check says which claims their evidence supports. A claim that cannot be judged gets 503."""

import os
import time
from typing import Any

from scd_critic import claims
from scd_critic.base import Request, Service
from scd_critic.trace import Tracer

service = Service("critic", "M12")
tracer = Tracer("critic")  # sends only when TRACE_URL is set
ask: claims.Ask = claims.hosted(os.environ.get("TOOLS_URL") or "http://tools:8000")


@service.route("POST", "/check")
def check(request: Request) -> tuple[int, Any]:
    started = time.monotonic()
    try:
        asked, quotes = claims.check_request(request["body"])
        results = claims.check(asked, quotes, ask, request["run_id"])
    except claims.BadRequest as error:
        return 400, {"error": str(error)}
    except claims.Unavailable as error:
        tracer.record(request["run_id"], "tool_call", "check", request["body"], None, started=started,
                      error=str(error))
        return 503, {"error": str(error)}
    tracer.record(request["run_id"], "tool_call", "check", request["body"], {"results": results}, started=started)
    return 200, {"results": results}


if __name__ == "__main__":
    service.run()
