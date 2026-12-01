"""The state machines of Validate (M03-001, M03-005, Description Figure 3) and Discover (DSC-001, Figure 2). Steps do
the work; this file moves a run.

A step takes the run and returns the next state. Every move is checked against ALLOWED and traced. A run waits in
`clarify` and `await_approval` until the student answers. Runs are held in memory.
"""

import datetime
import hashlib
import json
import threading
import uuid
from collections import OrderedDict
from collections.abc import Callable
from typing import Any

from scd_orchestrator.base import log
from scd_orchestrator.budget import Budget, OverBudget
from scd_orchestrator.trace import Tracer

WAITING = ("clarify", "await_approval")
FINAL = ("done", "stopped", "failed")
# The scorers compute their features before scoring, so Figure 3's "Features" is part of `scorers`.
ALLOWED = {
    "intake": ("evidence",),
    "evidence": ("scorers",),
    "scorers": ("verdict",),
    "verdict": ("clarify", "challenge"),
    "clarify": ("intake",),
    "challenge": ("stability",),
    "stability": ("card",),
    "card": ("done",),
    # Discover: M8 runs its own rounds inside `debate`
    "request": ("debate",),
    "debate": ("validations",),
    "validations": ("done",),
}
KEPT = 500  # ponytail: runs live in this one replica's memory; a restart forgets them. Redis when it has to survive.


class Failed(Exception):
    """A step cannot go on. The message is shown to the student."""


class Run:
    def __init__(self, user_id: str, request: dict[str, Any], budget: Budget, state: str = "intake") -> None:
        self.run_id = uuid.uuid4().hex
        self.user_id = user_id
        self.request = request
        self.budget = budget
        self.state = state
        self.events: list[dict[str, Any]] = []
        self.out: dict[str, Any] = {}
        self.cache: dict[str, tuple[str, Any]] = {}
        self.reused: list[str] = []
        self.metered: dict[str, float] = {}  # the model use of this run that is already counted
        self.question: dict[str, Any] | None = None
        self.declined: set[str] = set()
        self.resume = ""
        self.error: str | None = None
        self.lock = threading.Lock()

    def cached(self, step: str, inputs: Any, work: Callable[[], Any],
               keep: Callable[[Any], bool] = lambda _: True) -> Any:
        """Run `work` only if the step's inputs differ from last time (M03-004)."""
        key = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        hit = self.cache.get(step)
        if hit and hit[0] == key:
            self.reused.append(step)
            return hit[1]
        answer = work()
        if keep(answer):
            self.cache[step] = (key, answer)
        return answer

    def view(self) -> dict[str, Any]:
        return {"run_id": self.run_id, "user_id": self.user_id, "state": self.state, "question": self.question,
                "events": list(self.events), "reused": list(self.reused), "error": self.error,
                "usage": self.budget.state(), "card": self.out.get("card"), "discover": self.out.get("discover")}


Step = Callable[[Run], str]


class Machine:
    def __init__(self, steps: dict[str, Step], tracer: Tracer,
                 meter: Callable[[Run], None] = lambda _: None) -> None:
        self.steps = steps
        self.tracer = tracer
        self.meter = meter  # counts what a step spent on the model, also when the step did not finish

    def move(self, run: Run, to: str) -> None:
        source = run.state
        allowed = ALLOWED.get(source, ())
        if source == "await_approval":
            allowed = (run.resume, "stopped")
        elif source not in WAITING + FINAL:
            allowed = (*allowed, "await_approval", "failed")
        if to not in allowed:
            raise ValueError(f"a run cannot move from {source} to {to}")
        run.state = to
        run.events.append({"seq": len(run.events) + 1, "from": source, "to": to,
                           "at": datetime.datetime.now(datetime.UTC).isoformat(timespec="milliseconds")})
        self.tracer.record(run.run_id, "tool_call", "transition", {"from": source}, {"to": to}, error=run.error)
        log(service="orchestrator", run_id=run.run_id, event="transition", source=source, to=to)

    def advance(self, run: Run) -> None:
        """Work until the run is finished or needs the student."""
        while run.state not in WAITING + FINAL:
            try:
                run.budget.require({"steps": 1}, "another step")
                run.budget.spend({"steps": 1})
                try:
                    target = self.steps[run.state](run)
                finally:
                    self.meter(run)
                self.move(run, target)
            except OverBudget as asked:
                run.resume = run.state
                run.question = {"kind": "approval", **asked.question}
                self.move(run, "await_approval")
            except Failed as why:
                run.error = str(why)
                self.move(run, "failed")
            except Exception as error:  # a bug in a step ends this run, not the service
                run.error = f"the run failed ({type(error).__name__})"
                self.move(run, "failed")


class Runs:
    def __init__(self, size: int = KEPT) -> None:
        self.size = size
        self.held: OrderedDict[str, Run] = OrderedDict()
        self.lock = threading.Lock()

    def add(self, run: Run) -> bool:
        """False when every held run is still unfinished and there is no room."""
        with self.lock:
            if len(self.held) >= self.size:
                finished = next((key for key, held in self.held.items() if held.state in FINAL), None)
                if finished is None:
                    return False
                del self.held[finished]
            self.held[run.run_id] = run
            return True

    def get(self, run_id: str) -> Run | None:
        with self.lock:
            return self.held.get(run_id)
