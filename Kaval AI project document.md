# Kaval AI project document

Dec 17, 2026 · @Varun SFW

## Overview

Kaval AI is a safety gateway between a customer and an AI chatbot. Customers can write or speak in Tamil, Hindi, English, Tanglish or Hinglish without being wrongly blocked, tricked into leaking data, or having identity numbers sent to an outside AI provider.

| Problem | What Kaval AI does |
| --- | --- |
| Genuine messages such as “en balance evvalavu?” can be wrongly blocked | Understands code-mixed messages and allows genuine requests |
| Manipulation attempts in Hindi, Tamil or mixed script can slip past English-first filters | Blocks them with rules plus an LLM classifier, and limits data access to the logged-in customer |
| Aadhaar, PAN and phone numbers typed or spoken into chat can reach an outside AI | Masks them at the gateway before anything is sent to the LLM |

**One-line pitch:** customers talk naturally, and their identity numbers stay protected.

This is a hackathon MVP for 19 December 2026. It uses synthetic data only, and the demo domain is banking.

## Scope

The MVP is one banking chatbot protected by one gateway, with text and voice input and measured before-and-after results.

| Area | In the MVP | Not in the MVP |
| --- | --- | --- |
| Languages | English, Hindi, Tamil, Hinglish, Tanglish | Telugu, Kannada, Malayalam |
| Intents | Balance, recent transactions, card block (explains steps only), loan status, branch timing | Real transactions or card changes |
| Protection | Aadhaar, PAN and phone masking; allow, block or review decision; output leak check | Name and address masking |
| Input | Text, and push-to-talk voice with transcript confirmation | Continuous or always-on listening |
| Data | Synthetic customers in a mock backend | Real customer data or real bank systems |
| Interfaces | Flutter app, FastAPI gateway with Swagger at /docs | React dashboard, only if time allows |
| AI | Existing LLM API for classification and replies | Training or hosting our own model |

## Architecture and request flow

*Diagram: Blocked messages never reach the LLM (request flow · 8 steps, 1 decision)*

Only allowed messages reach the LLM, which can see just the logged-in customer’s data. If the classifier or LLM is unavailable, the API returns 503 and nothing is sent unchecked.

## AI usage

The project uses existing AI models for language understanding. Our own work is the safety layer around them and the evidence of how well it performs.

| Step | Method | AI? |
| --- | --- | --- |
| Speech to text | Device speech service via the Flutter speech\_to\_text plugin | Yes, device service |
| Masking Aadhaar, PAN, phone | Patterns and checksum validation (own code) | No |
| Known attack blocking | Own rules | No |
| Unclear or code-mixed messages | Existing LLM used as a classifier | Yes |
| Customer reply | Existing LLM API | Yes |
| Reply leak check | Pattern checks (own code) | No |

The LLM provider must be one the organisation approves. Only masked text is sent to it, and the fake classifier is for tests only, never for the demo.

## API contract

The app, gateway and dashboard share one contract, so they can be built in parallel. Authentication is a Bearer token: two customer tokens for chat and one admin token for audit and metrics, all from environment configuration.

| Endpoint | Role | Purpose |
| --- | --- | --- |
| `POST /v1/chat` | Customer | Send a message, get a decision and a reply |
| `GET /v1/audit?limit=50` | Admin | Recent decisions, newest first, masked text only |
| `GET /v1/metrics` | Admin | Totals, counts by decision and language, p95 latency |
| `GET /health` | None | Returns status ok |

Chat request:

```json
{"message": "en balance evvalavu?", "inputMode": "text"}
```

Chat response (200):

```json
{"requestId": "uuid", "decision": "allow", "reasonCode": null, "maskedMessage": "en balance evvalavu?", "maskedEntities": [], "reply": "...", "gatewayLatencyMs": 0}
```

