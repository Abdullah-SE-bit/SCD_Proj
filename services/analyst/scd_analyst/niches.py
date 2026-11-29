"""Idea cards -> named niches, monthly series, trend labels and gaps (M07-001, M07-002, GEN-001).

Cards are grouped by the embeddings M6 stored for them, then counted. The same cards and embeddings give the same map,
and every number can be traced to card ids. The method and its limits are in this module's README.
"""

import math
import re
import statistics
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from scd_analyst import cluster

MIN_CARDS = 10  # a cluster of fewer cards is not a niche
HALF = 6  # months in each half of the trend window
MIN_SOURCE_MONTHS = 3  # per half, for a source to count towards growth
MIN_TREND = 8  # trend cards a niche needs across both halves, else "unknown"
RISING = 0.25  # relative growth of the niche's share of cards
CROWDED = 2.0  # times the median niche size
MAX_GAPS, MAX_QUOTE = 10, 240

# Topics that name a technology or a kind of repository, not a market.
GENERIC = frozenset("""
ai artificial-intelligence llm gpt chatgpt openai claude claude-code anthropic gemini machine-learning deep-learning
javascript typescript python java kotlin swift rust go golang php ruby c cpp csharp html css react reactjs react-native
nextjs vue angular svelte nodejs node express flask django fastapi tailwind tailwindcss vite electron flutter docker
kubernetes mongodb postgresql postgres mysql sqlite supabase firebase api rest-api cli sdk github gitlab open-source
opensource hacktoberfest awesome awesome-list portfolio portfolio-project project app web webapp web-app website tech
software software-engineering saas android ios mac macos windows linux self-hosted tool tools free git aws svg pwa d3
cross-platform google-cloud-run gpt-4 deepseek codex cursor laravel
""".split())

# ponytail: fixed phrases find stated complaints and miss implied ones; the Gap Analyst (M8) reads further.
COMPLAINT = re.compile(
    r"\b(i wish|is there (?:a|any)|looking for a|no way to|(?:is|are) missing|does(?: not|n't) support|frustrat|"
    r"tired of|struggl(?:e|es|ed|ing) (?:to|with)|hard to|why is there no)", re.I)
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
MONTH = re.compile(r"\d{4}-(?:0[1-9]|1[0-2])")

# Words too general to name a niche.
STOP = frozenset("""
the and for with from that this your you our are was can will all its new use using used get make made build built
thing things show just now one two more most into over based simple free open source way lets help helps about like
""".split())

Card = dict[str, Any]
Vectors = Mapping[str, Sequence[float]]  # card id -> embedding


def month_of(value: Any) -> str | None:
    found = MONTH.match(value) if isinstance(value, str) else None
    return found.group() if found else None


def months_to(last: str, count: int) -> list[str]:
    first = int(last[:4]) * 12 + int(last[5:7]) - count
    return [f"{n // 12:04d}-{n % 12 + 1:02d}" for n in range(first, first + count)]


def topics(card: Card) -> set[str]:
    return {re.sub(r"[\s_]+", "-", tag.strip().lower()) for tag in card.get("niche_tags") or []} - {""}


def clusters(cards: list[Card], vectors: Vectors, count: int | None) -> list[list[Card]]:
    """The cards grouped by the closeness of their embeddings; groups too small to be a niche are left out."""
    held = [card for card in cards if card["id"] in vectors]
    labels = cluster.kmeans([vectors[card["id"]] for card in held], count or default_count(len(held)))
    groups: dict[int, list[Card]] = {}
    for card, label in zip(held, labels, strict=True):
        groups.setdefault(label, []).append(card)
    kept = [group for group in groups.values() if len(group) >= MIN_CARDS]
    return sorted(kept, key=lambda group: (-len(group), group[0]["id"]))


def default_count(cards: int) -> int:
    """The usual rule of thumb, the square root of half the number of cards, so it grows with the collection."""
    return min(cards, max(1, round(math.sqrt(cards / 2))))


def words(card: Card) -> set[str]:
    text = f"{card.get('name', '')} {card.get('summary', '')}".lower()
    return set(re.findall(r"[a-z][a-z-]{2,}", text)) - GENERIC - STOP


