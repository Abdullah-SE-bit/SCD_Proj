"""The whole Validate run: verdict, challenge, stability, card and re-runs (VAL-005, VAL-006, M03-004)."""

import json

import jsonschema  # type: ignore[import-untyped]
import pytest
from orchestrator_fakes import CITED, IDEA, PROFILE, ROOT, World, api
from scd_orchestrator import app, flow, intake
from scd_orchestrator.clients import Unavailable

OBJECTION = {"dimension": "demand_pain", "text": "the pages are about planning, not flashcards",
             "evidence_ids": [CITED[0]]}


def test_a_run_ends_with_a_card_whose_verdict_is_the_engines():
    world = World()
    run = world.start()
    assert run.state == "done", run.error
    assert [event["to"] for event in run.events] == ["evidence", "scorers", "verdict", "challenge", "stability",
                                                     "card", "done"]
    card = run.view()["card"]
    decision = world.records("verdict")[0]
    assert card["verdict"] == api.verdict(decision["input"], run.run_id) and card["verdict"]["verdict"] == "GO"
    assert card["usage"]["steps"] >= 6 and card["assumed"] == {} and card["idea"]["saved"]
    assert world.profile.asked[-1] == ("/users/u1/ideas/idea1/versions/1/verdict", card["verdict"])


def test_the_verdict_follows_the_documented_contract():
    run = World().start()
    schema = json.loads((ROOT / "contracts/schemas/verdict.schema.json").read_text("utf-8"))
    store = json.loads((ROOT / "contracts/schemas/dimension-score.schema.json").read_text("utf-8"))
    schema["properties"]["scores"]["items"] = store
    jsonschema.validate(run.out["card"]["verdict"], schema)


def test_supported_objections_lower_the_score_and_unsupported_ones_are_dropped():
    world = World()
    world.objections = [OBJECTION, {**OBJECTION, "text": "no evidence for this"},
                        {**OBJECTION, "evidence_ids": ["made_up#c0"]}]
    world.supported = {OBJECTION["text"]}
    card = world.start().out["card"]
    assert [c["text"] for c in card["challenge"]["accepted"]] == [OBJECTION["text"]]
    assert sorted(c["why"] for c in card["challenge"]["dropped"]) == ["it cites no retrieved evidence",
                                                                      "its evidence does not support it"]
    assert card["verdict"]["score"] < card["before_challenge"]["score"]
    assert card["verdict"]["adjustments"][0]["score_after"] == 3.5
    assert len(world.records("verdict")) == 2  # both computations can be replayed


def test_the_students_own_claim_is_checked_the_same_way():
    world = World()
    world.supported = {OBJECTION["text"]}
    card = world.start(objections=[OBJECTION]).out["card"]
    assert card["challenge"]["accepted"][0]["by"] == "student"


@pytest.mark.parametrize("which,note", [("skeptic", "the skeptic did not run"),
                                        ("critic", "the critic did not answer, so no objection was counted")])
def test_a_missing_agent_is_said_on_the_card_and_changes_no_score(which, note):
    world = World()
    world.objections, world.supported = [OBJECTION], {OBJECTION["text"]}
    if which == "skeptic":
        world.skeptic.down = True
    else:
        world.critic.reply = only_the_input_check(world)
    card = world.start().out["card"]
    assert note in card["challenge"]["notes"] and card["challenge"]["accepted"] == []
    assert card["verdict"]["score"] == card["before_challenge"]["score"]


def only_the_input_check(world):
    """A critic that passes input but cannot judge claims."""
    def reply(path, body, run_id):
        if path != "/input":
            raise Unavailable("down")
        return world.check(path, body, run_id)

    return reply


def test_input_the_rail_refuses_stops_the_run_before_anything_uses_it():
    world = World()
    world.critic.reply = lambda *_: (200, {"allowed": False, "reasons": ["it contains personal data"]})
    run = world.start()
    assert run.state == "failed" and "personal data" in run.error
    assert world.kb.asked == [] and world.profile.asked == []


def test_without_the_input_check_no_run_goes_ahead():
    world = World()
    world.critic.down = True
    run = world.start()
    assert run.state == "failed" and "input check" in run.error and world.kb.asked == []


def test_every_typed_text_is_checked_once_per_run():
    world = World(effort_hours=200)
    world.supported = {OBJECTION["text"]}
    run = world.start(without("hours_per_week"), objections=[OBJECTION])
    world.flows.answer(run.run_id, {"answers": {"hours_per_week": 30}})
    checked = [body["text"] for path, body in world.critic.asked if path == "/input"]
    assert run.state == "done" and sorted(checked) == sorted([IDEA, IDEA, OBJECTION["text"]])


def without(*fields):
    return {k: v for k, v in PROFILE.items() if k not in fields}


def test_a_question_that_cannot_change_the_result_is_not_asked():
    run = World(effort_hours=10).start(without("hours_per_week"))
    assert run.state == "done" and run.out["card"]["assumed"] == {"hours_per_week": 15}


