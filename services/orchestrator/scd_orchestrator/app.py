"""M3 orchestrator: the Validate and Discover runs over HTTP. These routes are internal; the gateway authenticates
students.

POST /runs starts a Validate run and POST /discover a Discover run; GET /runs/{id} shows either, and POST
/runs/{id}/answer, /approve and /change continue one.
"""

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from scd_orchestrator import intake
from scd_orchestrator.base import Request, Service
from scd_orchestrator.clients import Client
from scd_orchestrator.discover import Discover
from scd_orchestrator.flow import Busy, Conflict, Flows, Missing
from scd_orchestrator.machine import Run, Runs
from scd_orchestrator.steps import Services, Validate
from scd_orchestrator.trace import Tracer

Answer = tuple[int, Any]


def client(name: str, host: str, timeout: float, retries: int) -> Client:
    return Client(os.environ.get(name) or f"http://{host}:8000", timeout, retries)


service = Service("orchestrator", "M3")
to = Services(
    kb=client("KB_URL", "kb", 30, 2),
    scouts=client("SCOUTS_URL", "scouts", 180, 0),  # a repeat would fetch the same pages again
    validators=client("VALIDATORS_URL", "validators", 320, 1),  # a scorer may ask the model twice per dimension
    verdict=client("VERDICT_URL", "verdict", 15, 2),
    skeptic=client("IDEATION_URL", "ideation", 90, 1),
    critic=client("CRITIC_URL", "critic", 60, 1),
    profile=client("PROFILE_URL", "profile", 10, 0),
    agentops=client("AGENTOPS_URL", "agentops", 10, 0),
)
pool = ThreadPoolExecutor(8)  # eight runs work at once; the others wait their turn
tracer = Tracer("orchestrator")
validate = Validate(to, tracer)
machine = validate.machine()
flows = Flows(machine, Runs(), pool.submit)
# a debate waits for the model's rate limit, for many minutes; a repeat would spend the quota again
ideation = client("IDEATION_URL", "ideation", 1800, 0)
machine.steps |= Discover(validate, ideation, flows.check, tracer).steps()


def api(method: str, path: str, status: int) -> Callable[[Callable[[Request], Run]], None]:
    def register(action: Callable[[Request], Run]) -> None:
        def handle(request: Request) -> Answer:
            try:
                return status, action(request).view()
            except intake.Refused as error:
                return 400, {"error": str(error)}
            except Missing as error:
                return 404, {"error": str(error)}
            except Conflict as error:
                return 409, {"error": str(error)}
            except Busy as error:
                return 503, {"error": str(error)}

        service.route(method, path)(handle)

    return register


@api("POST", "/runs", 202)
def start(request: Request) -> Run:
    return flows.start(request["body"])


@api("POST", "/discover", 202)
def discover(request: Request) -> Run:
    return flows.discover(request["body"])


@api("GET", "/runs/{id}", 200)
def show(request: Request) -> Run:
    return flows.get(request["params"]["id"])


@api("POST", "/runs/{id}/answer", 200)
def answer(request: Request) -> Run:
    return flows.answer(request["params"]["id"], request["body"])


@api("POST", "/runs/{id}/approve", 200)
def approve(request: Request) -> Run:
    return flows.approve(request["params"]["id"], request["body"])


@api("POST", "/runs/{id}/change", 202)
def change(request: Request) -> Run:
    return flows.change(request["params"]["id"], request["body"])


if __name__ == "__main__":
    service.run()
