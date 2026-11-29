"""What a run is given; for a Validate run, and the only questions it may ask (VAL-001, USR-005, AMB-12).

The question set is fixed: the profile values the Verdict Engine reads. A missing one is assumed while evidence and
scores are collected; then the engine is run with every plausible answer, and the value is asked for only if the
verdict or a gate depends on it.
"""

import itertools
import re
from collections.abc import Callable
from typing import Any

MAX_IDEA, MAX_TITLE, MAX_NAMES, MAX_OBJECTIONS = 2000, 200, 50, 10
MAX_NICHE = 100  # M8's limit
ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
DIMENSIONS = ("demand_pain", "competition", "differentiation", "feasibility", "risk", "learning")
GOALS = ("startup", "portfolio", "course_project")
QUESTIONS: dict[str, tuple[str, tuple[Any, ...], Any]] = {  # field: question, plausible answers, assumed meanwhile
    "hours_per_week": ("How many hours a week can each team member give it?", (5, 15, 30), 15),
    "weeks_available": ("How many weeks do you have to build it?", (4, 12, 24), 12),
    "team_size": ("How many people will build it?", (1, 2, 4), 1),
    "goal": ("What is it for: a startup, your portfolio or a course project?", GOALS, "course_project"),
}


class Refused(ValueError):
    """A request the service must not start."""


def names(value: Any) -> bool:
    return isinstance(value, list) and len(value) <= MAX_NAMES and all(
        isinstance(item, str) and 0 < len(item) <= 100 for item in value)


def value_problem(field: str, value: Any) -> str | None:
    """What is wrong with one answer to one of the questions."""
    if field == "goal":
        return None if value in GOALS else f"goal must be one of {', '.join(GOALS)}"
    if field == "hours_per_week":
        fine = type(value) in (int, float) and 0 <= value <= 168
        return None if fine else "hours_per_week must be 0 to 168"
    low, high = (0, 520) if field == "weeks_available" else (1, 100)
    return None if type(value) is int and low <= value <= high else f"{field} must be a whole number {low} to {high}"


def profile(value: Any, user_id: str | None = None) -> dict[str, Any]:
    """The profile as given. Only the asked-about values may be missing."""
    if not isinstance(value, dict):
        raise Refused("profile must be an object")
    owner = value.get("user_id", user_id)
    if not isinstance(owner, str) or not ID.fullmatch(owner) or (user_id and owner != user_id):
        raise Refused("profile needs the user_id of the student")
    if not (names(value.get("skills")) and names(value.get("interests"))):
        raise Refused("profile needs lists of skills and interests")
    if value.get("compute") not in ("laptop", "free_gpu", "paid"):
        raise Refused("profile compute must be laptop, free_gpu or paid")
    given = {"user_id": owner, "skills": value["skills"], "interests": value["interests"], "compute": value["compute"]}
    for field in QUESTIONS:
        if value.get(field) is not None:
            if wrong := value_problem(field, value[field]):
                raise Refused(wrong)
            given[field] = value[field]
    return given


def objections(value: Any) -> list[dict[str, Any]]:
    """Claims the student raises against a score; the critic checks them like the Skeptic's (USR-008)."""
    if value is None:
        return []
    if not (isinstance(value, list) and len(value) <= MAX_OBJECTIONS and all(
            isinstance(item, dict) and item.get("dimension") in DIMENSIONS
            and isinstance(item.get("text"), str) and 0 < len(item["text"]) <= 500
            and isinstance(item.get("evidence_ids"), list)
            and all(isinstance(i, str) for i in item["evidence_ids"]) for item in value)):
        raise Refused(f"objections are at most {MAX_OBJECTIONS} items with a dimension, a text and evidence_ids")
    return [{k: item[k] for k in ("dimension", "text", "evidence_ids")} for item in value]


def text_of(value: Any, name: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise Refused(f"{name} must be a text of 1 to {limit} characters")
    return value.strip()


def request(body: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(request, profile) from the body of POST /runs."""
    idea = body.get("idea")
    if not isinstance(idea, dict):
        raise Refused("idea must be an object with a text")
    text = text_of(idea.get("text"), "idea text", MAX_IDEA)
    wanted: dict[str, Any] = {"text": text, "objections": objections(body.get("objections")),
                              "title": text_of(idea.get("title", text[:80]), "idea title", MAX_TITLE)}
    if "idea_id" in idea:
        if not isinstance(idea["idea_id"], str) or not ID.fullmatch(idea["idea_id"]):
            raise Refused("invalid idea_id")
        wanted["idea_id"] = idea["idea_id"]
    deep = body.get("deep", False)
    if not isinstance(deep, bool):
        raise Refused("deep must be true or false")
    return {**wanted, "deep": deep}, profile(body.get("profile"))


def missing(given: dict[str, Any]) -> list[str]:
    return [field for field in QUESTIONS if field not in given]


def discover(body: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """(request, profile) from the body of POST /discover. M8 needs the whole profile, so nothing is asked later."""
    given = profile(body.get("profile"))
    if missing(given):
        raise Refused(f"save these in your profile first: {', '.join(missing(given))}")
    niche = body.get("niche")
    return {"niche": None if niche is None else text_of(niche, "niche", MAX_NICHE)}, given


def completed(given: dict[str, Any]) -> dict[str, Any]:
    return {**{field: QUESTIONS[field][2] for field in missing(given)}, **given}


def questions(given: dict[str, Any], outcome: Callable[[dict[str, Any]], Any]) -> list[dict[str, Any]]:
    """The missing values that can change `outcome` over the plausible answers; at most 81 engine calls."""
    fields = missing(given)
    results = {values: outcome({**given, **dict(zip(fields, values, strict=True))})
               for values in itertools.product(*(QUESTIONS[field][1] for field in fields))}
    asked = []
    for index, field in enumerate(fields):
        groups: dict[tuple[Any, ...], list[Any]] = {}
        for values, result in results.items():
            groups.setdefault(values[:index] + values[index + 1:], []).append(result)
        if any(any(result != group[0] for result in group) for group in groups.values()):
            question, choices, _ = QUESTIONS[field]
            asked.append({"field": field, "question": question, "choices": list(choices)})
    return asked


def answers(value: Any, asked: list[dict[str, Any]]) -> dict[str, Any]:
    wanted = [item["field"] for item in asked]
    if not isinstance(value, dict) or set(value) != set(wanted):
        raise Refused(f"answer exactly these: {', '.join(wanted)}")
    for field in wanted:
        if wrong := value_problem(field, value[field]):
            raise Refused(wrong)
    return value
