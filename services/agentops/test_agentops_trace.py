"""Writing and reading traces against the contract (M13-001, API-012, SCH-006)."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from scd_agentops import app
from scd_agentops.store import Store

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = json.loads((ROOT / "contracts/schemas/examples/trace-record.valid.json").read_text("utf-8"))
SCHEMA = Draft202012Validator(json.loads((ROOT / "contracts/schemas/trace-record.schema.json").read_text("utf-8")))


@pytest.fixture(params=["memory", "files"])
def store(request, tmp_path, monkeypatch):
    chosen = Store(tmp_path / "traces" if request.param == "files" else None)
    monkeypatch.setattr(app, "store", chosen)
    return chosen


def post(record):
    return app.service.handle("POST", "/trace", json.dumps(record).encode(), {})


def read(run_id):
    return app.service.handle("GET", f"/runs/{run_id}/trace")


def record(**changes):
    return {**EXAMPLE, "run_id": "run_1", **changes}


def test_a_run_is_read_back_in_time_order_and_matches_the_schema(store):
    assert post(record(step_id=2, ts="2026-01-01T00:00:02Z"))[0] == 200
    assert post(record(step_id=1, ts="2026-01-01T00:00:01Z"))[0] == 200
    post(record(run_id="run_2"))
    status, records = read("run_1")
    assert status == 200 and [r["step_id"] for r in records] == [1, 2]
    for item in records:
        SCHEMA.validate(item)


def test_unknown_or_crafted_run_ids(store):
    assert read("nothing")[0] == 404
    assert read("..")[0] == 404
    assert post(record(run_id="../escape"))[0] == 400


@pytest.mark.parametrize("change", [{"kind": "thought"}, {"step_id": -1}, {"step_id": True}, {"tokens_in": 1.5},
                                    {"cost_usd": -1}, {"latency_ms": float("inf")}, {"cache_hit": "no"},
                                    {"agent": ""}, {"parent_step": "1"}, {"tool": 5}])
def test_invalid_records_are_refused(store, change):
    assert post(record(**change))[0] == 400
    assert read("run_1")[0] == 404


def test_missing_fields_are_named_and_extra_fields_are_dropped(store):
    partial = record()
    del partial["ts"]
    assert "ts" in post(partial)[1]["error"]
    post(record(surprise="x"))
    assert "surprise" not in read("run_1")[1][0]


def test_metrics_count_kinds_errors_tokens_and_cost(store):
    post(record(kind="llm_call", tokens_in=10, tokens_out=5, cost_usd=0.002, error=None))
    post(record(kind="tool_call", error="timeout", cache_hit=True, tokens_in=0, tokens_out=0, cost_usd=0))
    metrics = app.service.handle("GET", "/metrics")[1]
    assert (metrics["records"], metrics["llm_call"], metrics["errors"], metrics["cache_hits"]) == (2, 1, 1, 1)
    assert metrics["tokens_in"] == 10 and metrics["cost_usd"] == 0.002


def test_files_survive_a_restart_and_a_broken_line(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "store", Store(tmp_path))
    post(record())
    with (tmp_path / "run_1.jsonl").open("a", encoding="utf-8") as handle:
        handle.write('{"cut off')
    monkeypatch.setattr(app, "store", Store(tmp_path))
    assert read("run_1")[0] == 200 and len(read("run_1")[1]) == 1


def test_not_ready_when_the_trace_folder_cannot_be_written(tmp_path, monkeypatch):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    monkeypatch.setattr(app, "store", Store(blocker / "inside"))
    assert app.service.handle("GET", "/ready")[0] == 503
    assert post(record())[0] == 503


def test_memory_is_bounded(monkeypatch):
    from scd_agentops import store as module

    monkeypatch.setattr(module, "MEMORY_RUNS", 3)
    monkeypatch.setattr(app, "store", Store())
    for number in range(5):
        post(record(run_id=f"run_{number}"))
    assert read("run_0")[0] == 404 and read("run_4")[0] == 200


def test_the_log_line_has_no_content_and_the_store_has_no_secrets(store, capsys):
    post(record(input={"idea": "private idea text", "password": "p-secret"}, output={"quote": "fetched text"},
                error="failed on private idea text"))
    logged = capsys.readouterr().out
    assert '"trace"' in logged and '"failed": true' in logged
    for content in ("private idea text", "fetched text", "p-secret"):
        assert content not in logged
    kept = read("run_1")[1][0]
    assert kept["input"] == {"idea": "private idea text", "password": "<redacted>"}
