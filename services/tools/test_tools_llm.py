"""POST /llm with recorded-style answers: no network and no real key (budget, validation, secrecy)."""

import json
import pathlib

import pytest
from scd_tools import llm
from tools_fakes import Network, ok

ENV = {"HOSTED_LLM_API_KEY": "test-key", "HOSTED_LLM_MODEL": "test-model", "GEMINI_API_KEY": "google-key"}
BODY = {"messages": [{"role": "user", "content": "x" * 300}], "max_tokens": 100}


def answer(tokens=50, text="hello"):
    return ok(json.dumps({"model": "test-model", "choices": [{"message": {"content": text}}],
                          "usage": {"total_tokens": tokens}}))


def proxy(*replies, env=ENV, run_cap=1000, day_cap=10_000):
    network = Network(*replies)
    return llm.Proxy(network.send, network.resolve, env, llm.Budget(run_cap, day_cap)), network


def test_a_call_goes_to_the_provider_with_the_key_and_counts_tokens():
    model, network = proxy(answer(80))
    result = model.complete({**BODY, "json": True}, "run-1")
    assert (result["content"], result["run_tokens_used"]) == ("hello", 80)
    call = network.calls[0]
    assert (call["host"], call["target"]) == ("api.groq.com", "/openai/v1/chat/completions")
    assert call["headers"]["Authorization"] == "Bearer test-key"
    assert json.loads(call["body"])["response_format"] == {"type": "json_object"}
    assert "test-key" not in json.dumps(result)


@pytest.mark.parametrize("named", [None, *llm.MODELS])
def test_the_configured_model_answers_unless_an_allowed_one_is_named(named):
    model, network = proxy(answer())
    model.complete({**BODY, "model": named}, "run-1")
    assert json.loads(network.calls[0]["body"])["model"] == (named or "test-model")


def test_every_model_counts_against_the_same_daily_budget():
    model, _ = proxy(answer(900), answer(900), run_cap=10_000, day_cap=1000)
    model.complete({**BODY, "model": llm.MODELS[0]}, "run-1")
    with pytest.raises(llm.OverBudget, match="daily"):
        model.complete({**BODY, "model": llm.MODELS[1]}, "run-2")


@pytest.mark.parametrize("env", [{}, {"HOSTED_LLM_API_KEY": "k"},
                                 {**ENV, "HOSTED_LLM_BASE_URL": "https://evil.example/v1"},
                                 {**ENV, "HOSTED_LLM_BASE_URL": "http://api.groq.com/openai/v1"}])
def test_unconfigured_or_foreign_provider_sends_nothing(env):
    model, network = proxy(env=env)
    with pytest.raises(llm.Unavailable):
        model.complete(BODY, "run-1")
    assert network.calls == []


GROQ = ("api.groq.com", "/openai/v1/chat/completions", "Bearer test-key")
GOOGLE = ("generativelanguage.googleapis.com", "/v1beta/openai/chat/completions", "Bearer google-key")


def sent(network):
    call = network.calls[0]
    return call["host"], call["target"], call["headers"]["Authorization"]


@pytest.mark.parametrize("configured, named, expected", [
    ("gemini-3.5-flash-lite", None, GOOGLE),
    ("openai/gpt-oss-120b", "gemini-3.1-flash-lite", GOOGLE), ("gemini-3.5-flash-lite", "openai/gpt-oss-20b", GROQ),
])
def test_the_model_decides_which_provider_and_which_key(configured, named, expected):
    env = {**ENV, "HOSTED_LLM_MODEL": configured, "HOSTED_LLM_BASE_URL": "https://api.groq.com/openai/v1"}
    model, network = proxy(answer(), env=env)
    model.complete({**BODY, "model": named}, "run-1")
    assert sent(network) == expected
    assert len(network.calls) == 1


@pytest.mark.parametrize("env", [
    {"HOSTED_LLM_API_KEY": "test-key", "HOSTED_LLM_MODEL": "gemini-3.5-flash-lite"},
    {"GEMINI_API_KEY": "google-key", "HOSTED_LLM_MODEL": "openai/gpt-oss-120b"},
])
def test_a_key_is_never_sent_to_the_other_provider(env):
    model, network = proxy(env=env)
    with pytest.raises(llm.Unavailable):
        model.complete(BODY, "run-1")
    assert network.calls == []


@pytest.mark.parametrize("body", [
    {}, {"messages": []}, {"messages": [{"role": "tool", "content": "a"}]}, {"messages": [{"role": "user"}]},
    {**BODY, "max_tokens": 0}, {**BODY, "max_tokens": 10_000}, {**BODY, "temperature": 5},
    {"messages": [{"role": "user", "content": "a" * 70_000}]},
    {**BODY, "model": "openai/gpt-5"}, {**BODY, "model": 7},
])
def test_bad_requests(body):
    model, network = proxy()
    with pytest.raises(llm.Invalid):
        model.complete(body, "run-1")
    assert network.calls == []


