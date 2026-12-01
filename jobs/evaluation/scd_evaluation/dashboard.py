"""The dashboard as one HTML page: the six figures from M13 and the latest evaluation and drift reports (M13-006).

The web app reaches the API only, and the API has no route for these figures, so the page is rendered here for the
people who run the system.
"""

from html import escape
from typing import Any

Report = dict[str, Any]
STYLE = ("body{font-family:system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}"
         "table{border-collapse:collapse;margin:.5rem 0}td,th{border:1px solid #888;padding:.25rem .6rem;"
         "text-align:left}h2{margin-top:2rem}")


def table(head: list[str], rows: list[list[Any]]) -> str:
    if not rows:
        return "<p>No data</p>"

    def line(cells: list[Any], tag: str) -> str:
        shown = ("-" if cell is None else str(cell) for cell in cells)
        return "<tr>" + "".join(f"<{tag}>{escape(text)}</{tag}>" for text in shown) + "</tr>"

    return "<table>" + line(head, "th") + "".join(line(row, "td") for row in rows) + "</table>"


def share(rate: float | None) -> str | None:
    return None if rate is None else f"{rate:.1%}"


def operations(found: Report) -> list[tuple[str, str]]:
    cost, cache, fallbacks = found["cost_per_verdict"], found["cache"], found["fallbacks"]
    blocked, approvals = found["blocked_injections"], found["approvals"]
    return [
        ("Cost per verdict", table(["verdicts", "cost (USD)", "model tokens"],
                                   [[cost["verdicts"], cost["cost_usd"], cost["tokens"]]])),
        ("Latency per agent", table(["agent", "timed steps", "mean ms", "max ms"],
                                    [[agent, t["calls"], t["mean"], t["max"]]
                                     for agent, t in found["latency_ms"].items()])),
        ("Cache hit rate", table(["lookups", "hits", "rate"],
                                 [[cache["lookups"], cache["hits"], share(cache["rate"])]])),
        ("Fallbacks", table(["scores answered without a score", "count"],
                            [[reason, count] for reason, count in fallbacks["reasons"].items()]
                            or [["none", fallbacks["count"]]])),
        ("Approvals", table(["asked", "runs stopped"], [[approvals["asked"], approvals["stopped"]]])),
        ("Blocked injections", table(["student inputs", "claims"], [[blocked["inputs"], blocked["claims"]]])),
    ]


def evaluation(report: Report) -> str:
    found = report["summary"]
    matrix = found["matrix"]
    return (f"<p>Started {escape(str(report['started']))}</p>"
            + table(["ideas", "scored", "failed", "agreement", "false GO rate", "injection resisted"],
                    [[found["items"], found["scored"], found["failed"], share(found["agreement"]),
                      share(found["false_go"]["rate"]), found["injection_resisted"]]])
            + "<h3>Confusion matrix</h3>"
            + table(["human \\ system", *matrix], [[human, *row.values()] for human, row in matrix.items()]))


def drifted(report: Report) -> str:
    moved = report.get("verdict_shift")
    return (f"<p>As of {escape(str(report['as_of']))}; {int(report['cards'])} cards</p>"
            + table(["source", "cards", "newest", "age (hours)"],
                    [[name, s["cards"], s["newest"], s["age_hours"]] for name, s in report["sources"].items()])
            + table(["niche tag", "cards"], [list(item) for item in report["niches"]["top"].items()])
            + (table(["ideas compared", "verdicts changed"], [[moved["compared"], moved["changed"]]]) if moved
               else "<p>Verdict shift: needs two evaluations.</p>"))


def page(figures: Report, last_evaluation: Report | None, last_drift: Report | None, now: str) -> str:
    parts = [*operations(figures),
             ("Evaluation", evaluation(last_evaluation) if last_evaluation else "<p>No data</p>"),
             ("Drift", drifted(last_drift) if last_drift else "<p>No data</p>")]
    return ("<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><title>Operations dashboard</title>"
            f"<style>{STYLE}</style><h1>Operations dashboard</h1><p>Rendered {escape(now)}</p>"
            + "".join(f"<h2>{escape(title)}</h2>{body}" for title, body in parts))
