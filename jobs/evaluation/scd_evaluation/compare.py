"""Runs the base, fine-tuned and hosted models on the hand-checked rows and compares them (P06.04, FT-009, M10-005).

  answer   asks one model every row of eval.jsonl, one at a time, and appends each reply to <results>/<name>.jsonl.
           Run it again after an interruption: rows already answered are skipped.
  table    reads the replies and writes <results>/comparison.json, then prints the table in Markdown.

A model is asked the exact system and user messages of the row. The reference score is the one a member checked by
hand. Nothing is filled in: a reply that cannot be read counts against the valid-JSON rate and has no score.
"""

import argparse
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

SERVED_MAX_TOKENS, HOSTED_MAX_TOKENS = 600, 2000  # a hosted reasoning model spends most of its limit before answering
MAX_WAIT_SECONDS = 120.0
Row = dict[str, Any]
Send = Callable[[str, Row], tuple[int, Any]]


def post(url: str, body: Row) -> tuple[int, Any]:
    if not url.startswith(("http://", "https://")):
        raise ValueError("the model address starts with http:// or https://")
    request = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as reply:  # nosec B310
            return reply.status, json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.load(error)
        except ValueError:
            return error.code, {}


def item_id(row: Row) -> str:
    return f"{row['idea_id']}:{row['dimension']}"


def request(kind: str, base: str, row: Row) -> tuple[str, Row]:
    asked = row["messages"][:2]
    if kind == "served":
        return base.rstrip("/") + "/v1/chat/completions", {"messages": asked, "max_tokens": SERVED_MAX_TOKENS,
                                                           "temperature": 0}
    run = "compare-" + item_id(row).replace(":", "-")
    return base.rstrip("/") + "/llm", {"messages": asked, "max_tokens": HOSTED_MAX_TOKENS, "temperature": 0,
                                       "json": True, "run_id": run}


def reply_of(kind: str, answer: Any) -> Row:
    """The text, model name, tokens and price of one answer; KeyError or TypeError if it is not one."""
    if kind == "served":
        content, usage, cost = answer["choices"][0]["message"]["content"], answer.get("usage") or {}, 0.0
    else:
        content, usage, cost = answer["content"], answer.get("usage") or {}, float(answer.get("cost_usd") or 0.0)
    if not isinstance(content, str):
        raise TypeError("no text")
    return {"reply": content, "model": str(answer.get("model") or ""), "cost_usd": cost,
            "tokens_in": int(usage.get("prompt_tokens") or 0), "tokens_out": int(usage.get("completion_tokens") or 0)}


def answer(rows: list[Row], kind: str, base: str, out: Path, send: Send = post,
           sleep: Callable[[float], None] = time.sleep, clock: Callable[[], float] = time.monotonic) -> int:
    """The number of rows still unanswered: a model that cannot be reached stops the run, to be continued later."""
    done = {json.loads(line)["item_id"] for line in out.read_text("utf-8").splitlines()} if out.is_file() else set()
    left = [row for row in rows if item_id(row) not in done]
    out.parent.mkdir(parents=True, exist_ok=True)
    for number, row in enumerate(left):
        url, body = request(kind, base, row)
        for attempt in (1, 2, 3):
            started = clock()
            status, answered = send(url, body)
            seconds = clock() - started
            wait = answered.get("retry_after") if isinstance(answered, dict) else None
            if status == 200 or attempt == 3 or wait is None or not 0 <= float(wait) <= MAX_WAIT_SECONDS:
                break
            sleep(float(wait) + 1)
        try:
            if status != 200:
                raise TypeError("refused")
            record = reply_of(kind, answered)
        except (KeyError, IndexError, TypeError, ValueError):
            print(json.dumps({"stopped": item_id(row), "status": status, "answer": str(answered)[:300]}))
            return len(left) - number
        with out.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps({"item_id": item_id(row), **record, "seconds": round(seconds, 2)},
                                    ensure_ascii=False) + "\n")
        print(item_id(row), f"{seconds:.1f}s", flush=True)
    return 0


def judged(row: Row, said: Row) -> Row:
    """What one reply is worth against the hand-checked score, by the scorer's rules (scd_scorer.scoring.read)."""
    supplied = {item["evidence_id"] for item in json.loads(row["messages"][1]["content"])["evidence"]}
    human = json.loads(row["messages"][-1]["content"])["score"]
    result: Row = {"item_id": said["item_id"], "human": human, "json": False, "abstained": False, "usable": False,
                   "score": None, "cited": 0, "real": 0}
    text = said["reply"].strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json")
    try:
        parsed = json.loads(text)
    except ValueError:
        return result
    if not isinstance(parsed, dict):
        return result
    result["json"] = True
    if parsed.get("abstain") is True:
        return result | {"abstained": True, "usable": True}
    cited = parsed.get("evidence_ids")
    cited = cited if isinstance(cited, list) else []
    result |= {"cited": len(cited), "real": sum(isinstance(c, str) and c in supplied for c in cited)}
    score, confidence = number(parsed.get("score")), number(parsed.get("confidence"))
    if score is not None and 0 <= score <= 5:
        result["score"] = score
        result["usable"] = bool(confidence is not None and 0 <= confidence <= 1 and cited
                                and result["real"] == len(cited)
                                and isinstance(parsed.get("reason"), str) and parsed["reason"].strip())
    return result


