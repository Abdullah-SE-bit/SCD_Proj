"""Registered prompt and rubric versions never change silently (M13-003, OPS-004)."""

import json
import shutil
from pathlib import Path

import pytest
from scd_agentops import app, registry

ROOT = Path(__file__).resolve().parents[2]


def test_every_file_is_registered_exactly_as_it_is():
    """Fails when a rubric or prompt was added or edited without registering a new version."""
    shared = registry.load(ROOT / "config" / "registry.json")["entries"]
    by_version = {(e["kind"], e["name"], e["version"]): e["sha256"] for e in shared}
    for entry in registry.current(ROOT):
        assert by_version.get((entry["kind"], entry["name"], entry["version"])) == entry["sha256"], entry["file"]
    assert registry.load()["entries"] == shared
    assert {e["name"] for e in shared if e["kind"] == "rubric"} == {
        "demand_pain", "competition", "differentiation", "feasibility", "risk", "learning"}


def test_the_service_answers_with_the_registry():
    status, body = app.service.handle("GET", "/registry")
    assert status == 200 and body == registry.load()


@pytest.fixture
def repo(tmp_path):
    shutil.copytree(ROOT / "rubrics", tmp_path / "rubrics")
    (tmp_path / "config" / "prompts").mkdir(parents=True)
    (tmp_path / "services" / "agentops" / "scd_agentops").mkdir(parents=True)
    assert registry.main([str(tmp_path)]) == 0
    return tmp_path


def test_editing_a_registered_version_is_refused(repo, capsys):
    path = repo / "rubrics" / "risk.json"
    rubric = json.loads(path.read_text("utf-8"))
    rubric["note"] = "edited"
    path.write_text(json.dumps(rubric), encoding="utf-8")
    assert registry.main([str(repo)]) == 1 and "new version" in capsys.readouterr().err


def test_a_new_version_is_added_and_the_old_one_stays(repo):
    path = repo / "rubrics" / "risk.json"
    rubric = json.loads(path.read_text("utf-8"))
    rubric["version"] = int(rubric["version"]) + 1
    path.write_text(json.dumps(rubric), encoding="utf-8")
    prompt = repo / "config" / "prompts" / "scorer.v1.txt"
    prompt.write_text("Score with evidence.\n", encoding="utf-8")
    assert registry.main([str(repo)]) == 0
    entries = registry.load(repo / "config" / "registry.json")["entries"]
    assert len([e for e in entries if e["name"] == "risk"]) == 2
    assert any(e["kind"] == "prompt" and e["version"] == 1 for e in entries)


def test_line_endings_do_not_count_as_a_change(repo):
    path = repo / "rubrics" / "risk.json"
    path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    assert registry.main([str(repo)]) == 0


def test_a_badly_named_prompt_is_refused(repo):
    (repo / "config" / "prompts" / "scorer.txt").write_text("x", encoding="utf-8")
    assert registry.main([str(repo)]) == 1
