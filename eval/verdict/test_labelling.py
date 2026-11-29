"""The labelling tool never invents a label and builds only complete records. Values here are test values."""

import csv
import json
import shutil
from pathlib import Path

import labelling
import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

HERE = Path(__file__).parent
CONTRACTS = HERE.parents[1] / "contracts" / "schemas"


@pytest.fixture
def folder(tmp_path):
    shutil.copy(HERE / "ideas.json", tmp_path / "ideas.json")
    labelling.make_sheets(tmp_path)
    return tmp_path


def fill(path, **values):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row.update(values)
    labelling.write_csv(path, tuple(rows[0]), rows)


def test_the_set_has_24_ideas_with_valid_profiles_and_no_expected_verdicts():
    items = labelling.ideas()
    schema = Draft202012Validator(json.loads((CONTRACTS / "student-profile.schema.json").read_text("utf-8")))
    assert len(items) == 24 and len({i["item_id"] for i in items}) == 24
    for item in items:
        assert set(item) == {"item_id", "idea", "profile"}
        schema.validate(item["profile"])


def test_new_sheets_are_blank_and_never_overwritten(folder):
    found, problems = labelling.labels(folder)
    assert not problems and all(given == [] for given in found.values())
    sheet = labelling.sheet_path(folder, labelling.ANNOTATORS[0])
    fill(sheet, your_verdict="GO", date="2000-01-01")
    assert labelling.make_sheets(folder) == []
    assert len(labelling.labels(folder)[0]["v001"]) == 1


def test_unknown_values_and_missing_dates_are_reported_not_fixed(folder):
    first, second = (labelling.sheet_path(folder, name) for name in labelling.ANNOTATORS)
    fill(first, your_verdict="MAYBE", date="2000-01-01")
    fill(second, your_verdict="GO")
    found, problems = labelling.labels(folder)
    assert len(problems) == 48 and all(given == [] for given in found.values())


def test_building_stops_until_both_have_labelled_and_settled(folder):
    first, second = (labelling.sheet_path(folder, name) for name in labelling.ANNOTATORS)
    fill(first, your_verdict="go", date="2000-01-01")
    with pytest.raises(labelling.Problem):
        labelling.make_resolve_sheet(folder)
    fill(second, your_verdict="PIVOT", date="2000-01-02")
    assert labelling.agreement(labelling.labels(folder)[0]) == (0, 24)
    resolve = labelling.make_resolve_sheet(folder)
    with pytest.raises(labelling.Problem):
        labelling.build(folder)
    assert not (folder / "labels.jsonl").exists()
    fill(resolve, resolved_verdict="PIVOT", case_type="borderline")
    records = labelling.build(folder)
    schemas = {p.name: json.loads(p.read_text("utf-8")) for p in CONTRACTS.glob("*.json")}
    registry = Registry().with_resources((n, Resource.from_contents(s)) for n, s in schemas.items())
    validator = Draft202012Validator(schemas["verdict-label.schema.json"], registry=registry)
    for record in records:
        validator.validate(record)
