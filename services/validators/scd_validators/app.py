"""M9 validators: POST /scores runs the four scorers on one idea, a student profile and the retrieved evidence."""

import os
from typing import Any

from scd_validators import team
from scd_validators.base import Service

MAX_IDEA, MAX_ITEMS, MAX_NAMES = 2000, 50, 50
EVIDENCE_FIELDS = ("evidence_id", "card_id", "quote", "source", "url", "retrieved_at")

service = Service("validators", "M9")
ask: team.Ask = team.client(os.environ.get("SCORER_URL") or "http://scorer:8000")


def texts(value: Any) -> bool:
    return isinstance(value, list) and len(value) <= MAX_NAMES and all(isinstance(v, str) and v for v in value)


def problem(idea: Any, profile: Any, evidence: Any) -> str | None:
    if not isinstance(idea, str) or not idea.strip() or len(idea) > MAX_IDEA:
        return f"idea must be a text of 1 to {MAX_IDEA} characters"
    if not (isinstance(profile, dict) and isinstance(profile.get("user_id"), str)
            and texts(profile.get("skills")) and texts(profile.get("interests"))
            and team.number(profile.get("hours_per_week"), 0, 168)
            and type(profile.get("weeks_available")) is int and profile["weeks_available"] >= 0
            and type(profile.get("team_size")) is int and profile["team_size"] >= 1
            and profile.get("compute") in ("laptop", "free_gpu", "paid")
            and profile.get("goal") in ("startup", "portfolio", "course_project")):
        return "profile must follow the student profile contract"
    if not isinstance(evidence, list) or len(evidence) > MAX_ITEMS or not all(
            isinstance(item, dict) and all(isinstance(item.get(name), str) for name in EVIDENCE_FIELDS)
            for item in evidence):
        return f"evidence must be a list of at most {MAX_ITEMS} evidence items"
    return None


@service.route("POST", "/scores")
def scores(request: dict[str, Any]) -> tuple[int, Any]:
    idea, profile, evidence = (request["body"].get(k) for k in ("idea", "profile", "evidence"))
    if refused := problem(idea, profile, evidence):
        return 400, {"error": refused}
    return 200, {"run_id": request["run_id"], **team.validate(idea, profile, evidence, ask, request["run_id"])}


if __name__ == "__main__":
    service.run()
