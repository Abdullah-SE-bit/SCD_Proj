"""The run routes and the live stream (P05.04). The orchestrator, M13 and the profile service are stand-ins."""

import json
import threading
import urllib.error
import urllib.request

import pytest
from scd_gateway import app, limits, runs, tokens, upstream

PROFILE = {"user_id": "u1", "skills": ["python"], "interests": [], "compute": "laptop", "hours_per_week": 10,
           "weeks_available": 10, "team_size": 2, "goal": "portfolio", "version": 3}
CALL = {"run_id": "r1", "step_id": 1, "parent_step": None, "agent": "tools", "kind": "llm_call", "tool": "chat",
        "input": {"messages": "private"}, "output": {"content": "private"}, "tokens_in": 1000, "tokens_out": 400,
        "cost_usd": 0.002, "latency_ms": 900.0, "retries": 0, "model": "m", "cache_hit": False, "error": None,
        "ts": "2026-11-29T10:00:01.000000+00:00"}


def view(state="scorers", user="u1", **more):
    return {"run_id": "r1", "user_id": user, "state": state, "question": None, "events": [], "reused": [],
            "error": None, "usage": {"used": {"steps": 3}}, "card": None, **more}


class Service:
    """Answers from a table of (method, path); anything else is 404. A list answers one item per request."""

    def __init__(self, **answers):
        self.answers, self.asked, self.down = {}, [], False

    def __call__(self, method, path, body=None):
        self.asked.append((method, path, body))
        if self.down:
            raise upstream.Unavailable("down")
        answer = self.answers.get((method, path), (404, {"error": "not found"}))
        return answer.pop(0) if isinstance(answer, list) else answer


@pytest.fixture
def world(monkeypatch):
    profile, orchestrator, agentops = Service(), Service(), Service()
    profile.answers[("GET", "/users/u1/profile")] = (200, PROFILE)
    orchestrator.answers[("POST", "/runs")] = (202, view("intake"))
    orchestrator.answers[("GET", "/runs/r1")] = (200, view())
    monkeypatch.setattr(app, "profile", profile)
    monkeypatch.setattr(app, "orchestrator", orchestrator)
    monkeypatch.setattr(app, "agentops", agentops)
    monkeypatch.setattr(app, "limiter", limits.RateLimiter())
    return type("World", (), {"profile": profile, "orchestrator": orchestrator, "agentops": agentops})


def bearer(user="u1"):
    return {"Authorization": f"Bearer {tokens.issue(user, app.key)}"}


def call(method, path, body=None, user="u1"):
    raw = b"" if body is None else json.dumps(body).encode()
    return app.service.handle(method, path, raw, bearer(user) if user else {})


def posted(service):
    return [(path, body) for method, path, body in service.asked if method == "POST"]


@pytest.mark.parametrize("method,path", [("POST", "/validate"), ("POST", "/discover"), ("GET", "/runs/r1"),
                                         ("GET", "/runs/r1/events"), ("POST", "/runs/r1/answer"),
                                         ("POST", "/runs/r1/approve"), ("POST", "/ideas/i1/challenge"),
                                         ("POST", "/ideas/i1/whatif")])
def test_every_run_route_needs_a_sign_in(world, method, path):
    assert call(method, path, {}, user=None)[0] == 401
    assert world.orchestrator.asked == []


def test_validate_starts_a_run_with_the_saved_profile(world):
    assert call("POST", "/validate", {"idea": " A quiz maker ", "deep": True}) == (200, {"run_id": "r1"})
    assert posted(world.orchestrator) == [("/runs", {"profile": PROFILE, "idea": {"text": "A quiz maker"},
                                                     "deep": True})]


def test_validate_can_add_a_version_to_a_saved_idea(world):
    call("POST", "/validate", {"idea": "A quiz maker", "idea_id": "idea_9"})
    assert posted(world.orchestrator)[0][1]["idea"] == {"text": "A quiz maker", "idea_id": "idea_9"}


@pytest.mark.parametrize("body", [{}, {"idea": "  "}, {"idea": 5}, {"idea": "x" * 2001},
                                  {"idea": "ok", "deep": "yes"}, {"idea": "ok", "idea_id": "../x"}])
