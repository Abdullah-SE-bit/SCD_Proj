"""The steps that happen today reach the trace under the request's run id (ARC-006, OPS-001)."""

import importlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
for name in ("tools", "kb", "scouts"):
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
