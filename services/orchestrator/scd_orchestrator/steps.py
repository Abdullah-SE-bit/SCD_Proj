"""The work of each state of a Validate run."""

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from scd_orchestrator import evidence, intake
from scd_orchestrator.clients import Client, Unavailable
from scd_orchestrator.machine import Failed, Run
from scd_orchestrator.trace import Tracer

# The profile values the scorers read. The goal only changes M11's weights, so answering it scores nothing again.
SCORED_PROFILE = ("skills", "interests", "compute", "hours_per_week", "weeks_available", "team_size")
NO_MODEL = "the scoring model is unavailable"  # the reason M9 gives when M10 cannot answer


class Validate:
    def __init__(self, kb: Client, scouts: Client, validators: Client, tracer: Tracer) -> None:
        self.kb, self.scouts, self.validators = kb, scouts, validators
        self.tracer = tracer

    def search(self, run: Run) -> tuple[list[dict[str, Any]], list[str]]:
        try:
            status, answer = self.kb("/search", {"query": run.request["text"][:500]}, run.run_id)
        except Unavailable:
            status, answer = 503, None
        return (answer, []) if status == 200 else ([], ["the knowledge base is unavailable"])

    def scout(self, run: Run, call: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
        body = {k: call[k] for k in ("source", "limit", "query") if k in call}
        try:
            status, answer = self.scouts("/scout", body, run.run_id)
        except Unavailable:
            status, answer = 502, {}
        problems = [f"scouting {call['source']} failed"] if status != 200 or answer.get("error") else []
        items = answer.get("items", []) if status == 200 else []
        return [evidence.from_item(item) for item in items if evidence.relevant(item, run.request["text"])], problems

    def evidence(self, run: Run) -> str:
        """Search; scout when that is not enough or the student asked for a deep search, within the page budget."""
        text, deep, declined = run.request["text"], run.request["deep"], "evidence" in run.declined

        def gather() -> dict[str, Any]:
            found, problems = self.search(run)
            calls = evidence.plan(text, deep) if deep or not evidence.enough(found) else []
            scouted: list[str] = []
            if calls and not declined:
                pages = {"pages": sum(call["pages"] for call in calls)}
                run.budget.require(pages, "a deep search" if deep else "scouting for more evidence")
                run.budget.spend(pages)  # ponytail: the estimate counts as used; M5 enforces the hard page cap
                with ThreadPoolExecutor(len(calls)) as pool:  # sources in parallel; one failing never stops others
                    answers = list(pool.map(lambda call: self.scout(run, call), calls))
                found = evidence.merged(found, [item for items, _ in answers for item in items])
                problems += sorted({problem for _, failed in answers for problem in failed})
                scouted = sorted({call["source"] for call in calls})
            return {"evidence": found[:evidence.MAX_EVIDENCE], "scouted": scouted, "problems": problems,
                    "search_declined": bool(calls) and declined}

        result = run.cached("evidence", {"idea": text, "deep": deep, "declined": declined}, gather,
                            keep=lambda out: not out["problems"])
        run.out.update(result)
        self.tracer.record(run.run_id, "tool_call", "evidence", {"idea": text, "deep": deep},
                           {**result, "evidence": [item["evidence_id"] for item in result["evidence"]]})
        return "scorers"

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
