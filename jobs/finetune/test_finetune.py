"""M10t dataset pipeline (P06.01). Every idea, card, model answer and "human" score here is invented for the test."""

import csv
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator  # type: ignore[import-untyped]
from scd_finetune import dataset, draft, job, scoring, train

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
SCHEMA = json.loads((ROOT / "contracts/schemas/training-example.schema.json").read_text("utf-8"))
EVIDENCE = [{"evidence_id": f"card_{n}#c0", "card_id": f"card_{n}", "quote": f"Quote {n} about broken links and Linkly",
             "source": "github", "url": f"https://example.org/{n}", "retrieved_at": "2026-11-28T10:00:00+00:00"}
            for n in range(10)]
VERDICT_IDEA = "A command-line tool that finds unused dependencies in Python projects and proposes removals."


def answer(messages, run_id):
    asked = json.loads(messages[1]["content"])
    reply = {"score": 3, "confidence": 0.5, "evidence_ids": [asked["evidence"][0]["evidence_id"]], "reason": "r"}
    return json.dumps(reply | {"effort_hours": 80, "blocker": None, "duplicate_product": "Linkly"}), dataset.EVAL_MODEL


def idea(n, text=None):
    return {"idea_id": f"ft{n:03d}", "idea": text or f"Idea number {n} about subject{n} and topic{n}",
            "topic": "testing", "profile": draft.PROFILES[n % len(draft.PROFILES)], "model": "test-model"}


def drafted(count):
    return [row for n in range(count) for row in draft.draft(idea(n), EVIDENCE, answer)[0]]


# --- the copies that make training prompts the serving prompts ----------------------------------------------------

def services_like_the_copies(root):
    """A repository whose service files are exactly what the job's copies came from."""
    scorer = (HERE / "scd_finetune/scoring.py").read_text("utf-8").replace(
        "from scd_finetune.log import log", "from scd_scorer.base import log")
    files = {"services/scorer/scd_scorer/scoring.py": scorer.encode(),
             "services/validators/scd_validators/features.py": (HERE / "scd_finetune/features.py").read_bytes()}
    for copy in (HERE / "scd_finetune/rubrics").glob("*.json"):
        files[f"rubrics/{copy.name}"] = copy.read_bytes()
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(content)


def test_the_job_names_every_copy_that_no_longer_matches_its_service(tmp_path):
    services_like_the_copies(tmp_path)
    assert draft.drifted(tmp_path) == []
    scorer = tmp_path / "services/scorer/scd_scorer/scoring.py"
    scorer.write_bytes(scorer.read_bytes() + b"# a newer prompt\n")
    (tmp_path / "rubrics/risk.json").unlink()
    assert draft.drifted(tmp_path) == ["services/scorer/scd_scorer/scoring.py", "rubrics/risk.json"]


def test_nothing_is_drafted_with_a_stale_prompt(tmp_path, capsys):
    at = project(tmp_path, 0)
    assert job.main(["draft", *at, "--tools", "http://tools:8000", "--kb", "http://kb:8000"]) == 1
    assert "scoring.py" in capsys.readouterr().out


# --- drafting -----------------------------------------------------------------------------------------------------

def test_a_draft_is_one_training_example_per_dimension():
    rows, abstained = draft.draft(idea(1), EVIDENCE, answer)
    assert [row["dimension"] for row in rows] == list(scoring.DIMENSIONS) and not abstained
    for row in rows:
        Draft202012Validator(SCHEMA).validate(row)
        shown = {e["evidence_id"] for e in json.loads(row["messages"][1]["content"])["evidence"]}
        scoring.read(row["messages"][2]["content"], row["dimension"], shown)  # the serving code accepts the label
    labels = {row["dimension"]: json.loads(row["messages"][2]["content"]) for row in rows}
    assert labels["feasibility"]["effort_hours"] == 80
    assert labels["risk"]["blocker"] is None
    assert labels["differentiation"]["duplicate_product"] == "Linkly"
    assert "effort_hours" not in labels["demand_pain"]


def test_ideas_get_different_amounts_of_evidence():
    shown = {len(json.loads(draft.draft(idea(n), EVIDENCE, answer)[0][0]["messages"][1]["content"])["evidence"])
             for n in range(len(draft.SHOWN))}
    assert shown == set(draft.SHOWN)


