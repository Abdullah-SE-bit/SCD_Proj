"""A student's Validate run end to end over HTTP: gateway, orchestrator, profile and agentops as real servers, with the
real verdict engine and scorers. Model, search and critic replies are fixtures; nothing is measured.
(USR-002, USR-003, USR-006, USR-007, USR-008, USR-010, DSC-004, API-004, API-005)
"""

import importlib
import json
import sqlite3
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "services" / name) for name in ("gateway", "orchestrator", "profile", "agentops")]

from orchestrator_fakes import CITED, IDEA, World, candidate, debate  # noqa: E402

gateway = importlib.import_module("scd_gateway.app")
upstream = importlib.import_module("scd_gateway.upstream")
limits = importlib.import_module("scd_gateway.limits")
orchestrator = importlib.import_module("scd_orchestrator.app")
trace = importlib.import_module("scd_orchestrator.trace")
profile = importlib.import_module("scd_profile.app")
db = importlib.import_module("scd_profile.db")
migrate = importlib.import_module("scd_profile.migrate")
agentops = importlib.import_module("scd_agentops.app")


class Cursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, sql, args=()):
        self.cursor.execute(sql.replace("%s", "?"), tuple(args))

    def __getattr__(self, name):
        return getattr(self.cursor, name)


class Connection:
    """SQLite standing in for the profile service's database."""

    def __init__(self, path):
        self.raw = sqlite3.connect(path)

    def cursor(self):
        return Cursor(self.raw.cursor())

    def __getattr__(self, name):
        return getattr(self.raw, name)


class Student:
    def __init__(self, base, world):
        self.base, self.world, self.token = base, world, ""

    def open(self, method, path, body=None):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
        return urllib.request.urlopen(request, timeout=10)  # nosec B310

    def call(self, method, path, body=None):
        with self.open(method, path, body) as reply:
            return json.load(reply)

    def watch(self, run_id):
        """The last view the live stream sent before it closed."""
        assert self.world.tracer.flush()
        with self.open("GET", f"/runs/{run_id}/events") as reply:
            assert reply.headers["Content-Type"] == "text/event-stream"
            sent = [part for part in reply.read().decode().split("\n\n") if part.startswith("event: progress")]
        return json.loads(sent[-1].split("data: ", 1)[1])


@pytest.fixture
def student(tmp_path, monkeypatch):
    database = db.Database(lambda: Connection(tmp_path / "m2.db"))
    migrate.migrate(database)
    monkeypatch.setattr(profile, "database", database)
    world = World()
    world.profile.reply = lambda path, body, run: profile.service.handle(
        "POST", path, json.dumps(body).encode(), {"X-Run-Id": run})
    monkeypatch.setattr(orchestrator, "flows", world.flows)

    servers = [module.service.server(0) for module in (gateway, orchestrator, profile, agentops)]
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    edge, runs, accounts, traces = [f"http://127.0.0.1:{server.server_address[1]}" for server in servers]
    monkeypatch.setattr(gateway, "orchestrator", upstream.Client(runs))
    monkeypatch.setattr(gateway, "profile", upstream.Client(accounts))
    monkeypatch.setattr(gateway, "agentops", upstream.Client(traces))
    monkeypatch.setattr(gateway, "limiter", limits.RateLimiter())
    world.tracer.url, world.tracer.send = f"{traces}/trace", trace.post

    user = Student(edge, world)
    credentials = {"email": "student@example.org", "password": "correct horse"}
    user.call("POST", "/auth/register", credentials)
    user.token = user.call("POST", "/auth/login", credentials)["token"]
    saved = json.loads((ROOT / "contracts/schemas/examples/student-profile.valid.json").read_text("utf-8"))
    del saved["user_id"]
    user.call("PUT", "/profile", saved | {"hours_per_week": 20, "weeks_available": 12, "team_size": 2})
    try:
        yield user
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


