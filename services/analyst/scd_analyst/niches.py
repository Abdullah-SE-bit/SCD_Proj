"""Idea cards -> named niches, monthly series, trend labels and gaps (M07-001, M07-002, GEN-001).

Plain counting over the cards' own topics, so the same cards always give the same map and every number can be traced
to card ids. The method and its limits are in this module's README.
"""

import re
import statistics
from collections import Counter
from collections.abc import Iterable
from typing import Any

MIN_CARDS = 10  # a topic on fewer cards is not a niche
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

Card = dict[str, Any]


def month_of(value: Any) -> str | None:
    found = MONTH.match(value) if isinstance(value, str) else None
    return found.group() if found else None


def months_to(last: str, count: int) -> list[str]:
    first = int(last[:4]) * 12 + int(last[5:7]) - count
    return [f"{n // 12:04d}-{n % 12 + 1:02d}" for n in range(first, first + count)]


def topics(card: Card) -> set[str]:
    return {re.sub(r"[\s_]+", "-", tag.strip().lower()) for tag in card.get("niche_tags") or []} - {""}


def assign(cards: list[Card]) -> dict[str, list[Card]]:
    """niche -> its cards. A card joins one niche: the rarest, so most specific, of the topics that apply to it."""
    seen = {topic for card in cards for topic in topics(card)}

    def canonical(topic: str) -> str:
        return topic[:-1] if topic.endswith("s") and topic[:-1] in seen else topic

    tagged = [{canonical(t) for t in topics(card)} - GENERIC for card in cards]
    sizes = Counter(topic for found in tagged for topic in found)
    vocabulary = {topic: size for topic, size in sizes.items() if size >= MIN_CARDS}
    phrases = {topic: re.compile(r"\b" + r"[\s-]+".join(map(re.escape, topic.split("-"))) + r"s?\b", re.I)
               for topic in vocabulary}
    members: dict[str, list[Card]] = {}
    for card, found in zip(cards, tagged, strict=True):
        if not topics(card):  # no topics at all (Hacker News): look for a niche's words in the name and summary
            words = f"{card.get('name', '')}\n{card.get('summary', '')}"
            found = {topic for topic, phrase in phrases.items() if phrase.search(words)}
        if candidates := [t for t in found if t in vocabulary]:
            members.setdefault(min(candidates, key=lambda t: (vocabulary[t], t)), []).append(card)
    return members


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


def build(cards: list[Card]) -> dict[str, Any]:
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

    members = assign(cards)
    all_previous, all_recent = in_trend(cards)
    crowded = CROWDED * statistics.median(map(len, members.values())) if members else 0
    found = []
    for name, group in sorted(members.items(), key=lambda item: (-len(item[1]), item[0])):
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
            "unclustered": len(cards) - sum(map(len, members.values())), "niches": found}