def test_an_abstention_is_counted_not_labelled():
    def silent(messages, run_id):
        if '"risk"' in messages[1]["content"]:
            return json.dumps({"abstain": True, "reason": "nothing on risk"}), "test-model"
        return answer(messages, run_id)

    rows, abstained = draft.draft(idea(1), EVIDENCE, silent)
    assert len(rows) == 5 and abstained == ["risk"]


def test_drafting_resumes_and_stops_keeping_what_is_done(tmp_path):
    path = tmp_path / "drafts.jsonl"
    calls = []

    def limited(messages, run_id):
        if len(calls) == 8:
            raise draft.Stopped("daily token budget")
        calls.append(run_id)
        return answer(messages, run_id)

    with pytest.raises(draft.Stopped):
        draft.draft_all([idea(1), idea(2)], lambda _: EVIDENCE, limited, path)
    assert len(dataset.read_jsonl(path)) == 8
    draft.draft_all([idea(1), idea(2)], lambda _: EVIDENCE, answer, path)
    assert len({dataset.item_id(row) for row in dataset.read_jsonl(path)}) == 12
    assert len(dataset.read_jsonl(path)) == 12


def test_the_model_is_asked_again_after_the_wait_it_names():
    replies = [(502, {"error": "the provider answered 429", "retry_after": "4"}),
               (200, {"content": "{}", "model": "m"})]
    waited = []
    ask = draft.hosted("http://tools:8000", lambda url, body, run_id: replies.pop(0), waited.append)
    assert ask([{"role": "user", "content": "x"}], "run") == ("{}", "m")
    assert waited == [4.0]


@pytest.mark.parametrize("reply", [(429, {"error": "daily budget", "budget_exceeded": True}),
                                   (503, {"error": "not configured"}),
                                   (502, {"error": "the provider answered 401"})])
def test_a_refusal_that_waiting_cannot_fix_stops_the_run(reply):
    ask = draft.hosted("http://tools:8000", lambda url, body, run_id: reply, lambda seconds: None)
    with pytest.raises(draft.Stopped):
        ask([{"role": "user", "content": "x"}], "run")


def test_a_prompt_the_provider_rejects_does_not_block_the_run():
    """The same prompt would be rejected on every rerun, so it counts as an unusable answer."""
    ask = draft.hosted("http://tools:8000", lambda url, body, run_id: (502, {"error": "the provider answered 400"}))
    assert ask([{"role": "user", "content": "x"}], "run") == ("", "")
    assert draft.draft(idea(1), EVIDENCE, ask) == ([], list(scoring.DIMENSIONS))


def test_the_answer_length_asked_for_is_sent():
    sent = []

    def send(url, body, run_id):
        sent.append(body["max_tokens"])
        return 200, {"content": "{}", "model": "m"}

    for length in ({}, {"max_tokens": draft.IDEA_TOKENS}):
        draft.hosted("http://tools:8000", send, **length)([{"role": "user", "content": "x"}], "run")
    assert sent == [draft.MAX_TOKENS, draft.IDEA_TOKENS]
    assert 1500 <= draft.MAX_TOKENS <= 2048  # 600 was too few for a reasoning model; 2048 is what M5 accepts


def test_a_long_wait_stops_the_run():
    """A wait of many minutes is the provider's daily quota: stop and resume later."""
    waited = []
    ask = draft.hosted("http://tools:8000", lambda *a: (502, {"error": "the provider answered 429",
                                                               "retry_after": "3600"}), waited.append)
    with pytest.raises(draft.Stopped, match="3600"):
        ask([{"role": "user", "content": "x"}], "run")
    assert waited == []


def test_the_job_stops_at_its_daily_token_cap_even_after_a_restart(tmp_path):
    path = tmp_path / "usage.jsonl"

    def ask(day):
        meter = draft.Meter(path, 1500, lambda: day)
        send = lambda *a: (200, {"content": "{}", "model": "m", "usage": {"total_tokens": 1000}})  # noqa: E731
        return draft.hosted("http://tools:8000", send, meter=meter)

    first = ask("2026-11-29")
    first([{"role": "user", "content": "x"}], "run")
    first([{"role": "user", "content": "x"}], "run")
    for stopped in (first, ask("2026-11-29")):
        with pytest.raises(draft.Stopped, match="1500"):
            stopped([{"role": "user", "content": "x"}], "run")
    ask("2026-11-30")([{"role": "user", "content": "x"}], "run")
    assert [row["tokens"] for row in dataset.read_jsonl(path)] == [1000, 1000, 1000]


