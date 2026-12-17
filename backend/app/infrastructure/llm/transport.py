import logging
from abc import ABC, abstractmethod

from app.domain.errors import ServiceUnavailable

logger = logging.getLogger("kaval.llm")


class LlmTransport(ABC):
    """Minimal text-in, text-out LLM call. The Anthropic adapter implements this (step 7)."""

    @abstractmethod
    def complete(self, *, system: str, user: str, max_tokens: int, timeout: float) -> str:
        """Return the model text. Must honour `timeout` (seconds); may raise any exception."""


def complete_with_retry(
    transport: LlmTransport,
    *,
    system: str,
    user: str,
    max_tokens: int,
    timeout: float,
    retries: int = 1,
) -> str:
    """Call the LLM with a per-call timeout and at most `retries` extra attempts.

    Any failure after the last attempt becomes ServiceUnavailable (fail closed).
    Only the exception type is logged: messages could contain user text.
    """
    attempts = 1 + min(retries, 1)  # hard cap: at most one retry
    for attempt in range(1, attempts + 1):
        try:
            return transport.complete(
                system=system, user=user, max_tokens=max_tokens, timeout=timeout
            )
        except Exception as exc:  # noqa: BLE001 - every failure must fail closed
            logger.warning("llm call failed attempt=%d type=%s", attempt, type(exc).__name__)
    raise ServiceUnavailable() from None
