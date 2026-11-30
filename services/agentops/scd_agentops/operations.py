"""The six figures of the dashboard, computed from stored traces (OPS-008, M13-006).

Each figure counts only what the services record. A record whose output was cut off or has another shape is skipped
for that figure.

ponytail: sentences the guard removes from collected evidence are only logged, so they are not in blocked_injections.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable
from typing import Any

INJECTION = "instructions aimed at the model"
# the scorer's own reasons; any other reason was written by a model and may repeat what a student typed
FIXED_REASONS = ("no evidence was retrieved", "the model gave no valid answer in 2 attempts")
Record = dict[str, Any]


def output(record: Record) -> dict[str, Any]:
    value = record.get("output")
    return value if isinstance(value, dict) else {}


def fallback(record: Record) -> str:
    if record["error"]:
        return str(record["error"])[:200]
    reason = output(record).get("reason")
    return reason if reason in FIXED_REASONS else "the model abstained on the evidence"


def figures(runs: Iterable[list[Record]]) -> dict[str, Any]:
    verdicts, cost, tokens = 0, 0.0, 0
    latency: dict[str, list[float]] = defaultdict(list)
    lookups = hits = asked = stopped = inputs = claims = 0
    fallbacks: Counter[str] = Counter()
    for records in runs:
        if any(r["kind"] == "decision" and r["tool"] == "verdict" for r in records):
            verdicts += 1
            cost += sum(r["cost_usd"] for r in records)
            tokens += sum(r["tokens_in"] + r["tokens_out"] for r in records)
        for record in records:
            step, answer = (record["agent"], record["tool"]), output(record)
            if record["latency_ms"] > 0:
                latency[record["agent"]].append(record["latency_ms"])
            if step == ("tools", "fetch"):
                lookups, hits = lookups + 1, hits + bool(record["cache_hit"])
            elif step == ("profile", "verdict_cache"):
                lookups, hits = lookups + 1, hits + (answer.get("hit") is True)
            elif step == ("scorer", "score") and (answer.get("abstain") is True or record["error"]):
                fallbacks[fallback(record)] += 1
            elif step == ("orchestrator", "transition"):
                asked += answer.get("to") == "await_approval"
                before = record.get("input")
                stopped += (answer.get("to") == "stopped" and isinstance(before, dict)
                            and before.get("from") == "await_approval")
            elif step == ("critic", "input_rail"):
                inputs += any(INJECTION in str(reason) for reason in answer.get("blocked") or [])
            elif step == ("critic", "check"):
                claims += sum(INJECTION in str(r.get("reason")) for r in answer.get("results") or []
                              if isinstance(r, dict))
    return {
        "cost_per_verdict": {"verdicts": verdicts, "cost_usd": round(cost / verdicts, 6) if verdicts else None,
                             "tokens": round(tokens / verdicts) if verdicts else None},
        "latency_ms": {agent: {"calls": len(times), "mean": round(sum(times) / len(times), 1), "max": max(times)}
                       for agent, times in sorted(latency.items())},
        "cache": {"lookups": lookups, "hits": hits, "rate": round(hits / lookups, 3) if lookups else None},
        "fallbacks": {"count": sum(fallbacks.values()), "reasons": dict(fallbacks.most_common(10))},
        "approvals": {"asked": asked, "stopped": stopped},
        "blocked_injections": {"inputs": inputs, "claims": claims},
    }
