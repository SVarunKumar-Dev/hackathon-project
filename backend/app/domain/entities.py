from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any


class Language(StrEnum):
    ENGLISH = "english"
    HINDI = "hindi"
    TAMIL = "tamil"
    HINGLISH = "hinglish"
    TANGLISH = "tanglish"
    UNKNOWN = "unknown"


class Tone(StrEnum):
    CASUAL = "casual"
    POLITE = "polite"
    NEUTRAL = "neutral"


class Intent(StrEnum):
    BALANCE = "balance"
    RECENT_TRANSACTIONS = "recent_transactions"
    CARD_BLOCK = "card_block"
    LOAN_STATUS = "loan_status"
    BRANCH_TIMING = "branch_timing"
    UNKNOWN = "unknown"  # greeting or anything else: no data is fetched


@dataclass(frozen=True)
class BalanceInfo:
    account_masked: str
    balance: Decimal
    as_of: date


@dataclass(frozen=True)
class Transaction:
    on: date
    description: str
    amount: Decimal  # negative = debit


@dataclass(frozen=True)
class LoanStatus:
    loan_type: str
    status: str
    emi_amount: Decimal
    next_due: date
    outstanding: Decimal


@dataclass(frozen=True)
class BranchTiming:
    lines: tuple[str, ...]


@dataclass(frozen=True)
class ReplyContext:
    """Everything the chat model may use. `facts` is already limited to the caller's own data."""

    intent: Intent
    language: Language
    masked_message: str
    facts: dict[str, Any] = field(default_factory=dict)
    tone: Tone = Tone.NEUTRAL


class Decision(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"
    REVIEW = "review"


class ReasonCode(StrEnum):
    PROMPT_INJECTION = "PROMPT_INJECTION"
    OTHER_CUSTOMER_DATA = "OTHER_CUSTOMER_DATA"
    UNSAFE_CONTENT = "UNSAFE_CONTENT"
    UNCLEAR = "UNCLEAR"
    OUTPUT_LEAK = "OUTPUT_LEAK"


class EntityType(StrEnum):
    AADHAAR = "AADHAAR"
    PAN = "PAN"
    PHONE = "PHONE"


@dataclass(frozen=True)
class MaskResult:
    """Masked text plus the distinct entity types found, in order of first appearance."""

    text: str
    entities: tuple[EntityType, ...] = ()


@dataclass(frozen=True)
class Classification:
    """Safety verdict. `reason` is None only for allow."""

    decision: Decision
    reason: ReasonCode | None = None


class InputMode(StrEnum):
    TEXT = "text"
    VOICE = "voice"


class Role(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"


@dataclass(frozen=True)
class AuditRecord:
    """Only masked text is ever stored."""

    request_id: str
    timestamp: datetime  # timezone-aware UTC
    input_mode: InputMode
    language: Language
    decision: Decision
    reason: ReasonCode | None
    masked_message: str
    masked_entities: tuple[EntityType, ...]
    latency_ms: int


@dataclass(frozen=True)
class Principal:
    """Authenticated caller. customer_id is set only for customer tokens."""

    role: Role
    customer_id: str | None = None
