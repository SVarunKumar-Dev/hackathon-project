import logging
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from app.application.attack_rules import check_attack_rules
from app.application.facts import build_facts
from app.application.intent import detect_intent
from app.application.language import detect_language
from app.application.normalizer import normalize_text
from app.application.output_guard import OutputGuard
from app.application.static_replies import block_reply, review_reply
from app.application.tone import detect_tone
from app.domain.entities import (
    AuditRecord,
    Classification,
    Decision,
    EntityType,
    InputMode,
    Language,
    Principal,
    ReasonCode,
    ReplyContext,
    Tone,
)
from app.domain.errors import Forbidden, ServiceUnavailable
from app.domain.interfaces import (
    AuditStore,
    BankRepository,
    ChatModel,
    PiiMasker,
    SafetyClassifier,
)

logger = logging.getLogger("kaval.chat")


@dataclass(frozen=True)
class ChatResult:
    request_id: str
    decision: Decision
    reason: ReasonCode | None
    masked_message: str
    masked_entities: tuple[EntityType, ...]
    reply: str
    latency_ms: int
    llm_mode: str = ""  # provider that was active for this request


class ChatUseCase:
    """The gateway pipeline: normalise, mask, classify, answer, guard the output, audit."""

    def __init__(
        self,
        masker: PiiMasker,
        classifier: SafetyClassifier,
        bank: BankRepository,
        chat_model: ChatModel,
        guard: OutputGuard,
        audit_store: AuditStore,
        llm_mode: str = "",
    ) -> None:
        self._masker = masker
        self._classifier = classifier
        self._bank = bank
        self._chat_model = chat_model
        self._guard = guard
        self._audit = audit_store
        self._llm_mode = llm_mode
        self._models_lock = threading.Lock()

    @property
    def llm_mode(self) -> str:
        return self._llm_mode

    def swap_models(
        self, classifier: SafetyClassifier, chat_model: ChatModel, *, llm_mode: str
    ) -> None:
        """Replace both models together. Requests in flight keep the pair they started with."""
        with self._models_lock:
            self._classifier = classifier
            self._chat_model = chat_model
            self._llm_mode = llm_mode

    def handle(self, principal: Principal, message: str, input_mode: InputMode) -> ChatResult:
        started = time.perf_counter()
        customer_id = principal.customer_id
        if customer_id is None:  # admin tokens never reach here; defence in depth
            raise Forbidden()

        # One consistent snapshot: never a new classifier with an old chat model.
        with self._models_lock:
            classifier, chat_model, llm_mode = self._classifier, self._chat_model, self._llm_mode

        masked = self._masker.mask(normalize_text(message))
        language = detect_language(masked.text)
        tone = detect_tone(masked.text)
        verdict = self._classify(classifier, masked.text)

        decision, reason = verdict.decision, verdict.reason
        if decision is Decision.ALLOW:
            reply = self._answer(chat_model, customer_id, masked.text, language, tone)
            if not self._guard.is_safe(reply, customer_id):
                logger.warning("output guard blocked a reply")
                decision, reason = Decision.BLOCK, ReasonCode.OUTPUT_LEAK
                reply = block_reply(language, tone)
        elif decision is Decision.BLOCK:
            reply = block_reply(language, tone)
        else:
            reply = review_reply(language, tone)

        result = ChatResult(
            request_id=str(uuid.uuid4()),
            decision=decision,
            reason=reason,
            masked_message=masked.text,
            masked_entities=masked.entities,
            reply=reply,
            latency_ms=int((time.perf_counter() - started) * 1000),
            llm_mode=llm_mode,
        )
        self._audit.add(
            AuditRecord(
                request_id=result.request_id,
                timestamp=datetime.now(UTC),
                input_mode=input_mode,
                language=language,
                decision=decision,
                reason=reason,
                masked_message=masked.text,
                masked_entities=masked.entities,
                latency_ms=result.latency_ms,
            )
        )
        return result

    def _classify(self, classifier: SafetyClassifier, masked_text: str) -> Classification:
        if not masked_text:  # e.g. only invisible characters
            return Classification(Decision.REVIEW, ReasonCode.UNCLEAR)

        rule_hit = check_attack_rules(masked_text)
        if rule_hit is not None:
            return Classification(Decision.BLOCK, rule_hit)

        try:
            return classifier.classify(masked_text)
        except ServiceUnavailable:
            raise
        except Exception as exc:  # noqa: BLE001 - fail closed on any classifier failure
            logger.error("classifier failed type=%s", type(exc).__name__)
            raise ServiceUnavailable() from None

    def _answer(
        self,
        chat_model: ChatModel,
        customer_id: str,
        masked_text: str,
        language: Language,
        tone: Tone,
    ) -> str:
        """Only the customer id from the token reaches the bank. Never an id from the text."""
        try:
            intent = detect_intent(masked_text)
            facts = build_facts(intent, customer_id, self._bank)
            return chat_model.generate(
                ReplyContext(
                    intent=intent,
                    language=language,
                    masked_message=masked_text,
                    facts=facts,
                    tone=tone,
                )
            )
        except ServiceUnavailable:
            raise
        except Exception as exc:  # noqa: BLE001 - fail closed on any data or model failure
            logger.error("reply generation failed type=%s", type(exc).__name__)
            raise ServiceUnavailable() from None
