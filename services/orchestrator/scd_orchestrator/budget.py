"""What one run may spend, and the question asked before it spends more (M13-002, OPS-003, M03-003, USR-004).

Four caps: tokens, pages, steps and cost. Work states what it needs first. Within the caps it goes ahead; over them
the run pauses with the stated amount and waits: approving raises the caps to exactly that amount, declining keeps
them. Nothing is raised above the hard caps.
"""

import json
import math
from pathlib import Path
from typing import Any

KINDS = ("tokens", "pages", "steps", "cost_usd")
DEFAULTS = Path(__file__).with_name("budgets.json")


class OverBudget(Exception):
    def __init__(self, question: dict[str, Any]) -> None:
        super().__init__(question["message"])
        self.question = question


def amounts(values: dict[str, float]) -> dict[str, float]:
    if set(values) - set(KINDS):
        raise ValueError(f"unknown budget kind: {', '.join(sorted(set(values) - set(KINDS)))}")
    for kind, value in values.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise ValueError(f"{kind} must be zero or more")
    return {kind: values.get(kind, 0) for kind in KINDS}


class Budget:
    def __init__(self, caps: dict[str, float], hard: dict[str, float]) -> None:
        self.caps = amounts(caps)
        self.hard = amounts(hard)
        self.used = dict.fromkeys(KINDS, 0.0)
        self.pending: dict[str, Any] | None = None

    @classmethod
    def for_flow(cls, flow: str, path: Path = DEFAULTS) -> "Budget":
        config = json.loads(path.read_text(encoding="utf-8"))
        return cls(config["run"][flow], config["hard"])

    def over(self, need: dict[str, float]) -> dict[str, float]:
        """For each cap the need would break: the total it would reach."""
        wanted = amounts(need)
        totals = {k: round(self.used[k] + wanted[k], 6) for k in KINDS}
        return {k: totals[k] for k in KINDS if wanted[k] and totals[k] > self.caps[k]}

    def require(self, need: dict[str, float], reason: str) -> None:
        """Go ahead, or pause the run with the question to ask the user."""
        if self.pending:
            raise OverBudget(self.pending)
        broken = self.over(need)
        if not broken:
            return
        possible = all(total <= self.hard[k] for k, total in broken.items())
        stated = ", ".join(f"{total:g} {k} (limit {self.caps[k]:g})" for k, total in broken.items())
        question = {"reason": reason, "would_reach": broken, "can_approve": possible,
                    "message": f"{reason} needs {stated}"
                               + ("" if possible else "; above the hard limit, it cannot be approved")}
        self.pending = question
        raise OverBudget(question)

    def spend(self, need: dict[str, float]) -> None:
        """Count what was really used. Real use is counted even when it went over, so later work sees it."""
        for kind, value in amounts(need).items():
            self.used[kind] = round(self.used[kind] + value, 6)

    def answer(self, approved: bool) -> None:
        if not self.pending:
            raise ValueError("nothing is waiting for an answer")
        if approved:
            if not self.pending["can_approve"]:
                raise ValueError("this is above the hard limit and cannot be approved")
            for kind, total in self.pending["would_reach"].items():
                self.caps[kind] = total
        self.pending = None

    def state(self) -> dict[str, Any]:
        return {"caps": dict(self.caps), "used": dict(self.used), "pending": self.pending}
