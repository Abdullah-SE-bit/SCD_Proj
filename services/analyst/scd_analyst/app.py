"""M7 analyst: POST /analyze rebuilds the niche map from the stored cards; GET /niches returns the stored map.

Without database settings the probes work and both routes answer 503.
"""

import os
import time
from collections import Counter
from typing import Any

from scd_analyst import niches
from scd_analyst.base import Request, Service, log
from scd_analyst.store import Store, Unavailable, database_url
from scd_analyst.trace import Tracer

url = database_url(os.environ)
store: Store | None = Store.from_url(url) if url else None

service = Service("analyst", "M7")
tracer = Tracer("analyst")


@service.route("POST", "/analyze")
def analyze(request: Request) -> tuple[int, Any]:
    if store is None:
        return 503, {"error": "the analyst has no database settings"}
    started = time.monotonic()
    try:
        found = niches.build(store.cards())
        store.save(found)
    except Unavailable as error:
        log(service="analyst", run_id=request["run_id"], error=str(error))
        tracer.record(request["run_id"], "tool_call", "analyze", started=started, error=str(error))
        return 503, {"error": "the knowledge database is unavailable"}
    counts = {"cards": found["cards"], "niches": len(found["niches"]), "unclustered": found["unclustered"],
              "labels": dict(Counter(n["label"] for n in found["niches"]))}
    log(service="analyst", run_id=request["run_id"], event="analyzed", **counts)
    tracer.record(request["run_id"], "tool_call", "analyze", {"as_of": found["as_of"]}, counts, started=started)
    return 200, found


@service.route("GET", "/niches")
def stored(request: Request) -> tuple[int, Any]:
    if store is None:
        return 503, {"error": "the analyst has no database settings"}
    try:
        found = store.load()
    except Unavailable as error:
        log(service="analyst", run_id=request["run_id"], error=str(error))
        return 503, {"error": "the knowledge database is unavailable"}
    return (200, found) if found else (404, {"error": "no analysis has been run"})


if __name__ == "__main__":
    service.run()
