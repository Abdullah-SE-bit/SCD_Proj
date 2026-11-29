"""The debate: three roles, supported objections only, at most three rounds (DSC-001..003, M08-001, M08-002)."""

import json

import pytest
from ideation_fakes import STUDENT, World, doubt, idea
from scd_ideation import app, debate, roles

TITLES = ("Note quizzer", "Lecture mapper", "Exam pacer")


def run(world, wanted=2):
    return debate.run(world.others, world.tracer, STUDENT, None, wanted, "run-1")


def test_the_three_roles_take_part_and_every_idea_cites_its_gap():
    world = World([[idea(TITLES[0]), idea(TITLES[1], gap="gap1#c0")]])
    result = run(world)
    assert [i["title"] for i in result["ideas"]] == list(TITLES[:2]) and result["rounds"] == 1
    for role in (roles.IDEATOR, roles.ANALYST, roles.SKEPTIC):
        assert len(world.roles_asked(role)) == 1
    first = result["ideas"][0]
    assert first["gap_ids"] == ["gap0#c0"] and first["complaints"][0]["text"] == "revision is manual"
    urls = {e["evidence_id"]: e["url"] for e in result["evidence"]}
    assert all(urls[i].startswith("https://") for i in first["evidence_ids"])


def test_a_supported_fatal_objection_drops_the_idea_and_the_next_round_replaces_it():
    world = World([[idea(TITLES[0]), idea(TITLES[1])], [idea(TITLES[2])]],
                  [[doubt("r1i1", "it already exists")]], supported=["it already exists"])
    result = run(world)
    assert [i["title"] for i in result["ideas"]] == [TITLES[1], TITLES[2]] and result["rounds"] == 2
    assert result["dropped"] == [{"title": TITLES[0], "round": 1, "why": "it already exists"}]
    second = world.roles_asked(roles.IDEATOR)[1]
    assert second["wanted"] == 1 and second["defeated"] == [{"title": TITLES[0], "why": "it already exists"}]


def test_an_objection_the_critic_does_not_support_counts_for_nothing():
    world = World([[idea(TITLES[0])]], [[doubt("r1i1", "nobody wants it")]])
    result = run(world, wanted=1)
    assert result["ideas"][0]["objections"] == [] and result["ideas"][0]["unsupported_objections"] == 1


def test_a_supported_minor_objection_stays_on_the_surviving_idea():
    world = World([[idea(TITLES[0])]], [[doubt("r1i1", "export is hard", fatal=False)]], supported=["export is hard"])
    assert run(world, wanted=1)["ideas"][0]["objections"][0]["text"] == "export is hard"


def test_there_are_never_more_than_three_rounds_and_defeated_ideas_stay_out():
    rounds = [[idea(f"Idea {n}")] for n in range(6)]
    objections = [[doubt(f"r{n}i1", "fatal flaw")] for n in range(1, 7)]
    world = World(rounds, objections, supported=["fatal flaw"])
    result = run(world, wanted=1)
    assert result["rounds"] == 3 and result["ideas"] == [] and len(result["dropped"]) == 3
    assert len(world.roles_asked(roles.IDEATOR)) == 3
    assert [r["input"]["round"] for r in world.records()] == [1, 2, 3]


def test_the_round_limit_is_the_one_in_the_verdict_rules():
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "services/verdict/scd_verdict/defaults.json"
    assert debate.MAX_ROUNDS == json.loads(path.read_text("utf-8"))["debate"]["max_rounds"]


def post(path, body):
    return app.service.handle("POST", path, json.dumps(body).encode())


def test_the_debate_route(monkeypatch):
    world = World([[idea(TITLES[0])]])
    monkeypatch.setattr(app, "others", world.others)
    profile = {**{k: v for k, v in STUDENT.items() if k != "available_hours"}, "user_id": "u1"}
    status, answer = post("/debate", {"profile": profile, "count": 1})
    assert status == 200 and answer["ideas"][0]["title"] == TITLES[0]
    assert "u1" not in json.dumps(world.roles_asked(roles.IDEATOR))
    assert world.roles_asked(roles.IDEATOR)[0]["student"]["available_hours"] == 200
    assert post("/debate", {"profile": profile, "niche": "gardening"})[0] == 404


@pytest.mark.parametrize("change", [{"profile": None}, {"profile": {}}, {"count": 0}, {"count": 9}, {"niche": ""}])
def test_bad_debate_requests(change):
    profile = {k: v for k, v in STUDENT.items() if k != "available_hours"}
    assert post("/debate", {"profile": profile, **change})[0] == 400


def test_the_debate_stops_openly_when_a_service_is_down(monkeypatch):
    world = World([])
    monkeypatch.setattr(app, "others", world.others)
    world.others.send = lambda *_: (503, None)
    profile = {k: v for k, v in STUDENT.items() if k != "available_hours"}
    status, answer = post("/debate", {"profile": profile})
    assert status == 503 and "niches" in answer["error"]


def test_the_skeptic_for_a_validate_run_cites_only_what_it_was_given(monkeypatch):
    good = {"dimension": "risk", "text": "it stores grades", "evidence_ids": ["e1"]}
    raised = [good, {**good, "dimension": "learning"}, {**good, "evidence_ids": ["zz"]}]

    def send(method, url, body, run_id, timeout):
        return 200, {"content": json.dumps({"objections": raised})}

    monkeypatch.setattr(app.others, "send", send)
    body = {"idea": "x", "evidence": [{"evidence_id": "e1", "quote": "q"}], "scores": [{"dimension": "risk"}]}
    assert post("/objections", body) == (200, {"objections": [good]})
    assert post("/objections", {"idea": "x"})[0] == 400
    monkeypatch.setattr(app.others, "send", lambda *_: (502, None))
    assert post("/objections", body)[0] == 503
