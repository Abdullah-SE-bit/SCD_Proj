"""M10t dataset job (P06.01). Without a command it says what it can do and exits 0.

    ideas    draft project ideas from knowledge base cards
    draft    label every idea on the six dimensions with the hosted model (resumes where it stopped)
    sheets   split by idea, write train.jsonl and one blank checking sheet per member
    label    ask one member for each blank score of their sheet, one row at a time (--member)
    check    report what the members have filled in and where they disagree
    build    write eval.jsonl from the checked sheets

Run from the repository root with PYTHONPATH=jobs/finetune. See jobs/finetune/README.md.
"""

import argparse
import json
import os
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from scd_finetune import dataset, draft

COMMANDS = ("ideas", "draft", "sheets", "label", "check", "build")


def say(**fields: object) -> None:
    print(json.dumps({"job": "finetune", **fields}))


def parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="scd_finetune.job")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--root", type=Path, default=Path("."), help="repository root")
    parser.add_argument("--kb", default=os.environ.get("KB_URL") or "http://kb:8000")
    parser.add_argument("--tools", default=os.environ.get("TOOLS_URL") or "http://tools:8000")
    parser.add_argument("--ideas", type=int, default=75, help="how many ideas to hold before stopping")
    parser.add_argument("--tokens", type=int, default=250_000, help="the most this job uses of the model in a UTC day")
    parser.add_argument("--model", help="a model M5 allows, instead of its configured one")
    parser.add_argument("--aim", help="ideas: the kind of idea to ask for, to fill a missing score level")
    parser.add_argument("--member", choices=dataset.ANNOTATORS, help="whose sheet label fills: your own")
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    data, scoring_folder = args.root / "jobs/finetune/data", args.root / "eval/scoring"
    if args.command == "label":  # reads the member's sheet only: the drafts stay unseen
        if not args.member:
            say(error=f"say whose sheet: --member {' or --member '.join(dataset.ANNOTATORS)}")
            return 1
        left = dataset.label(scoring_folder / "sheets" / f"{args.member}.csv", input, print, date.today().isoformat())
        say(member=args.member, still_blank=left)
        return 0
    labelled = json.loads((args.root / "eval/verdict/ideas.json").read_text("utf-8"))
    excluded = [item["idea"] for item in labelled["items"]]  # no file, no run (FT-003)

    meter = draft.Meter(data / "usage.jsonl", args.tokens)
    if args.command == "ideas":
        search = draft.searcher(args.kb)
        ask = draft.hosted(args.tools, max_tokens=draft.IDEA_TOKENS, meter=meter, model=args.model)
        path = data / "ideas.jsonl"
        known = dataset.read_jsonl(path)
        while len(known) < args.ideas:
            before = len(known)
            for topic in draft.TOPICS:
                if len(known) >= args.ideas:
                    break
                for row in draft.new_ideas(topic, search(topic), ask, excluded, known, args.aim):
                    draft.append(path, row)
                    known.append(row)
            if len(known) == before:
                break  # the model has nothing new to offer
        say(ideas=len(known))
        return 0 if len(known) >= args.ideas else 1

    drafts = data / "drafts.jsonl"
    if args.command == "draft":
        stale = draft.drifted(args.root)
        if stale:
            say(error="copy these into jobs/finetune/scd_finetune before drafting", differ=stale)
            return 1
        draft.draft_all(dataset.read_jsonl(data / "ideas.jsonl"), draft.searcher(args.kb),
                        draft.hosted(args.tools, meter=meter, model=args.model), drafts)
        rows = dataset.read_jsonl(drafts)
        say(rows=len(rows), tokens_today=meter.used(), **dataset.coverage(rows))
        return 0

    rows = dataset.read_jsonl(drafts)
    split_file = scoring_folder / "split.json"
    recorded = json.loads(split_file.read_text("utf-8"))["eval_ideas"] if split_file.is_file() else None
    if recorded is None and args.command != "sheets":
        say(error="no split yet: run sheets first")
        return 1
    held = set(recorded) if recorded is not None else dataset.split(rows)  # once recorded it never moves
    dataset.check_leakage(rows, held, excluded)
    train = [row for row in rows if row["idea_id"] not in held]
    report = {"train_rows": len(train), "eval_rows": len(rows) - len(train), **dataset.coverage(rows)}

    if args.command == "sheets":
        if report["eval_rows"] < dataset.REQUIRED:
            say(error=f"need {dataset.REQUIRED} evaluation rows; draft more ideas", train_rows=len(train),
                eval_rows=report["eval_rows"])
            return 1
        scoring_folder.mkdir(parents=True, exist_ok=True)
        split_file.write_text(json.dumps({"eval_ideas": sorted(held)}, indent=1) + "\n", "utf-8", newline="\n")
        short = dataset.TRAIN_REQUIRED - len(train)
        if short > 0:  # checking by hand need not wait; a short training file is never written
            say(note=f"{short} more training rows are needed for train.jsonl: draft them, then run sheets again")
        else:
            dataset.write_jsonl(data / "train.jsonl", train)
        dataset.make_sheets(rows, held, scoring_folder)
        status = 0
    else:
        checked, problems = dataset.collect(rows, held, scoring_folder)
        report |= {"checked_rows": len(checked), "agreement": dataset.agreement(scoring_folder)}
        status = 1 if problems or len(checked) < dataset.REQUIRED else 0
        say(checked_rows=len(checked), required=dataset.REQUIRED, problems=problems)
        if args.command == "check":
            if any("disagree" in p for p in problems):
                say(settle=str(dataset.make_resolve_sheet(rows, held, scoring_folder)))
            return status
        if status:
            return status
        dataset.write_jsonl(scoring_folder / "eval.jsonl", checked)

    (scoring_folder / "coverage.json").write_text(json.dumps(report, indent=1) + "\n", "utf-8", newline="\n")
    say(**report)
    return status


def main(argv: Sequence[str] = ()) -> int:
    if not argv:
        say(status="idle", commands=COMMANDS)
        return 0
    try:
        return run(parse(argv))
    except draft.Stopped as why:
        say(stopped=str(why), next="progress is saved; run the same command again")
    except (dataset.Leakage, OSError, ValueError, KeyError) as error:
        say(error=f"{type(error).__name__}: {error}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
