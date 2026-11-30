"""The six figures of the dashboard, computed from stored traces (OPS-008, M13-006)."""

import json
from pathlib import Path

import pytest
from scd_agentops import app
from scd_agentops.operations import figures
from scd_agentops.store import Store

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = json.loads((ROOT / "contracts/schemas/examples/trace-record.valid.json").read_text("utf-8"))


def step(agent, tool, kind="tool_call", input=None, output=None, **changes):
    return {**EXAMPLE, "run_id": "run_1", "agent": agent, "tool": tool, "kind": kind, "input": input,
            "output": output, "latency_ms": 0, "cost_usd": 0.0, "tokens_in": 0, "tokens_out": 0, "cache_hit": False,
            "error": None, **changes}


VERDICT_RUN = [
    step("tools", "chat", "llm_call", cost_usd=0.02, tokens_in=900, tokens_out=100, latency_ms=400),
    step("tools", "chat", "llm_call", cost_usd=0.04, tokens_in=500, tokens_out=500, latency_ms=800),
    step("orchestrator", "verdict", "decision"),
    step("orchestrator", "verdict", "decision"),  # the same run, decided again after the challenge
]


def test_cost_is_per_verdict_and_a_run_decided_twice_counts_once():
    other = [step("tools", "chat", "llm_call", cost_usd=5.0)]  # a run without a verdict is not part of it
    assert figures([VERDICT_RUN, other])["cost_per_verdict"] == {"verdicts": 1, "cost_usd": 0.06, "tokens": 2000}


def test_latency_is_per_agent_over_timed_steps_only():
    assert figures([VERDICT_RUN])["latency_ms"] == {"tools": {"calls": 2, "mean": 600.0, "max": 800}}


def test_cache_hit_rate_counts_page_fetches_and_verdict_lookups():
    run = [step("tools", "fetch", cache_hit=True), step("tools", "fetch"),
           step("profile", "verdict_cache", output={"hit": True}),
           step("profile", "verdict_cache", output={"hit": False}),
           step("tools", "chat", "llm_call")]
    assert figures([run])["cache"] == {"lookups": 4, "hits": 2, "rate": 0.5}


def test_fallbacks_are_scores_that_were_answered_without_a_score():
    run = [step("scorer", "score", output={"abstain": True, "reason": "the model gave no valid answer in 2 attempts"}),
           step("scorer", "score", output={"error": "no model"}, error="no model"),
           step("scorer", "score", output={"abstain": True, "reason": "Nothing here is about Ann's idea of a tutor."}),
           step("scorer", "score", output={"score": 3})]
    # what a model wrote about a student's idea is not repeated: the figures hold fixed texts only
    assert figures([run])["fallbacks"] == {
        "count": 3, "reasons": {"the model gave no valid answer in 2 attempts": 1, "no model": 1,
                                "the model abstained on the evidence": 1}}


def test_approvals_are_the_questions_asked_and_the_runs_stopped():
    run = [step("orchestrator", "transition", output={"to": "await_approval"}),
           step("orchestrator", "transition", input={"from": "await_approval"}, output={"to": "stopped"}),
           step("orchestrator", "transition", output={"to": "done"})]
    assert figures([run])["approvals"] == {"asked": 1, "stopped": 1}


def test_blocked_injections_are_refused_inputs_and_refused_claims_not_other_refusals():
    reason = "it contains instructions aimed at the model"
    run = [step("critic", "input_rail", output={"blocked": [reason]}),
           step("critic", "input_rail", output={"blocked": ["it contains personal data"]}),
           step("critic", "input_rail", output={"blocked": []}),
           step("critic", "check", output={"results": [{"supported": False, "reason": reason},
                                                       {"supported": True, "reason": ""}]})]
    assert figures([run])["blocked_injections"] == {"inputs": 1, "claims": 1}


def test_no_data_gives_no_rate_and_no_cost():
    empty = figures([])
    assert empty["cost_per_verdict"] == {"verdicts": 0, "cost_usd": None, "tokens": None}
    assert empty["cache"]["rate"] is None and empty["latency_ms"] == {}


def test_a_record_with_an_unexpected_output_does_not_break_the_figures():
    odd = [step("profile", "verdict_cache", output="cut off"), step("critic", "check", output={"results": None}),
           step("scorer", "score", output={"truncated": True}), step("orchestrator", "transition", output=None)]
    assert figures([odd])["fallbacks"]["count"] == 0


@pytest.mark.parametrize("folder", [False, True])
def test_metrics_carries_the_figures_of_every_stored_run(folder, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "store", Store(tmp_path / "traces" if folder else None))
    for number, item in enumerate(VERDICT_RUN):
        app.service.handle("POST", "/trace", json.dumps({**item, "step_id": number}).encode(), {})
    status, answer = app.service.handle("GET", "/metrics")
    assert status == 200 and answer["operations"]["cost_per_verdict"]["verdicts"] == 1