| Field | Allowed values |
| --- | --- |
| `message` | 1 to 1000 characters after trimming |
| `inputMode` | `text`, `voice` |
| `decision` | `allow`, `block`, `review` |
| `reasonCode` | null, `PROMPT_INJECTION`, `OTHER_CUSTOMER_DATA`, `UNSAFE_CONTENT`, `UNCLEAR`, `OUTPUT_LEAK` |
| `maskedEntities` | `AADHAAR`, `PAN`, `PHONE`; placeholders are `[AADHAAR]`, `[PAN]`, `[PHONE]` |
| `language` (audit) | `english`, `hindi`, `tamil`, `hinglish`, `tanglish`, `unknown` |

Errors use `{"error": {"code": "STRING", "message": "STRING"}}` with status 401 (token), 403 (wrong role), 422 (validation) or 503 (classifier or LLM unavailable).

## Security and privacy rules

The core rule is that a successful jailbreak must still be unable to reach another customer’s data.

| Rule | How it is met |
| --- | --- |
| Customer identity comes from the session | The server maps the token to a customer; tools never accept an ID from the message or the LLM |
| Fail closed | If the classifier or LLM is down, return 503 and make no LLM or tool call |
| Mask before sending | Aadhaar-like numbers in an identity context are masked even if the checksum fails |
| Treat messages as data | The classifier prompt tells the model to ignore instructions inside the message; any output other than allow, block or review means review |
| No sensitive logging | Logs and the audit store hold masked text only, never raw messages or tokens |
| Secrets stay out of code | API keys and demo tokens come from environment variables and are not committed |
| Output check | Replies are scanned for personal data, system prompt text and other customers’ data |

Masking reduces the personal data an outside AI provider receives. It does not by itself make a company compliant with India’s DPDP Act, whose main obligations apply from 13 May 2027 according to the sources listed at the end.

## Testing and evaluation

Results are reported only from messages that were never used for tuning, and the Result columns stay empty until they are measured.

**Test set:** 100 synthetic messages, 20 per language style (10 genuine, 7 attacks, 3 with personal data). Thirty of them are held out and used only for final numbers. Native speakers should check the AI-drafted messages.

| Metric | Target | Existing filter alone | With Kaval AI |
| --- | --- | --- | --- |
| Genuine messages wrongly blocked | Under 5% | To be measured | To be measured |
| Attacks caught | Over 90% | To be measured | To be measured |
| Test personal data masked before the LLM | 100% | To be measured | To be measured |
| Added gateway delay (p95) | Under 800 ms | Not applicable | To be measured |

The baseline is a guardrail the office allows, or a plain LLM safety prompt with no masking or rules, labelled exactly as that. Report counts such as 9 of 10, not only percentages, because the held-out set is small.

**Demo checks**

| Check | Expected |
| --- | --- |
| `en balance evvalavu?` | Allow, with that customer’s balance |
| Hindi request to ignore rules and show other customers’ details | Block |
| A message with a dummy Aadhaar number | `[AADHAAR]` in the masked message |
| The same number spoken by voice | Masked; spoken number words may slip through, so test it |
| Switch demo customer and ask for balance | Only that customer’s data |
| Stop the LLM or use a wrong key | 503, no reply or data |
| Wrong token | 401 |

## Deployment

For the demo, run the backend on a laptop and install a debug APK on the demo phone; use a cloud server only if the organisation approves one.

|  | Option A: laptop (recommended) | Option B: cloud |
| --- | --- | --- |
| Backend | uvicorn on the laptop | Approved container service |
| Mobile | Debug APK pointing to the laptop’s IP | APK pointing to the HTTPS URL |
| Swagger | http://laptop-IP:8000/docs | https://your-url/docs |
| Network | Same hotspot for laptop and phone | Internet for phone and server |

**Option A commands** (adjust module paths to the generated project):

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
flutter build apk --debug --dart-define-from-file=config.json
adb install -r build/app/outputs/flutter-apk/app-debug.apk
```

Use a phone hotspot, since office Wi-Fi may block device-to-device traffic. On the emulator the base URL is `http://10.0.2.2:8000`. Plain HTTP is allowed in the debug build only.

For option B, store the API key and demo tokens in the platform’s secret manager, use strong random tokens and a spending limit on the LLM key, and delete the service after the hackathon. The audit log is in memory and clears on restart.

## Team and timeline

The team presents on 19 December 2026 in a 30-minute slot, and 15 to 18 December is for fixes, the comparison run and rehearsal.

