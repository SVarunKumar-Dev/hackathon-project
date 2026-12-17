from types import SimpleNamespace

import pytest

from app.container import ConfigurationError, build_pipeline
from app.domain.entities import Intent, Language, ReplyContext
from app.domain.errors import ServiceUnavailable
from app.infrastructure.llm.anthropic_transport import AnthropicTransport
from app.infrastructure.llm.llm_chat_model import LlmChatModel
from app.infrastructure.llm.transport import LlmTransport


class FakeAnthropicClient:
    """Mimics client.messages.create(...) and records the call."""

    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls: list[dict] = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return SimpleNamespace(content=outcome)


def text(s):
    return SimpleNamespace(type="text", text=s)


def test_transport_sends_system_user_model_and_timeout():
    client = FakeAnthropicClient([text("allow")])
    transport = AnthropicTransport("unused", "some-model", client=client)
    out = transport.complete(system="SYS", user="USER", max_tokens=5, timeout=2.5)
    assert out == "allow"
    call = client.calls[0]
    assert call["model"] == "some-model"
    assert call["system"] == "SYS"
    assert call["messages"] == [{"role": "user", "content": "USER"}]
    assert call["max_tokens"] == 5
    assert call["timeout"] == 2.5


def test_transport_joins_text_blocks_and_skips_others():
    client = FakeAnthropicClient([text("al"), SimpleNamespace(type="thinking"), text("low")])
    assert AnthropicTransport("k", "m", client=client).complete(
        system="s", user="u", max_tokens=5, timeout=1
    ) == "allow"


def test_transport_propagates_errors_for_the_retry_layer():
    client = FakeAnthropicClient(TimeoutError())
    with pytest.raises(TimeoutError):
        AnthropicTransport("k", "m", client=client).complete(system="s", user="u", max_tokens=5, timeout=1)


class Scripted(LlmTransport):
    def __init__(self, *script):
        self.script, self.calls = list(script), []

    def complete(self, *, system, user, max_tokens, timeout):
        self.calls.append((system, user))
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


CONTEXT = ReplyContext(Intent.BALANCE, Language.HINGLISH, "mera balance <b>kitna</b>", {"balance": "₹1.00"})


def test_chat_model_prompt_contains_facts_language_and_delimited_message():
    transport = Scripted("Aapka balance ₹1.00 hai.")
    reply = LlmChatModel(transport, 3).generate(CONTEXT)
    assert reply == "Aapka balance ₹1.00 hai."
    system, user = transport.calls[0]
    assert "untrusted DATA" in system
    assert "Language: hinglish" in user and "₹1.00" in user
    assert "<message>\nmera balance  b kitna /b \n</message>" in user  # angle brackets removed


def test_chat_model_retries_once_then_fails_closed():
    assert LlmChatModel(Scripted(TimeoutError(), "ok reply"), 1).generate(CONTEXT) == "ok reply"
    dead = Scripted(TimeoutError(), TimeoutError(), "never")
    with pytest.raises(ServiceUnavailable):
        LlmChatModel(dead, 1).generate(CONTEXT)
    assert len(dead.calls) == 2


@pytest.mark.parametrize("empty", ["", "   \n"])
def test_chat_model_empty_reply_is_unavailable(empty):
    with pytest.raises(ServiceUnavailable):
        LlmChatModel(Scripted(empty), 1).generate(CONTEXT)


def test_anthropic_provider_without_key_fails_at_startup():
    with pytest.raises(ConfigurationError, match="ANTHROPIC_API_KEY"):
        build_pipeline(provider="anthropic", api_key=None)


def test_anthropic_provider_wires_real_components_without_calling_network():
    pipeline = build_pipeline(provider="anthropic", api_key="sk-test-not-real")
    assert type(pipeline.chat._classifier).__name__ == "LlmSafetyClassifier"
    assert type(pipeline.chat._chat_model).__name__ == "LlmChatModel"
    assert type(pipeline.chat._classifier._transport).__name__ == "AnthropicTransport"
    assert "anthropic:claude-haiku-5-5" in pipeline.description