def test_the_run_budget_stops_calls_before_they_are_sent():
    model, network = proxy(answer(900), answer(10), run_cap=1000)
    model.complete(BODY, "run-1")
    with pytest.raises(llm.OverBudget, match="run"):
        model.complete(BODY, "run-1")
    assert len(network.calls) == 1
    model.complete(BODY, "run-2")  # another run has its own budget


def test_the_daily_budget_covers_all_runs_and_resets_next_day():
    days = ["monday"]
    network = Network(answer(900), answer(10))
    model = llm.Proxy(network.send, network.resolve, ENV, llm.Budget(5000, 1000, lambda: days[0]))
    model.complete(BODY, "run-1")
    with pytest.raises(llm.OverBudget, match="daily"):
        model.complete(BODY, "run-2")
    days[0] = "tuesday"
    model.complete(BODY, "run-2")


def kept(store, day="monday", cap=1000):
    """A budget as a freshly started process would have it."""
    return llm.Budget(5000, cap, lambda: day, store=str(store))


def test_the_daily_count_survives_a_restart(tmp_path):
    store = tmp_path / "day.json"
    first = kept(store)
    first.reserve("run-1", 800)
    first.settle("run-1", 800, 900)
    with pytest.raises(llm.OverBudget, match="daily"):
        kept(store).reserve("run-2", 200)
    kept(store).reserve("run-2", 100)


def test_a_call_in_flight_at_a_restart_stays_counted(tmp_path):
    store = tmp_path / "day.json"
    kept(store).reserve("run-1", 900)
    with pytest.raises(llm.OverBudget, match="daily"):
        kept(store).reserve("run-2", 200)


def test_a_new_day_starts_the_kept_count_again(tmp_path):
    store = tmp_path / "day.json"
    kept(store).reserve("run-1", 900)
    kept(store, "tuesday").reserve("run-2", 900)


def test_two_processes_sharing_the_count_add_up(tmp_path):
    """The old and new pod both serve during a rolling update."""
    old, new = kept(tmp_path / "day.json"), kept(tmp_path / "day.json")
    old.reserve("run-1", 600)
    with pytest.raises(llm.OverBudget, match="daily"):
        new.reserve("run-2", 600)


@pytest.mark.parametrize("damaged", ["not json", "[]", '{"day": "monday"}', '{"day": "monday", "tokens": "x"}',
                                     '{"day": "monday", "tokens": -5}'])
def test_an_unreadable_count_spends_nothing_more_that_day(tmp_path, damaged):
    store = tmp_path / "day.json"
    store.write_text(damaged, "utf-8")
    with pytest.raises(llm.OverBudget, match="daily"):
        kept(store).reserve("run-1", 1)
    kept(store, "tuesday").reserve("run-1", 1)


def test_a_count_that_cannot_be_saved_refuses_the_call_before_it_is_sent(tmp_path):
    network = Network(answer())
    budget = kept(tmp_path / "missing" / "day.json", cap=10_000)
    with pytest.raises(llm.OverBudget, match="saved"):
        llm.Proxy(network.send, network.resolve, ENV, budget).complete(BODY, "run-1")
    assert network.calls == [] and budget.day_used == 0 and budget.runs == {}


def test_a_count_that_cannot_be_saved_after_the_call_keeps_the_answer(tmp_path):
    folder = tmp_path / "count"
    folder.mkdir()
    budget = kept(folder / "day.json", cap=10_000)
    budget.reserve("run-1", 500)
    (folder / "day.json").unlink()
    folder.rmdir()
    assert budget.settle("run-1", 500, 300) == 300 and budget.day_used == 300


def test_the_count_file_comes_from_the_setting_and_the_cluster_keeps_it_on_a_volume(tmp_path):
    network = Network()
    path = str(tmp_path / "day.json")
    assert llm.Proxy(network.send, network.resolve, {**ENV, "BUDGET_FILE": path}).budget.store == pathlib.Path(path)
    assert llm.Proxy(network.send, network.resolve, ENV).budget.store is None
    manifests = (pathlib.Path(__file__).parents[2] / "k8s" / "apps.yaml").read_text("utf-8")
    tools = next(d for d in manifests.split("\n---") if "kind: Deployment" in d and "metadata: { name: tools," in d)
    for needed in ("name: BUDGET_FILE, value: /budget/day.json", "mountPath: /budget", "claimName: tools-budget",
                   "fsGroup: 10001"):
        assert needed in tools
    assert "metadata: { name: tools-budget," in manifests


def limited(seconds="7"):
    return ok("{}", status=429, **{"retry-after": seconds})


def patient(*replies):
    network, waits = Network(*replies), []
    model = llm.Proxy(network.send, network.resolve, ENV, llm.Budget(10_000, 10_000), sleep=waits.append)
    return model, network, waits


