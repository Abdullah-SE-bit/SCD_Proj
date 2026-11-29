"""The work of each state of a Validate run."""

from typing import Any

from scd_orchestrator import intake
from scd_orchestrator.clients import Client, Unavailable
from scd_orchestrator.machine import Failed, Run
from scd_orchestrator.trace import Tracer

# The profile values the scorers read. The goal only changes M11's weights, so answering it scores nothing again.
SCORED_PROFILE = ("skills", "interests", "compute", "hours_per_week", "weeks_available", "team_size")
NO_MODEL = "the scoring model is unavailable"  # the reason M9 gives when M10 cannot answer


class Validate:
    def __init__(self, validators: Client, tracer: Tracer) -> None:
        self.validators = validators
        self.tracer = tracer

    def scorers(self, run: Run) -> str:
        """M9 runs the four scorers in parallel; they are asked again only when what they read has changed."""
        profile = intake.completed(run.request["profile"])
        asked = {"idea": run.request["text"], "evidence": run.out["evidence"]}

        def ask() -> dict[str, Any]:
            try:
                status, answer = self.validators("/scores", {**asked, "profile": profile}, run.run_id)
            except Unavailable:
                raise Failed("the scorers are unavailable; try again later") from None
            if status != 200:
                raise Failed("the scorers refused the request")
            reasons = [item["reason"] for item in answer["abstained"]]
            if not answer["scores"] and reasons and all(reason == NO_MODEL for reason in reasons):
                raise Failed("no scorer could reach the scoring model; try again later")
            return {"scores": answer["scores"], "abstained": answer["abstained"]}

        result = run.cached("scorers", {**asked, **{k: profile[k] for k in SCORED_PROFILE}}, ask,
                            keep=lambda out: all(item["reason"] != NO_MODEL for item in out["abstained"]))
        run.out.update(result)
        return "verdict"
