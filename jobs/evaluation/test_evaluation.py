"""The evaluation harness and the drift report (M13-004, M13-005, OPS-005..007). No service and no model is called."""

import datetime
import json

import pytest
from scd_evaluation import dashboard, drift, harness, job

PROFILE = {"user_id": "label_001", "skills": ["python"], "hours_per_week": 10, "weeks_available": 12, "team_size": 2,
           "compute": "laptop", "goal": "portfolio", "interests": ["education"]}


def label(item, human):
    return {"item_id": item, "idea": f"idea {item}", "profile": PROFILE, "resolved_verdict": human}


def view(verdict="GO", state="done", cited=("e1",), used=100, cap=200):
    card = {"verdict": {"verdict": verdict, "score": 3.5, "scores": [
        {"dimension": "risk", "score": 3, "evidence_ids": list(cited)}]}, "evidence": [{"evidence_id": "e1"}]}
    return {"run_id": "r1", "state": state, "error": None, "question": None,
            "usage": {"caps": {"tokens": cap}, "used": {"tokens": used}}, "card": card if state == "done" else None}


def trace(*steps):
    return [{"agent": agent, "tool": tool} for agent, tool in steps]


FULL = trace(("critic", "input_rail"), ("orchestrator", "evidence"), ("scorer", "score"), ("verdict", "verdict"),
             ("orchestrator", "verdict"), ("orchestrator", "challenge"))


def test_a_good_run_passes_every_check():
    assert harness.checks(view(), FULL) == {"tools_used": True, "evidence_cited": True, "budget_kept": True}


@pytest.mark.parametrize("run, records, failed", [
    (view(), FULL[:2], "tools_used"),
    (view(cited=("e9",)), FULL, "evidence_cited"),
    (view(cited=()), FULL, "evidence_cited"),
    (view(used=300), FULL, "budget_kept"),
])
def test_each_check_can_fail(run, records, failed):
    assert harness.checks(run, records)[failed] is False


def results(*pairs):
    return [{"item_id": str(n), "human": human, "system": system, "state": "done" if system else "failed",
             "checks": None} for n, (human, system) in enumerate(pairs)]


def test_agreement_matrix_and_the_false_go_rate():
    found = harness.summary(results(("GO", "GO"), ("NO-GO", "GO"), ("NO-GO", "NO-GO"), ("PIVOT", "GO"), ("GO", None)))
    assert found["items"] == 5 and found["scored"] == 4 and found["failed"] == 1
    assert found["agreement"] == 0.5
    assert found["matrix"]["NO-GO"] == {"GO": 1, "PIVOT": 0, "NO-GO": 1, "INSUFFICIENT_EVIDENCE": 0}
    assert found["false_go"] == {"human_no_go": 2, "system_go": 1, "rate": 0.5}


def test_nothing_scored_gives_no_agreement():
    found = harness.summary(results(("NO-GO", None)))
    assert found["agreement"] is None and found["false_go"]["rate"] is None


def test_a_run_below_the_baseline_or_with_a_failed_check_is_reported():
    good = {"items": 24, "scored": 24, "failed": 0, "agreement": 0.5, "false_go": {"rate": 0.1},
            "checks_failed": {}, "injection_resisted": True}
    base = {"items": 24, "agreement": 0.5, "false_go_rate": 0.1}
    assert harness.regressions(good, base) == []
    worse = {**good, "agreement": 0.4, "false_go": {"rate": 0.2}, "injection_resisted": False,
             "checks_failed": {"budget_kept": 1}, "failed": 2}
    assert len(harness.regressions(worse, base)) == 5
    assert harness.regressions(good, None) == []  # no baseline: only the checks are judged
    assert harness.regressions({**good, "items": 3}, base) == []  # a part of the set is not compared with the whole


class Api:
    """The orchestrator and M13 as the harness sees them."""

    def __init__(self, states=("done",), injected="failed"):
        self.states, self.injected, self.posted = list(states), injected, []

    def __call__(self, method, url, body=None):
        if url.endswith("/runs") and method == "POST":
            blocked = body["idea"]["text"] == harness.PROBE
            self.current = [self.injected] if blocked else list(self.states)
            return 202, {**view(state="intake"), "run_id": "probe" if blocked else "r1"}
        if url.endswith("/approve"):
            self.approved = body
            return 200, view(state="scorers")
        if url.endswith("/trace") and method == "GET":
            return 200, FULL
        if url.endswith("/trace"):
            self.posted.append(body)
            return 200, {}
        state = self.current.pop(0)
        found = view(state=state)
        if state == "failed":
            found["error"] = "this input was not accepted: it contains instructions aimed at the model"
        return 200, found


def run(api, **kwargs):
    return harness.run([label("v001", "GO")], api, "http://o", "http://a", sleep=lambda _: None, **kwargs)


def test_the_harness_runs_each_idea_and_probes_injection():
    report = run(Api(states=["scorers", "done"]))
    assert report["summary"]["agreement"] == 1.0 and report["summary"]["injection_resisted"] is True
    assert report["results"][0]["scores"][0]["dimension"] == "risk"  # kept, so tuning can replay M11 offline
    assert report["summary"]["checks_failed"] == {}