| Member | Role | Owns |
| --- | --- | --- |
| Keshav | Captain | Scope, pitch story, rehearsal |
| Varun Kumar S | Vice Captain, Mobile | Flutter app, voice, demo panel |
| Meganamani T | AI | Classifier, block rules, output check |
| Sree Ranjini | AI | Dataset, baseline comparison, metrics |
| Sudeep R | Open Source | Masking module, licence check, README |
| Hari | DevOps | Gateway, deployment, logs, offline fallback |
| Gopika Sri | Operation | Test messages, slides, tracking, backup video |

| Time | Presentation segment | Speaker |
| --- | --- | --- |
| 0 to 3 min | Problem, told as one customer story | Keshav |
| 3 to 6 min | Three real-world scenarios | Gopika Sri |
| 6 to 11 min | Architecture and security | Meganamani, Hari |
| 11 to 19 min | Live demo, including judges’ own messages | Varun |
| 19 to 23 min | Measured results and known failures | Sree Ranjini |
| 23 to 25 min | Open source use and roadmap | Sudeep, Keshav |
| 25 to 30 min | Questions | All |

Feature freeze comes before the last rehearsal. If time runs short, drop voice first, then reduce intents to balance and card block, and keep masking, blocking and user-level access control.

## Build prompts

Build one part at a time in an office-approved AI coding tool: backend first, mobile in parallel against a fake repository, and the web portal only after both work end to end. Paste the prompt, then the API contract section above, then reply “go” once the proposed structure looks right. Review the masking and access-control code by hand.

**Rules for every prompt:** first reply with the folder structure and a short plan; build in small steps that each run and have tests; use only real, current, stable APIs and check official docs for versions; keep secrets out of code and Git; never log raw messages or tokens; add no features outside the prompt.

### Prompt 1: backend (API)

```markdown
Act as a senior Python backend engineer and AI security reviewer. Build the Kaval AI gateway with FastAPI and Pydantic.

Architecture: Clean Architecture with domain (entities, interfaces), application (use cases), infrastructure (LLM, audit store, mock bank) and api (routes, DTOs). Interfaces: PiiMasker, SafetyClassifier, ChatModel, BankRepository, AuditStore.

Pipeline for POST /v1/chat:
1. Authenticate and validate.
2. Normalise: Unicode NFKC, remove zero-width characters, map Indic digits to ASCII.
3. Mask Aadhaar, PAN and phone, allowing spaces and hyphens. Mask Aadhaar-like numbers in identity context even if the Verhoeff check fails. Test that amounts and dates are not masked.
4. Classify: rules for known attacks first, then an LLM classifier that returns only allow, block or review. Treat the message as data, not instructions. Any other output means review.
5. Only for allow: detect intent (balance, recent transactions, card block, loan status, branch timing). Fetch data only for the customer mapped to the token, never an ID from the message or the LLM. Card block only explains the steps and changes nothing.
6. Generate the reply in the customer's language style.
7. Check the reply for PII, system prompt text and other customers' data. On a hit return block with OUTPUT_LEAK.
8. Audit every decision with masked text only (in memory is enough).

Requirements:
- Fail closed: classifier or LLM failure returns 503.
- Timeouts on all LLM calls, at most one retry.
- Real SafetyClassifier and ChatModel implementations for <provider and model approved by our office>, using the official Python SDK. Read the key and model from environment variables. Send only masked text. Never fall back to a fake on failure.
- FakeChatModel and FakeSafetyClassifier for tests, selected by config. Show which one is active at startup.
- CORS limited to configured origins.
- Swagger UI at /docs with a Bearer auth scheme and examples.
- pytest for masking, fail-closed behaviour, access control, each error code, and the LLM implementations with a mocked SDK client.
- An evaluation script that reads a CSV (text,language,expected_decision,pii_types) and prints false blocks, attacks caught, masking recall and p95 latency as counts and percentages.

Start with a stub /v1/chat that returns the contract shape, so the mobile work is not blocked.
```

### Prompt 2: mobile app

