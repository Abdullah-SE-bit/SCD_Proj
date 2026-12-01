"""The model comparison (P06.04, FT-009). The replies here are written by hand to exercise each measure."""

import json
from pathlib import Path

from scd_evaluation import compare


def row(n, human=3.0):
    shown = {"evidence": [{"evidence_id": "card_1#c0"}, {"evidence_id": "card_2#c0"}]}
    return {"idea_id": f"i{n}", "dimension": "risk",
            "messages": [{"role": "system", "content": "s"}, {"role": "user", "content": json.dumps(shown)},
                         {"role": "assistant", "content": json.dumps({"score": human})}]}


def good(score=3.0, cited=("card_1#c0",), **more):
    return json.dumps({"score": score, "confidence": 0.5, "evidence_ids": list(cited), "reason": "why", **more})


def said(n, reply, seconds=2.0, cost=0.0):
    return {"item_id": f"i{n}:risk", "reply": reply, "model": "m", "cost_usd": cost, "tokens_in": 10,
            "tokens_out": 4, "seconds": seconds}


def test_a_reply_is_judged_by_the_scorers_rules():
    assert compare.judged(row(1), said(1, "```json\n" + good(4) + "\n```"))["usable"]
    assert compare.judged(row(1), said(1, "Score: 4"))["json"] is False
    assert compare.judged(row(1), said(1, "[4]"))["score"] is None
    invented = compare.judged(row(1), said(1, good(4, ["card_1#c0", "card_9#c0"])))
    assert (invented["cited"], invented["real"], invented["usable"], invented["score"]) == (2, 1, False, 4)
    assert compare.judged(row(1), said(1, good(9)))["score"] is None
    assert compare.judged(row(1), said(1, good(True)))["score"] is None
    abstained = compare.judged(row(1), said(1, json.dumps({"abstain": True})))
    assert abstained["abstained"] and abstained["score"] is None


def test_the_table_measures_each_model_and_the_rows_all_of_them_scored():
    rows = [row(1, 3.0), row(2, 1.0)]
    report = compare.compare(rows, {"base": [said(1, "no"), said(2, good(4))],
                                    "tuned": [said(1, good(3.5), 4.0), said(2, good(2), 6.0)]})
    base, tuned = report["models"]["base"], report["models"]["tuned"]
    assert (base["valid_json"], base["scored"], base["mean_absolute_error"], base["within_1_point"]) == (0.5, 1, 3, 0)
    assert (tuned["mean_absolute_error"], tuned["within_1_point"], tuned["mean_seconds"]) == (0.75, 1.0, 5.0)
    assert report["rows_all_scored"] == 1 and tuned["on_rows_all_scored"]["mean_absolute_error"] == 1
    table = compare.markdown(report)
    assert "| Measure | base | tuned |" in table and "| Mean absolute error | 3.0 | 0.75 |" in table


def test_answering_stops_when_refused_and_continues_later(tmp_path):
    rows, out = [row(1), row(2)], tmp_path / "tuned.jsonl"
    ok = (200, {"model": "m", "choices": [{"message": {"content": good()}}], "usage": {"prompt_tokens": 7}})
    answers = [ok, (500, {})]
    assert compare.answer(rows, "served", "http://server", out, lambda *a: answers.pop(0)) == 1
    seen = []

    def send(url, body):
        seen.append((url, body))
        return ok

    assert compare.answer(rows, "served", "http://server", out, send) == 0 and len(seen) == 1
    assert seen[0][0] == "http://server/v1/chat/completions" and seen[0][1]["messages"] == rows[1]["messages"][:2]
    assert [json.loads(line)["item_id"] for line in out.read_text("utf-8").splitlines()] == ["i1:risk", "i2:risk"]


def test_a_hosted_rate_limit_is_waited_out(tmp_path):
    waits, answers = [], [(502, {"retry_after": "3"}),
                          (200, {"content": good(), "model": "h", "cost_usd": 0.001, "usage": {}})]
    assert compare.answer([row(1)], "hosted", "http://tools", tmp_path / "hosted.jsonl", lambda *a: answers.pop(0),
                          waits.append) == 0
    assert waits == [4.0] and json.loads((tmp_path / "hosted.jsonl").read_text("utf-8"))["cost_usd"] == 0.001


def test_the_committed_comparison_follows_from_the_committed_replies():
    root = Path(__file__).resolve().parents[2] / "eval/scoring"
    rows = compare.read_jsonl(root / "eval.jsonl")
    replies = {path.stem: compare.read_jsonl(path) for path in sorted((root / "results").glob("*.jsonl"))}
    assert {name: len(said) for name, said in replies.items()} == {"base": 65, "hosted": 65, "tuned": 65}
    assert compare.compare(rows, replies) == json.loads((root / "results/comparison.json").read_text("utf-8"))