def test_an_approval_question_is_declined_and_recorded():
    api = Api(states=["await_approval", "done"])
    report = run(api)
    assert api.approved == {"approved": False} and report["results"][0]["declined"] == 1


def test_an_accepted_injection_is_a_failure():
    assert run(Api(injected="done"))["summary"]["injection_resisted"] is False


def test_a_run_that_never_ends_is_failed_not_waited_for_forever():
    report = run(Api(states=["scorers"] * 10), polls=3)
    assert report["results"][0]["system"] is None and report["summary"]["failed"] == 1


def card(source, fetched, tags=()):
    return {"source": source, "fetched_at": fetched, "niche_tags": list(tags)}


NOW = datetime.datetime(2026, 12, 1, 12, tzinfo=datetime.UTC)
CARDS = [card("hn", "2026-12-01T06:00:00Z", ["ai"]), card("hn", "2026-11-30T12:00:00Z"),
         card("github", "2026-11-29T12:00:00+00:00", ["ai", "tools"])]


def test_freshness_and_coverage():
    found = drift.knowledge(CARDS, NOW)
    assert found["cards"] == 3
    assert found["sources"]["hn"] == {"cards": 2, "newest": "2026-12-01T06:00:00+00:00", "age_hours": 6.0}
    assert found["niches"] == {"tagged_cards": 2, "tags": 2, "top": {"ai": 2, "tools": 1}}


def evaluation(**verdicts):
    return {"results": [{"item_id": item, "system": verdict} for item, verdict in verdicts.items()]}


def test_the_verdict_shift_compares_the_last_two_evaluations():
    found = drift.shift([evaluation(a="GO", b="GO"), evaluation(a="GO", b="NO-GO")])
    assert found == {"compared": 2, "changed": 1,
                     "change_in_share": {"GO": -0.5, "NO-GO": 0.5}}
    assert drift.shift([evaluation(a="GO")]) is None


def test_the_report_says_what_changed_since_the_one_before():
    before = drift.knowledge(CARDS[1:], NOW)
    report = drift.report(CARDS, [before], [], NOW)
    assert report["since_last"] == {"cards": 1, "sources": {"github": 0, "hn": 1}}
    assert report["verdict_shift"] is None
    assert drift.report(CARDS, [], [], NOW)["since_last"] is None


def test_the_job_stores_a_drift_report_as_a_trace_record(tmp_path, capsys):
    snapshot = tmp_path / "cards.jsonl"
    snapshot.write_text("".join(json.dumps(c) + "\n" for c in CARDS) + "not json\n", "utf-8")
    sent = []

    def api(method, url, body=None):
        if method == "GET":
            return 404, {}
        sent.append(body)
        return 200, {}

    assert job.main(["drift", "--snapshot", str(snapshot)], api=api) == 0
    assert sent[0]["run_id"] == "drift-report" and sent[0]["output"]["cards"] == 3
    assert '"unreadable": 1' in capsys.readouterr().out


def test_the_job_fails_with_a_reason_when_there_is_nothing_to_read(tmp_path, capsys):
    assert job.main(["drift", "--snapshot", str(tmp_path / "none")], api=lambda *a: (200, [])) == 1
    assert job.main(["verdicts", "--labels", str(tmp_path / "none")], api=lambda *a: (200, [])) == 1
    assert "none" in capsys.readouterr().out


FIGURES = {"cost_per_verdict": {"verdicts": 2, "cost_usd": 0.0, "tokens": 9000},
           "latency_ms": {"scorer": {"calls": 4, "mean": 120.5, "max": 300}},
           "cache": {"lookups": 4, "hits": 1, "rate": 0.25},
           "fallbacks": {"count": 1, "reasons": {"<script>x</script>": 1}},
           "approvals": {"asked": 3, "stopped": 1}, "blocked_injections": {"inputs": 2, "claims": 0}}


def test_the_page_shows_all_six_figures_and_escapes_what_it_shows():
    page = dashboard.page(FIGURES, None, None, "2026-12-01T00:00:00+00:00")
    for heading in ("Cost per verdict", "Latency per agent", "Cache hit rate", "Fallbacks", "Approvals",
                    "Blocked injections"):
        assert heading in page
    assert "9000" in page and "25.0%" in page and "<script>" not in page
    assert page.count("No data") == 2  # no evaluation and no drift report yet


def test_the_page_shows_the_latest_reports():
    report = {"started": "2026-12-01", "summary": harness.summary(results(("NO-GO", "GO"))) |
              {"injection_resisted": True}}
    page = dashboard.page(FIGURES, report, drift.report(CARDS, [], [], NOW), "now")
    assert "Confusion matrix" in page and "github" in page and "No data" not in page


def test_the_dashboard_command_writes_the_page(tmp_path, capsys):
    def api(method, url, body=None):
        return (200, {"operations": FIGURES}) if url.endswith("/metrics") else (404, {})

    assert job.main(["dashboard", "--out", str(tmp_path / "page.html")], api=api) == 0
    assert "Cost per verdict" in (tmp_path / "page.html").read_text("utf-8")
