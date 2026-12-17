from app.infrastructure.llm.transport import LlmTransport

# The Responses API rejects very small output limits; the classifier asks for one word,
# so a small floor is safe and keeps cost negligible.
_MIN_OUTPUT_TOKENS = 16


class OpenAITransport(LlmTransport):
    """OpenAI Responses API (official `openai` Python SDK).

    Only masked text is ever passed in. `store=False` asks OpenAI not to keep the
    response for later retrieval.
    """

    def __init__(
        self, api_key: str, model: str, reasoning_effort: str | None = "none", client=None
    ) -> None:
        if client is None:
            import openai  # imported lazily so tests can run with a mocked client

            # max_retries=0: the single retry is done by complete_with_retry.
            client = openai.OpenAI(api_key=api_key, max_retries=0)
        self._client = client
        self._model = model
        self._reasoning_effort = reasoning_effort or None

    def complete(self, *, system: str, user: str, max_tokens: int, timeout: float) -> str:
        kwargs = {
            "model": self._model,
            "instructions": system,
            "input": user,
            "max_output_tokens": max(max_tokens, _MIN_OUTPUT_TOKENS),
            "store": False,
            "timeout": timeout,
        }
        if self._reasoning_effort:
            kwargs["reasoning"] = {"effort": self._reasoning_effort}
        response = self._client.responses.create(**kwargs)
        return response.output_text or ""