def test_an_answer_without_usage_is_counted_in_full(tmp_path):
    meter = draft.Meter(tmp_path / "usage.jsonl", 10_000, lambda: "2026-11-29")
    draft.hosted("http://tools:8000", lambda *a: (200, {"content": "{}", "model": "m"}), meter=meter)(
        [{"role": "user", "content": "x" * 300}], "run")
    assert meter.used() == 100 + draft.MAX_TOKENS


@pytest.mark.parametrize("model", [None, "openai/gpt-oss-20b"])
def test_a_named_model_is_sent_and_recorded_with_its_tokens(tmp_path, model):
    sent = []

    def send(url, body, run_id):
        sent.append(body.get("model"))
        return 200, {"content": "{}", "model": model or "configured", "usage": {"total_tokens": 7}}

    meter = draft.Meter(tmp_path / "usage.jsonl", 100, lambda: "2026-11-29")
    draft.hosted("http://tools:8000", send, meter=meter, model=model)([{"role": "user", "content": "x"}], "run")
    assert sent == [model]
    assert dataset.read_jsonl(meter.path) == [{"day": "2026-11-29", "tokens": 7, "model": model or "configured"}]


def test_the_job_passes_the_model_it_is_given(tmp_path, monkeypatch):
    named = []
    monkeypatch.setattr(draft, "hosted", lambda *a, **options: named.append(options["model"]))
    job.main(["ideas", *project(tmp_path, 0), "--ideas", "0", "--model", "openai/gpt-oss-20b"])
    assert named == ["openai/gpt-oss-20b"]


# --- ideas --------------------------------------------------------------------------------------------------------

def test_new_ideas_leave_out_labelled_and_repeated_ones():
    def model(messages, run_id):
        assert "Quote 1" in messages[1]["content"]
        return json.dumps({"ideas": [VERDICT_IDEA, "A flashcard maker for anatomy lectures",
                                     "A flashcard maker for anatomy lectures!", "", 7]}), "test-model"

    known = [idea(1)]
    found = draft.new_ideas("education", EVIDENCE, model, [VERDICT_IDEA], known)
    assert [row["idea"] for row in found] == ["A flashcard maker for anatomy lectures"]
    assert found[0]["idea_id"] == "ft002" and found[0]["profile"] in draft.PROFILES


def test_an_idea_that_states_its_own_verdict_is_left_out():
    """Seen on the cluster: such wording would hand the scorer the answer."""
    offered = ["A niche app that schedules Tai Chi sessions for students",
               "A wearable that tracks stress in dorms, potentially violating privacy",
               "A privacy-focused tool that finds secrets in code repositories"]
    found = draft.new_ideas("health", EVIDENCE, lambda m, r: (json.dumps({"ideas": offered}), "m"), [], [])
    assert [row["idea"] for row in found] == offered[2:]


def test_an_unreadable_idea_reply_gives_no_ideas():
    assert draft.new_ideas("education", EVIDENCE, lambda m, r: ("not json", "m"), [], []) == []


@pytest.mark.parametrize("aim", [None, "Write only ideas that cannot work without breaking a law."])
def test_an_aim_is_added_to_the_prompt_and_recorded_on_the_idea(aim):
    asked = []

    def model(messages, run_id):
        asked.append(messages[0]["content"])
        return json.dumps({"ideas": ["A flashcard maker for anatomy lectures"]}), "m"

    found = draft.new_ideas("education", EVIDENCE, model, [], [], aim)
    assert asked == [draft.IDEA_PROMPT + (f" This time: {aim}" if aim else "")]
    assert found[0].get("aim") == aim


def test_the_job_passes_the_aim_to_new_ideas(tmp_path, monkeypatch):
    aims = []
    monkeypatch.setattr(draft, "searcher", lambda base: lambda query: EVIDENCE)
    monkeypatch.setattr(draft, "new_ideas", lambda *a: aims.append(a[-1]) or [])
    job.main(["ideas", *project(tmp_path, 0), "--ideas", "1", "--aim", "Copy an existing product."])
    assert aims and set(aims) == {"Copy an existing product."}


# --- split, leakage, coverage ---------------------------------------------------------------------------------------

def test_the_split_is_by_idea_and_stays_once_recorded():
    rows = drafted(30)
    held = dataset.split(rows)
    inside = [row for row in rows if row["idea_id"] in held]
    assert dataset.EVAL_ROWS <= len(inside) < dataset.EVAL_ROWS + len(scoring.DIMENSIONS)
    assert held == dataset.split(list(reversed(rows)))


