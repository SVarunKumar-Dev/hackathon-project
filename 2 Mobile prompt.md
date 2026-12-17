# Mobile app prompt

Act as a senior Flutter engineer and Android specialist. Build the Kaval AI chat app (Android first).

## Architecture
Clean Architecture, feature-first: `data`, `domain`, `presentation`. Riverpod for state, `dio` for HTTP, `speech_to_text` for voice. Immutable state, typed failures, repository interfaces, a fake repository for offline UI work.

## Screens and behaviour
- One chat screen with a demo-customer switcher that clears the chat.
- Message bubbles with a badge for allow, block or review.
- Expandable "What the AI received" panel: `maskedMessage`, `maskedEntities`, `reasonCode`, latency.
- After a reply, replace the user's bubble text with `maskedMessage`.
- Push to talk: choose Tamil, Hindi or English from the locales the device reports. Show the transcript in the input box for editing; never send it automatically.
- States: sending, offline, timeout, 401, 422, 503, microphone permission denied, speech recognition unavailable. Offer retry without duplicate bubbles.

## Requirements
- Base URL and demo tokens via `--dart-define-from-file`, with the file ignored by Git. These are demo tokens, not real authentication.
- `RECORD_AUDIO` and `INTERNET` permissions, and the `<queries>` entry for `android.speech.RecognitionService`.
- Cleartext HTTP in the debug build only.
- Do not log or persist messages or tokens.
- Stop speech recognition and cancel requests on dispose.
- Unit tests for the repository and controller, widget tests for badges and error states.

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
