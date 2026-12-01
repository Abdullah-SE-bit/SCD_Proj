"""The work of each state of a Discover run: M8 debates, every survivor goes through Validate, and the ideas are
ranked (DSC-001, DSC-004, GEN-002, USR-002).

Each check is an ordinary Validate run of its own, so its card can be opened, challenged and changed. The order here
is presentation only: the verdicts and scores are M11's.

ponytail: ideas are checked one after another to spare the model quota, and the run holds one worker meanwhile.
"""

from collections.abc import Callable
from typing import Any

from scd_orchestrator.clients import Client, Unavailable
from scd_orchestrator.machine import Failed, Run
from scd_orchestrator.steps import CHALLENGE_TOKENS, SCORING_TOKENS, Validate
from scd_orchestrator.trace import Tracer

MAX_IDEAS = 5
# Asked of the budget before the work starts: a debate used 15,064 and 17,571 tokens in two runs.
DEBATE_TOKENS, CHECK_TOKENS = 18_000, SCORING_TOKENS + CHALLENGE_TOKENS
ORDER = ("GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE")  # judged ideas first, then the ones nobody could judge
KEPT = ("title", "text", "niche", "effort_hours", "round", "complaints", "missing_features", "objections")

# a Validate request and a callback that is given the new run's id -> that run, after it has worked
Check = Callable[[dict[str, Any], Callable[[str], None]], Run]


def usable(answer: Any) -> bool:
    return (isinstance(answer, dict) and isinstance(answer.get("evidence"), list)
            and isinstance(answer.get("dropped"), list) and isinstance(answer.get("ideas"), list)
            and all(isinstance(idea, dict) and isinstance(idea.get("title"), str) and isinstance(idea.get("text"), str)
                    for idea in answer["ideas"]))


def entry(idea: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    gaps = [evidence[i] for i in idea.get("gap_ids", []) if i in evidence]
    return {**{key: idea.get(key) for key in KEPT}, "gaps": gaps, "run_id": None, "state": "waiting", "error": None,
            "verdict": None}


def outcome(child: Run) -> dict[str, Any]:
    card = child.out.get("card")
    verdict = None
    if card:
        decided = card["verdict"]
        reason = decided["reasons"][0] if decided["reasons"] else "every gate passed"
        verdict = {"verdict": decided["verdict"], "score": decided["score"], "reason": reason}
    error = child.error or (child.question or {}).get("message")
    return {"run_id": child.run_id, "state": child.state, "error": error, "verdict": verdict}


def rank(item: dict[str, Any]) -> tuple[int, float]:
    verdict = item["verdict"]
    return (ORDER.index(verdict["verdict"]), -verdict["score"]) if verdict else (len(ORDER), 0)


class Discover:
    def __init__(self, validate: Validate, ideation: Client, check: Check, tracer: Tracer) -> None:
        self.validate, self.ideation, self.check, self.tracer = validate, ideation, check, tracer

    def steps(self) -> dict[str, Callable[[Run], str]]:
        return {name: getattr(self, name) for name in ("request", "debate", "validations")}

    def request(self, run: Run) -> str:
        """The niche wish is the only thing the student typed here."""
        if niche := run.request["niche"]:
            self.validate.rail(run, [("claim", niche)])
        return "debate"

    def debate(self, run: Run) -> str:
        asked: dict[str, Any] = {"profile": {k: v for k, v in run.request["profile"].items() if k != "user_id"}}
        if run.request["niche"]:
            asked["niche"] = run.request["niche"]
        run.budget.require({"tokens": DEBATE_TOKENS}, "the idea debate")
        try:
            status, answer = self.ideation("/debate", asked, run.run_id)
        except Unavailable:
            raise Failed("the idea debate could not finish; try again later") from None
        if status == 404:
            raise Failed(str(answer.get("error") or "no niche matches"))
        if status != 200:
            raise Failed("the idea debate refused the request")
        if not usable(answer):
            raise Failed("the idea debate gave an unusable answer")
        evidence = {item["evidence_id"]: item for item in answer["evidence"]}
        run.out["discover"] = {
            "complete": False, "rounds": answer.get("rounds"), "niches": answer.get("niches", []),
            "dropped": answer["dropped"], "evidence": answer["evidence"],
            "ideas": [entry(idea, evidence) for idea in answer["ideas"][:MAX_IDEAS]]}
        return "validations"

    def validations(self, run: Run) -> str:
        ideas = list(run.out["discover"]["ideas"])
        run.budget.require({"tokens": len(ideas) * CHECK_TOKENS}, f"checking {len(ideas)} ideas")

        def show(complete: bool = False) -> None:  # a new object each time: the view is read while this works
            run.out["discover"] = {**run.out["discover"], "ideas": list(ideas), "complete": complete}

        for number, idea in enumerate(ideas):
            body = {"profile": run.request["profile"],
                    "idea": {"text": idea["text"][:2000], "title": idea["title"][:200]}}

            def started(child_id: str, number: int = number) -> None:
                ideas[number] = {**ideas[number], "run_id": child_id, "state": "checking"}
                show()

            try:
                child = self.check(body, started)
                ideas[number] = {**ideas[number], **outcome(child)}
                run.budget.spend(child.budget.used)
            except ValueError as refused:  # the idea cannot be checked; the others still are
                ideas[number] = {**ideas[number], "state": "failed", "error": str(refused)}
            show()
        ideas.sort(key=rank)
        show(complete=True)
        self.tracer.record(run.run_id, "tool_call", "ranking", {"ideas": len(ideas)},
                           {"ideas": [{k: idea[k] for k in ("title", "run_id", "state", "verdict")} for idea in ideas]})
        return "done"
