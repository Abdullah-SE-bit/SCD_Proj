"""Every cap, the pause and both answers (OPS-003, M03-003, USR-004)."""

import json
from pathlib import Path

import pytest
from scd_orchestrator import budget

CAPS = {"tokens": 100, "pages": 10, "steps": 5, "cost_usd": 1.0}
HARD = {"tokens": 1000, "pages": 100, "steps": 50, "cost_usd": 5.0}


def new():
    return budget.Budget(CAPS, HARD)


@pytest.mark.parametrize("kind", budget.KINDS)
def test_each_cap_allows_up_to_the_limit_and_asks_above_it(kind):
    run = new()
    run.spend({kind: CAPS[kind] / 2})
    run.require({kind: CAPS[kind] / 2}, "search")  # exactly on the cap
    with pytest.raises(budget.OverBudget) as asked:
        run.require({kind: CAPS[kind]}, "deep search")
    question = asked.value.question
    assert question["would_reach"] == {kind: CAPS[kind] * 1.5} and question["can_approve"]
    assert "deep search" in question["message"] and kind in question["message"]


def test_a_paused_run_does_nothing_else_until_answered():
    run = new()
    with pytest.raises(budget.OverBudget):
        run.require({"pages": 20}, "deep search")
    with pytest.raises(budget.OverBudget, match="deep search"):
        run.require({"steps": 1}, "another step")
    assert run.state()["pending"]["reason"] == "deep search"


def test_approving_raises_only_the_asked_cap_to_the_stated_amount():
    run = new()
    with pytest.raises(budget.OverBudget):
        run.require({"pages": 20}, "deep search")
    run.answer(True)
    run.require({"pages": 20}, "deep search")
    assert run.caps == {**CAPS, "pages": 20}
    run.spend({"pages": 20})
    with pytest.raises(budget.OverBudget):
        run.require({"pages": 1}, "one more")


def test_declining_keeps_the_caps():
    run = new()
    with pytest.raises(budget.OverBudget):
        run.require({"pages": 20}, "deep search")
    run.answer(False)
    assert run.caps == CAPS and run.pending is None
    run.require({"pages": 10}, "normal search")


def test_the_hard_limit_cannot_be_approved():
    run = new()
    with pytest.raises(budget.OverBudget) as asked:
        run.require({"tokens": 5000}, "huge")
    assert not asked.value.question["can_approve"]
    with pytest.raises(ValueError, match="hard"):
        run.answer(True)
    run.answer(False)


def test_real_use_over_the_cap_is_still_counted():
    run = new()
    run.spend({"tokens": 150})
    with pytest.raises(budget.OverBudget):
        run.require({"tokens": 1}, "next call")


@pytest.mark.parametrize("bad", [{"calls": 1}, {"tokens": -1}, {"tokens": float("nan")}, {"pages": True}])
def test_bad_amounts_are_refused(bad):
    with pytest.raises(ValueError):
        new().spend(bad)


def test_answering_nothing_is_an_error():
    with pytest.raises(ValueError):
        new().answer(True)


def test_configured_flows_stay_within_the_hard_limits():
    root = Path(__file__).resolve().parents[2]
    shared = json.loads((root / "config/budgets.json").read_text("utf-8"))
    assert json.loads(budget.DEFAULTS.read_text("utf-8")) == shared
    for flow in ("validate", "discover"):
        run = budget.Budget.for_flow(flow)
        assert all(run.caps[k] <= run.hard[k] for k in budget.KINDS)
