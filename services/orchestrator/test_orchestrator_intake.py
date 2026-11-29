"""Intake checks and the clarifying questions (VAL-001, USR-005, AMB-12)."""

import pytest
from scd_orchestrator import intake

PROFILE = {"user_id": "u1", "skills": ["python"], "interests": [], "compute": "laptop", "hours_per_week": 10,
           "weeks_available": 8, "team_size": 2, "goal": "portfolio"}
BODY = {"profile": PROFILE, "idea": {"text": "  A study planner for students  "}}


def test_a_full_request_is_accepted_as_given():
    request, profile = intake.request(BODY)
    assert request["text"] == "A study planner for students" and request["title"] == request["text"]
    assert profile == PROFILE and intake.missing(profile) == [] and request["deep"] is False


@pytest.mark.parametrize("change", [
    {"idea": {"text": ""}}, {"idea": {"text": "x" * 2001}}, {"idea": "text"},
    {"idea": {"text": "x", "idea_id": "../a"}},
    {"deep": "yes"}, {"profile": None}, {"profile": {**PROFILE, "user_id": "a/b"}},
    {"profile": {**PROFILE, "skills": "python"}}, {"profile": {**PROFILE, "compute": "cloud"}},
    {"profile": {**PROFILE, "hours_per_week": 500}}, {"profile": {**PROFILE, "team_size": 1.5}},
    {"profile": {**PROFILE, "goal": "fame"}}, {"objections": [{"dimension": "luck", "text": "x", "evidence_ids": []}]},
])
def test_bad_requests_are_refused(change):
    with pytest.raises(intake.Refused):
        intake.request({**BODY, **change})


def test_missing_values_are_assumed_while_the_run_works():
    _, profile = intake.request({**BODY, "profile": {k: v for k, v in PROFILE.items() if k != "team_size"}})
    assert intake.missing(profile) == ["team_size"] and intake.completed(profile)["team_size"] == 1


def partial(*drop):
    return {k: v for k, v in PROFILE.items() if k not in drop}


def test_a_value_that_cannot_change_the_result_is_not_asked():
    assert intake.questions(partial("goal", "team_size"), lambda profile: "GO") == []


def test_only_the_values_the_result_depends_on_are_asked():
    asked = intake.questions(partial("goal", "team_size"), lambda profile: profile["team_size"] > 1)
    assert [item["field"] for item in asked] == ["team_size"] and asked[0]["choices"] == [1, 2, 4]


def test_values_that_matter_only_together_are_both_asked():
    given = partial("hours_per_week", "team_size")
    asked = intake.questions(given, lambda p: p["hours_per_week"] * p["team_size"] >= 120)
    assert [item["field"] for item in asked] == ["hours_per_week", "team_size"]


def test_answers_must_match_the_questions():
    asked = [{"field": "team_size"}]
    assert intake.answers({"team_size": 3}, asked) == {"team_size": 3}
    for bad in ({}, {"team_size": 0}, {"team_size": 2, "goal": "startup"}, "3"):
        with pytest.raises(intake.Refused):
            intake.answers(bad, asked)
