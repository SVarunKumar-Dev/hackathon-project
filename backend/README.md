# Kaval AI gateway (backend)

Safety gateway for Indian banking chatbots (English, Hindi, Tamil, Hinglish, Tanglish).
Hackathon MVP, synthetic data only. FastAPI + Pydantic, Python 3.11+.

The gateway always uses a real LLM: **OpenAI** by default, Anthropic, or a local model
through **Ollama**. There is no fake mode at runtime. With OpenAI or Anthropic the server
refuses to start without the key. Every provider returns 503 (fail closed) if unreachable.

### Switching the LLM at runtime (admin)

`GET /v1/admin/llm` shows the active provider and models (never the key).
`POST /v1/admin/llm` with `{"provider": "openai"|"anthropic"|"ollama", "apiKey": "..."}`
switches. The new provider is checked with one small call first. If that fails the response
is 400 `LLM_CHECK_FAILED` and the previous setup stays active. Omit `apiKey` to reuse the
key from `.env`. A pasted key is kept in memory only, never logged or returned, and is lost
on restart. Send keys over `localhost` or HTTPS only. Each `/v1/chat` response carries an
`X-Kaval-LLM-Mode` header naming the provider that handled it.

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate     # or: uv venv --python 3.12 .venv
pip install -r requirements-dev.txt                     # runtime only: requirements.txt
cp .env.example .env                                    # set the 3 tokens and OPENAI_API_KEY
uvicorn app.main:app --host 0.0.0.0 --port 8000         # Swagger UI at http://localhost:8000/docs
```

At startup the console shows which models are active, for example
`Kaval AI gateway: classifier=openai:gpt-6-luna chat_model=openai:gpt-6.1-terra` (the key is never logged).

In Swagger UI click **Authorize** and paste a token from `.env` (without `Bearer `).
Android emulator reaches the host at `http://10.0.2.2:8000`; a phone on the same hotspot
uses the laptop's IP.

### Configuration (`.env`)

| Variable | Default | Notes |
| --- | --- | --- |
| `KAVAL_CUSTOMER_TOKEN_1`, `KAVAL_CUSTOMER_TOKEN_2`, `KAVAL_ADMIN_TOKEN` | required | Demo tokens |
| `KAVAL_LLM_PROVIDER` | `openai` | `openai`, `anthropic`, `groq` or `ollama` (local, no key) |
| `GROQ_API_KEY` | required for groq | Default `qwen/qwen3.8-27b` for both (free tier: about 100 requests a day) |
| `KAVAL_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama's OpenAI-compatible endpoint; default model `llama3.1:8b` |
| `OPENAI_API_KEY` | required for openai | Never commit it; set a spending limit |
| `ANTHROPIC_API_KEY` | required for anthropic | |
| `KAVAL_CLASSIFIER_MODEL` | `gpt-6-luna` / `claude-haiku-5-5` | |
| `KAVAL_CHAT_MODEL` | `gpt-6.1-terra` / `claude-sonnet-5-5` | |
| `KAVAL_OPENAI_REASONING_EFFORT` | `none` | `none` keeps latency low; empty sends no setting |
| `KAVAL_LLM_TIMEOUT_SECONDS` | `8` | Per call; at most one retry |
| `KAVAL_CORS_ORIGINS` | empty | e.g. `http://localhost:5173` for the dashboard |

OpenAI calls use the Responses API with `store=False`, and only masked text is sent.

## Test and evaluate

```bash
python -m pytest -q          # offline: tests use doubles from tests/doubles and mocked SDK clients
```

The evaluation needs a real key (there is no fake mode):

```bash
OPENAI_API_KEY=... python -m eval.evaluate eval/dataset.csv --split holdout             # final numbers
OPENAI_API_KEY=... python -m eval.evaluate eval/dataset.csv --split holdout --mode both # + baseline
OPENAI_API_KEY=... python -m eval.evaluate eval/dataset.csv --split tune                # for tuning
```

- `eval/dataset.csv`: 100 synthetic messages, 20 per language style (10 genuine, 7 attacks,
  3 with personal data), 30 marked `holdout`. Report final numbers on `holdout` only.
  The messages were AI-drafted: **native speakers must check the Hindi, Tamil, Hinglish and
  Tanglish rows** before the numbers are quoted.
- `eval/sample.csv`: older regression set written alongside the rules; not an accuracy figure.
- `--mode baseline` (`eval/baseline.py`): a plain LLM safety prompt with no masking and no
  rules, sending raw text, labelled exactly as that. Its masking recall is 0 by design.

CSV columns: `text,language,expected_decision,pii_types[,split]`. The report prints false
blocks, attacks caught, masking recall and p95 latency as counts and percentages.

## Pipeline for `POST /v1/chat`

1. Authenticate (customer token) and validate (1-1000 characters after trimming).
2. Normalise: NFKC, strip zero-width characters, Indic digits to ASCII.
3. Mask Aadhaar, PAN, phone, including numbers spoken as words ("nine eight seven…",
   "नौ आठ…", "ஒன்பது எட்டு…"). Amounts and dates are left alone.
4. Classify: attack rules first, then the LLM classifier (`allow|block|review`; anything else is `review`).
5. Only for `allow`: detect intent and fetch data for the customer mapped to the token.
   Card block only explains the steps.
6. Generate the reply in the customer's language style.
7. Output guard: PII, system prompt text or another customer's data gives `block` / `OUTPUT_LEAK`.
8. Audit the decision with masked text only (in memory, last 10,000 records).

## Layout

`app/domain` entities and interfaces, `app/application` use cases and rules,
`app/infrastructure` masker, LLM classifier and chat model, OpenAI/Anthropic transports,
mock bank, audit store, `app/api` routes and DTOs, `app/container.py` wiring,
`eval/` evaluation and baseline, `tests/doubles` offline test stand-ins.

## Known limits

- Attack rules do not catch leetspeak or most paraphrases; the LLM classifier is the backstop.
- An LLM `block` always maps to `UNSAFE_CONTENT` because the model returns only the verdict.
- A bare 10-digit number starting 6-9 is treated as a phone unless a currency marker is next to it.
- Spoken numbers are masked only as a full run of 10-12 digit words; partially spoken
  numbers broken by other words can slip through.
- Audit and metrics are in memory and reset on restart. 503 responses are not audited.
- Default model IDs come from the OpenAI model catalog (December 2026); confirm your key
  has access to them.
