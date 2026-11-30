"""The steps that happen today reach the trace under the request's run id (ARC-006, OPS-001)."""

import importlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for name in ("tools", "kb", "scouts", "verdict", "scorer", "gateway", "critic"):
    sys.path.insert(0, str(ROOT / "services" / name))


class Capture:
    def __init__(self):
        self.records = []

    def record(self, run_id, kind, tool=None, input=None, output=None, **extra):
        self.records.append({"run_id": run_id, "kind": kind, "tool": tool, "input": input, "output": output, **extra})
        return 1


@pytest.fixture
def load(monkeypatch):
    def loader(name):
        app = importlib.import_module(f"scd_{name}.app")
        capture = Capture()
        monkeypatch.setattr(app, "tracer", capture)
        return app, capture

    return loader


def post(app, path, body, run="run-9"):
    return app.service.handle("POST", path, json.dumps(body).encode(), {"X-Run-Id": run})


def test_fetches_and_refusals_are_traced(load, monkeypatch):
    app, capture = load("tools")
    monkeypatch.setattr(app.fetcher, "fetch", lambda *a: {"content": "{}", "cached": True})
    assert post(app, "/fetch", {"url": "https://api.github.com/x"})[0] == 200
    post(app, "/fetch", {"url": "https://api.github.com/x", "method": "GET"}, "run-8")
    assert [(r["run_id"], r["kind"], r["tool"], r["cache_hit"], r["error"]) for r in capture.records][0] == (
        "run-9", "tool_call", "fetch", True, None)
    assert capture.records[1]["run_id"] == "run-8" and capture.records[0]["output"]["content"] == "{}"


def test_model_calls_record_tokens_model_and_errors(load, monkeypatch):
    app, capture = load("tools")
    answer = {"content": "ok", "model": "m1", "usage": {"prompt_tokens": 7, "completion_tokens": 3}}
    monkeypatch.setattr(app.proxy, "complete", lambda body, run: answer)
    post(app, "/llm", {"messages": [], "run_id": "from-body"})
    first = capture.records[0]
    assert (first["run_id"], first["kind"], first["tokens_in"], first["tokens_out"], first["model"]) == (
        "from-body", "llm_call", 7, 3, "m1")

    def unavailable(body, run):
        raise app.llm.Unavailable("no key")

    monkeypatch.setattr(app.proxy, "complete", unavailable)
    assert post(app, "/llm", {"messages": []})[0] == 503
    assert capture.records[1]["error"] == "no key"


def test_searches_are_traced_even_when_they_fail(load):
    app, capture = load("kb")
    assert post(app, "/search", {"query": "planner"})[0] == 503  # no database in tests
    assert (capture.records[0]["tool"], capture.records[0]["run_id"]) == ("search", "run-9")
    assert capture.records[0]["error"]


def test_scouting_is_traced_and_the_run_id_travels_to_the_tool_layer(load, monkeypatch):
    app, capture = load("scouts")
    seen = []

    def collect(source, tools, limit, query):
        seen.append(app.current_run.get())
        return [{"title": "x"}], None

    monkeypatch.setattr(app.run, "collect", collect)
    assert post(app, "/scout", {"source": "github"})[0] == 200
    assert seen == ["run-9"] and capture.records[0]["output"]["items"] == [{"title": "x"}]


def test_a_verdict_is_traced_by_the_engine(load, monkeypatch):
    app, capture = load("verdict")
    decided = {"run_id": "run-7", "idea_id": "i1", "version": 2, "verdict": "GO", "score": 80.0, "stability": "STABLE"}
    monkeypatch.setattr(app.api, "verdict", lambda body, run: decided)
    monkeypatch.setattr(app.api, "whatif", lambda body, run: {**decided, "hypothetical": True})
    assert post(app, "/verdict", {})[0] == 200 and post(app, "/whatif", {})[0] == 200
    assert [(r["run_id"], r["tool"], r["kind"]) for r in capture.records] == [
        ("run-7", "verdict", "tool_call"), ("run-9", "whatif", "tool_call")]
    assert capture.records[0]["output"] == {"verdict": "GO", "score": 80.0, "stability": "STABLE"}


@pytest.mark.parametrize(("outcome", "status", "error"), [
    ({"dimension": "risk", "score": 3}, 200, None), ("Abstain", 422, None), ("Unavailable", 503, "no model")])
def test_each_score_request_is_traced_by_the_scorer(load, monkeypatch, outcome, status, error):
    app, capture = load("scorer")

    def score(body, ask, run):
        if isinstance(outcome, dict):
            return outcome
        raise getattr(app.scoring, outcome)("no model")

    monkeypatch.setattr(app.scoring, "score", score)
    assert post(app, "/score", {"rubric": {"dimension": "risk", "version": 1}})[0] == status
    (record,) = capture.records
    assert (record["run_id"], record["tool"], record["kind"], record["error"]) == ("run-9", "score", "tool_call", error)
    assert record["input"] == {"dimension": "risk", "rubric_version": 1}


def test_the_gateway_traces_what_it_asks_of_a_run_but_not_each_look(load, monkeypatch):
    app, capture = load("gateway")
    answers = {"POST": (202, {"run_id": "r5", "state": "intake"}), "GET": (200, {"run_id": "r5"})}
    monkeypatch.setattr(app, "orchestrator", lambda method, path, body=None: answers[method])
    app.orchestrate("POST", "/runs", {"profile": {"user_id": "u1"}})
    app.orchestrate("GET", "/runs/r5")
    (record,) = capture.records
    assert (record["run_id"], record["tool"]) == ("r5", "run_request")
    assert record["input"] == {"path": "/runs"} and record["output"] == {"status": 202, "state": "intake"}


def test_an_allowed_input_is_traced_without_its_text(load):
    app, capture = load("critic")
    post(app, "/input", {"text": "A study planner", "kind": "idea"})
    (record,) = capture.records
    assert record["tool"] == "input_rail" and record["output"] == {"blocked": []}
    assert "planner" not in json.dumps(record)


def test_every_module_service_records_its_work():
    """M13 stores the records and the UI has no server side; every other service writes some (ARC-006)."""
    silent = [path.parent.name for path in sorted(ROOT.glob("services/*/scd_*/app.py"))
              if path.parent.name != "scd_agentops" and not any(
                  "tracer.record(" in source.read_text("utf-8")
                  for source in path.parent.glob("*.py") if source.name != "trace.py")]
    assert silent == []


def test_every_service_that_records_is_told_where_the_trace_store_is():
    """A tracer without TRACE_URL drops its records, so the cluster manifest has to set it."""
    documents = (ROOT / "k8s/apps.yaml").read_text("utf-8").split("\n---\n")
    deployments = {name[1]: text for text in documents
                   if "kind: Deployment" in text and (name := re.search(r"metadata: \{ name: ([a-z-]+),", text))}
    recording = [path.parents[1].name for path in sorted(ROOT.glob("services/*/scd_*/app.py"))
                 if path.parent.name != "scd_agentops"]
    assert [name for name in recording if "key: TRACE_URL" not in deployments[name]] == []