def test_validate_rejects_a_bad_request(world, body):
    assert call("POST", "/validate", body)[0] == 400
    assert world.orchestrator.asked == []


def test_validate_asks_for_a_profile_first(world):
    world.profile.answers.clear()
    assert call("POST", "/validate", {"idea": "ok"}) == (409, {"error": "save your profile first"})
    assert world.orchestrator.asked == []


def test_one_student_cannot_start_runs_without_end(world):
    results = [call("POST", "/validate", {"idea": "ok"})[0] for _ in range(app.RUNS_PER_STUDENT + 1)]
    assert results == [200] * app.RUNS_PER_STUDENT + [429]


def test_the_orchestrators_refusal_is_passed_on_and_its_silence_is_503(world):
    world.orchestrator.answers[("POST", "/runs")] = (400, {"error": "idea refused"})
    assert call("POST", "/validate", {"idea": "ok"}) == (400, {"error": "idea refused"})
    world.orchestrator.down = True
    assert call("POST", "/validate", {"idea": "ok"})[0] == 503


def test_a_run_comes_with_its_calls_and_spend_but_not_their_content(world):
    second = CALL | {"step_id": 2, "agent": "kb", "kind": "tool_call", "tool": "search", "tokens_in": 0,
                     "tokens_out": 0, "cost_usd": 0.0, "ts": "2026-11-29T10:00:00.000000+00:00"}
    world.agentops.answers[("GET", "/runs/r1/trace")] = (200, [CALL, second])
    status, run = call("GET", "/runs/r1")
    assert status == 200 and "user_id" not in run and "private" not in json.dumps(run)
    assert [(c["agent"], c["tool"], c["tokens"]) for c in run["calls"]] == [("kb", "search", 0),
                                                                            ("tools", "chat", 1400)]
    assert run["spend"] == {"tokens": 1400, "cost_usd": 0.002, "model_calls": 1}


def test_spend_is_unknown_not_zero_when_the_traces_cannot_be_read(world):
    world.agentops.down = True
    run = call("GET", "/runs/r1")[1]
    assert run["calls"] is None and run["spend"] is None


def test_a_run_with_no_trace_yet_has_spent_nothing(world):
    run = call("GET", "/runs/r1")[1]
    assert run["calls"] == [] and run["spend"] == {"tokens": 0, "cost_usd": 0, "model_calls": 0}


@pytest.mark.parametrize("path", ["/runs/r1", "/runs/r1/events"])
def test_another_students_run_does_not_exist(world, path):
    assert call("GET", path, user="u2") == (404, {"error": "unknown run"})


@pytest.mark.parametrize("path", ["/runs/unknown", "/runs/a%2Fb"])
def test_an_unknown_run_is_not_found(world, path):
    assert call("GET", path)[0] == 404


@pytest.mark.parametrize("action,body", [("answer", {"answers": {"team_size": 2}}), ("approve", {"approved": True})])
def test_the_owner_answers_a_question_or_an_approval(world, action, body):
    world.orchestrator.answers[("POST", f"/runs/r1/{action}")] = (200, view("evidence"))
    assert call("POST", f"/runs/r1/{action}", body) == (200, {"run_id": "r1", "state": "evidence"})
    assert posted(world.orchestrator) == [(f"/runs/r1/{action}", body)]
    world.orchestrator.asked.clear()
    assert call("POST", f"/runs/r1/{action}", body, user="u2")[0] == 404
    assert posted(world.orchestrator) == []


def test_a_conflicting_answer_is_passed_on(world):
    world.orchestrator.answers[("POST", "/runs/r1/approve")] = (409, {"error": "not waiting"})
    assert call("POST", "/runs/r1/approve", {"approved": True}) == (409, {"error": "not waiting"})


def done(world):
    world.orchestrator.answers[("GET", "/runs/r1")] = (200, view("done", card={"idea": {"idea_id": "i1"}}))
    world.orchestrator.answers[("POST", "/runs/r1/change")] = (202, view("intake") | {"run_id": "r2"})


