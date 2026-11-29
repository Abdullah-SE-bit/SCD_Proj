"""M7 niche and trend analyst (M07-001, M07-002, GEN-001). Every card here is invented."""

import json
import random
import sqlite3

import pytest
from scd_analyst import app, niches, store
from scd_analyst.trace import Tracer

# 12 complete months, then the unfinished month of the newest card.
MONTHS = ["2025-11", "2025-12", *[f"2026-{m:02d}" for m in range(1, 12)]]
OLD, NEW = MONTHS[:6], MONTHS[6:12]


def card(n, tags=(), month="2026-10", source="github", summary="A tool.", text="A tool.", problem=""):
    return {"id": f"card_{n}", "name": f"Thing {n}", "summary": summary, "problem": problem, "customer": "",
            "niche_tags": list(tags), "stage": "unknown", "funding_usd": None, "source": source,
            "url": f"https://example.org/{n}", "published_at": f"{month}-05T00:00:00Z" if month else None,
            "fetched_at": "2026-11-28T10:00:00Z", "text": text}


class Cards(list):
    """add(tags, {month: how many}) appends that many cards."""

    def add(self, tags, per_month, **change):
        for month, count in per_month.items():
            for _ in range(count):
                self.append(card(len(self), tags, month, **change))
        return self


def spread(old, new):
    return {**{m: old for m in OLD}, **{m: new for m in NEW}, "2026-11": 0}


def market():
    cards = Cards()
    cards.add(["education"], spread(1, 3))       # grows
    cards.add(["productivity"], spread(5, 5))    # crowded, steady
    cards.add(["note-taking"], spread(1, 1))     # small, steady
    cards.add(["robotics"], {m: 1 for m in OLD[:2]} | {m: 0 for m in NEW} | {"2026-11": 9})  # too few in the window
    cards.add(["fintech"], spread(3, 3))
    return cards


def by_name(found):
    return {n["name"]: n for n in found["niches"]}


def test_cards_are_grouped_into_named_niches_by_their_topics():
    cards = Cards().add(["ai", "python", "developer-tools"], {"2026-10": 12})
    found = niches.build(cards)
    assert list(by_name(found)) == ["developer-tools"]  # technologies are not niches
    assert found["niches"][0]["title"] == "Developer tools" and found["niches"][0]["n_cards"] == 12


def test_singular_and_plural_topics_are_one_niche():
    cards = Cards().add(["ai-agent"], {"2026-10": 6}).add(["ai-agents"], {"2026-09": 6})
    found = niches.build(cards)
    assert list(by_name(found)) == ["ai-agent"] and found["niches"][0]["n_cards"] == 12


def test_a_topic_on_few_cards_is_not_a_niche():
    found = niches.build(Cards().add(["education"], {"2026-10": 12}).add(["knitting"], {"2026-10": 2}))
    assert list(by_name(found)) == ["education"] and found["unclustered"] == 2


def test_each_card_belongs_to_one_niche_the_more_specific_one():
    cards = Cards().add(["productivity"], {"2026-10": 20}).add(["productivity", "note-taking"], {"2026-09": 11})
    found = by_name(niches.build(cards))
    assert found["note-taking"]["n_cards"] == 11 and found["productivity"]["n_cards"] == 20
    assert not set(found["note-taking"]["card_ids"]) & set(found["productivity"]["card_ids"])


def test_a_card_without_topics_is_placed_by_its_name_and_summary():
    cards = Cards().add(["note-taking"], {"2026-10": 10})
    cards.append(card(100, source="hackernews", summary="Show HN: note taking for labs"))
    cards.append(card(101, source="hackernews", summary="Show HN: a keyboard"))
    found = niches.build(cards)
    assert "card_100" in by_name(found)["note-taking"]["card_ids"] and found["unclustered"] == 1


def test_each_niche_has_a_monthly_series_ending_in_the_unfinished_month():
    cards = Cards().add(["education"], {"2025-11": 4, "2026-10": 7, "2026-11": 1, "2024-01": 3, None: 2})
    found = niches.build(cards)
    series = found["niches"][0]["series"]
    assert [p["month"] for p in series] == MONTHS == found["months"] and found["as_of"] == "2026-11"
    assert {p["month"]: p["count"] for p in series if p["count"]} == {"2025-11": 4, "2026-10": 7, "2026-11": 1}
    assert [p["partial"] for p in series] == [False] * 12 + [True]


def test_niches_are_labelled_rising_flat_saturated_or_unknown():
    found = by_name(niches.build(market()))
    assert {name: n["label"] for name, n in found.items()} == {
        "education": "rising", "productivity": "saturated", "note-taking": "flat", "robotics": "unknown",
        "fintech": "flat"}
    assert found["education"]["growth"] > niches.RISING and found["robotics"]["growth"] is None


def test_more_cards_everywhere_is_not_a_rise():
    cards = Cards().add(["education"], spread(1, 4)).add(["fintech"], spread(2, 8)).add(["health"], spread(1, 4))
    found = niches.build(cards)
    assert [n["growth"] for n in found["niches"]] == [0.0, 0.0, 0.0]
    assert "rising" not in {n["label"] for n in found["niches"]}


def test_a_source_collected_once_does_not_make_a_trend():
    cards = market().add(["note-taking"], {"2026-10": 60}, source="producthunt")
    found = niches.build(cards)
    assert found["trend_sources"] == ["github"]
    note = by_name(found)["note-taking"]
    assert note["label"] != "rising" and note["n_cards"] == 72  # counted in the niche, not in its growth


