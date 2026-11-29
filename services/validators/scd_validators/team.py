"""Four scorers running in parallel (VAL-003, M09-001, M09-002), and the evidence check on what comes back (M09-004).

Each scorer has its own rubrics and feature tools. A scorer that fails abstains; the others carry on.
"""

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, NamedTuple

from scd_validators import features
from scd_validators.base import log
from scd_validators.trace import Tracer


class Scorer(NamedTuple):
    dimensions: tuple[str, ...]  # each has its own rubric file (AMB-01)
    tools: tuple[Callable[[features.Context], dict[str, Any]], ...]


SCORERS = {
    "demand_pain": Scorer(("demand_pain",), (features.demand_pain,)),
    "competition": Scorer(("competition", "differentiation"), (features.competition, features.differentiation)),
    "feasibility": Scorer(("feasibility", "learning"), (features.feasibility, features.learning)),
    "risk": Scorer(("risk",), (features.risk,)),
}
# Copies of the repository's rubrics/, because the image builds from this module's directory.
RUBRICS = {d: json.loads((Path(__file__).with_name("rubrics") / f"{d}.json").read_text("utf-8"))
           for s in SCORERS.values() for d in s.dimensions}
FIELDS = ("dimension", "score", "confidence", "evidence_ids", "features", "reason", "rubric_version", "model")

tracer = Tracer("validators")  # sends only when TRACE_URL is set

Ask = Callable[[dict[str, Any], str], dict[str, Any]]  # POST /score body, run_id -> score record
Send = Callable[[str, dict[str, Any], str], tuple[int, dict[str, Any]]]


class Abstained(Exception):
    pass


def http_post(url: str, body: dict[str, Any], run_id: str) -> tuple[int, dict[str, Any]]:
    if not url.startswith(("http://", "https://")):
        raise ValueError("the scorer address starts with http:// or https://")
    headers = {"Content-Type": "application/json", "X-Run-Id": run_id}
    request = urllib.request.Request(url, json.dumps(body).encode(), headers)
    try:
        with urllib.request.urlopen(request, timeout=150) as reply:  # nosec B310 - the scorer may ask twice
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def client(base: str, send: Send = http_post) -> Ask:
    url = base.rstrip("/") + "/score"

    def ask(body: dict[str, Any], run_id: str) -> dict[str, Any]:
        try:
            status, answer = send(url, body, run_id)
        except (OSError, ValueError):
            raise Abstained("the scoring model is unavailable") from None
        if status == 200:
            return answer
        if status == 422 and answer.get("abstain"):
            raise Abstained(str(answer.get("reason")))
        raise Abstained("the scoring model is unavailable")

    return ask


def number(value: Any, low: float, high: float) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and low <= value <= high


def check(record: Any, dimension: str, retrieved: set[str], computed: dict[str, Any]) -> dict[str, Any]:
    """The record if it may reach the Verdict Engine; the computed features replace whatever came back for them."""
    if not isinstance(record, dict) or record.get("dimension") != dimension:
        raise Abstained("the score is for another dimension")
    cited = record.get("evidence_ids")
    if not isinstance(cited, list) or not cited:
        raise Abstained("the score cites no evidence")
    if not all(isinstance(c, str) and c in retrieved for c in cited):
        raise Abstained("the score cites evidence that was not retrieved")
    if not (number(record.get("score"), 0, 5) and number(record.get("confidence"), 0, 1)
            and isinstance(record.get("features"), dict)
            and all(isinstance(record.get(k), str) and record[k] for k in ("reason", "model"))
            and record.get("rubric_version") == f"{dimension}@v{RUBRICS[dimension]['version']}"):
        raise Abstained("the score record is invalid")
    return {**{k: record[k] for k in FIELDS}, "features": {**record["features"], **computed}}


def validate(idea: str, profile: dict[str, Any], evidence: list[dict[str, Any]], ask: Ask,
             run_id: str) -> dict[str, Any]:
    if not evidence:
        return {"scores": [], "timings": [], "abstained": [
            {"dimension": d, "reason": "no evidence was retrieved"} for d in RUBRICS]}
    context = features.context(idea, profile, evidence)
    retrieved = {item["evidence_id"] for item in evidence}
    start = time.perf_counter()

    def work(name: str) -> tuple[list[dict[str, Any]], list[dict[str, str]], dict[str, Any]]:
        scorer, scores, abstained = SCORERS[name], [], []
        began, clock = time.perf_counter() - start, time.monotonic()
        log(service="validators", run_id=run_id, scorer=name, event="start")
        for dimension, tool in zip(scorer.dimensions, scorer.tools, strict=True):
            try:
                computed = tool(context)
                body = {"rubric": RUBRICS[dimension], "idea": idea, "evidence": evidence, "features": computed}
                scores.append(check(ask(body, run_id), dimension, retrieved, computed))
            except Abstained as why:
                abstained.append({"dimension": dimension, "reason": str(why)})
            except Exception as error:  # one failing scorer must not stop the others
                abstained.append({"dimension": dimension, "reason": f"the scorer failed ({type(error).__name__})"})
        ended = time.perf_counter() - start
        tracer.record(run_id, "tool_call", name, {"dimensions": scorer.dimensions, "evidence_ids": sorted(retrieved)},
                      {"scores": scores, "abstained": abstained}, started=clock)
        log(service="validators", run_id=run_id, scorer=name, event="end", scored=len(scores),
            abstained=len(abstained))
        return scores, abstained, {"scorer": name, "started": round(began, 6), "finished": round(ended, 6)}

    with ThreadPoolExecutor(len(SCORERS)) as pool:
        done = list(pool.map(work, SCORERS))
    return {"scores": [s for scores, _, _ in done for s in scores],
            "abstained": [a for _, abstained, _ in done for a in abstained],
            "timings": [timing for _, _, timing in done]}