def test_a_run_is_watched_gives_a_full_card_and_a_change_makes_version_2(student):
    run_id = student.call("POST", "/validate", {"idea": IDEA})["run_id"]
    view = student.watch(run_id)
    assert view["state"] == "done" and "user_id" not in view
    assert view["calls"] and {"agent", "tool", "cost_usd", "tokens"} <= set(view["calls"][0])
    assert set(view["spend"]) == {"tokens", "cost_usd", "model_calls"}
    card = view["card"]
    verdict = card["verdict"]
    assert verdict["verdict"] in ("GO", "PIVOT", "NO-GO") and verdict["stability"] in ("STABLE", "BORDERLINE")
    assert len(verdict["scores"]) == 6 and len(verdict["gates"]) == 4
    assert {"weights", "thresholds", "confidence", "sensitivity", "what_would_make_go"} <= set(verdict)
    links = {item["evidence_id"] for item in card["evidence"] if item["url"].startswith("https://")}
    assert all(set(record["evidence_ids"]) <= links for record in verdict["scores"])
    assert card["idea"]["saved"] and card["idea"]["version"] == 1

    idea_id = card["idea"]["idea_id"]
    changed = student.call("POST", f"/ideas/{idea_id}/whatif", {"run_id": run_id, "text": f"{IDEA} for one course"})
    second = student.watch(changed["run_id"])["card"]
    assert second["idea"]["version"] == 2 and second["idea"]["saved"]
    versions = student.call("GET", f"/ideas/{idea_id}/versions")["versions"]
    assert [version["version"] for version in versions] == [1, 2]

    claim = "students already plan revision elsewhere"
    student.world.supported = {claim}
    objection = {"dimension": "demand_pain", "text": claim, "evidence_ids": [CITED[0]]}
    challenged = student.call(
        "POST", f"/ideas/{idea_id}/challenge", {"run_id": changed["run_id"], "objections": [objection]})
    third = student.watch(challenged["run_id"])["card"]
    assert [item["text"] for item in third["challenge"]["accepted"]] == [claim]
    assert third["verdict"]["score"] < third["before_challenge"]["score"]


def test_a_deep_search_waits_for_approval_in_the_stream(student):
    run_id = student.call("POST", "/validate", {"idea": IDEA, "deep": True})["run_id"]
    view = student.watch(run_id)
    assert view["state"] == "await_approval" and view["question"]["can_approve"]
    assert student.call("POST", f"/runs/{run_id}/approve", {"approved": True})["run_id"] == run_id
    assert student.watch(run_id)["state"] == "done"


def test_without_evidence_the_card_names_what_is_missing_and_guesses_no_verdict(student):
    student.world.kb.reply = lambda *_: (200, [])
    card = student.watch(student.call("POST", "/validate", {"idea": IDEA})["run_id"])["card"]
    assert card["verdict"]["verdict"] == "INSUFFICIENT_EVIDENCE" and card["verdict"]["scores"] == []
    assert card["verdict"]["reasons"] and all(item["reason"] for item in card["abstained"])
    assert len(card["abstained"]) >= 4


def test_a_change_cannot_give_the_new_run_another_owner(student):
    run_id = student.call("POST", "/validate", {"idea": IDEA})["run_id"]
    idea_id = student.watch(run_id)["card"]["idea"]["idea_id"]
    wanted = {"run_id": run_id, "profile": {"user_id": "u_someone_else", "goal": "startup"}}
    new = student.call("POST", f"/ideas/{idea_id}/whatif", wanted)["run_id"]
    assert student.watch(new)["state"] == "done"  # another student's run would answer 404
    assert student.world.flows.get(new).user_id == student.world.flows.get(run_id).user_id


def test_a_search_for_ideas_ends_ranked_with_cards_that_are_saved_and_can_be_changed(student):
    student.world.debate = debate([candidate("Planner"), candidate("Quizzer")])
    run_id = student.call("POST", "/discover", {"niche": "study tools"})["run_id"]
    view = student.watch(run_id)
    assert view["state"] == "done" and view["discover"]["complete"] and "user_id" not in view
    ideas = view["discover"]["ideas"]
    assert sorted(idea["title"] for idea in ideas) == ["Planner", "Quizzer"]
    for idea in ideas:
        card = student.call("GET", f"/runs/{idea['run_id']}")["card"]
        assert card["verdict"]["verdict"] == idea["verdict"]["verdict"] and card["idea"]["saved"]
    saved = student.call("GET", "/ideas")["ideas"]
    assert sorted(item["title"] for item in saved) == ["Planner", "Quizzer"]

    first = student.call("GET", f"/runs/{ideas[0]['run_id']}")["card"]
    changed = student.call("POST", f"/ideas/{first['idea']['idea_id']}/whatif",
                           {"run_id": first["run_id"], "profile": {"team_size": 4}})
    assert student.watch(changed["run_id"])["card"]["idea"]["version"] == 2
