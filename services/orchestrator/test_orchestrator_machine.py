"""State transitions of the Validate machine (M03-001, M03-005)."""

import pytest
from scd_orchestrator import machine
from scd_orchestrator.budget import Budget
from scd_orchestrator.trace import Tracer

ORDER = ["intake", "evidence", "scorers", "verdict", "challenge", "stability", "card", "done"]
CAPS = {"tokens": 100, "pages": 10, "steps": 20, "cost_usd": 1.0}


def new_run(steps=20):
    return machine.Run("u1", {}, Budget({**CAPS, "steps": steps}, {**CAPS, "steps": 100}))


def straight():
    return {state: (lambda to: lambda run: to)(ORDER[i + 1]) for i, state in enumerate(ORDER[:-1])}


def engine(steps=None):
    sent = []
    tracer = Tracer("orchestrator", url="http://m13", send=lambda url, record: sent.append(record))
    return machine.Machine(steps or straight(), tracer), tracer, sent


def test_a_run_passes_every_state_in_order_and_each_move_is_traced():
    runner, tracer, sent = engine()
    run = new_run()
    runner.advance(run)
    assert run.state == "done" and [event["to"] for event in run.events] == ORDER[1:]
    assert run.budget.used["steps"] == 7
    assert tracer.flush() and [record["output"]["to"] for record in sent] == ORDER[1:]
    assert {record["run_id"] for record in sent} == {run.run_id}


@pytest.mark.parametrize("source,to", [("intake", "card"), ("evidence", "verdict"), ("done", "intake"),
                                       ("clarify", "evidence"), ("failed", "intake"), ("card", "clarify")])
def test_a_move_that_is_not_in_the_diagram_is_refused(source, to):
    runner, _, _ = engine()
    run = new_run()
    run.state = source
    with pytest.raises(ValueError, match="cannot move"):
        runner.move(run, to)


def test_a_run_waits_at_clarify():
    steps = straight() | {"verdict": lambda run: "clarify"}
    runner, _, _ = engine(steps)
    run = new_run()
    runner.advance(run)
    assert run.state == "clarify"


def test_the_step_cap_pauses_the_run():
    runner, _, _ = engine()
    run = new_run(steps=2)
    runner.advance(run)
    assert run.state == "await_approval" and run.resume == "scorers"
    assert run.question["kind"] == "approval" and run.question["would_reach"] == {"steps": 3}


@pytest.mark.parametrize("error,shown", [(machine.Failed("no scorer answered"), "no scorer answered"),
                                         (KeyError("secret"), "the run failed (KeyError)")])
def test_a_failing_step_ends_the_run_with_a_safe_message(error, shown):
    def broken(run):
        raise error

    runner, _, _ = engine(straight() | {"evidence": broken})
    run = new_run()
    runner.advance(run)
    assert run.state == "failed" and run.error == shown


def test_a_step_runs_again_only_when_its_inputs_change():
    run, calls = new_run(), []

    def work():
        calls.append(1)
        return len(calls)

    assert [run.cached("s", {"a": 1}, work), run.cached("s", {"a": 1}, work), run.cached("s", {"a": 2}, work)] \
        == [1, 1, 2]
    assert run.reused == ["s"]


def test_an_answer_not_worth_keeping_is_asked_for_again():
    run, calls = new_run(), []
    for _ in range(2):
        run.cached("s", {}, lambda: calls.append(1), keep=lambda _: False)
    assert len(calls) == 2


def test_only_finished_runs_make_room():
    runs = machine.Runs(size=2)
    first, second, third = new_run(), new_run(), new_run()
    assert runs.add(first) and runs.add(second) and not runs.add(third)
    second.state = "done"
    assert runs.add(third)
    assert runs.get(first.run_id) is first and runs.get(second.run_id) is None
