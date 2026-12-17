"""Runtime LLM switch from the admin dashboard (POST/GET /v1/admin/llm) and the Ollama provider.

A fake transport factory stands in for the provider SDKs: no network, no real key.
"""

import logging
import threading
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.container import ConfigurationError, LlmCheckFailed, build_pipeline
from app.domain.entities import Decision
from app.infrastructure.llm.ollama_transport import OllamaTransport
from app.infrastructure.llm.transport import LlmTransport
from tests.conftest import ADMIN, CUSTOMER_1, auth
from tests.helpers import create_app

GOOD_KEY = "sk-dummy-good-key-1234567890"
BAD_KEY = "sk-dummy-bad-key-0987654321"


class ScriptedTransport(LlmTransport):
    """Answers like a provider: "allow" for the classifier, a balance reply for the chat model.
    Raises for BAD_KEY, like a provider rejecting the key."""

    def __init__(self, provider: str, api_key: str, model: str) -> None:
        self.provider, self.api_key, self.model = provider, api_key, model
        self.calls: list[str] = []

    def complete(self, *, system: str, user: str, max_tokens: int, timeout: float) -> str:
        self.calls.append(user)
        if self.api_key == BAD_KEY:
            raise RuntimeError(f"invalid api key {self.api_key}")  # echoes the key, like some SDKs
        if "safety classifier" in system:
            return "allow"
        if "Kaval" in system:
            return f"[{self.provider}] Your balance is available."
        return "OK"


class Factory:
    def __init__(self) -> None:
        self.built: list[ScriptedTransport] = []

    def __call__(self, provider, api_key, model, reasoning_effort, base_url):
        t = ScriptedTransport(provider, api_key, model)
        self.built.append(t)
        return t


@pytest.fixture
def factory() -> Factory:
    return Factory()


@pytest.fixture
def client(settings: Settings, factory: Factory) -> TestClient:
    return TestClient(create_app(settings, llm_transport_factory=factory))


def _switch(client, body, token=ADMIN):
    return client.post("/v1/admin/llm", json=body, headers=auth(token))


# ---- access control ----------------------------------------------------------------------


@pytest.mark.parametrize("method", ["get", "post"])
def test_requires_a_token(client, method):
    res = getattr(client, method)("/v1/admin/llm", **({"json": {"provider": "ollama"}} if method == "post" else {}))
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize("method", ["get", "post"])
def test_customer_token_is_forbidden(client, method):
    kwargs = {"json": {"provider": "ollama"}} if method == "post" else {}
    res = getattr(client, method)("/v1/admin/llm", headers=auth(CUSTOMER_1), **kwargs)
    assert res.status_code == 403


# ---- status ------------------------------------------------------------------------------


def test_get_reports_startup_setup_without_key(client):
    res = client.get("/v1/admin/llm", headers=auth(ADMIN))
    assert res.status_code == 200
    assert res.json() == {
        "provider": "openai",
        "classifierModel": "gpt-6-luna",
        "chatModel": "gpt-6.1-terra",
        "keyConfigured": False,
        "source": "env",
    }


# ---- switching ---------------------------------------------------------------------------


def test_switch_to_openai_with_pasted_key(client, factory):
    res = _switch(client, {"provider": "openai", "apiKey": GOOD_KEY})
    assert res.status_code == 200
    assert res.json() == {
        "provider": "openai",
        "classifierModel": "gpt-6-luna",
        "chatModel": "gpt-6.1-terra",
        "keyConfigured": True,
        "source": "dashboard",
    }
    # Both transports were checked with one small call before switching.
    assert [len(t.calls) for t in factory.built] == [1, 1]

    chat = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert chat.status_code == 200
    assert chat.json()["decision"] == "allow"
    assert chat.json()["reply"].startswith("[openai]")
    assert chat.headers["X-Kaval-LLM-Mode"] == "openai"


def test_switch_to_anthropic_uses_anthropic_models(client):
    res = _switch(client, {"provider": "anthropic", "apiKey": GOOD_KEY})
    assert res.status_code == 200
    assert res.json()["classifierModel"] == "claude-haiku-5-5"
    assert res.json()["chatModel"] == "claude-sonnet-5-5"


def test_switch_to_ollama_needs_no_key(client, factory):
    res = _switch(client, {"provider": "ollama"})
    assert res.status_code == 200
    assert res.json()["provider"] == "ollama"
    assert res.json()["keyConfigured"] is False
    assert all(t.api_key == "" for t in factory.built)

    chat = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert chat.headers["X-Kaval-LLM-Mode"] == "ollama"
    assert chat.json()["reply"].startswith("[ollama]")


