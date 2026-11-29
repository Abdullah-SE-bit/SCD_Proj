"""Time limits, bounded retries and the scorer step (M03-002, M03-004)."""

import pytest
from scd_orchestrator import clients, steps
from scd_orchestrator.budget import Budget
from scd_orchestrator.machine import Failed, Run
from scd_orchestrator.trace import Tracer

PROFILE = {"user_id": "u1", "skills": [], "interests": [], "compute": "laptop", "hours_per_week": 10,
           "weeks_available": 8, "team_size": 1, "goal": "portfolio"}


def client(*replies, retries=2):
    """A client whose network answers with `replies` in turn; an exception is raised instead."""
    queue, calls, waits = list(replies), [], []

    def send(method, url, data, headers, timeout):
        calls.append((method, url, headers["X-Run-Id"], timeout))
        reply = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(reply, Exception):
            raise reply
        return reply

    return clients.Client("http://x/", 7, retries, send, waits.append), calls, waits


def test_a_failed_call_is_tried_again_with_growing_waits():
    call, calls, waits = client(TimeoutError(), (503, {}), (200, {"ok": True}))
    assert call("/a", {}, "run-1") == (200, {"ok": True})
    assert calls == [("POST", "http://x/a", "run-1", 7)] * 3 and waits == [0.5, 1.0]


def test_retries_are_bounded():
    call, calls, _ = client(ConnectionError(), retries=1)
    with pytest.raises(clients.Unavailable, match="after 2 attempts"):
        call("/a", {})
    assert len(calls) == 2


@pytest.mark.parametrize("status", [400, 404, 422, 429])
def test_a_refusal_is_not_repeated(status):
    call, calls, _ = client((status, {"error": "no"}))
    assert call("/a", {})[0] == status and len(calls) == 1


def test_only_web_addresses_are_called():
    with pytest.raises(ValueError):
        clients.send_http("GET", "file:///etc/passwd", None, {}, 1)


def run_with(profile=PROFILE):
    run = Run("u1", {"text": "an idea", "profile": profile}, Budget.for_flow("validate"))
    run.out["evidence"] = [{"evidence_id": "a#c0"}]
    return run


def scorer(*replies):
    call, calls, _ = client(*replies)
    return steps.Validate(steps.Services(*[call] * 7), Tracer("orchestrator", url="")), calls


GOOD = (200, {"scores": [{"dimension": "risk"}], "abstained": [], "timings": []})


def test_scorers_run_again_only_when_what_they_read_changes():
    validate, calls = scorer(GOOD)
    run = run_with()
    assert validate.scorers(run) == "verdict" and run.out["scores"] == [{"dimension": "risk"}]
    run.request["profile"] = {**PROFILE, "goal": "startup"}
    validate.scorers(run)
    assert len(calls) == 1 and run.reused == ["scorers"]
    run.request["profile"] = {**PROFILE, "team_size": 3}
    validate.scorers(run)
    assert len(calls) == 2


def test_an_abstention_for_an_unreachable_model_is_not_kept():
    partly = (200, {"scores": [{"dimension": "risk"}],
                    "abstained": [{"dimension": "learning", "reason": steps.NO_MODEL}]})
    validate, calls = scorer(partly)
    run = run_with()
    validate.scorers(run)
    validate.scorers(run)
    assert len(calls) == 2


@pytest.mark.parametrize("reply,message", [
    (ConnectionError(), "unavailable"), ((400, {}), "refused"),
    ((200, {"scores": [], "abstained": [{"dimension": "risk", "reason": steps.NO_MODEL}]}), "scoring model"),
])
def test_a_run_without_any_scorer_fails_instead_of_judging(reply, message):
    validate, _ = scorer(reply)
    with pytest.raises(Failed, match=message):
        validate.scorers(run_with())