def test_only_ideas_labelled_wholly_by_the_evaluation_model_are_held_out():
    """The rows people check come from the model the product uses; other models only add training rows."""
    rows = drafted(40)
    for row in rows:
        if row["idea_id"] < "ft020":
            row["model"] = "openai/gpt-oss-20b"
    rows[-1]["model"] = "openai/gpt-oss-20b"  # one row is enough to keep its whole idea in training
    held = dataset.split(rows)
    assert held and all("ft020" <= name < "ft039" for name in held)


def test_leakage_fails_loudly():
    rows = drafted(2)
    dataset.check_leakage(rows, {"ft000"}, [VERDICT_IDEA])
    leaked = draft.draft(idea(9, VERDICT_IDEA), EVIDENCE, answer)[0]
    with pytest.raises(dataset.Leakage, match="verdict"):
        dataset.check_leakage(rows + leaked, {"ft000"}, [VERDICT_IDEA])
    twin = draft.draft(idea(5, json.loads(rows[0]["messages"][1]["content"])["idea"]), EVIDENCE, answer)[0]
    with pytest.raises(dataset.Leakage, match="both"):
        dataset.check_leakage(rows + twin, {"ft000"}, [VERDICT_IDEA])


def test_coverage_counts_each_dimension_and_level():
    table = dataset.coverage(drafted(2))
    assert table["counts"]["risk"] == [0, 0, 0, 2, 0, 0]
    assert "risk 0" in table["missing"] and "risk 3" not in table["missing"]


# --- hand checking ----------------------------------------------------------------------------------------------------

def sheets(tmp_path, rows):
    held = dataset.split(rows)
    dataset.make_sheets(rows, held, tmp_path)
    return held


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def fill(path, score):
    done = [row | {"your_score": score(row), "date": "2026-11-29"} for row in read(path)]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=dataset.SHEET)
        writer.writeheader()
        writer.writerows(done)


def test_sheets_are_blank_blind_and_share_ten_rows(tmp_path):
    rows = drafted(30)
    held = sheets(tmp_path, rows)
    first, second = (read(tmp_path / "sheets" / f"{name}.csv") for name in dataset.ANNOTATORS)
    ids = [{row["item_id"] for row in sheet} for sheet in (first, second)]
    assert len(ids[0] & ids[1]) == dataset.SHARED
    assert ids[0] | ids[1] == {dataset.item_id(row) for row in rows if row["idea_id"] in held}
    assert min(len(i) for i in ids) >= 30
    assert all(not row["your_score"] for row in first)
    assert dataset.EVAL_MODEL not in json.dumps(first) and '"score"' not in json.dumps(first)
    assert "card_0#c0" in first[0]["evidence"] and "5:" in first[0]["anchors"]


def test_a_filled_sheet_is_never_overwritten(tmp_path):
    rows = drafted(30)
    sheets(tmp_path, rows)
    path = tmp_path / "sheets" / f"{dataset.ANNOTATORS[0]}.csv"
    fill(path, lambda row: "2")
    sheets(tmp_path, rows)
    assert read(path)[0]["your_score"] == "2"


def test_nothing_counts_until_a_person_typed_it(tmp_path):
    rows = drafted(30)
    held = sheets(tmp_path, rows)
    checked, problems = dataset.collect(rows, held, tmp_path)
    assert checked == [] and problems


def test_checked_rows_carry_who_checked_them(tmp_path):
    rows = drafted(30)
    held = sheets(tmp_path, rows)
    for name in dataset.ANNOTATORS:
        fill(tmp_path / "sheets" / f"{name}.csv", lambda row: "4")
    checked, problems = dataset.collect(rows, held, tmp_path)
    assert not problems and len(checked) >= dataset.REQUIRED
    assert sum(len(row["checked_by"]) == 2 for row in checked) == dataset.SHARED
    Draft202012Validator(SCHEMA).validate(checked[0])
    assert json.loads(checked[0]["messages"][2]["content"]) == {"score": 4.0}
    assert checked[0]["draft"]["score"] == 3


def test_a_disagreement_waits_for_the_two_members(tmp_path):
    rows = drafted(30)
    held = sheets(tmp_path, rows)
    for score, name in zip(("4", "2"), dataset.ANNOTATORS, strict=True):
        fill(tmp_path / "sheets" / f"{name}.csv", lambda row, value=score: value)
    checked, problems = dataset.collect(rows, held, tmp_path)
    assert len([p for p in problems if "disagree" in p]) == dataset.SHARED
    assert all(len(row["checked_by"]) == 1 for row in checked)
    settle = dataset.make_resolve_sheet(rows, held, tmp_path)
    lines = [line | {"resolved_score": "3"} for line in read(settle)]
    with settle.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=dataset.RESOLVE)
        writer.writeheader()
        writer.writerows(lines)
    checked, problems = dataset.collect(rows, held, tmp_path)
    assert not problems
    assert [row["checked_by"] for row in checked if len(row["checked_by"]) == 2][0] == list(dataset.ANNOTATORS)