def test_pasted_key_is_ignored_for_ollama(client, factory):
    res = _switch(client, {"provider": "ollama", "apiKey": GOOD_KEY})
    assert res.status_code == 200
    assert res.json()["keyConfigured"] is False
    assert all(GOOD_KEY not in t.api_key for t in factory.built)


def test_omitted_key_reuses_env_key(factory):
    settings = Settings(
        _env_file=None,
        customer_token_1=SecretStr(CUSTOMER_1),
        customer_token_2=SecretStr("c2"),
        admin_token=SecretStr(ADMIN),
        anthropic_api_key=SecretStr(GOOD_KEY),
    )
    client = TestClient(create_app(settings, llm_transport_factory=factory))
    res = _switch(client, {"provider": "anthropic"})
    assert res.status_code == 200
    assert res.json()["source"] == "env"
    assert res.json()["keyConfigured"] is True


def test_keyed_provider_without_any_key_is_rejected(client):
    res = _switch(client, {"provider": "openai"})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "LLM_CHECK_FAILED"


def test_wrong_key_returns_400_and_keeps_old_setup(client):
    assert _switch(client, {"provider": "ollama"}).status_code == 200

    res = _switch(client, {"provider": "openai", "apiKey": BAD_KEY})
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "LLM_CHECK_FAILED"

    # Still on ollama, and chat still works.
    assert client.get("/v1/admin/llm", headers=auth(ADMIN)).json()["provider"] == "ollama"
    chat = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert chat.status_code == 200
    assert chat.headers["X-Kaval-LLM-Mode"] == "ollama"


@pytest.mark.parametrize(
    "body",
    [{"provider": "fake"}, {"provider": "openai", "apiKey": "x" * 501}, {}],
)
def test_invalid_body_is_422_without_echo(client, body):
    res = _switch(client, body)
    assert res.status_code == 422
    assert "x" * 50 not in res.text


# ---- the key never leaks -----------------------------------------------------------------


def test_key_never_in_responses_audit_or_logs(client, caplog):
    with caplog.at_level(logging.DEBUG):
        ok = _switch(client, {"provider": "openai", "apiKey": GOOD_KEY})
        bad = _switch(client, {"provider": "anthropic", "apiKey": BAD_KEY})
        status = client.get("/v1/admin/llm", headers=auth(ADMIN))
        chat = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
        audit = client.get("/v1/audit", headers=auth(ADMIN))
        metrics = client.get("/v1/metrics", headers=auth(ADMIN))

    for res in (ok, bad, status, chat, audit, metrics):
        assert GOOD_KEY not in res.text
        assert BAD_KEY not in res.text
        assert GOOD_KEY not in str(res.headers)
    assert GOOD_KEY not in caplog.text
    assert BAD_KEY not in caplog.text


def test_status_object_has_no_key_field(client):
    _switch(client, {"provider": "openai", "apiKey": GOOD_KEY})
    status = client.app.state.llm_switcher.status
    assert GOOD_KEY not in repr(status)
    assert not any("key" == f for f in vars(status))


# ---- atomic swap -------------------------------------------------------------------------


def test_swap_replaces_both_models_together(settings, factory):
    app = create_app(settings, llm_transport_factory=factory)
    use_case = app.state.chat_use_case
    switcher = app.state.llm_switcher

    seen: list[tuple[str, str]] = []
    original_handle_lock = use_case._models_lock

    def read_pair():
        with original_handle_lock:
            return (
                getattr(use_case._classifier, "_transport", SimpleNamespace(provider="injected")).provider,
                getattr(use_case._chat_model, "_transport", SimpleNamespace(provider="injected")).provider,
            )

    stop = threading.Event()

    def reader():
        while not stop.is_set():
            seen.append(read_pair())

    t = threading.Thread(target=reader)
    t.start()
    for provider in ("ollama", "openai", "anthropic", "ollama"):
        switcher.switch(provider, GOOD_KEY, source="dashboard")
    stop.set()
    t.join()

    assert seen, "reader never ran"
    # Never a classifier from one provider paired with a chat model from another.
    assert all(a == b for a, b in seen)
    assert use_case.llm_mode == "ollama"


def test_switcher_rejects_unknown_provider_and_missing_key(settings, factory):
    switcher = create_app(settings, llm_transport_factory=factory).state.llm_switcher
    with pytest.raises(ConfigurationError):
        switcher.switch("fake", None, source="dashboard")
    with pytest.raises(ConfigurationError):
        switcher.switch("openai", None, source="dashboard")
    with pytest.raises(LlmCheckFailed):
        switcher.switch("openai", BAD_KEY, source="dashboard")


# ---- Ollama provider at startup ----------------------------------------------------------


