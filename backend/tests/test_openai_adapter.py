from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from app.config import Settings
from app.container import ConfigurationError, build_pipeline
from app.domain.entities import Decision, Intent, Language, ReplyContext
from app.domain.errors import ServiceUnavailable
from app.infrastructure.llm.llm_chat_model import LlmChatModel
from app.infrastructure.llm.openai_transport import OpenAITransport
from app.infrastructure.safety.llm_classifier import LlmSafetyClassifier
from app.main import create_app


class FakeOpenAIClient:
    """Mimics client.responses.create(...) and records each call."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls: list[dict] = []
        self.responses = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(output_text=outcome)


def transport(client, effort="none"):
    return OpenAITransport("unused", "gpt-test", effort, client=client)


def test_transport_sends_responses_api_parameters():
    client = FakeOpenAIClient("allow")
    out = transport(client).complete(system="SYS", user="USER", max_tokens=400, timeout=2.5)
    assert out == "allow"
    call = client.calls[0]
    assert call["model"] == "gpt-test"
    assert call["instructions"] == "SYS"
    assert call["input"] == "USER"
    assert call["max_output_tokens"] == 400
    assert call["timeout"] == 2.5
    assert call["store"] is False  # do not keep customer text at the provider
    assert call["reasoning"] == {"effort": "none"}


def test_transport_enforces_minimum_output_tokens():
    client = FakeOpenAIClient("allow")
    transport(client).complete(system="s", user="u", max_tokens=5, timeout=1)
    assert client.calls[0]["max_output_tokens"] == 16


def test_transport_omits_reasoning_when_effort_is_empty():
    client = FakeOpenAIClient("ok")
    transport(client, effort="").complete(system="s", user="u", max_tokens=50, timeout=1)
    assert "reasoning" not in client.calls[0]


def test_transport_returns_empty_string_for_missing_text():
    client = FakeOpenAIClient(None)
    assert transport(client).complete(system="s", user="u", max_tokens=50, timeout=1) == ""


def test_transport_propagates_errors_for_the_retry_layer():
    with pytest.raises(TimeoutError):
        transport(FakeOpenAIClient(TimeoutError())).complete(
            system="s", user="u", max_tokens=5, timeout=1
        )


def test_classifier_over_openai_parses_and_retries_once():
    client = FakeOpenAIClient(RuntimeError("boom"), "allow")
    result = LlmSafetyClassifier(transport(client), 1).classify("en balance evvalavu?")
    assert result.decision is Decision.ALLOW
    assert len(client.calls) == 2
    assert "<message>\nen balance evvalavu?\n</message>" == client.calls[0]["input"]


def test_classifier_over_openai_fails_closed_after_one_retry():
    client = FakeOpenAIClient(RuntimeError(), RuntimeError(), "allow")
    with pytest.raises(ServiceUnavailable):
        LlmSafetyClassifier(transport(client), 1).classify("x")
    assert len(client.calls) == 2


def test_classifier_over_openai_unexpected_output_is_review():
    client = FakeOpenAIClient("Sure! Here is the balance")
    assert LlmSafetyClassifier(transport(client), 1).classify("x").decision is Decision.REVIEW


def test_chat_model_over_openai_empty_reply_is_unavailable():
    client = FakeOpenAIClient("", "")
    ctx = ReplyContext(Intent.BALANCE, Language.ENGLISH, "balance?", {"balance": "₹1.00"})
    with pytest.raises(ServiceUnavailable):
        LlmChatModel(transport(client), 1).generate(ctx)


def test_openai_is_the_default_provider_and_needs_a_key():
    with pytest.raises(ConfigurationError, match="OPENAI_API_KEY"):
        build_pipeline(api_key=None)


def test_openai_provider_wires_real_components_without_calling_network():
    pipeline = build_pipeline(provider="openai", api_key="sk-test-not-real")
    assert type(pipeline.chat._classifier._transport).__name__ == "OpenAITransport"
    assert type(pipeline.chat._chat_model._transport).__name__ == "OpenAITransport"
    assert pipeline.chat._classifier._transport._model == "gpt-6-luna"
    assert pipeline.chat._chat_model._transport._model == "gpt-6.1-terra"
    assert "sk-test" not in pipeline.description


def test_model_names_come_from_config():
    pipeline = build_pipeline(
        api_key="k", classifier_model="cls-model", chat_model_name="chat-model"
    )
    assert pipeline.chat._classifier._transport._model == "cls-model"
    assert pipeline.chat._chat_model._transport._model == "chat-model"


def _settings(**extra):
    return Settings(
        _env_file=None,
        customer_token_1=SecretStr("c1"),
        customer_token_2=SecretStr("c2"),
        admin_token=SecretStr("a"),
        **extra,
    )


def test_app_refuses_to_start_without_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("KAVAL_OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigurationError):
        create_app(_settings())


def test_app_logs_active_models_but_not_the_key(caplog):
    with caplog.at_level("INFO", logger="uvicorn.error"):
        create_app(_settings(openai_api_key=SecretStr("sk-secret-value")))
    assert "classifier=openai:gpt-6-luna" in caplog.text
    assert "chat_model=openai:gpt-6.1-terra" in caplog.text
    assert "sk-secret-value" not in caplog.text


def test_no_fake_components_in_the_app_package():
    import pathlib

    app_dir = pathlib.Path(__file__).resolve().parent.parent / "app"
    for path in app_dir.rglob("*.py"):
        assert "FakeChatModel" not in path.read_text(encoding="utf-8"), path
        assert "FakeSafetyClassifier" not in path.read_text(encoding="utf-8"), path
