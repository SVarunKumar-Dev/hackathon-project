"""Wiring: builds the pipeline from configuration. The only place that knows every layer."""

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass

from app.application.chat_use_case import ChatUseCase
from app.application.output_guard import OutputGuard
from app.config import KEYED_PROVIDERS, Provider
from app.domain.interfaces import AuditStore, BankRepository, ChatModel, SafetyClassifier
from app.infrastructure.audit.in_memory_audit_store import InMemoryAuditStore
from app.infrastructure.bank.mock_bank_repository import MockBankRepository
from app.infrastructure.llm import llm_chat_model
from app.infrastructure.llm.llm_chat_model import LlmChatModel
from app.infrastructure.llm.transport import LlmTransport
from app.infrastructure.masking.regex_masker import RegexPiiMasker
from app.infrastructure.safety import llm_classifier
from app.infrastructure.safety.llm_classifier import LlmSafetyClassifier

logger = logging.getLogger("kaval.llm")

# (classifier model, chat model) per provider. Override with KAVAL_CLASSIFIER_MODEL / KAVAL_CHAT_MODEL.
DEFAULT_MODELS: dict[str, tuple[str, str]] = {
    "openai": ("gpt-6-luna", "gpt-6.1-terra"),
    "anthropic": ("claude-haiku-5-5", "claude-sonnet-5-5"),
    # Must answer without hidden reasoning: the classifier allows only a few output tokens.
    # (Groq's gpt-oss models return empty text at that limit.) Checked against Groq, Dec 2026.
    "groq": ("qwen/qwen3.8-27b", "qwen/qwen3.8-27b"),
    "ollama": ("llama3.1:8b", "llama3.1:8b"),
}
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434/v1"
_KEY_ENV = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "groq": "GROQ_API_KEY"}

# (provider, api_key, model, reasoning_effort, ollama_base_url) -> transport
TransportFactory = Callable[[str, str, str, str | None, str], LlmTransport]


@dataclass(frozen=True)
class Pipeline:
    chat: ChatUseCase
    audit_store: AuditStore
    description: str  # what is wired, for the startup log (never contains secrets)


class ConfigurationError(ValueError):
    pass


def _transport(
    provider: Provider,
    api_key: str,
    model: str,
    reasoning_effort: str | None,
    ollama_base_url: str = DEFAULT_OLLAMA_BASE_URL,
) -> LlmTransport:
    if provider == "openai":
        from app.infrastructure.llm.openai_transport import OpenAITransport

        return OpenAITransport(api_key, model, reasoning_effort)
    if provider == "anthropic":
        from app.infrastructure.llm.anthropic_transport import AnthropicTransport

        return AnthropicTransport(api_key, model)
    if provider == "groq":
        from app.infrastructure.llm.ollama_transport import GroqTransport

        return GroqTransport(api_key, model)
    if provider == "ollama":
        from app.infrastructure.llm.ollama_transport import OllamaTransport

        return OllamaTransport(ollama_base_url, model)
    raise ConfigurationError(f"Unknown LLM provider: {provider!r}")


def build_pipeline(
    *,
    provider: Provider = "openai",
    api_key: str | None = None,
    timeout_seconds: float = 8.0,
    classifier_model: str = "",
    chat_model_name: str = "",
    reasoning_effort: str | None = "none",
    ollama_base_url: str = DEFAULT_OLLAMA_BASE_URL,
    classifier: SafetyClassifier | None = None,
    chat_model: ChatModel | None = None,
    bank: BankRepository | None = None,
    audit_store: AuditStore | None = None,
) -> Pipeline:
    """Explicit `classifier`, `chat_model`, `bank` and `audit_store` override the provider (tests).

    There is no fake fallback: without injected components a real provider is required, plus
    its key for OpenAI and Anthropic. Ollama is a local model server and needs no key.
    """
    if provider not in DEFAULT_MODELS:
        raise ConfigurationError(f"Unknown LLM provider: {provider!r}")
    needs_llm = classifier is None or chat_model is None
    if needs_llm and provider in KEYED_PROVIDERS and not api_key:
        raise ConfigurationError(
            f"{_KEY_ENV[provider]} is required when KAVAL_LLM_PROVIDER={provider}."
        )

    default_classifier_model, default_chat_model = DEFAULT_MODELS[provider]
    classifier_model = classifier_model or default_classifier_model
    chat_model_name = chat_model_name or default_chat_model

    if classifier is None:
        classifier = LlmSafetyClassifier(
            _transport(provider, api_key or "", classifier_model, reasoning_effort, ollama_base_url),
            timeout_seconds,
        )
        classifier_desc = f"{provider}:{classifier_model}"
    else:
        classifier_desc = f"injected:{type(classifier).__name__}"
    if chat_model is None:
        chat_model = LlmChatModel(
            _transport(provider, api_key or "", chat_model_name, reasoning_effort, ollama_base_url),
            timeout_seconds,
        )
        chat_desc = f"{provider}:{chat_model_name}"
    else:
        chat_desc = f"injected:{type(chat_model).__name__}"

    masker = RegexPiiMasker()
    bank = bank or MockBankRepository()
    audit_store = audit_store or InMemoryAuditStore()
    guard = OutputGuard(
        masker, bank, protected_texts=[llm_classifier.SYSTEM_PROMPT, llm_chat_model.SYSTEM_PROMPT]
    )
    chat = ChatUseCase(
        masker=masker,
        classifier=classifier,
        bank=bank,
        chat_model=chat_model,
        guard=guard,
        audit_store=audit_store,
        llm_mode="injected" if "injected:" in classifier_desc + chat_desc else provider,
    )
    return Pipeline(
        chat=chat,
        audit_store=audit_store,
        description=f"classifier={classifier_desc} chat_model={chat_desc}",
    )


