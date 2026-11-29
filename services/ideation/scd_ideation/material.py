"""What the debate starts from (DSC-001): the niches that suit the student and the complaints found in them."""

import re
from typing import Any

MAX_NICHES, GAPS_PER_NICHE = 3, 5


class NoNiche(Exception):
    """The niche map holds nothing to start from."""


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9+#]+", text.lower()) if len(w) > 2}


def choose(niches: list[dict[str, Any]], interests: list[str], wanted: str | None) -> list[dict[str, Any]]:
    """Up to three niches with gaps: the one asked for, otherwise closest to the interests, then rising ones."""
    held = [n for n in niches if n.get("gaps")]
    if wanted:
        asked = words(wanted)
        held = [n for n in held if asked & words(f"{n['name']} {n.get('title', '')}")]
    if not held:
        raise NoNiche("no niche with stated gaps matches" if wanted else "the niche map holds no gaps")
    liked = words(" ".join(interests))

    def rank(niche: dict[str, Any]) -> tuple[int, bool, int, str]:
        text = " ".join([niche["name"], niche.get("title", ""), *(g["quote"] for g in niche["gaps"])])
        return -len(liked & words(text)), niche.get("label") != "rising", -niche.get("n_cards", 0), niche["name"]

    return sorted(held, key=rank)[:MAX_NICHES]


def gap_evidence(niches: list[dict[str, Any]], as_of: str) -> dict[str, dict[str, str]]:
    """The niches' gap sentences as evidence items, by id. One per card: the card's first listed complaint."""
    found: dict[str, dict[str, str]] = {}
    for niche in niches:
        for gap in niche["gaps"][:GAPS_PER_NICHE]:
            evidence_id = f"{gap['card_id']}#c0"
            found.setdefault(evidence_id, {
                "evidence_id": evidence_id, "card_id": gap["card_id"], "quote": gap["quote"], "source": gap["source"],
                "url": gap["url"], "retrieved_at": as_of, "niche": niche["name"]})
    return found
