"""What a student can do with a run: start it, answer it, approve or decline spending, and change something afterwards
(M03-003, M03-004, USR-004).
"""

from collections.abc import Callable
from typing import Any

from scd_orchestrator import intake
from scd_orchestrator.budget import Budget
from scd_orchestrator.machine import Machine, Run, Runs

CHANGEABLE = ("text", "profile", "objections", "deep")


class Missing(Exception):
    pass


class Conflict(Exception):
    """The run is not in a state that allows this."""


class Busy(Exception):
    pass


class Flows:
    def __init__(self, machine: Machine, runs: Runs, spawn: Callable[..., Any]) -> None:
        self.machine, self.runs, self.spawn = machine, runs, spawn

    def get(self, run_id: str) -> Run:
        run = self.runs.get(run_id)
        if run is None:
            raise Missing("no such run")
        return run

    def accept(self, run: Run) -> Run:
        if not self.runs.add(run):
            raise Busy("too many runs are in progress; try again later")
        self.spawn(self.machine.advance, run)
        return run

    def start(self, body: dict[str, Any]) -> Run:
        request, profile = intake.request(body)
        return self.accept(Run(profile["user_id"], {**request, "profile": profile}, Budget.for_flow("validate")))

    def discover(self, body: dict[str, Any]) -> Run:
        request, profile = intake.discover(body)
        return self.accept(Run(profile["user_id"], {**request, "profile": profile}, Budget.for_flow("discover"),
                               state="request"))

    def check(self, body: dict[str, Any], started: Callable[[str], None]) -> Run:
        """Validate one generated idea here and now, as a run the student can open. ValueError if it cannot."""
        request, profile = intake.request(body)
        run = Run(profile["user_id"], {**request, "profile": profile, "source": "generated"},
                  Budget.for_flow("validate"))
        if not self.runs.add(run):
            raise ValueError("too many runs are in progress; try again later")
        started(run.run_id)
        self.machine.advance(run)
        return run

    def answer(self, run_id: str, body: dict[str, Any]) -> Run:
        run = self.get(run_id)
        with run.lock:  # two answers must not both restart the run
            if run.state != "clarify" or run.question is None:
                raise Conflict("this run is not waiting for an answer")
            given = intake.answers(body.get("answers"), run.question["questions"])
            run.request["profile"] = {**run.request["profile"], **given}
            run.question = None
            self.machine.move(run, "intake")
        self.spawn(self.machine.advance, run)
        return run

    def approve(self, run_id: str, body: dict[str, Any]) -> Run:
        """Yes raises the budget to the stated amount and goes on. No skips a search; anything else stops there."""
        run = self.get(run_id)
        approved = body.get("approved")
        if not isinstance(approved, bool):
            raise intake.Refused("approved must be true or false")
        with run.lock:  # one answer per question
            if run.state != "await_approval" or run.question is None:
                raise Conflict("this run is not waiting for approval")
            asked = run.question
            try:
                run.budget.answer(approved)
            except ValueError as error:  # above the hard limit: only "no" is possible
                raise Conflict(str(error)) from None
            run.question = None
            if approved:
                target = run.resume
            elif run.resume == "evidence" and "pages" in asked["would_reach"]:
                run.declined.add("evidence")
                target = "evidence"
            else:
                run.error = "stopped at the budget"
                target = "stopped"
            self.machine.move(run, target)
        if run.state != "stopped":
            self.spawn(self.machine.advance, run)
        return run

    def change(self, run_id: str, body: dict[str, Any]) -> Run:
        """A new run from a finished one. Steps whose inputs stayed the same reuse their results."""
        parent = self.get(run_id)
        if parent.state != "done" or "card" not in parent.out:
            raise Conflict("only a finished idea check can be changed")
        if not set(body) or set(body) - set(CHANGEABLE):
            raise intake.Refused(f"change one or more of {', '.join(CHANGEABLE)}")
        changes = body.get("profile", {})
        if not isinstance(changes, dict):
            raise intake.Refused("profile must be an object")
        old = parent.request
        merged = {"profile": {**old["profile"], **changes}, "objections": body.get("objections", old["objections"]),
                  "deep": body.get("deep", old["deep"]),
                  "idea": {"text": body.get("text", old["text"]), "title": old["title"]}}
        if parent.out["idea"]["saved"]:
            merged["idea"]["idea_id"] = parent.out["idea"]["idea_id"]  # the change is a new version of this idea
        merged["profile"]["user_id"] = parent.user_id
        request, profile = intake.request(merged)
        run = Run(parent.user_id, {**request, "profile": profile}, Budget.for_flow("validate"))
        run.cache = dict(parent.cache)
        return self.accept(run)
