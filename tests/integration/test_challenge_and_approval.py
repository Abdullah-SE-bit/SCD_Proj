"""The Validate run with the real critic: unsupported objections are dropped, a challenged claim is defended or
removed, and work over budget waits for approval (DSC-002, USR-008, M12-004). Model replies are fixtures.
"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for name in ("critic", "orchestrator"):
    sys.path.insert(0, str(ROOT / "services" / name))

from orchestrator_fakes import CITED, IDEA, PROFILE, World  # noqa: E402
from scd_critic import app as critic  # noqa: E402


def objection(text, evidence_id=CITED[0]):
    return {"dimension": "demand_pain", "text": text, "evidence_ids": [evidence_id]}


@pytest.fixture
def judged(monkeypatch):
    """The critic's model supports exactly the claims whose text holds the word "revision"."""
    def ask(messages, run_id):
        claims = json.loads(messages[1]["content"])["claims"]
        return json.dumps({"results": [{"claim_id": c["claim_id"], "supported": "revision" in c["claim"],
                                        "reason": "fixture"} for c in claims]})

    monkeypatch.setattr(critic, "ask", ask)


def through_the_critic(path, body, run_id=""):
    return critic.service.handle("POST", path, json.dumps(body).encode(), {"X-Run-Id": run_id})


def test_only_objections_the_critic_supports_move_the_score(judged):
    world = World()
    world.critic.reply = through_the_critic
    world.objections = [objection("students already plan revision elsewhere"), objection("nobody studies at all"),
                        objection("revision tools are free", "made_up#c0")]
    card = world.start().out["card"]
    assert [c["text"] for c in card["challenge"]["accepted"]] == ["students already plan revision elsewhere"]
    assert len(card["challenge"]["dropped"]) == 2 and card["challenge"]["notes"] == []
    assert card["verdict"]["score"] < card["before_challenge"]["score"]


@pytest.mark.parametrize("text,outcome", [("students struggle to plan revision", "defended"),
                                          ("dentists need this", "removed")])
def test_a_challenged_claim_is_defended_or_removed_with_a_reason(judged, text, outcome):
    claim = {"claim_id": "c1", "text": text, "evidence_ids": ["a#c0"]}
    status, answer = through_the_critic("/challenge", {"claim": claim, "evidence": [
        {"evidence_id": "a#c0", "quote": "students struggle to plan revision"}]})
    assert status == 200 and answer == {"claim_id": "c1", "outcome": outcome, "reason": "fixture"}


def test_a_challenge_without_a_claim_is_refused():
    assert through_the_critic("/challenge", {})[0] == 400


def test_work_over_budget_does_nothing_until_it_is_approved():
    world = World()
    run = world.flows.start({"profile": PROFILE, "idea": {"text": IDEA}, "deep": True})
    assert run.state == "await_approval" and world.scouts.asked == [] and run.budget.used["pages"] == 0
    world.flows.approve(run.run_id, {"approved": True})
    assert run.state == "done" and world.scouts.asked
