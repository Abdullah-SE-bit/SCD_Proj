"""Ideator and Gap Analyst: what goes in, and what is accepted back (DSC-001, M08-001, M08-002)."""

import json

import pytest
from scd_ideation import calls, material, roles

NICHES = [{"name": "study", "title": "Study tools", "label": "flat", "n_cards": 40, "gaps": [
    {"card_id": "card_a", "url": "https://x/a", "source": "github", "quote": "I wish decks synced"},
    {"card_id": "card_a", "url": "https://x/a", "source": "github", "quote": "it lacks export"}]},
    {"name": "hiring", "title": "Hiring", "label": "rising", "n_cards": 90,
     "gaps": [{"card_id": "card_b", "url": "https://x/b", "source": "hackernews", "quote": "screening is slow"}]},
    {"name": "empty", "title": "Empty", "label": "rising", "n_cards": 500, "gaps": []}]
IDEA = {"title": "Deck sync", "text": "Syncs decks.", "niche": "study", "gap_ids": ["card_a#c0"], "effort_hours": 80}


def test_niches_follow_the_request_then_interests_then_rising():
    assert [n["name"] for n in material.choose(NICHES, [], None)] == ["hiring", "study"]
    assert [n["name"] for n in material.choose(NICHES, ["study"], None)] == ["study", "hiring"]
    assert [n["name"] for n in material.choose(NICHES, [], "study tools")] == ["study"]
    for wanted in ("gardening", "empty"):
        with pytest.raises(material.NoNiche):
            material.choose(NICHES, [], wanted)


def test_gaps_become_evidence_that_links_to_its_card():
    gaps = material.gap_evidence(NICHES[:2], "2026-11")
    assert sorted(gaps) == ["card_a#c0", "card_b#c0"] and gaps["card_a#c0"]["quote"] == "I wish decks synced"
    assert gaps["card_b#c0"]["url"] == "https://x/b" and gaps["card_b#c0"]["niche"] == "hiring"


@pytest.mark.parametrize("change", [{"gap_ids": []}, {"gap_ids": ["made_up#c0"]}, {"niche": "other"},
                                    {"effort_hours": "many"}, {"effort_hours": 0}, {"title": ""}])
def test_an_idea_without_gap_evidence_or_an_estimate_is_thrown_away(change):
    answer = {"ideas": [{**IDEA, **change}, IDEA]}
    kept = roles.proposals(answer, {"study"}, {"card_a#c0"}, 5)
    assert kept == [IDEA]
    with pytest.raises(ValueError, match="cites"):
        roles.proposals({"ideas": [{**IDEA, **change}]}, {"study"}, {"card_a#c0"}, 5)


def test_only_as_many_ideas_as_wanted_are_kept():
    assert len(roles.proposals({"ideas": [IDEA] * 4}, {"study"}, {"card_a#c0"}, 2)) == 2


def test_the_analysts_points_must_cite_supplied_evidence():
    point = {"text": "no export", "evidence_ids": ["e1"]}
    answer = {"ideas": [{"idea_id": "i1", "complaints": [point, {**point, "evidence_ids": ["zz"]}],
                         "missing_features": "none"}, {"idea_id": "unknown", "complaints": [point]}]}
    assert roles.analysis(answer, {"i1"}, {"e1"}) == {"i1": {"complaints": [point], "missing_features": []}}


def others(*replies):
    queue, sent = list(replies), []

    def send(method, url, body, run_id, timeout):
        sent.append((method, url, body))
        return queue.pop(0)

    return calls.Others("http://tools", "http://analyst", "http://kb", "http://critic", send), sent


def reply(value):
    return 200, {"content": value if isinstance(value, str) else json.dumps(value)}


def test_a_role_is_asked_again_once_when_its_answer_is_unusable():
    service, sent = others(reply("not json"), reply({"ideas": [IDEA]}))
    check = lambda a: roles.proposals(a, {"study"}, {"card_a#c0"}, 1)  # noqa: E731
    assert service.ask("system", {"x": 1}, check, "run-1") == [IDEA]
    assert sent[0][1] == "http://tools/llm" and "refused" in sent[1][2]["messages"][-1]["content"]


@pytest.mark.parametrize("replies", [[reply("x"), reply("y")], [(502, None)]])
def test_without_a_usable_answer_the_role_fails(replies):
    service, _ = others(*replies)
    with pytest.raises(calls.Unavailable):
        service.ask("system", {}, lambda a: a, "run-1")


def test_the_other_services_are_asked_at_their_routes():
    service, sent = others((200, {"niches": NICHES}), (200, [{"evidence_id": "e"}]),
                           (200, {"results": [{"claim_id": "a", "supported": True},
                                              {"claim_id": "b", "supported": False}]}))
    assert service.niches("r") == {"niches": NICHES} and service.search("q" * 900, "r") == [{"evidence_id": "e"}]
    assert service.supported([], [], "r") == {"a"}
    assert [(m, u) for m, u, _ in sent] == [("GET", "http://analyst/niches"), ("POST", "http://kb/search"),
                                            ("POST", "http://critic/check")]
    assert len(sent[1][2]["query"]) == 500


def limited(seconds):
    return 502, {"error": "the provider answered 429", "retry_after": seconds}


def patient(*replies):
    queue, waits = list(replies), []
    service = calls.Others("http://t", "http://a", "http://k", "http://c", lambda *_: queue.pop(0), waits.append)
    return service, waits


def test_the_debate_waits_when_the_model_says_how_long():
    service, waits = patient(limited("100"), limited(0.2), reply([IDEA]))
    assert service.ask("system", {}, lambda a: a, "run-1") == [IDEA] and waits == [100.0, 1.0]


@pytest.mark.parametrize("replies,slept", [([limited("200"), limited("200")], [200.0]),
                                           ([limited("3600")], []), ([limited(None)], []),
                                           ([limited("1")] * 5, [1.0] * 4)])
def test_the_waiting_is_bounded(replies, slept):
    service, waits = patient(*replies)
    with pytest.raises(calls.Unavailable, match="502"):
        service.ask("system", {}, lambda a: a, "run-1")
    assert waits == slept


def test_an_unreachable_service_is_reported():
    def down(*_):
        raise ConnectionError()

    with pytest.raises(calls.Unavailable, match="unreachable"):
        calls.Others("http://t", "http://a", "http://k", "http://c", down).niches("r")