def test_with_no_source_covering_enough_months_every_trend_is_unknown():
    found = niches.build(Cards().add(["education"], {"2026-10": 40}))
    assert found["trend_sources"] == [] and found["niches"][0]["label"] == "unknown"


def test_gaps_quote_the_sentence_and_cite_the_card():
    cards = Cards().add(["education"], {"2026-10": 10})
    cards.append(card(50, ["education"], text="We built a timetable. I wish my school app showed room changes! Enjoy."))
    cards.append(card(51, ["education"], text="Never miss a class. Easy to use."))
    gaps = niches.build(cards)["niches"][0]["gaps"]
    assert gaps == [{"card_id": "card_50", "url": "https://example.org/50", "source": "github",
                     "quote": "I wish my school app showed room changes!"}]


def test_gaps_are_bounded_and_not_repeated():
    cards = Cards().add(["education"], {"2026-10": 30}, text="There is no way to export grades.")
    gaps = niches.build(cards)["niches"][0]["gaps"]
    assert len(gaps) == 1
    cards = Cards()
    for n in range(30):
        cards.append(card(n, ["education"], text=f"I wish option {n} existed. " + "x" * 600))
    gaps = niches.build(cards)["niches"][0]["gaps"]
    assert len(gaps) == niches.MAX_GAPS and all(len(g["quote"]) <= niches.MAX_QUOTE for g in gaps)


def test_no_cards_give_an_empty_map():
    assert niches.build([]) == {"as_of": None, "months": [], "trend_sources": [], "cards": 0, "unclustered": 0,
                                "niches": []}


def test_the_same_cards_give_the_same_map():
    cards = market()
    shuffled = random.Random(1).sample(cards, len(cards))
    assert niches.build(shuffled) == niches.build(cards)


# --- storage and routes ---


class Cursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, sql, args=()):
        self.cursor.execute(sql.replace("%s", "?"), tuple(args))

    def __getattr__(self, name):
        return getattr(self.cursor, name)


class Connection:
    def __init__(self, path):
        self.raw = sqlite3.connect(path)

    def cursor(self):
        return Cursor(self.raw.cursor())

    def __getattr__(self, name):
        return getattr(self.raw, name)


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "knowledge.db"
    raw = sqlite3.connect(path)
    raw.execute("CREATE TABLE cards (id TEXT PRIMARY KEY, document TEXT NOT NULL)")  # M6 owns the real table
    raw.executemany("INSERT INTO cards VALUES (?, ?)", [(c["id"], json.dumps(c)) for c in market()])
    raw.commit()
    raw.close()
    return store.Store(lambda: Connection(path))


@pytest.fixture
def sent(monkeypatch, database):
    records = []
    monkeypatch.setattr(app, "store", database)
    monkeypatch.setattr(app, "tracer",
                        Tracer("analyst", url="http://agentops:8000", send=lambda url, r: records.append(r)))
    return records


def call(method, path):
    return app.service.handle(method, path, b"", {"X-Run-Id": "run-7"})


def test_analyze_stores_the_map_and_the_monthly_statistics(sent, database):
    assert call("GET", "/niches")[0] == 404
    status, answer = call("POST", "/analyze")
    assert status == 200 and answer == niches.build(market())
    assert call("GET", "/niches") == (200, answer)
    with database.transaction() as cursor:
        cursor.execute("SELECT SUM(count) FROM niche_stats WHERE niche = %s", ("education",))
        assert cursor.fetchone()[0] == 24


def test_a_second_run_replaces_the_first(sent, database):
    call("POST", "/analyze")
    call("POST", "/analyze")
    with database.transaction() as cursor:
        cursor.execute("SELECT COUNT(*) FROM niche_stats")
        assert cursor.fetchone()[0] == 5 * 13
        cursor.execute("SELECT COUNT(*) FROM niches")
        assert cursor.fetchone()[0] == 5


def test_a_run_is_traced_with_the_cluster_counts(sent):
    call("POST", "/analyze")
    assert app.tracer.flush()
    found = sent[0]
    assert (found["run_id"], found["kind"], found["tool"]) == ("run-7", "tool_call", "analyze")
    assert found["output"]["niches"] == 5 and found["output"]["unclustered"] == 0


def test_without_a_database_the_routes_answer_503(monkeypatch):
    monkeypatch.setattr(app, "store", None)
    assert call("POST", "/analyze")[0] == 503 and call("GET", "/niches")[0] == 503
    assert call("GET", "/health")[0] == 200


def test_an_unreachable_database_is_503(monkeypatch):
    def broken():
        raise OSError("no route")

    monkeypatch.setattr(app, "store", store.Store(broken))
    assert call("POST", "/analyze")[0] == 503 and call("GET", "/niches")[0] == 503


@pytest.mark.parametrize("env, expected", [
    ({"DATABASE_URL": "postgresql://x"}, "postgresql://x"),
    ({"POSTGRES_USER": "u", "POSTGRES_PASSWORD": "p@:/", "POSTGRES_HOST": "db", "POSTGRES_DB": "k"},
     "postgresql://u:p%40%3A%2F@db:5432/k"),
    ({"POSTGRES_HOST": "db"}, None),
])
def test_database_settings(env, expected):
    assert store.database_url(env) == expected
