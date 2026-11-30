"""M13 evaluation job: `verdicts` runs the harness on the labelled ideas, `drift` writes the report after ingestion
and `dashboard` renders the operations page.

Each report is printed as JSON and stored in M13 as a trace record under a fixed run id, so the history of reports is
read with GET /runs/{id}/trace. `verdicts` exits 1 when a check fails or the result is below the baseline.
"""

import argparse
import datetime
import json
import os
import secrets
import sys
import urllib.error
import urllib.request
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from scd_evaluation import dashboard, drift, harness

EVALUATIONS, DRIFTS = "evaluation-report", "drift-report"
BASELINE = Path(__file__).with_name("baseline.json")  # absent until a real evaluation is accepted as the baseline


def log(**fields: Any) -> None:
    print(json.dumps({"job": "evaluation", **fields}), flush=True)


def http(method: str, url: str, body: Any = None) -> tuple[int, Any]:
    if not url.startswith(("http://", "https://")):
        raise ValueError("a service address starts with http:// or https://")
    request = urllib.request.Request(url, None if body is None else json.dumps(body).encode(), method=method,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as reply:  # nosec B310
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def lines(path: Path) -> tuple[list[dict[str, Any]], int]:
    """(the JSON objects of a JSON-lines file, how many lines were not one)."""
    found, unreadable = [], 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except ValueError:
            value = None
        if isinstance(value, dict):
            found.append(value)
        else:
            unreadable += 1
    return found, unreadable


def history(api: harness.Api, agentops: str, run_id: str) -> list[dict[str, Any]]:
    status, records = api("GET", f"{agentops}/runs/{run_id}/trace")
    if status == 404:
        return []
    if status != 200:
        raise OSError(f"earlier reports could not be read: {status}")
    return [r["output"] for r in records if isinstance(r.get("output"), dict)]


def store(api: harness.Api, agentops: str, run_id: str, report: dict[str, Any]) -> None:
    record = {"run_id": run_id, "step_id": secrets.randbits(48), "parent_step": None, "agent": "evaluation",
              "kind": "tool_call", "tool": "report", "input": None, "output": report, "tokens_in": 0,
              "tokens_out": 0, "cost_usd": 0.0, "latency_ms": 0.0, "retries": 0, "model": None, "cache_hit": False,
              "error": None, "ts": datetime.datetime.now(datetime.UTC).isoformat(timespec="microseconds")}
    status, answer = api("POST", f"{agentops}/trace", record)
    if status != 200:
        raise OSError(f"the report could not be stored: {status} {answer}"[:300])


def verdicts(args: argparse.Namespace, api: harness.Api) -> int:
    labels, _ = lines(args.labels)
    if args.limit:
        labels = labels[:args.limit]
    if not labels:
        raise ValueError(f"no labelled ideas in {args.labels}")
    started = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    report = {"started": started, **harness.run(labels, api, args.orchestrator, args.agentops)}
    baseline = json.loads(args.baseline.read_text("utf-8")) if args.baseline.is_file() else None
    report["regressions"] = harness.regressions(report["summary"], baseline)
    report["baseline"] = baseline
    log(report=report)  # printed first: a report that cannot be stored is still in the log
    store(api, args.agentops, EVALUATIONS, report)
    log(status="completed", summary=report["summary"], regressions=report["regressions"])
    return 1 if report["regressions"] else 0


def drifted(args: argparse.Namespace, api: harness.Api) -> int:
    cards, unreadable = lines(args.snapshot)
    report = drift.report(cards, history(api, args.agentops, DRIFTS), history(api, args.agentops, EVALUATIONS),
                          datetime.datetime.now(datetime.UTC))
    report["unreadable"] = unreadable
    log(report=report)
    store(api, args.agentops, DRIFTS, report)
    return 0


def render(args: argparse.Namespace, api: harness.Api) -> int:
    status, answer = api("GET", f"{args.agentops}/metrics")
    if status != 200:
        raise OSError(f"the figures could not be read: {status}")
    evaluations, drifts = (history(api, args.agentops, run_id) for run_id in (EVALUATIONS, DRIFTS))
    now = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    page = dashboard.page(answer["operations"], evaluations[-1] if evaluations else None,
                          drifts[-1] if drifts else None, now)
    if args.out:
        args.out.write_text(page, "utf-8")
    else:
        print(page)
    return 0


def main(argv: Sequence[str] = (), api: harness.Api = http) -> int:
    if not argv:
        log(status="nothing to do", message="name a command: verdicts, drift or dashboard")
        return 0
    env = os.environ.get
    parser = argparse.ArgumentParser(prog="scd_evaluation.job", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("verdicts")
    run.add_argument("--labels", type=Path, default=Path(env("LABELS") or "/eval/labels.jsonl"))
    run.add_argument("--orchestrator", default=env("ORCHESTRATOR_URL") or "http://orchestrator:8000")
    run.add_argument("--limit", type=int, default=int(env("EVAL_LIMIT") or 0), help="only the first N ideas")
    run.add_argument("--baseline", type=Path, default=BASELINE)
    after = commands.add_parser("drift")
    after.add_argument("--snapshot", type=Path, default=Path(env("SNAPSHOT") or "/data/raw/snapshot/cards.jsonl"))
    shown = commands.add_parser("dashboard")
    shown.add_argument("--out", type=Path, help="write the page here instead of printing it")
    for command in (run, after, shown):
        command.add_argument("--agentops", default=env("AGENTOPS_URL") or "http://agentops:8000")
    args = parser.parse_args(argv)
    try:
        return {"verdicts": verdicts, "drift": drifted, "dashboard": render}[args.command](args, api)
    except (OSError, ValueError, KeyError) as error:
        log(status="failed", error=f"{type(error).__name__}: {error}"[:300])
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
