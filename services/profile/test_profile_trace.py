"""Cache hits are visible in the trace (M02-004)."""

from scd_profile import app, cache
from test_profile_cache import VERSIONS, redis, saved  # noqa: F401  (pytest fixture)
from test_profile_history import VERDICT, call, database, user  # noqa: F401  (pytest fixture)


def test_a_miss_and_then_a_hit_are_traced(database, redis, monkeypatch):  # noqa: F811
    records = []
    monkeypatch.setattr(app.tracer, "record",
                        lambda run_id, kind, tool, asked, answer, **extra: records.append((tool, extra["cache_hit"])))
    path = saved(user("a@example.org"))
    call("POST", f"{path}/lookup", VERSIONS)
    call("PUT", path, VERSIONS | {"verdict": VERDICT})
    call("POST", f"{path}/lookup", VERSIONS)
    assert records == [("verdict_cache", False), ("verdict_cache", True)]
    assert isinstance(app.verdicts, cache.VerdictCache)