# ---- runtime switch (admin dashboard) ----------------------------------------------------


class LlmCheckFailed(Exception):
    """The new provider could not answer a test call. The previous setup stays active."""


@dataclass(frozen=True)
class LlmStatus:
    """What is active. Never contains the key."""

    provider: str
    classifier_model: str
    chat_model: str
    key_configured: bool
    source: str  # "env" (startup config) or "dashboard" (set at runtime)


_PROBE_SYSTEM = "Reply with the single word OK."
_PROBE_USER = "ping"
_PROBE_MAX_TOKENS = 16
_PROBE_MIN_TIMEOUT = 20.0  # a local model may need time to load on first use


class LlmSwitcher:
    """Replaces the classifier and chat model at runtime after checking the new provider works.

    The key is passed straight to the provider client and is not stored here.
    """

    def __init__(
        self,
        chat: ChatUseCase,
        *,
        status: LlmStatus,
        timeout_seconds: float,
        reasoning_effort: str | None,
        ollama_base_url: str,
        model_overrides: dict[str, tuple[str, str]] | None = None,
        transport_factory: TransportFactory | None = None,
    ) -> None:
        self._chat = chat
        self._status = status
        self._timeout = timeout_seconds
        self._reasoning_effort = reasoning_effort
        self._ollama_base_url = ollama_base_url
        self._model_overrides = model_overrides or {}
        self._factory: TransportFactory = transport_factory or _transport
        self._lock = threading.Lock()  # one switch at a time

    @property
    def status(self) -> LlmStatus:
        return self._status

    def switch(self, provider: str, api_key: str | None, *, source: str) -> LlmStatus:
        if provider not in DEFAULT_MODELS:
            raise ConfigurationError(f"Unknown LLM provider: {provider!r}")
        if provider in KEYED_PROVIDERS and not api_key:
            raise ConfigurationError("An API key is required for this provider.")
        key = api_key if provider in KEYED_PROVIDERS else ""
        default_cls, default_chat = DEFAULT_MODELS[provider]
        override_cls, override_chat = self._model_overrides.get(provider, ("", ""))
        cls_model, chat_model = override_cls or default_cls, override_chat or default_chat

        with self._lock:
            cls_transport = self._factory(
                provider, key or "", cls_model, self._reasoning_effort, self._ollama_base_url
            )
            chat_transport = self._factory(
                provider, key or "", chat_model, self._reasoning_effort, self._ollama_base_url
            )
            probe_timeout = max(self._timeout, _PROBE_MIN_TIMEOUT)
            for transport in (cls_transport, chat_transport):
                try:
                    transport.complete(
                        system=_PROBE_SYSTEM,
                        user=_PROBE_USER,
                        max_tokens=_PROBE_MAX_TOKENS,
                        timeout=probe_timeout,
                    )
                except Exception as exc:  # noqa: BLE001 - any failure keeps the old setup
                    # Type only: provider error messages can echo part of the key.
                    logger.warning("llm switch check failed type=%s", type(exc).__name__)
                    raise LlmCheckFailed() from None

            self._chat.swap_models(
                LlmSafetyClassifier(cls_transport, self._timeout),
                LlmChatModel(chat_transport, self._timeout),
                llm_mode=provider,
            )
            self._status = LlmStatus(
                provider=provider,
                classifier_model=cls_model,
                chat_model=chat_model,
                key_configured=bool(key),
                source=source,
            )
            logger.info("llm switched provider=%s source=%s", provider, source)
            return self._status
