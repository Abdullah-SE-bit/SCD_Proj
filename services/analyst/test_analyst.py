"""M7 niche and trend analyst (M07-001, M07-002, GEN-001). Every card and embedding here is invented."""

import json
import random
import sqlite3

import pytest
from scd_analyst import app, cluster, niches, store, vectors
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


def embed(cards, group=lambda c: (c["niche_tags"] or ["none"])[0], size=16):
    """Invented embeddings: cards of one group point the same way, with a little noise seeded by the card id."""
    axes = {found: i for i, found in enumerate(sorted({group(c) for c in cards}))}
    out = {}
    for c in cards:
        noise = random.Random(c["id"])
        out[c["id"]] = [(axes[group(c)] == i) + noise.uniform(-0.05, 0.05) for i in range(size)]
    return out


def build(cards):
    """The map with one cluster per group of invented embeddings."""
    return niches.build(cards, embed(cards), len({(c["niche_tags"] or ["none"])[0] for c in cards}))


def by_name(found):
    return {n["name"]: n for n in found["niches"]}


def test_cards_with_close_embeddings_form_a_niche_whatever_their_tags():
    cards = Cards().add(["education"], {"2026-10": 12}).add(["learning"], {"2026-09": 12})
    cards.add(["fintech"], {"2026-10": 12})
    held = embed(cards, group=lambda c: "money" if c["niche_tags"] == ["fintech"] else "study")
    found = niches.build(cards, held, 2)
    sizes = sorted((n["n_cards"], n["name"]) for n in found["niches"])
    assert [size for size, _ in sizes] == [12, 24] and sizes[0][1] == "fintech"
    assert sizes[1][1] in ("education", "learning") and found["unclustered"] == 0


def test_a_niche_is_named_by_its_distinctive_topic_not_by_a_technology():
    cards = Cards().add(["ai", "python", "education"], {"2026-10": 12})
    cards.add(["ai", "python", "fintech"], {"2026-10": 12})
    found = niches.build(cards, embed(cards, group=lambda c: c["niche_tags"][2]), 2)
    assert sorted(by_name(found)) == ["education", "fintech"]
    assert by_name(found)["education"]["title"] == "Education"


def test_two_niches_with_the_same_top_topic_get_different_names():
    cards = Cards().add(["education"], {"2026-10": 12}).add(["education"], {"2026-09": 12})
    found = niches.build(cards, embed(cards, group=lambda c: c["published_at"]), 2)
    names = [n["name"] for n in found["niches"]]
    assert len(set(names)) == 2 and all(name.startswith("education") for name in names)


def test_cards_without_topics_are_placed_by_their_embedding_and_named_from_their_words():
    cards = Cards()
    for n in range(12):
        cards.append(card(n, source="hackernews", summary=f"Show HN: telescope scheduling number {n}"))
    found = niches.build(cards, embed(cards), 1)
    assert found["niches"][0]["n_cards"] == 12 and found["niches"][0]["name"] in ("number", "scheduling", "telescope")


