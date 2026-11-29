"""M9: computed features and four scorers running in parallel (M09-001 to M09-004, VAL-003, VAL-004). The cards and
the scoring answers here are invented."""

import datetime
import json
import threading
import time
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from scd_validators import app, features, team
from scd_validators.trace import Tracer

ROOT = Path(__file__).resolve().parents[2]
DIMENSIONS = ("demand_pain", "competition", "differentiation", "feasibility", "risk", "learning")
PROFILE = {"user_id": "u1", "skills": ["python"], "hours_per_week": 10, "weeks_available": 8, "team_size": 2,
           "compute": "laptop", "goal": "portfolio", "interests": ["testing", "robotics"]}
IDEA = "Python tool that checks broken links in README files"


def item(n, quote, source="github", url=None):
    return {"evidence_id": f"card_{n}#c0", "card_id": f"card_{n}", "quote": quote, "source": source,
            "url": url or f"https://example.org/{n}", "retrieved_at": "2026-11-28T10:00:00+00:00"}


EVIDENCE = [item(1, "A Python tool that checks broken links in README files"),
            item(2, "I wish my editor found broken links, checking README files by hand is painful", "hackernews"),
            item(3, "A recipe sharing app with a React front end for testing dishes", "producthunt"),
            item(1, "Second chunk of the first card: it needs a GitHub API token")]


def compute(idea=IDEA, evidence=EVIDENCE, profile=PROFILE):
    return features.compute(idea, profile, evidence)


@pytest.mark.parametrize("dimension", DIMENSIONS)
def test_every_rubric_feature_is_computed_or_marked_unknown(dimension):
    rubric = json.loads((ROOT / f"rubrics/{dimension}.json").read_text("utf-8"))
    expected = set(rubric["features"]) - {"estimated_hours"}  # judged by the model, with evidence
    assert set(compute()[dimension]) == expected


def test_features_are_the_same_for_the_same_data():
    assert compute() == compute()
    assert compute(evidence=EVIDENCE[::-1]) == compute()


def test_demand_counts_sources_and_platforms_once():
    demand = compute()["demand_pain"]
    assert (demand["n_sources"], demand["n_platforms"], demand["complaint_count"]) == (3, 3, 1)
    assert demand["trend_growth"] is None  # no publication dates in evidence: never guessed


def test_similar_cards_are_found_by_shared_words():
    found = compute()
    assert found["differentiation"]["max_similarity"] == 1.0
    assert found["differentiation"]["n_similar_cards"] == found["competition"]["n_direct_competitors"] == 2
    assert found["competition"]["niche_saturation"] == round(2 / 3, 4)
    assert found["differentiation"]["uncovered_gap_count"] == 1  # one similar card shows users missing something


def test_hours_skills_and_compute_come_from_the_profile():
    feasibility = compute()["feasibility"]
    assert (feasibility["available_hours"], feasibility["compute_fit"]) == (160, True)
    assert feasibility["skill_gap_count"] == 1  # react is mentioned and not in the profile
    heavy = compute(idea="Train a large language model from scratch")["feasibility"]
    assert heavy["compute_fit"] is False
    assert compute(idea="Train a large model", profile={**PROFILE, "compute": "paid"})["feasibility"]["compute_fit"]


def test_risk_flags_data_platforms_and_law():
    risk = compute(idea="Scrape Instagram profiles and store students' health records")["risk"]
    assert risk["sensitive_data"] is True and risk["platform_dependency_count"] == 2  # instagram, github (evidence)
    assert risk["legal_concern_count"] >= 1 and risk["safety_concern"] is False


def test_learning_compares_the_work_with_what_the_student_wants():
    learning = compute()["learning"]
    assert learning["wanted_skill_overlap"] == 0.5 and learning["new_skill_count"] == 1
    assert learning["goal_match"] is None


def record(dimension, evidence_ids=("card_1#c0",), **change):
    return {"dimension": dimension, "score": 3, "confidence": 0.6, "evidence_ids": list(evidence_ids),
            "features": {}, "reason": "stand-in", "rubric_version": f"{dimension}@v1", "model": "stand-in", **change}


def scorer(reply=record):
    def ask(sent, run_id):
        return reply(sent["rubric"]["dimension"])

    return ask


def run(ask=None, idea=IDEA, evidence=EVIDENCE):
    return team.validate(idea, PROFILE, evidence, ask or scorer(), "run-1")


def test_four_scorers_have_their_own_dimensions_and_tools():
    assert list(team.SCORERS) == ["demand_pain", "competition", "feasibility", "risk"]
    assert sorted(d for s in team.SCORERS.values() for d in s.dimensions) == sorted(DIMENSIONS)
    assert len({s.tools for s in team.SCORERS.values()}) == 4


def test_each_score_request_carries_its_rubric_idea_evidence_and_features():
    sent = []

    def ask(body, run_id):
        sent.append((body, run_id))
        return record(body["rubric"]["dimension"])

    run(ask)
    assert len(sent) == 6 and {run_id for _, run_id in sent} == {"run-1"}
    for body, _ in sent:
        dimension = body["rubric"]["dimension"]
        assert body["rubric"] == json.loads((ROOT / f"rubrics/{dimension}.json").read_text("utf-8"))
        assert body["idea"] == IDEA and body["evidence"] == EVIDENCE and body["features"] == compute()[dimension]


def test_the_computed_features_are_part_of_each_score():
    answered = run(scorer(lambda d: record(d, features={"effort_hours": 100, "n_sources": 99})))
    scores = {s["dimension"]: s for s in answered["scores"]}
    assert set(scores) == set(DIMENSIONS) and answered["abstained"] == []
    # computed numbers win over anything sent back; the model's own facts are kept
    assert scores["demand_pain"]["features"]["n_sources"] == 3
    assert scores["feasibility"]["features"]["effort_hours"] == 100


