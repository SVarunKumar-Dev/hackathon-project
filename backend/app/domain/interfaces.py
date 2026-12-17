from abc import ABC, abstractmethod

from app.domain.entities import (
    AuditRecord,
    BalanceInfo,
    BranchTiming,
    Classification,
    LoanStatus,
    MaskResult,
    ReplyContext,
    Transaction,
)


class PiiMasker(ABC):
    @abstractmethod
    def mask(self, text: str) -> MaskResult:
        """Replace Aadhaar, PAN and phone numbers with placeholders.

        Expects text already passed through the normaliser.
        """


class SafetyClassifier(ABC):
    @abstractmethod
    def classify(self, masked_text: str) -> Classification:
        """Classify an already-masked message as allow, block or review.

        Must raise ServiceUnavailable if it cannot produce a verdict (fail closed).
        """


class ChatModel(ABC):
    @abstractmethod
    def generate(self, context: ReplyContext) -> str:
        """Write the customer reply from the given facts, in the customer's language style.

        Must raise ServiceUnavailable if it cannot produce a reply (fail closed).
        """


class BankRepository(ABC):
    """Read-only. Every method takes the customer id from the authenticated token."""

    @abstractmethod
    def get_balance(self, customer_id: str) -> BalanceInfo: ...

    @abstractmethod
    def get_recent_transactions(self, customer_id: str, limit: int = 5) -> list[Transaction]: ...

    @abstractmethod
    def get_loan_status(self, customer_id: str) -> LoanStatus | None: ...

    @abstractmethod
    def get_branch_timing(self) -> BranchTiming: ...

    @abstractmethod
    def other_customers_markers(self, customer_id: str) -> frozenset[str]:
        """Identifying strings (names, masked numbers, balances) of everyone else.

        Used only by the output guard to detect cross-customer leaks.
        """


class AuditStore(ABC):
    @abstractmethod
    def add(self, record: AuditRecord) -> None: ...

    @abstractmethod
    def recent(self, limit: int) -> list[AuditRecord]:
        """Newest first."""

    @abstractmethod
    def all(self) -> list[AuditRecord]: ...
