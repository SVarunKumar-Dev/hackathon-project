"""Find phone and Aadhaar numbers spoken as words, e.g. a voice transcript of
"nine eight seven six five four three two one zero" or "नौ आठ सात ...".

A run of consecutive digit tokens (number words, digit groups, "double"/"triple")
is converted to digits. Only runs that contain at least one word are considered here;
runs made only of digits are left to the regular patterns.
  - 12 digits                         -> AADHAAR (or PHONE if it is 91 + a mobile number)
  - 10 digits starting 6-9, or 0 + 10 -> PHONE
Anything else is left alone, so "two cards and one loan" is never masked.
"""

import re
from dataclasses import dataclass

from app.domain.entities import EntityType

_WORDS: dict[str, str] = {}


def _add(digit: str, *words: str) -> None:
    for w in words:
        _WORDS[w] = digit


# English
_add("0", "zero", "oh", "o", "nil")
_add("1", "one")
_add("2", "two")
_add("3", "three")
_add("4", "four")
_add("5", "five")
_add("6", "six")
_add("7", "seven")
_add("8", "eight")
_add("9", "nine")
# Hindi (romanised) — "do" is also English, but a run of 10+ digit tokens is not prose.
_add("0", "shunya", "shoonya", "sunya")
_add("1", "ek")
_add("2", "do")
_add("3", "teen", "tin")
_add("4", "char", "chaar")
_add("5", "paanch", "panch", "paach")
_add("6", "chhe", "chhah", "che", "chheh")
_add("7", "saat", "sat")
_add("8", "aath", "ath")
_add("9", "nau", "no")
# Hindi (Devanagari)
_add("0", "शून्य", "जीरो", "ज़ीरो")
_add("1", "एक")
_add("2", "दो")
_add("3", "तीन")
_add("4", "चार")
_add("5", "पांच", "पाँच")
_add("6", "छह", "छः", "छे")
_add("7", "सात")
_add("8", "आठ")
_add("9", "नौ")
# Tamil (romanised)
_add("0", "poojiyam", "poojyam", "pujyam", "saibar")
_add("1", "onnu", "ondru", "onru")
_add("2", "rendu", "irandu", "randu")
_add("3", "moonu", "munu", "moondru", "mundru")
_add("4", "naalu", "nalu", "naangu", "nangu")
_add("5", "anju", "aindhu", "ainthu")
_add("6", "aaru", "aru")
_add("7", "ezhu", "elu", "ezu")
_add("8", "ettu", "yettu")
_add("9", "ombodhu", "onbathu", "ombathu", "onbadhu")
# Tamil (script)
_add("0", "பூஜ்யம்", "பூஜ்ஜியம்", "சைபர்", "ஜீரோ")
_add("1", "ஒன்று", "ஒண்ணு")
_add("2", "இரண்டு", "ரெண்டு")
_add("3", "மூன்று", "மூணு")
_add("4", "நான்கு", "நாலு")
_add("5", "ஐந்து", "அஞ்சு")
_add("6", "ஆறு")
_add("7", "ஏழு")
_add("8", "எட்டு")
_add("9", "ஒன்பது")

_REPEAT = {"double": 2, "triple": 3, "दबल": 2, "डबल": 2, "ट्रिपल": 3, "டபுள்": 2, "ட்ரிபிள்": 3}

_TOKEN = re.compile(r"[^\s,.;:!?()\[\]\"'-]+")


@dataclass(frozen=True)
class SpokenNumber:
    start: int
    end: int
    entity: EntityType


def _classify(digits: str) -> EntityType | None:
    if len(digits) == 12:
        if digits.startswith("91") and digits[2] in "6789":
            return EntityType.PHONE
        return EntityType.AADHAAR
    if len(digits) == 10 and digits[0] in "6789":
        return EntityType.PHONE
    if len(digits) == 11 and digits[0] == "0" and digits[1] in "6789":
        return EntityType.PHONE
    return None


def find_spoken_numbers(text: str) -> list[SpokenNumber]:
    found: list[SpokenNumber] = []
    run_start = run_end = -1
    digits = ""
    has_word = False
    pending_repeat = 1

    def close() -> None:
        nonlocal run_start, digits, has_word, pending_repeat
        if run_start >= 0 and has_word:
            entity = _classify(digits)
            if entity is not None:
                found.append(SpokenNumber(run_start, run_end, entity))
        run_start, digits, has_word, pending_repeat = -1, "", False, 1

    for m in _TOKEN.finditer(text):
        token = m.group().casefold()
        if token in _REPEAT:
            if run_start < 0:
                run_start = m.start()
            pending_repeat = _REPEAT[token]
            has_word = True
            run_end = m.end()
            continue
        if token in _WORDS:
            value = _WORDS[token] * pending_repeat
            has_word = True
        elif token.isdigit() and token.isascii():
            value = token[0] * (pending_repeat - 1) + token
        else:
            close()
            continue
        if run_start < 0:
            run_start = m.start()
        digits += value
        pending_repeat = 1
        run_end = m.end()
        if len(digits) > 13:  # too long to be a phone or Aadhaar: not PII we know
            run_start, digits, has_word = -1, "", False
    close()
    return found
