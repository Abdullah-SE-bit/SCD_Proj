"""M8 ideation. POST /debate proposes ideas for a student (Discover, steps 1 to 6); POST /objections is the Skeptic
for a Validate run.
"""

import os
from typing import Any

from scd_ideation import debate, material, roles
from scd_ideation.base import Request, Service, log
from scd_ideation.calls import Others, Unavailable
from scd_ideation.trace import Tracer

MAX_IDEAS, MAX_NAMES, MAX_EVIDENCE = 5, 50, 50


def address(name: str, host: str) -> str:
    return os.environ.get(name) or f"http://{host}:8000"


service = Service("ideation", "M8")
tracer = Tracer("ideation")  # sends only when TRACE_URL is set
others = Others(address("TOOLS_URL", "tools"), address("ANALYST_URL", "analyst"), address("KB_URL", "kb"),
                address("CRITIC_URL", "critic"))


class BadRequest(ValueError):
    pass


def number(value: Any, low: float, high: float) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def names(value: Any) -> bool:
    return isinstance(value, list) and len(value) <= MAX_NAMES and all(
        isinstance(item, str) and 0 < len(item) <= 100 for item in value)


def student(profile: Any) -> dict[str, Any]:
    """What the roles may know about the student: no user id."""
    if not (isinstance(profile, dict) and names(profile.get("skills")) and names(profile.get("interests"))
            and number(profile.get("hours_per_week"), 0, 168) and number(profile.get("weeks_available"), 0, 520)
            and number(profile.get("team_size"), 1, 100) and isinstance(profile.get("goal"), str)
            and isinstance(profile.get("compute"), str)):
        raise BadRequest("profile must hold skills, interests, hours_per_week, weeks_available, team_size, goal "
                         "and compute")
    kept = {k: profile[k] for k in ("skills", "interests", "hours_per_week", "weeks_available", "team_size", "goal",
                                    "compute")}
    return {**kept, "available_hours": kept["hours_per_week"] * kept["weeks_available"] * kept["team_size"]}


@service.route("POST", "/debate")
def post_debate(request: Request) -> tuple[int, Any]:
    body, run_id = request["body"], request["run_id"]
    niche, wanted = body.get("niche"), body.get("count", 3)
    try:
        who = student(body.get("profile"))
        if niche is not None and not (isinstance(niche, str) and 0 < len(niche) <= 100):
            raise BadRequest("niche must be a text of 1 to 100 characters")
        if not (type(wanted) is int and 1 <= wanted <= MAX_IDEAS):
            raise BadRequest(f"count must be 1 to {MAX_IDEAS}")
        return 200, debate.run(others, tracer, who, niche, wanted, run_id)
    except BadRequest as error:
        return 400, {"error": str(error)}
    except material.NoNiche as error:
        return 404, {"error": str(error)}
    except Unavailable as error:
        log(service="ideation", run_id=run_id, error=str(error))
        return 503, {"error": str(error)}


@service.route("POST", "/objections")
def post_objections(request: Request) -> tuple[int, Any]:
    body, run_id = request["body"], request["run_id"]
    idea, evidence, scores = body.get("idea"), body.get("evidence"), body.get("scores")
    if not (isinstance(idea, str) and 0 < len(idea) <= 2000 and isinstance(evidence, list)
            and len(evidence) <= MAX_EVIDENCE and isinstance(scores, list) and len(scores) <= 6
            and all(isinstance(e, dict) and isinstance(e.get("evidence_id"), str) and isinstance(e.get("quote"), str)
                    for e in evidence)
            and all(isinstance(s, dict) and isinstance(s.get("dimension"), str) for s in scores)):
        return 400, {"error": "send idea, evidence and scores"}
    asked = {"idea": idea,
             "scores": [{k: s.get(k) for k in ("dimension", "score", "reason")} for s in scores],
             "evidence": [{k: e.get(k) for k in ("evidence_id", "quote", "source")} for e in evidence]}
    known, dimensions = {e["evidence_id"] for e in evidence}, {s["dimension"] for s in scores}
    try:
        found = others.ask(roles.CHALLENGER, asked, lambda a: roles.doubts(a, dimensions, known), run_id)
    except Unavailable as error:
        log(service="ideation", run_id=run_id, error=str(error))
        return 503, {"error": str(error)}
    tracer.record(run_id, "tool_call", "objections", {"dimensions": sorted(dimensions)}, {"objections": found})
    return 200, {"objections": found}


if __name__ == "__main__":
    service.run()
