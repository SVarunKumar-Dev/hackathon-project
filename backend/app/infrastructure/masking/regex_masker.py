import re
from dataclasses import dataclass

from app.domain.entities import EntityType, MaskResult
from app.domain.interfaces import PiiMasker
from app.infrastructure.masking import verhoeff
from app.infrastructure.masking.spoken_digits import find_spoken_numbers

# Separators between digit groups: whitespace or hyphen.
_AADHAAR_RE = re.compile(r"(?<!\d)\d(?:[\s-]?\d){11}(?!\d)")
_PHONE_RE = re.compile(r"(?<!\d)(?:(?:\+|00)?91[\s-]?|0)?[6-9]\d(?:[\s-]?\d){8}(?!\d)")
_PAN_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{5}[\s-]?\d{4}[\s-]?[A-Za-z](?![A-Za-z0-9])")

_AADHAAR_KEYWORD = re.compile(r"aa?dh?aa?r|uidai|\buid\b|आधार|ஆதார", re.IGNORECASE)
_ACCOUNT_KEYWORD = re.compile(r"account|a/c|acct|खाता|खाते|கணக்கு", re.IGNORECASE)
_CURRENCY_BEFORE = re.compile(r"(?:₹|\brs\.?|\binr|rupees?|रु\.?|रुपये|ரூ\.?)\s*$", re.IGNORECASE)
_CURRENCY_AFTER = re.compile(r"\s*(?:rupees?\b|rs\b|inr\b|₹|रुपये|रुपए|ரூபாய்)", re.IGNORECASE)
_FOLLOWED_BY_GROUP = re.compile(r"[\s-]\d{4}(?!\d)")  # e.g. 16-digit card number
_YEAR = re.compile(r"(?:19|20)\d\d")

_BEFORE_WINDOW = 40
_AFTER_WINDOW = 25

# Lower number wins when candidate spans overlap.
_PRIORITY_SPOKEN = -1
_PRIORITY_AADHAAR_CONTEXT = 0
_PRIORITY_PHONE = 1
_PRIORITY_AADHAAR_CHECKSUM = 2
_PRIORITY_PAN = 3


@dataclass(frozen=True)
class _Span:
    start: int
    end: int
    entity: EntityType
    priority: int


def _digits(s: str) -> str:
    return "".join(c for c in s if c.isdigit())


def _is_amount(text: str, start: int, end: int) -> bool:
    return bool(
        _CURRENCY_BEFORE.search(text[max(0, start - 12) : start])
        or _CURRENCY_AFTER.match(text, end)
    )


class RegexPiiMasker(PiiMasker):
    """Masks Aadhaar, PAN and Indian phone numbers.

    Aadhaar: 12 digits (spaces/hyphens allowed). Masked when the Verhoeff checksum passes,
    or when an identity keyword (aadhaar, uid, आधार, ஆதார்...) is nearby, even if the
    checksum fails. A checksum-only match is skipped when it looks like an amount, a card
    number group, or follows an "account" keyword.

    Phone and Aadhaar numbers spoken as words (English, Hindi, Tamil, romanised or native
    script) are also masked; see spoken_digits.py.
    """

    def mask(self, text: str) -> MaskResult:
        spans = [
            *self._spoken(text),
            *self._aadhaar(text),
            *self._phones(text),
            *self._pans(text),
        ]

        accepted: list[_Span] = []
        for span in sorted(spans, key=lambda s: (s.priority, s.start)):
            if all(span.end <= a.start or span.start >= a.end for a in accepted):
                accepted.append(span)
        accepted.sort(key=lambda s: s.start)

        out: list[str] = []
        entities: list[EntityType] = []
        pos = 0
        for span in accepted:
            out.append(text[pos : span.start])
            out.append(f"[{span.entity.value}]")
            if span.entity not in entities:
                entities.append(span.entity)
            pos = span.end
        out.append(text[pos:])
        return MaskResult("".join(out), tuple(entities))

    def _aadhaar(self, text: str) -> list[_Span]:
        spans: list[_Span] = []
        for m in _AADHAAR_RE.finditer(text):
            start, end = m.span()
            before = text[max(0, start - _BEFORE_WINDOW) : start]
            after = text[end : end + _AFTER_WINDOW]
            if _AADHAAR_KEYWORD.search(before) or _AADHAAR_KEYWORD.search(after):
                spans.append(_Span(start, end, EntityType.AADHAAR, _PRIORITY_AADHAAR_CONTEXT))
                continue
            digits = _digits(m.group())
            if (
                digits[0] in "23456789"
                and verhoeff.is_valid(digits)
                and not _FOLLOWED_BY_GROUP.match(text, end)
                and not _ACCOUNT_KEYWORD.search(before[-25:])
                and not _is_amount(text, start, end)
            ):
                spans.append(_Span(start, end, EntityType.AADHAAR, _PRIORITY_AADHAAR_CHECKSUM))
        return spans

    def _spoken(self, text: str) -> list[_Span]:
        """Numbers spoken as words (voice transcripts), e.g. "nine eight seven ..."."""
        return [
            _Span(n.start, n.end, n.entity, _PRIORITY_SPOKEN) for n in find_spoken_numbers(text)
        ]

    def _phones(self, text: str) -> list[_Span]:
        return [
            _Span(m.start(), m.end(), EntityType.PHONE, _PRIORITY_PHONE)
            for m in _PHONE_RE.finditer(text)
            if not _is_amount(text, m.start(), m.end())
        ]

    def _pans(self, text: str) -> list[_Span]:
        spans: list[_Span] = []
        for m in _PAN_RE.finditer(text):
            raw = m.group()
            separated = any(c in " \t\n-" for c in raw)
            # "March 2024 a ..." is prose, not a PAN: skip separated, non-uppercase, year-like.
            if separated and not raw.isupper() and _YEAR.fullmatch(_digits(raw)):
                continue
            spans.append(_Span(m.start(), m.end(), EntityType.PAN, _PRIORITY_PAN))
        return spans
