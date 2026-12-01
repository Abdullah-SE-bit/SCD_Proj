"""Tokens count against the run's budget, and a step it cannot afford waits for the student (M13-002, OPS-003).

The tokens per model call are fixtures, in the shape M13 keeps them; nothing is measured here.
"""

from orchestrator_fakes import IDEA, PROFILE, World, candidate, debate
from scd_orchestrator import discover, steps
from scd_orchestrator.budget import Budget
from scd_orchestrator.machine import Run

CALL = 2000  # tokens of one fixture model call: six per idea check


def small(world, tokens):
    limits = {"tokens": tokens, "pages": 40, "steps": 60, "cost_usd": 1.0}
    request = {"text": IDEA, "title": "t", "objections": [], "deep": False, "profile": PROFILE}
    return world.flows.accept(Run("u1", request, Budget(limits, {**limits, "tokens": 150_000})))


def test_the_traced_tokens_of_a_run_are_its_token_use_counted_once():
    world = World()
    run = world.start()
    assert run.state == "done", run.error
    assert run.out["card"]["usage"]["tokens"] == run.budget.used["tokens"] == 6 * CALL


def test_scoring_waits_when_it_would_pass_the_token_budget():
    world = World()
    run = small(world, tokens=5000)
    assert run.state == "await_approval" and run.resume == "scorers" and world.validators.asked == []
    assert run.question["would_reach"] == {"tokens": steps.SCORING_TOKENS}
    world.flows.approve(run.run_id, {"approved": True})  # the challenge round does not fit what was approved
    assert run.state == "await_approval" and run.resume == "challenge" and world.skeptic.asked == []
    assert run.question["would_reach"] == {"tokens": 6 * CALL + steps.CHALLENGE_TOKENS}
    world.flows.approve(run.run_id, {"approved": True})
    assert run.state == "done" and len(world.validators.asked) == 1


def test_declining_the_tokens_stops_the_run_without_asking_the_model():
    world = World()
    run = small(world, tokens=5000)
    world.flows.approve(run.run_id, {"approved": False})
    assert run.state == "stopped" and run.error == "stopped at the budget" and world.validators.asked == []


def test_reused_scores_need_no_tokens():
    world = World()
    first = world.start()
    again = world.flows.change(first.run_id, {"profile": {"goal": "startup"}})
    assert again.state == "done" and "scorers" in again.reused and again.budget.used["tokens"] == 0


def test_a_run_goes_on_when_the_trace_service_cannot_say():
    world = World()
    world.agentops.down = True
    run = world.start()
    assert run.state == "done" and run.budget.used["tokens"] == 0  # M5 still enforces its own caps


def test_discover_counts_the_debate_and_every_check():
    world = World()
    world.debate = debate([candidate("Flashcards"), candidate("Quizzes")])
    run = world.flows.discover({"profile": PROFILE})
    assert run.state == "done", run.error
    assert run.budget.used["tokens"] == CALL + 2 * 6 * CALL  # one fixture debate call, then two checks


def test_discover_asks_before_checking_more_ideas_than_the_budget_covers():
    world = World()
    world.debate = debate([candidate(name) for name in ("A", "B", "C", "D", "E")])
    run = world.flows.discover({"profile": PROFILE})
    assert run.state == "await_approval" and run.resume == "validations" and world.validators.asked == []
    assert run.question["would_reach"] == {"tokens": CALL + 5 * discover.CHECK_TOKENS}
    world.flows.approve(run.run_id, {"approved": True})
    assert run.state == "done" and len(world.validators.asked) == 5
