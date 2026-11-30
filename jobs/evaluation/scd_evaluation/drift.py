"""The drift report after ingestion: data freshness, niche coverage and the shift in verdicts (M13-005, OPS-007).

Freshness and coverage come from the card snapshot that ingestion writes. The verdict shift compares the same labelled
ideas in the last two evaluations; with fewer than two there is nothing to compare and the report says null.
"""

import datetime
from collections import Counter
from typing import Any

Report = dict[str, Any]
TOP = 20


def moment(text: str) -> datetime.datetime:
    found = datetime.datetime.fromisoformat(text)
    return found if found.tzinfo else found.replace(tzinfo=datetime.UTC)


def knowledge(cards: list[Report], now: datetime.datetime) -> Report:
    sources: dict[str, list[datetime.datetime]] = {}
    for card in cards:
        sources.setdefault(str(card["source"]), []).append(moment(card["fetched_at"]))
    niches = Counter(tag for card in cards for tag in card.get("niche_tags") or [])
    return {
        "cards": len(cards),
        "sources": {name: {"cards": len(times), "newest": max(times).isoformat(),
                           "age_hours": round((now - max(times)).total_seconds() / 3600, 1)}
                    for name, times in sorted(sources.items())},
        "niches": {"tagged_cards": sum(bool(card.get("niche_tags")) for card in cards), "tags": len(niches),
                   "top": dict(niches.most_common(TOP))},
    }


def shift(evaluations: list[Report]) -> Report | None:
    """Between the last two evaluations, over the ideas that both of them scored."""
    if len(evaluations) < 2:
        return None
    before, after = ({r["item_id"]: r["system"] for r in report["results"] if r["system"]}
                     for report in evaluations[-2:])
    both = before.keys() & after.keys()
    if not both:
        return None
    old, new = Counter(before[i] for i in both), Counter(after[i] for i in both)
    return {"compared": len(both), "changed": sum(before[i] != after[i] for i in both),
            "change_in_share": {v: round((new[v] - old[v]) / len(both), 3) for v in sorted(old | new)
                                if new[v] != old[v]}}


def report(cards: list[Report], previous: list[Report], evaluations: list[Report],
           now: datetime.datetime) -> Report:
    found = knowledge(cards, now)
    since = None
    if previous:
        last = previous[-1]
        since = {"cards": found["cards"] - last["cards"],
                 "sources": {name: entry["cards"] - last["sources"].get(name, {}).get("cards", 0)
                             for name, entry in found["sources"].items()}}
    return {"as_of": now.isoformat(), **found, "since_last": since, "verdict_shift": shift(evaluations)}