def test_ollama_provider_builds_without_key_and_without_network():
    pipeline = build_pipeline(provider="ollama", api_key=None)
    assert type(pipeline.chat._classifier._transport).__name__ == "OllamaTransport"
    assert type(pipeline.chat._chat_model._transport).__name__ == "OllamaTransport"
    assert pipeline.chat._chat_model._transport._model == "llama3.1:8b"
    assert pipeline.chat.llm_mode == "ollama"


def test_app_starts_with_ollama_provider_without_any_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from app.main import create_app as real_create_app

    settings = Settings(
        _env_file=None,
        customer_token_1=SecretStr("c1"),
        customer_token_2=SecretStr("c2"),
        admin_token=SecretStr("a"),
        llm_provider="ollama",
    )
    app = real_create_app(settings)
    assert app.state.llm_switcher.status.provider == "ollama"
    assert app.state.llm_switcher.status.key_configured is False


class _FakeOllamaClient:
    def __init__(self, content):
        self.kwargs = None
        self._content = content
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.kwargs = kwargs
        if isinstance(self._content, Exception):
            raise self._content
        message = SimpleNamespace(content=self._content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)] if self._content is not None else [])


def test_ollama_transport_sends_chat_completions_request():
    client = _FakeOllamaClient("allow")
    out = OllamaTransport("http://localhost:11434/v1", "llama3.1:8b", client=client).complete(
        system="SYS", user="USER", max_tokens=5, timeout=3
    )
    assert out == "allow"
    assert client.kwargs["model"] == "llama3.1:8b"
    assert client.kwargs["messages"] == [
        {"role": "system", "content": "SYS"},
        {"role": "user", "content": "USER"},
    ]
    assert client.kwargs["max_tokens"] == 5
    assert client.kwargs["timeout"] == 3


def test_ollama_transport_empty_choices_is_empty_text():
    assert OllamaTransport("u", "m", client=_FakeOllamaClient(None)).complete(
        system="s", user="u", max_tokens=5, timeout=1
    ) == ""


# ---- Groq provider -----------------------------------------------------------------------


def test_groq_needs_a_key():
    with pytest.raises(ConfigurationError, match="GROQ_API_KEY"):
        build_pipeline(provider="groq", api_key=None)


def test_groq_wires_groq_transport_with_default_models_without_network():
    pipeline = build_pipeline(provider="groq", api_key="gsk-dummy-not-real")
    cls_t = pipeline.chat._classifier._transport
    chat_t = pipeline.chat._chat_model._transport
    assert type(cls_t).__name__ == "GroqTransport"
    assert type(chat_t).__name__ == "GroqTransport"
    assert cls_t._model == "qwen/qwen3.8-27b"
    assert chat_t._model == "qwen/qwen3.8-27b"
    assert str(cls_t._client.base_url).startswith("https://api.groq.com/openai/v1")
    assert pipeline.chat.llm_mode == "groq"
    assert "gsk-dummy" not in pipeline.description


def test_groq_key_read_from_env_names(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk-from-env")
    settings = Settings(
        _env_file=None,
        customer_token_1=SecretStr("c1"),
        customer_token_2=SecretStr("c2"),
        admin_token=SecretStr("a"),
        llm_provider="groq",
    )
    assert settings.provider_api_key() == "gsk-from-env"
    assert "gsk-from-env" not in repr(settings)


def test_switch_to_groq_from_dashboard(client):
    res = _switch(client, {"provider": "groq", "apiKey": GOOD_KEY})
    assert res.status_code == 200
    assert res.json()["provider"] == "groq"
    assert res.json()["chatModel"] == "qwen/qwen3.8-27b"
    chat = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert chat.headers["X-Kaval-LLM-Mode"] == "groq"


def test_groq_transport_sends_key_and_chat_request():
    from app.infrastructure.llm.ollama_transport import GroqTransport

    client = _FakeOllamaClient("allow")
    out = GroqTransport("gsk-dummy", "llama-3.1-8b-instant", client=client).complete(
        system="S", user="U", max_tokens=5, timeout=2
    )
    assert out == "allow"
    assert client.kwargs["model"] == "llama-3.1-8b-instant"
    assert client.kwargs["max_tokens"] == 5


def test_ollama_down_fails_closed_with_503(settings):
    """Ollama unreachable -> the chat fails closed like any other provider."""
    from app.infrastructure.llm.llm_chat_model import LlmChatModel
    from app.infrastructure.safety.llm_classifier import LlmSafetyClassifier

    down = OllamaTransport("u", "m", client=_FakeOllamaClient(ConnectionError("refused")))
    client = TestClient(
        create_app(
            settings,
            classifier=LlmSafetyClassifier(down, 1),
            chat_model=LlmChatModel(down, 1),
        )
    )
    res = client.post("/v1/chat", json={"message": "what is my balance"}, headers=auth(CUSTOMER_1))
    assert res.status_code == 503
    assert "reply" not in res.json()
    assert Decision.ALLOW.value not in res.text
