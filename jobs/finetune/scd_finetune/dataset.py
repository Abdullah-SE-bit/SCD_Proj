"""The dataset around the drafts: split by idea, leakage and coverage, the hand-check sheets and the checked set.

Nothing here chooses a score. A blank or unreadable cell is reported, never filled in (M10-003, FT-002, FT-003).
"""

import csv
import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from scd_finetune import features, scoring

ANNOTATORS = ("Abdullah-SE-bit", "Demidoga")
TRAIN_REQUIRED, REQUIRED = 300, 60  # M10-002, M10-003; the two sets share no idea (AMB-14)
EVAL_ROWS, SHARED = 66, 10  # a few spare rows for "skip"; rows both members check, to measure agreement
SIMILAR = 0.5  # share of two ideas' words in common that makes them one idea
EVAL_MODEL = "openai/gpt-oss-120b"  # the product's model: only its drafts are held out for people to check
SHEET = ("item_id", "dimension", "idea", "profile", "features", "evidence", "rules", "anchors", "your_score",
         "date", "note")
RESOLVE = ("item_id", "dimension", *(f"score_{name}" for name in ANNOTATORS), "resolved_score", "note")
RUBRICS = {d: json.loads((Path(__file__).with_name("rubrics") / f"{d}.json").read_text("utf-8"))
           for d in scoring.DIMENSIONS}

Row = dict[str, Any]


class Leakage(Exception):
    pass


def read_jsonl(path: Path) -> list[Row]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), "utf-8", newline="\n")


def item_id(row: Row) -> str:
    return f"{row['idea_id']}:{row['dimension']}"


def asked(row: Row) -> dict[str, Any]:
    """What the model was shown for this row."""
    return json.loads(row["messages"][1]["content"])


def similar(one: str, other: str) -> bool:
    a, b = features.words(one.lower()), features.words(other.lower())
    return bool(a and b) and len(a & b) / len(a | b) >= SIMILAR


def check_leakage(rows: list[Row], held: set[str], excluded: list[str]) -> None:
    """Fail loudly if a verdict-labelled idea is in the data, or one idea sits in both splits (FT-003, TUN-002)."""
    texts = {row["idea_id"]: asked(row)["idea"] for row in rows}
    for name, text in texts.items():
        if any(similar(text, labelled) for labelled in excluded):
            raise Leakage(f"{name} repeats an idea of the verdict set")
    for inside in sorted(held & set(texts)):
        for outside in sorted(set(texts) - held):
            if similar(texts[inside], texts[outside]):
                raise Leakage(f"{inside} and {outside} are one idea in both splits")


