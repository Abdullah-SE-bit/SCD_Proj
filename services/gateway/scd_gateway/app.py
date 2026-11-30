"""M1 public API: accounts, profile, history and runs.

A student starts a run with their saved profile, watches it, answers its questions and changes it. The orchestrator
(M3) does the work and keeps the run; the gateway checks who is asking and that the run is theirs.
"""

import os
import re
import secrets
from typing import Any

from scd_gateway import runs, tokens
from scd_gateway.base import Request, log
from scd_gateway.limits import RateLimiter
from scd_gateway.query import parameters
from scd_gateway.stream import Stream, StreamingService
from scd_gateway.trace import Tracer
from scd_gateway.upstream import Client, Unavailable

MAX_IDEA, MAX_NICHE = 2000, 200
IDEA_ID = re.compile(r"[A-Za-z0-9_]{1,80}")
RUN_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
CHANGES = {"challenge": {"objections"}, "whatif": {"text", "profile"}}  # what each action may change in a run

# per minute: logins for one email; all registrations; all new runs; new runs and streams of one student
LOGINS, REGISTRATIONS, RUNS, RUNS_PER_STUDENT, STREAMS_PER_STUDENT = 5, 20, 60, 10, 60
service = StreamingService("gateway", "M1")
profile = Client(os.environ.get("PROFILE_URL") or "http://profile:8000")
orchestrator = Client(os.environ.get("ORCHESTRATOR_URL") or "http://orchestrator:8000")
agentops = Client(os.environ.get("AGENTOPS_URL") or "http://agentops:8000")
limiter = RateLimiter()
tracer = Tracer("gateway")  # sends only when TRACE_URL is set
key = os.environ.get("JWT_SIGNING_KEY", "").encode()
if len(key) < 32:  # never a built-in key: without one, logins end when the process does
    log(service="gateway", event="JWT_SIGNING_KEY missing or shorter than 32 characters; using a temporary key")
    key = secrets.token_bytes(32)


def limited(name: str, limit: int) -> tuple[int, Any] | None:
    wait = limiter.wait(name, limit)
    return (429, {"error": "too many requests", "retry_after": wait}) if wait else None


def credentials(body: dict[str, Any]) -> bool:
    """Shape and size only; the profile service holds the rules."""
    return (set(body) == {"email", "password"} and all(isinstance(value, str) for value in body.values())
            and len(body["email"]) <= 254 and len(body["password"]) <= 128)


def forward(method: str, path: str, body: Any = None) -> tuple[int, Any]:
    try:
        return profile(method, path, body)
    except Unavailable as error:
        log(service="gateway", error=f"profile: {error}")
        return 503, {"error": "accounts are unavailable"}


@service.route("POST", "/auth/register")
def register(request: Request) -> tuple[int, Any]:
    if not credentials(request["body"]):
        return 400, {"error": "send an email and a password"}
    return limited("register", REGISTRATIONS) or forward("POST", "/users", request["body"])


@service.route("POST", "/auth/login")
def login(request: Request) -> tuple[int, Any]:
    body = request["body"]
    if not credentials(body):
        return 400, {"error": "send an email and a password"}
    refused = limited(f"login:{body['email'].strip().lower()}", LOGINS)
    if refused:
        return refused
    status, answer = forward("POST", "/sessions", body)
    return (200, {"token": tokens.issue(answer["user_id"], key)}) if status == 200 else (status, answer)


def signed_in(request: Request) -> str | None:
    scheme, _, token = request["headers"].get("authorization", "").partition(" ")
    return tokens.user_of(token.strip(), key) if scheme.lower() == "bearer" else None


@service.route("GET", "/profile")
def read_profile(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    return forward("GET", f"/users/{user}/profile") if user else (401, {"error": "log in first"})


@service.route("PUT", "/profile")
def write_profile(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    if request["body"].get("user_id", user) != user:
        return 403, {"error": "this is not your profile"}
    return forward("PUT", f"/users/{user}/profile", request["body"] | {"user_id": user})


@service.route("GET", "/ideas")
def list_ideas(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    return forward("GET", f"/users/{user}/ideas") if user else (401, {"error": "log in first"})


@service.route("GET", "/ideas/{id}/versions")
def list_versions(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    idea_id = request["params"]["id"]
    if not IDEA_ID.fullmatch(idea_id):  # it becomes part of an internal address
        return 404, {"error": "no such idea"}
    return forward("GET", f"/users/{user}/ideas/{idea_id}/versions")


@service.route("GET", "/compare")
def compare(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    query = parameters(request)
    chosen = [value for name in ("a", "b") for value in query.get(name, [])[:1]]
    if len(chosen) != 2 or chosen[0] == chosen[1] or not all(IDEA_ID.fullmatch(value) for value in chosen):
        return 400, {"error": "name two different ideas as a and b"}
    return forward("POST", f"/users/{user}/compare", {"ideas": chosen})


@service.route("GET", "/metrics")
def metrics(request: Request) -> tuple[int, Any]:
    """Counts only, no user data."""
    status, answer = forward("GET", "/metrics")
    return (200, {"cache": answer}) if status == 200 else (status, answer)


# --- runs -------------------------------------------------------------------------------------------------------------

def orchestrate(method: str, path: str, body: Any = None) -> tuple[int, Any]:
    try:
        status, answer = orchestrator(method, path, body)
    except Unavailable as error:
        log(service="gateway", error=f"orchestrator: {error}")
        return 503, {"error": "runs are unavailable"}
    if method == "POST" and status < 300:  # a request that starts or moves a run; looking at one is not a step of it
        tracer.record(answer["run_id"], "tool_call", "run_request", {"path": path},
                      {"status": status, "state": answer.get("state")})
    return status, answer


def may_start(user: str) -> tuple[int, Any] | None:
    return limited(f"run:{user}", RUNS_PER_STUDENT) or limited("runs", RUNS)


def begin(user: str, path: str, wanted: dict[str, Any]) -> tuple[int, Any]:
    """Start a run with the student's saved profile."""
    refused = may_start(user)
    if refused:
        return refused
    status, saved = forward("GET", f"/users/{user}/profile")
    if status == 404:
        return 409, {"error": "save your profile first"}
    if status != 200:
        return status, saved
    status, answer = orchestrate("POST", path, {"profile": saved | {"user_id": user}, **wanted})
    return (200, {"run_id": answer["run_id"]}) if status == 202 else (status, answer)


@service.route("POST", "/validate")
def validate(request: Request) -> tuple[int, Any]:
    user, body = signed_in(request), request["body"]
    if not user:
        return 401, {"error": "log in first"}
    idea, deep, idea_id = body.get("idea"), body.get("deep", False), body.get("idea_id")
    if not isinstance(idea, str) or not idea.strip() or len(idea) > MAX_IDEA:
        return 400, {"error": f"idea must be text of 1 to {MAX_IDEA} characters"}
    if not isinstance(deep, bool):
        return 400, {"error": "deep must be true or false"}
    if idea_id is not None and not (isinstance(idea_id, str) and IDEA_ID.fullmatch(idea_id)):
        return 400, {"error": "invalid idea_id"}
    wanted = {"text": idea.strip()} | ({"idea_id": idea_id} if idea_id else {})
    return begin(user, "/runs", {"idea": wanted, "deep": deep})


@service.route("POST", "/discover")
def discover(request: Request) -> tuple[int, Any]:
    """The Discover workflow is the orchestrator's (P07.03); until it has the route this answers 503."""
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    niche = request["body"].get("niche")
    if niche is not None and not (isinstance(niche, str) and 0 < len(niche) <= MAX_NICHE):
        return 400, {"error": f"niche must be text of 1 to {MAX_NICHE} characters"}
    status, answer = begin(user, "/discover", {"niche": niche} if niche else {})
    return (503, {"error": "Discover is not available yet"}) if status == 404 else (status, answer)


def owned(run_id: str, user: str) -> tuple[int, Any]:
    """The orchestrator's view of a run, for its owner only. Another student's run does not exist."""
    if not RUN_ID.fullmatch(run_id):  # it becomes part of an internal address
        return 404, {"error": "unknown run"}
    status, run = orchestrate("GET", f"/runs/{run_id}")
    if status == 404 or (status == 200 and run.get("user_id") != user):
        return 404, {"error": "unknown run"}
    return status, run


def show(run_id: str, user: str) -> tuple[int, Any]:
    status, run = owned(run_id, user)
    if status != 200:
        return status, run
    return 200, {k: v for k, v in run.items() if k != "user_id"} | runs.traced(agentops, run_id)


@service.route("GET", "/runs/{id}")
def run_state(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    return show(request["params"]["id"], user) if user else (401, {"error": "log in first"})


@service.route("GET", "/runs/{id}/events")
def run_events(request: Request) -> tuple[int, Any]:
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    run_id = request["params"]["id"]
    status, run = owned(run_id, user)
    if status != 200:
        return status, run
    return limited(f"stream:{user}", STREAMS_PER_STUDENT) or (200, Stream(runs.events(lambda: show(run_id, user))))


def reply_to(request: Request, action: str) -> tuple[int, Any]:
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    run_id = request["params"]["id"]
    status, run = owned(run_id, user)
    if status != 200:
        return status, run
    status, answer = orchestrate("POST", f"/runs/{run_id}/{action}", request["body"])
    return (200, {"run_id": run_id, "state": answer["state"]}) if status == 200 else (status, answer)


@service.route("POST", "/runs/{id}/answer")
def answer_run(request: Request) -> tuple[int, Any]:
    return reply_to(request, "answer")


@service.route("POST", "/runs/{id}/approve")
def approve_run(request: Request) -> tuple[int, Any]:
    return reply_to(request, "approve")


def change(request: Request, action: str) -> tuple[int, Any]:
    """Challenge a claim (USR-008) or try a change (USR-007): a new run, and a new version of the idea."""
    user = signed_in(request)
    if not user:
        return 401, {"error": "log in first"}
    body = dict(request["body"])
    run_id = body.pop("run_id", None)
    if not isinstance(run_id, str) or not body or set(body) - CHANGES[action]:
        return 400, {"error": f"send run_id and {' or '.join(sorted(CHANGES[action]))}"}
    status, run = owned(run_id, user)
    if status != 200:
        return status, run
    if ((run.get("card") or {}).get("idea") or {}).get("idea_id") != request["params"]["id"]:
        return 404, {"error": "this run has no finished verdict for that idea"}
    refused = may_start(user)
    if refused:
        return refused
    status, answer = orchestrate("POST", f"/runs/{run_id}/change", body)
    return (200, {"run_id": answer["run_id"]}) if status == 202 else (status, answer)


@service.route("POST", "/ideas/{id}/challenge")
def challenge_claim(request: Request) -> tuple[int, Any]:
    return change(request, "challenge")


@service.route("POST", "/ideas/{id}/whatif")
def what_if(request: Request) -> tuple[int, Any]:
    return change(request, "whatif")


if __name__ == "__main__":
    service.run()
