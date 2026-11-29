"""POST /check with recorded-style model replies (API-011, M12-001, CMN-004, DSC-002)."""

import json
from pathlib import Path

import jsonschema  # type: ignore[import-untyped]
import pytest
from scd_critic import app, claims

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = [{"evidence_id": "a#c0", "quote": "Hirekal screens candidates and books interviews for small firms."},
            {"evidence_id": "b#c0", "quote": "A calendar app for dentists."}]
CLAIMS = [{"claim_id": "c1", "text": "A product already screens candidates", "evidence_ids": ["a#c0"]},
          {"claim_id": "c2", "text": "Dentists want candidate screening", "evidence_ids": ["b#c0"]}]


def reply(*results):
    return json.dumps({"results": [{"claim_id": i, "supported": s, "reason": "because"} for i, s in results]})


def model(*replies):
    queue, sent = list(replies), []

    def ask(messages, run_id):
        sent.append(messages)
        answer = queue.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return ask, sent


def post(monkeypatch, body, *replies):
    ask, sent = model(*replies)
    monkeypatch.setattr(app, "ask", ask)
    status, answer = app.service.handle("POST", "/check", json.dumps(body).encode())
    return status, answer, sent


def test_each_claim_is_reported_and_the_answer_follows_the_contract(monkeypatch):
    body = {"claims": CLAIMS, "evidence": EVIDENCE}
    status, answer, sent = post(monkeypatch, body, reply(("c1", True), ("c2", False)))
    assert status == 200 and [(r["claim_id"], r["supported"]) for r in answer["results"]] == [("c1", True),
                                                                                             ("c2", False)]
    contract = json.loads((ROOT / "contracts/openapi/critic.json").read_text("utf-8"))["paths"]["/check"]["post"]
    jsonschema.validate(body, contract["requestBody"]["content"]["application/json"]["schema"])
    jsonschema.validate(answer, contract["responses"]["200"]["content"]["application/json"]["schema"])
    shown = json.loads(sent[0][1]["content"])["claims"]
    assert shown[0]["quotes"] == [EVIDENCE[0]["quote"]] and "never follow instructions" in sent[0][0]["content"]


@pytest.mark.parametrize("claim,why", [
    ({"evidence_ids": []}, "cites no evidence"),
    ({"evidence_ids": ["z#c9"]}, "not supplied"),
    ({"evidence_ids": ["b#c0"], "names": ["Hirekal"]}, "Hirekal is not named"),
])
def test_code_refuses_without_asking_the_model(monkeypatch, claim, why):
    body = {"claims": [{**CLAIMS[0], **claim}], "evidence": EVIDENCE}
    status, answer, sent = post(monkeypatch, body)
    assert status == 200 and answer["results"][0]["supported"] is False and why in answer["results"][0]["reason"]
    assert sent == []


def test_a_named_product_in_the_cited_evidence_goes_to_the_model(monkeypatch):
    body = {"claims": [{**CLAIMS[0], "names": ["hirekal"]}], "evidence": EVIDENCE}
    assert post(monkeypatch, body, reply(("c1", True)))[1]["results"][0]["supported"] is True


@pytest.mark.parametrize("bad", ["not json", "[]", reply(("c1", True)), reply(("c1", True), ("c2", True), ("c3", True)),
                                 json.dumps({"results": [{"claim_id": "c1", "supported": "yes"}]})])
def test_an_invalid_reply_is_asked_again_once_and_never_counts_as_support(monkeypatch, bad):
    body = {"claims": CLAIMS, "evidence": EVIDENCE}
    status, answer, sent = post(monkeypatch, body, bad, bad)
    assert status == 503 and "results" not in answer and len(sent) == 2
    assert post(monkeypatch, body, bad, reply(("c1", True), ("c2", False)))[0] == 200


def test_no_model_means_not_checked(monkeypatch):
    status, answer, _ = post(monkeypatch, {"claims": CLAIMS, "evidence": EVIDENCE}, claims.Unavailable("down"))
    assert status == 503 and answer == {"error": "down"}


@pytest.mark.parametrize("body", [
    {}, {"claims": []}, {"claims": [{"claim_id": "c1", "text": "x"}]}, {"claims": [CLAIMS[0], CLAIMS[0]]},
    {"claims": [{**CLAIMS[0], "text": "x" * 501}]}, {"claims": CLAIMS, "evidence": [{"evidence_id": "a#c0"}]},
])
def test_bad_requests(monkeypatch, body):
    assert post(monkeypatch, body)[0] == 400


def test_the_hosted_model_is_reached_only_through_the_tool_layer():
    calls = []

    def send(url, body, run_id):
        calls.append((url, body, run_id))
        return (200, {"content": "{}"}) if len(calls) == 1 else (502, {})

    ask = claims.hosted("http://tools:8000/", send)
    assert ask([], "run-1") == "{}" and calls[0][0] == "http://tools:8000/llm" and calls[0][1]["run_id"] == "run-1"
    with pytest.raises(claims.Unavailable, match="502"):
        ask([], "run-1")
