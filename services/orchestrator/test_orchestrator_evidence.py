"""The evidence step: search, on-demand scouting and the page budget (VAL-002, USR-004)."""

import json
from pathlib import Path

import jsonschema  # type: ignore[import-untyped]
import pytest
from scd_orchestrator import evidence, steps
from scd_orchestrator.budget import Budget, OverBudget
from scd_orchestrator.clients import Unavailable
from scd_orchestrator.machine import Run
from scd_orchestrator.trace import Tracer

ROOT = Path(__file__).resolve().parents[2]
IDEA = "A flashcard scheduler that turns lecture slides into revision quizzes"


def found(n, source="github"):
    return {"evidence_id": f"{source}{n}#c0", "card_id": f"{source}{n}", "quote": "q", "source": source,
            "url": f"https://example.com/{source}/{n}", "retrieved_at": "2026-01-01"}


def item(n, title="Lecture flashcard scheduler", text="revision quizzes"):
    return {"source": "github", "external_id": f"x-{n}", "url": f"https://example.com/live/{n}", "title": title,
            "text": text, "created_at": None, "signals": {}, "retrieved_at": "2026-01-01"}


class Service:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def __call__(self, path, body, run_id="", method="POST"):
        self.asked.append(body)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def parts(search, scouted=()):
    kb = Service(search if isinstance(search, Exception) else (200, search))
    scouts = Service((200, {"items": list(scouted), "error": None}))
    services = steps.Services(kb, scouts, *[kb] * 5)
    return steps.Validate(services, Tracer("orchestrator", url="")), kb, scouts


def run_for(deep=False):
    return Run("u1", {"text": IDEA, "deep": deep, "profile": {}}, Budget.for_flow("validate"))


ENOUGH = [found(1), found(2), found(3, "hackernews")]


def test_enough_evidence_means_no_scouting():
    validate, _, scouts = parts(ENOUGH)
    run = run_for()
    assert validate.evidence(run) == "scorers" and run.out["evidence"] == ENOUGH
    assert scouts.asked == [] and run.budget.used["pages"] == 0


def test_thin_evidence_is_topped_up_by_scouting_that_stays_on_the_idea():
    unrelated = item(2, "A game about space trading", "ships and cargo")
    validate, _, scouts = parts([found(1)], [item(1), unrelated])
    run = run_for()
    validate.evidence(run)
    assert [i["evidence_id"] for i in run.out["evidence"]] == ["github1#c0", "live_github_x_1#c0"]
    assert scouts.asked == [{"source": "github", "limit": 10, "query": "flashcard scheduler"}]
    assert run.budget.used["pages"] == 1


def test_scouted_items_follow_the_evidence_contract():
    schema = json.loads((ROOT / "contracts/schemas/evidence-item.schema.json").read_text("utf-8"))
    jsonschema.validate(evidence.from_item(item("a/b #1")), schema)


def test_a_deep_search_states_its_pages_and_waits_before_fetching():
    validate, _, scouts = parts(ENOUGH)
    run = run_for(deep=True)
    with pytest.raises(OverBudget, match="a deep search needs 109 pages"):
        validate.evidence(run)
    assert scouts.asked == [] and run.budget.used["pages"] == 0


def test_an_approved_deep_search_runs_every_source():
    validate, _, scouts = parts(ENOUGH, [item(1)])
    run = run_for(deep=True)
    with pytest.raises(OverBudget):
        validate.evidence(run)
    run.budget.answer(True)
    validate.evidence(run)
    assert sorted({body["source"] for body in scouts.asked}) == ["github", "hackernews", "producthunt"]
    assert run.budget.used["pages"] == 109 and len(run.out["evidence"]) == 4  # the same page counts once


def test_a_declined_search_continues_with_what_the_knowledge_base_has():
    validate, _, scouts = parts(ENOUGH)
    run = run_for(deep=True)
    run.declined.add("evidence")
    validate.evidence(run)
    assert scouts.asked == [] and run.out["search_declined"] and run.out["evidence"] == ENOUGH


def test_a_failing_knowledge_base_is_reported_and_asked_again_next_time():
    validate, kb, _ = parts(Unavailable("down"), [item(1)])
    run = run_for()
    validate.evidence(run)
    assert run.out["problems"] == ["the knowledge base is unavailable"] and len(run.out["evidence"]) == 1
    validate.evidence(run)
    assert len(kb.asked) == 2


def test_the_same_idea_is_not_searched_twice():
    validate, kb, _ = parts(ENOUGH)
    run = run_for()
    validate.evidence(run)
    validate.evidence(run)
    assert len(kb.asked) == 1 and run.reused == ["evidence"]


def test_the_minimums_are_those_of_the_verdict_engine():
    path = ROOT / "services/verdict/scd_verdict/defaults.json"
    gate = json.loads(path.read_text("utf-8"))["evidence_gate"]
    assert (evidence.MIN_SOURCES, evidence.MIN_PLATFORMS) == (gate["min_sources"], gate["min_platforms"])


def test_an_idea_without_usable_words_is_not_scouted():
    assert evidence.plan("an app for it", deep=False) == [] and not evidence.relevant(item(1), "an app")
