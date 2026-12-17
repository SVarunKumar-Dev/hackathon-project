from typing import Literal

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Provider = Literal["openai", "anthropic", "groq", "ollama"]
# Providers that need an API key. "ollama" is a local model server and needs none.
KEYED_PROVIDERS: tuple[str, ...] = ("openai", "anthropic", "groq")
ReasoningEffort = Literal["", "none", "minimal", "low", "medium", "high"]


class Settings(BaseSettings):
    """Runtime configuration. Tokens and the provider key have no defaults, so startup
    fails closed if they are unset. There is no fake/offline mode at runtime."""

    model_config = SettingsConfigDict(env_prefix="KAVAL_", env_file=".env", extra="ignore")

    customer_token_1: SecretStr
    customer_token_2: SecretStr
    admin_token: SecretStr

    # Comma-separated origins; empty means no cross-origin access.
    cors_origins: str = ""

    llm_provider: Provider = "openai"
    llm_timeout_seconds: float = Field(default=8.0, gt=0, le=60)
    openai_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("OPENAI_API_KEY", "KAVAL_OPENAI_API_KEY")
    )
    anthropic_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("ANTHROPIC_API_KEY", "KAVAL_ANTHROPIC_API_KEY")
    )
    groq_api_key: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("GROQ_API_KEY", "KAVAL_GROQ_API_KEY")
    )
    # Empty means the provider default (see app.container.DEFAULT_MODELS).
    classifier_model: str = ""
    chat_model: str = ""
    # OpenAI only. "none" keeps latency low; "" sends no reasoning setting.
    openai_reasoning_effort: ReasoningEffort = "none"
    # Local Ollama server (OpenAI-compatible endpoint). Used when the provider is "ollama".
    ollama_base_url: str = "http://localhost:11434/v1"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def api_key_for(self, provider: str) -> str | None:
        """Key from the environment for `provider`. None for ollama or when unset."""
        secret = {
            "openai": self.openai_api_key,
            "anthropic": self.anthropic_api_key,
            "groq": self.groq_api_key,
        }.get(provider)
        return secret.get_secret_value() if secret else None

    def provider_api_key(self) -> str | None:
        return self.api_key_for(self.llm_provider)