def number(value: Any) -> float | None:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def share(part: int, whole: int) -> float | None:
    return round(part / whole, 3) if whole else None


def errors(items: list[Row]) -> Row:
    gaps = [abs(item["score"] - item["human"]) for item in items]
    return {"scored": len(gaps), "mean_absolute_error": round(statistics.mean(gaps), 3) if gaps else None,
            "within_1_point": share(sum(gap <= 1 for gap in gaps), len(gaps))}


def compare(rows: list[Row], replies: dict[str, list[Row]]) -> Row:
    by_id = {item_id(row): row for row in rows}
    judgments = {name: [judged(by_id[said["item_id"]], said) for said in said_all if said["item_id"] in by_id]
                 for name, said_all in replies.items()}
    scored = [{j["item_id"] for j in found if j["score"] is not None} for found in judgments.values()]
    common = set.intersection(*scored) if scored else set()
    models = {}
    for name, found in judgments.items():
        said = [s for s in replies[name] if s["item_id"] in by_id]
        seconds = [s["seconds"] for s in said]
        models[name] = {
            "model": said[0]["model"] if said else None, "rows": len(found),
            "valid_json": share(sum(j["json"] for j in found), len(found)),
            "passes_scorer_checks": share(sum(j["usable"] for j in found), len(found)),
            "abstained": sum(j["abstained"] for j in found),
            "real_evidence_ids": share(sum(j["real"] for j in found), sum(j["cited"] for j in found)),
            **errors([j for j in found if j["score"] is not None]),
            "on_rows_all_scored": errors([j for j in found if j["item_id"] in common]),
            "mean_seconds": round(statistics.mean(seconds), 2) if seconds else None,
            "median_seconds": round(statistics.median(seconds), 2) if seconds else None,
            "mean_tokens_in": round(statistics.mean(s["tokens_in"] for s in said)) if said else None,
            "mean_tokens_out": round(statistics.mean(s["tokens_out"] for s in said)) if said else None,
            "cost_usd_per_score": round(statistics.mean(s["cost_usd"] for s in said), 6) if said else None,
        }
    return {"rows": len(rows), "rows_all_scored": len(common), "models": models,
            "judgments": {name: found for name, found in judgments.items()}}


def markdown(report: Row) -> str:
    names = list(report["models"])
    lines = ["| Measure | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for label, key in (("Model", "model"), ("Rows answered", "rows"), ("Valid JSON", "valid_json"),
                       ("Passes the scorer's checks", "passes_scorer_checks"), ("Abstained", "abstained"),
                       ("Real evidence ids", "real_evidence_ids"), ("Rows with a score", "scored"),
                       ("Mean absolute error", "mean_absolute_error"), ("Within 1 point", "within_1_point"),
                       ("Mean seconds", "mean_seconds"), ("Median seconds", "median_seconds"),
                       ("Mean tokens in", "mean_tokens_in"), ("Mean tokens out", "mean_tokens_out"),
                       ("Cost per score (USD)", "cost_usd_per_score")):
        lines.append(f"| {label} | " + " | ".join(str(report["models"][n][key]) for n in names) + " |")
    for label, key in (("MAE on rows all scored", "mean_absolute_error"),
                       ("Within 1 point on rows all scored", "within_1_point")):
        lines.append(f"| {label} ({report['rows_all_scored']}) | "
                     + " | ".join(str(report["models"][n]["on_rows_all_scored"][key]) for n in names) + " |")
    return "\n".join(lines)


def read_jsonl(path: Path) -> list[Row]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def main(argv: Sequence[str] = ()) -> int:
    parser = argparse.ArgumentParser(prog="scd_evaluation.compare", description=__doc__)
    parser.add_argument("command", choices=("answer", "table"))
    parser.add_argument("--rows", type=Path, default=Path("eval/scoring/eval.jsonl"))
    parser.add_argument("--results", type=Path, default=Path("eval/scoring/results"))
    parser.add_argument("--name", help="answer: base, tuned or hosted; names the replies file")
    parser.add_argument("--kind", choices=("served", "hosted"), default="served",
                        help="a llama.cpp server, or the tool layer's /llm")
    parser.add_argument("--url", help="answer: the server's or the tool layer's address")
    args = parser.parse_args(argv)
    rows = read_jsonl(args.rows)
    if args.command == "answer":
        if not (args.name and args.url):
            parser.error("answer needs --name and --url")
        return 1 if answer(rows, args.kind, args.url, args.results / f"{args.name}.jsonl") else 0
    replies = {path.stem: read_jsonl(path) for path in sorted(args.results.glob("*.jsonl"))}
    if not replies:
        parser.error(f"no replies in {args.results}")
    report = compare(rows, replies)
    (args.results / "comparison.json").write_text(json.dumps(report, indent=1) + "\n", "utf-8", newline="\n")
    print(markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
