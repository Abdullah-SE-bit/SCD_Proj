"""A run over budget states the amount, waits, and does what the student decides (M03-003, USR-004, OPS-003)."""

import json

import pytest
from orchestrator_fakes import IDEA, PROFILE, World
from scd_orchestrator import app, flow, intake
from scd_orchestrator.budget import Budget
from scd_orchestrator.machine import Run


def deep():
    world = World()
    return world, world.start(deep=True)


def test_a_deep_search_states_its_cost_and_fetches_nothing_before_the_answer():
    world, run = deep()
    assert run.state == "await_approval" and world.scouts.asked == [] and world.validators.asked == []
    assert run.question == {"kind": "approval", "reason": "a deep search", "would_reach": {"pages": 109},
                            "can_approve": True, "message": "a deep search needs 109 pages (limit 40)"}


def test_approval_runs_the_search_and_the_rest_of_the_run():
    world, run = deep()
    world.flows.approve(run.run_id, {"approved": True})
    assert run.state == "done" and len(world.scouts.asked) == 5
    assert run.out["card"]["usage"]["pages"] == 109
    assert run.out["card"]["search"]["scouted"] == ["github", "hackernews", "producthunt"]


def test_declining_skips_the_search_and_says_so_on_the_card():
    world, run = deep()
    world.flows.approve(run.run_id, {"approved": False})
    assert run.state == "done" and world.scouts.asked == [] and run.budget.used["pages"] == 0
    assert run.out["card"]["search"]["search_declined"] is True


def test_a_changed_run_asks_again_instead_of_reusing_a_declined_search():
    world, run = deep()
    world.flows.approve(run.run_id, {"approved": False})
    assert world.flows.change(run.run_id, {"deep": True}).state == "await_approval"


def tight(world, steps, hard_steps=100):
    limits = {"tokens": 100_000, "pages": 40, "steps": steps, "cost_usd": 1.0}
    request = {"text": IDEA, "title": "t", "objections": [], "deep": False, "profile": PROFILE}
    run = Run("u1", request, Budget(limits, {**limits, "steps": hard_steps}))
    return world.flows.accept(run)


def test_the_step_limit_pauses_and_approval_goes_on_from_the_same_step():
    world = World()
    run = tight(world, steps=2)
    assert run.state == "await_approval" and run.resume == "scorers" and world.validators.asked == []
    world.flows.approve(run.run_id, {"approved": True})
    assert len(world.validators.asked) == 1 and len(world.kb.asked) == 1 and run.resume == "verdict"


def test_declining_more_steps_stops_the_run_without_a_card():
    world = World()
    run = tight(world, steps=2)
    world.flows.approve(run.run_id, {"approved": False})
    assert run.state == "stopped" and run.error == "stopped at the budget" and run.view()["card"] is None


def test_above_the_hard_limit_only_no_is_possible():
    world = World()
    run = tight(world, steps=2, hard_steps=2)
    assert run.question["can_approve"] is False
    with pytest.raises(flow.Conflict, match="hard limit"):
        world.flows.approve(run.run_id, {"approved": True})
    world.flows.approve(run.run_id, {"approved": False})
    assert run.state == "stopped"


def test_only_a_clear_answer_to_a_waiting_run_counts():
    world, run = deep()
    for body in ({}, {"approved": "yes"}, {"approved": 1}):
        with pytest.raises(intake.Refused):
            world.flows.approve(run.run_id, body)
    world.flows.approve(run.run_id, {"approved": True})
    with pytest.raises(flow.Conflict):
        world.flows.approve(run.run_id, {"approved": True})


def test_the_approve_route(monkeypatch):
    world = World()
    monkeypatch.setattr(app, "flows", world.flows)
    body = json.dumps({"profile": PROFILE, "idea": {"text": IDEA}, "deep": True}).encode()
    run_id = app.service.handle("POST", "/runs", body)[1]["run_id"]
    status, view = app.service.handle("POST", f"/runs/{run_id}/approve", b'{"approved": false}')
    assert status == 200 and view["state"] == "done"