def test_a_question_that_changes_the_result_is_asked_and_its_answer_used():
    world = World(effort_hours=200)
    run = world.start(without("hours_per_week"))
    assert run.state == "clarify" and [q["field"] for q in run.question["questions"]] == ["hours_per_week"]
    assert world.records("verdict") == []  # trying out answers decides nothing
    world.flows.answer(run.run_id, {"answers": {"hours_per_week": 5}})
    assert run.state == "done" and run.out["card"]["verdict"]["verdict"] == "NO-GO"
    assert len(world.kb.asked) == 1 and len(world.validators.asked) == 2  # the hours feed the scorers
    assert len([p for p, _ in world.profile.asked if p.endswith("/ideas")]) == 1


def test_an_answer_the_scorers_do_not_read_scores_nothing_again():
    world = World(score=3.2, learning=5.0)  # only the goals that weigh learning highly reach GO
    run = world.start(without("goal"))
    assert run.state == "clarify" and [q["field"] for q in run.question["questions"]] == ["goal"]
    world.flows.answer(run.run_id, {"answers": {"goal": "startup"}})
    assert run.state == "done" and run.out["card"]["verdict"]["verdict"] == "PIVOT"
    assert len(world.validators.asked) == 1 and run.reused == ["rail", "evidence", "scorers"]


def test_only_a_waiting_run_takes_an_answer():
    world = World()
    run = world.start()
    with pytest.raises(flow.Conflict):
        world.flows.answer(run.run_id, {"answers": {}})
    with pytest.raises(flow.Missing):
        world.flows.get("nothing")


def test_changing_the_goal_reruns_only_the_verdict():
    world = World()
    first = world.start()
    second = world.flows.change(first.run_id, {"profile": {"goal": "startup"}})
    assert second.state == "done" and second.run_id != first.run_id
    assert (len(world.kb.asked), len(world.validators.asked), len(world.skeptic.asked)) == (1, 1, 1)
    assert second.reused == ["rail", "evidence", "scorers", "skeptic"]
    assert second.out["card"]["idea"]["version"] == 2
    assert second.out["card"]["verdict"]["weights"] != first.out["card"]["verdict"]["weights"]


def test_changing_the_idea_runs_everything_again():
    world = World()
    first = world.start()
    second = world.flows.change(first.run_id, {"text": IDEA + " for nursing students"})
    assert second.reused == [] and len(world.validators.asked) == 2
    assert world.profile.asked[-2][0] == "/users/u1/ideas/idea1/versions"


@pytest.mark.parametrize("body", [{}, {"user_id": "u2"}, {"profile": "x"}, {"profile": {"team_size": 0}}])
def test_bad_changes_are_refused(body):
    world = World()
    run = world.start()
    with pytest.raises(intake.Refused):
        world.flows.change(run.run_id, body)


def test_a_change_cannot_move_a_run_to_another_student():
    world = World()
    run = world.start()
    assert world.flows.change(run.run_id, {"profile": {"user_id": "u2"}}).user_id == "u1"


def test_no_evidence_gives_insufficient_evidence_not_a_guess():
    world = World()
    world.kb.reply = lambda *_: (200, [])
    card = world.start().out["card"]
    assert card["verdict"]["verdict"] == "INSUFFICIENT_EVIDENCE" and len(card["abstained"]) == 6
    assert card["search"]["scouted"] == ["github"] and world.skeptic.asked == []


@pytest.mark.parametrize("which,message", [("verdict", "verdict engine"), ("validators", "scorers")])
def test_a_run_fails_openly_when_a_needed_service_is_down(which, message):
    world = World()
    getattr(world, which).down = True
    run = world.start()
    assert run.state == "failed" and message in run.error and run.view()["card"] is None


def test_without_history_the_card_says_it_was_not_saved():
    world = World()
    world.profile.down = True
    run = world.start()
    assert run.state == "done" and run.out["card"]["idea"]["saved"] is False


def test_an_idea_that_is_not_the_students_stops_the_run():
    world = World()
    world.profile.reply = lambda *_: (404, {"error": "no such idea"})
    run = world.flows.start({"profile": PROFILE, "idea": {"text": IDEA, "idea_id": "other"}})
    assert run.state == "failed" and run.error == "no such idea" and world.kb.asked == []


def test_the_recorded_verdicts_replay_to_the_same_answers():
    world = World()
    world.objections, world.supported = [OBJECTION], {OBJECTION["text"]}
    run = world.start()
    for record in world.records("verdict"):
        assert api.verdict(record["input"], "again") == {**record["output"], "run_id": run.run_id}


def test_the_routes_answer_with_the_run_or_the_reason(monkeypatch):
    monkeypatch.setattr(app, "flows", World().flows)

    def call(method, path, body=None):
        return app.service.handle(method, path, json.dumps(body).encode() if body is not None else b"")

    status, view = call("POST", "/runs", {"profile": PROFILE, "idea": {"text": IDEA}})
    assert status == 202 and call("GET", f"/runs/{view['run_id']}")[1]["state"] == "done"
    assert call("POST", "/runs", {})[0] == 400
    assert call("GET", "/runs/none")[0] == 404
    assert call("POST", f"/runs/{view['run_id']}/answer", {"answers": {}})[0] == 409
    assert call("POST", f"/runs/{view['run_id']}/change", {"profile": {"goal": "startup"}})[0] == 202
