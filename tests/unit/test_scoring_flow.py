"""M9 -> M10 -> M11 in one process, with a stand-in model: the records feed the verdict engine and its gates, and the
rubric copies shipped with M9 are the reviewed files."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for module in ("validators", "scorer", "verdict"):
    sys.path.insert(0, str(ROOT / "services" / module))

from scd_scorer import app as scorer_app  # noqa: E402
from scd_validators import team  # noqa: E402
from scd_verdict import config, engine  # noqa: E402

PROFILE = {"user_id": "u1", "skills": ["python"], "hours_per_week": 10, "weeks_available": 8, "team_size": 2,
           "compute": "laptop", "goal": "portfolio", "interests": ["testing"]}
EVIDENCE = [{"evidence_id": f"card_{n}#c0", "card_id": f"card_{n}", "quote": "Broken links in README files",
             "source": source, "url": f"https://example.org/{n}", "retrieved_at": "2026-11-28T10:00:00+00:00"}
            for n, source in enumerate(("github", "hackernews", "producthunt"))]


def stand_in(effort):
    def ask(messages, run_id):
        dimension = json.loads(messages[1]["content"])["dimension"]
        facts = {"effort_hours": effort} if dimension == "feasibility" else {}
        return json.dumps({"score": 4, "confidence": 0.8, "evidence_ids": [e["evidence_id"] for e in EVIDENCE],
                           "reason": "stand-in", **facts}), "stand-in-model"

    return ask


def decide(effort, evidence=EVIDENCE):
    scorer_app.ask = stand_in(effort)

    def send(url, body, run_id):
        return scorer_app.service.handle("POST", "/score", json.dumps(body).encode(), {"X-Run-Id": run_id})

    answered = team.validate("Check README links", PROFILE, evidence, team.client("http://scorer:8000", send), "r")
    scores = {record["dimension"]: record for record in answered["scores"]}
    return engine.decide(scores, PROFILE, evidence, config.load())


def test_the_scores_reach_the_verdict_engine():
    verdict = decide(effort=80)
    assert verdict["verdict"] == "GO" and verdict["abstained"] == [] and verdict["gates"]["feasibility"] == "pass"


def test_the_model_effort_estimate_drives_the_hours_gate():
    verdict = decide(effort=900)
    assert verdict["verdict"] == "NO-GO" and verdict["gates"]["feasibility"] == "fail"


def test_no_evidence_gives_insufficient_evidence():
    verdict = decide(effort=80, evidence=[])
    assert verdict["verdict"] == "INSUFFICIENT_EVIDENCE" and len(verdict["abstained"]) == 6


def test_the_rubrics_shipped_with_the_validators_are_the_reviewed_files():
    originals = {p.name: p.read_bytes() for p in ROOT.glob("rubrics/*.json")}
    copies = {p.name: p.read_bytes() for p in ROOT.glob("services/validators/scd_validators/rubrics/*.json")}
    assert len(originals) == 6 and copies == originals