def test_the_four_scorers_run_at_the_same_time():
    together = threading.Barrier(4, timeout=5)  # breaks unless four calls are open at once
    first = {s.dimensions[0] for s in team.SCORERS.values()}

    def ask(body, run_id):
        if body["rubric"]["dimension"] in first:
            together.wait()
        return record(body["rubric"]["dimension"])

    answered = run(ask)
    assert len(answered["scores"]) == 6
    spans = answered["timings"]
    assert [t["scorer"] for t in spans] == list(team.SCORERS)
    assert max(t["started"] for t in spans) < min(t["finished"] for t in spans)


def test_the_trace_shows_the_scorers_overlapping(monkeypatch):
    sent = []
    tracer = Tracer("validators", url="http://agentops:8000", send=lambda url, record: sent.append(record))
    monkeypatch.setattr(team, "tracer", tracer)
    together = threading.Barrier(4, timeout=5)

    def ask(body, run_id):
        if body["rubric"]["dimension"] in {s.dimensions[0] for s in team.SCORERS.values()}:
            together.wait()
            time.sleep(0.05)
        return record(body["rubric"]["dimension"])

    run(ask)
    assert tracer.flush()
    schema = json.loads((ROOT / "contracts/schemas/trace-record.schema.json").read_text("utf-8"))
    for found in sent:
        Draft202012Validator(schema).validate(found)
    assert sorted(r["tool"] for r in sent) == sorted(team.SCORERS) and {r["run_id"] for r in sent} == {"run-1"}
    assert all(r["kind"] == "tool_call" and r["output"]["scores"] and r["output"]["abstained"] == [] for r in sent)
    ends = [datetime.datetime.fromisoformat(r["ts"]).timestamp() for r in sent]
    starts = [end - r["latency_ms"] / 1000 for end, r in zip(ends, sent, strict=True)]
    assert max(starts) < min(ends)


@pytest.mark.parametrize("change, why", [
    ({"evidence_ids": []}, "cites no evidence"),
    ({"evidence_ids": ["card_404#c0"]}, "not retrieved"),
    ({"dimension": "learning"}, "another dimension"),
    ({"score": 9}, "invalid"),
])
def test_a_score_that_fails_the_evidence_check_becomes_an_abstention(change, why):
    def reply(dimension):
        return {**record(dimension), **change} if dimension == "risk" else record(dimension)

    answered = run(scorer(reply))
    assert [a["dimension"] for a in answered["abstained"]] == ["risk"]
    assert why in answered["abstained"][0]["reason"]
    assert "risk" not in {s["dimension"] for s in answered["scores"]}


def test_no_evidence_means_every_scorer_abstains_without_asking():
    answered = run(lambda *a: pytest.fail("no model call without evidence"), evidence=[])
    assert answered["scores"] == [] and sorted(a["dimension"] for a in answered["abstained"]) == sorted(DIMENSIONS)


def test_one_failing_scorer_never_stops_the_others():
    def reply(dimension):
        if dimension == "demand_pain":
            raise team.Abstained("the scoring model is unavailable")
        if dimension == "competition":
            raise RuntimeError("bug")
        return record(dimension)

    answered = run(scorer(reply))
    assert {a["dimension"]: a["reason"] for a in answered["abstained"]} == {
        "demand_pain": "the scoring model is unavailable", "competition": "the scorer failed (RuntimeError)"}
    assert len(answered["scores"]) == 4


@pytest.mark.parametrize("status, answer, reason", [
    (422, {"abstain": True, "reason": "no card is about this"}, "no card is about this"),
    (503, {"error": "x"}, "unavailable"),
    (500, {}, "unavailable"),
])
def test_the_scorer_client_turns_refusals_into_abstentions(status, answer, reason):
    ask = team.client("http://scorer:8000", lambda url, body, run_id: (status, answer))
    with pytest.raises(team.Abstained, match=reason):
        ask({}, "r")


def test_the_scorer_client_posts_to_score():
    seen = []
    ask = team.client("http://scorer:8000/", lambda *a: (seen.append(a), (200, {"dimension": "risk"}))[1])
    assert ask({"idea": "x"}, "r2") == {"dimension": "risk"}
    assert seen == [("http://scorer:8000/score", {"idea": "x"}, "r2")]


def post(sent):
    return app.service.handle("POST", "/scores", json.dumps(sent).encode(), {"X-Run-Id": "run-5"})


def test_the_service_answers_scores_and_abstentions(monkeypatch):
    monkeypatch.setattr(app, "ask", scorer())
    status, answered = post({"idea": IDEA, "profile": PROFILE, "evidence": EVIDENCE})
    assert status == 200 and answered["run_id"] == "run-5" and len(answered["scores"]) == 6
    schema = json.loads((ROOT / "contracts/schemas/dimension-score.schema.json").read_text("utf-8"))
    for found in answered["scores"]:
        Draft202012Validator(schema).validate(found)


@pytest.mark.parametrize("change", [
    {"idea": ""}, {"idea": 5}, {"profile": {}}, {"profile": {**PROFILE, "hours_per_week": "10"}},
    {"profile": {**PROFILE, "skills": "python"}}, {"evidence": None}, {"evidence": [{"evidence_id": "x"}]},
    {"evidence": [EVIDENCE[0]] * 51},
])
def test_the_service_refuses_bad_requests(monkeypatch, change):
    monkeypatch.setattr(app, "ask", lambda *a: pytest.fail("not asked"))
    assert post({"idea": IDEA, "profile": PROFILE, "evidence": EVIDENCE, **change})[0] == 400
