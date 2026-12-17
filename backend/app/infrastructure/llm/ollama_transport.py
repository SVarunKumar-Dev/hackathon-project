from app.infrastructure.llm.transport import LlmTransport

# Ollama ignores the key, but the OpenAI SDK requires a non-empty value.
_PLACEHOLDER_KEY = "ollama"


class ChatCompletionsTransport(LlmTransport):
    """Any OpenAI-compatible Chat Completions endpoint (Groq, Ollama, ...).

    Uses the official `openai` SDK with a custom base URL. Only masked text is passed in.
    """

    def __init__(self, base_url: str, api_key: str, model: str, client=None) -> None:
        if client is None:
            import openai  # imported lazily so tests can run with a mocked client

            # max_retries=0: the single retry is done by complete_with_retry.
            client = openai.OpenAI(base_url=base_url, api_key=api_key, max_retries=0)
        self._client = client
        self._model = model

    def complete(self, *, system: str, user: str, max_tokens: int, timeout: float) -> str:
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_tokens=max_tokens,
            temperature=0,
            timeout=timeout,
        )
        if not response.choices:
            return ""
        return response.choices[0].message.content or ""


class OllamaTransport(ChatCompletionsTransport):
    """Local model served by Ollama. No cloud key is involved and the text never leaves the
    machine (unless the base URL points elsewhere)."""

    def __init__(self, base_url: str, model: str, client=None) -> None:
        super().__init__(base_url, _PLACEHOLDER_KEY, model, client)


class GroqTransport(ChatCompletionsTransport):
    """Groq's OpenAI-compatible API. Needs GROQ_API_KEY."""

    BASE_URL = "https://api.groq.com/openai/v1"

    def __init__(self, api_key: str, model: str, client=None) -> None:
        super().__init__(self.BASE_URL, api_key, model, client)