def test_a_cluster_with_no_frequent_word_is_still_named_from_a_repeated_one():
    cards = Cards()
    for n in range(40):
        own = "x" + chr(97 + n // 26) + chr(97 + n % 26) + "word"
        cards.append(card(n, source="hackernews", summary=f"{own} telescope" if n < 2 else own))
    assert niches.build(cards, embed(cards), 1)["niches"][0]["name"] == "telescope"


def test_a_card_without_an_embedding_is_not_clustered():
    cards = Cards().add(["education"], {"2026-10": 12})
    held = embed(cards)
    del held["card_0"]
    found = niches.build(cards, held, 1)
    assert found["unclustered"] == 1 and "card_0" not in found["niches"][0]["card_ids"]


def test_a_cluster_of_few_cards_is_not_a_niche():
    cards = Cards().add(["education"], {"2026-10": 12}).add(["knitting"], {"2026-10": 2})
    found = build(cards)
    assert list(by_name(found)) == ["education"] and found["unclustered"] == 2


def test_the_number_of_niches_follows_the_number_of_cards():
    assert niches.default_count(2662) == 36 and niches.default_count(200) == 10
    assert niches.default_count(3) == 1 and niches.default_count(0) == 0


def test_clustering_separates_groups_and_repeats_exactly():
    cards = Cards().add(["a"], {"2026-10": 20}).add(["b"], {"2026-10": 20}).add(["c"], {"2026-10": 20})
    held = embed(cards)
    points = [held[c["id"]] for c in cards]
    labels = cluster.kmeans(points, 3)
    assert [len(set(labels[i:i + 20])) for i in (0, 20, 40)] == [1, 1, 1] and len(set(labels)) == 3
    assert cluster.kmeans(points, 3) == labels
    assert len(cluster.kmeans(points[:2], 5)) == 2 and cluster.kmeans([], 3) == []


def test_each_niche_has_a_monthly_series_ending_in_the_unfinished_month():
    cards = Cards().add(["education"], {"2025-11": 4, "2026-10": 7, "2026-11": 1, "2024-01": 3, None: 2})
    found = build(cards)
    series = found["niches"][0]["series"]
    assert [p["month"] for p in series] == MONTHS == found["months"] and found["as_of"] == "2026-11"
    assert {p["month"]: p["count"] for p in series if p["count"]} == {"2025-11": 4, "2026-10": 7, "2026-11": 1}
    assert [p["partial"] for p in series] == [False] * 12 + [True]


def test_niches_are_labelled_rising_flat_saturated_or_unknown():
    found = by_name(build(market()))
    assert {name: n["label"] for name, n in found.items()} == {
        "education": "rising", "productivity": "saturated", "note-taking": "flat", "robotics": "unknown",
        "fintech": "flat"}
    assert found["education"]["growth"] > niches.RISING and found["robotics"]["growth"] is None


def test_more_cards_everywhere_is_not_a_rise():
    cards = Cards().add(["education"], spread(1, 4)).add(["fintech"], spread(2, 8)).add(["health"], spread(1, 4))
    found = build(cards)
    assert [n["growth"] for n in found["niches"]] == [0.0, 0.0, 0.0]
    assert "rising" not in {n["label"] for n in found["niches"]}


def test_a_source_collected_once_does_not_make_a_trend():
    cards = market().add(["note-taking"], {"2026-10": 60}, source="producthunt")
    found = build(cards)
    assert found["trend_sources"] == ["github"]
    note = by_name(found)["note-taking"]
    assert note["label"] != "rising" and note["n_cards"] == 72  # counted in the niche, not in its growth


def test_with_no_source_covering_enough_months_every_trend_is_unknown():
    found = build(Cards().add(["education"], {"2026-10": 40}))
    assert found["trend_sources"] == [] and found["niches"][0]["label"] == "unknown"


def test_gaps_quote_the_sentence_and_cite_the_card():
    cards = Cards().add(["education"], {"2026-10": 10})
    cards.append(card(50, ["education"], text="We built a timetable. I wish my school app showed room changes! Enjoy."))
    cards.append(card(51, ["education"], text="Never miss a class. Easy to use."))
    gaps = build(cards)["niches"][0]["gaps"]
    assert gaps == [{"card_id": "card_50", "url": "https://example.org/50", "source": "github",
                     "quote": "I wish my school app showed room changes!"}]


def test_gaps_are_bounded_and_not_repeated():
    cards = Cards().add(["education"], {"2026-10": 30}, text="There is no way to export grades.")
    gaps = build(cards)["niches"][0]["gaps"]
    assert len(gaps) == 1
    cards = Cards()
    for n in range(30):
        cards.append(card(n, ["education"], text=f"I wish option {n} existed. " + "x" * 600))
    gaps = build(cards)["niches"][0]["gaps"]
    assert len(gaps) == niches.MAX_GAPS and all(len(g["quote"]) <= niches.MAX_QUOTE for g in gaps)


def test_no_cards_give_an_empty_map():
    assert niches.build([], {}) == {"as_of": None, "months": [], "trend_sources": [], "cards": 0, "unclustered": 0,
                                "niches": []}


def test_the_same_cards_give_the_same_map():
    cards = market()
    shuffled = random.Random(1).sample(cards, len(cards))
    assert build(shuffled) == build(cards)


# --- embeddings from the vector store ---


def test_a_card_embedding_is_the_normalised_mean_of_its_chunks():
    pages = [{"points": [{"payload": {"card_id": "a"}, "vector": [1.0, 0.0]},
                         {"payload": {"card_id": "b"}, "vector": [0.0, 2.0]}], "next_page_offset": "x"},
             {"points": [{"payload": {"card_id": "a"}, "vector": [0.0, 1.0]}], "next_page_offset": None}]
    asked = []

    def send(url, body):
        asked.append((url, body))
        return pages[len(asked) - 1]

    found = vectors.Vectors("http://qdrant:6333/", send).by_card()
    assert list(found["b"]) == [0.0, 1.0] and list(found["a"]) == pytest.approx([0.7071067811865475] * 2)
    assert asked[0][0] == "http://qdrant:6333/collections/chunks/points/scroll"
    assert asked[0][1]["with_vector"] is True and asked[1][1]["offset"] == "x"


@pytest.mark.parametrize("answer", [OSError("down"), {"points": [{"payload": {}, "vector": [1.0]}]}, {}])
def test_an_unusable_vector_store_is_unavailable(answer):
    def send(url, body):
        if isinstance(answer, Exception):
            raise answer
        return answer

    with pytest.raises(store.Unavailable):
        vectors.Vectors("http://qdrant:6333", send).by_card()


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


class Held:
    def __init__(self, found):
        self.found = found

    def by_card(self):
        if isinstance(self.found, Exception):
            raise self.found
        return self.found


@pytest.fixture
def sent(monkeypatch, database):
    records = []
    monkeypatch.setattr(app, "store", database)
    monkeypatch.setattr(app, "embeddings", Held(embed(market())))
    monkeypatch.setattr(app, "NICHE_COUNT", 5)
    monkeypatch.setattr(app, "tracer",
                        Tracer("analyst", url="http://agentops:8000", send=lambda url, r: records.append(r)))
    return records


def call(method, path):
    return app.service.handle(method, path, b"", {"X-Run-Id": "run-7"})


def test_analyze_stores_the_map_and_the_monthly_statistics(sent, database):
    assert call("GET", "/niches")[0] == 404
    status, answer = call("POST", "/analyze")
    assert status == 200 and answer == niches.build(market(), embed(market()), 5)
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


def test_without_the_embeddings_there_is_no_analysis_and_nothing_is_replaced(sent, monkeypatch):
    call("POST", "/analyze")
    kept = call("GET", "/niches")
    monkeypatch.setattr(app, "embeddings", Held(store.Unavailable("vector store: OSError")))
    status, answer = call("POST", "/analyze")
    assert status == 503 and "vector store" in answer["error"] and call("GET", "/niches") == kept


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
