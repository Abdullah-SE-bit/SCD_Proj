"""Re-run the decisions of a stored run and compare them (OPS-002).

    python -m scd_agentops.replay RUN_ID [--agentops URL] [--verdict URL]

Tool and model calls are not made again: their recorded results are what the run saw. Every recorded decision with a
replayer is computed again from its recorded input and compared with the recorded output, ignoring the run id.
Exit 0: every decision that can be replayed gave the same answer. 1: at least one differs or failed. 2: nothing to
replay.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

Replayer = Callable[[Any], Any]
IGNORED = ("run_id",)


def call(url: str, body: Any = None) -> Any:
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as reply:  # nosec B310
        return json.load(reply)


def verdict_replayer(base: str) -> Replayer:
    return lambda recorded: call(base.rstrip("/") + "/verdict", recorded)


def comparable(answer: Any) -> Any:
    return {k: v for k, v in answer.items() if k not in IGNORED} if isinstance(answer, dict) else answer


def replay(records: list[dict[str, Any]], replayers: dict[str, Replayer]) -> list[dict[str, Any]]:
    """One line per record: recorded (tool and model calls), same, different, failed or not replayable."""
    report = []
    for record in records:
        entry = {"step_id": record["step_id"], "agent": record["agent"], "kind": record["kind"],
                 "tool": record["tool"]}
        if record["kind"] != "decision":
            entry["result"] = "recorded"
        else:
            replayer = replayers.get(record["tool"] or "")
            truncated = isinstance(record["input"], dict) and record["input"].get("truncated") is True
            if replayer is None or truncated or record["error"] is not None:
                entry["result"] = "not replayable"
            else:
                try:
                    again = comparable(replayer(record["input"]))
                except (OSError, ValueError, urllib.error.URLError) as error:
                    entry.update(result="failed", detail=type(error).__name__)
                else:
                    before = comparable(record["output"])
                    entry["result"] = "same" if again == before else "different"
                    if entry["result"] == "different" and isinstance(before, dict) and isinstance(again, dict):
                        entry["detail"] = sorted(k for k in {*before, *again} if before.get(k) != again.get(k))
        report.append(entry)
    return report


def outcome(report: list[dict[str, Any]]) -> int:
    results = [entry["result"] for entry in report]
    if "different" in results or "failed" in results:
        return 1
    return 0 if "same" in results else 2


def main(argv: list[str] | None = None, fetch: Callable[[str], Any] = call,
         replayers: dict[str, Replayer] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m scd_agentops.replay")
    parser.add_argument("run_id")
    parser.add_argument("--agentops", default=os.environ.get("TRACE_URL", "http://agentops:8000"))
    parser.add_argument("--verdict", default=os.environ.get("VERDICT_URL", "http://verdict:8000"))
    options = parser.parse_args(argv)
    try:
        records = fetch(f"{options.agentops.rstrip('/')}/runs/{options.run_id}/trace")
    except (OSError, ValueError) as error:
        print(f"cannot read the trace of {options.run_id}: {type(error).__name__}", file=sys.stderr)
        return 2
    report = replay(records, replayers or {"verdict": verdict_replayer(options.verdict)})
    for entry in report:
        print(json.dumps(entry))
    return outcome(report)


if __name__ == "__main__":
    sys.exit(main())
