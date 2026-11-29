"""The trace client every service carries (ARC-006, OPS-001)."""

import importlib
import json
import sys
import threading
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services" / "tools"))
trace = importlib.import_module("scd_tools.trace")
SCHEMA = Draft202012Validator(json.loads((ROOT / "contracts/schemas/trace-record.schema.json").read_text("utf-8")))
SERVICES = sorted(p.parents[1].name for p in ROOT.glob("services/*/scd_*/app.py"))


def tracer(send, url="http://agentops:8000"):
    return trace.Tracer("tools", url, send)


def test_every_service_carries_the_same_client():
    copies = {name: ROOT / "services" / name / f"scd_{name}" / "trace.py" for name in SERVICES}
    assert all(path.is_file() for path in copies.values()), [n for n, p in copies.items() if not p.is_file()]
    assert len({path.read_bytes() for path in copies.values()}) == 1


def test_a_record_matches_the_contract_and_goes_to_agentops():
    sent = []
    client = tracer(lambda url, record: sent.append((url, record)))
    first = client.record("run-1", "llm_call", "chat", {"q": 1}, {"a": 2}, tokens_in=3, tokens_out=4, model="m")
    client.record("run-1", "decision", None, parent_step=first)
    assert client.flush()
    assert [url for url, _ in sent] == ["http://agentops:8000/trace"] * 2
    for _, record in sent:
        SCHEMA.validate(record)
    assert sent[1][1]["parent_step"] == first and sent[0][1]["step_id"] != sent[1][1]["step_id"]


def test_secrets_never_leave_the_process():
    sent = []
    client = tracer(lambda url, record: sent.append(record))
    client.record("r", "tool_call", "x", {"password": "p1", "headers": {"Authorization": "p2"},
                                          "items": [{"api_key": "p3", "access_token": "p4", "token": "p5"}]},
                  {"hash": "p6", "usage": {"total_tokens": 9}})
    client.flush()
    text = json.dumps(sent[0])
    assert not any(f"p{n}" in text for n in range(1, 7)) and sent[0]["output"]["usage"] == {"total_tokens": 9}


def test_large_values_are_replaced_by_a_note():
    sent = []
    client = tracer(lambda url, record: sent.append(record))
    client.record("r", "tool_call", output="x" * (trace.MAX_FIELD + 1))
    client.flush()
    assert sent[0]["output"]["truncated"] is True


def test_an_unreachable_m13_never_breaks_the_work():
    def failing(url, record):
        raise OSError("down")

    client = tracer(failing)
    assert isinstance(client.record("r", "tool_call"), int)
    assert client.flush() and client.dropped == 1


def test_a_full_queue_drops_instead_of_waiting():
    gate = threading.Event()
    client = tracer(lambda url, record: gate.wait(5))
    for _ in range(trace.QUEUE + 20):
        client.record("r", "tool_call")
    assert client.dropped >= 19
    gate.set()


def test_without_an_address_nothing_is_queued(monkeypatch):
    monkeypatch.delenv("TRACE_URL", raising=False)
    client = trace.Tracer("tools")
    client.record("r", "tool_call")
    assert client.queue.empty() and client.worker is None


def test_unusual_run_ids_become_safe():
    sent = []
    client = tracer(lambda url, record: sent.append(record))
    client.record("../a b", "tool_call")
    client.flush()
    assert sent[0]["run_id"] == "___a_b"
    SCHEMA.validate(sent[0])