@pytest.mark.parametrize("action,change", [
    ("challenge", {"objections": [{"dimension": "risk", "text": "t", "evidence_ids": ["a#c0"]}]}),
    ("whatif", {"text": "A smaller quiz maker", "profile": {"hours_per_week": 20}}),
])
def test_a_finished_run_is_challenged_or_changed(world, action, change):
    done(world)
    assert call("POST", f"/ideas/i1/{action}", {"run_id": "r1", **change}) == (200, {"run_id": "r2"})
    assert posted(world.orchestrator) == [("/runs/r1/change", change)]


@pytest.mark.parametrize("action,body", [("challenge", {"run_id": "r1"}), ("challenge", {"run_id": "r1", "text": "x"}),
                                         ("whatif", {"run_id": "r1"}), ("whatif", {"text": "x"}),
                                         ("whatif", {"run_id": "r1", "objections": []})])
def test_a_change_says_which_run_and_what(world, action, body):
    done(world)
    assert call("POST", f"/ideas/i1/{action}", body)[0] == 400
    assert posted(world.orchestrator) == []


@pytest.mark.parametrize("idea,user", [("i2", "u1"), ("i1", "u2")])
def test_a_change_needs_the_students_own_run_of_that_idea(world, idea, user):
    done(world)
    assert call("POST", f"/ideas/{idea}/whatif", {"run_id": "r1", "text": "x"}, user=user)[0] == 404
    assert posted(world.orchestrator) == []


def test_discover_is_forwarded_and_says_when_it_is_not_built(world):
    assert call("POST", "/discover", {"niche": "study tools"}) == (503, {"error": "Discover is not available yet"})
    world.orchestrator.answers[("POST", "/discover")] = (202, view("intake"))
    assert call("POST", "/discover", {}) == (200, {"run_id": "r1"})
    assert posted(world.orchestrator)[-1] == ("/discover", {"profile": PROFILE})
    assert call("POST", "/discover", {"niche": "x" * 201})[0] == 400


# --- the stream ------------------------------------------------------------------------------------------------------

def events(world, answers, polls=50):
    world.orchestrator.answers[("GET", "/runs/r1")] = list(answers)
    stream = runs.events(lambda: app.show("r1", "u1"), sleep=lambda _: None, polls=polls)
    return [(chunk.split("\n")[0].removeprefix("event: "), json.loads(chunk.split("data: ", 1)[1]))
            if chunk.startswith("event") else ("beat", None) for chunk in stream]


def test_the_stream_reports_each_change_and_ends_with_the_run(world):
    answers = [(200, view("scorers")), (200, view("scorers")), (200, view("verdict")), (200, view("done")),
               (200, view("done"))]
    seen = events(world, answers)
    assert [(kind, body and body["state"]) for kind, body in seen] == [
        ("progress", "scorers"), ("beat", None), ("progress", "verdict"), ("progress", "done")]


@pytest.mark.parametrize("state", ["clarify", "await_approval", "stopped", "failed"])
def test_the_stream_ends_when_the_run_waits_or_stops(world, state):
    seen = events(world, [(200, view(state)), (200, view(state))])
    assert [body["state"] for _, body in seen if body] == [state]


def test_the_stream_says_so_when_the_run_can_no_longer_be_read(world):
    seen = events(world, [(200, view()), (404, {"error": "no such run"})])
    assert seen[-1] == ("lost", {"error": "unknown run"})


def test_the_stream_is_not_endless(world):
    assert len(events(world, [(200, view())] * 5, polls=5)) == 5


def test_the_stream_is_served_as_events_over_http(world):
    world.orchestrator.answers[("GET", "/runs/r1")] = (200, view("done"))
    server = app.service.server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        request = urllib.request.Request(f"{base}/runs/r1/events", headers=bearer())
        with urllib.request.urlopen(request, timeout=10) as reply:
            assert reply.headers["Content-Type"] == "text/event-stream"
            assert reply.headers["X-Accel-Buffering"] == "no"  # nginx must pass each event on at once
            assert reply.read().decode().startswith('event: progress\ndata: {')
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(f"{base}/runs/r1/events", timeout=10)
        assert refused.value.code == 401 and "log in" in refused.value.read().decode()
        assert json.loads(urllib.request.urlopen(f"{base}/health", timeout=10).read())["status"] == "ok"
    finally:
        server.shutdown()
        server.server_close()
