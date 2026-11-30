"""The work of each state of a Validate run (VAL-001..006, Description Figure 3).

The scorers and the Skeptic give opinions; only M11 gives a verdict (VAL-006), and only the critic decides which
objections reach it.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, NamedTuple

from scd_orchestrator import evidence, intake
from scd_orchestrator.base import log
from scd_orchestrator.clients import Client, Unavailable
from scd_orchestrator.machine import Failed, Machine, Run
from scd_orchestrator.trace import Tracer

# The profile values the scorers read. The goal only changes M11's weights, so answering it scores nothing again.
SCORED_PROFILE = ("skills", "interests", "compute", "hours_per_week", "weeks_available", "team_size")
NO_MODEL = "the scoring model is unavailable"  # the reason M9 gives when M10 cannot answer
# What a step is expected to need, asked of the budget before it starts. Measured on three idea checks on 2026-11-30:
# scoring 9,180 to 12,025 tokens, challenge 1,965 to 3,736. What was really used is counted afterwards.
SCORING_TOKENS, CHALLENGE_TOKENS = 12_000, 4_000


class Services(NamedTuple):
    kb: Client
    scouts: Client
    validators: Client
    verdict: Client
    skeptic: Client  # M8
    critic: Client  # M12
    profile: Client  # M2; no retries, because saving twice would store two records
    agentops: Client  # M13, whose traces say what each model call used


def outcome(answer: dict[str, Any]) -> tuple[Any, ...]:
    return (answer["verdict"], *sorted(answer["gates"].items()))


class Validate:
    def __init__(self, to: Services, tracer: Tracer) -> None:
        self.to, self.tracer = to, tracer

    def machine(self) -> Machine:
        names = ("intake", "evidence", "scorers", "verdict", "challenge", "stability", "card")
        return Machine({name: getattr(self, name) for name in names}, self.tracer, self.meter)

    def meter(self, run: Run) -> None:
        """Add the run's model calls since last time to its budget (OPS-003). M13 has them per run; M5 keeps its own
        hard caps, so a run goes on when M13 cannot say.

        ponytail: M13 receives records a moment after the call, so a straggler is counted after the next step.
        """
        try:
            status, records = self.to.agentops(f"/runs/{run.run_id}/trace", run_id=run.run_id, method="GET")
        except Unavailable:
            status, records = 503, None
        if status == 404:  # nothing traced yet
            return
        if status != 200 or not isinstance(records, list):
            log(service="orchestrator", run_id=run.run_id, error="model use could not be counted")
            return
        calls = [record for record in records if record.get("kind") == "llm_call"]
        total = {"tokens": sum(call.get("tokens_in", 0) + call.get("tokens_out", 0) for call in calls),
                 "cost_usd": sum(call.get("cost_usd", 0.0) for call in calls)}
        run.budget.spend({kind: max(0, value - run.metered.get(kind, 0)) for kind, value in total.items()})
        run.metered = total

    def intake(self, run: Run) -> str:
        """Pass the student's texts through the input rail, then record the idea in their history."""
        typed = [("idea", run.request["text"]), ("claim", run.request["title"])]
        self.rail(run, typed + [("claim", item["text"]) for item in run.request["objections"]])
        if "idea" not in run.out:  # a run that comes back from a question keeps its idea
            run.out["idea"] = self.record(run)
        return "evidence"

    def rail(self, run: Run, typed: list[tuple[str, str]]) -> None:
        """M12 sees everything the student typed before any other module uses it (M12-003). No check, no run."""

        def ask() -> list[str]:
            reasons: list[str] = []
            for kind, text in typed:
                try:
                    status, answer = self.to.critic("/input", {"kind": kind, "text": text}, run.run_id)
                except Unavailable:
                    status, answer = 503, {}
                if status != 200 or not isinstance(answer.get("allowed"), bool):
                    raise Failed("the input check is unavailable; try again later")
                if not answer["allowed"]:
                    reasons += answer.get("reasons") or ["it is not allowed"]
            return sorted(set(reasons))

        if blocked := run.cached("rail", typed, ask):
            raise Failed(f"this input was not accepted: {'; '.join(blocked)}")

    def record(self, run: Run) -> dict[str, Any]:
        request, base = run.request, f"/users/{run.user_id}/ideas"
        try:
            if "idea_id" in request:
                path = f"{base}/{request['idea_id']}/versions"
                status, answer = self.to.profile(path, {"text": request["text"]}, run.run_id)
            else:
                body = {"title": request["title"], "text": request["text"], "source": request.get("source", "own")}
                status, answer = self.to.profile(base, body, run.run_id)
        except Unavailable:
            status, answer = 503, {}
        if status == 404:
            raise Failed("no such idea")
        if status != 201:  # the student still gets a card; it says that it was not saved
            return {"idea_id": request.get("idea_id", run.run_id), "version": 1, "saved": False}
        return {"idea_id": request.get("idea_id") or answer["idea_id"], "version": answer["version"], "saved": True}

    def search(self, run: Run) -> tuple[list[dict[str, Any]], list[str]]:
        try:
            status, answer = self.to.kb("/search", {"query": run.request["text"][:500]}, run.run_id)
        except Unavailable:
            status, answer = 503, None
        return (list(answer), []) if status == 200 else ([], ["the knowledge base is unavailable"])

    def scout(self, run: Run, call: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
        body = {k: call[k] for k in ("source", "limit", "query") if k in call}
        try:
            status, answer = self.to.scouts("/scout", body, run.run_id)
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
            run.budget.require({"tokens": SCORING_TOKENS}, "scoring the idea")
            try:
                status, answer = self.to.validators("/scores", {**asked, "profile": profile}, run.run_id)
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

    def judge(self, run: Run, profile: dict[str, Any],
              objections: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
        """(request, answer) of one M11 computation."""
        idea = run.out["idea"]
        body = {"scores": run.out["scores"], "profile": profile, "evidence": run.out["evidence"],
                "accepted_objections": objections, "idea_id": idea["idea_id"], "version": idea["version"],
                "run_id": run.run_id}
        try:
            status, answer = self.to.verdict("/verdict", body, run.run_id)
        except Unavailable:
            raise Failed("the verdict engine is unavailable; try again later") from None
        if status != 200:
            raise Failed("the verdict engine refused the scores")
        return body, answer

    def decide(self, run: Run, objections: list[dict[str, Any]]) -> dict[str, Any]:
        """A verdict that counts: traced with its whole input, so it can be replayed (OPS-002)."""
        started = time.monotonic()
        body, answer = self.judge(run, intake.completed(run.request["profile"]), objections)
        self.tracer.record(run.run_id, "decision", "verdict", body, answer, started=started)
        return answer

    def verdict(self, run: Run) -> str:
        given = run.request["profile"]
        if intake.missing(given):
            asked = intake.questions(given, lambda profile: outcome(self.judge(run, profile, [])[1]))
            self.tracer.record(run.run_id, "tool_call", "clarify", {"missing": intake.missing(given)},
                               {"asked": [item["field"] for item in asked]})
            if asked:
                run.question = {"kind": "clarify", "questions": asked}
                return "clarify"
        run.out["first"] = self.decide(run, [])
        return "challenge"

    def doubts(self, run: Run) -> tuple[list[dict[str, Any]], list[str]]:
        """The Skeptic's objections (M8), or a note that it did not run."""
        asked = {k: run.out[k] for k in ("evidence", "scores")} | {"idea": run.request["text"]}

        def ask() -> list[dict[str, Any]] | None:
            run.budget.require({"tokens": CHALLENGE_TOKENS}, "the challenge round")
            try:
                status, answer = self.to.skeptic("/objections", asked, run.run_id)
                if status != 200:
                    return None
                return intake.objections(answer["objections"][:intake.MAX_OBJECTIONS])
            except (Unavailable, intake.Refused, KeyError, TypeError):
                return None

        found = run.cached("skeptic", asked, ask, keep=lambda out: out is not None)
        if found is None:
            return [], ["the skeptic did not run"]
        return [{**item, "by": "skeptic"} for item in found], []

    def supported(self, run: Run, claims: list[dict[str, Any]]) -> set[str] | None:
        """The claim ids the critic (M12) finds supported by their evidence; None when it did not answer."""
        cited = {i for claim in claims for i in claim["evidence_ids"]}
        asked = {"claims": [{k: claim[k] for k in ("claim_id", "text", "evidence_ids")} for claim in claims],
                 "evidence": [item for item in run.out["evidence"] if item["evidence_id"] in cited]}

        def ask() -> list[str] | None:
            try:
                status, answer = self.to.critic("/check", asked, run.run_id)
                if status != 200:
                    return None
                return [r["claim_id"] for r in answer["results"] if r["supported"] is True]
            except (Unavailable, KeyError, TypeError):
                return None

        found = run.cached("critic", asked, ask, keep=lambda out: out is not None)
        return None if found is None else set(found)

    def challenge(self, run: Run) -> str:
        """The Skeptic and the student object; only objections the critic supports will move a score (SCR-007)."""
        retrieved = {item["evidence_id"] for item in run.out["evidence"]}
        scored = {record["dimension"] for record in run.out["scores"]}
        doubts, notes = self.doubts(run) if scored else ([], [])
        raised = [{**item, "by": "student"} for item in run.request["objections"]] + doubts
        checkable, dropped = [], []
        for number, item in enumerate(raised):
            claim = {**item, "claim_id": f"claim{number}"}
            if claim["dimension"] not in scored:
                dropped.append({**claim, "why": "that dimension has no score"})
            elif not claim["evidence_ids"] or not set(claim["evidence_ids"]) <= retrieved:
                dropped.append({**claim, "why": "it cites no retrieved evidence"})
            else:
                checkable.append(claim)
        supported = self.supported(run, checkable) if checkable else set()
        if supported is None:
            notes.append("the critic did not answer, so no objection was counted")
        why = "it was not checked" if supported is None else "its evidence does not support it"
        accepted = [claim for claim in checkable if claim["claim_id"] in (supported or ())]
        dropped += [{**claim, "why": why} for claim in checkable if claim not in accepted]
        run.out["challenge"] = {"accepted": accepted, "dropped": dropped, "notes": notes}
        self.tracer.record(run.run_id, "tool_call", "challenge", {"raised": len(raised)}, run.out["challenge"])
        return "stability"

    def stability(self, run: Run) -> str:
        """M11 again with the accepted objections: adjusted scores, sensitivity and what would make it GO."""
        accepted = run.out["challenge"]["accepted"]
        objections = [{"dimension": claim["dimension"], "reason": claim["text"]} for claim in accepted]
        run.out["final"] = self.decide(run, objections) if objections else run.out["first"]
        return "card"

    def save(self, run: Run, verdict: dict[str, Any]) -> bool:
        idea = run.out["idea"]
        if not idea["saved"]:
            return False
        path = f"/users/{run.user_id}/ideas/{idea['idea_id']}/versions/{idea['version']}/verdict"
        try:
            return self.to.profile(path, verdict, run.run_id)[0] == 201
        except Unavailable:
            return False

    def card(self, run: Run) -> str:
        final, first, given = run.out["final"], run.out["first"], run.request["profile"]
        assumed = intake.completed(given)
        run.out["card"] = {
            "run_id": run.run_id,
            "idea": {**run.out["idea"], "saved": self.save(run, final), "text": run.request["text"]},
            "verdict": final,
            "before_challenge": {"verdict": first["verdict"], "score": first["score"]},
            "challenge": run.out["challenge"],
            "abstained": run.out["abstained"],
            "evidence": run.out["evidence"],
            "search": {k: run.out[k] for k in ("scouted", "problems", "search_declined")},
            # values the student did not give; each was shown not to change the verdict or a gate
            "assumed": {field: assumed[field] for field in intake.missing(given)},
            "reused": list(run.reused),
            "usage": run.budget.state()["used"],
        }
        self.tracer.record(run.run_id, "tool_call", "card", {"idea": run.out["idea"]["idea_id"]},
                           {"verdict": final["verdict"], "usage": run.out["card"]["usage"]})
        return "done"
