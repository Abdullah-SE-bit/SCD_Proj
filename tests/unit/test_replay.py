"""A stored run replays to the same decisions, through the real verdict engine and trace store (OPS-002)."""

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for name in ("agentops", "verdict"):
    sys.path.insert(0, str(ROOT / "services" / name))

agentops = importlib.import_module("scd_agentops.app")
replay = importlib.import_module("scd_agentops.replay")
store_module = importlib.import_module("scd_agentops.store")
trace = importlib.import_module("scd_agentops.trace")
verdict = importlib.import_module("scd_verdict.app")
fixtures = importlib.import_module("verdict_fixtures")

REQUEST = {"scores": list(fixtures.scores().values()), "profile": fixtures.PROFILE, "config": {},
           "evidence": fixtures.EVIDENCE}


def decide(body):
    return verdict.service.handle("POST", "/verdict", json.dumps(body).encode(), {})[1]


@pytest.fixture
def stored(monkeypatch):
    """A run recorded through the trace client into the trace store: a search, then a verdict decision."""
    monkeypatch.setattr(agentops, "store", store_module.Store())

    def send(url, record):
        assert agentops.service.handle("POST", "/trace", json.dumps(record).encode(), {})[0] == 200

    client = trace.Tracer("orchestrator", "http://agentops:8000", send)
    searched = client.record("run-1", "tool_call", "search", {"query": "planner"}, {"items": []})
    client.record("run-1", "decision", "verdict", REQUEST, decide(REQUEST), parent_step=searched)
    assert client.flush()
    return agentops.service.handle("GET", "/runs/run-1/trace")[1]


def run(records, replayers=None):
    return replay.main(["run-1"], fetch=lambda url: records, replayers=replayers or {"verdict": decide})


def report(capsys):
    """The replay's own lines; the services print their logs to the same stream."""
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    return [line for line in lines if "result" in line]


def test_the_replayed_decision_is_the_recorded_one(stored, capsys):
    capsys.readouterr()
    assert run(stored) == 0
    assert [(line["tool"], line["result"]) for line in report(capsys)] == [("search", "recorded"), ("verdict", "same")]


def test_a_changed_rule_shows_up_as_a_difference(stored, capsys):
    stricter = {"verdict": lambda recorded: decide(recorded | {"config": {"thresholds": {"T_go": 80}}})}
    capsys.readouterr()
    assert run(stored, stricter) == 1
    last = report(capsys)[-1]
    assert last["result"] == "different" and "verdict" in last["detail"]


def test_a_failing_service_is_a_failure(stored):
    def down(recorded):
        raise OSError("down")

    assert run(stored, {"verdict": down}) == 1


def test_a_run_without_replayable_decisions_says_so(stored):
    assert run([stored[0]]) == 2
    assert run([{**stored[1], "tool": "something else"}]) == 2
    assert run([{**stored[1], "input": {"truncated": True}}]) == 2


def test_an_unreadable_trace(capsys):
    def missing(url):
        raise OSError("404")

    assert replay.main(["nothing"], fetch=missing) == 2
    assert "cannot read" in capsys.readouterr().err