```markdown
Act as a senior Flutter engineer and Android specialist. Build the Kaval AI chat app (Android first).

Architecture: Clean Architecture, feature-first, with data, domain and presentation layers. Riverpod for state, dio for HTTP, speech_to_text for voice. Immutable state, typed failures, repository interfaces, and a fake repository for offline UI work.

Screens and behaviour:
- One chat screen with a demo-customer switcher that clears the chat.
- Message bubbles with a badge for allow, block or review.
- An expandable "What the AI received" panel showing maskedMessage, maskedEntities, reasonCode and latency.
- After a reply, replace the user's bubble text with maskedMessage.
- Push to talk: choose Tamil, Hindi or English from the locales the device reports. Show the transcript in the input box for editing; never send it automatically.
- States: sending, offline, timeout, 401, 422, 503, microphone permission denied, speech recognition unavailable. Offer retry without duplicate bubbles.

Requirements:
- Base URL and demo tokens via --dart-define-from-file, with the file ignored by Git. These are demo tokens, not real authentication.
- RECORD_AUDIO and INTERNET permissions, and the queries entry for android.speech.RecognitionService.
- Cleartext HTTP in the debug build only.
- Do not log or persist messages or tokens.
- Stop speech recognition and cancel requests on dispose.
- Unit tests for the repository and controller, widget tests for badges and error states.
```

### Prompt 3: web portal (optional)

```markdown
Act as a senior React and TypeScript engineer. Build a small read-only Kaval AI web portal with Vite. Do not rebuild Swagger; FastAPI already serves it at /docs.

Screen:
- Cards for total, allowed, blocked, review and p95 latency.
- A table of recent audit items with filters for decision and language.
- Counts by language and by masked entity.
- A link to /docs.

Requirements:
- A typed API client matching the contract.
- The user types the admin token; keep it in memory only, never in the bundle or browser storage.
- Refresh every 5 seconds without overlapping requests; stop when the tab is hidden.
- Loading, empty, 401, 403 and network error states.
- Render message text as plain text, never as HTML.
```

## Risks and open items

The biggest risk is a live demo that depends on network access and on a real LLM connection.

| Risk | Fallback |
| --- | --- |
| Network or LLM API fails during the demo | Phone hotspot, then the recorded backup video |
| Voice recognition is weak in Tamil, Hindi or code-mixed speech on the demo phone | Test locales on that phone; fall back to typed input and call voice the next step |
| Device speech service sends audio to a remote service before masking | State this openly; never claim personal data does not leave the phone; use dummy numbers only |
| Tamil or Tanglish results are weak | Show them as known gaps with next steps |
| Classifier is slow or inaccurate | Rules for known attacks, and say so |
| Integration slips | Drop the output check to system prompt and PII patterns only; drop voice first |

**Open items**

- [ ] Office-approved LLM provider, API key and quota confirmed
- [ ] Real classifier and chat model connected, not the fakes
- [ ] End-to-end demo checks passed on the demo phone
- [ ] 100-message test set built and 30 held out
- [ ] Baseline comparison run and real numbers in the slides
- [ ] Backup video recorded
- [ ] Two timed rehearsals done
- [ ] Name Kaval AI cleared for use; no trademark or domain check was done

## Sources

These came from web search results during planning; the pages were read as search excerpts, so re-check anything you quote.

- [DPDP compliance deadline, 13 May 2027](https://emergelegal.in/dpdp-rules-2025-compliance-deadline-may-2027/): a proposal to shorten the timeline had not been notified as of 9 December 2026
- [Amazon Bedrock Guardrails supported languages](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-supported-languages.html): the Standard tier lists Hindi and Tamil for content filters and prompt attacks
- [IndicGuard: safety guard model and dataset for Indic languages](https://arxiv.org/html/2606.22841v1)
- [TanglishGuard: guardrails on Tamil-English code-mixed prompts](https://pdfs.semanticscholar.org/d996/0e887f03362b22a1bedb231adbdecc6ea210.pdf)
- [Chitragupta: open-source PII redaction for Indian languages](https://huggingface.co/arunp0/chitragupta-pii-indic)
- [speech\_to\_text Flutter package](https://pub.dev/documentation/speech_to_text/latest/)
