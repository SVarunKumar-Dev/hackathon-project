import re
from dataclasses import dataclass

from app.domain.entities import EntityType, MaskResult
from app.domain.interfaces import PiiMasker
from app.infrastructure.masking import verhoeff
from app.infrastructure.masking.spoken_digits import find_spoken_numbers

# Separators between digit groups: whitespace, hyphen or en/em dash, dot, slash,
# underscore. At most one separator character between two digits.
_SEP = r"[\s\-‐-―./_]"
_AADHAAR_RE = re.compile(rf"(?<!\d)\d(?:{_SEP}?\d){{11}}(?!\d)")
# Virtual ID: a 16-digit stand-in for Aadhaar. Only masked next to a VID keyword,
# so a 16-digit card number is never reported as Aadhaar.
_VID_RE = re.compile(rf"(?<!\d)\d(?:{_SEP}?\d){{15}}(?!\d)")
# The first two digits must touch, so a date like "9-8-2025 10 30" is not a phone.
_PHONE_RE = re.compile(
    rf"(?<!\d)(?:\(?(?:\+|00)?91\)?{_SEP}?|0)?[6-9]\d(?:{_SEP}?\d){{8}}(?!\d)"
)
# Digit-by-digit with one repeated separator: "9 8 7 6 5 4 3 2 1 0", "9.8.7...".
_PHONE_SPACED_RE = re.compile(rf"(?<!\d)[6-9]({_SEP})\d(?:\1\d){{8}}(?!\d)")
# Landline: 0 + STD code (2-4 digits) + subscriber number, 11 digits in total.
_LANDLINE_RE = re.compile(
    rf"(?<!\d)\(?0[1-9]\d{{1,3}}\)?{_SEP}?\d{{3,4}}{_SEP}?\d{{3,4}}(?!\d)"
)
# PAN digit slots also accept look-alike letters (O for 0, I/l for 1); see _pans.
_PAN_RE = re.compile(
    rf"(?<![A-Za-z0-9])[A-Za-z]{{5}}{_SEP}?[0-9OIl]{{4}}{_SEP}?[A-Za-z](?![A-Za-z0-9])"
)
# Character-by-character with one repeated separator: "A B C D E 1 2 3 4 F".
_PAN_SPACED_RE = re.compile(
    rf"(?<![A-Za-z0-9])[A-Za-z]({_SEP})[A-Za-z](?:\1[A-Za-z]){{3}}(?:\1\d){{4}}\1[A-Za-z]"
    rf"(?![A-Za-z0-9])"
)

# Cyrillic and Greek letters that look like Latin ones ("АВСDЕ1234F"). Mapped one
# character to one character, so match positions stay valid in the original text.
_CONFUSABLES = str.maketrans(
    "АВЕЅІЈКМНОРСТХУаеіјорсхуѕԁԛԝΑΒΕΖΗΙΚΜΝΟΡΤΥΧον",
    "ABESIJKMHOPCTXYaeijopcxysdqwABEZHIKMNOPTYXov",
)

_AADHAAR_KEYWORD = re.compile(
    r"aa?dh?aa?r|uidai|\buid\b|identity|e-?kyc|आधार|ஆதார", re.IGNORECASE
)
_VID_KEYWORD = re.compile(r"\bvid\b|virtual\s*id|aa?dh?aa?r|uidai|आधार|ஆதார", re.IGNORECASE)
_ACCOUNT_KEYWORD = re.compile(r"account|a/c|acct|खाता|खाते|கணக்கு", re.IGNORECASE)
_CURRENCY_BEFORE = re.compile(r"(?:₹|\brs\.?|\binr|rupees?|रु\.?|रुपये|ரூ\.?)\s*$", re.IGNORECASE)
_CURRENCY_AFTER = re.compile(r"\s*(?:rupees?\b|rs\b|inr\b|₹|रुपये|रुपए|ரூபாய்)", re.IGNORECASE)
_FOLLOWED_BY_GROUP = re.compile(r"[\s-]\d{4}(?!\d)")  # e.g. 16-digit card number
_YEAR = re.compile(r"(?:19|20)\d\d")

_BEFORE_WINDOW = 40
_AFTER_WINDOW = 25

# Lower number wins when candidate spans overlap.
_PRIORITY_SPOKEN = -2
_PRIORITY_VID = -1  # beats the 12-digit Aadhaar match inside a 16-digit VID
_PRIORITY_AADHAAR_CONTEXT = 0
_PRIORITY_PHONE = 1
_PRIORITY_AADHAAR_CHECKSUM = 2
_PRIORITY_PAN = 3
_PRIORITY_LANDLINE = 4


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
            *self._vids(text),
            *self._phones(text),
            *self._pans(text.translate(_CONFUSABLES)),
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

    def _vids(self, text: str) -> list[_Span]:
        spans: list[_Span] = []
        for m in _VID_RE.finditer(text):
            start, end = m.span()
            before = text[max(0, start - _BEFORE_WINDOW) : start]
            if _VID_KEYWORD.search(before) or _VID_KEYWORD.search(text[end : end + _AFTER_WINDOW]):
                spans.append(_Span(start, end, EntityType.AADHAAR, _PRIORITY_VID))
        return spans

    def _phones(self, text: str) -> list[_Span]:
        spans = [
            _Span(m.start(), m.end(), EntityType.PHONE, _PRIORITY_PHONE)
            for regex in (_PHONE_RE, _PHONE_SPACED_RE)
            for m in regex.finditer(text)
            if not _is_amount(text, m.start(), m.end())
        ]
        spans += [
            _Span(m.start(), m.end(), EntityType.PHONE, _PRIORITY_LANDLINE)
            for m in _LANDLINE_RE.finditer(text)
            if len(_digits(m.group())) == 11 and not _is_amount(text, m.start(), m.end())
        ]
        return spans

    def _pans(self, skeleton: str) -> list[_Span]:
        """`skeleton` is the text with look-alike letters mapped to Latin, same length."""
        spans: list[_Span] = []
        for m in _PAN_RE.finditer(skeleton):
            raw = m.group()
            digit_slots = _digits(raw)
            # Look-alike letters are allowed in the 4 digit slots, but at least 2 must be
            # real digits, so an ordinary 10-letter word is never a PAN.
            if len(digit_slots) < 2:
                continue
            separated = any(not c.isalnum() for c in raw)
            # "March 2024 a ..." is prose, not a PAN: skip separated, non-uppercase, year-like.
            if separated and not raw.isupper() and _YEAR.fullmatch(digit_slots):
                continue
            spans.append(_Span(m.start(), m.end(), EntityType.PAN, _PRIORITY_PAN))
        spans += [
            _Span(m.start(), m.end(), EntityType.PAN, _PRIORITY_PAN)
            for m in _PAN_SPACED_RE.finditer(skeleton)
        ]
        return spans