def hashed(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def split(rows: list[Row]) -> set[str]:
    """The ideas held out for evaluation: whole ideas, in hash order, until there are enough rows to check.

    An idea with any row drafted by another model than EVAL_MODEL stays in training.
    """
    held: set[str] = set()
    count = 0
    others = {row["idea_id"] for row in rows if row["model"] != EVAL_MODEL}
    for name in sorted({row["idea_id"] for row in rows} - others, key=hashed):
        if count >= EVAL_ROWS:
            break
        held.add(name)
        count += sum(row["idea_id"] == name for row in rows)
    return held


def coverage(rows: list[Row]) -> dict[str, Any]:
    """Draft scores per dimension and level 0 to 5, and the combinations with no example (FT-001)."""
    counts = {dimension: [0] * 6 for dimension in scoring.DIMENSIONS}
    for row in rows:
        score = json.loads(row["messages"][2]["content"])["score"]
        counts[row["dimension"]][int(score + 0.5)] += 1
    return {"counts": counts, "missing": [f"{d} {level}" for d, found in counts.items()
                                          for level, number in enumerate(found) if not number]}


# --- hand checking ----------------------------------------------------------------------------------------------------

def safe(text: str) -> str:
    """Spreadsheet programs run a cell that starts like a formula; the text comes from the internet or a model."""
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def write_csv(path: Path, columns: tuple, rows: list[Row]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:  # -sig so spreadsheet programs read it
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> dict[str, Row]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["item_id"]: row for row in csv.DictReader(handle)}


def sheet_row(row: Row) -> Row:
    """What a member needs to score the row, without the draft: they label blind (annotation plan)."""
    shown, rubric = asked(row), RUBRICS[row["dimension"]]
    return {"item_id": item_id(row), "dimension": row["dimension"], "idea": safe(shown["idea"]),
            "profile": json.dumps(row["profile"]), "features": json.dumps(shown["features"]),
            "evidence": "\n".join(f"[{e['evidence_id']}] ({e['source']}) {e['quote']}" for e in shown["evidence"]),
            "rules": rubric.get("rules", ""),
            "anchors": "\n".join(f"{level}: {text}" for level, text in sorted(rubric["anchors"].items())),
            "your_score": "", "date": "", "note": ""}


def make_sheets(rows: list[Row], held: set[str], folder: Path) -> None:
    """One blank sheet per member: the shared rows plus their part of the rest. Existing sheets are kept."""
    ordered = sorted((r for r in rows if r["idea_id"] in held), key=lambda r: hashed(item_id(r)))
    for place, annotator in enumerate(ANNOTATORS):
        path = folder / "sheets" / f"{annotator}.csv"
        if not path.exists():  # a member's work is never overwritten
            mine = ordered[:SHARED] + ordered[SHARED + place::len(ANNOTATORS)]
            write_csv(path, SHEET, [sheet_row(r) for r in sorted(mine, key=item_id)])


def typed(text: str) -> float | str | None:
    """A score in half steps from 0 to 5, "skip", None for blank. ValueError otherwise."""
    text = text.strip().lower()
    if not text:
        return None
    if text == "skip":
        return text
    value = float(text)
    if not 0 <= value <= 5 or value * 2 != int(value * 2):
        raise ValueError(text)
    return value


def label(path: Path, ask: Callable[[str], str], show: Callable[[str], object], today: str) -> int:
    """Shows a member each blank row of their sheet and saves what they type. Returns how many are still blank."""
    sheet = read_csv(path)
    if not sheet:
        raise FileNotFoundError(f"no sheet at {path}: run sheets first")
    blank = [row for row in sheet.values() if not (row.get("your_score") or "").strip()]
    for number, row in enumerate(blank, 1):
        show(f"===== row {number} of {len(blank)} still blank: {row['dimension']} =====")
        for name in ("idea", "profile", "anchors", "rules", "features", "evidence"):
            show(f"--- {name} ---")
            show(row[name])
        while True:
            text = ask("Score 0 to 5 (halves allowed), skip, or q to stop: ").strip().lower()
            if text == "q":
                return len(blank) - number + 1
            try:
                if typed(text) is not None:
                    break
            except ValueError:
                pass
            show("Type a number from 0 to 5 such as 3 or 3.5, or skip.")
        row["your_score"], row["date"] = text, today
        write_csv(path, SHEET, list(sheet.values()))  # after every row: stopping loses nothing
    return 0


def entries(folder: Path) -> tuple[dict[str, dict[str, float | str | None]], list[str]]:
    """item id -> what each assigned member typed, and what is wrong or missing."""
    found: dict[str, dict[str, float | str | None]] = {}
    problems = []
    for annotator in ANNOTATORS:
        sheet = read_csv(folder / "sheets" / f"{annotator}.csv")
        if not sheet:
            problems.append(f"missing sheet: {annotator}.csv")
        blank = 0
        for name, line in sheet.items():
            try:
                value = typed(line.get("your_score") or "")
            except ValueError:
                value = None
                problems.append(f"{annotator}.csv {name}: not a score from 0 to 5 in half steps, or skip: "
                                f"{line['your_score']!r}")
            else:
                blank += value is None
            found.setdefault(name, {})[annotator] = value
        if blank:
            problems.append(f"{annotator}.csv: {blank} rows are blank")
    return found, problems


def collect(rows: list[Row], held: set[str], folder: Path) -> tuple[list[Row], list[str]]:
    """The checked evaluation rows, and everything still open."""
    found, problems = entries(folder)
    settled = read_csv(folder / "resolve.csv")
    checked = []
    for row in sorted((r for r in rows if r["idea_id"] in held), key=item_id):
        name = item_id(row)
        given = found.get(name, {})
        if not given or any(value is None for value in given.values()):
            continue  # already reported as blank or wrong
        values = set(given.values())
        value = next(iter(values))
        if len(values) > 1:
            try:
                value = typed(settled.get(name, {}).get("resolved_score") or "")
            except ValueError:
                value = None
            if value is None:
                problems.append(f"{name}: the members disagree; settle it in resolve.csv")
                continue
        if value == "skip":
            continue
        draft = json.loads(row["messages"][2]["content"])
        label = {"role": "assistant", "content": json.dumps({"score": value})}
        checked.append({**row, "messages": [*row["messages"][:2], label],
                        "checked_by": [a for a in ANNOTATORS if a in given],
                        "draft": {**draft, "model": row["model"]}})
    return checked, problems


def make_resolve_sheet(rows: list[Row], held: set[str], folder: Path) -> Path:
    """The rows the members scored differently, for them to settle together. Settled values are kept."""
    path = folder / "resolve.csv"
    settled = read_csv(path)
    found, _ = entries(folder)
    lines = []
    for row in sorted((r for r in rows if r["idea_id"] in held), key=item_id):
        name = item_id(row)
        given = found.get(name, {})
        if len(set(given.values())) > 1 and None not in given.values():
            old = settled.get(name, {})
            lines.append({"item_id": name, "dimension": row["dimension"],
                          **{f"score_{a}": given[a] for a in ANNOTATORS},
                          "resolved_score": old.get("resolved_score", ""), "note": old.get("note", "")})
    write_csv(path, RESOLVE, lines)
    return path


def agreement(folder: Path) -> dict[str, Any]:
    """How often the two members agreed on the shared rows, before settling."""
    found, _ = entries(folder)
    numbers = [[v for v in given.values() if isinstance(v, float)] for given in found.values()]
    pairs = [(n[0], n[1]) for n in numbers if len(n) == 2]  # two members, so two numbers means a shared row
    if not pairs:
        return {"shared_scored": 0}
    return {"shared_scored": len(pairs), "exact": sum(a == b for a, b in pairs),
            "within_1": sum(abs(a - b) <= 1 for a, b in pairs)}
