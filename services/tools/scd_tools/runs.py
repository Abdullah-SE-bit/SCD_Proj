"""Hard per-run caps the tool layer enforces whatever the caller does (OPS-003): pages fetched and money spent.

Tokens are capped by the model route's own budget. The orchestrator asks the user below these limits; nothing here
can be approved away.

ponytail: counts are in memory (one replica) for the most recent runs; persist them if M5 is scaled.
"""

import json
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any

DEFAULTS = Path(__file__).with_name("budgets.json")
REMEMBERED = 20_000


class Exhausted(Exception):
    pass


def load(path: Path = DEFAULTS) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


class RunCaps:
    def __init__(self, pages: int, cost_usd: float, size: int = REMEMBERED) -> None:
        self.limits = {"pages": float(pages), "cost_usd": float(cost_usd)}
        self.size = size
        self.used: OrderedDict[str, dict[str, float]] = OrderedDict()
        self.lock = threading.Lock()

    def _of(self, run_id: str) -> dict[str, float]:
        record = self.used.setdefault(run_id, dict.fromkeys(self.limits, 0.0))
        self.used.move_to_end(run_id)
        while len(self.used) > self.size:
            self.used.popitem(last=False)
        return record

    def check(self, run_id: str, kind: str, amount: float) -> None:
        with self.lock:
            if self._of(run_id)[kind] + amount > self.limits[kind] + 1e-9:
                raise Exhausted(f"the run reached its hard limit of {self.limits[kind]:g} {kind}")

    def add(self, run_id: str, kind: str, amount: float) -> float:
        with self.lock:
            record = self._of(run_id)
            record[kind] += amount
            return record[kind]
