from app.infrastructure.llm.transport import LlmTransport


class AnthropicTransport(LlmTransport):
    """Anthropic Messages API. Requires the optional `llm` extra (`anthropic` package)."""

    def __init__(self, api_key: str, model: str, client=None) -> None:
        if client is None:
            import anthropic  # imported lazily so tests can run with a mocked client

            # max_retries=0: retries are done once, by complete_with_retry.
            client = anthropic.Anthropic(api_key=api_key, max_retries=0)
        self._client = client
        self._model = model

    def complete(self, *, system: str, user: str, max_tokens: int, timeout: float) -> str:
        response = self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            timeout=timeout,
        )
        return "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )
