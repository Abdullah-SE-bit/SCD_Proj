"""Neighbouring services for orchestrator tests: the real M9 and M11 code in-process, everything else recorded.

Every value here is a test fixture; no model is called and nothing is measured.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "services" / name) for name in ("verdict", "validators")]

from scd_orchestrator import discover, flow, machine, steps  # noqa: E402
from scd_orchestrator.clients import Unavailable  # noqa: E402
from scd_orchestrator.trace import Tracer  # noqa: E402
from scd_validators import team  # noqa: E402
from scd_verdict import api  # noqa: E402

IDEA = "A flashcard scheduler that turns lecture slides into revision quizzes"
PROFILE = {"user_id": "u1", "skills": ["python"], "interests": [], "compute": "laptop", "hours_per_week": 10,
           "weeks_available": 10, "team_size": 2, "goal": "portfolio"}
EVIDENCE = [{"evidence_id": f"card{n}#c0", "card_id": f"card{n}", "quote": "students struggle to plan revision",
             "source": source, "url": f"https://example.com/{n}", "retrieved_at": "2026-01-01"}
            for n, source in enumerate(("github", "hackernews", "producthunt"))]
CITED = [item["evidence_id"] for item in EVIDENCE]


def candidate(name):
    """One surviving idea as M8 answers it."""
    return {"title": name, "text": f"{name} flashcard revision idea", "niche": "study", "gap_ids": [CITED[0]],
            "effort_hours": 80, "evidence_ids": CITED, "complaints": [], "missing_features": [],
            "objections": [{"text": "others plan revision", "evidence_ids": [CITED[1]], "fatal": False}],
            "round": 1}


def debate(ideas):
    return {"ideas": ideas, "dropped": [{"title": "Copy", "round": 1, "why": "a product exists"}], "rounds": 2,
            "niches": [{"name": "study", "title": "Study tools", "label": "rising"}], "evidence": EVIDENCE}


class Service:
    """Records what it is asked. `down` makes it unreachable; `reply` may be replaced by a test."""

    def __init__(self, reply):
        self.reply, self.asked, self.down = reply, [], False

    def __call__(self, path, body=None, run_id="", method="POST"):
        self.asked.append((path, body))
        if self.down:
            raise Unavailable("down")
        return self.reply(path, body, run_id)


class World:
    def __init__(self, effort_hours=100, score=4.0, **scores):
        self.effort, self.score, self.scores = effort_hours, score, scores
        self.objections, self.supported = [], set()
        self.sent: list = []
        self.kb = Service(lambda *_: (200, EVIDENCE))
        self.scouts = Service(lambda *_: (200, {"items": [], "error": None}))
        self.validators = Service(lambda _, body, run: (200, team.validate(
            body["idea"], body["profile"], body["evidence"], self.model, run)))
        self.verdict = Service(self.engine)
        self.skeptic = Service(lambda *_: (200, {"objections": self.objections}))
        self.critic = Service(self.check)
        self.profile = Service(self.history)
        self.debate = debate([candidate("Flashcards")])
        self.ideation = Service(self.debated)
        self.traced: dict[str, list] = {}
        self.agentops = Service(self.trace)
        self.versions = 0
        tracer = Tracer("orchestrator", url="http://m13", send=lambda _, record: self.sent.append(record))
        self.tracer = tracer
        services = steps.Services(self.kb, self.scouts, self.validators, self.verdict, self.skeptic, self.critic,
                                  self.profile, self.agentops)
        self.runs = machine.Runs()
        validate = steps.Validate(services, tracer)
        runner = validate.machine()
        self.flows = flow.Flows(runner, self.runs, lambda work, run: work(run))
        runner.steps |= discover.Discover(validate, self.ideation, self.flows.check, tracer).steps()

    def call(self, run_id):
        """One model call as M5 traces it."""
        self.traced.setdefault(run_id, []).append(
            {"kind": "llm_call", "tokens_in": 1500, "tokens_out": 500, "cost_usd": 0.0})

    def trace(self, path, body, run_id):
        records = self.traced.get(path.split("/")[2])
        return (200, records) if records else (404, {"error": "unknown run"})

    def debated(self, path, body, run_id):
        self.call(run_id)
        return 200, self.debate

    def model(self, body, run_id):
        self.call(run_id)
        dimension = body["rubric"]["dimension"]
        extra = {"effort_hours": self.effort} if dimension == "feasibility" else {}
        score = self.scores.get(dimension, self.score)
        return {"dimension": dimension, "score": score, "confidence": 0.8, "evidence_ids": CITED,
                "features": extra, "reason": "fixture", "model": "fixture",
                "rubric_version": f"{dimension}@v{body['rubric']['version']}"}

    def check(self, path, body, run_id):
        if path == "/input":
            return 200, {"allowed": True, "reasons": []}
        return 200, {"results": [{"claim_id": c["claim_id"], "supported": c["text"] in self.supported}
                                 for c in body["claims"]]}

    def engine(self, _, body, run_id):
        return 200, api.verdict(body, run_id)

    def history(self, path, body, run_id):
        if path.endswith("/verdict"):
            return 201, {}
        self.versions += 1
        return 201, {"idea_id": "idea1", "version": self.versions}

    def start(self, profile=PROFILE, **body):
        return self.flows.start({"profile": profile, "idea": {"text": IDEA}, **body})

    def records(self, tool):
        assert self.tracer.flush()
        return [record for record in self.sent if record["tool"] == tool]
