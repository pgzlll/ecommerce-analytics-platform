"""Agent döngüsünün testleri. Sahte model kullanır: internet ve API anahtarı gerekmez."""
import json
from types import SimpleNamespace

from google import genai

from agent import agent
from agent.agent import ask


class Step(SimpleNamespace):
    def model_dump(self):
        return vars(self)


def call(sql, name="run_sql", id="c1"):
    return Step(type="function_call", name=name, id=id, arguments={"sql": sql})


def response(*steps, text=None, status=None):
    return SimpleNamespace(
        steps=list(steps),
        output_text=text,
        status=status or ("requires_action" if steps else "completed"),
        usage=SimpleNamespace(total_input_tokens=10, total_output_tokens=2, total_thought_tokens=3),
    )


class FakeClient:
    """Hazır cevapları sırayla döndürür, kendisine gönderilen istekleri saklar."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.interactions = self

    def create(self, **request):
        self.requests.append({**request, "input": list(request["input"])})
        return self.responses.pop(0)

    def tool_result(self, request, position=-1):
        return json.loads(self.requests[request]["input"][position]["result"][0]["text"])


def test_runs_sql_and_answers():
    client = FakeClient(
        response(call("SELECT COUNT(*) AS adet FROM orders")), response(text="99.441 sipariş var.")
    )
    answer = ask("Kaç sipariş var?", client)
    assert answer.error is None
    assert answer.text == "99.441 sipariş var."
    assert answer.queries[0].result.rows == [(99441,)]
    assert (answer.input_tokens, answer.output_tokens) == (20, 10)
    assert client.tool_result(1) == {"columns": ["adet"], "rows": [[99441]], "truncated": False}


def test_schema_is_sent_without_raw_tables():
    client = FakeClient(response(text="ok"))
    ask("x", client)
    instructions = client.requests[0]["system_instruction"]
    assert "- orders(order_id VARCHAR" in instructions
    assert "category_translation" not in instructions  # yalnız raw şemasında var
    assert client.requests[0]["store"] is False


def test_sql_error_goes_back_to_model():
    client = FakeClient(
        response(call("SELECT yok FROM orders")),
        response(call("SELECT 1 AS bir", id="c2")),
        response(text="1"),
    )
    answer = ask("x", client)
    assert "yok" in client.tool_result(1)["error"]
    assert client.requests[1]["input"][-1]["is_error"] is True
    assert [bool(query.result.error) for query in answer.queries] == [True, False]
    assert answer.error is None


def test_parallel_calls_are_all_answered():
    client = FakeClient(
        response(call("SELECT 1", id="a"), call("SELECT 2", id="b")), response(text="ok")
    )
    ask("x", client)
    assert [step["call_id"] for step in client.requests[1]["input"][-2:]] == ["a", "b"]


def test_dates_and_decimals_can_be_sent():
    client = FakeClient(
        response(call("SELECT DATE '2018-01-01' AS d, 1.50::DECIMAL(10,2) AS p")), response(text="ok")
    )
    ask("x", client)
    assert client.tool_result(1)["rows"] == [["2018-01-01", "1.50"]]


def test_unknown_tool_does_not_run():
    client = FakeClient(response(call("SELECT 1", name="baska")), response(text="ok"))
    answer = ask("x", client)
    assert answer.queries == []
    assert "run_sql" in client.tool_result(1)["error"]


def test_stops_at_step_limit():
    client = FakeClient(*[response(call("SELECT 1")) for _ in range(agent.MAX_STEPS)])
    assert "adımda" in ask("x", client).error


def test_stops_at_time_limit(monkeypatch):
    monkeypatch.setattr(agent, "QUESTION_SECONDS", -1)
    client = FakeClient()
    assert "tamamlanamadı" in ask("x", client).error
    assert client.requests == []


def test_failed_or_empty_response_is_an_error():
    assert "incomplete" in ask("x", FakeClient(response(text="yarım", status="incomplete"))).error
    assert "boş cevap" in ask("x", FakeClient(response(text=""))).error


def test_api_errors_are_explained():
    # Adres bu makinede kapalı bir port: istek dışarı çıkmaz, bağlantı hatası oluşur.
    client = genai.Client(
        api_key="test",
        http_options={"base_url": "http://127.0.0.1:9", "retry_options": {"attempts": 1}},
    )
    assert "ulaşılamadı" in ask("x", client).error
