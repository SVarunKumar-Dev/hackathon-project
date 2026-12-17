import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_error_handlers
from app.api.routes import audit, chat, health, llm, metrics
from app.config import Settings
from app.container import DEFAULT_MODELS, LlmStatus, LlmSwitcher, TransportFactory, build_pipeline
from app.domain.interfaces import AuditStore, BankRepository, ChatModel, SafetyClassifier

# uvicorn configures this logger, so the startup line is visible in the console.
_startup_log = logging.getLogger("uvicorn.error")


def create_app(
    settings: Settings | None = None,
    *,
    classifier: SafetyClassifier | None = None,
    chat_model: ChatModel | None = None,
    bank: BankRepository | None = None,
    audit_store: AuditStore | None = None,
    llm_transport_factory: TransportFactory | None = None,
) -> FastAPI:
    """The keyword arguments override the configured components (used by tests)."""
    settings = settings or Settings()  # fails closed if tokens are not configured
    pipeline = build_pipeline(  # fails closed if the provider key is missing
        provider=settings.llm_provider,
        api_key=settings.provider_api_key(),
        timeout_seconds=settings.llm_timeout_seconds,
        classifier_model=settings.classifier_model,
        chat_model_name=settings.chat_model,
        reasoning_effort=settings.openai_reasoning_effort,
        ollama_base_url=settings.ollama_base_url,
        classifier=classifier,
        chat_model=chat_model,
        bank=bank,
        audit_store=audit_store,
    )
    _startup_log.info("Kaval AI gateway: %s", pipeline.description)

    provider = settings.llm_provider
    default_cls, default_chat = DEFAULT_MODELS[provider]
    switcher = LlmSwitcher(
        pipeline.chat,
        status=LlmStatus(
            provider=provider,
            classifier_model=settings.classifier_model or default_cls,
            chat_model=settings.chat_model or default_chat,
            key_configured=bool(settings.provider_api_key()),
            source="env",
        ),
        timeout_seconds=settings.llm_timeout_seconds,
        reasoning_effort=settings.openai_reasoning_effort,
        ollama_base_url=settings.ollama_base_url,
        # KAVAL_CLASSIFIER_MODEL / KAVAL_CHAT_MODEL apply to the provider chosen in .env.
        model_overrides={provider: (settings.classifier_model, settings.chat_model)},
        transport_factory=llm_transport_factory,
    )

    app = FastAPI(
        title="Kaval AI Gateway",
        version="0.1.0",
        description=(
            "Safety gateway for Indian banking chatbots. Hackathon MVP, synthetic data only.\n\n"
            "Click **Authorize** and paste a demo token (without the `Bearer ` prefix). "
            "Customer tokens call `/v1/chat`; the admin token calls `/v1/audit`, `/v1/metrics` "
            "and `/v1/admin/llm`."
        ),
    )
    app.state.settings = settings
    app.state.chat_use_case = pipeline.chat
    app.state.audit_store = pipeline.audit_store
    app.state.llm_switcher = switcher

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(audit.router)
    app.include_router(metrics.router)
    app.include_router(llm.router)
    return app


def get_app() -> FastAPI:
    return create_app()


_app: FastAPI | None = None


def __getattr__(name: str) -> FastAPI:
    """Lets `uvicorn app.main:app` work without building the app at import time
    (importing this module in tests must not require environment configuration)."""
    global _app
    if name == "app":
        if _app is None:
            _app = create_app()
        return _app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
