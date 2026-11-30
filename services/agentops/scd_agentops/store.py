"""Trace records kept per run (M13-001, API-012, SCH-006).

With TRACE_DIR set, each run is a JSON-lines file there (a volume on the cluster); without it records stay in memory
and are lost on restart. Every record is also printed as one JSON line (K8S-009) with its metadata only: inputs,
outputs and error text can hold user and fetched content, so they stay in the store and never reach the logs.
Secrets are removed again here, so a sender that forgot cannot store them.
"""

import json
import math
import re
import threading
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from scd_agentops.trace import redact

RUN_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
KINDS = ("tool_call", "llm_call", "decision")
LOGGED = ("run_id", "step_id", "parent_step", "agent", "kind", "tool", "tokens_in", "tokens_out", "cost_usd",
          "latency_ms", "retries", "model", "cache_hit", "ts")
TEXT, OPTIONAL_TEXT = ("run_id", "agent", "ts"), ("tool", "model", "error")
COUNTS, AMOUNTS = ("tokens_in", "tokens_out", "retries"), ("cost_usd", "latency_ms")
FIELDS = ("run_id", "step_id", "parent_step", "agent", "kind", "tool", "input", "output", "tokens_in", "tokens_out",
          "cost_usd", "latency_ms", "retries", "model", "cache_hit", "error", "ts")
MEMORY_RUNS, RUN_RECORDS = 200, 5000


class Invalid(ValueError):
    pass


class Full(RuntimeError):
    pass


def check(record: Any) -> dict[str, Any]:
    """The record with exactly the fields of contracts/schemas/trace-record.schema.json."""
    if not isinstance(record, dict):
        raise Invalid("a record is an object")
    missing = [name for name in FIELDS if name not in record]
    if missing:
        raise Invalid(f"missing fields: {', '.join(missing)}")

    def whole(value: Any) -> bool:
        return type(value) is int and value >= 0

    checks = {name: isinstance(record[name], str) and bool(record[name]) for name in TEXT}
    checks.update({name: record[name] is None or isinstance(record[name], str) for name in OPTIONAL_TEXT})
    checks.update({name: whole(record[name]) for name in (*COUNTS, "step_id")})
    checks.update({name: type(record[name]) in (int, float) and math.isfinite(record[name]) and record[name] >= 0
                   for name in AMOUNTS})
    checks["parent_step"] = record["parent_step"] is None or type(record["parent_step"]) is int
    checks["kind"] = record["kind"] in KINDS
    checks["cache_hit"] = isinstance(record["cache_hit"], bool)
    checks["run_id"] = checks["run_id"] and bool(RUN_ID.fullmatch(record["run_id"]))
    bad = sorted(name for name, fine in checks.items() if not fine)
    if bad:
        raise Invalid(f"invalid fields: {', '.join(bad)}")
    clean = {name: record[name] for name in FIELDS}
    return clean | {"input": redact(clean["input"]), "output": redact(clean["output"])}


class Store:
    def __init__(self, folder: Path | None = None) -> None:
        self.folder = folder
        self.memory: dict[str, list[dict[str, Any]]] = {}
        self.totals: Counter[str] = Counter()
        self.cost = 0.0
        self.lock = threading.Lock()

    def writable(self) -> bool:
        if self.folder is None:
            return True
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            probe = self.folder / ".probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
        except OSError:
            return False
        return True

    def add(self, record: Any) -> dict[str, Any]:
        clean = check(record)
        line = json.dumps(clean, ensure_ascii=False)
        run_id = clean["run_id"]
        with self.lock:
            if self.folder is None:
                if run_id not in self.memory and len(self.memory) >= MEMORY_RUNS:
                    del self.memory[next(iter(self.memory))]  # the oldest run goes first
                records = self.memory.setdefault(run_id, [])
                if len(records) >= RUN_RECORDS:
                    raise Full("this run has too many records")
                records.append(clean)
            else:
                self.folder.mkdir(parents=True, exist_ok=True)
                with (self.folder / f"{run_id}.jsonl").open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(line + "\n")
            self.totals.update({"records": 1, clean["kind"]: 1, "errors": int(clean["error"] is not None),
                                "cache_hits": int(clean["cache_hit"]), "tokens_in": clean["tokens_in"],
                                "tokens_out": clean["tokens_out"]})
            self.cost += clean["cost_usd"]
        summary = {name: clean[name] for name in LOGGED} | {"failed": clean["error"] is not None}
        print(json.dumps({"trace": summary}), flush=True)
        return clean

    def run(self, run_id: str) -> list[dict[str, Any]]:
        """The records of a run in time order; empty when the run is unknown."""
        if not RUN_ID.fullmatch(run_id):
            return []
        if self.folder is None:
            records = list(self.memory.get(run_id, []))
        else:
            path = self.folder / f"{run_id}.jsonl"
            records = []
            if path.is_file():
                for line in path.read_text(encoding="utf-8").splitlines():
                    try:
                        records.append(json.loads(line))
                    except ValueError:  # a line cut off by a crash must not hide the rest of the run
                        continue
        return sorted(records, key=lambda r: r["ts"])

    def runs(self) -> Iterator[list[dict[str, Any]]]:
        """Every stored run. ponytail: reads every file on each call; keep running totals if the volume grows."""
        with self.lock:
            names = list(self.memory) if self.folder is None else sorted(p.stem for p in self.folder.glob("*.jsonl"))
        for name in names:
            yield self.run(name)

    def metrics(self) -> dict[str, Any]:
        """Totals since this process started."""
        with self.lock:
            names = ("records", *KINDS, "errors", "cache_hits", "tokens_in", "tokens_out")
            return {**{name: self.totals[name] for name in names}, "cost_usd": round(self.cost, 6),
                    "storage": "files" if self.folder else "memory"}