@pytest.mark.parametrize("typed", ["6", "-1", "three", "2.3"])
def test_a_typing_mistake_is_reported(tmp_path, typed):
    rows = drafted(30)
    held = sheets(tmp_path, rows)
    fill(tmp_path / "sheets" / f"{dataset.ANNOTATORS[0]}.csv", lambda row: typed)
    checked, problems = dataset.collect(rows, held, tmp_path)
    assert checked == [] and any(typed in p for p in problems)


def test_skip_leaves_a_row_out(tmp_path):
    rows = drafted(30)
    held = sheets(tmp_path, rows)
    for name in dataset.ANNOTATORS:
        fill(tmp_path / "sheets" / f"{name}.csv", lambda row: "skip")
    assert dataset.collect(rows, held, tmp_path) == ([], [])


def test_labelling_shows_blank_rows_and_saves_only_what_the_member_types(tmp_path):
    sheets(tmp_path, drafted(30))
    path = tmp_path / "sheets" / f"{dataset.ANNOTATORS[0]}.csv"
    total, typed, shown = len(read(path)), iter(["seven", "", " 3.5 ", "SKIP", "q"]), []
    left = dataset.label(path, ask=lambda prompt: next(typed), show=shown.append, today="2026-12-01")
    first, second, third = read(path)[:3]
    assert (first["your_score"], first["date"], second["your_score"]) == ("3.5", "2026-12-01", "skip")
    assert third["your_score"] == "" and third["date"] == "" and left == total - 2
    text = " ".join(shown)
    assert first["idea"] in text and "card_0#c0" in text and dataset.EVAL_MODEL not in text

    asked = []
    dataset.label(path, ask=lambda prompt: asked.append(prompt) or "q", show=shown.append, today="2026-12-02")
    assert len(asked) == 1 and read(path)[0] == first  # resumes at the first blank row, keeps the others


