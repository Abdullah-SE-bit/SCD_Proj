"""M13 agentops: write and read run traces (M13-001, API-012)."""

import os
from pathlib import Path
from typing import Any

from scd_agentops import operations, registry
from scd_agentops.base import Request, Service
from scd_agentops.store import Full, Invalid, Store

folder = os.environ.get("TRACE_DIR", "")
store = Store(Path(folder) if folder else None)
service = Service("agentops", "M13", ready=lambda: store.writable())


@service.route("POST", "/trace")
def write_trace(request: Request) -> tuple[int, Any]:
    try:
        record = store.add(request["body"])
    except Invalid as error:
        return 400, {"error": str(error)}
    except Full as error:
        return 429, {"error": str(error)}
    except OSError:
        return 503, {"error": "traces cannot be stored"}
    return 200, {"run_id": record["run_id"], "step_id": record["step_id"]}


@service.route("GET", "/runs/{id}/trace")
def read_trace(request: Request) -> tuple[int, Any]:
    records = store.run(request["params"]["id"])
    return (200, records) if records else (404, {"error": "unknown run"})


@service.route("GET", "/metrics")
def metrics(_: Request) -> tuple[int, Any]:
    return 200, store.metrics() | {"operations": operations.figures(store.runs())}


@service.route("GET", "/registry")
def versions(_: Request) -> tuple[int, Any]:
    return 200, registry.load()


if __name__ == "__main__":
    service.run()