def test_a_rate_limit_is_waited_out_and_charged_once():
    model, network, waits = patient(limited("3"), limited("0.2"), answer(80))
    assert model.complete(BODY, "run-1")["content"] == "hello"
    assert waits == [3.0, 1.0] and len(network.calls) == 3 and model.budget.day_used == 80


def test_the_waits_are_bounded_in_time():
    model, network, waits = patient(*[limited("15") for _ in range(9)])
    with pytest.raises(llm.ProviderError, match="429") as refused:
        model.complete(BODY, "run-1")
    assert waits == [15.0, 15.0] and len(network.calls) == 3 and refused.value.retry_after == "15"


def test_the_waits_are_bounded_in_number():
    model, network, waits = patient(*[limited("1") for _ in range(20)])
    with pytest.raises(llm.ProviderError):
        model.complete(BODY, "run-1")
    assert len(network.calls) == llm.MAX_TRIES and len(waits) == llm.MAX_TRIES - 1


@pytest.mark.parametrize("reply", [limited("3600"), limited("soon"), limited("-1"), limited("inf"),
                                   ok("{}", status=429), ok("{}", status=500, **{"retry-after": "1"})])
def test_other_refusals_are_not_repeated(reply):
    model, network, waits = patient(reply, answer())
    with pytest.raises(llm.ProviderError):
        model.complete(BODY, "run-1")
    assert waits == [] and len(network.calls) == 1


@pytest.mark.parametrize("reply", [limited("3600"), ok("{}", status=500),
                                   ConnectionError("api.groq.com: TimeoutError")])
def test_a_failed_call_is_reported_and_not_charged(reply):
    model, _ = proxy(reply)
    with pytest.raises(llm.ProviderError):
        model.complete(BODY, "run-1")
    assert model.budget.day_used == 0


def google_limited(delay="15s"):
    """The shape of a real Google 429, which has no retry-after header (P04.01-gemini-wait evidence)."""
    details = [{"@type": "type.googleapis.com/google.rpc.Help"},
               {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay}]
    return ok(json.dumps([{"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "details": details}}]), status=429)


def test_googles_wait_in_the_body_is_waited_out_with_a_second_to_spare():
    """Google rounds the delay down: 15s was sent where its message said 15 point something."""
    model, network, waits = patient(google_limited("15s"), answer(80))
    assert model.complete(BODY, "run-1")["content"] == "hello"
    assert waits == [16.0] and len(network.calls) == 2


def test_a_long_google_wait_is_passed_to_the_caller():
    model, network, waits = patient(google_limited("3600s"))
    with pytest.raises(llm.ProviderError) as refused:
        model.complete(BODY, "run-1")
    assert waits == [] and refused.value.retry_after == "3601"


@pytest.mark.parametrize("reply", [
    google_limited("soon"), ok("[]", status=429), ok("not json", status=429),
    ok(json.dumps([{"error": {"details": [{"retryDelay": 5}]}}]), status=429),
    ok(json.dumps([{"error": {"details": [{"retryDelay": "1s"}]}}]), status=500),
])
def test_a_google_refusal_without_a_usable_wait_is_not_repeated(reply):
    model, network, waits = patient(reply, answer())
    with pytest.raises(llm.ProviderError):
        model.complete(BODY, "run-1")
    assert waits == [] and len(network.calls) == 1


def refused():
    return ok("{}", status=400)


def test_a_refused_json_answer_is_asked_once_more_with_a_larger_allowance():
    model, network = proxy(refused(), answer(80), run_cap=100_000, day_cap=100_000)
    assert model.complete({**BODY, "json": True}, "run-1")["content"] == "hello"
    sent = [json.loads(call["body"]) for call in network.calls]
    assert [body.pop("max_tokens") for body in sent] == [100, llm.RETRY_OUTPUT] and sent[0] == sent[1]
    assert model.budget.day_used == 200 + 80  # the refused answer is charged in full


def test_a_second_refusal_is_reported_and_the_first_stays_charged():
    model, network = proxy(refused(), refused(), answer(), run_cap=100_000, day_cap=100_000)
    with pytest.raises(llm.ProviderError, match="answered 400$"):
        model.complete({**BODY, "json": True}, "run-1")
    assert len(network.calls) == 2 and model.budget.day_used == 200


def test_a_refused_text_answer_is_not_repeated():
    model, network = proxy(refused(), answer())
    with pytest.raises(llm.ProviderError):
        model.complete(BODY, "run-1")
    assert len(network.calls) == 1 and model.budget.day_used == 0


def test_the_larger_allowance_needs_budget_before_it_is_sent():
    model, network = proxy(refused(), answer(), run_cap=1000)
    with pytest.raises(llm.OverBudget):
        model.complete({**BODY, "json": True}, "run-1")
    assert len(network.calls) == 1 and model.budget.day_used == 200


def test_an_unreadable_answer_is_charged_in_full():
    model, _ = proxy(ok("not json"))
    with pytest.raises(llm.ProviderError, match="understood"):
        model.complete(BODY, "run-1")
    assert model.budget.day_used == 200
