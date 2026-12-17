# Web dashboard prompt (optional: build only after backend and mobile work)

Act as a senior React and TypeScript engineer. Build a small read-only Kaval AI dashboard with Vite. Do not rebuild Swagger; FastAPI already serves it at `/docs`.

## Screen
- Cards: total, allowed, blocked, review, p95 latency.
- Table of recent audit items with filters for decision and language.
- Counts by language and by masked entity.
- Link to `/docs`.

## Requirements
- Typed API client matching the contract.
- The user types the admin token; keep it in memory only, never in the bundle or browser storage.
- Refresh every 5 seconds without overlapping requests; stop when the tab is hidden.
- Loading, empty, 401, 403 and network error states.
- Render message text as plain text, never as HTML.

## Shared contract (identical in all prompts; do not change it on your own)

Product: Kaval AI, a safety gateway for Indian banking chatbots (English, Hindi, Tamil, Hinglish, Tanglish). Hackathon MVP, synthetic data only.

Auth: `Authorization: Bearer <token>`. Demo tokens come from environment config: two customer tokens (chat) and one admin token (audit, metrics).

### POST /v1/chat (customer token)
Request: `{"message": "en balance evvalavu?", "inputMode": "text"}`
- `message`: 1-1000 characters after trimming. `inputMode`: `text` | `voice`.

Response 200:
```json
{"requestId":"uuid","decision":"allow","reasonCode":null,"maskedMessage":"en balance evvalavu?","maskedEntities":[],"reply":"...","gatewayLatencyMs":0}
```
- `decision`: `allow` | `block` | `review`
- `reasonCode`: null | `PROMPT_INJECTION` | `OTHER_CUSTOMER_DATA` | `UNSAFE_CONTENT` | `UNCLEAR` | `OUTPUT_LEAK`
- `maskedEntities`: any of `AADHAAR`, `PAN`, `PHONE`; placeholders in text are `[AADHAAR]`, `[PAN]`, `[PHONE]`

### GET /v1/audit?limit=50 (admin token), newest first
`{"items":[{"requestId":"uuid","timestamp":"ISO-8601 UTC","inputMode":"text","language":"tanglish","decision":"allow","reasonCode":null,"maskedMessage":"...","maskedEntities":[],"gatewayLatencyMs":0}]}`
- `language`: `english` | `hindi` | `tamil` | `hinglish` | `tanglish` | `unknown`

### GET /v1/metrics (admin token)
`{"total":0,"byDecision":{"allow":0,"block":0,"review":0},"byLanguage":{},"maskedEntityCounts":{},"p95LatencyMs":0}`

### GET /health
`{"status":"ok"}`

Errors: `{"error":{"code":"STRING","message":"STRING"}}` with 401 (token), 403 (wrong role), 422 (validation), 503 (classifier or LLM unavailable).

## How to work
- First reply with the folder structure and a short plan, then wait for my "go".
- Build in small steps that each run and have tests.
- Use only real, current, stable APIs and packages. Check the official docs for versions; if unsure, say so.
- No secrets in code or Git. Never log raw messages or tokens.
- Do not add features outside this prompt.
