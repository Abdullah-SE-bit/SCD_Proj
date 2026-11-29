"""A recorded world for M8 tests: scripted role answers, a niche map, search results and a critic. No model runs."""

import json

from scd_ideation import calls, roles
from scd_ideation.trace import Tracer

STUDENT = {"skills": ["python"], "interests": ["study"], "hours_per_week": 10, "weeks_available": 10, "team_size": 2,
           "goal": "portfolio", "compute": "laptop", "available_hours": 200}
NICHE_MAP = {"as_of": "2026-11", "niches": [{"name": "study", "title": "Study tools", "label": "rising",
             "n_cards": 40, "gaps": [{"card_id": f"gap{n}", "url": f"https://x/gap{n}", "source": "github",
                                      "quote": f"I wish revision decks did thing {n}"} for n in range(3)]}]}


def found(n, quote="Another planner for revision timetables"):
    return {"evidence_id": f"kb{n}#c0", "card_id": f"kb{n}", "quote": quote, "source": "github",
            "url": f"https://x/kb{n}", "retrieved_at": "2026-11-28"}


def idea(title, hours=80, gap="gap0#c0", text=None):
    return {"title": title, "text": text or f"{title} helps students revise from their own notes.", "niche": "study",
            "gap_ids": [gap], "effort_hours": hours}


def doubt(idea_id, text, fatal=True, evidence="kb0#c0"):
    return {"idea_id": idea_id, "text": text, "evidence_ids": [evidence], "fatal": fatal}


class World:
    """`ideas` and `objections` hold one list per round. The critic supports claims whose text is in `supported`."""

    def __init__(self, ideas, objections=(), supported=()):
        self.ideas, self.objections, self.supported = list(ideas), list(objections), set(supported)
        self.asked: list = []
        self.search_results = [found(0)]
        self.sent: list = []
        self.others = calls.Others("http://tools", "http://analyst", "http://kb", "http://critic", self.send)
        self.tracer = Tracer("ideation", url="http://m13", send=lambda _, record: self.sent.append(record))

    def send(self, method, url, body, run_id, timeout):
        self.asked.append((url, body))
        if url.endswith("/niches"):
            return 200, NICHE_MAP
        if url.endswith("/search"):
            return 200, self.search_results
        if url.endswith("/check"):
            return 200, {"results": [{"claim_id": c["claim_id"], "supported": c["text"] in self.supported}
                                     for c in body["claims"]]}
        system = body["messages"][0]["content"]
        given = json.loads(body["messages"][1]["content"])
        if system == roles.IDEATOR:
            reply = {"ideas": self.ideas.pop(0)}
        elif system == roles.ANALYST:
            reply = {"ideas": [{"idea_id": i["idea_id"], "complaints": [
                {"text": "revision is manual", "evidence_ids": [i["evidence_ids"][0]]}]} for i in given["ideas"]]}
        else:
            reply = {"objections": self.objections.pop(0) if self.objections else []}
        return 200, {"content": json.dumps(reply)}

    def roles_asked(self, system):
        return [json.loads(body["messages"][1]["content"]) for url, body in self.asked
                if url.endswith("/llm") and body["messages"][0]["content"] == system]

    def records(self):
        assert self.tracer.flush()
        return [r for r in self.sent if r["tool"] == "debate_round"]
