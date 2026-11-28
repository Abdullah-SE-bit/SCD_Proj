"""Retrieval quality gate (M06-006, CIC-003, CMN-006): the search code must not score below the stored baseline."""

import json
from collections import Counter
from pathlib import Path

import pytest
import retrieval_eval
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from scd_kb import search

HERE = Path(__file__).parent
SCHEMA = json.loads((HERE.parents[1] / "contracts/schemas/retrieval-query.schema.json").read_text("utf-8"))


def baseline():
    return json.loads((HERE / "baseline.json").read_text("utf-8"))


def test_a_card_found_twice_counts_once():
    results = [{"card_id": c} for c in ["x", "x", "a", "y", "z", "w", "b"]]
    # the first five cards are x a y z w: one of four relevant cards, the first of them second
    assert retrieval_eval.score(results, {"a", "b", "c", "d"}) == (0.25, 0.5)


def test_finding_nothing_scores_zero():
    assert retrieval_eval.score([{"card_id": "x"}], {"a"}) == (0.0, 0.0)


def test_there_are_at_least_20_queries_split_between_both_members():
    queries = retrieval_eval.queries()
    for query in queries:
        Draft202012Validator(SCHEMA).validate(query)
    assert len(queries) >= 20 and len({q["query_id"] for q in queries}) == len(queries)
    authors = Counter(q["author"] for q in queries)
    assert len(authors) == 2 and min(authors.values()) >= 10


def test_the_recording_belongs_to_these_queries():
    recorded = retrieval_eval.snapshot()["queries"]
    assert {q["query_id"]: q["query"] for q in retrieval_eval.queries()} == {
        i: r["query"] for i, r in recorded.items()}


def test_the_replay_returns_what_the_live_search_returned():
    recorded = retrieval_eval.snapshot()["queries"]
    engine = retrieval_eval.replay()
    for query in retrieval_eval.queries():
        assert [r["evidence_id"] for r in engine.query(query["query"])] == recorded[query["query_id"]]["live"]


def test_search_is_not_below_the_baseline():
    assert retrieval_eval.shortfalls(retrieval_eval.measure()["hybrid_reranked"], baseline()) == []


@pytest.mark.parametrize("name, broken", [
    ("RESULTS", 1),  # fewer results returned
    ("fused", lambda *rankings: [c for ranking in rankings for c in ranking][::-1]),  # worst candidates first
    ("by_words", lambda query, chunks, limit: chunks[:limit]),  # word search ignores the query
])
def test_a_seeded_regression_fails_the_gate(monkeypatch, name, broken):
    monkeypatch.setattr(search, name, broken)
    assert retrieval_eval.shortfalls(retrieval_eval.measure()["hybrid_reranked"], baseline())


def test_a_drop_in_either_score_is_reported():
    stored = {"recall_at_5": 0.5, "mrr": 0.5}
    assert retrieval_eval.shortfalls({"recall_at_5": 0.5, "mrr": 0.5}, stored) == []
    assert len(retrieval_eval.shortfalls({"recall_at_5": 0.4999, "mrr": 0.4}, stored)) == 2