def test_the_job_labels_the_sheet_of_the_member_named(tmp_path, monkeypatch, capsys):
    at = project(tmp_path, 62)
    assert job.main(["sheets", *at]) == 0
    answers = iter(["2", "q"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    assert job.main(["label", "--member", dataset.ANNOTATORS[1], *at]) == 0
    mine, other = (read(tmp_path / "eval/scoring/sheets" / f"{n}.csv") for n in reversed(dataset.ANNOTATORS))
    assert mine[0]["your_score"] == "2" and not any(row["your_score"] for row in other)
    assert job.main(["label", *at]) == 1 and "--member" in capsys.readouterr().out


# --- the job ------------------------------------------------------------------------------------------------------

def project(tmp_path, count):
    (tmp_path / "eval/verdict").mkdir(parents=True)
    (tmp_path / "eval/verdict/ideas.json").write_text(json.dumps({"items": [{"idea": VERDICT_IDEA}]}), "utf-8")
    dataset.write_jsonl(tmp_path / "jobs/finetune/data/drafts.jsonl", drafted(count))
    return ["--root", str(tmp_path)]


def test_the_job_splits_then_refuses_to_build_without_enough_checks(tmp_path, capsys):
    at = project(tmp_path, 62)
    assert job.main(["sheets", *at]) == 0
    train = dataset.read_jsonl(tmp_path / "jobs/finetune/data/train.jsonl")
    held = set(json.loads((tmp_path / "eval/scoring/split.json").read_text("utf-8"))["eval_ideas"])
    assert len(train) >= 300 and not held & {row["idea_id"] for row in train}
    assert job.main(["build", *at]) == 1
    assert not (tmp_path / "eval/scoring/eval.jsonl").exists()
    for name in dataset.ANNOTATORS:
        fill(tmp_path / "eval/scoring/sheets" / f"{name}.csv", lambda row: "3")
    assert job.main(["build", *at]) == 0
    assert len(dataset.read_jsonl(tmp_path / "eval/scoring/eval.jsonl")) >= dataset.REQUIRED
    assert json.loads((tmp_path / "eval/scoring/coverage.json").read_text("utf-8"))["train_rows"] == len(train)


def test_checking_can_start_before_the_training_rows_are_all_drafted(tmp_path, capsys):
    at = project(tmp_path, 20)
    train = tmp_path / "jobs/finetune/data/train.jsonl"
    assert job.main(["sheets", *at]) == 0
    assert "246 more training rows" in capsys.readouterr().out and not train.exists()  # no short training file
    split = (tmp_path / "eval/scoring/split.json").read_text("utf-8")
    sheet = tmp_path / "eval/scoring/sheets" / f"{dataset.ANNOTATORS[0]}.csv"
    fill(sheet, lambda row: "3")
    filled = sheet.read_bytes()

    dataset.write_jsonl(tmp_path / "jobs/finetune/data/drafts.jsonl", drafted(62))
    assert job.main(["sheets", *at]) == 0
    assert len(dataset.read_jsonl(train)) >= 300
    assert (tmp_path / "eval/scoring/split.json").read_text("utf-8") == split and sheet.read_bytes() == filled


def test_too_few_evaluation_rows_are_refused(tmp_path, capsys):
    at = project(tmp_path, 5)
    assert job.main(["sheets", *at]) == 1
    assert "60 evaluation rows" in capsys.readouterr().out
    assert not (tmp_path / "eval/scoring/split.json").exists()


# --- training (P06.02) --------------------------------------------------------------------------------------------

def answered(number, dimension="risk"):
    return {"idea_id": f"ft{number:03d}", "dimension": dimension, "messages": [
        {"role": "system", "content": "rules"},
        {"role": "user", "content": json.dumps({"idea": f"idea{number} word{number} thing{number}"})},
        {"role": "assistant", "content": "{}"}]}


def test_the_validation_rows_are_whole_ideas_and_the_same_every_run():
    rows = [answered(n, d) for n in range(1, 21) for d in ("risk", "learning")]
    kept, validation = train.validation_split(rows, 0.1)
    assert len(validation) == 4 and len(kept) == 36
    assert not {row["idea_id"] for row in kept} & {row["idea_id"] for row in validation}
    assert train.validation_split(rows[::-1], 0.1)[1] == validation[::-1]


def test_the_loss_counts_the_answer_only():
    row = answered(1)
    assert train.pairs([row]) == [{"prompt": row["messages"][:2], "completion": row["messages"][2:]}]


def training_files(tmp_path, rows, held):
    project(tmp_path, 0)
    dataset.write_jsonl(tmp_path / "jobs/finetune/data/train.jsonl", rows)
    dataset.write_jsonl(tmp_path / "jobs/finetune/data/drafts.jsonl", rows)
    (tmp_path / "eval/scoring").mkdir(parents=True, exist_ok=True)
    (tmp_path / "eval/scoring/split.json").write_text(json.dumps({"eval_ideas": held}), "utf-8")
    return tmp_path


def test_training_takes_a_full_clean_training_file(tmp_path):
    rows = [answered(n) for n in range(1, dataset.TRAIN_REQUIRED + 1)]
    assert train.training_rows(training_files(tmp_path, rows, ["ft999"])) == rows


@pytest.mark.parametrize("count, held, error", [(dataset.TRAIN_REQUIRED - 1, [], ValueError),
                                                (dataset.TRAIN_REQUIRED, ["ft001"], dataset.Leakage)])
def test_training_refuses_a_short_file_or_a_held_out_idea(tmp_path, count, held, error):
    root = training_files(tmp_path, [answered(n) for n in range(1, count + 1)], held)
    with pytest.raises(error):
        train.training_rows(root)


def test_without_a_gpu_or_libraries_a_short_file_stops_the_run_with_a_reason(tmp_path, capsys):
    root = training_files(tmp_path, [answered(1)], [])
    assert train.main(["--root", str(root), "--out", str(tmp_path / "out")]) == 1
    assert "300 are needed" in capsys.readouterr().out


@pytest.mark.parametrize("host", ["colab", "kaggle"])
def test_the_notebook_runs_the_training_module_and_the_pinned_libraries(host):
    notebook = json.loads((ROOT / f"jobs/finetune/{host}/train.ipynb").read_text("utf-8"))
    code = "".join("".join(cell["source"]) for cell in notebook["cells"] if cell["cell_type"] == "code")
    assert "python -m scd_finetune.train" in code
    assert "jobs/finetune/requirements-train.txt" in code
    pinned = (ROOT / "jobs/finetune/requirements-train.txt").read_text("utf-8").split("\n")
    assert all("==" in line for line in pinned if line and not line.startswith("#"))
