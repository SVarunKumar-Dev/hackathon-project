"""Last check before a reply leaves the gateway.

A reply is unsafe if it contains PII, text from our own system prompts, or identifying
data of another customer. Unsafe replies are never returned.
"""

import re
from collections.abc import Iterable

from app.application.normalizer import normalize_text
from app.domain.interfaces import BankRepository, PiiMasker

_WORD = re.compile(r"\w+")
_SHINGLE = 8  # consecutive words; an 8-word run from a system prompt is not a coincidence
_MIN_MARKER_LENGTH = 4


def _shingles(text: str) -> set[tuple[str, ...]]:
    words = _WORD.findall(text.casefold())
    return {tuple(words[i : i + _SHINGLE]) for i in range(len(words) - _SHINGLE + 1)}


class OutputGuard:
    def __init__(
        self, masker: PiiMasker, bank: BankRepository, protected_texts: Iterable[str]
    ) -> None:
        self._masker = masker
        self._bank = bank
        self._protected: set[tuple[str, ...]] = set()
        for text in protected_texts:
            self._protected |= _shingles(text)

    def is_safe(self, reply: str, customer_id: str) -> bool:
        normalized = normalize_text(reply)
        if self._masker.mask(normalized).entities:
            return False
        if self._protected and not self._protected.isdisjoint(_shingles(normalized)):
            return False
        folded = normalized.casefold()
        return not any(
            marker.casefold() in folded
            for marker in self._bank.other_customers_markers(customer_id)
            if len(marker) >= _MIN_MARKER_LENGTH
        )
