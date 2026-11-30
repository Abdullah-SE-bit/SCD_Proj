"""Cache hits and writes are visible in the trace (M02-004, ARC-006)."""

from scd_profile import app, cache
from test_profile_cache import VERSIONS, redis, saved  # noqa: F401  (pytest fixture)
from test_profile_history import VERDICT, call, database, idea, user  # noqa: F401  (pytest fixture)


def test_a_miss_and_then_a_hit_are_traced(database, redis, monkeypatch):  # noqa: F811
    records = []

    def record(run_id, kind, tool, asked, answer, **extra):
        records.append((tool, extra.get("cache_hit")))

    monkeypatch.setattr(app.tracer, "record", record)
    path = saved(user("a@example.org"))
    call("POST", f"{path}/lookup", VERSIONS)
    call("PUT", path, VERSIONS | {"verdict": VERDICT})
    call("POST", f"{path}/lookup", VERSIONS)
    assert [r for r in records if r[0] == "verdict_cache"] == [("verdict_cache", False), ("verdict_cache", True)]
    assert [r[0] for r in records if r[0] != "verdict_cache"] == ["save_idea"]
    assert isinstance(app.verdicts, cache.VerdictCache)


def test_each_write_is_traced_with_ids_and_no_text(database, monkeypatch):  # noqa: F811
    records = []
    monkeypatch.setattr(app.tracer, "record", lambda *record, **extra: records.append(record))
    owner = user("a@example.org")
    planner = idea(owner, text="A private plan")
    assert call("POST", f"/users/{owner}/ideas/{planner}/versions", {"text": "A second private plan"})[0] == 201
    assert call("POST", f"/users/{owner}/ideas/{planner}/versions/2/verdict", VERDICT)[0] == 201
    assert [(tool, answer) for _, _, tool, _, answer in records] == [
        ("save_idea", {"idea_id": planner, "version": 1}), ("save_version", {"idea_id": planner, "version": 2}),
        ("save_verdict", {"idea_id": planner, "version": 2})]
    assert "private" not in str(records) and owner not in str(records)
