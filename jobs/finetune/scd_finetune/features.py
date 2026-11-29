"""Numbers computed in code from the idea, the profile and the retrieved evidence (VAL-004, M09-003).

Same data, same numbers. A value the evidence cannot show (growth over time, competitor strength, launch dates, goal
fit) is None and is never guessed.
"""

import re
from collections.abc import Iterable
from typing import Any

# ponytail: word lists and shared-word similarity; they miss paraphrases and flag some innocent words. Swap in the
# embedding service and a classifier if the evaluation shows these features mislead the scores.
COMPLAINT = ("i wish", "painful", "pain point", "frustrat", "annoying", "struggl", "hate", "tedious", "difficult",
             "hard to", "problem", "complain", "no way to", "by hand", "manually")
GAP = ("i wish", "missing", "does not", "doesn't", "lacks", "no way to", "cannot", "can't", "feature request",
       "would be nice", "painful")
HEAVY = ("train", "fine-tun", "finetun", "large language model", "large model", "gpu", "deep learning")
SENSITIVE = ("health", "medical", "patient", "password", "personal data", "location", "biometric",
             "face recognition", "bank", "payment", "student record", "grades", "children", "private message")
LEGAL = ("scrap", "crawl", "copyright", "pirat", "terms of service", "gdpr", "surveillance")
SAFETY = ("weapon", "self-harm", "suicide", "diagnos", "medication", "drone", "exploit", "malware")
PLATFORMS = ("instagram", "facebook", "whatsapp", "tiktok", "youtube", "twitter", "linkedin", "reddit", "github",
             "gitlab", "google", "gmail", "discord", "telegram", "slack", "openai", "stripe", "paypal", "spotify",
             "amazon", "aws", "azure", "app store", "play store")
SKILLS = ("python", "javascript", "typescript", "java", "kotlin", "swift", "rust", "golang", "c++", "react", "vue",
          "angular", "node", "django", "flask", "fastapi", "flutter", "android", "ios", "docker", "kubernetes", "sql",
          "postgresql", "mongodb", "pytorch", "tensorflow", "machine learning", "computer vision", "robotics",
          "blockchain")
STOP = {"the", "and", "for", "that", "with", "from", "this", "into", "are", "was", "will", "can", "all", "its",
        "their", "they", "your", "you", "our", "app", "who", "how", "when", "which", "using", "use"}
DIRECT, SIMILAR = 0.5, 0.3  # share of the idea's words a card contains

Context = dict[str, Any]


def starts(text: str, terms: Iterable[str]) -> list[str]:
    """Terms found at the start of a word, so "scrap" finds "scraping" and "train" skips "constraint"."""
    return [t for t in terms if re.search(r"(?<![a-z0-9])" + re.escape(t), text)]


def named(text: str, terms: Iterable[str]) -> set[str]:
    """Terms found as whole words, so "java" skips "javascript"."""
    return {t for t in terms if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", text)}


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text) if len(w) > 2 and w not in STOP}


def context(idea: str, profile: dict[str, Any], evidence: list[dict[str, Any]]) -> Context:
    cards: dict[str, list[str]] = {}
    pages: dict[str, list[str]] = {}
    for item in evidence:
        cards.setdefault(item["card_id"], []).append(item["quote"].lower())
        pages.setdefault(item["url"], []).append(item["quote"].lower())
    idea = idea.lower()
    wanted = words(idea)
    texts = {card: " ".join(sorted(quotes)) for card, quotes in cards.items()}
    similarity = {card: len(wanted & words(text)) / len(wanted) if wanted else 0.0 for card, text in texts.items()}
    return {
        "idea": idea, "profile": profile, "similarity": similarity, "texts": texts,
        "pages": [" ".join(sorted(quotes)) for quotes in pages.values()],  # one per distinct URL (AMB-10)
        "platforms": {item["source"] for item in evidence},
        "all": " ".join([idea, *sorted(texts.values())]),
    }


def similar(c: Context) -> list[str]:
    return [card for card, value in c["similarity"].items() if value >= SIMILAR]


def gaps_in_skills(c: Context) -> int:
    return len(named(c["all"], SKILLS) - {s.lower() for s in c["profile"]["skills"]})


def demand_pain(c: Context) -> dict[str, Any]:
    return {"n_sources": len(c["pages"]), "n_platforms": len(c["platforms"]),
            "complaint_count": sum(bool(starts(page, COMPLAINT)) for page in c["pages"]), "trend_growth": None}


def competition(c: Context) -> dict[str, Any]:
    total = len(c["similarity"])
    return {"n_direct_competitors": sum(value >= DIRECT for value in c["similarity"].values()),
            "strong_competitor_count": None, "recent_launch_count": None,
            "niche_saturation": round(len(similar(c)) / total, 4) if total else None}


def differentiation(c: Context) -> dict[str, Any]:
    return {"max_similarity": round(max(c["similarity"].values(), default=0.0), 4), "n_similar_cards": len(similar(c)),
            "uncovered_gap_count": sum(bool(starts(c["texts"][card], GAP)) for card in similar(c))}


def feasibility(c: Context) -> dict[str, Any]:
    profile = c["profile"]
    heavy = bool(starts(c["idea"], HEAVY))
    fits = {"paid": True, "free_gpu": not (heavy and "from scratch" in c["idea"]), "laptop": not heavy}
    return {"available_hours": profile["hours_per_week"] * profile["weeks_available"] * profile["team_size"],
            "skill_gap_count": gaps_in_skills(c), "compute_fit": fits[profile["compute"]]}


def risk(c: Context) -> dict[str, Any]:
    return {"sensitive_data": bool(starts(c["idea"], SENSITIVE)),
            "platform_dependency_count": len(named(c["all"], PLATFORMS)),
            "legal_concern_count": len(starts(c["idea"], LEGAL)),
            "safety_concern": bool(starts(c["idea"], SAFETY))}


def learning(c: Context) -> dict[str, Any]:
    interests = {i.lower() for i in c["profile"]["interests"]}
    return {"wanted_skill_overlap": round(len(named(c["all"], interests)) / len(interests), 4) if interests else None,
            "new_skill_count": gaps_in_skills(c), "goal_match": None}


def compute(idea: str, profile: dict[str, Any], evidence: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    c = context(idea, profile, evidence)
    return {tool.__name__: tool(c)
            for tool in (demand_pain, competition, differentiation, feasibility, risk, learning)}
