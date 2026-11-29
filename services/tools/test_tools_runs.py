"""Hard per-run caps in the tool layer: pages, money and tokens (OPS-003)."""

import json
from pathlib import Path

import pytest
from scd_tools import app, llm, runs
from test_tools_llm import BODY, ENV, answer
from tools_fakes import Network


def post(run):
    return app.service.handle("POST", "/fetch", json.dumps({"url": "https://api.github.com/x"}).encode(),
                              {"X-Run-Id": run})


@pytest.fixture
def pages(monkeypatch):
    monkeypatch.setattr(app, "caps", runs.RunCaps(pages=2, cost_usd=1))
    answers = {"cached": False}
    monkeypatch.setattr(app.fetcher, "fetch", lambda *a: dict(answers, content="{}"))
    return answers


def test_the_page_cap_is_per_run(pages):
    assert [post("a")[0] for _ in range(3)] == [200, 200, 429]
    status, body = post("a")
    assert status == 429 and body["budget_exceeded"] and "pages" in body["error"]
    assert post("b")[0] == 200


def test_cached_answers_cost_no_page(pages):
    pages["cached"] = True
    assert {post("a")[0] for _ in range(10)} == {200}


def test_the_cost_cap_stops_a_model_call_before_it_is_sent():
    network = Network(answer(50), answer(50))
    price = {"input": 1.0, "output": 1.0}  # dollars per 1000 tokens, a test price
    caps = runs.RunCaps(pages=10, cost_usd=0.25)
    proxy = llm.Proxy(network.send, network.resolve, ENV, llm.Budget(10_000, 10_000), caps, price)
    assert proxy.complete(BODY, "run-1")["cost_usd"] == 0.0  # the recorded answer reports only a total
    caps.add("run-1", "cost_usd", 0.2)
    with pytest.raises(llm.OverBudget, match="cost_usd"):
        proxy.complete(BODY, "run-1")
    assert len(network.calls) == 1


def test_the_token_cap_and_defaults_come_from_the_budget_file():
    root = Path(__file__).resolve().parents[2]
    shared = json.loads((root / "config/budgets.json").read_text("utf-8"))
    assert runs.load() == shared
    assert (llm.RUN_CAP, llm.DAY_CAP) == (shared["hard"]["tokens"], shared["per_day"]["tokens"])


def test_only_recent_runs_are_remembered():
    caps = runs.RunCaps(pages=1, cost_usd=1, size=2)
    for name in "abc":
        caps.add(name, "pages", 1)
    assert list(caps.used) == ["b", "c"]
