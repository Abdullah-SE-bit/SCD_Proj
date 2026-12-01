"""Human verdict labels (TUN-001, TUN-002): blank sheets, validation, agreement and the resolved set.

    python eval/verdict/labelling.py sheets            write one blank sheet per member (never overwrites)
    python eval/verdict/labelling.py check             report what is filled in and where typing is wrong
    python eval/verdict/labelling.py resolve-sheet     list the items for the members to settle together
    python eval/verdict/labelling.py joint-sheet       members who labelled together: one sheet to add case types
    python eval/verdict/labelling.py build             write labels.jsonl (from joint.csv if it exists)

Labels made together are recorded as one joint label, marked so, with no agreement figure.
Nothing here chooses a verdict. A blank or unknown value is reported, never filled in.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ANNOTATORS = ("Abdullah-SE-bit", "Demidoga")
VERDICTS = ("GO", "PIVOT", "NO-GO", "INSUFFICIENT_EVIDENCE")
CASE_TYPES = ("clear_go", "clear_no_go", "borderline", "thin_evidence")
PROFILE = ("goal", "hours_per_week", "weeks_available", "team_size", "compute", "skills", "interests")
SHEET = ("item_id", "idea", *PROFILE, "your_verdict", "date", "note")
RESOLVE = ("item_id", "idea", *(f"verdict_{name}" for name in ANNOTATORS), "resolved_verdict", "case_type", "note")
JOINT = ("item_id", "idea", *PROFILE, "joint_verdict", "date", "case_type", "note")
PER_TYPE = 6


class Problem(Exception):
    pass


def ideas(folder: Path = HERE) -> list[dict]:
    return json.loads((folder / "ideas.json").read_text(encoding="utf-8"))["items"]


def sheet_path(folder: Path, annotator: str) -> Path:
    return folder / "sheets" / f"{annotator}.csv"


def write_csv(path: Path, columns: tuple, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:  # -sig so spreadsheet programs read it
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> dict[str, dict]:
    if not path.is_file():
        raise Problem(f"missing: {path.name}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["item_id"]: row for row in csv.DictReader(handle)}


def make_sheets(folder: Path = HERE) -> list[Path]:
    made = []
    for annotator in ANNOTATORS:
        path = sheet_path(folder, annotator)
        if path.exists():
            continue  # a member's work is never overwritten
        rows = []
        for item in ideas(folder):
            profile = {key: item["profile"][key] for key in PROFILE}
            profile.update({key: "; ".join(profile[key]) for key in ("skills", "interests")})
            rows.append({"item_id": item["item_id"], "idea": item["idea"], **profile,
                         "your_verdict": "", "date": "", "note": ""})
        write_csv(path, SHEET, rows)
        made.append(path)
    return made


def labels(folder: Path = HERE) -> tuple[dict[str, list[dict]], list[str]]:
    """({item id: labels given}, problems with what was typed)."""
    found: dict[str, list[dict]] = {item["item_id"]: [] for item in ideas(folder)}
    problems = []
    for annotator in ANNOTATORS:
        rows = read_csv(sheet_path(folder, annotator))
        for item_id, given in found.items():
            row = rows.get(item_id, {})
            verdict = (row.get("your_verdict") or "").strip().upper()
            date = (row.get("date") or "").strip()
            if not verdict:
                continue
            if verdict not in VERDICTS:
                problems.append(f"{annotator} {item_id}: '{verdict}' is not one of {', '.join(VERDICTS)}")
            elif not date:
                problems.append(f"{annotator} {item_id}: the date is blank")
            else:
                given.append({"annotator": annotator, "verdict": verdict, "at": date})
    return found, problems


def agreement(found: dict[str, list[dict]]) -> tuple[int, int]:
    """(items both labelled the same, items both labelled)."""
    both = [given for given in found.values() if len(given) == len(ANNOTATORS)]
    return sum(len({label["verdict"] for label in given}) == 1 for given in both), len(both)


def make_resolve_sheet(folder: Path = HERE) -> Path:
    found, problems = labels(folder)
    incomplete = [i for i, given in found.items() if len(given) < len(ANNOTATORS)]
    if problems or incomplete:
        raise Problem(f"label every item first: {len(incomplete)} incomplete, {len(problems)} typing problems")
    path = folder / "sheets" / "resolve.csv"
    if path.exists():
        raise Problem("resolve.csv already exists; it is not overwritten")
    rows = []
    for item in ideas(folder):
        verdicts = {f"verdict_{label['annotator']}": label["verdict"] for label in found[item["item_id"]]}
        rows.append({"item_id": item["item_id"], "idea": item["idea"], **verdicts,
                     "resolved_verdict": "", "case_type": "", "note": ""})
    write_csv(path, RESOLVE, rows)
    return path


def joint_path(folder: Path) -> Path:
    return folder / "sheets" / "joint.csv"


def make_joint_sheet(folder: Path = HERE) -> Path:
    """Copy the one set of verdicts the members made together. Sheets that differ were not made that way."""
    found, problems = labels(folder)
    differ = [i for i, given in found.items()
              if len(given) < len(ANNOTATORS) or len({label["verdict"] for label in given}) > 1]
    if problems or differ:
        raise Problem(f"both sheets must be full and say the same: {len(differ)} items do not, "
                      f"{len(problems)} typing problems")
    path = joint_path(folder)
    if path.exists():
        raise Problem("joint.csv already exists; it is not overwritten")
    typed = read_csv(sheet_path(folder, ANNOTATORS[0]))
    rows = [{**{key: typed[item_id][key] for key in ("item_id", "idea", *PROFILE, "date", "note")},
             "joint_verdict": given[0]["verdict"], "case_type": ""} for item_id, given in found.items()]
    write_csv(path, JOINT, rows)
    return path


def joint_records(folder: Path) -> tuple[list[dict], list[str]]:
    """(complete records, what is missing or mistyped) from the joint sheet."""
    rows = read_csv(joint_path(folder))
    records, problems = [], []
    for item in ideas(folder):
        item_id = item["item_id"]
        row = rows.get(item_id, {})
        verdict = (row.get("joint_verdict") or "").strip().upper()
        case_type = (row.get("case_type") or "").strip().lower()
        date = (row.get("date") or "").strip()
        if verdict not in VERDICTS or case_type not in CASE_TYPES or not date:
            problems.append(f"{item_id}: verdict, date or case type is blank or unknown")
            continue
        label = {"annotator": "+".join(ANNOTATORS), "verdict": verdict, "at": date}
        records.append({**item, "case_type": case_type, "labelling": "joint", "labels": [label],
                        "resolved_verdict": verdict})
    return records, problems


def settled_records(folder: Path) -> tuple[list[dict], list[str]]:
    """(records, problems) from two separate sheets and the sheet that settles them."""
    found, problems = labels(folder)
    settled = read_csv(folder / "sheets" / "resolve.csv")
    records = []
    for item in ideas(folder):
        item_id = item["item_id"]
        row = settled.get(item_id, {})
        verdict = (row.get("resolved_verdict") or "").strip().upper()
        case_type = (row.get("case_type") or "").strip().lower()
        if len(found[item_id]) < len(ANNOTATORS):
            problems.append(f"{item_id}: not labelled by both members")
        if verdict not in VERDICTS or case_type not in CASE_TYPES:
            problems.append(f"{item_id}: resolved verdict or case type is blank or unknown")
        records.append({**item, "case_type": case_type, "labels": found[item_id], "resolved_verdict": verdict})
    return records, problems


def build(folder: Path = HERE) -> list[dict]:
    records, problems = (joint_records if joint_path(folder).is_file() else settled_records)(folder)
    if problems:
        raise Problem("; ".join(problems[:10]) + (f" (and {len(problems) - 10} more)" if len(problems) > 10 else ""))
    (folder / "labels.jsonl").write_bytes("".join(json.dumps(r) + "\n" for r in records).encode())
    return records


def main(argv: list[str], folder: Path = HERE) -> int:
    command = argv[0] if argv else ""
    try:
        if command == "sheets":
            print("written:", ", ".join(p.name for p in make_sheets(folder)) or "nothing (the sheets already exist)")
        elif command == "check" and joint_path(folder).is_file():
            records, problems = joint_records(folder)
            print(f"labelled together (joint.csv): {len(records)} of {len(ideas(folder))} complete; "
                  "no agreement figure")
            print("\n".join(problems) or "no typing problems")
        elif command == "check":
            found, problems = labels(folder)
            for name in ANNOTATORS:
                done = sum(any(label["annotator"] == name for label in given) for given in found.values())
                print(f"{name}: {done} of {len(found)} labelled")
            same, both = agreement(found)
            print(f"agreement: {same} of {both} items labelled by both" if both
                  else "agreement: nothing to compare yet")
            print("\n".join(problems) or "no typing problems")
        elif command == "resolve-sheet":
            print("written:", make_resolve_sheet(folder).name)
        elif command == "joint-sheet":
            print("written:", make_joint_sheet(folder).name)
        elif command == "build":
            records = build(folder)
            counts = Counter(r["case_type"] for r in records)
            print(f"labels.jsonl: {len(records)} items; " + ", ".join(f"{t} {counts[t]}" for t in CASE_TYPES))
            short = [t for t in CASE_TYPES if counts[t] < PER_TYPE]
            if short:
                print(f"note: fewer than {PER_TYPE} items for {', '.join(short)}; add ideas and label them")
        else:
            print(__doc__)
            return 2
    except Problem as error:
        print(f"stopped: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
