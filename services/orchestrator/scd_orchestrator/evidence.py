"""Evidence for one idea: the knowledge base first, scouting on demand when it is not enough (VAL-002).

Scouted items are fetched through M5 like every other page and used for this run only; ingestion adds them to the
knowledge base on its own schedule.
"""

import re
from typing import Any

# The evidence gate's minimums (a test keeps them equal to M11's): below them the verdict cannot be reached anyway.
MIN_SOURCES, MIN_PLATFORMS = 3, 2
MAX_EVIDENCE, MAX_QUOTE = 50, 600
STOP = {"that", "with", "from", "this", "into", "will", "their", "they", "your", "have", "which", "using", "when",
        "what", "where", "them", "helps", "help", "app", "application", "platform", "system", "tool", "website",
        "users", "user", "people", "about", "make", "makes", "based"}


def keywords(text: str) -> list[str]:
    """The idea's most distinctive words, longest first.

    ponytail: length stands in for distinctiveness; rank by rarity in the knowledge base if searches come back thin.
    """
    found = dict.fromkeys(w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) >= 4 and w not in STOP)
    return sorted(found, key=len, reverse=True)


def enough(items: list[dict[str, Any]]) -> bool:
    return (len({item["url"].rstrip("/").lower() for item in items}) >= MIN_SOURCES
            and len({item["source"].lower() for item in items}) >= MIN_PLATFORMS)


def plan(text: str, deep: bool) -> list[dict[str, Any]]:
    """The scouting calls and the pages each is expected to fetch.

    Only GitHub searches by words. Hacker News and Product Hunt are read newest or top first and filtered here,
    which costs many pages, so they belong to the deep search the student asks for and approves.
    """
    words = keywords(text)
    if not words:
        return []
    if not deep:
        return [{"source": "github", "limit": 10, "query": " ".join(words[:2]), "pages": 1}]
    return [*({"source": "github", "limit": 100, "query": word, "pages": 1} for word in words[:3]),
            {"source": "producthunt", "limit": 100, "pages": 5},
            {"source": "hackernews", "limit": 100, "pages": 101}]


def relevant(item: dict[str, Any], text: str) -> bool:
    """At least two of the idea's keywords appear in the item (one if the idea has only one)."""
    words = keywords(text)[:8]
    seen = set(re.findall(r"[a-z0-9]+", f"{item.get('title', '')} {item.get('text', '')}".lower()))
    return bool(words) and len(seen.intersection(words)) >= min(2, len(words))


def from_item(item: dict[str, Any]) -> dict[str, str]:
    """A scouted item (M4) as an evidence item (contracts/schemas/evidence-item.schema.json)."""
    card = "live_" + re.sub(r"[^A-Za-z0-9_]", "_", f"{item['source']}_{item['external_id']}")
    quote = f"{item['title']}. {item.get('text') or ''}".strip()[:MAX_QUOTE]
    return {"evidence_id": f"{card}#c0", "card_id": card, "quote": quote, "source": item["source"],
            "url": item["url"], "retrieved_at": item["retrieved_at"]}


def merged(first: list[dict[str, Any]], second: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Both lists, in order, without the second's pages that the first already has."""
    known = {item["url"].rstrip("/").lower() for item in first}
    extra: dict[str, dict[str, Any]] = {}
    for item in second:
        address = item["url"].rstrip("/").lower()
        if address not in known:
            extra.setdefault(address, item)
    return [*first, *extra.values()][:MAX_EVIDENCE]