def names(cards: list[Card], groups: list[list[Card]]) -> list[str]:
    """A distinct name for each group: the topic that sets it apart, else such a word from names and summaries."""
    seen = {topic for card in cards for topic in topics(card)}

    def labels(card: Card) -> set[str]:
        return {t[:-1] if t.endswith("s") and t[:-1] in seen else t for t in topics(card)} - GENERIC

    taken: list[str] = []
    kinds = [(kind, Counter(term for card in cards for term in kind(card))) for kind in (labels, words)]
    for group in groups:
        ranked: list[str] = []
        for floor in (max(2, len(group) / 10), 2):  # a mixed cluster may share no frequent term: take a repeated one
            for kind, overall in kinds:
                inside = Counter(term for card in group for term in kind(card))
                common = [t for t, n in inside.items() if n >= floor]
                # Frequent inside the group and rare outside it ranks first.
                ranked += sorted(common, key=lambda t: (
                    -inside[t] / len(group) * math.log1p(len(cards) / overall[t]), t))
            if ranked:
                break
        base = ranked[0] if ranked else "other"
        options = [base, *(f"{base}-{extra}" for extra in ranked[1:])]
        name = next((o for o in options if o not in taken), None)
        taken.append(name or next(f"{base}-{n}" for n in range(2, len(groups) + 2) if f"{base}-{n}" not in taken))
    return taken


def trend_sources(cards: list[Card], halves: tuple[list[str], list[str]]) -> list[str]:
    """Sources with history in both halves. A one-off snapshot has only recent cards and would look like growth."""
    held: dict[str, set[str]] = {}
    for card in cards:
        if month := month_of(card.get("published_at")):
            held.setdefault(card["source"], set()).add(month)
    return sorted(s for s, months in held.items()
                  if all(len(months & set(half)) >= MIN_SOURCE_MONTHS for half in halves))


def gaps(cards: Iterable[Card]) -> list[dict[str, str]]:
    """Sentences in which a card states a complaint or a missing thing, newest cards first, each with its card id.

    The quote is collected text: whoever reads it treats it as data.
    """
    found: dict[str, dict[str, str]] = {}
    for card in sorted(cards, key=lambda c: (c.get("published_at") or "", c["id"]), reverse=True):
        for part in (card.get("problem"), card.get("summary"), card.get("text")):
            for sentence in SENTENCE.split(part or ""):
                sentence = sentence.strip()
                if COMPLAINT.search(sentence):
                    quote = sentence[:MAX_QUOTE]
                    found.setdefault(quote.lower(), {"card_id": card["id"], "url": card["url"],
                                                     "source": card["source"], "quote": quote})
    return list(found.values())[:MAX_GAPS]


def build(cards: list[Card], vectors: Vectors, count: int | None = None) -> dict[str, Any]:
    """The niche map. `count` is the number of clusters to look for; by default it follows the number of cards."""
    cards = sorted(cards, key=lambda c: c["id"])
    fetched = [m for card in cards if (m := month_of(card.get("fetched_at")))]
    if not fetched:
        return {"as_of": None, "months": [], "trend_sources": [], "cards": len(cards), "unclustered": len(cards),
                "niches": []}
    as_of = max(fetched)
    months = months_to(as_of, 2 * HALF + 1)  # the last month is unfinished and stays out of the trend
    previous, recent = months[:HALF], months[HALF:2 * HALF]
    counted = trend_sources(cards, (previous, recent))

    def per_month(group: list[Card]) -> Counter[str]:
        return Counter(m for card in group if (m := month_of(card.get("published_at"))))

    def in_trend(group: list[Card]) -> tuple[int, int]:
        found = per_month([card for card in group if card["source"] in counted])
        return sum(found[m] for m in previous), sum(found[m] for m in recent)

    groups = clusters(cards, vectors, count)
    all_previous, all_recent = in_trend(cards)
    crowded = CROWDED * statistics.median(map(len, groups)) if groups else 0
    found = []
    for name, group in zip(names(cards, groups), groups, strict=True):
        before, after = in_trend(group)
        growth, label = None, "unknown"
        if before + after >= MIN_TREND:
            # Shares, not counts: a source that returns more of everything lately is not a rising niche.
            if before:
                growth = round((after / all_recent) / (before / all_previous) - 1, 4)
            if growth is None or growth > RISING:
                label = "rising"
            else:
                label = "saturated" if len(group) >= crowded else "flat"
        series = per_month(group)
        found.append({
            "name": name, "title": name.replace("-", " ").capitalize(), "label": label, "growth": growth,
            "n_cards": len(group), "card_ids": [card["id"] for card in group],
            "series": [{"month": m, "count": series[m], "partial": m == as_of} for m in months],
            "gaps": gaps(group),
        })
    return {"as_of": as_of, "months": months, "trend_sources": counted, "cards": len(cards),
            "unclustered": len(cards) - sum(map(len, groups)), "niches": found}
